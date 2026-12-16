import os
import re
import sqlite3
from datetime import datetime, timezone
from io import BytesIO

import pandas as pd

DB_PATH = os.getenv("UJAP_DB_PATH", "ujap_members.db")

COLUMNS = [
    "member_id", "student_number", "membership_id", "first_name", "middle_name",
    "last_name", "gender", "date_of_birth", "email", "phone", "country",
    "province", "city", "campus", "faculty", "course", "career_interests",
    "study_level", "expected_graduation_year", "membership_type", "registration_date",
]


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS members (
                member_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_number TEXT,
                membership_id TEXT,
                first_name TEXT NOT NULL,
                middle_name TEXT,
                last_name TEXT NOT NULL,
                gender TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                country TEXT NOT NULL,
                province TEXT NOT NULL,
                city TEXT NOT NULL,
                campus TEXT NOT NULL,
                faculty TEXT NOT NULL,
                course TEXT NOT NULL,
                career_interests TEXT,
                study_level TEXT NOT NULL,
                expected_graduation_year INTEGER,
                membership_type TEXT NOT NULL,
                registration_date TEXT NOT NULL
            )
        """)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_members_email ON members(email)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_members_student_number ON members(student_number)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_membership_id ON members(membership_id)")


def validate_member(member):
    required = {
        "first_name": "First Name",
        "last_name": "Last Name",
        "gender": "Gender",
        "date_of_birth": "Date of Birth",
        "email": "Email Address",
        "phone": "Phone Number",
        "country": "Country",
        "province": "Province",
        "city": "City/Town",
        "campus": "Campus",
        "faculty": "Faculty",
        "course": "Course",
        "study_level": "Study Level",
        "membership_type": "Membership Type",
    }
    errors = [f"{label} is required." for key, label in required.items() if not str(member.get(key, "")).strip()]

    email = member.get("email", "").strip()
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors.append("Please enter a valid email address.")

    phone = member.get("phone", "").strip()
    digits = re.sub(r"\D", "", phone)
    if phone and (len(digits) < 7 or len(digits) > 15):
        errors.append("Please enter a valid phone number (7 to 15 digits).")

    year = member.get("expected_graduation_year")
    if year not in (None, "", 0):
        current_year = datetime.now().year
        if int(year) < current_year - 1 or int(year) > current_year + 12:
            errors.append("Please check the expected graduation year.")

    return errors


def add_member(member):
    init_db()
    email = member["email"].strip().lower()
    student_number = member.get("student_number", "").strip()
    membership_id = member.get("membership_id", "").strip()

    with get_connection() as connection:
        existing = connection.execute(
            "SELECT member_id FROM members WHERE lower(email) = ? LIMIT 1", (email,)
        ).fetchone()
        if existing:
            return {"success": False, "message": "This email address is already registered."}

        if student_number:
            existing = connection.execute(
                "SELECT member_id FROM members WHERE student_number = ? LIMIT 1", (student_number,)
            ).fetchone()
            if existing:
                return {"success": False, "message": "This student number is already registered."}

        if membership_id:
            existing = connection.execute(
                "SELECT member_id FROM members WHERE membership_id = ? LIMIT 1", (membership_id,)
            ).fetchone()
            if existing:
                return {"success": False, "message": "This Membership ID is already registered."}

        values = {key: member.get(key) for key in COLUMNS if key not in ("member_id", "registration_date")}
        values["registration_date"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        columns = list(values.keys())
        placeholders = ", ".join(["?"] * len(columns))
        connection.execute(
            f"INSERT INTO members ({', '.join(columns)}) VALUES ({placeholders})",
            [values[column] for column in columns],
        )
    return {"success": True, "message": "Registration saved."}


def get_members():
    init_db()
    with get_connection() as connection:
        rows = connection.execute(
            f"SELECT {', '.join(COLUMNS)} FROM members ORDER BY registration_date DESC"
        ).fetchall()
    return pd.DataFrame([dict(row) for row in rows], columns=COLUMNS)


def get_dashboard_data():
    members = get_members()
    if members.empty:
        duplicates = pd.DataFrame(columns=COLUMNS)
        incomplete_count = 0
    else:
        duplicate_mask = pd.Series(False, index=members.index)
        for column in ["email", "student_number", "membership_id"]:
            values = members[column].fillna("").astype(str).str.strip()
            valid = values.ne("")
            duplicate_mask |= valid & values.duplicated(keep=False)
        duplicates = members[duplicate_mask].copy()

        required_for_review = ["first_name", "last_name", "email", "phone", "campus", "faculty"]
        incomplete_count = int(
            members[required_for_review].apply(
                lambda row: any(not str(value).strip() for value in row), axis=1
            ).sum()
        )
    return {
        "members": members,
        "duplicates": duplicates,
        "incomplete_count": incomplete_count,
    }


def export_members_excel(dataframe):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Members")
    output.seek(0)
    return output.getvalue()
