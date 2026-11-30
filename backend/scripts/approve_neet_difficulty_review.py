import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR
    / "datasets"
    / "neet"
    / "neet_20_difficulty_review.json"
)

OUTPUT_FILE = (
    BASE_DIR
    / "datasets"
    / "neet"
    / "neet_20_approved_difficulty_review.json"
)


def main():
    print("QGenAI NEET difficulty review approval")
    print("=" * 42)
    print()

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Difficulty review file not found:\n{INPUT_FILE}"
        )

    print("Reading:")
    print(INPUT_FILE)
    print()

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            "Expected the difficulty review file to contain a JSON array."
        )

    if len(records) != 20:
        raise ValueError(
            f"Expected 20 records, found {len(records)}."
        )

    valid_difficulties = {"Easy", "Medium", "Hard"}

    for record in records:
        question_id = record.get("source_question_id")
        difficulty = record.get("provisional_difficulty")

        if not question_id:
            raise ValueError(
                "A record is missing source_question_id."
            )

        if difficulty not in valid_difficulties:
            raise ValueError(
                f"{question_id}: invalid difficulty {difficulty!r}."
            )

        if record.get("review_status") != "PENDING_HUMAN_REVIEW":
            raise ValueError(
                f"{question_id}: unexpected review status."
            )

    approved_records = []

    for record in records:
        approved_records.append(
            {
                "source_question_id": record["source_question_id"],
                "exam_code": record["exam_code"],
                "subject_name": record["subject_name"],
                "topic_name": record["topic_name"],
                "difficulty": record["provisional_difficulty"],
                "difficulty_source": record["difficulty_source"],
                "approval_status": "APPROVED_FOR_DATABASE_STAGING",
                "database_status": "NO_DATABASE_WRITE_PERFORMED",
                "reason": record["reason"],
            }
        )

    difficulty_counts = {
        "Easy": 0,
        "Medium": 0,
        "Hard": 0,
    }

    for record in approved_records:
        difficulty_counts[record["difficulty"]] += 1

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            approved_records,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print("RESULT")
    print("------")
    print(f"Approved records: {len(approved_records)}/20")
    print()
    print("Difficulty distribution:")
    print(f"  Easy:   {difficulty_counts['Easy']}")
    print(f"  Medium: {difficulty_counts['Medium']}")
    print(f"  Hard:   {difficulty_counts['Hard']}")
    print()
    print("Approval status:")
    print("  APPROVED_FOR_DATABASE_STAGING")
    print()
    print("Original difficulty review:")
    print("  NOT MODIFIED")
    print()
    print("Supabase:")
    print("  NO WRITE")
    print()
    print("Output:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()