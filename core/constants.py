"""Shared constants and filesystem paths for the attendance system."""

from pathlib import Path

# --- Application paths ------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EXPORTS_DIR = BASE_DIR / "exports"

STUDENTS_CSV = DATA_DIR / "students.csv"
SUBJECTS_CSV = DATA_DIR / "subjects.csv"
ATTENDANCE_CSV = DATA_DIR / "attendance.csv"

# --- Thresholds & statuses --------------------------------------------------
SHORTAGE_THRESHOLD = 75  # percent

STATUS_PRESENT = "P"
STATUS_ABSENT = "A"
VALID_STATUSES = {STATUS_PRESENT, STATUS_ABSENT}

CSV_ENCODING = "utf-8"

# --- HTTP-ish status aliases reused across CLI/Web/API ---------------------
OK = 200
BAD_REQUEST = 400
NOT_FOUND = 404
CONFLICT = 409
