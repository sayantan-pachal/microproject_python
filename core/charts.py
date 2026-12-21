"""Matplotlib Agg chart generators.

Every chart is built with ``matplotlib.figure.Figure`` +
``FigureCanvasAgg`` and rendered into PNG bytes via ``io.BytesIO``.
``matplotlib.pyplot`` is never used here, so charts are safe to generate on
a background thread (e.g. inside Flask) without a display server.
"""

from __future__ import annotations

import io
import math
from pathlib import Path

# Must be set before importing any canvas/figure classes.
import matplotlib  # noqa: E402
matplotlib.use("Agg")  # noqa: E402

from matplotlib.figure import Figure  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

# Dark-mode palette matched EXACTLY to CSS --surface (#131b2e) so charts
# sit seamlessly inside .chart-card without a jarring black box.
BG = "#131b2e"
SURFACE = "#131b2e"
GRID = "#24324d"
TEXT = "#e8edf5"
MUTED = "#94a3b8"
EMERALD = "#34d399"      # >= 75%
TEAL = "#38bdf8"         # primary accent / daily series
ORANGE = "#fb923c"       # section B bar color
VIOLET = "#a78bfa"       # section C bar color
CORAL = "#fb7185"        # < 75%
THRESHOLD_COLOR = "#f43f5e"

FONT_FAMILY = "DejaVu Sans"
CHART_DPI = 140


def _new_figure(width: float = 9.6, height: float = 4.6) -> Figure:
    fig = Figure(figsize=(width, height), dpi=CHART_DPI)
    fig.patch.set_facecolor(BG)
    canvas = FigureCanvasAgg(fig)
    fig._canvas = canvas
    return fig


def _style_axes(ax, title: str, xlabel: str | None = None,
                ylabel: str | None = None) -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=TEXT, fontsize=12.5, fontweight="bold",
                 fontfamily=FONT_FAMILY, pad=30, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED, fontsize=9.2,
                      fontfamily=FONT_FAMILY, labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, color=MUTED, fontsize=9.2,
                      fontfamily=FONT_FAMILY, labelpad=8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color(GRID)
        ax.spines[spine].set_linewidth(0.9)
    ax.tick_params(colors=MUTED, labelsize=8.4, length=3, color=GRID)
    ax.yaxis.grid(True, color=GRID, linewidth=0.7, alpha=0.85, zorder=0)
    ax.xaxis.grid(False)
    ax.set_axisbelow(True)


def _top_legend(ax, handles: list, ncol: int) -> None:
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.0, 1.02),
        ncol=ncol,
        frameon=False,
        fontsize=8.6,
        labelcolor=MUTED,
        handlelength=1.4,
        columnspacing=1.4,
    )


def _empty_message(fig: Figure, message: str) -> bytes:
    fig.clear()
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor(BG)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(0.5, 0.5, message, ha="center", va="center", color=MUTED,
            fontsize=11, fontfamily=FONT_FAMILY)
    return _png_bytes(fig)


def _png_bytes(fig: Figure) -> bytes:
    buf = io.BytesIO()
    fig.savefig(
        buf,
        format="png",
        facecolor=BG,
        transparent=False,
        bbox_inches="tight",
        pad_inches=0.32,
    )
    buf.seek(0)
    return buf.read()


def students_chart(register) -> bytes:
    """Overall attendance % by student, sorted ascending; 75% threshold line."""
    fig = _new_figure(width=10.5, height=4.6)
    rows = []
    for student in register._students.values():
        stats = register.student_overall(student.roll_no)
        if stats["total"] == 0:
            continue
        rows.append((student.roll_no, stats["percentage"],
                     stats["below_threshold"], student.name))
    rows.sort(key=lambda r: (r[1] if r[1] is not None else 100.0, r[0]))

    if not rows:
        return _empty_message(fig, "No attendance records available.")

    ax = fig.add_subplot(111)
    _style_axes(ax, "Overall Attendance % by Student", "Roll No", "Attendance %")

    labels = [r[0] for r in rows]
    pcts = [r[1] for r in rows]
    below = [r[2] for r in rows]
    colors = [CORAL if b else EMERALD for b in below]
    bars = ax.bar(labels, pcts, color=colors, width=0.66, zorder=3,
                  edgecolor="none")

    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.95, zorder=4)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])

    # Avoid crowding when there are many students.
    if len(rows) <= 16:
        for bar, pct in zip(bars, pcts):
            ax.annotate(f"{pct:.0f}%",
                        (bar.get_x() + bar.get_width() / 2, pct + 2),
                        ha="center", va="bottom", color=TEXT,
                        fontsize=7.8, fontfamily=FONT_FAMILY)

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=52, ha="right",
                       fontsize=7.3 if len(labels) > 24 else (7.6 if len(labels) > 18 else 8.4))

    _top_legend(ax, [
        Patch(facecolor=CORAL, label="Below 75%"),
        Patch(facecolor=EMERALD, label="At or above 75%"),
        Line2D([0], [0], color=THRESHOLD_COLOR, linestyle="--",
               linewidth=1.4, label="75% threshold"),
    ], ncol=3)
    return _png_bytes(fig)


def daily_chart(register) -> bytes:
    """Daily overall attendance % over time; line + area + 75% reference."""
    fig = _new_figure(width=9.6, height=4.6)
    series = register.daily_attendance()

    if not series:
        return _empty_message(fig, "No attendance records available.")

    ax = fig.add_subplot(111)
    _style_axes(ax, "Daily Overall Attendance %", "Date", "Attendance %")

    dates = [s["date"] for s in series]
    pcts = [s["percentage"] if s["percentage"] is not None else 0
            for s in series]
    x = list(range(len(dates)))

    ax.fill_between(x, pcts, color=TEAL, alpha=0.14, zorder=2)
    ax.plot(x, pcts, color=TEAL, marker="o", markersize=4.5, linewidth=2.1,
            markerfacecolor=BG, markeredgewidth=1.8, zorder=3)

    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.95, zorder=4)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.margins(x=0.03)

    max_ticks = 9
    step = max(1, math.ceil(len(dates) / max_ticks))
    tick_indices = x[::step]
    if tick_indices[-1] != x[-1] and (x[-1] - tick_indices[-1]) >= max(1, step // 2):
        tick_indices.append(x[-1])
    ax.set_xticks(tick_indices)
    ax.set_xticklabels([dates[i] for i in tick_indices],
                       rotation=35, ha="right", fontsize=8.2)

    _top_legend(ax, [
        Line2D([0], [0], color=TEAL, marker="o", markersize=4.5,
               markerfacecolor=BG, markeredgewidth=1.6, linewidth=2.0,
               label="Daily average"),
        Line2D([0], [0], color=THRESHOLD_COLOR, linestyle="--",
               linewidth=1.4, label="75% threshold"),
    ], ncol=2)
    return _png_bytes(fig)


def subjects_chart(register) -> bytes:
    """Grouped bar: subjects x section averages; falls back to Present vs
    Absent % per subject when only one section exists."""
    fig = _new_figure(width=12.0, height=4.6)
    avgs = register.subject_section_averages()
    sections = register.sections()

    if not avgs:
        return _empty_message(fig, "No attendance records available.")

    ax = fig.add_subplot(111)
    codes = sorted(avgs.keys())
    section_colors = [TEAL, ORANGE, VIOLET, EMERALD]

    if len(sections) >= 2:
        title = "Subject Average Attendance % by Section"
        xlabel = "Subject"
        width = min(0.26, 0.78 / max(1, len(sections)))
        x = list(range(len(codes)))
        handles = []
        for i, section in enumerate(sections):
            color = section_colors[i % len(section_colors)]
            values = [avgs[code].get(section) for code in codes]
            xs = [xi + (i - (len(sections) - 1) / 2) * width for xi in x]
            present_vals = [v if v is not None else 0 for v in values]
            bars = ax.bar(xs, present_vals, width=width * 0.90,
                          color=color, zorder=3)
            for bar, v in zip(bars, values):
                if v is None:
                    continue
                ax.annotate(f"{v:.0f}%",
                            (bar.get_x() + bar.get_width() / 2, v + 2.2),
                            ha="center", va="bottom", color=TEXT,
                            fontsize=7.4 if len(sections) >= 3 else 8.3,
                            fontfamily=FONT_FAMILY)
            handles.append(Patch(facecolor=color, label=f"Section {section}"))
        ax.set_xticks(x)
        ax.set_xticklabels(codes, fontsize=9.2)
    else:
        title = "Subject Attendance: Present % vs Absent %"
        xlabel = "Subject"
        width = 0.34
        x = list(range(len(codes)))
        handles = []
        for i, (label, pct_index, color) in enumerate([
            ("Present %", 0, EMERALD), ("Absent %", 1, CORAL),
        ]):
            values = []
            for code in codes:
                total_present = total_absent = 0
                for roll in register._students:
                    statuses = [
                        st for (_d, s, r), st in register._records.items()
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
            bars = ax.bar(xs, vals, width=width * 0.92, color=color, zorder=3)
            for bar, v in zip(bars, vals):
                ax.annotate(f"{v:.0f}%",
                            (bar.get_x() + bar.get_width() / 2, v + 2.2),
                            ha="center", va="bottom", color=TEXT,
                            fontsize=8.3, fontfamily=FONT_FAMILY)
            handles.append(Patch(facecolor=color, label=label))
        ax.set_xticks(x)
        ax.set_xticklabels(codes, fontsize=9.2)

    _style_axes(ax, title, xlabel, "Attendance %")
    ax.axhline(75, color=THRESHOLD_COLOR, linestyle="--", linewidth=1.4,
               alpha=0.95, zorder=4)
    ax.set_ylim(0, 114)
    ax.set_yticks([0, 25, 50, 75, 100])
    handles.append(Line2D([0], [0], color=THRESHOLD_COLOR, linestyle="--",
                          linewidth=1.4, label="75% threshold"))
    _top_legend(ax, handles, ncol=len(handles))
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
