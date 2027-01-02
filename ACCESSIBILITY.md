# Accessibility Statement

## AttendanceAlert Project

The AttendanceAlert project aims to make its attendance-management functionality understandable and usable through its command-line interface and web dashboard.

This document describes the accessibility considerations relevant to the project, the practices contributors should follow, known limitations, and the process for reporting accessibility problems.

## 1. Scope

AttendanceAlert includes two primary interfaces:

1. **Command-Line Interface:** A text-based interface for interacting with attendance-management functionality.
2. **Web Dashboard:** A Flask-powered interface built with HTML, CSS, JavaScript, and Jinja2 templates.

This statement primarily concerns the web dashboard and the accessibility of its interactive components.

## 2. Accessibility Objectives

The project aims to improve usability for people with different needs and interaction preferences.

The following areas are considered important:

- Clear and understandable text.
- Meaningful page structure.
- Keyboard-accessible controls.
- Properly associated form labels.
- Understandable validation and error messages.
- Readable tables and attendance information.
- Sufficient visual contrast.
- Accessible presentation of charts and analytics.
- Responsive layouts across different screen sizes.

These are development objectives, not a declaration of verified compliance.

## 3. Existing Interface Considerations

The web application uses HTML templates and includes elements such as forms, tables, buttons, navigation components, and dialog-style interfaces.

Contributors should preserve and improve accessibility when modifying these components.

### 3.1 Semantic HTML

Use appropriate HTML elements for their intended purposes.

For example:

- Use headings to organize page content.
- Use buttons for actions.
- Use links for navigation.
- Use labels for form controls.
- Use table headers for tabular information.

### 3.2 Keyboard Navigation

Interactive elements should be usable through a keyboard wherever practical.

Contributors should consider:

- Logical keyboard navigation order.
- Visible focus indicators.
- Keyboard operation of forms and controls.
- Avoiding keyboard traps.
- Appropriate focus handling when dialogs or drawers open and close.

### 3.3 Forms and Validation

Forms used for student management, subject management, and attendance marking should provide clear instructions.

Contributors should aim to:

- Associate labels with their controls.
- Identify required fields.
- Provide understandable validation messages.
- Avoid relying only on color to indicate errors.
- Ensure that error messages are perceivable.

### 3.4 Tables and Attendance Information

Attendance information is presented through tables and other data-oriented components.

Contributors should:

- Use meaningful table headers.
- Keep column labels understandable.
- Preserve a logical reading order.
- Avoid relying exclusively on color to communicate shortage status.
- Ensure that important information is available as text.

### 3.5 Charts and Visualizations

Attendance charts are generated using Matplotlib.

Where charts communicate important information, contributors should consider providing equivalent textual information, such as:

- A descriptive chart title.
- Clear axis labels.
- A summary of the information represented.
- A table or text-based alternative where practical.

### 3.6 Color and Contrast

The web dashboard uses a dark visual theme.

Contributors should consider:

- Readable foreground and background combinations.
- Sufficient contrast for text and controls.
- Visible focus states.
- Clear distinctions between statuses.
- Avoiding color as the only means of conveying information.

## 4. Known Limitations

The project has not been independently audited for accessibility.

At the time of writing, the project does not claim:

- WCAG 2.1 or WCAG 2.2 conformance.
- Formal accessibility certification.
- Complete screen-reader compatibility.
- Complete keyboard accessibility across every interactive component.
- Compatibility with every assistive technology or browser combination.

Some interactive elements may require further accessibility testing and improvement.

## 5. Reporting Accessibility Issues

If you encounter an accessibility barrier, please report it through the repository's GitHub Issues section.

A useful report should include:

- The page or component affected.
- A description of the accessibility problem.
- The interaction method used, such as keyboard, mouse, or screen reader.
- Browser and operating system information.
- Steps to reproduce the issue.
- Screenshots or recordings, where appropriate and safe.

Please avoid including personal or sensitive information in public reports.

## 6. Contribution Guidelines

Accessibility improvements are welcome.

Contributors making interface changes should consider accessibility during implementation rather than treating it only as a final review step.

Useful improvements include:

- Adding or correcting accessible labels.
- Improving keyboard interaction.
- Correcting heading structure.
- Improving form feedback.
- Providing text alternatives for charts.
- Improving color contrast.
- Improving focus visibility.
- Testing interactive components with assistive technologies.

Refer to [`CONTRIBUTING.md`](CONTRIBUTING.md) for the contribution process.

## 7. Continuous Improvement

Accessibility is an ongoing consideration.

The project may update this statement as accessibility testing is performed and improvements are introduced.

---

The AttendanceAlert project welcomes feedback that helps make the application more accessible and usable.