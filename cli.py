"""Interactive CLI menu for the attendance system."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.seed import seed_if_missing
from core.register import AttendanceRegister, AttendanceError, AttendanceConflict
from core.charts import save_all_charts
from core.constants import EXPORTS_DIR, SHORTAGE_THRESHOLD
from core.exporter import export_shortage

# Best-effort UTF-8 output on Windows consoles (default cp1252) so
# non-ASCII student/subject names never crash the CLI. Safe to no-op
# on streams that lack reconfigure (e.g. redirected/piped output).
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover - best effort
        pass

MENU = """
=======================================================================
  Student Attendance & Shortage Alert
=======================================================================
 1. View / Search / Manage Students
 2. View / Search / Manage Subjects
 3. Mark Attendance
 4. Student Attendance Lookup
 5. List Shortage Students (< 75%) & Recovery Classes
 6. Export Shortage Report
 7. Generate & Save Charts (PNG)
 8. Launch Localhost Web Dashboard
 0. Exit
=======================================================================
"""


def _prompt(message: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    return input(f"{message}{suffix}: ").strip() or default or ""


def _prompt_int(message: str, default: int | None = None) -> int | None:
    while True:
        raw = _prompt(message, str(default) if default is not None else None)
        if raw == "":
            return default
        try:
            return int(raw)
        except ValueError:
            print("  Please enter a valid whole number.")


def _press_enter() -> None:
    input("\nPress Enter to continue...")


class CLI:
    def __init__(self) -> None:
        seed_if_missing()
        self.register = AttendanceRegister()
        self.running = True

    # ---------------------------------------------------------------- run
    def run(self) -> None:
        while self.running:
            print(MENU)
            choice = _prompt("Choose an option", "0").strip()
            handlers = {
                "1": self._students_menu,
                "2": self._subjects_menu,
                "3": self._mark_attendance,
                "4": self._student_lookup,
                "5": self._shortage_list,
                "6": self._export_report,
                "7": self._save_charts,
                "8": self._launch_web,
                "0": self._exit,
            }
            handler = handlers.get(choice)
            if handler is None:
                print("  Invalid option. Try again.")
                continue
            handler()

    # ------------------------------------------------------ students menu
    def _students_menu(self) -> None:
        while True:
            print("\n--- Students ---")
            print("1. List students   2. Search   3. Add   4. Update   5. Delete   0. Back")
            choice = _prompt("Choose an option", "0").strip()
            if choice == "1":
                self._list_students()
            elif choice == "2":
                self._search_students()
            elif choice == "3":
                self._add_student()
            elif choice == "4":
                self._update_student()
            elif choice == "5":
                self._delete_student()
            elif choice == "0":
                return
            else:
                print("  Invalid option.")

    def _list_students(self) -> None:
        students = self.register.list_students()
        print(f"\n{len(students)} student(s):")
        for s in students:
            print(f"  {s.roll_no:>6} | {s.name:<26} | Section {s.section}")

    def _search_students(self) -> None:
        q = _prompt("Search by roll number, name or section")
        results = self.register.search_students(q)
        print(f"\n{len(results)} result(s):")
        for s in results:
            print(f"  {s.roll_no:>6} | {s.name:<26} | Section {s.section}")

    def _add_student(self) -> None:
        roll = _prompt("Roll number").upper()
        name = _prompt("Name")
        section = _prompt("Section").upper()
        if not roll or not name or not section:
            print("  Roll number, name and section are required.")
            return
        from models.person import Student
        try:
            self.register.add_student(Student(roll_no=roll, name=name,
                                              section=section))
            print(f"  Student {roll} added.")
        except AttendanceError as exc:
            print(f"  Error: {exc}")

    def _update_student(self) -> None:
        roll = _prompt("Roll number to update").upper()
        student = self.register.get_student(roll)
        if student is None:
            print("  Student not found.")
            return
        new_roll = _prompt(f"New roll number [{student.roll_no}]",
                           student.roll_no)
        name = _prompt(f"Name [{student.name}]", student.name)
        section = _prompt(f"Section [{student.section}]", student.section)
        try:
            self.register.update_student(roll, roll_no=new_roll, name=name,
                                         section=section)
            print("  Student updated.")
        except AttendanceError as exc:
            print(f"  Error: {exc}")

    def _delete_student(self) -> None:
        roll = _prompt("Roll number to delete").upper()
        student = self.register.get_student(roll)
        if student is None:
            print("  Student not found.")
            return
        info = self.register.delete_student(roll, cascade=False)
        if info.get("cascade_required"):
            print(
                f"  {roll} has {info['linked_rows']} linked attendance "
                "record(s)."
            )
            confirm = _prompt("Type CASCADE to delete the student and all "
                              "linked records", "").strip()
            if confirm != "CASCADE":
                print("  Delete cancelled.")
                return
            info = self.register.delete_student(roll, cascade=True)
        action = "deleted" if info["deleted"] else "not deleted"
        print(f"  Student {roll} {action}. "
              f"Linked attendance rows removed: {info['linked_rows']}.")

    # ------------------------------------------------------ subjects menu
    def _subjects_menu(self) -> None:
        while True:
            print("\n--- Subjects ---")
            print("1. List subjects   2. Search   3. Add   4. Update   5. Delete   0. Back")
            choice = _prompt("Choose an option", "0").strip()
            if choice == "1":
                self._list_subjects()
            elif choice == "2":
                self._search_subjects()
            elif choice == "3":
                self._add_subject()
            elif choice == "4":
                self._update_subject()
            elif choice == "5":
                self._delete_subject()
            elif choice == "0":
                return
            else:
                print("  Invalid option.")

    def _list_subjects(self) -> None:
        subjects = self.register.list_subjects()
        print(f"\n{len(subjects)} subject(s):")
        for s in subjects:
            fac = s.faculty.name if s.faculty else "Unassigned"
            print(f"  {s.code:>8} | {s.name:<34} | {fac}")

    def _search_subjects(self) -> None:
        q = _prompt("Search by code, name or faculty")
        results = self.register.search_subjects(q)
        print(f"\n{len(results)} result(s):")
        for s in results:
            fac = s.faculty.name if s.faculty else "Unassigned"
            print(f"  {s.code:>8} | {s.name:<34} | {fac}")

    def _add_subject(self) -> None:
        code = _prompt("Subject code").upper()
        name = _prompt("Subject name")
        faculty = _prompt("Faculty name")
        if not code or not name:
            print("  Code and name are required.")
            return
        from models.person import Faculty
        from models.subject import Subject
        fac = Faculty(faculty_id=faculty.replace(" ", "").upper() or "FACULTY",
                      name=faculty or "Unassigned")
        try:
            self.register.add_subject(Subject(code=code, name=name,
                                              faculty=fac))
            print(f"  Subject {code} added.")
        except AttendanceError as exc:
            print(f"  Error: {exc}")

    def _update_subject(self) -> None:
        code = _prompt("Subject code to update").upper()
        subject = self.register.get_subject(code)
        if subject is None:
            print("  Subject not found.")
            return
        new_code = _prompt(f"New code [{subject.code}]", subject.code)
        name = _prompt(f"Name [{subject.name}]", subject.name)
        faculty = _prompt(f"Faculty [{subject.faculty.name if subject.faculty else ''}]",
                          subject.faculty.name if subject.faculty else "")
        try:
            from models.person import Faculty
            fac = Faculty(faculty_id=faculty.replace(" ", "").upper() or "FACULTY",
                          name=faculty or "Unassigned")
            self.register.update_subject(code, code=new_code, name=name,
                                         faculty=fac)
            print("  Subject updated.")
        except AttendanceError as exc:
            print(f"  Error: {exc}")

    def _delete_subject(self) -> None:
        code = _prompt("Subject code to delete").upper()
        subject = self.register.get_subject(code)
        if subject is None:
            print("  Subject not found.")
            return
        info = self.register.delete_subject(code, cascade=False)
        if info.get("cascade_required"):
            print(
                f"  {code} has {info['linked_rows']} linked attendance "
                "record(s)."
            )
            confirm = _prompt("Type CASCADE to delete the subject and all "
                              "linked records", "").strip()
            if confirm != "CASCADE":
                print("  Delete cancelled.")
                return
            info = self.register.delete_subject(code, cascade=True)
        action = "deleted" if info["deleted"] else "not deleted"
        print(f"  Subject {code} {action}. "
              f"Linked attendance rows removed: {info['linked_rows']}.")

    # ------------------------------------------------------- mark attendance
    def _mark_attendance(self) -> None:
        print("\n--- Mark Attendance ---")
        date_str = _prompt("Date (YYYY-MM-DD)")
        subject_code = _prompt("Subject code").upper()
        section = _prompt("Section (e.g. A/B/C)").upper()
        raw = _prompt("Absentee roll numbers (comma/space separated, "
                      "blank = all present)")
        absentees = [t for t in raw.replace(",", " ").split() if t]

        try:
            preview = self.register.mark_attendance(
                date_str, subject_code, section, absentees,
                overwrite=False,
            )
            print("\nAttendance marked:")
            print(f"  Date: {preview['date']}  Subject: {preview['subject']}  "
                  f"Section: {preview['section']}")
            print(f"  Present: {preview['present']}  Absent: {preview['absent']}  "
                  f"New rows: {preview['marked']}")
        except AttendanceConflict as exc:
            print("\nAttendance already exists for this session:")
            print(f"  {exc.date_str} / {exc.subject_code} / section {exc.section} "
                  f"({exc.existing_rows} rows).")
            confirm = _prompt("Type OVERWRITE to replace this session only",
                              "").strip()
            if confirm != "OVERWRITE":
                print("  Mark cancelled.")
                return
            absentees = [t for t in raw.replace(",", " ").split() if t]
            preview = self.register.mark_attendance(
                date_str, subject_code, section, absentees, overwrite=True,
            )
            print("\nSession overwritten:")
            print(f"  Present: {preview['present']}  Absent: {preview['absent']}  "
                  f"Rows replaced: {preview['overwritten']}")
        except AttendanceError as exc:
            print(f"  Error: {exc}")

    # -------------------------------------------------------- student lookup
    def _student_lookup(self) -> None:
        roll = _prompt("Roll number").upper()
        detail = self.register.student_all_subjects(roll)
        if detail is None:
            print("  Student not found.")
            return
        student = detail["student"]
        overall = detail["overall"]
        print(f"\n--- {student.roll_no} | {student.name} | "
              f"Section {student.section} ---")
        if overall["total"] == 0:
            print("  No attendance records yet.")
        else:
            flag = "BELOW THRESHOLD" if overall["below_threshold"] else "OK"
            print(f"  Overall: {overall['present']}/{overall['total']} = "
                  f"{overall['percentage']:.2f}%  [{flag}]")
            print(f"  Classes needed to reach 75%: "
                  f"{overall['classes_needed']}")
        print("\nPer subject:")
        for sub in detail["subjects"]:
            if sub["total"] == 0:
                print(f"  {sub['subject'].code:<8}: no records")
            else:
                flag = "BELOW" if sub["below_threshold"] else "OK"
                print(f"  {sub['subject'].code:<8}: {sub['present']}/{sub['total']} = "
                      f"{sub['percentage']:.2f}%  [{flag}]  "
                      f"needed: {sub['classes_needed']}")

    # ----------------------------------------------------------- shortage list
    def _shortage_list(self) -> None:
        shortage = self.register.shortage_students()
        print(f"\n{len(shortage)} student(s) below {SHORTAGE_THRESHOLD}%:")
        if not shortage:
            return
        for item in shortage:
            s = item["student"]
            print(f"  {s.roll_no:>6} | {s.name:<26} | Section {s.section} | "
                  f"{item['percentage']:.2f}% | "
                  f"needs {item['classes_needed']} more class(es)")

    # ------------------------------------------------------------ export
    def _export_report(self) -> None:
        print("\n--- Export Shortage Report ---")
        print("1. CSV   2. TXT   3. Both   0. Back")
        choice = _prompt("Choose format", "3").strip()
        fmt_map = {"1": "csv", "2": "txt", "3": "both"}
        fmt = fmt_map.get(choice)
        if fmt is None:
            if choice == "0":
                return
            print("  Invalid option.")
            return
        paths = export_shortage(self.register, fmt=fmt)
        for kind, path in paths.items():
            print(f"  {kind.upper()}: {path}")

    # ------------------------------------------------------------ charts
    def _save_charts(self) -> None:
        saved = save_all_charts(self.register, EXPORTS_DIR)
        print("\nCharts saved:")
        for name, path in saved.items():
            print(f"  {name}: {path}")

    # ----------------------------------------------------------- web launch
    def _launch_web(self) -> None:
        from main import launch_web
        launch_web(register=self.register)

    def _exit(self) -> None:
        self.running = False
        print("  Goodbye!")


def main() -> None:
    try:
        CLI().run()
    except KeyboardInterrupt:
        print("\n\nInterrupted. Exiting cleanly.")
        sys.exit(0)


if __name__ == "__main__":
    main()
