"""Tests for Task domain validation, boundary conditions, and urgency scoring."""

from datetime import date

import pytest

from productivity_tracker.exceptions import ValidationError
from productivity_tracker.models import (
    MAX_ESTIMATED_HOURS,
    MAX_TITLE_LENGTH,
    MIN_ESTIMATED_HOURS,
    MIN_TITLE_LENGTH,
    Task,
)


def make_task(**overrides) -> Task:
    defaults = {
        "task_id": "TSK-001",
        "title": "Write unit tests",
        "category": "Project",
        "priority": "High",
        "status": "Pending",
        "created_at": "2026-12-01",
        "due_date": "2026-12-05",
        "estimated_hours": 2.0,
    }
    defaults.update(overrides)
    return Task(**defaults)


def test_valid_task_normalization():
    task = make_task(
        task_id="tsk-007",
        title="  Clean   spaces in   title ",
        category="work",
        priority="critical",
        status="in_progress",
        tags="Python; Capstone, CLI ",
    )
    assert task.task_id == "TSK-007"
    assert task.title == "Clean spaces in title"
    assert task.category == "Work"
    assert task.priority == "Critical"
    assert task.status == "In Progress"
    assert task.tags == ["python", "capstone", "cli"]


@pytest.mark.parametrize("length", [MIN_TITLE_LENGTH, MAX_TITLE_LENGTH])
def test_title_boundary_valid(length: int):
    task = make_task(title="A" * length)
    assert len(task.title) == length


@pytest.mark.parametrize("bad_title", ["", "  ", "AB", "A" * (MAX_TITLE_LENGTH + 1)])
def test_title_boundary_invalid(bad_title: str):
    with pytest.raises(ValidationError):
        make_task(title=bad_title)


@pytest.mark.parametrize("hours", [MIN_ESTIMATED_HOURS, MAX_ESTIMATED_HOURS])
def test_estimated_hours_boundary_valid(hours: float):
    task = make_task(estimated_hours=hours)
    assert task.estimated_hours == hours


@pytest.mark.parametrize(
    "bad_hours",
    [0.0, 0.24, -1.5, MAX_ESTIMATED_HOURS + 0.01, "not-a-number", True, float("nan")],
)
def test_estimated_hours_invalid(bad_hours):
    with pytest.raises(ValidationError):
        make_task(estimated_hours=bad_hours)


@pytest.mark.parametrize("bad_actual", [-0.01, 500.01, "abc"])
def test_actual_hours_invalid(bad_actual):
    with pytest.raises(ValidationError):
        make_task(actual_hours=bad_actual)


def test_invalid_category_priority_status():
    with pytest.raises(ValidationError, match="Invalid category"):
        make_task(category="Gaming")
    with pytest.raises(ValidationError, match="Invalid priority"):
        make_task(priority="Urgent")
    with pytest.raises(ValidationError, match="Invalid status"):
        make_task(status="Archived")


def test_date_validation_and_leap_year_boundary():
    # Valid leap year date
    t = make_task(created_at="2024-02-28", due_date="2024-02-29")
    assert t.due_date == "2024-02-29"

    # Invalid non-leap year Feb 29 and malformed dates
    for bad_date in ("2025-02-29", "2026-13-01", "12-02-2026", "2026/12/02"):
        with pytest.raises(ValidationError):
            make_task(due_date=bad_date)

    # Due date before created_at
    with pytest.raises(ValidationError, match="cannot be earlier"):
        make_task(created_at="2026-12-05", due_date="2026-12-04")


def test_urgency_scoring_rules():
    ref = date(2026, 12, 2)

    overdue = make_task(priority="High", created_at="2026-11-20", due_date="2026-11-30")
    assert overdue.is_overdue(ref) is True
    assert overdue.urgency_score(ref) == 75 + 30 + 4  # 2 days overdue -> 109

    due_today = make_task(priority="High", created_at="2026-12-01", due_date="2026-12-02")
    assert due_today.is_overdue(ref) is False
    assert due_today.urgency_score(ref) == 75 + 25  # 100

    due_soon = make_task(priority="Medium", created_at="2026-12-01", due_date="2026-12-04")
    assert due_soon.urgency_score(ref) == 50 + 15  # 65

    completed = make_task(status="Completed", completed_at="2026-12-02")
    assert completed.urgency_score(ref) == 0
    assert completed.is_overdue(ref) is False
