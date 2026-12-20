"""Shortage report exporter: CSV + fixed-width TXT faculty reports."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path

from core.constants import CSV_ENCODING, EXPORTS_DIR, SHORTAGE_THRESHOLD


def _header_line(text: str, width: int = 96) -> str:
    return f"\n{text}\n" + ("-" * width) + "\n"


def export_shortage(register, fmt: str = "both",
                    out_dir: str | Path = EXPORTS_DIR) -> dict[str, str]:
    """Export the shortage report in CSV and/or TXT format.

    Returns a mapping of format -> absolute file path for each file written.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_stamp = datetime.now().strftime("%Y-%m-%d")

    shortage = register.shortage_students()
    shortage.sort(key=lambda item: (item["percentage"] or 100.0,
                                    item["student"].roll_no))

    written: dict[str, str] = {}

    if fmt in ("csv", "both"):
        csv_path = out_path / f"shortage_report_{date_stamp}.csv"
        with open(csv_path, "w", encoding=CSV_ENCODING, newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "roll_no", "name", "section", "present", "total",
                    "overall_pct", "classes_needed_overall",
                    "shortage_subjects",
                ],
            )
            writer.writeheader()
            for item in shortage:
                student = item["student"]
                subjects = []
                for sub in item.get("subjects", []):
                    if sub["total"] > 0 and sub["below_threshold"]:
                        subjects.append(
                            f"{sub['subject'].code}({sub['percentage']:.1f}%)"
                        )
                writer.writerow({
                    "roll_no": student.roll_no,
                    "name": student.name,
                    "section": student.section,
                    "present": item["present"],
                    "total": item["total"],
                    "overall_pct": f"{item['percentage']:.2f}",
                    "classes_needed_overall": item["classes_needed"],
                    "shortage_subjects": "; ".join(subjects),
                })
        written["csv"] = str(csv_path.resolve())

    if fmt in ("txt", "both"):
        txt_path = out_path / f"shortage_report_{date_stamp}.txt"
        lines: list[str] = []
        lines.append(_header_line("STUDENT ATTENDANCE SHORTAGE REPORT"))
        lines.append(f"Generated: {stamp}")
        lines.append(f"Shortage threshold: {SHORTAGE_THRESHOLD}% overall attendance")
        lines.append(f"Students below threshold: {len(shortage)}")
        lines.append("")
        if not shortage:
            lines.append("No students below the attendance threshold.")
        else:
            lines.append(_header_line("OVERALL SHORTAGE SUMMARY", 96))
            lines.append(
                f"{'Roll No':<10} {'Name':<24} {'Section':<9} "
                f"{'Present':<8} {'Total':<7} {'Overall %':<10} "
                f"{'Classes Needed':<15}"
            )
            lines.append("-" * 96)
            for item in shortage:
                student = item["student"]
                lines.append(
                    f"{student.roll_no:<10} {student.name:<24} "
                    f"{student.section:<9} {item['present']:<8} "
                    f"{item['total']:<7} {item['percentage']:<10.2f} "
                    f"{item['classes_needed']:<15}"
                )
            lines.append("")
            lines.append(_header_line("PER-SUBJECT BREAKDOWN & RECOVERY", 96))
            for item in shortage:
                student = item["student"]
                lines.append(
                    f"{student.roll_no} - {student.name} "
                    f"(Section {student.section}) | Overall: "
                    f"{item['percentage']:.2f}% | "
                    f"Classes needed overall: {item['classes_needed']}"
                )
                for sub in item.get("subjects", []):
                    if sub["total"] == 0:
                        continue
                    marker = " *" if sub["below_threshold"] else ""
                    lines.append(
                        f"    {sub['subject'].code:<8} "
                        f"{sub['subject'].name:<30} "
                        f"{sub['present']:<8} {sub['total']:<7} "
                        f"{sub['percentage']:<10.2f}% "
                        f"Needed: {sub['classes_needed']}{marker}"
                    )
                lines.append("")
        lines.append(_header_line("END OF REPORT", 96))
        txt_path.write_text("\n".join(lines), encoding=CSV_ENCODING)
        written["txt"] = str(txt_path.resolve())

    return written
