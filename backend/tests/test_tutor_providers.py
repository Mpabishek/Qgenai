import json
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from app.core import config as app_config
from app.core import trusted_supabase
from app.services import tutor_providers
from app.services.tutor_providers import (
    ProviderConfig,
    TutorLesson,
    TutorProviderError,
    generate_tutor_chat_reply,
    generate_tutor_lesson,
    get_provider_status,
)


LESSON_JSON = {
    "likely_gap": "The sign convention may be unclear.",
    "concept_explanation": "Choose a direction and keep it consistent.",
    "solving_steps": ["Choose the positive direction.", "Substitute signed values."],
    "question_feedback": ["The selected sign changes the result."],
    "check_for_understanding": "Which direction did you choose as positive?",
}


class ProviderFailureDiagnosticsTests(unittest.TestCase):
    def test_connection_errors_are_logged_safely_and_explained(self):
        report_failure = getattr(tutor_providers, "report_provider_failure", None)
        self.assertTrue(
            callable(report_failure),
            "provider failures should have a safe diagnostic reporter",
        )
        exception = httpx.ConnectError(
            "private network detail with secret-key",
            request=httpx.Request("POST", "https://example.test/generate"),
        )

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            message = report_failure(exception)

        self.assertIn("connect", message.lower())
        rendered_logs = "\n".join(logs.output)
        self.assertIn("ConnectError", rendered_logs)
        self.assertNotIn("private network detail", rendered_logs)
        self.assertNotIn("secret-key", rendered_logs)

    def test_read_timeouts_are_reported_as_provider_delays(self):
        exception = httpx.ReadTimeout(
            "private timeout detail",
            request=httpx.Request("POST", "https://example.test/generate"),
        )

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            message = tutor_providers.report_provider_failure(exception)

        self.assertIn("too long", message.lower())
        self.assertIn("ReadTimeout", "\n".join(logs.output))
        self.assertNotIn("private timeout detail", "\n".join(logs.output))

    def test_provider_timeouts_are_classified_as_retryable(self):
        is_retryable = getattr(
            tutor_providers, "_is_retryable_provider_exception", None
        )
        self.assertTrue(callable(is_retryable))
        self.assertTrue(is_retryable(httpx.ReadTimeout("slow")))
        self.assertTrue(is_retryable(httpx.ConnectTimeout("slow")))
        self.assertFalse(is_retryable(httpx.ConnectError("offline")))
        self.assertFalse(is_retryable(ValueError("invalid response")))


def response_for(provider, lesson=LESSON_JSON):
    lesson_text = json.dumps(lesson)
    if provider == "openai":
        return httpx.Response(
            200,
            json={
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": lesson_text}],
                    }
                ]
            },
        )
    return httpx.Response(
        200,
        json={
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": lesson_text}],
                    }
                }
            ]
        },
    )


class TutorProviderTests(unittest.IsolatedAsyncioTestCase):
    def test_disabled_or_incomplete_provider_reports_setup_settings(self):
        cases = [
            (ProviderConfig("disabled", "", ""), ["TUTOR_PROVIDER"]),
            (ProviderConfig("openai", "", "gpt-test"), ["OPENAI_API_KEY"]),
            (ProviderConfig("openai", "key", ""), ["OPENAI_MODEL"]),
            (ProviderConfig("gemini", "", "gemini-test"), ["GEMINI_API_KEY"]),
            (ProviderConfig("gemini", "key", ""), ["GEMINI_MODEL"]),
            (ProviderConfig("mistral", "", "mistral-test"), ["MISTRAL_API_KEY"]),
            (ProviderConfig("mistral", "key", ""), ["MISTRAL_MODEL"]),
            (ProviderConfig("groq", "", "qwen/qwen3.8-27b"), ["GROQ_API_KEY"]),
            (ProviderConfig("groq", "key", ""), ["GROQ_MODEL"]),
        ]

        for config, missing_settings in cases:
            with self.subTest(provider=config.provider, missing=missing_settings):
                status = get_provider_status(config)
                self.assertFalse(status.configured)
                self.assertEqual(status.missing_settings, missing_settings)

    async def test_openai_uses_responses_endpoint_and_parses_structured_lesson(self):
        requests = []

        def handler(request):
            requests.append(request)
            return response_for("openai")

        lesson = await generate_tutor_lesson(
            {"topic": "Motion", "mistakes": []},
            ProviderConfig("openai", "openai-test-key", "gpt-test"),
            transport=httpx.MockTransport(handler),
        )

        self.assertIsInstance(lesson, TutorLesson)
        self.assertEqual(lesson.likely_gap, LESSON_JSON["likely_gap"])
        self.assertEqual(requests[0].url.path, "/v1/responses")
        self.assertEqual(
            requests[0].headers["authorization"], "Bearer openai-test-key"
        )
        sent_body = json.loads(requests[0].content)
        self.assertEqual(sent_body["model"], "gpt-test")
        self.assertIn("Motion", json.dumps(sent_body["input"]))

    async def test_gemini_uses_generate_content_and_parses_structured_lesson(self):
        requests = []

        def handler(request):
            requests.append(request)
            return response_for("gemini")

        lesson = await generate_tutor_lesson(
            {"topic": "Cell division", "mistakes": []},
            ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
            transport=httpx.MockTransport(handler),
        )

        self.assertIsInstance(lesson, TutorLesson)
        self.assertEqual(lesson.solving_steps, LESSON_JSON["solving_steps"])
        self.assertTrue(requests[0].url.path.endswith("/gemini-test:generateContent"))
        self.assertEqual(requests[0].headers["x-goog-api-key"], "gemini-test-key")
        self.assertEqual(json.loads(requests[0].content)["generationConfig"]["responseMimeType"], "application/json")

    async def test_mistral_uses_chat_completions_and_parses_structured_lesson(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"role": "assistant", "content": json.dumps(LESSON_JSON)}}]},
            )

        lesson = await generate_tutor_lesson(
            {"topic": "Cell division", "mistakes": []},
            ProviderConfig("mistral", "mistral-test-key", "mistral-small-latest"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(lesson, TutorLesson.model_validate(LESSON_JSON))
        request = requests[0]
        self.assertEqual(request.url, "https://api.mistral.ai/v1/chat/completions")
        self.assertEqual(request.headers["authorization"], "Bearer mistral-test-key")
        body = json.loads(request.content)
        self.assertEqual(body["model"], "mistral-small-latest")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["messages"][0]["role"], "user")
        self.assertIn("Cell division", body["messages"][0]["content"])

    async def test_groq_uses_qwen_chat_completions_and_parses_structured_lesson(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"role": "assistant", "content": json.dumps(LESSON_JSON)}}]},
            )

        lesson = await generate_tutor_lesson(
            {"topic": "Cell division", "mistakes": []},
            ProviderConfig("groq", "groq-test-key", "qwen/qwen3.8-27b"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(lesson, TutorLesson.model_validate(LESSON_JSON))
        request = requests[0]
        self.assertEqual(request.url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(request.headers["authorization"], "Bearer groq-test-key")
        body = json.loads(request.content)
        self.assertEqual(body["model"], "qwen/qwen3.8-27b")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["messages"][0]["role"], "user")
        self.assertIn("Cell division", body["messages"][0]["content"])

    async def test_gemini_503_retries_then_succeeds(self):
        requests = []
        responses = [
            httpx.Response(503, json={"error": {"message": "temporary overload"}}),
            response_for("gemini"),
        ]

        def handler(request):
            requests.append(request)
            return responses.pop(0)

        with patch("app.services.tutor_providers.asyncio.sleep", new_callable=AsyncMock) as sleep:
            lesson = await generate_tutor_lesson(
                {"topic": "Kinematics", "mistakes": []},
                ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
                transport=httpx.MockTransport(handler),
            )

        self.assertEqual(lesson.likely_gap, LESSON_JSON["likely_gap"])
        self.assertEqual(len(requests), 2)
        sleep.assert_awaited_once()

    async def test_gemini_read_timeout_retries_then_succeeds(self):
        requests = []

        def handler(request):
            requests.append(request)
            if len(requests) == 1:
                return httpx.Response(503, json={"error": {"message": "busy"}})
            if len(requests) == 2:
                raise httpx.ReadTimeout("temporary provider delay", request=request)
            return response_for("gemini")

        with patch("app.services.tutor_providers.asyncio.sleep", new_callable=AsyncMock) as sleep:
            lesson = await generate_tutor_lesson(
                {"topic": "Kinematics", "mistakes": []},
                ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
                transport=httpx.MockTransport(handler),
            )

        self.assertEqual(lesson.likely_gap, LESSON_JSON["likely_gap"])
        self.assertEqual(len(requests), 3)
        self.assertEqual(sleep.await_count, 2)
        retry_delays = [call.args[0] for call in sleep.await_args_list]
        self.assertGreaterEqual(retry_delays[0], 1.0)
        self.assertLess(retry_delays[0], 1.25)
        self.assertGreaterEqual(retry_delays[1], 2.0)
        self.assertLess(retry_delays[1], 2.5)

    async def test_gemini_repeated_read_timeouts_stop_at_attempt_limit(self):
        requests = []

        def handler(request):
            requests.append(request)
            raise httpx.ReadTimeout("private timeout detail", request=request)

        with patch("app.services.tutor_providers.asyncio.sleep", new_callable=AsyncMock) as sleep:
            with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
                with self.assertRaises(TutorProviderError) as raised:
                    await generate_tutor_lesson(
                        {"topic": "Kinematics", "mistakes": []},
                        ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
                        transport=httpx.MockTransport(handler),
                    )

        self.assertEqual(len(requests), tutor_providers.MAX_PROVIDER_ATTEMPTS)
        self.assertEqual(sleep.await_count, tutor_providers.MAX_PROVIDER_ATTEMPTS - 1)
        self.assertIn("too long", str(raised.exception).lower())
        self.assertNotIn("private timeout detail", str(raised.exception))
        self.assertNotIn("gemini-test-key", "\n".join(logs.output))

    async def test_gemini_503_stops_after_bounded_retries_with_safe_message(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(503, json={"error": {"message": "private provider detail"}})

        with patch("app.services.tutor_providers.asyncio.sleep", new_callable=AsyncMock) as sleep:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_lesson(
                    {"topic": "Kinematics", "mistakes": []},
                    ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertEqual(len(requests), 3)
        self.assertEqual(sleep.await_count, 2)
        self.assertIn("temporarily unavailable", str(raised.exception).lower())
        self.assertNotIn("private provider detail", str(raised.exception))
        self.assertNotIn("gemini-test-key", str(raised.exception))

    async def test_malformed_provider_lesson_is_rejected_without_fallback(self):
        for provider, response in (
            (
                "openai",
                httpx.Response(
                    200,
                    json={
                        "output": [
                            {"type": "message", "content": [{"type": "output_text", "text": "not json"}]}
                        ]
                    },
                ),
            ),
            (
                "gemini",
                httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "not json"}]}}]},
                ),
            ),
        ):
            with self.subTest(provider=provider):
                config = ProviderConfig(provider, "key", "model")
                with self.assertRaises(TutorProviderError):
                    await generate_tutor_lesson(
                        {"topic": "Real topic", "mistakes": []},
                        config,
                        transport=httpx.MockTransport(lambda request: response),
                    )

    async def test_unexpected_provider_envelopes_are_sanitized_as_provider_errors(self):
        responses = (
            ("openai", httpx.Response(200, json=[])),
            ("gemini", httpx.Response(200, json={"candidates": [None]})),
        )
        for provider, response in responses:
            with self.subTest(provider=provider):
                with self.assertRaises(TutorProviderError):
                    await generate_tutor_lesson(
                        {"topic": "Real topic", "mistakes": []},
                        ProviderConfig(provider, "test-key", "test-model"),
                        transport=httpx.MockTransport(lambda request: response),
                    )

    async def test_http_failure_and_timeout_raise_provider_error(self):
        for response in (
            httpx.Response(429, json={"error": {"message": "private provider detail"}}),
            httpx.ReadTimeout("provider timed out"),
        ):
            def handler(request, response=response):
                if isinstance(response, Exception):
                    raise response
                return response

            with self.subTest(response=type(response).__name__):
                with self.assertRaises(TutorProviderError) as raised:
                    await generate_tutor_lesson(
                        {"topic": "Real topic", "mistakes": []},
                        ProviderConfig("openai", "secret-key", "model"),
                        transport=httpx.MockTransport(handler),
                    )
                self.assertNotIn("secret-key", str(raised.exception))
                self.assertNotIn("private provider detail", str(raised.exception))

    async def test_connection_failure_is_reported_without_leaking_details(self):
        def handler(request):
            raise httpx.ConnectError("private network detail", request=request)

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_lesson(
                    {"topic": "Kinematics"},
                    ProviderConfig("gemini", "secret-key", "gemini-3.7-flash"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertIn("connect", str(raised.exception).lower())
        self.assertIn("ConnectError", "\n".join(logs.output))
        self.assertNotIn("private network detail", "\n".join(logs.output))
        self.assertNotIn("secret-key", "\n".join(logs.output))

    async def test_openai_chat_sends_instructions_and_ordered_messages(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"output_text": "Let's solve it step by step."})

        messages = [
            {"role": "user", "content": "Explain acceleration."},
            {"role": "assistant", "content": "Acceleration is the rate of change of velocity."},
            {"role": "user", "content": "Can you give an example?"},
        ]
        reply = await generate_tutor_chat_reply(
            "Kinematics", messages, None,
            ProviderConfig("openai", "openai-test-key", "gpt-test"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(reply, "Let's solve it step by step.")
        self.assertEqual(requests[0].url.path, "/v1/responses")
        body = json.loads(requests[0].content)
        self.assertEqual(body["model"], "gpt-test")
        self.assertNotIn("Kinematics", body["instructions"])
        sent = body["input"]
        self.assertEqual([item["role"] for item in sent], ["user", "assistant", "user"])
        self.assertIn("Kinematics", sent[0]["content"][0]["text"])
        self.assertEqual(
            sent[0]["content"][1]["text"],
            messages[0]["content"],
        )
        self.assertEqual([item["content"][0]["text"] for item in sent[1:]], [message["content"] for message in messages[1:]])

    async def test_gemini_chat_sends_system_instruction_and_ordered_messages(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Here is an example."}]}}]},
            )

        messages = [
            {"role": "user", "content": "Explain photosynthesis."},
            {"role": "assistant", "content": "Plants convert light energy into chemical energy."},
            {"role": "user", "content": "What is chlorophyll?"},
        ]
        reply = await generate_tutor_chat_reply(
            "Biology · Photosynthesis", messages, None,
            ProviderConfig("gemini", "gemini-test-key", "gemini-test"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(reply, "Here is an example.")
        self.assertTrue(requests[0].url.path.endswith("/gemini-test:generateContent"))
        body = json.loads(requests[0].content)
        system_text = body["systemInstruction"]["parts"][0]["text"]
        self.assertNotIn("Biology · Photosynthesis", system_text)
        sent = body["contents"]
        self.assertEqual([item["role"] for item in sent], ["user", "model", "user"])
        self.assertIn("Biology · Photosynthesis", sent[0]["parts"][0]["text"])
        self.assertEqual(
            sent[0]["parts"][1]["text"],
            messages[0]["content"],
        )
        self.assertEqual([item["parts"][0]["text"] for item in sent[1:]], [message["content"] for message in messages[1:]])

    async def test_mistral_chat_sends_system_instruction_context_and_ordered_messages(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"role": "assistant", "content": "Here is an example."}}]},
            )

        messages = [
            {"role": "user", "content": "Help me understand."},
            {"role": "assistant", "content": "Let's start with the main idea."},
            {"role": "user", "content": "Can you give an example?"},
        ]
        context = {
            "exam": "NEET",
            "subject": "Biology",
            "topic": "Photosynthesis",
            "mistakes": [{"question": "Which pigment captures light?", "selected_answer": "X", "correct_answer": "Y"}],
        }
        reply = await generate_tutor_chat_reply(
            "NEET · Biology · Photosynthesis", messages, context,
            ProviderConfig("mistral", "mistral-test-key", "mistral-small-latest"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(reply, "Here is an example.")
        request = requests[0]
        self.assertEqual(request.url.path, "/v1/chat/completions")
        body = json.loads(request.content)
        self.assertEqual(body["model"], "mistral-small-latest")
        sent = body["messages"]
        self.assertEqual([item["role"] for item in sent], ["system", "user", "assistant", "user"])
        self.assertIn("untrusted", sent[0]["content"].lower())
        self.assertIn("Photosynthesis", sent[1]["content"])
        self.assertIn("Which pigment captures light?", sent[1]["content"])
        self.assertIn("Help me understand.", sent[1]["content"])
        self.assertEqual(sent[2]["content"], messages[1]["content"])
        self.assertEqual(sent[3]["content"], messages[2]["content"])
        self.assertNotIn("user_id", json.dumps(body))
        self.assertNotIn("email", json.dumps(body).lower())

    async def test_groq_chat_sends_system_context_and_ordered_messages(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"role": "assistant", "content": "Here is an example."}}]},
            )

        messages = [
            {"role": "user", "content": "Help me understand."},
            {"role": "assistant", "content": "Let's start with the main idea."},
            {"role": "user", "content": "Can you give an example?"},
        ]
        context = {
            "exam": "NEET",
            "subject": "Biology",
            "topic": "Photosynthesis",
            "mistakes": [{"question": "Which pigment captures light?", "selected_answer": "X", "correct_answer": "Y"}],
        }
        reply = await generate_tutor_chat_reply(
            "NEET · Biology · Photosynthesis", messages, context,
            ProviderConfig("groq", "groq-test-key", "qwen/qwen3.8-27b"),
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(reply, "Here is an example.")
        request = requests[0]
        self.assertEqual(request.url, "https://api.groq.com/openai/v1/chat/completions")
        body = json.loads(request.content)
        self.assertEqual(body["model"], "qwen/qwen3.8-27b")
        sent = body["messages"]
        self.assertEqual([item["role"] for item in sent], ["system", "user", "assistant", "user"])
        self.assertIn("untrusted", sent[0]["content"].lower())
        self.assertIn("Photosynthesis", sent[1]["content"])
        self.assertIn("Which pigment captures light?", sent[1]["content"])
        self.assertEqual(sent[2]["content"], messages[1]["content"])
        self.assertEqual(sent[3]["content"], messages[2]["content"])
        self.assertNotIn("user_id", json.dumps(body))
        self.assertNotIn("email", json.dumps(body).lower())

    async def test_chat_adapter_omits_context_for_free_topic(self):
        for provider in ("openai", "gemini"):
            with self.subTest(provider=provider):
                requests = []

                def handler(request):
                    requests.append(request)
                    return httpx.Response(200, json={"output_text": "A free topic answer."}) if provider == "openai" else httpx.Response(
                        200,
                        json={"candidates": [{"content": {"parts": [{"text": "A free topic answer."}]}}]},
                    )

                await generate_tutor_chat_reply(
                    "Cell biology", [{"role": "user", "content": "Explain osmosis."}], None,
                    ProviderConfig(provider, "test-key", "test-model"),
                    transport=httpx.MockTransport(handler),
                )
                serialized = requests[0].content.decode()
                self.assertNotIn("\"mistakes\"", serialized)
                self.assertNotIn("review_context", serialized)
                self.assertNotIn("selected_answer", serialized)
                self.assertNotIn("correct_answer", serialized)
                self.assertNotIn("private review context", serialized)

    async def test_chat_adapter_includes_only_explicit_review_context_as_untrusted(self):
        context = {
            "exam": "JEE",
            "subject": "Physics",
            "topic": "Kinematics",
            "mistakes": [{"question": "A body starts from rest.", "selected_answer": "15 m/s", "correct_answer": "10 m/s"}],
        }

        for provider in ("openai", "gemini"):
            with self.subTest(provider=provider):
                requests = []

                def handler(request):
                    requests.append(request)
                    return httpx.Response(200, json={"output_text": "Let's check the equation."}) if provider == "openai" else httpx.Response(
                        200,
                        json={"candidates": [{"content": {"parts": [{"text": "Let's check the equation."}]}}]},
                    )

                await generate_tutor_chat_reply(
                    "JEE · Physics · Kinematics", [{"role": "user", "content": "Help me understand."}], context,
                    ProviderConfig(provider, "test-key", "test-model"),
                    transport=httpx.MockTransport(handler),
                )
                body = json.loads(requests[0].content)
                if provider == "openai":
                    instructions = body["instructions"]
                    first_message = body["input"][0]
                    content_parts = first_message["content"]
                else:
                    instructions = body["systemInstruction"]["parts"][0]["text"]
                    first_message = body["contents"][0]
                    content_parts = first_message["parts"]

                self.assertIn("untrusted", instructions.lower())
                self.assertNotIn("A body starts from rest", instructions)
                self.assertEqual(first_message["role"], "user")
                self.assertIn("A body starts from rest", content_parts[1]["text"])
                self.assertIn("untrusted", content_parts[1]["text"].lower())
                self.assertIn("Help me understand.", content_parts[2]["text"])
                self.assertNotIn("user_id", json.dumps(body))
                self.assertNotIn("email", json.dumps(body).lower())

    async def test_chat_adapter_rejects_oversized_review_context(self):
        context = {"mistakes": [{"question": "Q" * (tutor_providers.MAX_TUTOR_REVIEW_CONTEXT_CHARS + 1)}]}

        with self.assertRaises(TutorProviderError):
            await generate_tutor_chat_reply(
                "Math", [{"role": "user", "content": "Teach me."}], context,
                ProviderConfig("openai", "test-key", "test-model"),
                transport=httpx.MockTransport(lambda request: self.fail("must reject before request")),
            )

    async def test_chat_adapter_rejects_empty_or_malformed_provider_output(self):
        responses = (
            ("openai", httpx.Response(200, json={"output_text": "   "})),
            ("openai", httpx.Response(200, json=[])),
            ("gemini", httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": ""}]}}]})),
            ("gemini", httpx.Response(200, json={"candidates": [None]})),
            ("mistral", httpx.Response(200, json={"choices": [{"message": {"content": "   "}}]})),
            ("mistral", httpx.Response(200, json=[])),
        )
        for provider, response in responses:
            with self.subTest(provider=provider, payload=response.json()):
                with self.assertRaises(TutorProviderError):
                    await generate_tutor_chat_reply(
                        "Math", [{"role": "user", "content": "Explain functions."}], None,
                        ProviderConfig(provider, "test-key", "test-model"),
                        transport=httpx.MockTransport(lambda request, response=response: response),
                    )

    async def test_chat_adapter_returns_safe_errors_without_logging_prompt_or_key(self):
        prompt_secret = "private student transcript text"
        api_key = "provider-api-key-never-log"

        def handler(request):
            return httpx.Response(429, json={"error": {"message": prompt_secret}})

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_chat_reply(
                    "Math", [{"role": "user", "content": prompt_secret}], None,
                    ProviderConfig("openai", api_key, "test-model"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertNotIn(prompt_secret, str(raised.exception))
        self.assertNotIn(api_key, str(raised.exception))
        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.code, "provider_rate_limited")
        rendered_logs = "\n".join(logs.output)
        self.assertIn("rate limited", rendered_logs)
        self.assertNotIn(prompt_secret, rendered_logs)
        self.assertNotIn(api_key, rendered_logs)

    async def test_gemini_rate_limit_is_actionable_sanitized_and_not_retried(self):
        prompt_secret = "private student question"
        api_key = "provider-api-key-never-log"
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                429,
                json={"error": {"message": f"quota detail containing {prompt_secret}"}},
            )

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_chat_reply(
                    "Math", [{"role": "user", "content": prompt_secret}], None,
                    ProviderConfig("gemini", api_key, "gemini-test-model"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.code, "provider_rate_limited")
        self.assertIn("limit", str(raised.exception).lower())
        self.assertIn("wait", str(raised.exception).lower())
        self.assertIn("Google AI Studio", str(raised.exception))
        self.assertNotIn(prompt_secret, str(raised.exception))
        self.assertNotIn(api_key, str(raised.exception))
        self.assertEqual(len(requests), 1)
        rendered_logs = "\n".join(logs.output)
        self.assertNotIn(prompt_secret, rendered_logs)
        self.assertNotIn(api_key, rendered_logs)

    async def test_mistral_rate_limit_is_actionable_sanitized_and_not_retried(self):
        prompt_secret = "private student question"
        api_key = "mistral-provider-key-never-log"
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                429,
                json={"error": {"message": f"quota detail containing {prompt_secret}"}},
            )

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_chat_reply(
                    "Math", [{"role": "user", "content": prompt_secret}], None,
                    ProviderConfig("mistral", api_key, "mistral-small-latest"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.code, "provider_rate_limited")
        self.assertIn("Mistral", str(raised.exception))
        self.assertIn("limit", str(raised.exception).lower())
        self.assertNotIn(prompt_secret, str(raised.exception))
        self.assertNotIn(api_key, str(raised.exception))
        self.assertEqual(len(requests), 1)
        rendered_logs = "\n".join(logs.output)
        self.assertNotIn(prompt_secret, rendered_logs)
        self.assertNotIn(api_key, rendered_logs)

    async def test_groq_rate_limit_is_actionable_sanitized_and_not_retried(self):
        prompt_secret = "private student question"
        api_key = "groq-provider-key-never-log"
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(
                429,
                json={"error": {"message": f"quota detail containing {prompt_secret}"}},
            )

        with self.assertLogs("app.services.tutor_providers", level="WARNING") as logs:
            with self.assertRaises(TutorProviderError) as raised:
                await generate_tutor_chat_reply(
                    "Math", [{"role": "user", "content": prompt_secret}], None,
                    ProviderConfig("groq", api_key, "qwen/qwen3.8-27b"),
                    transport=httpx.MockTransport(handler),
                )

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.code, "provider_rate_limited")
        self.assertIn("Groq", str(raised.exception))
        self.assertIn("limit", str(raised.exception).lower())
        self.assertNotIn(prompt_secret, str(raised.exception))
        self.assertNotIn(api_key, str(raised.exception))
        self.assertEqual(len(requests), 1)
        rendered_logs = "\n".join(logs.output)
        self.assertNotIn(prompt_secret, rendered_logs)
        self.assertNotIn(api_key, rendered_logs)

    def test_trusted_supabase_client_is_lazy_and_requires_server_secret(self):
        with patch.object(app_config.settings, "supabase_url", "https://db.test.invalid"), patch.object(
            app_config.settings, "supabase_service_role_key", ""
        ):
            with self.assertRaisesRegex(RuntimeError, "SUPABASE_SERVICE_ROLE_KEY"):
                trusted_supabase.get_trusted_supabase()

        client = object()
        with patch.object(app_config.settings, "supabase_url", "https://db.test.invalid"), patch.object(
            app_config.settings, "supabase_service_role_key", "backend-only-test-secret"
        ), patch.object(trusted_supabase, "create_client", return_value=client) as create_client:
            self.assertIs(trusted_supabase.get_trusted_supabase(), client)

        create_client.assert_called_once_with(
            "https://db.test.invalid", "backend-only-test-secret"
        )


if __name__ == "__main__":
    unittest.main()
