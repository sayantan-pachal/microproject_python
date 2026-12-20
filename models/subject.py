"""Subject domain model."""

from __future__ import annotations

from .person import Faculty


class Subject:
    """An academic subject taught by a faculty member."""

    def __init__(self, code: str, name: str, faculty: Faculty | None = None) -> None:
        self.code = code.strip().upper()
        self.name = name.strip()
        self.faculty = faculty

    def display_info(self) -> str:
        lines = [
            f"Code: {self.code}",
            f"Name: {self.name}",
            f"Faculty: {self.faculty.name if self.faculty else 'Unassigned'}",
        ]
        if self.faculty and self.faculty.department:
            lines.append(f"Department: {self.faculty.department}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return f"{self.code}: {self.name}"

    def __repr__(self) -> str:
        return f"Subject(code={self.code!r}, name={self.name!r}, faculty={self.faculty!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Subject):
            return NotImplemented
        return self.code == other.code and self.name == other.name

    def __hash__(self) -> int:
        return hash(self.code)
