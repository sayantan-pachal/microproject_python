# Student Attendance & Shortage Alert

A 15-day mini-project: a single pure-Python shared core powering two thin
interfaces — an interactive CLI menu (`cli.py`) and a localhost web dashboard
(`web/app.py` via Flask + Jinja2) — that read and write the exact same CSV
files under `data/`.

## Tech stack

- Python 3.10+ standard library
- [Flask](https://flask.palletsprojects.com/) — web dashboard + JSON API
- [Matplotlib](https://matplotlib.org/) — chart generation (Agg backend, no display server needed)
- HTML / CSS / vanilla JavaScript — frontend (100% local, no CDN, works offline)

No Node.js, npm, Pandas, NumPy, or external CDN links.

## Folder layout

```
attendance_system/
├── data/             # students.csv, subjects.csv, attendance.csv (seeded on first run)
├── exports/          # Shortage reports (CSV/TXT) and saved chart PNGs
├── models/           # Person, Student, Faculty, Subject domain models
├── core/             # register, seed, charts, exporter, constants
├── web/              # Flask app, Jinja2 templates, static CSS/JS
├── tests/            # unittest suite
├── cli.py            # Interactive CLI menu
├── main.py           # Launcher (CLI by default, --web for Flask directly)
├── requirements.txt
└── README.md
```

## Setup & run (Windows PowerShell / CMD)

```powershell
# 1. Create & activate a virtual environment (recommended)
python -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the interactive CLI menu
python main.py

# 4. Launch the localhost web dashboard directly
python main.py --web
```

`main.py` scans ports `5000` through `5019` for a free one, prints the live
`http://127.0.0.1:<port>` URL, opens the default browser, and waits cleanly
until `Ctrl+C`.

From the CLI menu, option **8** launches the same Flask dashboard in a
daemon thread while keeping the CLI usable.

## Architecture

- `core/constants.py` — paths, `SHORTAGE_THRESHOLD = 75`, encodings
- `models/person.py` — `Person` base, `Student(Person)`, `Faculty(Person)`
- `models/subject.py` — `Subject`
- `core/register.py` — `AttendanceRegister`: typed CSV-backed engine,
  CRUD, absentee-only marking with zero-partial-write validation, exact
  percentage/recovery math using `fractions.Fraction` integer math
- `core/seed.py` — deterministic sample data (fixed seed), generated only
  when CSVs are missing
- `core/charts.py` — Matplotlib Agg (`Figure` + `FigureCanvasAgg`, never
  `pyplot`): students, daily, subjects charts
- `core/exporter.py` — shortage reports in CSV and fixed-width TXT
- `web/app.py` — Flask app factory `create_app(register)` with page routes,
  JSON API, chart PNG endpoints (`Cache-Control: no-store`), export downloads
- `cli.py` / `main.py` — CLI menu and launcher

### Exact recovery math (no floating-point edge cases)

With `r = Fraction(75, 100) = 3/4`, a student is below threshold iff
`P * r.denominator < T * r.numerator`. Classes needed to recover:

`ceil((r * T - P) / (1 - r))` → for 75%, exactly `max(0, 3*T - 4*P)`.

`T == 0` yields `percentage = None` ("N/A") and `0` classes needed — never a
division by zero, never a false shortage flag.

## Demo walkthrough

**CLI:**
1. `python main.py` — opens the menu; sample data seeds automatically on first run.
2. Option 4 — look up a student: overall %, per-subject %, recovery classes.
3. Option 5 — list students below 75%.
4. Option 3 — mark attendance: pick date/subject/section, type absentee rolls
   (blank = all present), confirm before overwriting an existing session.
5. Option 6/7 — export shortage report (CSV/TXT) and save charts to `exports/`.
6. Option 8 — launch the localhost web dashboard from the CLI.

**Web:**
1. `python main.py --web` — browser opens at `http://127.0.0.1:<port>`.
2. `/mark` — mark attendance with a live present/absent chip preview.
3. `/students` — search students, open the breakdown drawer with per-subject
   progress and recovery classes.
4. `/manage` — add/update/delete students and subjects (cascade delete shows
   linked row counts).
5. `/analytics` — three Matplotlib charts, shortage table, CSV/TXT exports.

## Tests

```powershell
python -m unittest discover -s tests -v
```

Covers exact recovery math, absentee-only marking and rejection rules,
Windows-safe CSV round-trips, CRUD + cascade, exporters, chart PNG headers,
and Flask page/API routes (including `409` conflicts and chart cache headers).
