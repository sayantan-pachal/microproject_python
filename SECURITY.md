# Security Policy

## AttendanceAlert Project

The AttendanceAlert project takes the responsible handling of security-related issues seriously. This document describes the supported project status, security considerations, vulnerability reporting procedure, and expectations for responsible disclosure.

## 1. Supported Versions

AttendanceAlert is an academic Python mini-project. Security fixes and maintenance are considered on a best-effort basis.

| Version | Security Support |
|---|---|
| Current repository version | Best-effort review and fixes |
| Older versions | Not guaranteed |

No formal long-term support schedule or release-based security maintenance policy is currently established.

## 2. Project Security Overview

AttendanceAlert is designed as a local, offline-first application.

Its current architecture includes:

- A Python-based attendance-management engine.
- A command-line interface.
- A Flask web dashboard.
- CSV-based local data storage.
- Local report and chart generation.

The application is configured to run on the local machine. The current project should not be assumed to provide production-grade security controls.

### 2.1 Important Security Limitations

The project does not currently establish a complete authentication and authorization system for protecting student or faculty records.

Therefore:

- Do not expose the Flask dashboard to an untrusted public network.
- Do not use the project as a production student-information system without an appropriate security review.
- Do not store real student records in a publicly accessible repository.
- Do not assume that local CSV storage provides database-level access control.
- Do not upload private data, credentials, or confidential institutional records to public issue trackers.

## 3. Reporting a Vulnerability

If you discover a potential security vulnerability, report it privately to the project maintainers.

**Preferred reporting method:** Contact the repository owner or maintainers through a private communication channel associated with the project's GitHub repository.

Do not disclose an unpatched vulnerability through a public GitHub issue, pull request, or discussion.

### 3.1 Information to Include

A vulnerability report should include:

- A clear description of the suspected vulnerability.
- The affected file, module, route, or component.
- Steps required to reproduce the issue.
- The potential impact.
- Relevant logs, screenshots, or proof-of-concept information, where safe.
- Any suggested mitigation, if known.

Please avoid including real student information, passwords, access tokens, or other sensitive data in the report.

## 4. Responsible Disclosure

We request that security researchers and contributors:

1. Report vulnerabilities privately.
2. Allow maintainers reasonable time to investigate.
3. Avoid accessing, modifying, or deleting data that does not belong to them.
4. Avoid disrupting the availability of the application.
5. Avoid publicly sharing vulnerability details before maintainers have had an opportunity to assess the issue.

The project maintainers will review reports on a best-effort basis. A specific response or remediation timeline is not guaranteed.

## 5. Security Considerations for Contributors

Contributors should follow these practices when modifying the project:

### 5.1 Input Validation

- Validate user-provided values before processing them.
- Handle invalid roll numbers, subject codes, dates, and attendance entries.
- Avoid trusting values submitted through web forms or API requests.
- Use appropriate error handling.

### 5.2 File and Data Handling

- Do not commit private student or faculty records.
- Do not commit credentials, API keys, or environment-specific secrets.
- Preserve the expected CSV data structure.
- Review file operations carefully to prevent unintended data loss.
- Avoid exposing internal file paths or sensitive information in error messages.

### 5.3 Web Application Security

- Review changes to Flask routes and request handling.
- Avoid introducing unsafe handling of user-controlled content.
- Do not expose the local application publicly without appropriate access controls and security protections.
- Review dependencies and their versions before introducing new packages.

### 5.4 Dependency Management

Project dependencies are listed in `requirements.txt`.

Contributors should:

- Avoid unnecessary dependencies.
- Use trusted package sources.
- Review dependency changes before submitting them.
- Keep dependency specifications documented.

## 6. Data Protection

AttendanceAlert uses local CSV files to store application data, including student and attendance information.

Users and contributors are responsible for ensuring that any real-world data they introduce is handled with appropriate permission and care.

Sample or demonstration data should be used when sharing screenshots, logs, test cases, or issue reports publicly.

## 7. Policy Updates

This policy may be updated as the application's architecture, deployment model, and maintenance practices evolve.

For questions regarding this policy, contact the project maintainers through the repository's private communication channel.