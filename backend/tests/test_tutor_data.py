import unittest

from app.services.tutor import build_tutor_overview, load_topic_tutor_context
from app.services.tutor_providers import ProviderStatus


DISABLED_PROVIDER = ProviderStatus("disabled", False, ["TUTOR_PROVIDER"])


def session(
    session_id,
    *,
    exam="JEE",
    subject="Physics",
    subject_id="subject-1",
    topic="Motion",
    topic_id="topic-1",
    status="completed",
    question_type="MCQ",
):
    return {
        "id": session_id,
        "user_id": "user-1",
        "exam_profile_id": f"profile-{exam}",
        "exam_code": exam,
        "exam_name": exam,
        "exam_subject_id": subject_id,
        "subject_name": subject,
        "topic_id": topic_id,
        "topic_name": topic,
        "session_status": status,
        "requested_question_type_code": question_type,
    }


def attempt(session_id, question_id, answer, is_correct, at, difficulty="Easy"):
    return {
        "practice_session_id": session_id,
        "user_id": "user-1",
        "question_id": question_id,
        "selected_answer_text": answer,
        "selected_option_id": None,
        "is_correct": is_correct,
        "answered_at": at,
        "difficulty": difficulty,
    }


class TutorOverviewTests(unittest.TestCase):
    def test_accuracy_excludes_skips_and_miss_rate_includes_them(self):
        sessions = [session("s1")]
        attempts = [
            attempt("s1", "q1", "B", False, "2026-10-01T10:00:00Z", "Easy"),
            attempt("s1", "q2", "", False, "2026-10-01T11:00:00Z", "Hard"),
            attempt("s1", "q3", "A", True, "2026-10-01T12:00:00Z", "Medium"),
        ]

        overview = build_tutor_overview(sessions, attempts, DISABLED_PROVIDER)

        topic = overview["topics"][0]
        self.assertEqual(
            {key: topic[key] for key in ("attempts", "answered", "correct", "incorrect", "unanswered")},
            {"attempts": 3, "answered": 2, "correct": 1, "incorrect": 1, "unanswered": 1},
        )
        self.assertEqual(topic["accuracy"], 0.5)
        self.assertAlmostEqual(topic["miss_rate"], 2 / 3)
        self.assertFalse(topic["early_signal"])
        self.assertEqual(topic["practice_preset"]["difficulty"], "Hard")
        self.assertEqual(topic["practice_preset"]["question_type"], "MCQ")
        self.assertEqual(topic["practice_preset"]["question_count"], 5)
        self.assertEqual(overview["totals"]["unanswered"], 1)

    def test_empty_history_has_zero_counts_without_invented_accuracy(self):
        overview = build_tutor_overview([], [], DISABLED_PROVIDER)

        self.assertFalse(overview["has_history"])
        self.assertEqual(overview["totals"]["attempts"], 0)
        self.assertEqual(overview["totals"]["incorrect"], 0)
        self.assertEqual(overview["totals"]["unanswered"], 0)
        self.assertIsNone(overview["totals"]["accuracy"])
        self.assertEqual(overview["topics"], [])

    def test_same_named_topics_in_different_exams_and_subjects_stay_separate(self):
        sessions = [
            session("s1", exam="JEE", subject="Physics", topic_id="topic-jee"),
            session(
                "s2",
                exam="NEET",
                subject="Biology",
                subject_id="subject-bio",
                topic_id="topic-neet",
            ),
        ]
        attempts = [
            attempt("s1", "q1", "wrong", False, "2026-10-01T10:00:00Z"),
            attempt("s2", "q2", "wrong", False, "2026-10-01T10:01:00Z"),
        ]

        overview = build_tutor_overview(sessions, attempts, DISABLED_PROVIDER)

        self.assertEqual(len(overview["topics"]), 2)
        self.assertEqual(
            {(row["exam"], row["subject"], row["topic_id"]) for row in overview["topics"]},
            {("JEE", "Physics", "topic-jee"), ("NEET", "Biology", "topic-neet")},
        )
        self.assertTrue(all(row["early_signal"] for row in overview["topics"]))
        self.assertTrue(all(row["attempts"] == 1 for row in overview["topics"]))

    def test_in_progress_unsupported_exam_and_non_mcq_sessions_are_excluded(self):
        sessions = [
            session("in-progress", status="in_progress"),
            session("unsupported", exam="SAT"),
            session("non-mcq", question_type="Essay"),
            session("supported"),
        ]
        attempts = [
            attempt("in-progress", "q1", "wrong", False, "2026-10-01T10:00:00Z"),
            attempt("unsupported", "q2", "wrong", False, "2026-10-01T10:01:00Z"),
            attempt("non-mcq", "q3", "wrong", False, "2026-10-01T10:02:00Z"),
            attempt("supported", "q4", "wrong", False, "2026-10-01T10:03:00Z"),
        ]

        overview = build_tutor_overview(sessions, attempts, DISABLED_PROVIDER)

        self.assertEqual(overview["totals"]["attempts"], 1)
        self.assertEqual([row["topic_id"] for row in overview["topics"]], ["topic-1"])

    def test_totals_include_session_attempts_missing_from_tutor_review_context(self):
        sessions = [session("s1")]
        review_attempts = [
            attempt("s1", "q1", "wrong", False, "2026-10-01T10:00:00Z"),
        ]
        all_session_attempts = [
            *review_attempts,
            attempt("s1", "q2", "A", True, "2026-10-01T11:00:00Z"),
            attempt("s1", "q3", "B", True, "2026-10-01T12:00:00Z"),
            attempt("s1", "q4", "", False, "2026-10-01T13:00:00Z"),
        ]

        overview = build_tutor_overview(
            sessions,
            review_attempts,
            DISABLED_PROVIDER,
            total_attempts=all_session_attempts,
        )

        self.assertEqual(
            {
                key: overview["totals"][key]
                for key in ("attempts", "answered", "correct", "incorrect", "unanswered")
            },
            {"attempts": 4, "answered": 3, "correct": 2, "incorrect": 1, "unanswered": 1},
        )
        self.assertEqual(overview["topics"][0]["attempts"], 1)


class MemoryQuery:
    def __init__(self, client, table_name):
        self.client = client
        self.table_name = table_name
        self.filters = []
        self.order_by = None
        self.limit_count = None
        self.selected_fields = ""

    def select(self, fields):
        self.selected_fields = fields
        return self

    def eq(self, field, value):
        self.filters.append((field, "eq", value))
        return self

    def in_(self, field, values):
        self.filters.append((field, "in", list(values)))
        return self

    def order(self, field, desc=False):
        self.order_by = (field, desc)
        return self

    def limit(self, count):
        self.limit_count = count
        return self

    def execute(self):
        rows = list(self.client.tables.get(self.table_name, []))
        for field, operation, value in self.filters:
            if operation == "eq":
                rows = [row for row in rows if row.get(field) == value]
            else:
                rows = [row for row in rows if row.get(field) in value]
        if self.order_by:
            field, desc = self.order_by
            rows.sort(key=lambda row: row.get(field) or "", reverse=desc)
        if self.limit_count is not None:
            rows = rows[: self.limit_count]
        self.client.queries.append(
            {
                "table": self.table_name,
                "fields": self.selected_fields,
                "filters": list(self.filters),
                "result_ids": [row.get("id") for row in rows],
            }
        )
        return type("Response", (), {"data": rows})()


class MemoryClient:
    def __init__(self, tables):
        self.tables = tables
        self.queries = []

    def table(self, name):
        return MemoryQuery(self, name)


class TopicContextTests(unittest.TestCase):
    def test_non_mcq_question_is_filtered_before_rich_lesson_context(self):
        user_client = MemoryClient(
            {
                "practice_sessions": [
                    {
                        "id": "s1",
                        "user_id": "user-1",
                        "exam_profile_id": "profile-jee",
                        "exam_subject_id": "subject-1",
                        "topic_id": "topic-1",
                        "requested_question_type_id": "type-mcq",
                        "session_status": "completed",
                    }
                ],
                "practice_attempts": [
                    {
                        "id": "attempt-1",
                        "practice_session_id": "s1",
                        "user_id": "user-1",
                        "question_id": "q-short-answer",
                        "selected_answer_text": "wrong",
                        "is_correct": False,
                        "answered_at": "2026-10-01T10:00:00Z",
                    }
                ],
            }
        )
        trusted_client = MemoryClient(
            {
                "exam_profiles": [{"id": "profile-jee", "exam_code": "JEE", "exam_name": "JEE"}],
                "exam_question_types": [
                    {"id": "type-mcq", "type_code": "MCQ"},
                    {"id": "type-short", "type_code": "SHORT_ANSWER"},
                ],
                "questions": [
                    {
                        "id": "q-short-answer",
                        "exam_profile_id": "profile-jee",
                        "exam_subject_id": "subject-1",
                        "topic_id": "topic-1",
                        "question_type_id": "type-short",
                        "difficulty_level_id": "difficulty-easy",
                        "question_text": "A short-answer question",
                        "explanation": "Private answer explanation",
                        "question_options": [
                            {"option_order": 1, "option_text": "Answer", "is_correct": True},
                        ],
                    }
                ],
                "exam_subjects": [{"id": "subject-1", "subject_name": "Physics"}],
                "topics": [{"id": "topic-1", "topic_name": "Motion"}],
                "exam_difficulty_levels": [
                    {"id": "difficulty-easy", "difficulty_code": "EASY", "display_name": "Easy"}
                ],
            }
        )

        context = load_topic_tutor_context(
            user_client,
            trusted_client,
            "user-1",
            "topic-1",
        )

        self.assertIsNone(context)
        rich_question_queries = [
            query
            for query in trusted_client.queries
            if query["table"] == "questions" and "question_text" in query["fields"]
        ]
        self.assertEqual(rich_question_queries, [])

    def test_only_latest_five_user_owned_mistakes_are_loaded_for_lesson(self):
        user_sessions = [
            {
                "id": "s1",
                "user_id": "user-1",
                "exam_profile_id": "profile-jee",
                "exam_subject_id": "subject-1",
                "topic_id": "topic-1",
                "requested_question_type_id": "type-mcq",
                "requested_difficulty_level_id": "difficulty-easy",
                "session_status": "completed",
                "started_at": "2026-10-01T09:00:00Z",
            }
        ]
        user_attempts = [
            {
                "id": f"attempt-{index}",
                "practice_session_id": "s1",
                "user_id": "user-1",
                "question_id": f"q{index}",
                "selected_answer_text": "" if index == 1 else "Wrong choice",
                "selected_option_id": None,
                "is_correct": False,
                "answered_at": f"2026-10-01T10:0{index}:00Z",
            }
            for index in range(1, 8)
        ]
        user_client = MemoryClient(
            {"practice_sessions": user_sessions, "practice_attempts": user_attempts}
        )
        trusted_client = MemoryClient(
            {
                "exam_profiles": [{"id": "profile-jee", "exam_code": "JEE", "exam_name": "JEE"}],
                "exam_question_types": [{"id": "type-mcq", "type_code": "MCQ"}],
                "exam_difficulty_levels": [{"id": "difficulty-easy", "difficulty_code": "EASY", "display_name": "Easy"}],
                "exam_subjects": [{"id": "subject-1", "subject_name": "Physics"}],
                "topics": [{"id": "topic-1", "topic_name": "Motion"}],
                "questions": [
                    {
                        "id": f"q{index}",
                        "exam_profile_id": "profile-jee",
                        "exam_subject_id": "subject-1",
                        "topic_id": "topic-1",
                        "question_type_id": "type-mcq",
                        "difficulty_level_id": "difficulty-easy",
                        "question_text": f"Question {index}",
                        "answer_key": {"option": "A"},
                        "explanation": f"Explanation {index}",
                        "question_options": [
                            {"option_order": 1, "option_text": "Correct", "is_correct": True},
                            {"option_order": 2, "option_text": "Wrong", "is_correct": False},
                        ],
                    }
                    for index in range(1, 8)
                ],
            }
        )

        context = load_topic_tutor_context(
            user_client,
            trusted_client,
            "user-1",
            "topic-1",
        )

        self.assertEqual(
            [item["question_id"] for item in context["mistakes"]],
            ["q7", "q6", "q5", "q4", "q3"],
        )
        question_query = next(
            query
            for query in trusted_client.queries
            if query["table"] == "questions" and "question_text" in query["fields"]
        )
        self.assertEqual(
            set(question_query["result_ids"]), {"q3", "q4", "q5", "q6", "q7"}
        )
        for query in user_client.queries:
            if query["table"] in {"practice_sessions", "practice_attempts"}:
                self.assertIn(("user_id", "eq", "user-1"), query["filters"])


if __name__ == "__main__":
    unittest.main()
