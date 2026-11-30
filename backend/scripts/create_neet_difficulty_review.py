import json
from pathlib import Path


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR
    / "datasets"
    / "neet"
    / "neet_20_staging_preview.json"
)

OUTPUT_FILE = (
    BASE_DIR
    / "datasets"
    / "neet"
    / "neet_20_difficulty_review.json"
)


# =========================================================
# PROVISIONAL DIFFICULTY REVIEW
# =========================================================
#
# IMPORTANT:
# These are QGenAI staging labels only.
# They are NOT official NEET difficulty labels.
#
# Rule:
#   Easy   = primarily direct recall / one straightforward concept
#   Medium = interpretation, multiple statements, matching,
#            assertion-reasoning, or a short reasoning step
#   Hard   = substantial multi-step reasoning or calculation
#
# We do NOT force a question into Hard merely to balance
# the dataset.
# =========================================================

DIFFICULTY_REVIEW = {
    "NEET_2024_103": {
        "difficulty": "Easy",
        "reason": "Direct identification of the enzyme inhibition concept."
    },

    "NEET_2023_056": {
        "difficulty": "Medium",
        "reason": "Requires evaluating two separate statements."
    },

    "NEET_2023_057": {
        "difficulty": "Medium",
        "reason": "Requires evaluating two statements involving protein terminology and haemoglobin structure."
    },

    "NEET_2025_098": {
        "difficulty": "Medium",
        "reason": "Requires evaluating multiple statements about ribosome structure."
    },

    "NEET_2023_054": {
        "difficulty": "Medium",
        "reason": "Requires evaluating multiple statements about the endomembrane system."
    },

    "NEET_2023_091": {
        "difficulty": "Medium",
        "reason": "Assertion-Reason format requires evaluating both statements and their relationship."
    },

    "NEET_2025_099": {
        "difficulty": "Easy",
        "reason": "Direct identification of an example of ex-situ conservation."
    },

    "NEET_2024_109": {
        "difficulty": "Medium",
        "reason": "Requires evaluating several biodiversity-related statements."
    },

    "NEET_2024_114": {
        "difficulty": "Easy",
        "reason": "Direct interpretation of K in the Verhulst-Pearl logistic growth equation."
    },

    "NEET_2024_118": {
        "difficulty": "Easy",
        "reason": "Direct application of the test-cross concept."
    },

    "NEET_2024_119": {
        "difficulty": "Medium",
        "reason": "Requires genotype inference using incomplete dominance."
    },

    "NEET_2023_045": {
        "difficulty": "Medium",
        "reason": "Requires evaluating multiple statements about Klinefelter's Syndrome."
    },

    "NEET_2025_101": {
        "difficulty": "Medium",
        "reason": "Matching format requires mapping four Human Physiology conditions to their descriptions."
    },

    "NEET_2025_112": {
        "difficulty": "Medium",
        "reason": "Requires evaluating multiple factors involved in regulation of cardiac activity."
    },

    "NEET_2023_062": {
        "difficulty": "Medium",
        "reason": "Assertion-Reason format requires evaluating the assertion and reason."
    },

    "NEET_2023_095": {
        "difficulty": "Medium",
        "reason": "Requires evaluating multiple statements about skeletal muscle."
    },

    "NEET_2024_127": {
        "difficulty": "Easy",
        "reason": "Direct identification of the relevant auxin-related herbicidal concept."
    },

    "NEET_2023_012": {
        "difficulty": "Medium",
        "reason": "Requires evaluating two statements about transpiration."
    },

    "NEET_2023_013": {
        "difficulty": "Easy",
        "reason": "Direct identification of the micronutrient involved in water splitting during photosynthesis."
    },

    "NEET_2023_017": {
        "difficulty": "Easy",
        "reason": "Direct identification of the phytohormone involved in hastening maturity of juvenile conifers."
    },
}


# =========================================================
# MAIN
# =========================================================

def main():
    print("QGenAI NEET difficulty review preparation")
    print("=" * 43)
    print()

    # -----------------------------------------------------
    # Check input file
    # -----------------------------------------------------

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Staging preview not found:\n{INPUT_FILE}"
        )

    print("Reading staging preview:")
    print(INPUT_FILE)
    print()

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        staging_records = json.load(file)

    if not isinstance(staging_records, list):
        raise ValueError(
            "Expected the staging preview to contain a JSON array."
        )

    print(f"Staging records found: {len(staging_records)}")

    # -----------------------------------------------------
    # Validate selected IDs
    # -----------------------------------------------------

    staging_by_id = {}

    for record in staging_records:
        if not isinstance(record, dict):
            raise ValueError(
                "A staging record is not a JSON object."
            )

        question_id = record.get("source_question_id")

        if not question_id:
            raise ValueError(
                "A staging record is missing source_question_id."
            )

        if question_id in staging_by_id:
            raise ValueError(
                f"Duplicate source_question_id found: {question_id}"
            )

        staging_by_id[question_id] = record

    expected_ids = list(DIFFICULTY_REVIEW.keys())
    actual_ids = list(staging_by_id.keys())

    missing_ids = [
        question_id
        for question_id in expected_ids
        if question_id not in staging_by_id
    ]

    unexpected_ids = [
        question_id
        for question_id in actual_ids
        if question_id not in DIFFICULTY_REVIEW
    ]

    if missing_ids:
        raise ValueError(
            "Missing expected question IDs:\n"
            + "\n".join(f" - {question_id}" for question_id in missing_ids)
        )

    if unexpected_ids:
        raise ValueError(
            "Unexpected question IDs found in staging preview:\n"
            + "\n".join(
                f" - {question_id}" for question_id in unexpected_ids
            )
        )

    if len(staging_records) != len(DIFFICULTY_REVIEW):
        raise ValueError(
            "The staging preview count does not match the "
            "20-question difficulty review list."
        )

    # -----------------------------------------------------
    # Build review records
    # -----------------------------------------------------

    review_records = []

    for question_id in expected_ids:

        source = staging_by_id[question_id]
        review = DIFFICULTY_REVIEW[question_id]

        review_record = {
            "source_question_id": question_id,
            "exam_code": source.get("exam_code"),
            "subject_name": source.get("subject_name"),
            "topic_name": source.get("topic_name"),

            # Provisional QGenAI label.
            "provisional_difficulty": review["difficulty"],

            # Explicitly distinguish this from source-provided data.
            "difficulty_source": (
                "QGenAI_provisional_rule_based_review"
            ),

            "reason": review["reason"],

            # Human review is still required.
            "review_status": "PENDING_HUMAN_REVIEW",

            # No database mutation is performed by this script.
            "database_status": "NO_DATABASE_WRITE_PERFORMED",
        }

        review_records.append(review_record)

    # -----------------------------------------------------
    # Safety validation
    # -----------------------------------------------------

    valid_difficulties = {"Easy", "Medium", "Hard"}

    for record in review_records:

        difficulty = record["provisional_difficulty"]

        if difficulty not in valid_difficulties:
            raise ValueError(
                f"Invalid difficulty for "
                f"{record['source_question_id']}: {difficulty}"
            )

    # -----------------------------------------------------
    # Count distribution
    # -----------------------------------------------------

    difficulty_counts = {
        "Easy": 0,
        "Medium": 0,
        "Hard": 0,
    }

    for record in review_records:
        difficulty_counts[
            record["provisional_difficulty"]
        ] += 1

    # -----------------------------------------------------
    # Write separate review file
    # -----------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            review_records,
            file,
            indent=2,
            ensure_ascii=False,
        )

    # -----------------------------------------------------
    # Console output
    # -----------------------------------------------------

    print()
    print("RESULT")
    print("------")
    print(
        f"Prepared difficulty review records: "
        f"{len(review_records)}/{len(DIFFICULTY_REVIEW)}"
    )
    print()

    print("Provisional difficulty distribution:")
    print(f"  Easy:   {difficulty_counts['Easy']}")
    print(f"  Medium: {difficulty_counts['Medium']}")
    print(f"  Hard:   {difficulty_counts['Hard']}")
    print()

    print("Human review status:")
    print("  PENDING_HUMAN_REVIEW")
    print()

    print("Output:")
    print(OUTPUT_FILE)
    print()

    print("Original staging preview:")
    print("  NOT MODIFIED")
    print()

    print("Supabase:")
    print("  NO WRITE")


if __name__ == "__main__":
    main()