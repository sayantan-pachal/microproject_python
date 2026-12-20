"""Deterministic sample-data generator.

Generates students.csv, subjects.csv and attendance.csv ONLY when a CSV is
missing; existing user data is never overwritten. All randomness uses a fixed
seed so the seed output is stable across runs.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from core.constants import (
    STUDENTS_CSV, SUBJECTS_CSV, ATTENDANCE_CSV, CSV_ENCODING,
)

RANDOM_SEED = 20240620

# roll_no, name, section
STUDENTS = [
    ("A01", "Aarav Desai", "A"),
    ("A02", "Vihaan Nair", "A"),
    ("A03", "Kavya Reddy", "A"),
    ("A04", "Arjun Patel", "A"),
    ("A05", "Ananya Iyer", "A"),
    ("A06", "Siddharth Joshi", "A"),
    ("A07", "Diya Menon", "A"),
    ("A08", "Rohan Shah", "A"),
    ("A09", "Meera Kulkarni", "A"),
    ("A10", "Aditi Verma", "A"),
    ("A11", "Kabir Das", "A"),
    ("A12", "Neha Agarwal", "A"),
    ("A13", "Riya Srinivasan", "A"),
    ("A14", "Dev Mukherjee", "A"),
    ("B01", "Aryan Singh", "B"),
    ("B02", "Sneha Rao", "B"),
    ("B03", "Karthik Pillai", "B"),
    ("B04", "Ishaan Ghosh", "B"),
    ("B05", "Zara Khan", "B"),
    ("B06", "Aisha Malik", "B"),
    ("B07", "Varun Reddy", "B"),
    ("B08", "Tanya Joshi", "B"),
    ("B09", "Farhan Ansari", "B"),
    ("B10", "Kavita Nair", "B"),
    ("B11", "Rohit Shetty", "B"),
    ("B12", "Simran Kaur", "B"),
    ("B13", "Akash Verma", "B"),
    ("B14", "Mira Deshpande", "B"),
]

# code, name, faculty
SUBJECTS = [
    ("CS301", "Data Structures", "Dr. Anita Sharma"),
    ("CS302", "Operating Systems", "Prof. Rajiv Mehta"),
    ("CS303", "Database Management Systems", "Dr. Sneha Reddy"),
    ("CS304", "Computer Networks", "Prof. Vikram Singh"),
    ("CS305", "Software Engineering", "Dr. Pooja Nair"),
]

# Target overall attendance rate per roll number. Values below 0.75 produce
# shortage students; the mix targets ~8 students under 75% (critical <60%
# plus borderline 68-74%).
TARGET_RATE = {
    "A01": 0.94, "A02": 0.88, "A03": 0.96, "A04": 0.83, "A05": 0.72,
    "A06": 0.90, "A07": 0.65, "A08": 0.86, "A09": 0.70, "A10": 0.95,
    "A11": 0.55, "A12": 0.81, "A13": 0.74, "A14": 0.89,
    "B01": 0.93, "B02": 0.84, "B03": 0.79, "B04": 0.77, "B05": 0.91,
    "B06": 0.58, "B07": 0.95, "B08": 0.76, "B09": 0.50, "B10": 0.87,
    "B11": 0.71, "B12": 0.85, "B13": 0.73, "B14": 0.92,
}

# Per-subject attendance bias so subjects/sections differ visibly in charts.
SUBJECT_BIAS = {
    "CS301": 0.85,  # high attendance
    "CS302": 1.05,
    "CS303": 1.00,
    "CS304": 1.20,  # lower attendance
    "CS305": 1.00,
}

# One weekday per subject, anchored to a fixed recent date so results are
# stable regardless of when the project is first run.
SUBJECT_WEEKDAY = {
    "CS301": 0,  # Monday
    "CS302": 1,  # Tuesday
    "CS303": 2,  # Wednesday
    "CS304": 3,  # Thursday
    "CS305": 4,  # Friday
}
SESSIONS_PER_SUBJECT = 13
ANCHOR_DATE = date(2026, 12, 18)


def _weekday_on_or_before(start: date, weekday: int) -> date:
    days_back = (start.weekday() - weekday) % 7
    return start - timedelta(days=days_back)


def _class_dates(subject_code: str, count: int) -> list[str]:
    weekday = SUBJECT_WEEKDAY[subject_code]
    dates = []
    d = _weekday_on_or_before(ANCHOR_DATE, weekday)
    while len(dates) < count:
        dates.append(d.isoformat())
        d -= timedelta(days=7)
    return sorted(dates)


def _write_students(path: Path) -> None:
    with open(path, "w", encoding=CSV_ENCODING, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["roll_no", "name", "section"])
        writer.writeheader()
        for roll, name, section in STUDENTS:
            writer.writerow({"roll_no": roll, "name": name, "section": section})


def _write_subjects(path: Path) -> None:
    with open(path, "w", encoding=CSV_ENCODING, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["code", "name", "faculty"])
        writer.writeheader()
        for code, name, faculty in SUBJECTS:
            writer.writerow({"code": code, "name": name, "faculty": faculty})


def _write_attendance(path: Path, rng: random.Random) -> None:
    subject_codes = [code for code, _, _ in SUBJECTS]
    dates_by_subject = {
        code: _class_dates(code, SESSIONS_PER_SUBJECT) for code in subject_codes
    }
    bias_sum = sum(SUBJECT_BIAS.values())

    rows: list[dict] = []
    for roll, _name, section in STUDENTS:
        total_absences = round((1 - TARGET_RATE[roll]) *
                               SESSIONS_PER_SUBJECT * len(subject_codes))
        for code in subject_codes:
            subject_absences = round(
                total_absences * SUBJECT_BIAS[code] / bias_sum)
            subject_absences = max(0, min(subject_absences,
                                          SESSIONS_PER_SUBJECT))
            session_dates = list(dates_by_subject[code])
            absent_dates = set(rng.sample(session_dates, subject_absences))
            for d in session_dates:
                rows.append({
                    "date": d,
                    "subject": code,
                    "roll_no": roll,
                    "status": "A" if d in absent_dates else "P",
                })

    rows.sort(key=lambda r: (r["date"], r["subject"], r["roll_no"]))
    with open(path, "w", encoding=CSV_ENCODING, newline="") as f:
        writer = csv.DictWriter(f,
                                fieldnames=["date", "subject", "roll_no",
                                            "status"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def seed_if_missing() -> dict:
    """Create missing CSVs with deterministic sample data.

    Never overwrites an existing file. Returns a dict describing what was
    created.
    """
    created = {"students": False, "subjects": False, "attendance": False}
    rng = random.Random(RANDOM_SEED)

    if not STUDENTS_CSV.exists():
        STUDENTS_CSV.parent.mkdir(parents=True, exist_ok=True)
        _write_students(STUDENTS_CSV)
        created["students"] = True

    if not SUBJECTS_CSV.exists():
        SUBJECTS_CSV.parent.mkdir(parents=True, exist_ok=True)
        _write_subjects(SUBJECTS_CSV)
        created["subjects"] = True

    if not ATTENDANCE_CSV.exists():
        ATTENDANCE_CSV.parent.mkdir(parents=True, exist_ok=True)
        _write_attendance(ATTENDANCE_CSV, rng)
        created["attendance"] = True

    return created
