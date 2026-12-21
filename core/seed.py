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

# 30 students across 3 sections: A01-A10, B01-B10, C01-C10
STUDENTS = [
    # Section A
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
    # Section B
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
    # Section C
    ("C01", "Pranav Chatterjee", "C"),
    ("C02", "Nandini Bose", "C"),
    ("C03", "Ritik Malhotra", "C"),
    ("C04", "Ishita Banerjee", "C"),
    ("C05", "Yash Tiwari", "C"),
    ("C06", "Shreya Sen", "C"),
    ("C07", "Harshvardhan Dubey", "C"),
    ("C08", "Pooja Chakraborty", "C"),
    ("C09", "Nikhil Dutta", "C"),
    ("C10", "Ankita Roy", "C"),
]

# code, name, faculty
SUBJECTS = [
    ("CS301", "Data Structures", "Dr. Anita Sharma"),
    ("CS302", "Operating Systems", "Prof. Rajiv Mehta"),
    ("CS303", "Database Management Systems", "Dr. Sneha Reddy"),
    ("CS304", "Computer Networks", "Prof. Vikram Singh"),
    ("CS305", "Software Engineering", "Dr. Pooja Nair"),
]

# Target overall attendance rate per roll number.
# Mix targets 9 shortage students (<75%) spread across Sections A, B, and C
# (both critical <62% and borderline 68-74%).
TARGET_RATE = {
    # Section A (3 shortage: A05, A07, A09)
    "A01": 0.95, "A02": 0.90, "A03": 0.96, "A04": 0.85, "A05": 0.72,
    "A06": 0.92, "A07": 0.64, "A08": 0.88, "A09": 0.70, "A10": 0.94,
    # Section B (3 shortage: B06, B09, B10)
    "B01": 0.91, "B02": 0.83, "B03": 0.79, "B04": 0.78, "B05": 0.89,
    "B06": 0.58, "B07": 0.92, "B08": 0.77, "B09": 0.52, "B10": 0.71,
    # Section C (3 shortage: C04, C07, C09)
    "C01": 0.88, "C02": 0.84, "C03": 0.81, "C04": 0.60, "C05": 0.86,
    "C06": 0.90, "C07": 0.68, "C08": 0.76, "C09": 0.54, "C10": 0.82,
}

# Per-subject absence multiplier so subjects differ visibly in charts.
SUBJECT_BIAS = {
    "CS301": 0.82,  # strongest attendance
    "CS302": 1.05,
    "CS303": 0.96,
    "CS304": 1.24,  # lowest attendance
    "CS305": 1.00,
}

# Per-section, per-subject slight absence offset so A, B, and C separate
# clearly in the grouped bar chart.
SECTION_SUBJECT_BIAS = {
    "A": {"CS301": 0.72, "CS302": 0.85, "CS303": 0.78, "CS304": 0.90, "CS305": 0.80},
    "B": {"CS301": 0.95, "CS302": 1.15, "CS303": 1.05, "CS304": 1.32, "CS305": 1.08},
    "C": {"CS301": 1.12, "CS302": 0.92, "CS303": 1.20, "CS304": 1.10, "CS305": 1.26},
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
        writer = csv.DictWriter(f, fieldnames=["roll_no", "name", "section", "email"])
        writer.writeheader()
        for roll, name, section in STUDENTS:
            writer.writerow({
                "roll_no": roll,
                "name": name,
                "section": section,
                "email": "",
            })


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

    rows: list[dict] = []
    for roll, _name, section in STUDENTS:
        total_absences = round((1 - TARGET_RATE[roll]) *
                               SESSIONS_PER_SUBJECT * len(subject_codes))
        sec_bias = SECTION_SUBJECT_BIAS.get(section, {})
        weights = [
            SUBJECT_BIAS[code] * sec_bias.get(code, 1.0)
            for code in subject_codes
        ]
        weight_sum = sum(weights)
        for code, weight in zip(subject_codes, weights):
            subject_absences = round(total_absences * weight / weight_sum)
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
