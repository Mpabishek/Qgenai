import json
from pathlib import Path


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "datasets" / "neet" / "dataset.json"
OUTPUT_FILE = BASE_DIR / "datasets" / "neet" / "neet_20_staging_preview.json"
REPORT_FILE = BASE_DIR / "datasets" / "neet" / "neet_20_validation_report.json"


# =========================================================
# FIRST 20 NEET BIOLOGY PROOF-OF-CONCEPT MAPPINGS
# =========================================================

# These are STAGING mappings only.
# They are not treated as final truth until reviewed.

QUESTION_MAPPING = {
    "NEET_2024_103": {
        "subject": "Biology",
        "topic": "Biomolecules",
    },
    "NEET_2023_056": {
        "subject": "Biology",
        "topic": "Biomolecules",
    },
    "NEET_2023_057": {
        "subject": "Biology",
        "topic": "Biomolecules",
    },
    "NEET_2025_098": {
        "subject": "Biology",
        "topic": "Cell Structure",
    },
    "NEET_2023_054": {
        "subject": "Biology",
        "topic": "Cell Structure",
    },
    "NEET_2023_091": {
        "subject": "Biology",
        "topic": "Cell Structure",
    },
    "NEET_2025_099": {
        "subject": "Biology",
        "topic": "Ecology",
    },
    "NEET_2024_109": {
        "subject": "Biology",
        "topic": "Ecology",
    },
    "NEET_2024_114": {
        "subject": "Biology",
        "topic": "Ecology",
    },
    "NEET_2024_118": {
        "subject": "Biology",
        "topic": "Genetics",
    },
    "NEET_2024_119": {
        "subject": "Biology",
        "topic": "Genetics",
    },
    "NEET_2023_045": {
        "subject": "Biology",
        "topic": "Genetics",
    },
    "NEET_2025_101": {
    "subject": "Biology",
    "topic": "Human Physiology",
    },
    "NEET_2025_112": {
    "subject": "Biology",
    "topic": "Human Physiology",
    },
    "NEET_2023_062": {
        "subject": "Biology",
        "topic": "Human Physiology",
    },
    "NEET_2023_095": {
        "subject": "Biology",
        "topic": "Human Physiology",
    },
    "NEET_2024_127": {
        "subject": "Biology",
        "topic": "Plant Physiology",
    },
    "NEET_2023_012": {
        "subject": "Biology",
        "topic": "Plant Physiology",
    },
    "NEET_2023_013": {
        "subject": "Biology",
        "topic": "Plant Physiology",
    },
    "NEET_2023_017": {
        "subject": "Biology",
        "topic": "Plant Physiology",
    },
}


# =========================================================
# OPTION NORMALIZATION
# =========================================================


def normalize_options(options):
    """Normalize either numeric or letter option keys to option_order 1-4."""

    if not isinstance(options, dict):
        raise ValueError("Options are missing or are not an object.")

    if all(key in options for key in ("1", "2", "3", "4")):
        source_keys = ["1", "2", "3", "4"]
    elif all(key in options for key in ("a", "b", "c", "d")):
        source_keys = ["a", "b", "c", "d"]
    else:
        raise ValueError(
            f"Unsupported option format. Found keys: {list(options.keys())}"
        )

    normalized = []

    for option_order, source_key in enumerate(source_keys, start=1):
        option_text = str(options[source_key]).strip()

        if not option_text:
            raise ValueError(f"Option {source_key} is empty.")

        normalized.append(
            {
                "option_order": option_order,
                "option_text": option_text,
            }
        )

    if len(normalized) != 4:
        raise ValueError("Expected exactly 4 options.")

    option_texts = [item["option_text"] for item in normalized]

    if len(set(option_texts)) != len(option_texts):
        raise ValueError("Duplicate option text detected.")

    return normalized


# =========================================================
# ANSWER KEY NORMALIZATION
# =========================================================


def normalize_answer_key(answer_key):
    """Convert numeric or letter answer keys to option order 1-4."""

    value = str(answer_key).strip().lower()

    letter_mapping = {
        "a": 1,
        "b": 2,
        "c": 3,
        "d": 4,
    }

    if value in letter_mapping:
        return letter_mapping[value]

    if value in {"1", "2", "3", "4"}:
        return int(value)

    raise ValueError(f"Unsupported answer key: {answer_key!r}")


# =========================================================
# SOURCE STATEMENT PRESERVATION
# =========================================================


def preserve_statements(statements):
    """
    Preserve the source statements without rewriting their content.

    The returned value is suitable for the staging JSON.
    """

    if statements is None:
        return []

    if isinstance(statements, list):
        preserved = []

        for item in statements:
            if isinstance(item, (dict, list)):
                preserved.append(item)
            else:
                text = str(item)
                if text.strip():
                    preserved.append(text)

        return preserved

    if isinstance(statements, dict):
        return statements

    if isinstance(statements, str):
        return [statements] if statements.strip() else []

    raise ValueError(
        f"Unsupported statements type: {type(statements).__name__}"
    )


# =========================================================
# DISPLAY TEXT CANDIDATE
# =========================================================


def build_database_question_text(question_text, statements):
    """
    Build a candidate question_text for the database.

    The original source question_text remains separately stored and untouched.
    Separate string statements are appended only for review of what the final
    database display text could look like.
    """

    base = question_text.strip()

    if not statements:
        return base

    if isinstance(statements, list):
        statement_lines = []

        for statement in statements:
            if isinstance(statement, str):
                statement_lines.append(statement.strip())
            else:
                statement_lines.append(
                    json.dumps(
                        statement,
                        ensure_ascii=False,
                    )
                )

        statement_lines = [line for line in statement_lines if line]

        if statement_lines:
            return base + "\n\n" + "\n".join(statement_lines)

        return base

    # A dict is preserved in source_statements but is not silently flattened
    # into question text.
    return base


# =========================================================
# VALIDATION
# =========================================================


def validate_record(source_record, mapping):
    """Create one validated staging record."""

    if source_record.get("subject") != mapping["subject"]:
        raise ValueError(
            "Subject mismatch: "
            f"expected {mapping['subject']!r}, "
            f"found {source_record.get('subject')!r}."
        )

    source_question = source_record.get("question")

    if not isinstance(source_question, str) or not source_question.strip():
        raise ValueError("Question text is missing or empty.")

    normalized_options = normalize_options(source_record.get("options"))

    answer_order = normalize_answer_key(
        source_record.get("correct_answer_key")
    )

    if answer_order not in {1, 2, 3, 4}:
        raise ValueError(
            f"Answer order {answer_order} is outside the valid option range."
        )

    preserved_statements = preserve_statements(
        source_record.get("statements")
    )

    explanation = source_record.get("brief_explanation")

    if explanation is None:
        explanation = ""

    explanation = str(explanation).strip()

    flags = [
        "DIFFICULTY_MISSING_IN_SOURCE",
    ]

    review_status = "PENDING_REVIEW"

    if preserved_statements:
        flags.append("SEPARATE_STATEMENTS_PRESERVED")

    if mapping.get("manual_review"):
        flags.append("MANUAL_TOPIC_REVIEW")
        review_status = "MANUAL_REVIEW_REQUIRED"

    # A single source answer key maps to exactly one of four options.
    question_type_candidate = "MCQ"

    record = {
        "source_question_id": source_record["question_id"],
        "exam_code": "NEET",
        "subject_name": mapping["subject"],
        "topic_name": mapping["topic"],
        "difficulty": None,
        "difficulty_source": "not_present_in_source",
        "question_type": question_type_candidate,
        "question_type_basis": "one source answer key maps to one of four options",
        "source_question_text": source_question.strip(),
        "source_statements": preserved_statements,
        "database_question_text_candidate": build_database_question_text(
            source_question,
            preserved_statements,
        ),
        "options": normalized_options,
        "correct_answer_order": answer_order,
        "explanation": explanation,
        "question_status": "draft",
        "active": False,
        "review_status": review_status,
        "review_flags": flags,
    }

    return record


# =========================================================
# MAIN
# =========================================================


def main():

    print("QGenAI NEET staging validation")
    print("=" * 34)
    print()

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found:\n{INPUT_FILE}\n\n"
            "Expected location: datasets/neet/dataset.json"
        )

    print(f"Reading dataset:\n{INPUT_FILE}\n")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Expected dataset.json to contain a JSON array.")

    print(f"Total source records: {len(dataset)}")

    questions_by_id = {
        record.get("question_id"): record
        for record in dataset
        if isinstance(record, dict) and record.get("question_id")
    }

    print(f"Question records indexed: {len(questions_by_id)}")
    print()

    output_records = []
    errors = []

    for question_id, mapping in QUESTION_MAPPING.items():
        source_record = questions_by_id.get(question_id)

        if source_record is None:
            errors.append(
                f"{question_id}: question was not found in source dataset."
            )
            continue

        try:
            output_records.append(
                validate_record(source_record, mapping)
            )
        except Exception as exc:
            errors.append(
                f"{question_id}: {exc}"
            )

    # -----------------------------------------------------
    # Final safety gate
    # -----------------------------------------------------

    expected_count = len(QUESTION_MAPPING)
    actual_count = len(output_records)

    topic_distribution = {}
    statement_questions = []
    manual_review_questions = []

    for record in output_records:
        topic = record["topic_name"]
        topic_distribution[topic] = topic_distribution.get(topic, 0) + 1

        if record["source_statements"]:
            statement_questions.append(
                record["source_question_id"]
            )

        if record["review_status"] == "MANUAL_REVIEW_REQUIRED":
            manual_review_questions.append(
                record["source_question_id"]
            )

    report = {
        "status": "PASS_STAGING_ONLY" if not errors else "FAILED",
        "database_import_allowed": False,
        "dataset_total_records": len(dataset),
        "question_records_indexed": len(questions_by_id),
        "selected_question_count": expected_count,
        "prepared_record_count": actual_count,
        "errors": errors,
        "topic_distribution": dict(sorted(topic_distribution.items())),
        "separate_statement_questions": statement_questions,
        "manual_topic_review_questions": manual_review_questions,
        "difficulty_status": "MISSING_IN_SOURCE",
        "question_type_status": "MCQ_CANDIDATE_ONLY",
        "database_status": "NO_DATABASE_WRITE_PERFORMED",
        "next_gate": (
            "Review topic/type/difficulty, then resolve Supabase IDs before any import."
        ),
    }

    if actual_count != expected_count:
        report["status"] = "FAILED"

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            output_records,
            file,
            indent=2,
            ensure_ascii=False,
        )

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print("RESULT")
    print("------")
    print(f"Prepared questions: {actual_count}/{expected_count}")
    print()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(f"  - {error}")
        print()

    print("Topic distribution:")
    for topic, count in sorted(topic_distribution.items()):
        print(f"  {topic}: {count}")

    print()
    print(
        "Questions with separately stored source statements: "
        f"{len(statement_questions)}"
    )

    print(
        "Questions requiring manual topic review: "
        f"{len(manual_review_questions)}"
    )

    print()
    print(f"Preview: {OUTPUT_FILE}")
    print(f"Report:  {REPORT_FILE}")
    print()
    print("Supabase: NO WRITE")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
