"""Tests for TaskManager CRUD, search, filtering, and exception handling."""

from datetime import date
from pathlib import Path

import pytest

from productivity_tracker.exceptions import (
    DuplicateTaskError,
    TaskNotFoundError,
    ValidationError,
)
from productivity_tracker.manager import TaskManager
from productivity_tracker.storage import TaskStorage


@pytest.fixture
def manager(tmp_path: Path) -> TaskManager:
    storage = TaskStorage(tmp_path / "tasks.json")
    mgr = TaskManager(storage)
    mgr.add_task(
        title="Prepare quarterly report",
        category="Work",
        priority="High",
        created_at="2026-11-25",
        due_date="2026-11-30",
        estimated_hours=4.0,
        tags=["report", "q4"],
    )
    mgr.add_task(
        title="Finish Python capstone code",
        category="Project",
        priority="Critical",
        created_at="2026-11-28",
        due_date="2026-12-03",
        estimated_hours=6.0,
        status="In Progress",
        tags=["python", "capstone"],
    )
    mgr.add_task(
        title="Read algorithms chapter",
        category="Study",
        priority="Low",
        created_at="2026-11-20",
        due_date="2026-11-24",
        status="Completed",
        completed_at="2026-11-23",
        estimated_hours=2.0,
        actual_hours=1.75,
    )
    return mgr


def test_add_duplicate_and_get_missing(manager: TaskManager):
    with pytest.raises(DuplicateTaskError):
        manager.add_task(
            task_id="TSK-001",
            title="Duplicate ID task",
            category="Work",
            priority="Low",
            due_date="2026-12-10",
            estimated_hours=1.0,
        )

    with pytest.raises(TaskNotFoundError):
        manager.get_task("TSK-999")


def test_update_and_complete_task(manager: TaskManager):
    updated = manager.complete_task(
        "TSK-002",
        actual_hours=5.5,
        completed_at="2026-12-02",
    )
    assert updated.status == "Completed"
    assert updated.actual_hours == 5.5
    assert updated.completed_at == "2026-12-02"

    # Re-opening clears completed_at
    reopened = manager.update_task("TSK-002", status="In Progress")
    assert reopened.status == "In Progress"
    assert reopened.completed_at is None


def test_delete_task(manager: TaskManager):
    removed = manager.delete_task("TSK-003")
    assert removed.task_id == "TSK-003"
    assert len(manager.list_tasks()) == 2
    with pytest.raises(TaskNotFoundError):
        manager.delete_task("TSK-003")


def test_search_and_sort(manager: TaskManager):
    ref = date(2026, 12, 2)

    overdue = manager.search_tasks(overdue_only=True, reference_date=ref)
    assert [t.task_id for t in overdue] == ["TSK-001"]

    by_keyword = manager.search_tasks(keyword="capstone", reference_date=ref)
    assert [t.task_id for t in by_keyword] == ["TSK-002"]

    by_category = manager.search_tasks(category="Study", status="Completed")
    assert [t.task_id for t in by_category] == ["TSK-003"]

    with pytest.raises(ValidationError, match="Invalid sort_by"):
        manager.list_tasks(sort_by="unknown")
