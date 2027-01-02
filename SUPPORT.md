# Support

## AttendanceAlert Project

This document explains where users and contributors can find help when installing, running, using, or troubleshooting AttendanceAlert.

AttendanceAlert is a Python-based student attendance and shortage-alert system with a command-line interface and a Flask web dashboard.

## 1. Before Requesting Support

Before reporting a problem, please review the following resources:

| Resource | Purpose |
|---|---|
| `README.md` | Project overview, features, architecture, setup, and usage |
| `requirements.txt` | Python dependency specifications |
| `CONTRIBUTING.md` | Development and contribution instructions |
| `SECURITY.md` | Private security vulnerability reporting |
| `tests/` | Automated test cases |

Check whether the issue has already been reported in the repository.

## 2. Installation Support

### 2.1 Requirements

The project requires:

- Python 3.10 or later.
- pip.
- Git, if cloning the repository.
- A compatible operating system with Python support.

### 2.2 Install Dependencies

From the project root, run:

```bash
pip install -r requirements.txt
```

If installation fails, verify that:

- Python is installed correctly.
- The correct Python version is being used.
- pip is available.
- The virtual environment is activated, if one is being used.
- The terminal is currently inside the project directory.

### 2.3 Run the Application

For the command-line interface:

```bash
python main.py
```

For the Flask web dashboard:

```bash
python main.py --web
```

For additional usage information, refer to the README.

## 3. Common Troubleshooting Areas

### 3.1 Dependency or Import Errors

If Python reports that a module cannot be imported:

1. Confirm that the virtual environment is activated.
2. Install the dependencies from `requirements.txt`.
3. Verify the Python interpreter selected by your editor.
4. Run the application again.

### 3.2 CSV Data Issues

AttendanceAlert uses CSV files for local data storage.

If records are missing or appear incorrect:

- Confirm that the expected files exist in the `data/` directory.
- Check that the CSV headers and record formats have not been modified.
- Verify that the application has permission to read and write the relevant files.
- Preserve a backup before manually editing application data.

### 3.3 Web Dashboard Issues

If the Flask dashboard does not start or a page does not load:

- Confirm that dependencies are installed.
- Check the terminal output for errors.
- Verify that the application is being started from the project root.
- Check whether the local address and port are available.

### 3.4 Incorrect Attendance Results

If attendance percentages or shortage calculations appear incorrect:

- Verify the attendance records for the affected student.
- Confirm the selected subject and date.
- Check whether the relevant attendance session has been recorded correctly.
- Report the issue with sample or anonymized data.

Do not share real student records in public support requests.

## 4. Getting Help

For general questions, usage problems, and reproducible bugs, use the repository's GitHub Issues section.

When opening an issue, include:

- A descriptive title.
- A clear explanation of the problem.
- Steps to reproduce it.
- Expected and actual behavior.
- Relevant error messages.
- Python version and operating system.
- Screenshots, where useful.

For feature requests, explain the problem the proposed feature would solve and how it would fit into the existing application.

## 5. Security-Related Issues

Do not report security vulnerabilities through public GitHub Issues.

Follow the private reporting procedure in [`SECURITY.md`](SECURITY.md).

## 6. Support Scope

AttendanceAlert is an academic group project. Support is provided on a best-effort basis.

The project does not currently promise:

- Guaranteed response times.
- Commercial technical support.
- Formal service-level agreements.
- Guaranteed compatibility with every operating system or Python environment.
- Continuous maintenance or long-term support.

## 7. Contributing to Support Documentation

If you identify an unclear instruction or a recurring issue, you are welcome to suggest an improvement to the README or relevant documentation.

Refer to [`CONTRIBUTING.md`](CONTRIBUTING.md) for the contribution process.

---

We appreciate your interest in AttendanceAlert and your efforts to help improve the project.