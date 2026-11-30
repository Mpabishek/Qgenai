"""Authenticated AI Tutor overview and lesson endpoints."""

import json
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.api.v1.practice import get_access_token, verify_user
from app.core.config import settings
from app.core.trusted_supabase import get_trusted_supabase
from app.core.user_supabase import get_user_supabase
from app.services.tutor import load_topic_tutor_context, load_user_tutor_overview
from app.services.tutor_providers import (
    MAX_TUTOR_REVIEW_CONTEXT_CHARS,
    ProviderConfig,
    TutorProviderError,
    generate_tutor_chat_reply,
    generate_tutor_lesson,
    get_provider_status,
)


router = APIRouter(prefix="/tutor", tags=["tutor"])


class TutorLessonRequest(BaseModel):
    topic_id: str = Field(min_length=1, max_length=100)


class TutorChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content", mode="before")
    @classmethod
    def trim_content(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class TutorChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str | None = Field(default=None, max_length=160)
    review_topic_id: UUID | None = None
    messages: list[TutorChatMessage] = Field(min_length=1, max_length=12)

    @field_validator("topic", mode="before")
    @classmethod
    def trim_topic(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        return value.strip() or None

    @model_validator(mode="after")
    def validate_conversation(self) -> "TutorChatRequest":
        if self.review_topic_id is None and not self.topic:
            raise ValueError("A topic is required for a free-topic chat.")

        for index, message in enumerate(self.messages):
            expected_role = "user" if index % 2 == 0 else "assistant"
            if message.role != expected_role:
                raise ValueError("Messages must alternate from user and end with a user message.")
        if self.messages[-1].role != "user":
            raise ValueError("The final message must be from the user.")

        if sum(len(message.content) for message in self.messages) > 10_000:
            raise ValueError("The conversation is too long. Start a new topic and try again.")
        return self


def _provider_config() -> ProviderConfig:
    provider = str(settings.tutor_provider or "disabled").strip().lower()
    if provider == "openai":
        return ProviderConfig(
            provider,
            str(settings.openai_api_key or ""),
            str(settings.openai_model or ""),
        )
    if provider == "gemini":
        return ProviderConfig(
            provider,
            str(settings.gemini_api_key or ""),
            str(settings.gemini_model or ""),
        )
    if provider == "groq":
        return ProviderConfig(
            provider,
            str(settings.groq_api_key or ""),
            str(settings.groq_model or ""),
        )
    if provider == "mistral":
        return ProviderConfig(
            provider,
            str(settings.mistral_api_key or ""),
            str(settings.mistral_model or ""),
        )
    return ProviderConfig(provider or "disabled", "", "")


def _provider_status_payload() -> dict[str, Any]:
    status = get_provider_status(_provider_config())
    return {
        "provider": status.provider,
        "configured": status.configured,
        "missing_settings": list(status.missing_settings),
    }


@router.get("/overview")
def get_tutor_overview(
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    access_token = get_access_token(authorization)
    user = verify_user(access_token)
    user_client = get_user_supabase(access_token)
    provider_status = get_provider_status(_provider_config())

    try:
        overview = load_user_tutor_overview(
            user_client,
            get_trusted_supabase,
            str(user.id),
            provider_status,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to load tutor insights.",
        ) from exc
    overview["provider_status"] = _provider_status_payload()
    return overview


@router.post("/lesson")
async def create_tutor_lesson(
    request: TutorLessonRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    access_token = get_access_token(authorization)
    user = verify_user(access_token)
    provider_config = _provider_config()
    provider_status = get_provider_status(provider_config)
    if not provider_status.configured:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "provider_setup_required",
                "provider": provider_status.provider,
                "missing_settings": list(provider_status.missing_settings),
            },
        )
    user_client = get_user_supabase(access_token)
    try:
        context = load_topic_tutor_context(
            user_client,
            get_trusted_supabase,
            str(user.id),
            request.topic_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to load completed practice mistakes for this topic.",
        ) from exc

    if not context:
        raise HTTPException(
            status_code=404,
            detail="No completed MCQ mistakes were found for this topic.",
        )


    try:
        lesson = await generate_tutor_lesson(context, provider_config)
    except TutorProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc

    return {
        "topic": {
            "exam": context["exam"],
            "subject": context["subject"],
            "topic": context["topic"],
        },
        "lesson": lesson.model_dump(),
        "practice_preset": context["practice_preset"],
    }


def _verified_chat_context(context: dict[str, Any]) -> dict[str, Any]:
    """Pass a bounded projection of educational fields from owned review context."""
    max_field_chars = 2_000
    truncation_marker = " …[truncated]"

    def bounded_text(value: Any, limit: int = max_field_chars) -> str | None:
        return value[:limit] if isinstance(value, str) else None

    mistake_fields = (
        "question",
        "options",
        "selected_answer",
        "correct_answer",
        "explanation",
        "was_unanswered",
        "difficulty",
    )
    mistakes = context.get("mistakes")
    bounded = {
        field: bounded_text(context.get(field), 200)
        for field in ("exam", "subject", "topic")
        if isinstance(context.get(field), str)
    }
    bounded["mistakes"] = []
    if isinstance(mistakes, list):
        for mistake in mistakes[:5]:
            if not isinstance(mistake, dict):
                continue
            selected = {}
            for field in mistake_fields:
                value = mistake.get(field)
                if field == "options" and isinstance(value, list):
                    selected[field] = [
                        text
                        for option in value[:8]
                        if (text := bounded_text(option)) is not None
                    ]
                elif field == "was_unanswered" and isinstance(value, bool):
                    selected[field] = value
                elif field != "options" and field != "was_unanswered":
                    text = bounded_text(value)
                    if text is not None:
                        selected[field] = text
            bounded["mistakes"].append(selected)

    def text_references(value: Any):
        if isinstance(value, dict):
            for key, child in value.items():
                if isinstance(child, str):
                    yield value, key, child
                else:
                    yield from text_references(child)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                if isinstance(child, str):
                    yield value, index, child
                else:
                    yield from text_references(child)

    def serialized_length() -> int:
        return len(json.dumps(bounded, ensure_ascii=False, separators=(",", ":")))

    while serialized_length() > MAX_TUTOR_REVIEW_CONTEXT_CHARS:
        references = [ref for ref in text_references(bounded) if len(ref[2]) > 64]
        if not references:
            if bounded["mistakes"]:
                bounded["mistakes"].pop()
                continue
            break
        container, key, current = max(references, key=lambda ref: len(ref[2]))
        prefix = current.removesuffix(truncation_marker).rstrip()
        cut = max(128, serialized_length() - MAX_TUTOR_REVIEW_CONTEXT_CHARS)
        keep = max(0, len(prefix) - cut)
        container[key] = prefix[:keep].rstrip() + truncation_marker

    return bounded


@router.post("/chat")
async def create_tutor_chat(
    request: TutorChatRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    access_token = get_access_token(authorization)
    user = verify_user(access_token)

    provider_config = _provider_config()
    provider_status = get_provider_status(provider_config)
    if not provider_status.configured:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "provider_setup_required",
                "provider": provider_status.provider,
                "missing_settings": list(provider_status.missing_settings),
            },
        )

    review_context = None
    if request.review_topic_id is not None:
        user_client = get_user_supabase(access_token)
        try:
            loaded_context = load_topic_tutor_context(
                user_client,
                get_trusted_supabase,
                str(user.id),
                str(request.review_topic_id),
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail="Unable to load completed practice mistakes for this topic.",
            ) from exc

        if not loaded_context or not loaded_context.get("mistakes"):
            raise HTTPException(
                status_code=404,
                detail="No completed MCQ mistakes were found for this topic.",
            )
        review_context = _verified_chat_context(loaded_context)
        if not review_context["mistakes"]:
            raise HTTPException(
                status_code=404,
                detail="No completed MCQ mistakes were found for this topic.",
            )
        topic = " · ".join(
            str(loaded_context.get(field) or "").strip()
            for field in ("exam", "subject", "topic")
            if str(loaded_context.get(field) or "").strip()
        )
    else:
        topic = request.topic or ""

    messages = [message.model_dump() for message in request.messages]
    try:
        reply = await generate_tutor_chat_reply(
            topic,
            messages,
            review_context,
            provider_config,
        )
    except TutorProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc

    return {"topic": topic, "reply": reply}
