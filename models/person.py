"""Person base class with Student and Faculty specialisations."""

from __future__ import annotations


class Person:
    """Base class for people in the attendance system."""

    def __init__(self, name: str, email: str | None = None, identifier: str | None = None) -> None:
        self.name = name.strip()
        self.email = (email or "").strip() or None
        self.identifier = (identifier or "").strip() or None

    @property
    def role(self) -> str:
        """Human-readable role of the person."""
        return "Person"

    def display_info(self) -> str:
        """Multi-line summary of the person's details."""
        lines = [f"Name: {self.name}", f"Role: {self.role}"]
        if self.email:
            lines.append(f"Email: {self.email}")
        if self.identifier:
            lines.append(f"ID: {self.identifier}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, email={self.email!r}, identifier={self.identifier!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Person):
            return NotImplemented
        return (
            self.name == other.name
            and self.email == other.email
            and self.identifier == other.identifier
        )


class Student(Person):
    """A student with a unique roll number and section."""

    def __init__(
        self,
        roll_no: str,
        name: str,
        section: str,
        email: str | None = None,
        identifier: str | None = None,
    ) -> None:
        super().__init__(name=name, email=email, identifier=identifier)
        self.roll_no = roll_no.strip().upper()
        self.section = section.strip().upper()

    @property
    def role(self) -> str:
        return "Student"

    def display_info(self) -> str:
        lines = super().display_info().splitlines()
        lines.insert(1, f"Roll No: {self.roll_no}")
        lines.insert(2, f"Section: {self.section}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"Student(roll_no={self.roll_no!r}, name={self.name!r}, "
            f"section={self.section!r}, email={self.email!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Student):
            return NotImplemented
        return super().__eq__(other) and self.roll_no == other.roll_no and self.section == other.section

    def __hash__(self) -> int:
        return hash(self.roll_no)


class Faculty(Person):
    """A faculty member assigned to one or more subject codes."""

    def __init__(
        self,
        faculty_id: str,
        name: str,
        department: str | None = None,
        email: str | None = None,
        identifier: str | None = None,
        subject_codes: list[str] | tuple[str, ...] | None = None,
    ) -> None:
        super().__init__(name=name, email=email, identifier=identifier)
        self.faculty_id = faculty_id.strip().upper()
        self.department = (department or "").strip() or None
        self.subject_codes: tuple[str, ...] = tuple(
            code.strip().upper() for code in (subject_codes or [])
        )

    @property
    def role(self) -> str:
        return "Faculty"

    def display_info(self) -> str:
        lines = super().display_info().splitlines()
        lines.insert(1, f"Faculty ID: {self.faculty_id}")
        if self.department:
            lines.insert(2, f"Department: {self.department}")
        lines.append(f"Subjects: {', '.join(self.subject_codes) or 'None'}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"Faculty(faculty_id={self.faculty_id!r}, name={self.name!r}, "
            f"department={self.department!r}, subject_codes={self.subject_codes!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Faculty):
            return NotImplemented
        return (
            super().__eq__(other)
            and self.faculty_id == other.faculty_id
            and self.subject_codes == other.subject_codes
        )

    def __hash__(self) -> int:
        return hash(self.faculty_id)
