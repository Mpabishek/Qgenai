### Task 1: Conversational provider adapter

**Files:**
- Modify: `backend/app/services/tutor_providers.py`
- Test: `backend/tests/test_tutor_providers.py`

**Interfaces:**
- Consumes: existing `ProviderConfig`, `TutorProviderError`, `_post_with_transient_retry`, and provider response extraction conventions.
- Produces: `async generate_tutor_chat_reply(topic: str, messages: list[dict[str, str]], context: dict[str, Any] | None, config: ProviderConfig, transport: httpx.AsyncBaseTransport | None = None) -> str`. `context=None` means free-topic chat and must add no practice data. Review context is server-created by Task 2.

- [ ] **Step 1: Write failing adapter tests**

Add `test_openai_chat_sends_instructions_and_ordered_messages`, `test_gemini_chat_sends_system_instruction_and_ordered_messages`, `test_chat_adapter_omits_context_for_free_topic`, `test_chat_adapter_rejects_empty_or_malformed_provider_output`, and `test_chat_adapter_returns_safe_errors_without_logging_prompt_or_key`. Use `httpx.MockTransport`; assert the OpenAI request uses `/v1/responses`, Gemini uses `:generateContent`, and the original message role/order reaches each provider.

- [ ] **Step 2: Run the focused tests and confirm they fail for the missing interface**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: the new tests fail because the conversational adapter is not implemented.

- [ ] **Step 3: Implement `generate_tutor_chat_reply(...)` in `backend/app/services/tutor_providers.py`**

Use the existing timeout, 503, and retry helper. Send a fixed tutor system instruction separately from student messages; include review context only when non-None, label it as untrusted study context, and instruct the model to teach any academic topic accurately and step by step. Preserve user/assistant roles for OpenAI Responses input and map assistant to model in Gemini contents. Parse non-empty plain text from each provider current response format. Generalize provider failure wording so errors do not refer only to lesson; retain safe logs that include exception class only. Never log request messages, context, keys, or raw provider payloads; raise TutorProviderError instead of returning fallback text.

- [ ] **Step 4: Run the provider tests**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: all existing lesson adapter tests and new chat adapter tests pass without network calls.

---


