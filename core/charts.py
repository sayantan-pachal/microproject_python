"""Matplotlib Agg chart generators.

Every chart is built with ``matplotlib.figure.Figure`` +
``FigureCanvasAgg`` and rendered into PNG bytes via ``io.BytesIO``.
``matplotlib.pyplot`` is never used here, so charts are safe to generate on
a background thread (e.g. inside Flask) without a display server.
"""

from __future__ import annotations

import io
import math

# Must be set before importing any canvas/figure classes.
import matplotlib  # noqa: E402
matplotlib.use("Agg")  # noqa: E402

from matplotlib.figure import Figure  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402

# Dark-mode palette matching the web dashboard.
BG = "#0f172a"          # deep slate
SURFACE = "#1e293b"     # panel surface
GRID = "#334155"        # muted gridlines
TEXT = "#f1f5f9"        # crisp light labels
MUTED = "#94a3b8"
EMERALD = "#10b981"     # >= 75%
TEAL = "#22d3ee"
CORAL = "#fb7185"       # < 75%
AMBER = "#fbbf24"       # borderline 70-74.9%
THRESHOLD_COLOR = "#ef4444"

FONT_FAMILY = "DejaVu Sans"


def _new_figure(width: float = 8.0, height: float = 4.6) -> Figure:
    fig = Figure(figsize=(width, height), dpi=100)
    fig.patch.set_facecolor(BG)
    canvas = FigureCanvasAgg(fig)
    fig._canvas = canvas
    return fig


def _style_axes(ax, title: str, xlabel: str | None = None,
                ylabel: str | None = None) -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=TEXT, fontsize=12, fontweight="bold",
                 fontfamily=FONT_FAMILY, pad=12)
    if xlabel:
        ax.set_xlabel(xlabel, color=TEXT, fontsize=9.5,
                      fontfamily=FONT_FAMILY)
    if ylabel:
        ax.set_ylabel(ylabel, color=TEXT, fontsize=9.5,
                      fontfamily=FONT_FAMILY)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    ax.grid(color=GRID, linewidth=0.6, alpha=0.7)


def _empty_message(fig: Figure, message: str) -> bytes:
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor(BG)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(0.5, 0.5, message, ha="center", va="center", color=MUTED,
            fontsize=11, fontfamily=FONT_FAMILY)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    buf.seek(0)
    return buf.read()


def _png_bytes(fig: Figure) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor(),
                bbox_inches="tight", pad_inches=0.12)
    buf.seek(0)
    return buf.read()


def students_chart(register) -> bytes:
    """Overall attendance % by student, sorted ascending; 75% threshold line."""
    fig = _new_figure()
    rows = []
    for student in register._students.values():
        stats = register.student_overall(student.roll_no)
        if stats["total"] == 0:
            continue
        rows.append((student.roll_no, stats["percentage"],
                     stats["below_threshold"], student.name))
    rows.sort(key=lambda r: (r[1] if r[1] is not None else 100.0, r[0]))

    ax = fig.add_subplot(111)
    _style_axes(ax, "Overall Attendance % by Student", "Roll No",
                "Attendance %")

    if not rows:
        return _empty_message(fig, "No attendance records available.")

    labels = [r[0] for r in rows]
    pcts = [r[1] for r in rows]
    below = [r[2] for r in rows]
    colors = [CORAL if b else EMERALD for b in below]
    bars = ax.bar(labels, pcts, color=colors, width=0.62, zorder=3)

    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.9, zorder=4)
    ax.text(len(labels) - 0.5, 76.5, "75% threshold", color=MUTED,
            fontsize=8.5, ha="right", fontfamily=FONT_FAMILY)
    ax.set_ylim(0, 105)

    for bar, pct in zip(bars, pcts):
        ax.annotate(f"{pct:.1f}", (bar.get_x() + bar.get_width() / 2,
                                   pct + 2), ha="center", color=TEXT,
                    fontsize=7.8, fontfamily=FONT_FAMILY)

    pltick = max(1, math.ceil(len(labels) / 14))
    ax.set_xticks(range(0, len(labels), pltick))
    ax.tick_params(axis="x", labelrotation=45)
    return _png_bytes(fig)


def daily_chart(register) -> bytes:
    """Daily overall attendance % over time; line + area + 75% reference."""
    fig = _new_figure()
    series = register.daily_attendance()
    ax = fig.add_subplot(111)
    _style_axes(ax, "Daily Overall Attendance %", "Date",
                "Attendance %")

    if not series:
        return _empty_message(fig, "No attendance records available.")

    dates = [s["date"] for s in series]
    pcts = [s["percentage"] if s["percentage"] is not None else 0
            for s in series]
    x = list(range(len(dates)))

    ax.fill_between(x, pcts, color=TEAL, alpha=0.12, zorder=2)
    ax.plot(x, pcts, color=TEAL, marker="o", markersize=4, linewidth=2,
            zorder=3)

    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.9, zorder=4)
    ax.text(len(x) - 0.5, 76.5, "75% threshold", color=MUTED, fontsize=8.5,
            ha="right", fontfamily=FONT_FAMILY)
    ax.set_ylim(0, 105)

    step = max(1, math.ceil(len(dates) / 10))
    ax.set_xticks(x[::step])
    ax.set_xticklabels([dates[i] for i in range(0, len(dates), step)],
                       rotation=45, ha="right")
    return _png_bytes(fig)


def subjects_chart(register) -> bytes:
    """Grouped bar: subjects x section averages; falls back to Present vs
    Absent % per subject when only one section exists."""
    fig = _new_figure()
    avgs = register.subject_section_averages()
    sections = register.sections()

    ax = fig.add_subplot(111)

    if not avgs:
        return _empty_message(fig, "No attendance records available.")

    codes = sorted(avgs.keys())

    if len(sections) >= 2:
        title = "Subject Average Attendance % by Section"
        xlabel = "Subject"
        width = 0.34
        x = list(range(len(codes)))
        for i, section in enumerate(sections):
            values = [avgs[code].get(section) for code in codes]
            xs = [xi + (i - len(sections) / 2) * width + width / 2
                  for xi in x]
            present_vals = [v if v is not None else 0 for v in values]
            bars = ax.bar(xs, present_vals, width=width, label=section,
                          zorder=3)
            for bar, v in zip(bars, values):
                if v is None:
                    continue
                ax.annotate(f"{v:.0f}", (bar.get_x() + bar.get_width() / 2,
                                         v + 2), ha="center", color=TEXT,
                            fontsize=7.6, fontfamily=FONT_FAMILY)
        ax.set_xticks(x)
        ax.set_xticklabels(codes, fontsize=9)
        ax.legend(title="Section", title_fontsize=9, fontsize=8.5,
                  facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT)
    else:
        title = "Subject Attendance: Present % vs Absent %"
        xlabel = "Subject"
        width = 0.36
        x = list(range(len(codes)))
        for i, (label, pct_index, color) in enumerate([
            ("Present %", 0, EMERALD), ("Absent %", 1, CORAL),
        ]):
            values = []
            for code in codes:
                total_present = total_absent = 0
                for roll in register._students:
                    statuses = [
                        st for (d, s, r), st in register._records.items()
                        if r == roll and s == code
                    ]
                    if not statuses:
                        continue
                    total_present += statuses.count("P")
                    total_absent += statuses.count("A")
                total = total_present + total_absent
                values.append(total_present / total * 100 if total else 0)
            vals = values if pct_index == 0 else [100 - v for v in values]
            xs = [xi + (i - 0.5) * width for xi in x]
            ax.bar(xs, vals, width=width, label=label, color=color, zorder=3)
        ax.set_xticks(x)
        ax.set_xticklabels(codes, fontsize=9)
        ax.legend(fontsize=8.5, facecolor=SURFACE, edgecolor=GRID,
                  labelcolor=TEXT)

    _style_axes(ax, title, xlabel, "Attendance %")
    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.9, zorder=4)
    ax.text(len(codes) - 0.5, 76.5, "75% threshold", color=MUTED, fontsize=8.5,
            ha="right", fontfamily=FONT_FAMILY)
    ax.set_ylim(0, 105)
    return _png_bytes(fig)


CHART_NAMES = ("students", "daily", "subjects")
_CHART_BUILDERS = {
    "students": students_chart,
    "daily": daily_chart,
    "subjects": subjects_chart,
}


def chart_bytes(register, chart_name: str) -> bytes:
    """Return PNG bytes for *chart_name* (students | daily | subjects)."""
    builder = _CHART_BUILDERS.get(chart_name)
    if builder is None:
        raise ValueError(f"Unknown chart: {chart_name}")
    return builder(register)


def save_all_charts(register, out_dir: str | Path) -> dict[str, str]:
    """Save all three charts as PNG files into *out_dir*.

    Returns a mapping of chart name -> absolute file path.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    saved: dict[str, str] = {}
    for name in CHART_NAMES:
        data = chart_bytes(register, name)
        file_path = out_path / f"{name}.png"
        file_path.write_bytes(data)
        saved[name] = str(file_path.resolve())
    return saved
