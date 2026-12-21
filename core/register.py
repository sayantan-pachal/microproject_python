"""AttendanceRegister: typed CSV-backed attendance engine.

Reads/writes students.csv, subjects.csv and attendance.csv through a single
in-memory model shared by the CLI, the Flask web dashboard and the tests.
All CSV writes are atomic (temp file in the same directory + os.replace) and
guarded by a threading lock so the Flask dev server and CLI can coexist.
"""

from __future__ import annotations

import csv
import os
import re
import threading
import tempfile
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Iterable

from models.person import Student, Faculty
from models.subject import Subject

from core.constants import (
    SHORTAGE_THRESHOLD,
    STATUS_PRESENT,
    STATUS_ABSENT,
    VALID_STATUSES,
    CSV_ENCODING,
)

_THRESHOLD = Fraction(SHORTAGE_THRESHOLD, 100)  # 75% -> 3/4
_TOKEN_SPLIT = re.compile(r"[,\s;]+")


class AttendanceError(ValueError):
    """Raised for validation / business-rule violations."""


class AttendanceConflict(AttendanceError):
    """Raised when marking attendance for a (date, subject, section) slice
    that already exists and overwrite=False.

    Attributes carry the information the CLI/Web UI need to ask for explicit
    confirmation before replacing only that slice.
    """

    def __init__(self, date_str: str, subject_code: str, section: str,
                 existing_rows: int, already_marked: list[dict]) -> None:
        super().__init__(
            f"Attendance already recorded for {date_str} / {subject_code} / "
            f"section {section} ({existing_rows} student rows). "
            "Pass overwrite=True to replace only this slice."
        )
        self.date_str = date_str
        self.subject_code = subject_code
        self.section = section
        self.existing_rows = existing_rows
        self.already_marked = already_marked


class AttendanceRegister:
    """In-memory attendance register backed by three CSV files."""

    def __init__(
        self,
        students_csv: str | Path | None = None,
        subjects_csv: str | Path | None = None,
        attendance_csv: str | Path | None = None,
        auto_load: bool = True,
    ) -> None:
        from core.constants import (
            STUDENTS_CSV, SUBJECTS_CSV, ATTENDANCE_CSV,
        )
        self.students_csv = Path(students_csv or STUDENTS_CSV)
        self.subjects_csv = Path(subjects_csv or SUBJECTS_CSV)
        self.attendance_csv = Path(attendance_csv or ATTENDANCE_CSV)

        self._lock = threading.RLock()

        self._students: dict[str, Student] = {}
        self._subjects: dict[str, Subject] = {}
        self._faculty: dict[str, Faculty] = {}
        # (date, subject_code, roll_no) -> status
        self._records: dict[tuple[str, str, str], str] = {}
        # Last-known (st_mtime_ns, st_size) for each CSV, used to detect
        # external writes (e.g. another terminal/process) and auto-reload.
        self._csv_signatures: dict[str, tuple[int, int] | None] = {}

        self._loaded = False
        if auto_load:
            self.reload()

    # ------------------------------------------------------------------ load
    def reload(self) -> None:
        """Load all three CSVs into memory (idempotent)."""
        with self._lock:
            self._students = self._load_students()
            self._subjects, self._faculty = self._load_subjects()
            self._records = self._load_attendance()
            self._loaded = True
            self._record_csv_signatures()

    def _csv_signature(self, path: Path) -> tuple[int, int] | None:
        """Return (st_mtime_ns, st_size) for *path*, or None if missing."""
        try:
            st = path.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _record_csv_signatures(self) -> None:
        """Snapshot the on-disk signatures of the three CSV files."""
        self._csv_signatures = {
            "students": self._csv_signature(self.students_csv),
            "subjects": self._csv_signature(self.subjects_csv),
            "attendance": self._csv_signature(self.attendance_csv),
        }

    def _sync_if_stale(self) -> None:
        """Reload per-file from disk if any CSV was modified externally.

        Safe to call repeatedly; only reloads a file whose (mtime_ns, size)
        differs from the last recorded snapshot. Own writes update the
        snapshot via ``_record_csv_signatures`` after saving, so they never
        cause a spurious reload. Reloading per-file preserves in-memory state
        for files that did not change (important when a test/populator seeds
        only students/subjects while attendance.csv is empty on disk).
        """
        with self._lock:
            current = {
                "students": self._csv_signature(self.students_csv),
                "subjects": self._csv_signature(self.subjects_csv),
                "attendance": self._csv_signature(self.attendance_csv),
            }
            changed = False
            if current["students"] != self._csv_signatures.get("students"):
                self._students = self._load_students()
                changed = True
            if current["subjects"] != self._csv_signatures.get("subjects"):
                self._subjects, self._faculty = self._load_subjects()
                changed = True
            if current["attendance"] != self._csv_signatures.get("attendance"):
                self._records = self._load_attendance()
                changed = True
            if changed:
                self._loaded = True
                self._csv_signatures = current

    def _load_students(self) -> dict[str, Student]:
        students: dict[str, Student] = {}
        if not self.students_csv.exists():
            return students
        with open(self.students_csv, encoding=CSV_ENCODING, newline="") as f:
            for row in csv.DictReader(f):
                roll = (row.get("roll_no") or "").strip().upper()
                if not roll:
                    continue
                students[roll] = Student(
                    roll_no=roll,
                    name=(row.get("name") or "").strip(),
                    section=(row.get("section") or "").strip().upper(),
                    email=(row.get("email") or "").strip() or None,
                )
        return students

    def _load_subjects(self) -> tuple[dict[str, Subject], dict[str, Faculty]]:
        subjects: dict[str, Subject] = {}
        faculty: dict[str, Faculty] = {}
        if not self.subjects_csv.exists():
            return subjects, faculty
        with open(self.subjects_csv, encoding=CSV_ENCODING, newline="") as f:
            for row in csv.DictReader(f):
                code = (row.get("code") or "").strip().upper()
                if not code:
                    continue
                faculty_name = (row.get("faculty") or "").strip() or "Unassigned"
                fid = re.sub(r"[^A-Za-z0-9]+", "", faculty_name).upper() or "FACULTY"
                fac = faculty.get(fid)
                if fac is None:
                    fac = Faculty(faculty_id=fid, name=faculty_name,
                                  department=None, subject_codes=[])
                    faculty[fid] = fac
                fac.subject_codes = tuple(
                    sorted(set(list(fac.subject_codes) + [code]))
                )
                subjects[code] = Subject(code=code, name=(row.get("name") or "").strip(),
                                         faculty=fac)
        return subjects, faculty

    def _load_attendance(self) -> dict[tuple[str, str, str], str]:
        records: dict[tuple[str, str, str], str] = {}
        if not self.attendance_csv.exists():
            return records
        with open(self.attendance_csv, encoding=CSV_ENCODING, newline="") as f:
            for row in csv.DictReader(f):
                date_str = (row.get("date") or "").strip()
                subject = (row.get("subject") or "").strip().upper()
                roll = (row.get("roll_no") or "").strip().upper()
                status = (row.get("status") or "").strip().upper()
                if not (date_str and subject and roll and status):
                    continue
                records[(date_str, subject, roll)] = status
        return records

    # ---------------------------------------------------------------- saves
    def _atomic_write_csv(self, path: Path, fieldnames: list[str],
                          rows: Iterable[dict]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=str(path.parent),
                                        prefix=path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding=CSV_ENCODING, newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in rows:
                    writer.writerow(row)
            os.replace(tmp_name, path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def _save_students(self) -> None:
        rows = [
            {"roll_no": s.roll_no, "name": s.name, "section": s.section,
             "email": s.email or ""}
            for s in self._students.values()
        ]
        rows.sort(key=lambda r: r["roll_no"])
        self._atomic_write_csv(self.students_csv,
                               ["roll_no", "name", "section", "email"], rows)
        self._record_csv_signatures()

    def _save_subjects(self) -> None:
        rows = [
            {"code": s.code, "name": s.name,
             "faculty": s.faculty.name if s.faculty else ""}
            for s in self._subjects.values()
        ]
        rows.sort(key=lambda r: r["code"])
        self._atomic_write_csv(self.subjects_csv,
                               ["code", "name", "faculty"], rows)
        self._record_csv_signatures()

    def _save_attendance(self) -> None:
        rows = [
            {"date": d, "subject": s, "roll_no": r, "status": st}
            for (d, s, r), st in self._records.items()
        ]
        rows.sort(key=lambda r: (r["date"], r["subject"], r["roll_no"]))
        self._atomic_write_csv(self.attendance_csv,
                               ["date", "subject", "roll_no", "status"], rows)
        self._record_csv_signatures()

    # ------------------------------------------------------------- students
    def list_students(self) -> list[Student]:
        self._sync_if_stale()
        return sorted(self._students.values(), key=lambda s: s.roll_no)

    def search_students(self, query: str) -> list[Student]:
        self._sync_if_stale()
        q = query.strip().lower()
        if not q:
            return self.list_students()
        return [s for s in self.list_students()
                if q in s.roll_no.lower() or q in s.name.lower()
                or q in s.section.lower()]

    def get_student(self, roll_no: str) -> Student | None:
        self._sync_if_stale()
        return self._students.get(roll_no.strip().upper())

    def add_student(self, student: Student) -> None:
        self._sync_if_stale()
        roll = student.roll_no
        if roll in self._students:
            raise AttendanceError(f"Roll number {roll} already exists.")
        self._students[roll] = student
        self._save_students()

    def update_student(self, roll_no: str, /, **fields) -> None:
        self._sync_if_stale()
        roll = roll_no.strip().upper()
        student = self._students.get(roll)
        if student is None:
            raise AttendanceError(f"Roll number {roll} not found.")
        if "roll_no" in fields:
            new_roll = fields["roll_no"].strip().upper()
            if new_roll != roll and new_roll in self._students:
                raise AttendanceError(f"Roll number {new_roll} already exists.")
            del self._students[roll]
            roll = new_roll
            student.roll_no = roll
        for key, value in fields.items():
            if key == "roll_no":
                continue
            if hasattr(student, key):
                setattr(student, key, value)
        student.section = student.section.strip().upper()
        self._students[roll] = student
        self._save_students()

    def delete_student(self, roll_no: str, cascade: bool = False) -> dict:
        self._sync_if_stale()
        roll = roll_no.strip().upper()
        if roll not in self._students:
            raise AttendanceError(f"Roll number {roll} not found.")
        linked = sum(1 for (_, _, r) in self._records if r == roll)
        if linked and not cascade:
            return {"deleted": False, "linked_rows": linked,
                    "cascade_required": True}
        if linked and cascade:
            keys = [k for k in self._records if k[2] == roll]
            for k in keys:
                del self._records[k]
            self._save_attendance()
        del self._students[roll]
        self._save_students()
        return {"deleted": True, "linked_rows": linked}

    # ------------------------------------------------------------- subjects
    def list_subjects(self) -> list[Subject]:
        self._sync_if_stale()
        return sorted(self._subjects.values(), key=lambda s: s.code)

    def search_subjects(self, query: str) -> list[Subject]:
        self._sync_if_stale()
        q = query.strip().lower()
        if not q:
            return self.list_subjects()
        return [s for s in self.list_subjects()
                if q in s.code.lower() or q in s.name.lower()
                or (s.faculty and q in s.faculty.name.lower())]

    def get_subject(self, code: str) -> Subject | None:
        self._sync_if_stale()
        return self._subjects.get(code.strip().upper())

    def add_subject(self, subject: Subject) -> None:
        self._sync_if_stale()
        code = subject.code
        if code in self._subjects:
            raise AttendanceError(f"Subject code {code} already exists.")
        self._subjects[code] = subject
        self._sync_faculty(subject)
        self._save_subjects()

    def update_subject(self, code: str, /, **fields) -> None:
        self._sync_if_stale()
        code = code.strip().upper()
        subject = self._subjects.get(code)
        if subject is None:
            raise AttendanceError(f"Subject code {code} not found.")
        if "code" in fields:
            new_code = fields["code"].strip().upper()
            if new_code != code and new_code in self._subjects:
                raise AttendanceError(f"Subject code {new_code} already exists.")
            # re-key attendance rows for the old subject code
            keys = [k for k in self._records if k[1] == code]
            for k in keys:
                d, _, r = k
                st = self._records.pop(k)
                self._records[(d, new_code, r)] = st
            code = new_code
            subject.code = code
        for key, value in fields.items():
            if key == "code":
                continue
            if hasattr(subject, key):
                setattr(subject, key, value)
        if "faculty" in fields:
            self._sync_faculty(subject)
        self._subjects[code] = subject
        self._save_subjects()

    def _sync_faculty(self, subject: Subject) -> None:
        if subject.faculty is None:
            return
        fid = subject.faculty.faculty_id
        fac = self._faculty.get(fid)
        if fac is None:
            fac = Faculty(faculty_id=fid, name=subject.faculty.name,
                          department=subject.faculty.department,
                          subject_codes=[])
            self._faculty[fid] = fac
        if subject.code not in fac.subject_codes:
            fac.subject_codes = tuple(sorted(set(list(fac.subject_codes) +
                                                 [subject.code])))

    def delete_subject(self, code: str, cascade: bool = False) -> dict:
        self._sync_if_stale()
        code = code.strip().upper()
        if code not in self._subjects:
            raise AttendanceError(f"Subject code {code} not found.")
        linked = sum(1 for (_, s, _) in self._records if s == code)
        if linked and not cascade:
            return {"deleted": False, "linked_rows": linked,
                    "cascade_required": True}
        if linked and cascade:
            keys = [k for k in self._records if k[1] == code]
            for k in keys:
                del self._records[k]
            self._save_attendance()
        del self._subjects[code]
        self._save_subjects()
        return {"deleted": True, "linked_rows": linked}

    # ------------------------------------------------------------ marking
    @staticmethod
    def _normalize_rolls(absentee_rolls: Iterable[str]) -> list[str]:
        seen: set[str] = set()
        normalized: list[str] = []
        for raw in absentee_rolls:
            token = str(raw).strip().upper()
            if not token or token in seen:
                continue
            seen.add(token)
            normalized.append(token)
        return normalized

    def mark_attendance(self, date_str: str, subject_code: str, section: str,
                        absentee_rolls: Iterable[str] | None = None,
                        overwrite: bool = False) -> dict:
        """Mark attendance for every student in *section*.

        *absentee_rolls* lists roll numbers to mark absent; every other
        student in the section is marked present. An empty list means 0
        absentees (all present).

        Raises AttendanceError on validation failure (no partial writes) and
        AttendanceConflict when the slice already exists and overwrite=False.
        """
        date_str = date_str.strip()
        subject_code = subject_code.strip().upper()
        section = section.strip().upper()

        # Pick up any external writes (e.g. another terminal/process) before
        # reading in-memory state.
        self._sync_if_stale()

        try:
            date.fromisoformat(date_str)
        except ValueError:
            raise AttendanceError(
                f"Invalid date '{date_str}'. Use ISO format YYYY-MM-DD."
            ) from None

        if subject_code not in self._subjects:
            raise AttendanceError(f"Subject code {subject_code} does not exist.")

        section_students = [s for s in self._students.values()
                            if s.section == section]
        if not section_students:
            raise AttendanceError(f"No students found in section {section}.")

        absentee_set = set(self._normalize_rolls(absentee_rolls or []))

        invalid: list[str] = []
        wrong_section: list[str] = []
        for roll in absentee_set:
            student = self._students.get(roll)
            if student is None:
                invalid.append(roll)
            elif student.section != section:
                wrong_section.append(roll)
        if invalid or wrong_section:
            details = []
            if invalid:
                details.append("unknown roll numbers: " + ", ".join(invalid))
            if wrong_section:
                details.append("wrong section: " + ", ".join(wrong_section))
            raise AttendanceError("Rejected absentee roll numbers - " +
                                  "; ".join(details) +
                                  ". No attendance was written.")

        existing_keys = [(d, s, r) for (d, s, r) in self._records
                         if d == date_str and s == subject_code
                         and self._students.get(r, None) and
                         self._students[r].section == section]
        if existing_keys and not overwrite:
            already_marked = [
                {"roll_no": r, "name": self._students[r].name,
                 "status": self._records[(date_str, subject_code, r)]}
                for (_, _, r) in existing_keys
            ]
            raise AttendanceConflict(date_str, subject_code, section,
                                     len(existing_keys), already_marked)

        marked = 0
        present = 0
        absent = 0
        for student in section_students:
            status = STATUS_ABSENT if student.roll_no in absentee_set \
                else STATUS_PRESENT
            key = (date_str, subject_code, student.roll_no)
            if key not in self._records:
                marked += 1
            self._records[key] = status
            if status == STATUS_PRESENT:
                present += 1
            else:
                absent += 1
        self._save_attendance()
        return {
            "date": date_str,
            "subject": subject_code,
            "section": section,
            "marked": marked,
            "present": present,
            "absent": absent,
            "overwritten": len(existing_keys) if existing_keys else 0,
        }

    # ------------------------------------------------------------ analytics
    def _records_for_student(self, roll_no: str,
                             subject_code: str | None = None) -> list[str]:
        statuses = []
        for (d, s, r), st in self._records.items():
            if r != roll_no:
                continue
            if subject_code is not None and s != subject_code:
                continue
            statuses.append(st)
        return statuses

    def _pct(self, present: int, total: int) -> dict:
        if total == 0:
            return {"present": present, "total": total, "percentage": None,
                    "below_threshold": False, "classes_needed": 0}
        pct = round(present / total * 100, 2)
        below = present * _THRESHOLD.denominator < total * _THRESHOLD.numerator
        needed = self._recovery_needed(present, total) if below else 0
        return {"present": present, "total": total, "percentage": pct,
                "below_threshold": below, "classes_needed": needed}

    @staticmethod
    def _recovery_needed(present: int, total: int) -> int:
        """Consecutive classes needed to reach SHORTAGE_THRESHOLD.

        Exact integer/Fraction math: ceil((r*T - P) / (1 - r)); for 75% this
        is max(0, 3*T - 4*P).
        """
        if total == 0:
            return 0
        r = _THRESHOLD
        if present * r.denominator >= total * r.numerator:
            return 0
        value = (r * total - present) / (1 - r)
        import math
        return max(0, int(__import__("math").ceil(value)))

    def student_overall(self, roll_no: str) -> dict | None:
        student = self.get_student(roll_no)
        if student is None:
            return None
        statuses = self._records_for_student(roll_no)
        return {"student": student,
                **self._pct(statuses.count(STATUS_PRESENT), len(statuses))}

    def student_subject(self, roll_no: str, subject_code: str) -> dict | None:
        student = self.get_student(roll_no)
        subject = self.get_subject(subject_code)
        if student is None or subject is None:
            return None
        statuses = self._records_for_student(roll_no, subject_code)
        return {"student": student, "subject": subject,
                **self._pct(statuses.count(STATUS_PRESENT), len(statuses))}

    def student_all_subjects(self, roll_no: str) -> dict | None:
        student = self.get_student(roll_no)
        if student is None:
            return None
        per_subject = []
        for code, subject in self._subjects.items():
            statuses = self._records_for_student(roll_no, code)
            per_subject.append({
                "subject": subject,
                **self._pct(statuses.count(STATUS_PRESENT), len(statuses)),
            })
        overall = self.student_overall(roll_no)
        return {"student": student, "overall": overall,
                "subjects": per_subject}

    def shortage_students(self, section: str | None = None) -> list[dict]:
        """Students whose overall attendance is below SHORTAGE_THRESHOLD."""
        self._sync_if_stale()
        result: list[dict] = []
        for student in self._students.values():
            if section is not None and student.section != section:
                continue
            stats = self.student_overall(student.roll_no)
            if stats and stats["total"] > 0 and stats["below_threshold"]:
                result.append(stats)
        result.sort(key=lambda item: (item["percentage"] or 100.0,
                                      item["student"].roll_no))
        return result

    def summary(self) -> dict:
        self._sync_if_stale()
        total_students = len(self._students)
        total_subjects = len(self._subjects)
        total_classes = len(self._records)
        all_pcts: list[float] = []
        shortage_count = 0
        for student in self._students.values():
            stats = self.student_overall(student.roll_no)
            if stats["total"] > 0:
                all_pcts.append(stats["percentage"])  # type: ignore[arg-type]
                if stats["below_threshold"]:
                    shortage_count += 1
        avg_pct = round(sum(all_pcts) / len(all_pcts), 2) if all_pcts else None
        return {
            "total_students": total_students,
            "total_subjects": total_subjects,
            "total_classes": total_classes,
            "overall_avg_pct": avg_pct,
            "shortage_count": shortage_count,
        }

    def daily_attendance(self) -> list[dict]:
        """Overall attendance % per date, chronological."""
        self._sync_if_stale()
        by_date: dict[str, list[str]] = {}
        for (d, _s, _r), st in self._records.items():
            by_date.setdefault(d, []).append(st)
        out: list[dict] = []
        for d in sorted(by_date):
            statuses = by_date[d]
            pct = round(statuses.count(STATUS_PRESENT) / len(statuses) * 100,
                        2) if statuses else None
            out.append({"date": d, "present": statuses.count(STATUS_PRESENT),
                        "total": len(statuses), "percentage": pct})
        return out

    def subject_section_averages(self) -> dict[str, dict[str, float]]:
        """Per subject -> per section average % (students with classes > 0)."""
        self._sync_if_stale()
        result: dict[str, dict[str, float]] = {}
        sections = sorted({s.section for s in self._students.values()})
        for code, subject in self._subjects.items():
            result[code] = {}
            for section in sections:
                rolls = [s.roll_no for s in self._students.values()
                         if s.section == section]
                pcts = []
                for roll in rolls:
                    statuses = self._records_for_student(roll, code)
                    if not statuses:
                        continue
                    pcts.append(statuses.count(STATUS_PRESENT) /
                                len(statuses) * 100)
                if pcts:
                    result[code][section] = round(sum(pcts) / len(pcts), 2)
        return result

    def sections(self) -> list[str]:
        self._sync_if_stale()
        return sorted({s.section for s in self._students.values()})
