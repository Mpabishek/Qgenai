"""

Import the approved GATE CSE staging set into the existing QGenAI Supabase database.



Default behavior is DRY RUN. Nothing is inserted unless --import is supplied.



Expected local layout:

C:/Users/Abishek Palanisamy/Desktop/Qgenai\\

├── backend\\

│   ├── .env

│   └── scripts\\

│       └── import_gate_staging.py

└── datasets\\

    └── gate\\

        └── gate_40_staging_clean.json



Required backend/.env variables:

SUPABASE_URL=

SUPABASE_SERVICE_ROLE_KEY=



The service-role key must never be put in frontend .env files or committed to Git.

"""



from __future__ import annotations



import argparse

import json

import os

from pathlib import Path

from typing import Any



from dotenv import load_dotenv

from supabase import Client, create_client





BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "datasets" / "gate" / "gate_40_staging_clean.json"



load_dotenv(BASE_DIR / "backend" / ".env")

load_dotenv(BASE_DIR / ".env")





def require_env(name: str) -> str:

    value = os.getenv(name)

    if not value:

        raise RuntimeError(

            f"Missing {name}. Add it to backend/.env and do not commit that file."

        )

    return value





def load_staging_file() -> dict[str, Any]:

    if not INPUT_FILE.exists():

        raise FileNotFoundError(

            f"Staging file not found:\n{INPUT_FILE}"

        )



    with INPUT_FILE.open("r", encoding="utf-8") as file:

        data = json.load(file)



    if not isinstance(data, dict):

        raise ValueError("Staging JSON must contain an object at the top level.")



    records = data.get("records")

    if not isinstance(records, list) or len(records) != 40:

        raise ValueError(

            f"Expected exactly 40 staging records, found {len(records) if isinstance(records, list) else 'invalid'}."

        )



    return data





def make_client() -> Client:

    url = require_env("SUPABASE_URL")

    service_role_key = require_env("SUPABASE_SERVICE_ROLE_KEY")

    return create_client(url, service_role_key)





def one_or_none(response: Any, label: str) -> dict[str, Any] | None:

    rows = response.data or []

    if not rows:

        return None

    if len(rows) > 1:

        raise RuntimeError(f"Expected one {label}, found {len(rows)}.")

    return rows[0]





def fetch_master_data(supabase: Client) -> dict[str, dict[str, Any]]:

    exam = one_or_none(

        supabase.table("exam_profiles")

        .select("id, exam_code, exam_name")

        .eq("exam_code", "GATE")

        .eq("active", True)

        .execute(),

        "active GATE exam profile",

    )

    if not exam:

        raise RuntimeError("Active GATE exam profile was not found.")



    subject = one_or_none(

        supabase.table("exam_subjects")

        .select("id, subject_name")

        .eq("exam_profile_id", exam["id"])

        .eq("subject_name", "Computer Science")

        .eq("active", True)

        .execute(),

        "GATE Computer Science subject",

    )

    if not subject:

        raise RuntimeError("Active GATE Computer Science subject was not found.")



    question_type = one_or_none(

        supabase.table("exam_question_types")

        .select("id, type_code, display_name")

        .eq("exam_profile_id", exam["id"])

        .eq("type_code", "MCQ")

        .eq("active", True)

        .execute(),

        "GATE MCQ question type",

    )

    if not question_type:

        raise RuntimeError("Active GATE MCQ question type was not found.")



    difficulties_response = (

        supabase.table("exam_difficulty_levels")

        .select("id, difficulty_code, display_name, rank")

        .eq("exam_profile_id", exam["id"])

        .eq("active", True)

        .order("rank")

        .execute()

    )

    difficulty_map = {

        row["display_name"]: row

        for row in (difficulties_response.data or [])

    }



    required = {"Easy", "Medium", "Hard"}

    missing = sorted(required - set(difficulty_map))

    if missing:

        raise RuntimeError(

            f"Missing GATE difficulty levels: {', '.join(missing)}"

        )



    return{

        "exam": exam,

        "subject": subject,

        "question_type": question_type,

        "difficulty_Easy": difficulty_map["Easy"],

        "difficulty_Medium": difficulty_map["Medium"],

        "difficulty_Hard": difficulty_map["Hard"],

    }





def validate_record(record: dict[str, Any]) -> None:

    if record.get("exam_code") != "GATE":

        raise ValueError("Record has invalid exam_code.")

    if record.get("subject_name") != "Computer Science":

        raise ValueError("Record has invalid subject_name.")

    if record.get("question_type") != "MCQ":

        raise ValueError("Non-MCQ record detected.")

    if record.get("difficulty") not in {"Easy", "Medium", "Hard"}:

        raise ValueError("Invalid difficulty.")

    if not record.get("source_question_id"):

        raise ValueError("Missing source_question_id.")

    if not record.get("question_text", "").strip():

        raise ValueError("Missing question_text.")



    options = record.get("options")

    if not isinstance(options, list) or len(options) != 4:

        raise ValueError("Each record must have exactly 4 options.")



    correct = [o for o in options if o.get("is_correct") is True]

    if len(correct) != 1:

        raise ValueError("Each MCQ must have exactly one correct option.")





def find_existing_question(

    supabase: Client,

    exam_profile_id: str,

    source_question_id: str,

) -> dict[str, Any] | None:

    # source_question_id is stored in answer_key for idempotent re-runs.

    response = (

        supabase.table("questions")

        .select("id, question_text, active, question_status, answer_key")

        .eq("exam_profile_id", exam_profile_id)

        .contains(

            "answer_key",

            {"source_question_id": source_question_id},

        )

        .limit(1)

        .execute()

    )

    return one_or_none(response, "existing source question")





def build_question_payload(

    record: dict[str, Any],

    master: dict[str, dict[str, Any]],

) -> tuple[dict[str, Any], list[dict[str, Any]]]:

    exam_id = master["exam"]["id"]

    subject_id = master["subject"]["id"]

    question_type_id = master["question_type"]["id"]

    topic = master.get(f"topic_{record['topic_name']}")



    if not topic:

        raise RuntimeError(

            f"Topic not resolved: {record['topic_name']}"

        )



    difficulty = master[f"difficulty_{record['difficulty']}"]



    source_question_id = str(record["source_question_id"])

    correct_option = next(

        option for option in record["options"]

        if option["is_correct"] is True

    )



    question_payload = {

        "exam_profile_id": exam_id,

        "exam_subject_id": subject_id,

        "topic_id": topic["id"],

        "question_type_id": question_type_id,

        "difficulty_level_id": difficulty["id"],

        "question_text": record["question_text"].strip(),

        "answer_key": {

            "source_question_id": source_question_id,

            "source_exam_uid": record.get("source_exam_uid"),

            "source_year": record.get("source_year"),

            "source_url": record.get("source_url"),

            "source_answer_letter": record["answer_key"]["source_answer_letter"],

            "correct_option_order": record["correct_answer_order"],

            "correct_option": correct_option["option_text"],

            "answer_source": record.get("answer_source"),

        },

        "explanation": record.get("explanation", "").strip(),

        "question_status": "validated",

        "active": True,

    }



    option_payloads = [

        {

            "option_order": int(option["option_order"]),

            "option_text": str(option["option_text"]).strip(),

            "is_correct": bool(option["is_correct"]),

        }

        for option in record["options"]

    ]



    return question_payload, option_payloads





def resolve_topics(

    supabase: Client,

    exam_profile_id: str,

    subject_id: str,

    records: list[dict[str, Any]],

) -> dict[str, dict[str, Any]]:

    topic_names = sorted({str(r["topic_name"]) for r in records})

    resolved: dict[str, dict[str, Any]] = {}



    for topic_name in topic_names:

        topic = one_or_none(

            supabase.table("topics")

            .select("id, topic_name")

            .eq("exam_profile_id", exam_profile_id)

            .eq("exam_subject_id", subject_id)

            .eq("topic_name", topic_name)

            .eq("active", True)

            .execute(),

            f"active topic '{topic_name}'",

        )

        if not topic:

            raise RuntimeError(

                f"Active GATE Computer Science topic not found: {topic_name}"

            )

        resolved[topic_name] = topic



    return resolved





def main() -> None:

    parser = argparse.ArgumentParser(

        description="Import GATE CSE staging data into QGenAI."

    )

    parser.add_argument(

        "--import",

        dest="do_import",

        action="store_true",

        help="Actually insert the 40 questions and their 160 options.",

    )

    args = parser.parse_args()



    staging = load_staging_file()

    records = staging["records"]



    for record in records:

        validate_record(record)



    supabase = make_client()

    master = fetch_master_data(supabase)



    topics = resolve_topics(

        supabase,

        master["exam"]["id"],

        master["subject"]["id"],

        records,

    )



    master.update({

        f"topic_{name}": topic

        for name, topic in topics.items()

    })



    print("=" * 60)

    print("QGenAI GATE CSE IMPORT")

    print("=" * 60)

    print(f"Input: {INPUT_FILE}")

    print(f"Records: {len(records)}")

    print(f"Exam: {master['exam']['exam_name']}")

    print(f"Subject: {master['subject']['subject_name']}")

    print(f"Question type: {master['question_type']['display_name']}")

    print(f"Topics: {', '.join(sorted(topics))}")

    print()



    existing = 0

    for record in records:

        found = find_existing_question(

            supabase,

            master["exam"]["id"],

            str(record["source_question_id"]),

        )

        if found:

            existing += 1



    print(f"Already imported: {existing}")

    print(f"New to import: {len(records) - existing}")

    print()



    if not args.do_import:

        print("DRY RUN ONLY")

        print("No database rows were inserted or changed.")

        print()

        print("When the dry run looks correct, run:")

        print(

            r"python .\backend\scripts\import_gate_staging.py --import"

        )

        return



    inserted_questions = 0

    skipped_existing = 0

    inserted_options = 0



    for index, record in enumerate(records, start=1):

        source_id = str(record["source_question_id"])



        if find_existing_question(

            supabase,

            master["exam"]["id"],

            source_id,

        ):

            skipped_existing += 1

            print(f"[{index:02d}/40] SKIP existing {source_id}")

            continue



        question_payload, option_payloads = build_question_payload(

            record,

            master,

        )



        question_response = (

            supabase.table("questions")

            .insert(question_payload)

            .execute()

        )



        question_row = one_or_none(

            question_response,

            f"inserted question {source_id}",

        )

        if not question_row:

            raise RuntimeError(f"Question insert returned no row: {source_id}")



        question_id = question_row["id"]



        for option in option_payloads:

            supabase.table("question_options").insert(

                {

                    "question_id": question_id,

                    **option,

                }

            ).execute()

            inserted_options += 1



        inserted_questions += 1

        print(f"[{index:02d}/40] INSERT {source_id}")



    print()

    print("=" * 60)

    print("IMPORT COMPLETE")

    print("=" * 60)

    print(f"Questions inserted: {inserted_questions}")

    print(f"Existing skipped:   {skipped_existing}")

    print(f"Options inserted:   {inserted_options}")

    print()

    print("Next: verify the GATE question counts in Supabase before testing Practice.")





if __name__ == "__main__":

    main()