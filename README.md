<h1 align="center">📊 AttendanceAlert: Student Attendance &amp; Shortage Alert</h1>

<h3 align="center">Dual-Interface OOP Attendance Engine with Real-Time Shortage Detection</h3>
<br>

<div align="center">

  <!-- Project Meta Badges -->

<a href="#-problem-statement-overview"><img src="https://img.shields.io/badge/Python_Mini_Project-Group_2-0284c7?style=flat-square" alt="Group 2 Mini Project" /></a>
<a href="#-architecture--shared-core"><img src="https://img.shields.io/badge/Sections-A_%7C_B_%7C_C_(30_Students)-4f46e5?style=flat-square" alt="Sections A B C" /></a>
<a href="#-exact-recovery-math"><img src="https://img.shields.io/badge/Threshold-75%25_Minimum-059669?style=flat-square" alt="75% Threshold" /></a>
<a href="#-csv-data-schemas"><img src="https://img.shields.io/badge/Storage-Local_CSV_(Atomic)-0f766e?style=flat-square" alt="Local CSV" /></a>

  <!-- Technology Stack Badges -->

<a href="#"><img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python" /></a>
<a href="#"><img src="https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white" alt="Flask" /></a>
<a href="#"><img src="https://img.shields.io/badge/Matplotlib-Agg_Backend-11557c" alt="Matplotlib" /></a>
<a href="#"><img src="https://img.shields.io/badge/Frontend-HTML_%2F_CSS_%2F_Vanilla_JS-1e293b" alt="HTML CSS JS" /></a>

</div>

**AttendanceAlert** is a lightweight, offline-first **Student Attendance & Shortage Alert** system built around a single typed Python OOP engine (`AttendanceRegister`). Both an **interactive CLI menu** (`cli.py`) and a **dark-mode Flask web dashboard** (`web/app.py`) read and write the exact same CSV files under `data/` with atomic writes, external-edit auto-sync, exact fraction-based recovery math, and crisp Matplotlib analytics across **Sections A, B, and C**.

<div align="center">

> **Python Mini Project | Group 2: Student Attendance and Shortage Alert**  
> **100% Local & Offline:** Zero CDN dependencies, zero database server, zero build step  
> **Created &amp; Documented by:** **Project Contributors**

</div>
<br>

<div align="center">
  <!-- Navigation Bar -->
  <a href="#-problem-statement-overview"><img src="https://img.shields.io/badge/📌_Problem_Statement-0f172a?style=for-the-badge" alt="Problem Statement" /></a>
  <a href="#-architecture--shared-core"><img src="https://img.shields.io/badge/💡_Architecture-0f172a?style=for-the-badge" alt="Architecture" /></a>
  <a href="#️-core-system-capabilities"><img src="https://img.shields.io/badge/⚙️_Capabilities-0f172a?style=for-the-badge" alt="Capabilities" /></a>
  <a href="#-csv-data-schemas"><img src="https://img.shields.io/badge/📊_Data_Schemas-0f172a?style=for-the-badge" alt="Data Schemas" /></a>
  <a href="#-quick-start-guide-windows"><img src="https://img.shields.io/badge/🚀_Quick_Start-0f172a?style=for-the-badge" alt="Quick Start" /></a>
  <a href="#-rest-api-reference"><img src="https://img.shields.io/badge/📡_API_Docs-0f172a?style=for-the-badge" alt="API Docs" /></a>
</div>

---

## 📌 Problem Statement Overview

| Attribute             | Specification Details                                                                                                                                                                                                                                                                       |
| :-------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Group**             | **Group 2**                                                                                                                                                                                                                                                                                 |
| **Project Title**     | **Student Attendance and Shortage Alert**                                                                                                                                                                                                                                                   |
| **Problem Statement** | Faculty must find students below **75%** attendance before exams. Manual totals across subjects are slow and error-prone. The group builds a system that records daily attendance and warns students early.                                                                                 |
| **Core Features**     | • Maintain student and subject lists<br>• Mark attendance for a class by entering only absentee roll numbers<br>• Show subject-wise and overall percentage for any student<br>• List students below 75% and the classes each must attend to recover<br>• Export a shortage report as a file |
| **Data Files**        | `students.csv` (roll number, name, section), `subjects.csv` (code, name, faculty), `attendance.csv` (date, subject, roll number, status)                                                                                                                                                    |
| **Required Classes**  | `Person` (base class) with `Student` and `Faculty`; `Subject`; `AttendanceRegister` for marking and reports                                                                                                                                                                                 |
| **Required Charts**   | Bar chart of attendance by student with a 75% line; line chart of daily attendance; grouped bars comparing subjects across sections                                                                                                                                                         |

### The Real-World Challenge

1. **Slow Roll-Call Workflows:** Calling and marking every present student wastes class time. An absentee-only workflow records only missing roll numbers and marks the rest of the section present.
2. **Floating-Point Rounding Errors:** Naive float comparisons (e.g., `74.999999%`) can misclassify borderline students sitting right on the `75%` threshold.
3. **Hidden Recovery Targets:** Knowing a student is below `75%` is not enough — faculty and students need the exact number of consecutive future classes required to recover.
4. **Silent Overwrites & Bad Input:** Duplicate session entries or mistyped roll numbers from another section corrupt historical records if not rejected atomically.
5. **Delayed Reporting:** Faculty need instant, shareable shortage lists and visual charts comparing students, daily trends, and subject performance across Sections `A`, `B`, and `C`.

---

## 💡 Architecture & Shared Core

One pure-Python engine (`core/register.py`) drives both the CLI and the Flask web dashboard. Neither interface reads or writes CSV files directly.

```mermaid
flowchart TD
    subgraph Interfaces ["Dual User Interfaces"]
        CLI["Interactive CLI Menu<br/>cli.py"]
        WEB["Flask Web Dashboard<br/>web/app.py"]
    end

    subgraph Core ["Shared OOP Core (core/)"]
        REG["AttendanceRegister<br/>core/register.py"]
        SEED["Deterministic Seeder<br/>core/seed.py"]
        MATH["Exact Fraction Math<br/>75% Threshold &amp; Recovery"]
        CHART["Matplotlib Agg Charts<br/>core/charts.py"]
        EXP["CSV / TXT Exporter<br/>core/exporter.py"]
    end

    subgraph Models ["Domain Models (models/)"]
        PERSON["Person (Base)<br/>Student / Faculty"]
        SUBJ["Subject"]
    end

    subgraph Storage ["Atomic CSV Storage (data/)"]
        SCSV[("students.csv")]
        BCSV[("subjects.csv")]
        ACSV[("attendance.csv")]
    end

    CLI --> REG
    WEB --> REG
    SEED -.->|"seeds if missing"| Storage
    REG --> MATH
    REG --> Models
    REG <-->|"atomic write + os.replace"| Storage
    REG --> CHART
    REG --> EXP

    classDef ui fill:#1e3a8a,stroke:#60a5fa,color:#fff,stroke-width:2px
    classDef core fill:#0f766e,stroke:#5eead4,color:#fff,stroke-width:2px
    classDef model fill:#4c1d95,stroke:#c084fc,color:#fff,stroke-width:2px
    classDef data fill:#0f172a,stroke:#38bdf8,color:#fff,stroke-width:2px

    class CLI,WEB ui
    class REG,SEED,MATH,CHART,EXP core
    class PERSON,SUBJ model
    class SCSV,BCSV,ACSV data
```

> **Target End-Users:** Faculty, Class Coordinators, Students  
> **Seeded Sample Dataset:** **30 students** across **Sections A, B, and C** (`A01`–`A10`, `B01`–`B10`, `C01`–`C10`), **5 CSE subjects**, **1,950 attendance rows**, **10 shortage students** (`< 75%`).

### OOP Domain Model

| Class                | Module              | Responsibility                                                                      |
| :------------------- | :------------------ | :---------------------------------------------------------------------------------- |
| `Person`             | `models/person.py`  | Base class capturing shared identity fields (`name`, `email`).                      |
| `Student(Person)`    | `models/person.py`  | Represents an enrolled student (`roll_no`, `section`, normalized uppercase).        |
| `Faculty(Person)`    | `models/person.py`  | Represents a teaching faculty member (`faculty_id`, `department`, `subject_codes`). |
| `Subject`            | `models/subject.py` | Represents a course (`code`, `name`, assigned `Faculty`).                           |
| `AttendanceRegister` | `core/register.py`  | Thread-safe CSV-backed engine handling CRUD, marking, sync, and analytics.          |

### Exact Recovery Math

Using `fractions.Fraction` with threshold $r = \frac{75}{100} = \frac{3}{4}$ (zero floating-point edge cases):

- **Shortage condition:** a student with $P$ present out of $T$ total classes is below threshold if and only if:
  $$P \times 4 < T \times 3$$
- **Consecutive classes needed to recover:**
  $$\left\lceil \frac{rT - P}{1 - r} \right\rceil = \max(0,\; 3T - 4P)$$
- **Zero-class guard:** when $T = 0$, `percentage` is `None` (rendered as `N/A`), `below_threshold` is `False`, and `classes_needed` is `0` — never a division by zero or false shortage alert.

---

## 🖥️ Screenshots

### Screenshots of CLI

<p align="center">
  <img src="archive/cli1.png" alt="cli1" width="48%">
  <img src="archive/cli2.png" alt="cli2" width="48%">
</p>

### Screenshots of Web

<p align="center">
  <img src="archive/web_dashboard.png" alt="web_dashboard" width="48%">
  <img src="archive/web_analytics.png" alt="web_analytics" width="48%">
</p>

<p align="center">
  <img src="archive/web_attendance.png" alt="web_attendance" width="48%">
  <img src="archive/web_manage.png" alt="web_manage" width="48%">
</p>

---

## ⚙️ Core System Capabilities

### 1. Absentee-Only Attendance Marking

- Enter date (`YYYY-MM-DD`), subject code, section (dynamically lists all sections such as `A`, `B`, `C`), and only the **absentee roll numbers** (comma/space separated; blank = all present).
- Case-insensitive normalization and automatic deduplication (`" a02 "` + `"A02"` → single `"A02"`).
- **Zero partial writes:** any unknown or wrong-section roll rejects the entire batch before touching disk.
- **Slice-level conflict protection:** marking an existing `(date, subject, section)` session raises `AttendanceConflict` (HTTP `409`) until explicitly overwritten, leaving other sections untouched.

### 2. Live External-Write Auto-Sync & Atomic Saves

- Every CSV save writes to a temp file in the same directory and swaps it in with `os.replace`, guarded by `threading.RLock`.
- `_sync_if_stale()` tracks `(st_mtime_ns, st_size)` per file so edits made from the CLI or another process are picked up automatically without calling `reload()`.

### 3. Dynamic Multi-Section Student & Subject CRUD

- Supports **any section dynamically** from data (seeded with Sections `A`, `B`, and `C`: 10 students each).
- Add, search, update (including renaming `roll_no` or `code`), and delete students and subjects from either the CLI or `/manage`.
- Deleting a student or subject with linked attendance records returns the exact `linked_rows` count and requires explicit confirmation before cascading.

### 4. Three Matplotlib Agg Analytics Charts

Built strictly with `Figure` + `FigureCanvasAgg` (never `pyplot`) using the dark dashboard surface color (`#131b2e`) at `140 DPI`:

| Chart        | Route                  | Description                                                                                                                                                                |
| :----------- | :--------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Students** | `/charts/students.png` | Bar chart of overall attendance % for all 30 students sorted ascending; coral `< 75%`, emerald `≥ 75%`, dashed threshold line, rotated roll labels (`52°`).                |
| **Daily**    | `/charts/daily.png`    | Line chart of daily overall attendance % with translucent area fill, crisp markers, and evenly spaced rotated date ticks.                                                  |
| **Subjects** | `/charts/subjects.png` | Grouped bar chart comparing **Section A**, **Section B**, and **Section C** averages per subject (`CS301`–`CS305`) with top horizontal legend and `ylim(0, 114)` headroom. |

### 5. CSV & Fixed-Width TXT Shortage Exports

- On-demand shortage reports include overall %, classes needed, and per-subject breakdowns.
- Download directly from the web dashboard header (`Export Report`) or save to `exports/` via CLI Option `6`.

---

## 📊 CSV Data Schemas

All files live under `data/` (UTF-8 encoded, `newline=""`, seeded deterministically on first run only if missing):

| File                  | Columns                       | Seeded Rows | Notes                                                                            |
| :-------------------- | :---------------------------- | :---------: | :------------------------------------------------------------------------------- |
| `data/students.csv`   | `roll_no,name,section,email`  |    `30`     | `A01`–`A10` (Sec A), `B01`–`B10` (Sec B), `C01`–`C10` (Sec C); `email` optional. |
| `data/subjects.csv`   | `code,name,faculty`           |     `5`     | `CS301`–`CS305`, each linked to its `Faculty`.                                   |
| `data/attendance.csv` | `date,subject,roll_no,status` |   `1,950`   | Keyed by `(date, subject, roll_no)`; `status` is `P` or `A`.                     |

---

## 📂 Folder Structure

```text
attendance_system/
├── data/                       # Shared CSV storage (seeded if missing)
│   ├── attendance.csv          # 1,950 records (30 students x 5 subjects x 13 sessions)
│   ├── students.csv            # 30 students across Sections A, B, and C
│   └── subjects.csv            # 5 CSE subjects with assigned faculty
├── exports/                    # Generated CSV/TXT reports & saved chart PNGs
│   └── .gitkeep
├── models/                     # OOP domain models
│   ├── __init__.py
│   ├── person.py               # Person, Student, Faculty
│   └── subject.py              # Subject
├── core/                       # Shared application engine
│   ├── __init__.py
│   ├── charts.py               # Matplotlib Agg chart generators (3-section ready)
│   ├── constants.py            # Paths, SHORTAGE_THRESHOLD, status codes
│   ├── exporter.py             # CSV & fixed-width TXT report exporter
│   ├── register.py             # AttendanceRegister engine & recovery math
│   └── seed.py                 # Deterministic 3-section sample dataset seeder
├── web/                        # Flask dashboard (100% local, no CDN)
│   ├── __init__.py
│   ├── app.py                  # App factory, HTML routes, JSON API, favicon
│   ├── static/
│   │   ├── favicon.svg         # Offline Python SVG favicon
│   │   ├── css/styles.css      # Dark-mode responsive stylesheet
│   │   └── js/                 # Modular ES scripts (app, mark, students, manage, analytics)
│   └── templates/              # Jinja2 templates (base + 5 pages)
├── tests/                      # unittest test suite
│   ├── __init__.py
│   └── test_register.py
├── cli.py                      # Interactive CLI menu
├── main.py                     # Launcher (CLI default, --web for Flask)
├── requirements.txt            # flask>=3.0, matplotlib>=3.8
├── .gitignore
└── README.md
```

---

## 🚀 Quick Start Guide (Windows)

### Prerequisites

- **Python 3.10+** available as `python`
- **pip**

### Step-by-Step Setup

```powershell
# 1. Move into the project folder
cd attendance_system

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the interactive CLI menu
python main.py --cli

# 4. Or launch the localhost web dashboard directly
python main.py --web
```

`main.py` supports both modes explicitly (`--cli` is also the default if no flag is passed). In `--web` mode it scans ports `5000`–`5019` for an open port, prints the live `http://127.0.0.1:<port>` URL in the terminal, opens your default browser, and exits cleanly on `Ctrl+C`.

---

## 💻 CLI Menu Overview

| Option | Action                                                                                      |
| :----: | :------------------------------------------------------------------------------------------ |
|  `1`   | View / Search / Add / Update / Delete Students (supports any section, cascade confirmation) |
|  `2`   | View / Search / Add / Update / Delete Subjects (with cascade confirmation)                  |
|  `3`   | Mark Attendance (absentee-only, slice overwrite confirmation)                               |
|  `4`   | Student Attendance Lookup (overall + per-subject + classes needed)                          |
|  `5`   | List Shortage Students (`< 75%`) & Recovery Classes                                         |
|  `6`   | Export Shortage Report (CSV, TXT, or Both → `exports/`)                                     |
|  `7`   | Generate & Save All 3 Charts (PNG → `exports/`)                                             |
|  `8`   | Launch Localhost Web Dashboard (runs in a daemon thread)                                    |
|  `0`   | Exit                                                                                        |

---

## 📡 REST API Reference

### Web Pages & Assets

| Route              | Description                                                                                       |
| :----------------- | :------------------------------------------------------------------------------------------------ |
| `GET /`            | Dashboard — shortage summary band, top shortage preview, recent sessions                          |
| `GET /mark`        | Mark Attendance — dynamic section dropdown (A/B/C), live absentee chip preview & overwrite banner |
| `GET /students`    | Student Directory — live search & slide-out per-subject breakdown drawer                          |
| `GET /manage`      | Manage Lists — tabbed Student & Subject CRUD with cascade delete modal                            |
| `GET /analytics`   | Analytics — 3 Matplotlib charts, filterable/sortable shortage report, exports                     |
| `GET /favicon.ico` | Serves the offline Python SVG favicon (`web/static/favicon.svg`)                                  |

### JSON API, Charts & Exports

| Method   | Endpoint                           | Description                                                             |
| :------- | :--------------------------------- | :---------------------------------------------------------------------- |
| `GET`    | `/api/summary`                     | Totals, overall average %, and active `shortage_count`                  |
| `GET`    | `/api/students`                    | List/filter students (`?section=`, `?q=`) with enriched `overall` stats |
| `POST`   | `/api/students`                    | Add a new student (`409` on duplicate `roll_no`)                        |
| `GET`    | `/api/students/<roll_no>`          | Full student detail with per-subject breakdown                          |
| `PUT`    | `/api/students/<roll_no>`          | Update student fields (supports renaming `roll_no`)                     |
| `DELETE` | `/api/students/<roll_no>`          | Delete student (`?cascade=true` required when linked rows exist)        |
| `GET`    | `/api/subjects`                    | List/search subjects                                                    |
| `POST`   | `/api/subjects`                    | Add a new subject (`409` on duplicate `code`)                           |
| `PUT`    | `/api/subjects/<code_id>`          | Update subject fields (re-keys attendance rows on rename)               |
| `DELETE` | `/api/subjects/<code_id>`          | Delete subject (`?cascade=true` required when linked rows exist)        |
| `POST`   | `/api/attendance/preview`          | Validate rolls, preview P/A chips, detect slice conflict                |
| `POST`   | `/api/attendance`                  | Commit attendance (`409` on conflict unless `overwrite: true`)          |
| `GET`    | `/api/shortage`                    | Filterable/sortable list of students below `75%`                        |
| `GET`    | `/charts/<name>.png`               | Live chart PNG (`students`, `daily`, `subjects`; `no-store`)            |
| `GET`    | `/export/shortage?format=csv\|txt` | Download shortage report attachment                                     |

---

## 🧪 Testing

```powershell
python -W default -m unittest discover -s tests -v
```

The `unittest` suite covers exact fraction recovery math, `T = 0` handling, absentee-only marking and validation/conflict rules, atomic UTF-8 CSV round-trips, CRUD + cascade deletion, external-write auto-sync, 3-section (`A`/`B`/`C`) seed integrity and grouped chart PNG rendering, CLI shortage output, report exporters, and Flask page/API routes.


## 👥 Contributors

This project was developed collaboratively by the following team members:

<table align="center">
  <tr>
    <td align="center" width="25%">
      <a href="https://github.com/sayantan-pachal">
        <img src="https://github.com/sayantan-pachal.png" width="100px;" alt="Sayantan Pachal"/>
        <br />
        <b>Sayantan Pachal</b>
      </a>
      <br />
      <sub>@sayantan-pachal</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/Koushani5X">
        <img src="https://github.com/Koushani5X.png" width="100px;" alt="Koushani Halder"/>
        <br />
        <b>Koushani Halder</b>
      </a>
      <br />
      <sub>@Koushani5X</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/shounakdas88">
        <img src="https://github.com/shounakdas88.png" width="100px;" alt="Shounak Das"/>
        <br />
        <b>Shounak Das</b>
      </a>
      <br />
      <sub>@shounakdas88</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/sayandip-pati">
        <img src="https://github.com/sayandip-pati.png" width="100px;" alt="Sayandip Pati"/>
        <br />
        <b>Sayandip Pati</b>
      </a>
      <br />
      <sub>@sayandip-pati</sub>
    </td>
  </tr>
</table>

---

<div align="center">
  <p>
    <sub><b>AttendanceAlert</b> — Group 2 Python Mini Project. Built with Python, Flask, and Matplotlib.</sub><br />
    <sub>Created &amp; Documented by <b>Sayantan Pachal</b></sub>
  </p>
</div>
