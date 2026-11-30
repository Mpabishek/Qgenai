import copy
import json
import os
import unittest
from unittest.mock import patch


# Import the API with non-routable test configuration. No Supabase network
# requests are made by these tests; route dependencies are replaced below.
os.environ["SUPABASE_URL"] = "https://qgenai-test.invalid"
os.environ["SUPABASE_PUBLISHABLE_KEY"] = "test-publishable-key"

from app.api.v1 import practice  # noqa: E402


USER = type("User", (), {"id": "user-1"})()
SESSION_ID = "session-1"
QUESTION_ONE = "question-1"
QUESTION_TWO = "question-2"


def question_row(question_id, question_text, answer, explanation):
    options = ["Option A", "Option B"]
    correct_index = 0 if answer == "Option A" else 1
    return {
        "id": question_id,
        "question_text": question_text,
        "explanation": explanation,
        "answer_key": answer,
        "exam_profile_id": "profile-1",
        "exam_subject_id": "subject-1",
        "topic_id": "topic-1",
        "question_type_id": "mcq-1",
        "difficulty_level_id": "easy-1",
        "active": True,
        "question_options": [
            {
                "option_order": index + 1,
                "option_text": option,
                "is_correct": index == correct_index,
            }
            for index, option in enumerate(options)
        ],
    }


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeStore:
    def __init__(self):
        self.questions = [
            question_row(
                QUESTION_ONE,
                "Question one fixture text",
                "Option B",
                "Trusted explanation for question one",
            ),
            question_row(
                QUESTION_TWO,
                "Question two fixture text",
                "Option A",
                "Trusted explanation for question two",
            ),
        ]
        self.session = {
            "id": SESSION_ID,
            "user_id": USER.id,
            "exam_profile_id": "profile-1",
            "question_count": 2,
            "session_status": "in_progress",
        }
        self.attempts = []
        self.upsert_calls = 0
        self.upsert_errors = []
        self.upsert_options = []
        self.question_selects = []

    def client(self, kind):
        return FakeClient(self, kind)


class FakeClient:
    def __init__(self, store, kind):
        self.store = store
        self.kind = kind

    def table(self, name):
        return FakeQuery(self, name)


class FakeQuery:
    def __init__(self, client, table):
        self.client = client
        self.table_name = table
        self.action = None
        self.filters = []
        self.selected_fields = ""
        self.payload = None
        self.options = {}
        self.limit_count = None

    def select(self, fields):
        self.action = "select"
        self.selected_fields = fields
        return self

    def eq(self, field, value):
        self.filters.append((field, "eq", value))
        return self

    def in_(self, field, values):
        self.filters.append((field, "in", values))
        return self

    def limit(self, count):
        self.limit_count = count
        return self

    def upsert(self, payload, **options):
        self.action = "upsert"
        self.payload = payload
        self.options = options
        return self

    def update(self, payload):
        self.action = "update"
        self.payload = payload
        return self

    def _matches(self, row):
        for field, operation, expected in self.filters:
            if operation == "eq" and row.get(field) != expected:
                return False
            if operation == "in" and row.get(field) not in expected:
                return False
        return True

    def execute(self):
        store = self.client.store

        if self.table_name == "questions":
            store.question_selects.append(self.selected_fields)
            rows = [row for row in store.questions if self._matches(row)]
            if self.limit_count is not None:
                rows = rows[: self.limit_count]
            return FakeResponse(copy.deepcopy(rows))

        if self.table_name == "practice_sessions":
            if self.action == "select":
                if self._matches(store.session):
                    return FakeResponse([copy.deepcopy(store.session)])
                return FakeResponse([])

            if self.action == "update":
                if self._matches(store.session):
                    store.session.update(self.payload)
                    return FakeResponse([copy.deepcopy(store.session)])
                return FakeResponse([])

        if self.table_name == "practice_attempts":
            if self.action == "upsert":
                store.upsert_calls += 1
                store.upsert_options.append(self.options)
                if any(
                    submitted.get("selected_option_id") is None
                    and submitted.get("selected_answer_text") is None
                    for submitted in self.payload
                ):
                    raise ValueError(
                        "violates check constraint "
                        "practice_attempts_answer_recorded"
                    )
                pending_error = (
                    store.upsert_errors.pop(0)
                    if store.upsert_errors
                    else None
                )
                if pending_error and not pending_error[1]:
                    raise pending_error[0]
                for submitted in self.payload:
                    exists = any(
                        row["practice_session_id"]
                        == submitted["practice_session_id"]
                        and row["question_id"] == submitted["question_id"]
                        for row in store.attempts
                    )
                    if not exists:
                        store.attempts.append(copy.deepcopy(submitted))
                if pending_error:
                    raise pending_error[0]
                return FakeResponse([])

            if self.action == "select":
                rows = [
                    row
                    for row in store.attempts
                    if self._matches(row)
                ]
                return FakeResponse(copy.deepcopy(rows))

        raise AssertionError(
            f"Unsupported fake query: {self.client.kind} "
            f"{self.table_name} {self.action}"
        )


class PracticeSecurityTests(unittest.TestCase):
    def setUp(self):
        self.store = FakeStore()
        self.request = practice.PracticeGenerateRequest(
            exam="JEE",
            subject="Physics",
            topic="Motion",
            difficulty="Easy",
            question_type="MCQ",
            question_count=1,
        )

    def test_generate_never_exposes_answer_or_explanation(self):
        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(
                practice,
                "get_exam_profile",
                return_value={"id": "profile-1"},
            ),
            patch.object(
                practice,
                "get_subject",
                return_value={"id": "subject-1"},
            ),
            patch.object(
                practice,
                "get_topic",
                return_value={"id": "topic-1"},
            ),
            patch.object(
                practice,
                "get_question_type",
                return_value={"id": "mcq-1"},
            ),
            patch.object(
                practice,
                "get_difficulty",
                return_value={"id": "easy-1"},
            ),
            patch.object(
                practice,
                "supabase",
                self.store.client("trusted"),
            ),
        ):
            response = practice.generate_practice_questions(
                self.request,
                authorization="Bearer test-token",
            )

        payload = response.model_dump()
        serialized = json.dumps(payload)
        for forbidden in (
            "correct_answer",
            "answer_key",
            "is_correct",
            "explanation",
            "Trusted explanation",
        ):
            self.assertNotIn(forbidden, serialized)
        self.assertEqual(
            set(payload["questions"][0]),
            {"id", "question", "options", "question_type"},
        )
        self.assertEqual(
            payload["questions"][0]["options"],
            ["Option A", "Option B"],
        )
        self.assertNotIn("answer_key", self.store.question_selects[-1])
        self.assertNotIn("is_correct", self.store.question_selects[-1])
        self.assertNotIn("explanation", self.store.question_selects[-1])

    def test_submit_grades_from_database_and_returns_review(self):
        request = practice.PracticeSubmitRequest.model_validate(
            {
                "answers": [
                    {
                        "question_id": QUESTION_ONE,
                        "selected_answer_text": "Option A",
                        # A client-supplied key must have no grading effect.
                        "correct_answer": "Option A",
                    },
                    {
                        "question_id": QUESTION_TWO,
                        "selected_answer_text": "Option A",
                        "correct_answer": "Option B",
                    },
                ]
            }
        )

        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(
                practice,
                "get_user_supabase",
                return_value=self.store.client("user"),
            ),
            patch.object(
                practice,
                "supabase",
                self.store.client("trusted"),
            ),
        ):
            response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )

        self.assertEqual(response.correct_count, 1)
        self.assertEqual(response.answered_count, 2)
        self.assertEqual(response.percentage, 50.0)
        reviews = {review.question_id: review for review in response.reviews}
        self.assertFalse(reviews[QUESTION_ONE].is_correct)
        self.assertEqual(reviews[QUESTION_ONE].correct_answer, "Option B")
        self.assertEqual(
            reviews[QUESTION_ONE].explanation,
            "Trusted explanation for question one",
        )
        self.assertTrue(reviews[QUESTION_TWO].is_correct)
        self.assertEqual(reviews[QUESTION_TWO].correct_answer, "Option A")
        self.assertEqual(response.session_status, "completed")

    def test_transient_connection_reset_during_upsert_is_retried(self):
        self.store.upsert_errors.append(
            (ConnectionResetError(10054, "connection reset by peer"), True)
        )
        request = practice.PracticeSubmitRequest.model_validate(
            {
                "answers": [
                    {
                        "question_id": QUESTION_ONE,
                        "selected_answer_text": "Option B",
                    },
                    {
                        "question_id": QUESTION_TWO,
                        "selected_answer_text": "Option B",
                    },
                ]
            }
        )

        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(
                practice,
                "get_user_supabase",
                return_value=self.store.client("user"),
            ),
            patch.object(
                practice,
                "supabase",
                self.store.client("trusted"),
            ),
        ):
            response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )

        self.assertEqual(self.store.upsert_calls, 2)
        self.assertEqual(len(self.store.attempts), 2)
        self.assertTrue(
            all(
                options.get("ignore_duplicates") is True
                and options.get("on_conflict")
                == "practice_session_id,question_id"
                for options in self.store.upsert_options
            )
        )
        self.assertEqual(response.correct_count, 1)
        self.assertEqual(response.session_status, "completed")

    def test_non_transient_upsert_error_is_not_retried(self):
        self.store.upsert_errors.append((ValueError("invalid payload"), False))
        request = practice.PracticeSubmitRequest.model_validate(
            {
                "answers": [
                    {
                        "question_id": QUESTION_ONE,
                        "selected_answer_text": "Option B",
                    }
                ]
            }
        )

        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(
                practice,
                "get_user_supabase",
                return_value=self.store.client("user"),
            ),
            patch.object(
                practice,
                "supabase",
                self.store.client("trusted"),
            ),
        ):
            with self.assertRaises(practice.HTTPException) as raised:
                practice.submit_practice_session(
                    SESSION_ID,
                    request,
                    authorization="Bearer test-token",
                )

        self.assertEqual(raised.exception.status_code, 500)
        self.assertEqual(self.store.upsert_calls, 1)

    def test_unanswered_submission_satisfies_constraint_and_keeps_review(self):
        self.store.session["question_count"] = 1
        request = practice.PracticeSubmitRequest.model_validate(
            {"answers": [{"question_id": QUESTION_ONE}]}
        )
        user_client = self.store.client("user")
        trusted_client = self.store.client("trusted")

        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(practice, "get_user_supabase", return_value=user_client),
            patch.object(practice, "supabase", trusted_client),
        ):
            response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )
            duplicate_response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )

        self.assertEqual(self.store.upsert_calls, 1)
        self.assertEqual(self.store.attempts[0]["selected_answer_text"], "")
        self.assertEqual(response.answered_count, 0)
        self.assertEqual(response.correct_count, 0)
        self.assertEqual(len(response.reviews), 1)
        self.assertFalse(response.reviews[0].is_correct)
        self.assertEqual(response.reviews[0].correct_answer, "Option B")
        self.assertEqual(
            duplicate_response.model_dump(),
            response.model_dump(),
        )

    def test_duplicate_submission_returns_saved_review_without_second_write(self):
        request = practice.PracticeSubmitRequest.model_validate(
            {
                "answers": [
                    {
                        "question_id": QUESTION_ONE,
                        "selected_answer_text": "Option B",
                    },
                    {
                        "question_id": QUESTION_TWO,
                        "selected_answer_text": "Option B",
                    },
                ]
            }
        )
        user_client = self.store.client("user")
        trusted_client = self.store.client("trusted")

        with (
            patch.object(practice, "verify_user", return_value=USER),
            patch.object(practice, "get_user_supabase", return_value=user_client),
            patch.object(practice, "supabase", trusted_client),
        ):
            first_response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )
            duplicate_response = practice.submit_practice_session(
                SESSION_ID,
                request,
                authorization="Bearer test-token",
            )

        self.assertEqual(self.store.upsert_calls, 1)
        self.assertEqual(
            duplicate_response.model_dump(),
            first_response.model_dump(),
        )
        self.assertEqual(duplicate_response.correct_count, 1)
        self.assertEqual(len(duplicate_response.reviews), 2)


if __name__ == "__main__":
    unittest.main()
