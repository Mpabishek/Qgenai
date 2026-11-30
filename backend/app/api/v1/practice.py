import logging
import time
from datetime import datetime, timezone
from typing import Any, Literal, cast

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app.core.supabase import supabase
from app.core.user_supabase import get_user_supabase


logger = logging.getLogger(__name__)

MAX_ATTEMPT_UPSERT_TRIES = 3
ATTEMPT_UPSERT_RETRY_DELAYS = (0.1, 0.25)

router = APIRouter(
    prefix="/practice",
    tags=["practice"],
)


# ============================================================
# TYPES
# ============================================================

QuestionType = Literal["MCQ"]
ExamCode = Literal["JEE", "NEET", "GATE"]
DifficultyLevel = Literal["Easy", "Medium", "Hard"]


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class PracticeGenerateRequest(BaseModel):
    exam: ExamCode
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=150)
    difficulty: DifficultyLevel
    question_type: QuestionType
    question_count: Literal[1, 5, 10, 15, 20]


class PracticeSessionCreateRequest(BaseModel):
    exam: ExamCode
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=150)
    difficulty: DifficultyLevel
    question_type: QuestionType
    question_count: int = Field(ge=1, le=20)


class PracticeQuestion(BaseModel):
    id: str
    question: str
    options: list[str]
    question_type: QuestionType


class PracticeGenerateResponse(BaseModel):
    exam: str
    subject: str
    topic: str
    difficulty: str
    question_type: QuestionType
    question_count: int
    questions: list[PracticeQuestion]


class PracticeSessionCreateResponse(BaseModel):
    session_id: str
    user_id: str
    question_count: int
    session_status: str


# ============================================================
# SUBMISSION MODELS
# ============================================================

class PracticeAttemptAnswer(BaseModel):
    question_id: str = Field(min_length=1)

    # MCQ only: the selected option text.
    selected_answer_text: str | None = None

    time_taken_seconds: int | None = Field(
        default=None,
        ge=0,
    )


class PracticeSubmitRequest(BaseModel):
    answers: list[PracticeAttemptAnswer] = Field(
        min_length=1,
        max_length=20,
    )


class PracticeQuestionReview(BaseModel):
    question_id: str
    correct_answer: str
    explanation: str
    is_correct: bool


class PracticeSubmitResponse(BaseModel):
    session_id: str
    question_count: int
    answered_count: int
    correct_count: int
    score: int
    percentage: float
    session_status: str
    reviews: list[PracticeQuestionReview] = Field(default_factory=list)


# ============================================================
# AUTH HELPERS
# ============================================================

def get_access_token(
    authorization: str | None,
) -> str:
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header is required.",
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authorization header must use Bearer token.",
        )

    token = authorization.replace("Bearer ", "", 1).strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Access token is missing.",
        )

    return token


def verify_user(access_token: str):
    try:
        user_response = supabase.auth.get_user(access_token)
    except Exception as exc:
        raise HTTPException(
            status_code=401,
            detail=f"Unable to verify user: {str(exc)}",
        )

    if not user_response or not user_response.user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
        )

    return user_response.user


# ============================================================
# MASTER DATA HELPERS
# ============================================================

def get_exam_profile(exam: str):
    response = (
        supabase
        .table("exam_profiles")
        .select("id, exam_code, exam_name")
        .eq("exam_code", exam)
        .eq("active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=400,
            detail=f"Exam profile '{exam}' was not found.",
        )

    return cast(dict[str, Any], response.data[0])


def get_subject(
    exam_profile_id: str,
    subject_name: str,
):
    response = (
        supabase
        .table("exam_subjects")
        .select("id, subject_name")
        .eq("exam_profile_id", exam_profile_id)
        .eq("subject_name", subject_name)
        .eq("active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=400,
            detail=f"Subject '{subject_name}' was not found.",
        )

    return cast(dict[str, Any], response.data[0])


def get_topic(
    exam_profile_id: str,
    exam_subject_id: str,
    topic_name: str,
):
    response = (
        supabase
        .table("topics")
        .select("id, topic_name")
        .eq("exam_profile_id", exam_profile_id)
        .eq("exam_subject_id", exam_subject_id)
        .eq("topic_name", topic_name)
        .eq("active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=400,
            detail=f"Topic '{topic_name}' was not found.",
        )

    return cast(dict[str, Any], response.data[0])


def get_question_type(
    exam_profile_id: str,
    question_type: str,
):
    # This project now supports MCQ only.
    if question_type != "MCQ":
        raise HTTPException(
            status_code=400,
            detail="Only MCQ question type is supported.",
        )

    response = (
        supabase
        .table("exam_question_types")
        .select("id, type_code")
        .eq("exam_profile_id", exam_profile_id)
        .eq("type_code", "MCQ")
        .eq("active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=400,
            detail="MCQ question type was not found for this exam.",
        )

    return cast(dict[str, Any], response.data[0])


def get_difficulty(
    exam_profile_id: str,
    difficulty: str,
):
    difficulty_code = difficulty.upper()

    response = (
        supabase
        .table("exam_difficulty_levels")
        .select("id, difficulty_code")
        .eq("exam_profile_id", exam_profile_id)
        .eq("difficulty_code", difficulty_code)
        .eq("active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=400,
            detail=f"Difficulty '{difficulty}' was not found.",
        )

    return cast(dict[str, Any], response.data[0])


# ============================================================
# QUESTION HELPERS
# ============================================================

def get_correct_options(
    question_row: dict[str, Any],
) -> list[str]:
    options = question_row.get("question_options") or []

    correct_options: list[str] = []

    for option in options:
        if option.get("is_correct") is True:
            option_text = option.get("option_text")

            if option_text is not None:
                correct_options.append(str(option_text).strip())

    return correct_options


def get_single_correct_option(
    question_row: dict[str, Any],
) -> str:
    correct_options = get_correct_options(question_row)

    if len(correct_options) != 1:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Question {question_row.get('id')} must have "
                "exactly one correct MCQ option."
            ),
        )

    return correct_options[0]


def build_question_reviews(
    question_rows: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
) -> list[PracticeQuestionReview]:
    question_map = {
        str(row["id"]): row
        for row in question_rows
    }

    reviews: list[PracticeQuestionReview] = []

    for attempt in attempts:
        question_id = str(attempt["question_id"])
        question_row = question_map.get(question_id)

        if question_row is None:
            continue

        reviews.append(
            PracticeQuestionReview(
                question_id=question_id,
                correct_answer=get_single_correct_option(question_row),
                explanation=str(question_row.get("explanation") or ""),
                is_correct=attempt.get("is_correct") is True,
            )
        )

    return reviews


def load_question_rows_for_attempts(
    exam_profile_id: str,
    attempts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    question_ids = list(
        dict.fromkeys(
            str(attempt["question_id"])
            for attempt in attempts
        )
    )

    if not question_ids:
        return []

    response = (
        supabase
        .table("questions")
        .select(
            """
            id,
            explanation,
            question_options(
                option_order,
                option_text,
                is_correct
            )
            """
        )
        .eq("exam_profile_id", exam_profile_id)
        .in_("id", question_ids)
        .execute()
    )

    return cast(list[dict[str, Any]], response.data or [])


def is_transient_network_error(error: Exception) -> bool:
    transient_types = (
        ConnectionError,
        TimeoutError,
        httpx.NetworkError,
        httpx.TimeoutException,
        httpx.RemoteProtocolError,
    )
    pending: list[BaseException] = [error]
    visited: set[int] = set()

    while pending:
        current = pending.pop()

        if id(current) in visited:
            continue
        visited.add(id(current))

        if isinstance(current, transient_types):
            return True

        if (
            isinstance(current, OSError)
            and getattr(current, "winerror", None)
            in {10053, 10054, 10060}
        ):
            return True

        if current.__cause__ is not None:
            pending.append(current.__cause__)
        if current.__context__ is not None:
            pending.append(current.__context__)

    return False


def upsert_practice_attempts_with_retry(
    user_supabase: Any,
    attempt_rows: list[dict[str, Any]],
) -> None:
    for attempt_number in range(1, MAX_ATTEMPT_UPSERT_TRIES + 1):
        try:
            (
                user_supabase
                .table("practice_attempts")
                .upsert(
                    attempt_rows,
                    on_conflict="practice_session_id,question_id",
                    ignore_duplicates=True,
                )
                .execute()
            )
            return
        except Exception as exc:
            if (
                attempt_number >= MAX_ATTEMPT_UPSERT_TRIES
                or not is_transient_network_error(exc)
            ):
                raise

            retry_delay = ATTEMPT_UPSERT_RETRY_DELAYS[attempt_number - 1]
            logger.warning(
                "Transient network error while saving practice attempts; "
                "retrying (%s/%s, %s).",
                attempt_number,
                MAX_ATTEMPT_UPSERT_TRIES,
                type(exc).__name__,
            )
            time.sleep(retry_delay)


# ============================================================
# GENERATE / FETCH PRACTICE QUESTIONS
# ============================================================

@router.post(
    "/generate",
    response_model=PracticeGenerateResponse,
)
def generate_practice_questions(
    request: PracticeGenerateRequest,
    authorization: str | None = Header(default=None),
):
    access_token = get_access_token(authorization)

    # Verify authenticated user.
    verify_user(access_token)

    # --------------------------------------------------------
    # Resolve master data
    # --------------------------------------------------------

    exam_profile = get_exam_profile(request.exam)

    subject = get_subject(
        exam_profile["id"],
        request.subject,
    )

    topic = get_topic(
        exam_profile["id"],
        subject["id"],
        request.topic,
    )

    question_type = get_question_type(
        exam_profile["id"],
        request.question_type,
    )

    difficulty = get_difficulty(
        exam_profile["id"],
        request.difficulty,
    )

    # --------------------------------------------------------
    # Fetch active MCQ questions
    # --------------------------------------------------------

    try:
        response = (
            supabase
            .table("questions")
            .select(
                """
                id,
                question_text,
                question_options(
                    option_order,
                    option_text
                )
                """
            )
            .eq("exam_profile_id", exam_profile["id"])
            .eq("exam_subject_id", subject["id"])
            .eq("topic_id", topic["id"])
            .eq("question_type_id", question_type["id"])
            .eq("difficulty_level_id", difficulty["id"])
            .eq("active", True)
            .limit(request.question_count)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load practice questions: {str(exc)}",
        )

    rows = cast(list[dict[str, Any]], response.data or [])

    logger.info(
        "Questions returned from database: %s",
        len(rows),
    )

    if not rows:
        raise HTTPException(
            status_code=400,
            detail=(
                "No questions found for the selected criteria. "
                f"exam={request.exam}, "
                f"subject={request.subject}, "
                f"topic={request.topic}, "
                f"difficulty={request.difficulty}, "
                f"question_type={request.question_type}"
            ),
        )

    if len(rows) < request.question_count:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Only {len(rows)} valid questions are available "
                f"for the selected combination. "
                f"Requested {request.question_count}."
            ),
        )

    # --------------------------------------------------------
    # Build response questions
    # --------------------------------------------------------

    questions: list[PracticeQuestion] = []

    for row in rows:
        options_rows = row.get("question_options") or []

        options_rows = sorted(
            options_rows,
            key=lambda option: (
                option.get("option_order")
                if option.get("option_order") is not None
                else 999999
            ),
        )

        options = [
            str(option["option_text"])
            for option in options_rows
            if option.get("option_text") is not None
        ]

        questions.append(
            PracticeQuestion(
                id=str(row["id"]),
                question=str(row["question_text"]),
                options=options,
                question_type="MCQ",
            )
        )

    return PracticeGenerateResponse(
        exam=request.exam,
        subject=request.subject,
        topic=request.topic,
        difficulty=request.difficulty,
        question_type="MCQ",
        question_count=len(questions),
        questions=questions,
    )


# ============================================================
# CREATE PRACTICE SESSION
# ============================================================

@router.post(
    "/sessions",
    response_model=PracticeSessionCreateResponse,
)
def create_practice_session(
    request: PracticeSessionCreateRequest,
    authorization: str | None = Header(default=None),
):
    access_token = get_access_token(authorization)

    user = verify_user(access_token)

    user_supabase = get_user_supabase(access_token)

    # --------------------------------------------------------
    # Resolve master data
    # --------------------------------------------------------

    exam_profile = get_exam_profile(request.exam)

    subject = get_subject(
        exam_profile["id"],
        request.subject,
    )

    topic = get_topic(
        exam_profile["id"],
        subject["id"],
        request.topic,
    )

    question_type = get_question_type(
        exam_profile["id"],
        request.question_type,
    )

    difficulty = get_difficulty(
        exam_profile["id"],
        request.difficulty,
    )

    # --------------------------------------------------------
    # Create session
    # --------------------------------------------------------

    now = datetime.now(timezone.utc).isoformat()

    payload = {
        "user_id": user.id,
        "exam_profile_id": exam_profile["id"],
        "exam_subject_id": subject["id"],
        "topic_id": topic["id"],
        "requested_question_type_id": question_type["id"],
        "requested_difficulty_level_id": difficulty["id"],
        "question_count": request.question_count,
        "session_status": "in_progress",
        "updated_at": now,
    }

    try:
        response = (
            user_supabase
            .table("practice_sessions")
            .insert(payload)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to create practice session: {str(exc)}",
        )

    if not response.data:
        raise HTTPException(
            status_code=500,
            detail="Practice session was not created.",
        )

    session = cast(dict[str, Any], response.data[0])

    return PracticeSessionCreateResponse(
        session_id=str(session["id"]),
        user_id=str(user.id),
        question_count=request.question_count,
        session_status="in_progress",
    )


# ============================================================
# SUBMIT PRACTICE SESSION
# ============================================================

@router.post(
    "/sessions/{session_id}/submit",
    response_model=PracticeSubmitResponse,
)
def submit_practice_session(
    session_id: str,
    request: PracticeSubmitRequest,
    authorization: str | None = Header(default=None),
):
    access_token = get_access_token(authorization)

    user = verify_user(access_token)

    user_supabase = get_user_supabase(access_token)

    # --------------------------------------------------------
    # Fetch session
    # --------------------------------------------------------

    try:
        session_response = (
            user_supabase
            .table("practice_sessions")
            .select(
                """
                id,
                user_id,
                exam_profile_id,
                question_count,
                session_status
                """
            )
            .eq("id", session_id)
            .eq("user_id", user.id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load practice session: {str(exc)}",
        )

    if not session_response.data:
        raise HTTPException(
            status_code=404,
            detail="Practice session not found.",
        )

    session = cast(dict[str, Any], session_response.data[0])

    expected_count = int(session["question_count"])
    session_status = str(session["session_status"])

    # --------------------------------------------------------
    # Idempotency
    # --------------------------------------------------------

    if session_status != "in_progress":
        try:
            existing_attempts_response = (
                user_supabase
                .table("practice_attempts")
                .select(
                    "question_id, selected_answer_text, is_correct"
                )
                .eq("practice_session_id", session_id)
                .execute()
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Unable to load existing practice attempts: "
                    f"{str(exc)}"
                ),
            )

        existing_attempts = cast(
            list[dict[str, Any]],
            existing_attempts_response.data or [],
        )

        try:
            existing_question_rows = load_question_rows_for_attempts(
                str(session["exam_profile_id"]),
                existing_attempts,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Unable to load question review data: {str(exc)}",
            )

        answered_count = sum(
            1
            for attempt in existing_attempts
            if (
                attempt.get("selected_answer_text") is not None
                and str(
                    attempt.get("selected_answer_text")
                ).strip() != ""
            )
        )

        correct_count = sum(
            1
            for attempt in existing_attempts
            if attempt.get("is_correct") is True
        )

        percentage = (
            round((correct_count / expected_count) * 100, 2)
            if expected_count > 0
            else 0.0
        )

        return PracticeSubmitResponse(
            session_id=session_id,
            question_count=expected_count,
            answered_count=answered_count,
            correct_count=correct_count,
            score=correct_count,
            percentage=percentage,
            session_status=session_status,
            reviews=build_question_reviews(
                existing_question_rows,
                existing_attempts,
            ),
        )

    # --------------------------------------------------------
    # Validate submitted question IDs
    # --------------------------------------------------------

    question_ids = [
        str(answer.question_id)
        for answer in request.answers
    ]

    if len(question_ids) != len(set(question_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate question IDs were submitted.",
        )

    if len(question_ids) > expected_count:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Cannot submit {len(question_ids)} answers "
                f"for a {expected_count}-question session."
            ),
        )

    # --------------------------------------------------------
    # Fetch trusted question data for grading
    # --------------------------------------------------------

    try:
        questions_response = (
            supabase
            .table("questions")
            .select(
                """
                id,
                question_type_id,
                answer_key,
                explanation,
                question_options(
                    option_order,
                    option_text,
                    is_correct
                )
                """
            )
            .eq(
                "exam_profile_id",
                session["exam_profile_id"],
            )
            .in_("id", question_ids)
            .eq("active", True)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load questions: {str(exc)}",
        )

    question_rows = cast(
        list[dict[str, Any]],
        questions_response.data or [],
    )

    question_map = {
        str(row["id"]): row
        for row in question_rows
    }

    missing_question_ids = [
        question_id
        for question_id in question_ids
        if question_id not in question_map
    ]

    if missing_question_ids:
        raise HTTPException(
            status_code=400,
            detail=(
                "One or more submitted questions are invalid "
                "for this practice session."
            ),
        )

    # --------------------------------------------------------
    # Grade MCQ answers only
    # --------------------------------------------------------

    attempt_rows: list[dict[str, Any]] = []

    for submitted_answer in request.answers:
        question_id = str(submitted_answer.question_id)
        question_row = question_map[question_id]

        selected_answer = submitted_answer.selected_answer_text

        if selected_answer is None:
            # The database check requires one answer field to be non-NULL.
            # Empty text records a skipped question and is excluded from
            # answered_count below.
            selected_answer = ""
            is_correct = False
        else:
            selected_answer = selected_answer.strip()

            if not selected_answer:
                selected_answer = ""
                is_correct = False
            else:
                correct_options = get_correct_options(
                    question_row
                )

                # MCQ must have exactly one correct option.
                if len(correct_options) != 1:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            f"Question {question_id} does not have "
                            "exactly one correct MCQ answer."
                        ),
                    )

                is_correct = (
                    selected_answer == correct_options[0]
                )

        attempt_rows.append(
            {
                "practice_session_id": session_id,
                "user_id": user.id,
                "exam_profile_id": session["exam_profile_id"],
                "question_id": question_id,
                "selected_option_id": None,
                "selected_answer_text": selected_answer,
                "is_correct": is_correct,
                "time_taken_seconds": (
                    submitted_answer.time_taken_seconds
                ),
            }
        )

    # --------------------------------------------------------
    # Save attempts
    # --------------------------------------------------------

    try:
        upsert_practice_attempts_with_retry(
            user_supabase,
            attempt_rows,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to save practice attempts: {str(exc)}",
        )

    # --------------------------------------------------------
    # Read saved attempts
    # --------------------------------------------------------

    try:
        final_attempts_response = (
            user_supabase
            .table("practice_attempts")
            .select(
                "question_id, selected_answer_text, is_correct"
            )
            .eq(
                "practice_session_id",
                session_id,
            )
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to read saved practice attempts: "
                f"{str(exc)}"
            ),
        )

    final_attempts = cast(
        list[dict[str, Any]],
        final_attempts_response.data or [],
    )

    answered_count = sum(
        1
        for attempt in final_attempts
        if (
            attempt.get("selected_answer_text") is not None
            and str(
                attempt.get("selected_answer_text")
            ).strip() != ""
        )
    )

    correct_count = sum(
        1
        for attempt in final_attempts
        if attempt.get("is_correct") is True
    )

    percentage = (
        round(
            (correct_count / expected_count) * 100,
            2,
        )
        if expected_count > 0
        else 0.0
    )

    # --------------------------------------------------------
    # Mark session completed
    # --------------------------------------------------------

    now = datetime.now(timezone.utc).isoformat()

    try:
        session_update_response = (
            user_supabase
            .table("practice_sessions")
            .update(
                {
                    "session_status": "completed",
                    "updated_at": now,
                }
            )
            .eq("id", session_id)
            .eq("user_id", user.id)
            .eq("session_status", "in_progress")
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to complete practice session: "
                f"{str(exc)}"
            ),
        )

    final_status = "completed"

    # If another request completed it first, read the actual status.
    if not session_update_response.data:
        final_session_response = (
            user_supabase
            .table("practice_sessions")
            .select("session_status")
            .eq("id", session_id)
            .eq("user_id", user.id)
            .limit(1)
            .execute()
        )

        if final_session_response.data:
            final_session = cast(
                dict[str, Any],
                final_session_response.data[0],
            )
            final_status = str(
                final_session["session_status"]
            )

    return PracticeSubmitResponse(
        session_id=session_id,
        question_count=expected_count,
        answered_count=answered_count,
        correct_count=correct_count,
        score=correct_count,
        percentage=percentage,
        session_status=final_status,
        reviews=build_question_reviews(
            question_rows,
            final_attempts,
        ),
    )

