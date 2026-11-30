"""User-scoped practice analysis and trusted question context for AI Tutor."""

from collections import defaultdict
from typing import Any, Callable

from supabase import Client

from app.services.tutor_providers import ProviderStatus


SUPPORTED_EXAMS = {"JEE", "NEET", "GATE"}
SUPPORTED_DIFFICULTIES = {"Easy", "Medium", "Hard"}
LESSON_MISTAKE_LIMIT = 5


TrustedClientSource = Client | Callable[[], Client]


def _get_trusted_client(source: TrustedClientSource) -> Client:
    return source() if callable(source) else source


def _response_rows(query: Any) -> list[dict[str, Any]]:
    response = query.execute()
    return list(response.data or [])


def _fetch_by_ids(
    client: Client,
    table_name: str,
    fields: str,
    ids: set[str],
) -> list[dict[str, Any]]:
    if not ids:
        return []
    return _response_rows(
        client.table(table_name)
        .select(fields)
        .in_("id", sorted(ids))
    )


def _resolve_supported_sessions(
    trusted_client: Client,
    sessions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    completed = [
        row
        for row in sessions
        if row.get("session_status") == "completed"
        and row.get("exam_profile_id")
        and row.get("requested_question_type_id")
    ]
    if not completed:
        return []

    profile_rows = _fetch_by_ids(
        trusted_client,
        "exam_profiles",
        "id,exam_code,exam_name",
        {str(row["exam_profile_id"]) for row in completed},
    )
    type_rows = _fetch_by_ids(
        trusted_client,
        "exam_question_types",
        "id,type_code",
        {str(row["requested_question_type_id"]) for row in completed},
    )
    profile_map = {str(row["id"]): row for row in profile_rows}
    type_map = {str(row["id"]): row for row in type_rows}

    supported = []
    for row in completed:
        profile = profile_map.get(str(row["exam_profile_id"]))
        question_type = type_map.get(str(row["requested_question_type_id"]))
        exam_code = str((profile or {}).get("exam_code") or "").upper()
        type_code = str((question_type or {}).get("type_code") or "").upper()
        if exam_code not in SUPPORTED_EXAMS or type_code != "MCQ":
            continue
        supported.append(
            {
                **row,
                "exam_code": exam_code,
                "exam_name": (profile or {}).get("exam_name") or exam_code,
                "requested_question_type_code": type_code,
            }
        )
    return supported


def _load_user_attempts(
    user_client: Client,
    user_id: str,
    sessions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    session_ids = {str(row["id"]) for row in sessions if row.get("id")}
    if not session_ids:
        return []
    rows = _response_rows(
        user_client.table("practice_attempts")
        .select(
            "id,practice_session_id,user_id,exam_profile_id,question_id,"
            "selected_option_id,selected_answer_text,is_correct,answered_at,created_at"
        )
        .eq("user_id", user_id)
        .in_("practice_session_id", sorted(session_ids))
    )
    return [row for row in rows if str(row.get("user_id")) == str(user_id)]


def _load_question_metadata(
    trusted_client: Client,
    attempts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    question_ids = {
        str(row["question_id"])
        for row in attempts
        if row.get("question_id")
    }
    return _fetch_by_ids(
        trusted_client,
        "questions",
        "id,exam_profile_id,exam_subject_id,topic_id,question_type_id,difficulty_level_id",
        question_ids,
    )


def _enrich_attempts(
    trusted_client: Client,
    sessions: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    question_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    session_map = {str(row["id"]): row for row in sessions if row.get("id")}
    question_map = {str(row["id"]): row for row in question_rows if row.get("id")}
    questions = list(question_map.values())
    subject_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(
            trusted_client,
            "exam_subjects",
            "id,subject_name",
            {str(row["exam_subject_id"]) for row in questions if row.get("exam_subject_id")},
        )
    }
    topic_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(
            trusted_client,
            "topics",
            "id,topic_name",
            {str(row["topic_id"]) for row in questions if row.get("topic_id")},
        )
    }
    difficulty_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(
            trusted_client,
            "exam_difficulty_levels",
            "id,difficulty_code,display_name",
            {str(row["difficulty_level_id"]) for row in questions if row.get("difficulty_level_id")},
        )
    }
    type_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(
            trusted_client,
            "exam_question_types",
            "id,type_code",
            {str(row["question_type_id"]) for row in questions if row.get("question_type_id")},
        )
    }

    enriched = []
    for attempt in attempts:
        session = session_map.get(str(attempt.get("practice_session_id")))
        question = question_map.get(str(attempt.get("question_id")))
        if not session or not question:
            continue
        if str(question.get("exam_profile_id")) != str(session.get("exam_profile_id")):
            continue
        question_type = type_map.get(str(question.get("question_type_id")))
        if str((question_type or {}).get("type_code") or "").upper() != "MCQ":
            continue
        subject = subject_map.get(str(question.get("exam_subject_id")))
        topic = topic_map.get(str(question.get("topic_id")))
        difficulty = difficulty_map.get(str(question.get("difficulty_level_id")))
        difficulty_label = (difficulty or {}).get("display_name") or (
            str((difficulty or {}).get("difficulty_code") or "").title()
        )
        enriched.append(
            {
                **attempt,
                "exam_profile_id": session.get("exam_profile_id"),
                "exam_code": session.get("exam_code"),
                "exam_name": session.get("exam_name"),
                "exam_subject_id": question.get("exam_subject_id"),
                "subject_name": (subject or {}).get("subject_name") or "",
                "topic_id": question.get("topic_id"),
                "topic_name": (topic or {}).get("topic_name") or "",
                "question_type_code": "MCQ",
                "difficulty": difficulty_label,
            }
        )
    return enriched


def _status_dict(provider_status: ProviderStatus | dict[str, Any]) -> dict[str, Any]:
    if isinstance(provider_status, dict):
        return {
            "provider": provider_status.get("provider", "disabled"),
            "configured": bool(provider_status.get("configured")),
            "missing_settings": list(provider_status.get("missing_settings") or []),
        }
    return {
        "provider": provider_status.provider,
        "configured": provider_status.configured,
        "missing_settings": list(provider_status.missing_settings),
    }


def _difficulty_for_preset(value: Any) -> str | None:
    normalized = str(value or "").strip().lower()
    return next(
        (difficulty for difficulty in SUPPORTED_DIFFICULTIES if difficulty.lower() == normalized),
        None,
    )


def build_tutor_overview(
    sessions: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    provider_status: ProviderStatus,
    *,
    total_attempts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    session_map = {
        str(row["id"]): row
        for row in sessions
        if row.get("id")
        and row.get("session_status") == "completed"
        and str(row.get("exam_code") or "").upper() in SUPPORTED_EXAMS
        and str(row.get("requested_question_type_code") or "").upper() == "MCQ"
    }
    topic_stats: dict[tuple[str, str, str], dict[str, Any]] = {}

    for attempt in attempts:
        session = session_map.get(str(attempt.get("practice_session_id")))
        if not session:
            continue
        if attempt.get("question_type_code", "MCQ") != "MCQ":
            continue
        topic_id = str(attempt.get("topic_id") or session.get("topic_id") or "")
        subject_id = str(
            attempt.get("exam_subject_id") or session.get("exam_subject_id") or ""
        )
        if not topic_id or not subject_id:
            continue
        exam_code = str(attempt.get("exam_code") or session.get("exam_code") or "").upper()
        subject_name = attempt.get("subject_name") or session.get("subject_name") or ""
        topic_name = attempt.get("topic_name") or session.get("topic_name") or ""
        key = (exam_code, subject_id, topic_id)
        stats = topic_stats.setdefault(
            key,
            {
                "topic_id": topic_id,
                "exam": exam_code,
                "subject": subject_name,
                "topic": topic_name,
                "attempts": 0,
                "answered": 0,
                "correct": 0,
                "incorrect": 0,
                "unanswered": 0,
                "_misses": [],
            },
        )
        stats["attempts"] += 1
        selected_answer = attempt.get("selected_answer_text")
        answered = attempt.get("selected_option_id") is not None or bool(
            str(selected_answer or "").strip()
        )
        if not answered:
            stats["unanswered"] += 1
            stats["_misses"].append((attempt, session))
        elif attempt.get("is_correct") is True:
            stats["answered"] += 1
            stats["correct"] += 1
        else:
            stats["answered"] += 1
            stats["incorrect"] += 1
            stats["_misses"].append((attempt, session))

    topic_rows = []
    for stats in topic_stats.values():
        miss_count = stats["incorrect"] + stats["unanswered"]
        if not miss_count:
            continue
        total = stats["attempts"]
        answered = stats["answered"]
        miss_attempts = sorted(
            stats.pop("_misses"),
            key=lambda pair: str(
                pair[0].get("answered_at")
                or pair[0].get("created_at")
                or pair[1].get("completed_at")
                or pair[1].get("started_at")
                or ""
            ),
            reverse=True,
        )
        most_recent_miss = miss_attempts[0][0]
        difficulty = _difficulty_for_preset(
            most_recent_miss.get("difficulty")
            or miss_attempts[0][1].get("requested_difficulty")
        )
        preset = None
        if difficulty:
            preset = {
                "exam": stats["exam"],
                "subject": stats["subject"],
                "topic": stats["topic"],
                "difficulty": difficulty,
                "question_type": "MCQ",
                "question_count": 5,
            }
        topic_rows.append(
            {
                **stats,
                "accuracy": stats["correct"] / answered if answered else None,
                "miss_rate": miss_count / total if total else 0.0,
                "early_signal": total < 3,
                "practice_preset": preset,
            }
        )

    topic_rows.sort(
        key=lambda row: (
            -row["miss_rate"],
            -(row["incorrect"] + row["unanswered"]),
            row["exam"],
            row["subject"],
            row["topic_id"],
        )
    )
    topic_rows = topic_rows[:10]

    totals = {
        "attempts": 0,
        "answered": 0,
        "correct": 0,
        "incorrect": 0,
        "unanswered": 0,
    }
    for attempt in attempts if total_attempts is None else total_attempts:
        if str(attempt.get("practice_session_id")) not in session_map:
            continue
        totals["attempts"] += 1
        selected_answer = attempt.get("selected_answer_text")
        answered = attempt.get("selected_option_id") is not None or bool(
            str(selected_answer or "").strip()
        )
        if not answered:
            totals["unanswered"] += 1
        elif attempt.get("is_correct") is True:
            totals["answered"] += 1
            totals["correct"] += 1
        else:
            totals["answered"] += 1
            totals["incorrect"] += 1
    totals["accuracy"] = (
        totals["correct"] / totals["answered"] if totals["answered"] else None
    )
    return {
        "has_history": totals["attempts"] > 0,
        "totals": totals,
        "topics": topic_rows,
        "provider_status": _status_dict(provider_status),
    }


def load_user_tutor_overview(
    user_client: Client,
    trusted_client: TrustedClientSource,
    user_id: str,
    provider_status: ProviderStatus,
) -> dict[str, Any]:
    session_rows = _response_rows(
        user_client.table("practice_sessions")
        .select(
            "id,user_id,exam_profile_id,exam_subject_id,topic_id,"
            "requested_question_type_id,requested_difficulty_level_id,"
            "question_count,session_status,started_at,completed_at"
        )
        .eq("user_id", user_id)
    )
    owned_sessions = [
        row
        for row in session_rows
        if str(row.get("user_id")) == str(user_id)
        and row.get("session_status") == "completed"
        and row.get("exam_profile_id")
        and row.get("requested_question_type_id")
    ]
    if not owned_sessions:
        return build_tutor_overview([], [], provider_status)

    attempts = _load_user_attempts(user_client, user_id, owned_sessions)
    if not attempts:
        return build_tutor_overview([], [], provider_status)

    trusted_client = _get_trusted_client(trusted_client)
    sessions = _resolve_supported_sessions(trusted_client, owned_sessions)
    if not sessions:
        return build_tutor_overview([], [], provider_status)
    supported_session_ids = {str(row["id"]) for row in sessions if row.get("id")}
    attempts = [
        row
        for row in attempts
        if str(row.get("practice_session_id")) in supported_session_ids
    ]
    if not attempts:
        return build_tutor_overview(sessions, [], provider_status)

    question_rows = _load_question_metadata(trusted_client, attempts)
    enriched_attempts = _enrich_attempts(
        trusted_client,
        sessions,
        attempts,
        question_rows,
    )
    subject_ids = {
        str(row["exam_subject_id"])
        for row in sessions
        if row.get("exam_subject_id")
    } | {str(row["exam_subject_id"]) for row in enriched_attempts if row.get("exam_subject_id")}
    topic_ids = {
        str(row["topic_id"])
        for row in sessions
        if row.get("topic_id")
    } | {str(row["topic_id"]) for row in enriched_attempts if row.get("topic_id")}
    subject_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(trusted_client, "exam_subjects", "id,subject_name", subject_ids)
    }
    topic_map = {
        str(row["id"]): row
        for row in _fetch_by_ids(trusted_client, "topics", "id,topic_name", topic_ids)
    }
    enriched_sessions = [
        {
            **row,
            "subject_name": (subject_map.get(str(row.get("exam_subject_id"))) or {}).get("subject_name") or "",
            "topic_name": (topic_map.get(str(row.get("topic_id"))) or {}).get("topic_name") or "",
        }
        for row in sessions
    ]
    return build_tutor_overview(
        enriched_sessions,
        enriched_attempts,
        provider_status,
        total_attempts=attempts,
    )


def load_topic_tutor_context(
    user_client: Client,
    trusted_client: TrustedClientSource,
    user_id: str,
    topic_id: str,
) -> dict[str, Any] | None:
    session_rows = _response_rows(
        user_client.table("practice_sessions")
        .select(
            "id,user_id,exam_profile_id,exam_subject_id,topic_id,"
            "requested_question_type_id,requested_difficulty_level_id,"
            "session_status,started_at,completed_at"
        )
        .eq("user_id", user_id)
        .eq("topic_id", topic_id)
        .eq("session_status", "completed")
    )
    owned_sessions = [
        row
        for row in session_rows
        if str(row.get("user_id")) == str(user_id)
        and str(row.get("topic_id")) == str(topic_id)
        and row.get("session_status") == "completed"
    ]
    if not owned_sessions:
        return None

    candidate_sessions = [
        row
        for row in owned_sessions
        if row.get("session_status") == "completed"
        and row.get("exam_profile_id")
        and row.get("requested_question_type_id")
    ]
    if not candidate_sessions:
        return None
    attempts = _load_user_attempts(user_client, user_id, candidate_sessions)
    mistakes = [row for row in attempts if row.get("is_correct") is not True]
    if not mistakes:
        return None

    trusted_client = _get_trusted_client(trusted_client)
    sessions = _resolve_supported_sessions(trusted_client, candidate_sessions)
    if not sessions:
        return None
    supported_session_ids = {str(row["id"]) for row in sessions if row.get("id")}
    mistakes = [
        row
        for row in mistakes
        if str(row.get("practice_session_id")) in supported_session_ids
    ]
    if not mistakes:
        return None

    question_metadata = _load_question_metadata(trusted_client, mistakes)
    eligible_metadata = _enrich_attempts(
        trusted_client,
        sessions,
        mistakes,
        question_metadata,
    )
    eligible_by_question = {
        str(row["question_id"]): row
        for row in eligible_metadata
        if str(row.get("topic_id")) == str(topic_id)
    }
    eligible_mistakes = [
        row
        for row in mistakes
        if str(row.get("question_id")) in eligible_by_question
    ]
    if not eligible_mistakes:
        return None

    eligible_mistakes.sort(
        key=lambda row: str(row.get("answered_at") or row.get("created_at") or ""),
        reverse=True,
    )
    latest_mistakes = eligible_mistakes[:LESSON_MISTAKE_LIMIT]
    question_ids = {str(row["question_id"]) for row in latest_mistakes if row.get("question_id")}
    question_rows = _fetch_by_ids(
        trusted_client,
        "questions",
        "id,exam_profile_id,exam_subject_id,topic_id,question_type_id,"
        "difficulty_level_id,question_text,explanation,question_options("
        "option_order,option_text,is_correct)",
        question_ids,
    )
    selected_sessions = {str(row["id"]): row for row in sessions if row.get("id")}
    question_map = {str(row["id"]): row for row in question_rows if row.get("id")}
    valid_questions = []
    for attempt in latest_mistakes:
        question = question_map.get(str(attempt.get("question_id")))
        session = selected_sessions.get(str(attempt.get("practice_session_id")))
        if (
            question
            and session
            and str(question.get("id")) in eligible_by_question
            and str(question.get("topic_id")) == str(topic_id)
            and str(question.get("exam_profile_id")) == str(session.get("exam_profile_id"))
        ):
            valid_questions.append((attempt, question, session))
    if not valid_questions:
        return None

    all_question_attempts = [item[0] for item in valid_questions]
    enriched_attempts = _enrich_attempts(
        trusted_client,
        sessions,
        all_question_attempts,
        [item[1] for item in valid_questions],
    )
    metadata_by_question = {row["question_id"]: row for row in enriched_attempts}

    topic_rows = _fetch_by_ids(trusted_client, "topics", "id,topic_name", {topic_id})
    subject_ids = {str(item[1].get("exam_subject_id")) for item in valid_questions if item[1].get("exam_subject_id")}
    subject_rows = _fetch_by_ids(trusted_client, "exam_subjects", "id,subject_name", subject_ids)
    subject_map = {str(row["id"]): row for row in subject_rows}
    topic_name = (topic_rows[0].get("topic_name") if topic_rows else "") or ""

    context_mistakes = []
    for attempt, question, session in valid_questions:
        options = sorted(
            question.get("question_options") or [],
            key=lambda row: row.get("option_order") or 0,
        )
        correct_options = [
            str(row.get("option_text") or "")
            for row in options
            if row.get("is_correct") is True
        ]
        if len(correct_options) != 1:
            continue
        metadata = metadata_by_question.get(str(attempt.get("question_id")), {})
        difficulty = _difficulty_for_preset(metadata.get("difficulty"))
        context_mistakes.append(
            {
                "question_id": str(question["id"]),
                "question": str(question.get("question_text") or ""),
                "options": [str(row.get("option_text") or "") for row in options],
                "selected_answer": str(attempt.get("selected_answer_text") or "") or None,
                "was_unanswered": not bool(
                    str(attempt.get("selected_answer_text") or "").strip()
                ) and attempt.get("selected_option_id") is None,
                "correct_answer": correct_options[0],
                "explanation": str(question.get("explanation") or ""),
                "difficulty": difficulty,
                "answered_at": attempt.get("answered_at"),
            }
        )
    if not context_mistakes:
        return None

    first_session = valid_questions[0][2]
    subject_name = (subject_map.get(str(first_session.get("exam_subject_id"))) or {}).get("subject_name") or ""
    exam_code = str(first_session.get("exam_code") or "").upper()
    recent_difficulty = context_mistakes[0].get("difficulty") or "Medium"
    return {
        "exam": exam_code,
        "subject": subject_name,
        "topic": topic_name,
        "mistakes": context_mistakes,
        "practice_preset": {
            "exam": exam_code,
            "subject": subject_name,
            "topic": topic_name,
            "difficulty": recent_difficulty,
            "question_type": "MCQ",
            "question_count": 5,
        },
    }
