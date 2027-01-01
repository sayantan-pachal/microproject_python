# Contributing to AttendanceAlert

Thank you for considering contributing to **AttendanceAlert – Student Attendance and Shortage Alert**.

AttendanceAlert is a collaborative Python project designed to manage student attendance, calculate attendance percentages, identify attendance shortages, and provide reports through a command-line interface and a local Flask dashboard.

Contributions are welcome in the form of bug fixes, feature improvements, code optimization, testing, documentation, and user-interface enhancements.

This document explains the recommended workflow and standards for contributing to the project.

---

## 1. Before You Start

Before making changes, please:

- Read the project's `README.md` to understand its features, setup instructions, and overall structure.
- Check the existing issues and discussions to avoid duplicating ongoing work.
- Understand the relevant module before modifying it.
- Discuss significant changes with the project contributors before starting implementation.

For major changes, such as modifying attendance calculations, changing the CSV data structure, introducing new dependencies, or restructuring the application, open an issue first to discuss the proposed approach.

## 2. Development Environment Setup

### Prerequisites

Make sure you have the following installed:

- Python 3.10 or later.
- pip (Python package installer).
- Git.
- A code editor or IDE of your choice.

### Fork and Clone the Repository

1. Fork the AttendanceAlert repository on GitHub.
2. Clone your fork:

   ```bash
   git clone <repository-url>
   ```

3. Navigate to the project directory:

   ```bash
   cd AttendanceAlert
   ```

### Create a Virtual Environment

It is recommended to use a virtual environment to keep project dependencies isolated.

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install Dependencies

Install the required packages using the project's dependency file:

```bash
pip install -r requirements.txt
```

Follow the application launch instructions provided in `README.md` to run the CLI or local Flask dashboard.

## 3. Understanding the Project Structure

Before contributing, familiarise yourself with the main project directories and their responsibilities.

| Directory / File | Purpose |
|---|---|
| `core/` | Contains the main attendance-related logic and register operations. |
| `core/register.py` | Handles attendance register operations and related calculations. |
| `models/` | Contains the domain models, including `Person`, `Student`, `Faculty`, and `Subject`. |
| `web/` | Contains the Flask application and dashboard-related components. |
| `web/app.py` | Provides the Flask application setup. |
| `tests/` | Contains automated tests written using Python's `unittest` framework. |
| `data/` | Stores the CSV files used for student, subject, and attendance records. |
| `exports/` | Holds generated reports and exported files. |
| `main.py` | Application entry point. |
| `cli.py` | Provides the command-line interface. |
| `requirements.txt` | Lists the project's Python dependencies. |

Contributors should place new code in the appropriate module rather than unnecessarily duplicating existing functionality or introducing unrelated files into the project root.

## 4. Coding Standards and Best Practices

To maintain consistency and readability, all contributions should follow these guidelines.

### Python Code

- Follow standard Python naming conventions.
- Use meaningful names for variables, functions, classes, and modules.
- Keep functions focused on a single responsibility wherever practical.
- Avoid unnecessary code duplication.
- Include comments or docstrings where they help explain non-obvious logic.
- Handle invalid input and expected exceptions appropriately.
- Avoid hardcoding values that should be configurable or derived from existing project data.

### Project Architecture

AttendanceAlert separates its domain models, core attendance logic, command-line interface, and web interface.

Please preserve these responsibilities when adding or modifying features.

- Keep attendance and shortage calculations in the appropriate core modules.
- Keep domain-specific data structures within `models/`.
- Keep Flask routes and dashboard-related code within `web/`.
- Reuse existing core functionality instead of implementing separate calculation logic for the CLI and dashboard.
- Avoid introducing circular imports or unnecessary dependencies between modules.

### Attendance Calculations

Attendance calculations are a central part of this project and require particular care.

When modifying attendance-related functionality:

- Preserve the existing attendance and shortage calculation rules unless a change is intentionally agreed upon.
- Keep recovery and shortage calculations mathematically consistent with the existing implementation.
- Pay attention to fractional values and rounding behaviour.
- Consider edge cases such as zero conducted classes, missing records, and invalid attendance values.
- Ensure that changes do not produce conflicting results between the CLI and web dashboard.

Any modification to the calculation logic should be accompanied by appropriate tests.

### CSV Data Handling

The project uses CSV files for its student, subject, and attendance data.

Contributors should:

- Preserve the existing CSV structure and expected headers.
- Use appropriate file-handling practices.
- Validate data before processing it.
- Avoid accidentally overwriting existing records.
- Handle missing or malformed data safely.
- Use sample or synthetic records during development and testing.

Never commit private student information, real attendance records, or other sensitive personal data.

### Web Dashboard and Frontend

When working on the Flask dashboard:

- Follow the existing Flask application structure.
- Keep templates within the appropriate templates directory.
- Keep stylesheets and JavaScript files in their existing static structure.
- Maintain consistency with the current dashboard design.
- Ensure that forms, tables, and interactive elements remain usable.
- Check that changes do not break existing dashboard functionality.

### Dependencies

Before adding a new package:

1. Check whether the required functionality can be implemented using existing dependencies.
2. Consider the impact on installation and compatibility.
3. Add the package to `requirements.txt` when it is genuinely required.
4. Explain why the new dependency is needed in the related Pull Request.

Avoid adding unnecessary libraries or introducing large dependencies for small features.

## 5. Testing Requirements

Testing is important because changes to attendance calculations, CSV operations, and report generation can affect the reliability of the entire application.

Before submitting a contribution:

- Run the existing unit tests.
- Add or update tests for modified functionality.
- Test relevant edge cases.
- Check that existing features continue to work.
- Verify the affected CLI or dashboard functionality manually where appropriate.

Run the project's test suite using:

```bash
python -m unittest discover -s tests
```

A contribution should not knowingly introduce failing tests or break previously working functionality.

## 6. Branching and Commit Guidelines

Use a separate branch for each contribution rather than making unrelated changes directly on the main branch.

Suggested branch naming conventions:

| Change Type | Example |
|---|---|
| New feature | `feature/attendance-report` |
| Bug fix | `fix/shortage-calculation` |
| Documentation | `docs/update-readme` |
| Code improvement | `refactor/register-logic` |
| Tests | `test/attendance-register` |

### Commit Messages

Write clear and meaningful commit messages that describe the changes.

Examples:

```text
feat: add attendance report filtering
fix: correct shortage calculation
docs: update project setup instructions
test: add attendance register test cases
refactor: improve CSV processing
```

Keep commits focused on related changes and avoid including generated files, temporary files, or unrelated modifications.

## 7. Submitting a Pull Request

Once your changes are complete:

1. Make sure the application and relevant tests work correctly.
2. Push your branch to your fork.
3. Open a Pull Request against the project's main repository.
4. Provide a clear explanation of the changes.
5. Respond to review feedback and make necessary corrections.

### Pull Request Description

A Pull Request should include the following information:

**Summary**
- Briefly explain what the contribution introduces or changes.

**Motivation**
- Describe the issue being addressed or the reason for the improvement.

**Changes Made**
- List the important files, modules, or features affected.

**Testing**
- Mention the tests performed and their results.

**Screenshots**
- Include screenshots when the changes affect the dashboard or other visible interface elements.

Keep each Pull Request focused on one feature, fix, or closely related group of improvements.

## 8. Reporting Bugs and Suggesting Features

Before reporting a problem, check whether a similar issue has already been submitted.

When reporting a bug, include:

- A clear and descriptive title.
- Steps to reproduce the problem.
- Expected behaviour.
- Actual behaviour.
- Relevant error messages or screenshots.
- Python version and operating system, where relevant.

For feature requests, explain the proposed functionality, its purpose, and how it would improve AttendanceAlert.

Avoid including real student records, personal information, or sensitive data in issue reports.

## 9. Security and Responsible Data Handling

AttendanceAlert handles student and attendance-related information through local CSV files.

Contributors must take care not to expose sensitive information during development, testing, or collaboration.

- Use synthetic data for examples and tests.
- Do not commit passwords, API keys, tokens, or private configuration files.
- Do not upload real student records to public repositories or issue trackers.
- Avoid exposing local data files through the web application.
- Do not treat the local Flask dashboard as a production-ready system for sensitive student records.

For information about reporting security vulnerabilities, refer to `SECURITY.md`.

## 10. Documentation Contributions

Documentation is an important part of maintaining the project.

When adding or modifying a feature:

- Update the `README.md` when setup instructions, functionality, or usage details change.
- Update relevant explanations and examples.
- Keep commands consistent with the actual application.
- Check that links and file references are valid.
- Avoid documenting features that have not yet been implemented.

Documentation changes should accurately reflect the current state of the project.

## 11. Code of Conduct

All contributors are expected to follow the standards described in `CODE_OF_CONDUCT.md`.

Respectful communication, constructive feedback, collaboration, and responsible development are expected throughout the contribution process.

---

## Thank You

Every useful contribution helps improve AttendanceAlert, whether it involves fixing a calculation, improving the dashboard, strengthening the tests, or making the documentation clearer.

Thank you for taking the time to contribute to the project.

**AttendanceAlert Project Contributors**