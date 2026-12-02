"""Domain models, validation helpers, and priority scoring rules."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from .exceptions import ValidationError

CATEGORIES: tuple[str, ...] = (
    "Work",
    "Study",
    "Project",
    "Health",
    "Finance",
    "Personal",
)

PRIORITIES: tuple[str, ...] = ("Low", "Medium", "High", "Critical")

STATUSES: tuple[str, ...] = ("Pending", "In Progress", "Completed", "Cancelled")

ACTIVE_STATUSES: tuple[str, ...] = ("Pending", "In Progress")

PRIORITY_WEIGHTS: dict[str, int] = {
    "Critical": 100,
    "High": 75,
    "Medium": 50,
    "Low": 25,
}

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 500
MIN_ESTIMATED_HOURS = 0.25
MAX_ESTIMATED_HOURS = 200.0
MIN_ACTUAL_HOURS = 0.0
MAX_ACTUAL_HOURS = 500.0
MAX_TAGS = 10

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TASK_ID_RE = re.compile(r"^TSK-\d{3,}$")


def _normalize_choice(value: str, allowed: tuple[str, ...], field_name: str) -> str:
    """Validate and normalize a case-insensitive enum choice."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"{field_name} is required. Allowed values: {', '.join(allowed)}."
        )
    cleaned = value.strip().replace("_", " ").lower()
    lookup = {item.lower(): item for item in allowed}
    if cleaned not in lookup:
        raise ValidationError(
            f"Invalid {field_name} '{value}'. Allowed values: {', '.join(allowed)}."
        )
    return lookup[cleaned]


def parse_iso_date(value: str | date, field_name: str = "date") -> date:
    """Parse an ISO YYYY-MM-DD string or date object into a datetime.date."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a YYYY-MM-DD string.")
    text = value.strip()
    if not _ISO_DATE_RE.match(text):
        raise ValidationError(
            f"Invalid {field_name} '{value}'. Expected format YYYY-MM-DD."
        )
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(
            f"Invalid calendar {field_name} '{value}': {exc}."
        ) from exc


def validate_title(title: str) -> str:
    """Validate task title length and non-empty content."""
    if not isinstance(title, str):
        raise ValidationError("Title must be a string.")
    cleaned = " ".join(title.strip().split())
    if len(cleaned) < MIN_TITLE_LENGTH:
        raise ValidationError(
            f"Title must be at least {MIN_TITLE_LENGTH} characters long."
        )
    if len(cleaned) > MAX_TITLE_LENGTH:
        raise ValidationError(
            f"Title cannot exceed {MAX_TITLE_LENGTH} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_description(description: str | None) -> str:
    """Validate optional task description."""
    if description is None:
        return ""
    if not isinstance(description, str):
        raise ValidationError("Description must be a string.")
    cleaned = description.strip()
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description cannot exceed {MAX_DESCRIPTION_LENGTH} characters."
        )
    return cleaned


def validate_hours(
    value: float | int | str,
    field_name: str,
    minimum: float,
    maximum: float,
) -> float:
    """Validate numeric effort hours within inclusive bounds."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a number, not boolean.")
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc
    if num != num:  # NaN check
        raise ValidationError(f"{field_name} cannot be NaN.")
    if num < minimum or num > maximum:
        raise ValidationError(
            f"{field_name} must be between {minimum} and {maximum} (got {num})."
        )
    return round(num, 2)


def validate_tags(tags: list[str] | str | None) -> list[str]:
    """Normalize and validate optional task tags."""
    if tags is None:
        return []
    if isinstance(tags, str):
        raw_items = [part.strip() for part in re.split(r"[;,]", tags) if part.strip()]
    elif isinstance(tags, list):
        raw_items = []
        for item in tags:
            if not isinstance(item, str):
                raise ValidationError("Each tag must be a string.")
            stripped = item.strip()
            if stripped:
                raw_items.append(stripped)
    else:
        raise ValidationError("Tags must be a list of strings or semicolon-separated text.")

    deduped: list[str] = []
    seen: set[str] = set()
    for tag in raw_items:
        norm = tag.lower().replace(" ", "-")
        if len(norm) > 30:
            raise ValidationError(f"Tag '{tag}' exceeds 30 characters.")
        if norm not in seen:
            seen.add(norm)
            deduped.append(norm)
    if len(deduped) > MAX_TAGS:
        raise ValidationError(f"A task can have at most {MAX_TAGS} tags.")
    return deduped


@dataclass
class Task:
    """Represents a single productivity task with validation and scoring rules."""

    task_id: str
    title: str
    category: str
    priority: str
    due_date: str
    estimated_hours: float
    description: str = ""
    status: str = "Pending"
    created_at: str = field(default_factory=lambda: date.today().isoformat())
    completed_at: str | None = None
    actual_hours: float = 0.0
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str):
            raise ValidationError(
                f"Invalid task_id '{self.task_id}'. Expected format like TSK-001."
            )
        normalized_id = self.task_id.strip().upper()
        if not _TASK_ID_RE.match(normalized_id):
            raise ValidationError(
                f"Invalid task_id '{self.task_id}'. Expected format like TSK-001."
            )
        self.task_id = normalized_id
        self.title = validate_title(self.title)
        self.description = validate_description(self.description)
        self.category = _normalize_choice(self.category, CATEGORIES, "category")
        self.priority = _normalize_choice(self.priority, PRIORITIES, "priority")
        self.status = _normalize_choice(self.status, STATUSES, "status")

        created_dt = parse_iso_date(self.created_at, "created_at")
        due_dt = parse_iso_date(self.due_date, "due_date")
        if due_dt < created_dt:
            raise ValidationError(
                f"due_date ({due_dt.isoformat()}) cannot be earlier than "
                f"created_at ({created_dt.isoformat()})."
            )
        self.created_at = created_dt.isoformat()
        self.due_date = due_dt.isoformat()

        if self.status == "Completed":
            if self.completed_at is None or str(self.completed_at).strip() == "":
                self.completed_at = date.today().isoformat()
            completed_dt = parse_iso_date(self.completed_at, "completed_at")
            if completed_dt < created_dt:
                raise ValidationError(
                    f"completed_at ({completed_dt.isoformat()}) cannot be earlier "
                    f"than created_at ({created_dt.isoformat()})."
                )
            self.completed_at = completed_dt.isoformat()
        else:
            if self.completed_at not in (None, ""):
                # Non-completed tasks should not hold a completion date.
                self.completed_at = None
            else:
                self.completed_at = None

        self.estimated_hours = validate_hours(
            self.estimated_hours,
            "estimated_hours",
            MIN_ESTIMATED_HOURS,
            MAX_ESTIMATED_HOURS,
        )
        self.actual_hours = validate_hours(
            self.actual_hours,
            "actual_hours",
            MIN_ACTUAL_HOURS,
            MAX_ACTUAL_HOURS,
        )
        self.tags = validate_tags(self.tags)

    def is_overdue(self, reference_date: date | None = None) -> bool:
        """Return True if the task is active and past its due date."""
        if self.status not in ACTIVE_STATUSES:
            return False
        ref = reference_date or date.today()
        return parse_iso_date(self.due_date, "due_date") < ref

    def days_until_due(self, reference_date: date | None = None) -> int:
        """Return signed days remaining until due_date (negative if overdue)."""
        ref = reference_date or date.today()
        return (parse_iso_date(self.due_date, "due_date") - ref).days

    def urgency_score(self, reference_date: date | None = None) -> int:
        """Compute dynamic urgency score based on priority weight and deadline proximity."""
        if self.status not in ACTIVE_STATUSES:
            return 0
        score = PRIORITY_WEIGHTS[self.priority]
        days_left = self.days_until_due(reference_date)
        if days_left < 0:
            score += 30 + min(abs(days_left) * 2, 20)
        elif days_left == 0:
            score += 25
        elif days_left <= 2:
            score += 15
        elif days_left <= 7:
            score += 5
        return score

    def to_dict(self) -> dict[str, Any]:
        """Serialize task into a JSON-compatible dictionary."""
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at,
            "due_date": self.due_date,
            "completed_at": self.completed_at,
            "estimated_hours": self.estimated_hours,
            "actual_hours": self.actual_hours,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Construct and validate a Task from a dictionary."""
        if not isinstance(data, dict):
            raise ValidationError("Task record must be a dictionary.")
        required = ("task_id", "title", "category", "priority", "due_date", "estimated_hours")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValidationError(
                f"Task record is missing required field(s): {', '.join(missing)}."
            )
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            description=data.get("description", ""),
            category=data["category"],
            priority=data["priority"],
            status=data.get("status", "Pending"),
            created_at=data.get("created_at") or date.today().isoformat(),
            due_date=data["due_date"],
            completed_at=data.get("completed_at"),
            estimated_hours=data["estimated_hours"],
            actual_hours=data.get("actual_hours", 0.0),
            tags=data.get("tags", []),
        )
