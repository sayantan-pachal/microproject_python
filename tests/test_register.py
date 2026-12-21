"""unittest suite for the AttendanceRegister core and Flask API."""

from __future__ import annotations

import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.register import AttendanceRegister, AttendanceError, AttendanceConflict
from core.constants import SHORTAGE_THRESHOLD, STUDENTS_CSV
import core.constants as constants
import core.exporter as exporter
import core.charts as charts
from web.app import create_app
from models.person import Student, Faculty
from models.subject import Subject

# Import the CLI module to confirm F-01 (SHORTAGE_THRESHOLD is importable
# and CLI Option 5 no longer raises NameError).
import cli  # noqa: E402


def make_register(tmpdir):
    """Build a register pointed at temp CSV files."""
    return AttendanceRegister(
        students_csv=Path(tmpdir) / "students.csv",
        subjects_csv=Path(tmpdir) / "subjects.csv",
        attendance_csv=Path(tmpdir) / "attendance.csv",
    )


class RecoveryMathTests(unittest.TestCase):
    def test_exact_recovery_math(self):
        reg = make_register(tempfile.mkdtemp())
        # P=14, T=20 (70%) -> need 4
        self.assertEqual(reg._recovery_needed(14, 20), 4)
        # P=15, T=20 (75%) -> already meeting -> 0
        self.assertEqual(reg._recovery_needed(15, 20), 0)
        # P=0, T=0 -> 0
        self.assertEqual(reg._recovery_needed(0, 0), 0)
        # P=1, T=2 (50%) -> ceil((1.5-1)/0.25) = 2
        self.assertEqual(reg._recovery_needed(1, 2), 2)
        # P=74, T=100 -> need 4 (3*100 - 4*74 = 4)
        self.assertEqual(reg._recovery_needed(74, 100), 4)

    def test_threshold_integer_comparison(self):
        # Fraction-based: below iff P*4 < T*3
        r = Fraction(SHORTAGE_THRESHOLD, 100)
        self.assertEqual(r, Fraction(3, 4))
        # 74.9% borderline without float errors: P=749, T=1000
        self.assertTrue(749 * r.denominator < 1000 * r.numerator)
        # Exactly 75% is NOT below
        self.assertFalse(750 * r.denominator < 1000 * r.numerator)

    def test_student_overall_zero_classes(self):
        reg = make_register(tempfile.mkdtemp())
        reg._students["A01"] = Student(roll_no="A01", name="Test", section="A")
        stats = reg.student_overall("A01")
        self.assertIsNone(stats["percentage"])
        self.assertFalse(stats["below_threshold"])
        self.assertEqual(stats["classes_needed"], 0)


class MarkingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.reg = make_register(self.tmp)
        self.reg._students = {
            "A01": Student("A01", "One", "A"),
            "A02": Student("A02", "Two", "A"),
            "B01": Student("B01", "Three", "B"),
        }
        self.reg._subjects["CS301"] = Subject("CS301", "DS", None)

    def test_absentee_only_marking_blank_all_present(self):
        result = self.reg.mark_attendance("2026-01-05", "CS301", "A", [])
        self.assertEqual(result["present"], 2)
        self.assertEqual(result["absent"], 0)
        self.assertEqual(result["marked"], 2)

    def test_absentee_only_marking_some_absent(self):
        result = self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A02"])
        self.assertEqual(result["present"], 1)
        self.assertEqual(result["absent"], 1)
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "A01")], "P")
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "A02")], "A")

    def test_normalization_dedup_and_case(self):
        result = self.reg.mark_attendance("2026-01-06", "CS301", "A", [" a02 ", "A02", "", "  "])
        self.assertEqual(result["absent"], 1)

    def test_reject_unknown_roll_no_partial_writes(self):
        with self.assertRaises(AttendanceError):
            self.reg.mark_attendance("2026-01-05", "CS301", "A", ["ZZ9"])
        # Zero records written
        self.assertEqual(len(self.reg._records), 0)

    def test_reject_wrong_section_roll_no_partial_writes(self):
        with self.assertRaises(AttendanceError):
            self.reg.mark_attendance("2026-01-05", "CS301", "A", ["B01"])
        self.assertEqual(len(self.reg._records), 0)

    def test_conflict_without_overwrite(self):
        self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])
        with self.assertRaises(AttendanceConflict):
            self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A02"], overwrite=False)
        # Original slice untouched
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "A01")], "A")

    def test_overwrite_replaces_only_slice_other_section_untouched(self):
        self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])
        self.reg.mark_attendance("2026-01-05", "CS301", "B", ["B01"])
        result = self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A02"], overwrite=True)
        self.assertEqual(result["overwritten"], 2)
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "A01")], "P")
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "A02")], "A")
        # Section B untouched
        self.assertEqual(self.reg._records[("2026-01-05", "CS301", "B01")], "A")

    def test_invalid_date(self):
        with self.assertRaises(AttendanceError):
            self.reg.mark_attendance("not-a-date", "CS301", "A", [])

    def test_unknown_subject(self):
        with self.assertRaises(AttendanceError):
            self.reg.mark_attendance("2026-01-05", "NOPE", "A", [])

    def test_empty_section(self):
        with self.assertRaises(AttendanceError):
            self.reg.mark_attendance("2026-01-05", "CS301", "Z", [])


class CRUDTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.reg = make_register(self.tmp)

    def test_student_crud(self):
        from models.person import Student
        self.reg.add_student(Student("A01", "One", "A"))
        self.assertEqual(len(self.reg.list_students()), 1)
        with self.assertRaises(AttendanceError):
            self.reg.add_student(Student("A01", "Dup", "A"))
        self.reg.update_student("A01", name="Uno")
        self.assertEqual(self.reg.get_student("A01").name, "Uno")
        info = self.reg.delete_student("A01", cascade=False)
        self.assertTrue(info["deleted"])

    def test_student_delete_cascade(self):
        from models.person import Student
        from models.subject import Subject
        self.reg._students = {
            "A01": Student("A01", "One", "A"),
            "A02": Student("A02", "Two", "A"),
        }
        self.reg._subjects = {"CS301": Subject("CS301", "DS", None)}
        self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])
        self.reg.mark_attendance("2026-01-05", "CS301", "A", ["A02"], overwrite=True)
        info = self.reg.delete_student("A01", cascade=False)
        self.assertFalse(info["deleted"])
        self.assertEqual(info["linked_rows"], 1)
        info = self.reg.delete_student("A01", cascade=True)
        self.assertTrue(info["deleted"])
        self.assertEqual(info["linked_rows"], 1)
        self.assertIsNone(self.reg.get_student("A01"))
        self.assertEqual(
            sum(1 for k in self.reg._records if k[2] == "A01"), 0
        )

    def test_subject_crud(self):
        from models.person import Faculty
        from models.subject import Subject
        fac = Faculty("F1", "Dr. X")
        self.reg.add_subject(Subject("CS301", "DS", fac))
        self.assertEqual(len(self.reg.list_subjects()), 1)
        self.reg.update_subject("CS301", name="Data Structures")
        self.assertEqual(self.reg.get_subject("CS301").name, "Data Structures")
        info = self.reg.delete_subject("CS301", cascade=True)
        self.assertTrue(info["deleted"])

    def test_search(self):
        from models.person import Student
        self.reg.add_student(Student("A01", "Aarav Desai", "A"))
        self.reg.add_student(Student("B01", "Aryan Singh", "B"))
        self.assertEqual(len(self.reg.search_students("aarav")), 1)
        self.assertEqual(len(self.reg.search_students("b")), 1)


class CSVRoundTripTests(unittest.TestCase):
    def test_utf8_names_no_blank_rows(self):
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        from models.person import Student
        reg.add_student(Student("A01", "सायन दे", "A"))
        reg.add_student(Student("A02", "Neha Agarwal", "A"))
        reg._subjects["CS301"] = Subject("CS301", "DS", None)
        reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])

        # Reload from disk
        reg2 = make_register(tmp)
        self.assertEqual(reg2.get_student("A01").name, "सायन दे")
        # No blank rows: every record row should have all 4 fields
        raw = Path(tmp, "attendance.csv").read_text(encoding="utf-8")
        for line in raw.splitlines():
            if line.strip():
                self.assertEqual(line.count(","), 3)


class ShortageTests(unittest.TestCase):
    def test_shortage_list_and_recovery(self):
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        from models.person import Student
        from models.subject import Subject
        reg._students = {
            "A01": Student("A01", "Low", "A"),
            "A02": Student("A02", "High", "A"),
        }
        reg._subjects = {"CS301": Subject("CS301", "DS", None)}
        # A01: present only on day 4 -> 1/4 = 25% -> below; A02: present day 1 only -> 1/4 = 25% too
        # Make A02 present on all days -> 4/4 = 100% -> ok
        reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-06", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-07", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-08", "CS301", "A", [])
        shortage = reg.shortage_students()
        self.assertEqual(len(shortage), 1)
        self.assertEqual(shortage[0]["student"].roll_no, "A01")
        self.assertAlmostEqual(shortage[0]["percentage"], 25.0)
        self.assertEqual(shortage[0]["classes_needed"], 8)  # max(0, 3*4 - 4*1) = 8

    def test_t_zero_not_flagged(self):
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        from models.person import Student
        reg._students = {"A01": Student("A01", "No Classes", "A")}
        shortage = reg.shortage_students()
        self.assertEqual(len(shortage), 0)


class ExporterTests(unittest.TestCase):
    def test_csv_and_txt_generation(self):
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        from models.person import Student
        from models.subject import Subject
        reg._students = {"A01": Student("A01", "Low", "A")}
        reg._subjects = {"CS301": Subject("CS301", "DS", None)}
        reg.mark_attendance("2026-01-05", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-06", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-07", "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-08", "CS301", "A", ["A01"])

        paths = exporter.export_shortage(reg, fmt="both", out_dir=Path(tmp) / "exports")
        self.assertIn("csv", paths)
        self.assertIn("txt", paths)
        csv_text = Path(paths["csv"]).read_text(encoding="utf-8")
        self.assertIn("roll_no", csv_text)
        txt_text = Path(paths["txt"]).read_text(encoding="utf-8")
        self.assertIn("SHORTAGE REPORT", txt_text)
        self.assertIn("A01", txt_text)


class ChartTests(unittest.TestCase):
    def test_all_charts_return_png(self):
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        from models.person import Student
        from models.subject import Subject
        reg._students = {
            "A01": Student("A01", "One", "A"),
            "A02": Student("A02", "Two", "A"),
            "B01": Student("B01", "Three", "B"),
        }
        reg._subjects = {
            "CS301": Subject("CS301", "DS", None),
            "CS302": Subject("CS302", "OS", None),
        }
        for d in ["2026-01-05", "2026-01-06"]:
            reg.mark_attendance(d, "CS301", "A", ["A01"])
            reg.mark_attendance(d, "CS302", "B", ["B01"])
        for name in charts.CHART_NAMES:
            data = charts.chart_bytes(reg, name)
            self.assertTrue(data.startswith(b"\x89PNG"), f"{name} not PNG")

    def test_three_section_grouped_chart_and_seed_integrity(self):
        from core import seed
        tmp = tempfile.mkdtemp()
        reg = make_register(tmp)
        seed._write_students(reg.students_csv)
        seed._write_subjects(reg.subjects_csv)
        seed._write_attendance(reg.attendance_csv, __import__("random").Random(seed.RANDOM_SEED))
        reg.reload()

        self.assertEqual(reg.sections(), ["A", "B", "C"])
        self.assertEqual(len(reg.list_students()), 30)
        self.assertEqual(len(reg.list_subjects()), 5)
        self.assertEqual(len(reg._records), 30 * 5 * seed.SESSIONS_PER_SUBJECT)
        # Every section has students and no orphan records exist
        self.assertTrue(all(k[2] in reg._students and k[1] in reg._subjects for k in reg._records))
        for name in charts.CHART_NAMES:
            data = charts.chart_bytes(reg, name)
            self.assertTrue(data.startswith(b"\x89PNG"), f"{name} not PNG")


class FlaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.reg = make_register(self.tmp)
        from models.person import Student, Faculty
        from models.subject import Subject
        self.reg._students = {
            "A01": Student("A01", "One", "A"),
            "A02": Student("A02", "Two", "A"),
            "B01": Student("B01", "Three", "B"),
        }
        self.reg._subjects = {
            "CS301": Subject("CS301", "DS", Faculty("F1", "Dr. X")),
            "CS302": Subject("CS302", "OS", Faculty("F2", "Dr. Y")),
        }
        self.reg._records = {
            ("2026-01-05", "CS301", "A01"): "P",
            ("2026-01-05", "CS301", "A02"): "A",
            ("2026-01-05", "CS301", "B01"): "P",
        }
        self.app = create_app(self.reg).test_client()
        # Redirect exports to an isolated temp dir so tests never write to
        # the real exports/ folder.
        self.app.application.config["EXPORT_DIR"] = Path(self.tmp) / "exports"

    def _get(self, path):
        """GET helper that closes the response handle."""
        with self.app.get(path) as res:
            return res.status_code, dict(res.headers), res.get_data()

    def test_pages_return_200(self):
        for path in ("/", "/mark", "/students", "/manage", "/analytics"):
            res = self.app.get(path)
            self.assertEqual(res.status_code, 200, path)

    def test_api_students_crud(self):
        res = self.app.get("/api/students")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(len(data), 3)

        # Add
        res = self.app.post("/api/students", json={"roll_no": "A03", "name": "Three", "section": "B"})
        self.assertEqual(res.status_code, 200)
        # Duplicate -> 409
        res = self.app.post("/api/students", json={"roll_no": "A03", "name": "Dup", "section": "B"})
        self.assertEqual(res.status_code, 409)
        # Get one
        res = self.app.get("/api/students/A01")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["roll_no"], "A01")
        # Update
        res = self.app.put("/api/students/A01", json={"name": "Uno"})
        self.assertEqual(res.status_code, 200)
        # Delete with cascade
        res = self.app.delete("/api/students/A03?cascade=true")
        self.assertEqual(res.status_code, 200)

    def test_api_attendance_409_conflict(self):
        res = self.app.post("/api/attendance", json={
            "date": "2026-01-05", "subject": "CS301", "section": "A",
            "absentee_rolls": ["A01"],
        })
        self.assertEqual(res.status_code, 409)
        # Overwrite succeeds
        res = self.app.post("/api/attendance", json={
            "date": "2026-01-05", "subject": "CS301", "section": "A",
            "absentee_rolls": ["A02"], "overwrite": True,
        })
        self.assertEqual(res.status_code, 200)

    def test_api_attendance_preview(self):
        res = self.app.post("/api/attendance/preview", json={
            "date": "2026-01-05", "subject": "CS301", "section": "A",
            "absentee_rolls": ["A01"],
        })
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["conflict"])
        self.assertEqual(body["absent_count"], 1)

    def test_chart_endpoint_headers(self):
        for name in ("students", "daily", "subjects"):
            st, hd, body = self._get(f"/charts/{name}.png")
            self.assertEqual(st, 200, name)
            self.assertEqual(hd.get("Cache-Control"), "no-store, max-age=0")
            self.assertTrue(body.startswith(b"\x89PNG"))

    def test_report_download(self):
        for fmt in ("csv", "txt"):
            st, hd, body = self._get(f"/export/shortage?format={fmt}")
            self.assertEqual(st, 200, fmt)
            self.assertIn("attachment", hd.get("Content-Disposition", ""))
            self.assertGreater(len(body), 0)

    def test_api_shortage_filter_sort(self):
        res = self.app.get("/api/shortage")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        # A02 has 0/1 = 0% below threshold; A01 1/1 ok; B01 1/1 ok
        self.assertTrue(any(s["roll_no"] == "A02" for s in body))


class ApiStudentsStatsTests(unittest.TestCase):
    """F-02 regression: /api/students must return real overall attendance stats."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.reg = make_register(self.tmp)
        self.reg._students = {
            "A01": Student("A01", "One", "A"),
            "A02": Student("A02", "Two", "A"),
            "A03": Student("A03", "NoRecords", "B"),
        }
        self.reg._subjects = {"CS301": Subject("CS301", "DS", None)}
        # A01: absent on 3 dates, present on 1 -> 1/4 = 25% (shortage, needs 8);
        # A02: 4/4 = 100%; A03: 0/0 = None (not shortage, 0 needed).
        for d in ["2026-01-05", "2026-01-06", "2026-01-07"]:
            self.reg.mark_attendance(d, "CS301", "A", ["A01"])
        self.reg.mark_attendance("2026-01-08", "CS301", "A", [])
        self.app = create_app(self.reg).test_client()

    def test_api_students_returns_overall_stats(self):
        res = self.app.get("/api/students")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        by_roll = {s["roll_no"]: s for s in data}

        a01 = by_roll["A01"]
        self.assertEqual(a01["overall"]["present"], 1)
        self.assertEqual(a01["overall"]["total"], 4)
        self.assertEqual(a01["overall"]["percentage"], 25.0)
        self.assertTrue(a01["overall"]["below_threshold"])
        self.assertEqual(a01["overall"]["classes_needed"], 8)

        a02 = by_roll["A02"]
        self.assertEqual(a02["overall"]["percentage"], 100.0)
        self.assertFalse(a02["overall"]["below_threshold"])
        self.assertEqual(a02["overall"]["classes_needed"], 0)

        a03 = by_roll["A03"]
        self.assertIsNone(a03["overall"]["percentage"])
        self.assertFalse(a03["overall"]["below_threshold"])
        self.assertEqual(a03["overall"]["classes_needed"], 0)


class ExternalSyncTests(unittest.TestCase):
    """F-03 regression: external CSV writes are auto-detected (_sync_if_stale)."""

    def test_external_write_picked_up_without_reload(self):
        reg = make_register(tempfile.mkdtemp())
        reg._students = {"A01": Student("A01", "One", "A")}
        reg._save_students()

        # Simulate another process appending a student to students.csv.
        with open(reg.students_csv, "a", encoding="utf-8", newline="") as f:
            import csv as _csv
            writer = _csv.DictWriter(f, fieldnames=["roll_no", "name", "section",
                                                    "email"])
            writer.writerow({"roll_no": "A02", "name": "Two", "section": "B",
                             "email": ""})

        # Without calling reload(), the register should see A02.
        self.assertIsNotNone(reg.get_student("A02"))
        self.assertEqual(len(reg.list_students()), 2)

    def test_own_writes_do_not_spurious_reload(self):
        reg = make_register(tempfile.mkdtemp())
        reg._students = {"A01": Student("A01", "One", "A")}
        reg._save_students()
        # In-memory-only addition not yet persisted.
        reg._students["A02"] = Student("A02", "Two", "B")
        # list_students reflects in-memory state; no spurious disk reload.
        self.assertEqual(len(reg.list_students()), 2)
        # Re-reading again still returns in-memory state (no reload).
        self.assertEqual(len(reg.list_students()), 2)


class CLIShortageTests(unittest.TestCase):
    """F-01 regression: CLI Option 5 (_shortage_list) runs without NameError."""

    def test_cli_imports_threshold(self):
        self.assertEqual(cli.SHORTAGE_THRESHOLD, 75)

    def test_shortage_list_runs_cleanly(self):
        from io import StringIO
        import sys as _sys

        # Seed-free CLI: patch seed_if_missing to avoid touching real data/.
        cli.seed_if_missing = lambda: None  # type: ignore[method-assign]
        reg = make_register(tempfile.mkdtemp())
        reg._students = {
            "A01": Student("A01", "Low", "A"),
            "A02": Student("A02", "High", "A"),
        }
        reg._subjects = {"CS301": Subject("CS301", "DS", None)}
        # A01: absent on 3 dates, present on 1 -> 1/4 = 25% -> needs 8
        for d in ["2026-01-05", "2026-01-06", "2026-01-07"]:
            reg.mark_attendance(d, "CS301", "A", ["A01"])
        reg.mark_attendance("2026-01-08", "CS301", "A", [])

        instance = cli.CLI.__new__(cli.CLI)
        instance.register = reg
        instance.running = False  # so we don't enter the menu loop

        out = StringIO()
        old_stdout = _sys.stdout
        _sys.stdout = out
        try:
            instance._shortage_list()
        finally:
            _sys.stdout = old_stdout

        text = out.getvalue()
        self.assertIn("A01", text)
        self.assertIn("25.00", text)
        self.assertIn("8", text)  # classes needed


if __name__ == "__main__":
    unittest.main()
