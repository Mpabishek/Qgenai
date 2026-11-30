"""Import reviewed QGenAI MCQ staging data into Supabase.

The default input preserves the approved GATE Computer Science staging set.
Use ``--input`` for another JSON file with a top-level ``records`` list.
The script only writes when ``--import`` is supplied.
"""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from supabase import Client, create_client


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_FILE = BASE_DIR / "datasets" / "gate" / "gate_40_staging_clean.json"
REQUIRED_DIFFICULTIES = {"Easy", "Medium", "Hard"}

load_dotenv(BASE_DIR / "backend" / ".env")
load_dotenv(BASE_DIR / ".env")


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing {name}. Add it to backend/.env and do not commit that file."
        )
    return value


def make_client() -> Client:
    return create_client(
        require_env("SUPABASE_URL"),
        require_env("SUPABASE_SERVICE_ROLE_KEY"),
    )


def one_or_none(response: Any, label: str) -> dict[str, Any] | None:
    rows = response.data or []
    if not rows:
        return None
    if len(rows) > 1:
        raise RuntimeError(f"Expected one {label}, found {len(rows)}.")
    return rows[0]


def text_value(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def normalized_text(value: Any) -> str:
    return " ".join(text_value(value).split()).casefold()


def load_staging_file(input_file: Path) -> list[dict[str, Any]]:
    if not input_file.exists():
        raise FileNotFoundError(f"Staging file not found:\n{input_file}")

    with input_file.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Staging JSON must contain an object at the top level.")

    records = data.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("Staging JSON must contain a non-empty 'records' list.")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Every staging record must be an object.")

    return records


def record_id(record: dict[str, Any]) -> str:
    return text_value(record.get("source_question_id"))


def validate_record(record: dict[str, Any], index: int) -> None:
    label = f"Record {index}"
    required_text = {
        "source_question_id": record_id(record),
        "exam_code": text_value(record.get("exam_code")),
        "subject_name": text_value(record.get("subject_name")),
        "topic_name": text_value(record.get("topic_name")),
        "question_type": text_value(record.get("question_type")),
        "difficulty": text_value(record.get("difficulty")),
        "question_text": text_value(record.get("question_text")),
        "explanation": text_value(record.get("explanation")),
    }
    missing = [field for field, value in required_text.items() if not value]
    if missing:
        raise ValueError(f"{label} is missing: {', '.join(missing)}.")

    if required_text["question_type"] != "MCQ":
        raise ValueError(f"{label} must use question_type 'MCQ'.")
    if required_text["difficulty"] not in REQUIRED_DIFFICULTIES:
        raise ValueError(
            f"{label} has invalid difficulty '{required_text['difficulty']}'."
        )

    options = record.get("options")
    if not isinstance(options, list) or len(options) != 4:
        raise ValueError(f"{label} must contain exactly four options.")

    option_orders: list[int] = []
    option_texts: list[str] = []
    correct_options: list[dict[str, Any]] = []
    for option_index, option in enumerate(options, start=1):
        if not isinstance(option, dict):
            raise ValueError(f"{label} option {option_index} must be an object.")
        option_text = text_value(option.get("option_text"))
        if not option_text:
            raise ValueError(f"{label} option {option_index} has blank option_text.")
        order = option.get("option_order")
        if not isinstance(order, int) or isinstance(order, bool):
            raise ValueError(f"{label} option {option_index} has invalid option_order.")
        option_orders.append(order)
        option_texts.append(normalized_text(option_text))
        if option.get("is_correct") is True:
            correct_options.append(option)

    if sorted(option_orders) != [1, 2, 3, 4]:
        raise ValueError(f"{label} options must use each order from 1 through 4 once.")
    if len(set(option_texts)) != 4:
        raise ValueError(f"{label} options must have distinct option_text values.")
    if len(correct_options) != 1:
        raise ValueError(f"{label} must have exactly one correct option.")

    supplied_order = record.get("correct_answer_order")
    correct_order = correct_options[0]["option_order"]
    if supplied_order is not None and supplied_order != correct_order:
        raise ValueError(
            f"{label} correct_answer_order does not match the marked correct option."
        )


def validate_records(records: list[dict[str, Any]]) -> None:
    seen_ids: set[str] = set()
    for index, record in enumerate(records, start=1):
        validate_record(record, index)
        source_id = record_id(record)
        if source_id in seen_ids:
            raise ValueError(f"Duplicate source_question_id in staging data: {source_id}.")
        seen_ids.add(source_id)


def master_cache_key(record: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        text_value(record["exam_code"]),
        text_value(record["subject_name"]),
        text_value(record["difficulty"]),
        text_value(record["topic_name"]),
    )


def resolve_record_master(
    supabase: Client,
    record: dict[str, Any],
    cache: dict[tuple[str, str, str, str], dict[str, dict[str, Any]]],
) -> dict[str, dict[str, Any]]:
    key = master_cache_key(record)
    if key in cache:
        return cache[key]

    exam_code, subject_name, difficulty_name, topic_name = key
    exam = one_or_none(
        supabase.table("exam_profiles")
        .select("id, exam_code, exam_name")
        .eq("exam_code", exam_code)
        .eq("active", True)
        .execute(),
        f"active exam profile '{exam_code}'",
    )
    if not exam:
        raise RuntimeError(f"Active exam profile '{exam_code}' was not found.")

    subject = one_or_none(
        supabase.table("exam_subjects")
        .select("id, subject_name")
        .eq("exam_profile_id", exam["id"])
        .eq("subject_name", subject_name)
        .eq("active", True)
        .execute(),
        f"active subject '{subject_name}' for {exam_code}",
    )
    if not subject:
        raise RuntimeError(
            f"Active subject '{subject_name}' was not found for {exam_code}."
        )

    question_type = one_or_none(
        supabase.table("exam_question_types")
        .select("id, type_code, display_name")
        .eq("exam_profile_id", exam["id"])
        .eq("type_code", "MCQ")
        .eq("active", True)
        .execute(),
        f"active MCQ type for {exam_code}",
    )
    if not question_type:
        raise RuntimeError(f"Active MCQ question type was not found for {exam_code}.")

    difficulty = one_or_none(
        supabase.table("exam_difficulty_levels")
        .select("id, difficulty_code, display_name, rank")
        .eq("exam_profile_id", exam["id"])
        .eq("display_name", difficulty_name)
        .eq("active", True)
        .execute(),
        f"active difficulty '{difficulty_name}' for {exam_code}",
    )
    if not difficulty:
        raise RuntimeError(
            f"Active difficulty '{difficulty_name}' was not found for {exam_code}."
        )

    topic = one_or_none(
        supabase.table("topics")
        .select("id, topic_name")
        .eq("exam_profile_id", exam["id"])
        .eq("exam_subject_id", subject["id"])
        .eq("topic_name", topic_name)
        .eq("active", True)
        .execute(),
        f"active topic '{topic_name}' for {exam_code} {subject_name}",
    )
    if not topic:
        raise RuntimeError(
            f"Active topic '{topic_name}' was not found for {exam_code} {subject_name}."
        )

    master = {
        "exam": exam,
        "subject": subject,
        "question_type": question_type,
        "difficulty": difficulty,
        "topic": topic,
    }
    cache[key] = master
    return master


def find_existing_question(
    supabase: Client,
    exam_profile_id: str,
    exam_subject_id: str,
    source_question_id: str,
) -> dict[str, Any] | None:
    response = (
        supabase.table("questions")
        .select(
            "id, active, question_status, answer_key, exam_subject_id, topic_id, "
            "question_type_id, difficulty_level_id, question_text, explanation"
        )
        .eq("exam_profile_id", exam_profile_id)
        .eq("exam_subject_id", exam_subject_id)
        .contains("answer_key", {"source_question_id": source_question_id})
        .execute()
    )
    return one_or_none(response, "existing source question")


def build_question_payload(
    record: dict[str, Any], master: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    correct_option = next(
        option for option in record["options"] if option["is_correct"] is True
    )
    source_id = record_id(record)
    answer_key: dict[str, Any] = {
        "source_question_id": source_id,
        "correct_option_order": correct_option["option_order"],
        "correct_option": text_value(correct_option["option_text"]),
    }
    source_answer_key = record.get("answer_key")
    if isinstance(source_answer_key, dict):
        for key in ("source_answer_letter", "answer_source"):
            if text_value(source_answer_key.get(key)):
                answer_key[key] = text_value(source_answer_key[key])
    for key in ("source_exam_uid", "source_year", "source_url", "answer_source"):
        value = record.get(key)
        if value not in (None, ""):
            answer_key[key] = value

    question_payload = {
        "exam_profile_id": master["exam"]["id"],
        "exam_subject_id": master["subject"]["id"],
        "topic_id": master["topic"]["id"],
        "question_type_id": master["question_type"]["id"],
        "difficulty_level_id": master["difficulty"]["id"],
        "question_text": text_value(record["question_text"]),
        "answer_key": answer_key,
        "explanation": text_value(record["explanation"]),
        "question_status": "draft",
        "active": False,
    }
    option_payloads = [
        {
            "option_order": option["option_order"],
            "option_text": text_value(option["option_text"]),
            "is_correct": option["is_correct"] is True,
        }
        for option in sorted(record["options"], key=lambda option: option["option_order"])
    ]
    return question_payload, option_payloads


def options_match(
    existing_options: list[dict[str, Any]], expected_options: list[dict[str, Any]]
) -> tuple[bool, list[dict[str, Any]]]:
    expected_by_order = {option["option_order"]: option for option in expected_options}
    existing_orders: set[int] = set()
    for option in existing_options:
        order = option["option_order"]
        expected = expected_by_order.get(order)
        if not expected or order in existing_orders:
            return False, []
        existing_orders.add(order)
        if (
            normalized_text(option["option_text"])
            != normalized_text(expected["option_text"])
            or bool(option["is_correct"]) != expected["is_correct"]
        ):
            return False, []
    missing = [option for option in expected_options if option["option_order"] not in existing_orders]
    return True, missing


def ensure_question_matches(
    existing: dict[str, Any], expected: dict[str, Any], source_id: str
) -> None:
    for field in (
        "exam_profile_id",
        "exam_subject_id",
        "topic_id",
        "question_type_id",
        "difficulty_level_id",
        "question_text",
        "explanation",
    ):
        if normalized_text(str(existing.get(field, ""))) != normalized_text(
            str(expected.get(field, ""))
        ):
            raise RuntimeError(
                f"Existing question '{source_id}' conflicts with staging data in {field}."
            )
    existing_key = existing.get("answer_key") or {}
    expected_key = expected.get("answer_key") or {}
    for field in ("source_question_id", "correct_option_order", "correct_option"):
        if normalized_text(str(existing_key.get(field, ""))) != normalized_text(
            str(expected_key.get(field, ""))
        ):
            raise RuntimeError(
                f"Existing question '{source_id}' conflicts with staging data in answer_key.{field}."
            )


def complete_question(
    supabase: Client,
    question: dict[str, Any],
    expected_question: dict[str, Any],
    options: list[dict[str, Any]],
    source_id: str,
) -> int:
    ensure_question_matches(question, expected_question, source_id)
    existing_options_response = (
        supabase.table("question_options")
        .select("option_order, option_text, is_correct")
        .eq("question_id", question["id"])
        .order("option_order")
        .execute()
    )
    matches, missing_options = options_match(existing_options_response.data or [], options)
    if not matches:
        raise RuntimeError(
            f"Interrupted question '{source_id}' has options that conflict with staging data."
        )
    for option in missing_options:
        supabase.table("question_options").insert(
            {"question_id": question["id"], **option}
        ).execute()

    final_options = (
        supabase.table("question_options")
        .select("option_order")
        .eq("question_id", question["id"])
        .execute()
    ).data or []
    if sorted(option["option_order"] for option in final_options) != [1, 2, 3, 4]:
        raise RuntimeError(f"Question '{source_id}' could not be completed with four options.")

    supabase.table("questions").update(
        {"question_status": "validated", "active": True}
    ).eq("id", question["id"]).execute()
    return len(missing_options)


def group_label(record: dict[str, Any]) -> str:
    return " / ".join(
        (
            text_value(record["exam_code"]),
            text_value(record["subject_name"]),
            text_value(record["difficulty"]),
        )
    )


def print_group_totals(
    records: list[dict[str, Any]], existing_ids: set[str]
) -> None:
    totals = Counter(group_label(record) for record in records)
    existing = Counter(
        group_label(record) for record in records if record_id(record) in existing_ids
    )
    print("Group totals (staged / existing / planned):")
    for label in sorted(totals):
        print(
            f"  {label}: {totals[label]} / {existing[label]} / "
            f"{totals[label] - existing[label]}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Import reviewed QGenAI MCQ staging data.")
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_FILE,
        help="Path to a staging JSON file; defaults to the GATE CSE staging set.",
    )
    parser.add_argument(
        "--import",
        dest="do_import",
        action="store_true",
        help="Insert or complete validated questions and their options.",
    )
    args = parser.parse_args()
    input_file = args.input.expanduser().resolve()

    records = load_staging_file(input_file)
    validate_records(records)

    supabase = make_client()
    master_cache: dict[tuple[str, str, str, str], dict[str, dict[str, Any]]] = {}
    resolved_masters = [resolve_record_master(supabase, record, master_cache) for record in records]

    existing_ids: set[str] = set()
    interrupted_ids: set[str] = set()
    for record, master in zip(records, resolved_masters):
        expected_question, _ = build_question_payload(record, master)
        existing = find_existing_question(
            supabase,
            master["exam"]["id"],
            master["subject"]["id"],
            record_id(record),
        )
        if existing:
            ensure_question_matches(existing, expected_question, record_id(record))
            existing_ids.add(record_id(record))
            if not (existing["active"] and existing["question_status"] == "validated"):
                interrupted_ids.add(record_id(record))

    print("=" * 60)
    print("QGenAI QUESTION BANK IMPORT")
    print("=" * 60)
    print(f"Input: {input_file}")
    print(f"Records: {len(records)}")
    print(f"Already complete: {len(existing_ids) - len(interrupted_ids)}")
    print(f"Interrupted to complete: {len(interrupted_ids)}")
    print(f"New to import: {len(records) - len(existing_ids)}")
    print()
    print_group_totals(records, existing_ids)
    print()

    if not args.do_import:
        print("DRY RUN ONLY")
        print("No database rows were inserted or changed.")
        print()
        print("When the dry run looks correct, run:")
        print(
            f'python .\\backend\\scripts\\import_gate_staging.py --input "{input_file}" --import'
        )
        return

    inserted_questions = 0
    completed_questions = 0
    skipped_existing = 0
    inserted_options = 0

    for index, (record, master) in enumerate(zip(records, resolved_masters), start=1):
        source_id = record_id(record)
        question_payload, option_payloads = build_question_payload(record, master)
        existing = find_existing_question(
            supabase,
            master["exam"]["id"],
            master["subject"]["id"],
            source_id,
        )
        if existing:
            ensure_question_matches(existing, question_payload, source_id)
        if existing and existing["active"] and existing["question_status"] == "validated":
            skipped_existing += 1
            print(f"[{index:03d}/{len(records)}] SKIP complete {source_id}")
            continue

        if existing:
            inserted_options += complete_question(
                supabase, existing, question_payload, option_payloads, source_id
            )
            completed_questions += 1
            print(f"[{index:03d}/{len(records)}] COMPLETE {source_id}")
            continue

        question_row = one_or_none(
            supabase.table("questions").insert(question_payload).execute(),
            f"inserted question {source_id}",
        )
        if not question_row:
            raise RuntimeError(f"Question insert returned no row: {source_id}")
        inserted_options += complete_question(
            supabase, question_row, question_payload, option_payloads, source_id
        )
        inserted_questions += 1
        print(f"[{index:03d}/{len(records)}] INSERT {source_id}")

    print()
    print("=" * 60)
    print("IMPORT COMPLETE")
    print("=" * 60)
    print(f"Questions inserted: {inserted_questions}")
    print(f"Questions completed: {completed_questions}")
    print(f"Existing skipped: {skipped_existing}")
    print(f"Options inserted: {inserted_options}")


if __name__ == "__main__":
    main()
