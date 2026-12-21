"""Flask app factory for the attendance web dashboard."""

from __future__ import annotations

import io
import json
from datetime import date, datetime
from pathlib import Path

from flask import (Flask, render_template, request, jsonify,
                   send_file, abort)

from core.charts import chart_bytes, CHART_NAMES
from core.exporter import export_shortage
from core.register import AttendanceError, AttendanceConflict
from core.constants import BAD_REQUEST, NOT_FOUND, CONFLICT, OK, EXPORTS_DIR


def create_app(register) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    # Export directory (overridable in tests to write to a temp dir).
    app.config["EXPORT_DIR"] = EXPORTS_DIR

    @app.get("/favicon.ico")
    def favicon():
        icon_path = Path(app.static_folder) / "favicon.svg"
        return send_file(icon_path, mimetype="image/svg+xml")

    # ----------------------------------------------------------------- pages
    @app.get("/")
    def dashboard():
        summary = register.summary()
        shortage = register.shortage_students()[:8]
        daily = register.daily_attendance()[-7:]
        return render_template("dashboard.html",
                               summary=summary,
                               shortage=shortage,
                               recent=daily,
                               page="dashboard")

    @app.get("/mark")
    def mark():
        return render_template("mark.html",
                               subjects=register.list_subjects(),
                               sections=register.sections(),
                               page="mark")

    @app.get("/students")
    def students():
        return render_template("students.html",
                               students=register.list_students(),
                               subjects=register.list_subjects(),
                               page="students")

    @app.get("/manage")
    def manage():
        return render_template("manage.html",
                               students=register.list_students(),
                               subjects=register.list_subjects(),
                               page="manage")

    @app.get("/analytics")
    def analytics():
        return render_template("analytics.html",
                               page="analytics")

    # ---------------------------------------------------------------- API
    def _error(message: str, status: int):
        return jsonify({"error": message}), status

    @app.get("/api/summary")
    def api_summary():
        return jsonify(register.summary())

    @app.get("/api/students")
    def api_list_students():
        section = request.args.get("section")
        q = request.args.get("q", "")
        students = register.search_students(q)
        if section:
            students = [s for s in students if s.section == section.upper()]
        out = []
        for s in students:
            overall = register.student_overall(s.roll_no)
            out.append({
                "roll_no": s.roll_no,
                "name": s.name,
                "section": s.section,
                "email": s.email,
                "overall": {
                    "present": overall["present"],
                    "total": overall["total"],
                    "percentage": overall["percentage"],
                    "below_threshold": overall["below_threshold"],
                    "classes_needed": overall["classes_needed"],
                },
            })
        return jsonify(out)

    @app.post("/api/students")
    def api_add_student():
        payload = request.get_json(silent=True) or {}
        roll = (payload.get("roll_no") or "").strip().upper()
        name = (payload.get("name") or "").strip()
        section = (payload.get("section") or "").strip().upper()
        email = (payload.get("email") or "").strip() or None
        if not roll or not name or not section:
            return _error("roll_no, name and section are required", BAD_REQUEST)
        from models.person import Student
        try:
            register.add_student(Student(roll_no=roll, name=name,
                                         section=section, email=email))
            return jsonify({"roll_no": roll}), OK
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)

    @app.get("/api/students/<roll_no>")
    def api_get_student(roll_no: str):
        detail = register.student_all_subjects(roll_no)
        if detail is None:
            return _error("Student not found", NOT_FOUND)
        student = detail["student"]
        overall = detail["overall"]
        return jsonify({
            "roll_no": student.roll_no,
            "name": student.name,
            "section": student.section,
            "email": student.email,
            "overall": {
                "present": overall["present"],
                "total": overall["total"],
                "percentage": overall["percentage"],
                "below_threshold": overall["below_threshold"],
                "classes_needed": overall["classes_needed"],
            },
            "subjects": [{
                "code": sub["subject"].code,
                "name": sub["subject"].name,
                "present": sub["present"],
                "total": sub["total"],
                "percentage": sub["percentage"],
                "below_threshold": sub["below_threshold"],
                "classes_needed": sub["classes_needed"],
            } for sub in detail["subjects"]],
        })

    @app.put("/api/students/<roll_no>")
    def api_update_student(roll_no: str):
        payload = request.get_json(silent=True) or {}
        try:
            fields = {}
            for key in ("roll_no", "name", "section", "email"):
                if key in payload:
                    fields[key] = payload[key]
            register.update_student(roll_no, **fields)
            return jsonify({"status": "updated"})
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)

    @app.delete("/api/students/<roll_no>")
    def api_delete_student(roll_no: str):
        cascade = request.args.get("cascade", "").lower() == "true"
        try:
            info = register.delete_student(roll_no, cascade=cascade)
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)
        if info.get("cascade_required"):
            return jsonify({
                "error": f"{info['linked_rows']} linked attendance record(s). "
                         "Use ?cascade=true to confirm.",
                "linked_rows": info["linked_rows"],
            }), CONFLICT
        return jsonify(info)

    @app.get("/api/subjects")
    def api_list_subjects():
        q = request.args.get("q", "")
        subjects = register.search_subjects(q)
        return jsonify([{
            "code": s.code,
            "name": s.name,
            "faculty": s.faculty.name if s.faculty else "",
        } for s in subjects])

    @app.post("/api/subjects")
    def api_add_subject():
        payload = request.get_json(silent=True) or {}
        code = (payload.get("code") or "").strip().upper()
        name = (payload.get("name") or "").strip()
        faculty_name = (payload.get("faculty") or "").strip()
        if not code or not name:
            return _error("code and name are required", BAD_REQUEST)
        from models.person import Faculty
        from models.subject import Subject
        fac = Faculty(faculty_id=faculty_name.replace(" ", "").upper()
                      or "FACULTY", name=faculty_name or "Unassigned")
        try:
            register.add_subject(Subject(code=code, name=name, faculty=fac))
            return jsonify({"code": code}), OK
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)

    @app.put("/api/subjects/<code_id>")
    def api_update_subject(code_id: str):
        payload = request.get_json(silent=True) or {}
        try:
            fields = {}
            for key in ("code", "name", "faculty"):
                if key in payload:
                    fields[key] = payload[key]
            register.update_subject(code_id, **fields)
            return jsonify({"status": "updated"})
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)

    @app.delete("/api/subjects/<code_id>")
    def api_delete_subject(code_id: str):
        cascade = request.args.get("cascade", "").lower() == "true"
        try:
            info = register.delete_subject(code_id, cascade=cascade)
        except AttendanceError as exc:
            return _error(str(exc), CONFLICT)
        if info.get("cascade_required"):
            return jsonify({
                "error": f"{info['linked_rows']} linked attendance record(s). "
                         "Use ?cascade=true to confirm.",
                "linked_rows": info["linked_rows"],
            }), CONFLICT
        return jsonify(info)

    @app.post("/api/attendance/preview")
    def api_attendance_preview():
        payload = request.get_json(silent=True) or {}
        date_str = (payload.get("date") or "").strip()
        subject_code = (payload.get("subject") or "").strip().upper()
        section = (payload.get("section") or "").strip().upper()
        raw_rolls = payload.get("absentee_rolls", []) or []
        if isinstance(raw_rolls, str):
            raw_rolls = [t for t in raw_rolls.replace(",", " ").split() if t]

        try:
            date.fromisoformat(date_str)
        except ValueError:
            return _error("Invalid date. Use YYYY-MM-DD.", BAD_REQUEST)
        if subject_code not in register._subjects:
            return _error(f"Subject {subject_code} does not exist", BAD_REQUEST)
        section_students = [s for s in register._students.values()
                            if s.section == section]
        if not section_students:
            return _error(f"No students in section {section}", BAD_REQUEST)

        absentee_set = set()
        invalid = []
        wrong_section = []
        for roll in register._normalize_rolls(raw_rolls):
            student = register._students.get(roll)
            if student is None:
                invalid.append(roll)
            elif student.section != section:
                wrong_section.append(roll)
            else:
                absentee_set.add(roll)

        preview = []
        for student in section_students:
            status = "A" if student.roll_no in absentee_set else "P"
            preview.append({
                "roll_no": student.roll_no,
                "name": student.name,
                "status": status,
            })

        conflict = False
        existing_count = 0
        existing_marked = []
        for (d, s, r), st in register._records.items():
            if d == date_str and s == subject_code and \
                    register._students.get(r) and \
                    register._students[r].section == section:
                existing_count += 1
                existing_marked.append({
                    "roll_no": r,
                    "name": register._students[r].name,
                    "status": st,
                })
        if existing_count:
            conflict = True

        return jsonify({
            "date": date_str,
            "subject": subject_code,
            "section": section,
            "conflict": conflict,
            "existing_count": existing_count,
            "existing_marked": existing_marked,
            "invalid_rolls": invalid,
            "wrong_section_rolls": wrong_section,
            "preview": preview,
            "present_count": sum(1 for p in preview if p["status"] == "P"),
            "absent_count": sum(1 for p in preview if p["status"] == "A"),
        })

    @app.post("/api/attendance")
    def api_attendance_commit():
        payload = request.get_json(silent=True) or {}
        date_str = (payload.get("date") or "").strip()
        subject_code = (payload.get("subject") or "").strip().upper()
        section = (payload.get("section") or "").strip().upper()
        absentees = payload.get("absentee_rolls", []) or []
        overwrite = bool(payload.get("overwrite", False))

        try:
            result = register.mark_attendance(date_str, subject_code, section,
                                              absentees, overwrite=overwrite)
        except AttendanceConflict as exc:
            return jsonify({
                "error": ("Attendance already exists for this session. "
                          "Set overwrite=true to replace it."),
                "date": exc.date_str,
                "subject": exc.subject_code,
                "section": exc.section,
                "existing_rows": exc.existing_rows,
            }), CONFLICT
        except AttendanceError as exc:
            return _error(str(exc), BAD_REQUEST)
        return jsonify(result), OK

    @app.get("/api/shortage")
    def api_shortage():
        section = request.args.get("section")
        q = (request.args.get("q") or "").strip().lower()
        sort = request.args.get("sort", "pct")
        items = register.shortage_students(
            section=section.upper() if section else None)
        if q:
            items = [i for i in items
                     if q in i["student"].roll_no.lower()
                     or q in i["student"].name.lower()
                     or q in i["student"].section.lower()]
        reverse = sort != "pct"
        items.sort(key=lambda i: (i["percentage"] or 100.0,
                                  i["student"].roll_no),
                   reverse=reverse)
        return jsonify([{
            "roll_no": i["student"].roll_no,
            "name": i["student"].name,
            "section": i["student"].section,
            "present": i["present"],
            "total": i["total"],
            "percentage": i["percentage"],
            "classes_needed": i["classes_needed"],
        } for i in items])

    # ---------------------------------------------------------------- charts
    @app.get("/charts/<chart_name>.png")
    def api_chart(chart_name: str):
        if chart_name not in CHART_NAMES:
            abort(NOT_FOUND)
        try:
            png = chart_bytes(register, chart_name)
        except Exception:
            abort(NOT_FOUND)
        return app.response_class(png, mimetype="image/png",
                                  headers={"Cache-Control":
                                           "no-store, max-age=0"})

    # --------------------------------------------------------------- export
    @app.get("/export/shortage")
    def api_export_shortage():
        fmt = (request.args.get("format") or "csv").strip().lower()
        if fmt not in ("csv", "txt"):
            return _error("format must be csv or txt", BAD_REQUEST)
        out_dir = app.config.get("EXPORT_DIR", EXPORTS_DIR)
        paths = export_shortage(register, fmt=fmt, out_dir=out_dir)
        path = Path(list(paths.values())[0])
        return send_file(path, as_attachment=True,
                         download_name=path.name)

    return app
