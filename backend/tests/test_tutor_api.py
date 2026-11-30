import json
import os
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

os.environ.setdefault("SUPABASE_URL", "https://qgenai-test.invalid")
os.environ.setdefault("SUPABASE_PUBLISHABLE_KEY", "test-publishable-key")

from app.api.v1 import tutor  # noqa: E402
from app.core.config import settings  # noqa: E402


USER = type("User", (), {"id": "user-1"})()


class EmptyUserClient:
    def __init__(self):
        self.queries = []

    def table(self, name):
        self.queries.append(name)
        return EmptyQuery(self, name)


class EmptyQuery:
    def __init__(self, client, table_name):
        self.client = client
        self.table_name = table_name
        self.filters = []

    def select(self, fields):
        return self

    def eq(self, field, value):
        self.filters.append((field, value))
        return self

    def in_(self, field, values):
        self.filters.append((field, list(values)))
        return self

    def execute(self):
        return type("Response", (), {"data": []})()


class RecordingTrustedClient:
    def __init__(self):
        self.tables = []

    def table(self, name):
        self.tables.append(name)
        return EmptyQuery(self, name)


class TutorApiTests(unittest.IsolatedAsyncioTestCase):
    def test_groq_configuration_is_read_from_backend_settings(self):
        with (
            patch.object(settings, "tutor_provider", "groq"),
            patch.object(settings, "groq_api_key", "groq-backend-test-key"),
            patch.object(settings, "groq_model", "qwen/qwen3.8-27b"),
        ):
            provider_config = tutor._provider_config()

        self.assertEqual(
            provider_config,
            tutor.ProviderConfig("groq", "groq-backend-test-key", "qwen/qwen3.8-27b"),
        )

    def test_mistral_configuration_is_read_from_backend_settings(self):
        with (
            patch.object(settings, "tutor_provider", "mistral"),
            patch.object(settings, "mistral_api_key", "mistral-backend-test-key"),
            patch.object(settings, "mistral_model", "mistral-small-latest"),
        ):
            provider_config = tutor._provider_config()

        self.assertEqual(
            provider_config,
            tutor.ProviderConfig("mistral", "mistral-backend-test-key", "mistral-small-latest"),
        )

    def test_missing_authentication_returns_401(self):
        with self.assertRaises(HTTPException) as raised:
            tutor.get_tutor_overview(authorization=None)
        self.assertEqual(raised.exception.status_code, 401)

    async def test_topic_without_owned_completed_mistakes_queries_no_question_content(self):
        user_client = EmptyUserClient()
        trusted_client = RecordingTrustedClient()
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "get_user_supabase", return_value=user_client),
            patch.object(tutor, "get_trusted_supabase", return_value=trusted_client),
            patch.object(settings, "tutor_provider", "openai"),
            patch.object(settings, "openai_api_key", "test-key"),
            patch.object(settings, "openai_model", "test-model"),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_lesson(
                    tutor.TutorLessonRequest(topic_id="topic-foreign"),
                    authorization="Bearer test-token",
                )

        self.assertEqual(raised.exception.status_code, 404)
        self.assertNotIn("questions", trusted_client.tables)
        self.assertIn("practice_sessions", user_client.queries)

    def test_empty_overview_does_not_create_trusted_client(self):
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "get_user_supabase", return_value=EmptyUserClient()),
            patch.object(tutor, "get_trusted_supabase", side_effect=AssertionError("trusted client should stay lazy")),
        ):
            overview = tutor.get_tutor_overview("Bearer test-token")

        self.assertFalse(overview["has_history"])
        self.assertEqual(overview["totals"]["attempts"], 0)
        self.assertIsNone(overview["totals"]["accuracy"])

    async def test_topic_without_owned_mistakes_returns_404_without_trusted_client(self):
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "get_user_supabase", return_value=EmptyUserClient()),
            patch.object(tutor, "get_trusted_supabase", side_effect=AssertionError("trusted client should stay lazy")),
            patch.object(settings, "tutor_provider", "openai"),
            patch.object(settings, "openai_api_key", "test-key"),
            patch.object(settings, "openai_model", "test-model"),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_lesson(
                    tutor.TutorLessonRequest(topic_id="topic-empty"),
                    authorization="Bearer test-token",
                )

        self.assertEqual(raised.exception.status_code, 404)

    async def test_disabled_provider_keeps_overview_data_and_returns_setup_for_lesson(self):
        overview_fixture = {
            "has_history": True,
            "totals": {"attempts": 3, "incorrect": 1, "unanswered": 1, "accuracy": 0.5},
            "topics": [{"topic_id": "topic-1", "topic": "Motion", "attempts": 3}],
        }
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "get_user_supabase", return_value=EmptyUserClient()),
            patch.object(tutor, "get_trusted_supabase", return_value=RecordingTrustedClient()),
            patch.object(tutor, "load_user_tutor_overview", return_value=overview_fixture),
            patch.object(settings, "tutor_provider", "disabled"),
            patch.object(settings, "openai_api_key", ""),
            patch.object(settings, "openai_model", ""),
        ):
            overview = tutor.get_tutor_overview("Bearer test-token")
            self.assertEqual(overview["totals"]["incorrect"], 1)
            self.assertEqual(overview["totals"]["unanswered"], 1)
            self.assertFalse(overview["provider_status"]["configured"])

            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_lesson(
                    tutor.TutorLessonRequest(topic_id="topic-1"),
                    authorization="Bearer test-token",
                )

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail["code"], "provider_setup_required")
        self.assertIn("TUTOR_PROVIDER", raised.exception.detail["missing_settings"])

    async def test_free_topic_chat_uses_no_practice_client(self):
        config = tutor.ProviderConfig("openai", "test-key", "test-model")
        messages = [
            {"role": "user", "content": "  Explain quantum entanglement.  "},
            {"role": "assistant", "content": "It describes linked quantum states."},
            {"role": "user", "content": "  Can you give an example?  "},
        ]
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "_provider_config", return_value=config),
            patch.object(tutor, "get_user_supabase", side_effect=AssertionError("free chat must not query practice")) as user_client,
            patch.object(tutor, "get_trusted_supabase", side_effect=AssertionError("free chat must not query trusted content")) as trusted_client,
            patch.object(tutor, "load_topic_tutor_context", side_effect=AssertionError("free chat must not load review context")) as context_loader,
            patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock, return_value="Here is the core idea.") as generate,
        ):
            request = tutor.TutorChatRequest(topic="  Quantum physics  ", messages=messages)
            response = await tutor.create_tutor_chat(request, authorization="Bearer test-token")

        self.assertEqual(response, {"topic": "Quantum physics", "reply": "Here is the core idea."})
        user_client.assert_not_called()
        trusted_client.assert_not_called()
        context_loader.assert_not_called()
        generate.assert_awaited_once_with(
            "Quantum physics",
            [
                {"role": "user", "content": "Explain quantum entanglement."},
                {"role": "assistant", "content": "It describes linked quantum states."},
                {"role": "user", "content": "Can you give an example?"},
            ],
            None,
            config,
        )

    async def test_review_chat_uses_only_verified_context_and_backend_topic_label(self):
        config = tutor.ProviderConfig("gemini", "test-key", "test-model")
        user_client = EmptyUserClient()
        topic_id = "a8d2b701-88fd-4b26-9b38-2d9a3ec19d7d"
        context = {
            "exam": "JEE",
            "subject": "Physics",
            "topic": "Kinematics",
            "user_id": "account-id-must-not-reach-provider",
            "email": "private@example.test",
            "mistakes": [
                {
                    "question_id": f"question-{index}",
                    "question": f"Question {index}",
                    "options": ["A", "B"],
                    "selected_answer": "A",
                    "correct_answer": "B",
                    "explanation": "Use the first equation of motion.",
                    "was_unanswered": False,
                    "user_id": "account-id-must-not-reach-provider",
                    "email": "private@example.test",
                }
                for index in range(6)
            ],
            "practice_preset": {"question_count": 5},
        }
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "_provider_config", return_value=config),
            patch.object(tutor, "get_user_supabase", return_value=user_client) as get_user,
            patch.object(tutor, "load_topic_tutor_context", return_value=context) as context_loader,
            patch.object(tutor, "get_trusted_supabase") as trusted_source,
            patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock, return_value="Let's review the equation.") as generate,
        ):
            request = tutor.TutorChatRequest(
                topic="Forged browser label",
                review_topic_id=topic_id,
                messages=[{"role": "user", "content": "Help me understand these mistakes."}],
            )
            response = await tutor.create_tutor_chat(request, authorization="Bearer verified-token")

        self.assertEqual(response["topic"], "JEE · Physics · Kinematics")
        self.assertEqual(response["reply"], "Let's review the equation.")
        get_user.assert_called_once_with("verified-token")
        context_loader.assert_called_once_with(user_client, trusted_source, USER.id, topic_id)
        _, provider_messages, provider_context, provider_config = generate.await_args.args
        self.assertEqual(provider_config, config)
        self.assertEqual(len(provider_context["mistakes"]), 5)
        self.assertEqual(provider_context["mistakes"][0]["question"], "Question 0")
        self.assertNotIn("Question 5", str(provider_context))
        self.assertNotIn("practice_preset", provider_context)
        self.assertNotIn("user_id", provider_context)
        self.assertNotIn("email", provider_context)
        self.assertNotIn("question_id", provider_context["mistakes"][0])
        self.assertNotIn("user_id", str(provider_context))
        self.assertNotIn("private@example.test", str(provider_context))
        self.assertEqual(provider_messages, [{"role": "user", "content": "Help me understand these mistakes."}])

    def test_review_chat_context_is_bounded_before_provider_use(self):
        oversized_context = {
            "exam": "JEE",
            "subject": "Physics",
            "topic": "Kinematics",
            "mistakes": [
                {
                    "question": "Question text " + "Q" * 12_000,
                    "options": ["Option " + "O" * 2_000 for _ in range(12)],
                    "selected_answer": "Selected " + "S" * 3_000,
                    "correct_answer": "Correct " + "C" * 3_000,
                    "explanation": "Explanation " + "E" * 12_000,
                    "was_unanswered": False,
                    "difficulty": "Hard",
                }
                for _ in range(5)
            ],
        }

        bounded = tutor._verified_chat_context(oversized_context)
        serialized = json.dumps(bounded, ensure_ascii=False, separators=(",", ":"))

        self.assertLessEqual(len(serialized), tutor.MAX_TUTOR_REVIEW_CONTEXT_CHARS)
        self.assertEqual(len(bounded["mistakes"]), 5)
        self.assertIn("[truncated]", serialized)

    async def test_foreign_or_empty_review_topic_returns_404_before_provider(self):
        config = tutor.ProviderConfig("openai", "test-key", "test-model")
        for context in (None, {"exam": "JEE", "subject": "Physics", "topic": "Kinematics", "mistakes": []}):
            with self.subTest(context=context):
                with (
                    patch.object(tutor, "verify_user", return_value=USER),
                    patch.object(tutor, "_provider_config", return_value=config),
                    patch.object(tutor, "get_user_supabase", return_value=EmptyUserClient()),
                    patch.object(tutor, "load_topic_tutor_context", return_value=context),
                    patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock) as generate,
                ):
                    request = tutor.TutorChatRequest(
                        topic="Browser text is not authoritative",
                        review_topic_id="a8d2b701-88fd-4b26-9b38-2d9a3ec19d7d",
                        messages=[{"role": "user", "content": "Teach me."}],
                    )
                    with self.assertRaises(HTTPException) as raised:
                        await tutor.create_tutor_chat(request, authorization="Bearer test-token")
                self.assertEqual(raised.exception.status_code, 404)
                generate.assert_not_awaited()

    async def test_chat_requires_auth_and_configured_provider(self):
        with patch.object(tutor, "verify_user") as verify:
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_chat(
                    tutor.TutorChatRequest(topic="Math", messages=[{"role": "user", "content": "Explain fractions."}]),
                    authorization=None,
                )
        self.assertEqual(raised.exception.status_code, 401)
        verify.assert_not_called()

        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "_provider_config", return_value=tutor.ProviderConfig("disabled", "", "")),
            patch.object(tutor, "get_user_supabase", side_effect=AssertionError("setup check must precede practice reads")) as get_user,
            patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock) as generate,
        ):
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_chat(
                    tutor.TutorChatRequest(topic="Math", messages=[{"role": "user", "content": "Explain fractions."}]),
                    authorization="Bearer test-token",
                )
        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail["code"], "provider_setup_required")
        get_user.assert_not_called()
        generate.assert_not_awaited()

    async def test_chat_provider_failure_returns_sanitized_502(self):
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "_provider_config", return_value=tutor.ProviderConfig("openai", "key", "model")),
            patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock, side_effect=tutor.TutorProviderError("The AI provider is temporarily unavailable.")),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_chat(
                    tutor.TutorChatRequest(topic="Math", messages=[{"role": "user", "content": "Explain fractions."}]),
                    authorization="Bearer test-token",
                )
        self.assertEqual(raised.exception.status_code, 502)
        self.assertEqual(
            raised.exception.detail,
            {"code": "provider_error", "message": "The AI provider is temporarily unavailable."},
        )

    async def test_chat_provider_rate_limit_preserves_safe_status_and_message(self):
        message = "The AI provider request limit or quota was reached. Wait before retrying."
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "_provider_config", return_value=tutor.ProviderConfig("gemini", "key", "model")),
            patch.object(
                tutor,
                "generate_tutor_chat_reply",
                new_callable=AsyncMock,
                side_effect=tutor.TutorProviderError(
                    message,
                    status_code=429,
                    code="provider_rate_limited",
                ),
            ),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tutor.create_tutor_chat(
                    tutor.TutorChatRequest(topic="Math", messages=[{"role": "user", "content": "Explain fractions."}]),
                    authorization="Bearer test-token",
                )

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(
            raised.exception.detail,
            {"code": "provider_rate_limited", "message": message},
        )

    def test_chat_rejects_bad_message_sequence_and_size_before_provider(self):
        app = FastAPI()
        app.include_router(tutor.router)
        invalid_bodies = [
            {"messages": [{"role": "user", "content": "A free-topic chat requires a topic."}]},
            {"topic": "   ", "messages": [{"role": "user", "content": "A free-topic chat requires a topic."}]},
            {"topic": "Math", "messages": []},
            {"topic": "Math", "messages": [{"role": "assistant", "content": "Start wrong."}]},
            {"topic": "Math", "messages": [{"role": "user", "content": "First."}, {"role": "assistant", "content": "Last role is wrong."}]},
            {"topic": "Math", "messages": [{"role": "user", "content": "   "}]},
            {"topic": "Math", "messages": [{"role": "system", "content": "Unsupported role."}]},
            {"topic": "Math", "messages": [{"role": "user", "content": "x" * 2001}]},
            {"topic": "Math", "correct_answer": "Browser data is not authoritative.", "messages": [{"role": "user", "content": "Explain."}]},
            {"topic": "Math", "messages": [{"role": "user", "content": "Explain.", "is_correct": True}]},
            {"topic": "Math", "messages": [
                {"role": "user" if index % 2 == 0 else "assistant", "content": "x" * 1800 if index % 2 == 0 else "y"}
                for index in range(11)
            ]},
            {"topic": "Math" * 41, "messages": [{"role": "user", "content": "Explain."}]},
            {"topic": "Math", "messages": [
                {"role": "user" if index % 2 == 0 else "assistant", "content": "ok"}
                for index in range(13)
            ]},
        ]
        with (
            patch.object(tutor, "verify_user", return_value=USER),
            patch.object(tutor, "generate_tutor_chat_reply", new_callable=AsyncMock) as generate,
        ):
            client = TestClient(app)
            for body in invalid_bodies:
                with self.subTest(body=body):
                    response = client.post("/tutor/chat", json=body, headers={"Authorization": "Bearer test-token"})
                    self.assertEqual(response.status_code, 422)
        generate.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
