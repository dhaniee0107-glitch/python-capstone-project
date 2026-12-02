"""Core TaskManager service providing CRUD, search, sorting, and persistence."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Iterable

from .exceptions import DuplicateTaskError, TaskNotFoundError, ValidationError
from .models import ACTIVE_STATUSES, Task, parse_iso_date
from .storage import TaskStorage


class TaskManager:
    """Manages an in-memory collection of tasks backed by TaskStorage."""

    def __init__(self, storage: TaskStorage, auto_save: bool = True) -> None:
        self.storage = storage
        self.auto_save = auto_save
        self._tasks: dict[str, Task] = {}
        self.reload()

    def reload(self) -> list[Task]:
        """Load tasks from persistent storage into memory."""
        loaded = self.storage.load_tasks()
        self._tasks = {task.task_id: task for task in loaded}
        return self.list_tasks()

    def save(self) -> Path:
        """Persist current tasks to storage."""
        return self.storage.save_tasks(self._tasks.values())

    def _maybe_save(self) -> None:
        if self.auto_save:
            self.save()

    def next_task_id(self) -> str:
        """Generate the next sequential TSK-XXX identifier."""
        max_num = 0
        for tid in self._tasks:
            try:
                num = int(tid.split("-")[1])
                if num > max_num:
                    max_num = num
            except (IndexError, ValueError):
                continue
        return f"TSK-{max_num + 1:03d}"

    def add_task(
        self,
        title: str,
        category: str,
        priority: str,
        due_date: str,
        estimated_hours: float | int | str,
        description: str = "",
        status: str = "Pending",
        created_at: str | None = None,
        completed_at: str | None = None,
        actual_hours: float | int | str = 0.0,
        tags: list[str] | str | None = None,
        task_id: str | None = None,
    ) -> Task:
        """Create, validate, store, and return a new Task."""
        resolved_id = (task_id or self.next_task_id()).strip().upper()
        if resolved_id in self._tasks:
            raise DuplicateTaskError(f"Task '{resolved_id}' already exists.")

        task = Task(
            task_id=resolved_id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=status,
            created_at=created_at or date.today().isoformat(),
            due_date=due_date,
            completed_at=completed_at,
            estimated_hours=estimated_hours,  # type: ignore[arg-type]
            actual_hours=actual_hours,  # type: ignore[arg-type]
            tags=tags if tags is not None else [],  # type: ignore[arg-type]
        )
        self._tasks[task.task_id] = task
        self._maybe_save()
        return task

    def get_task(self, task_id: str) -> Task:
        """Retrieve a task by ID or raise TaskNotFoundError."""
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValidationError("Task ID cannot be empty.")
        key = task_id.strip().upper()
        if key not in self._tasks:
            raise TaskNotFoundError(f"Task '{key}' was not found.")
        return self._tasks[key]

    def update_task(
        self,
        task_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        category: str | None = None,
        priority: str | None = None,
        status: str | None = None,
        due_date: str | None = None,
        completed_at: str | None = None,
        estimated_hours: float | int | str | None = None,
        actual_hours: float | int | str | None = None,
        tags: list[str] | str | None = None,
    ) -> Task:
        """Update fields of an existing task with full validation."""
        existing = self.get_task(task_id)
        data = existing.to_dict()

        updates = {
            "title": title,
            "description": description,
            "category": category,
            "priority": priority,
            "status": status,
            "due_date": due_date,
            "estimated_hours": estimated_hours,
            "actual_hours": actual_hours,
            "tags": tags,
        }
        for field_name, val in updates.items():
            if val is not None:
                data[field_name] = val

        if completed_at is not None:
            data["completed_at"] = completed_at
        elif status is not None and status.strip().lower() == "completed" and existing.completed_at is None:
            data["completed_at"] = date.today().isoformat()

        updated = Task.from_dict(data)
        self._tasks[updated.task_id] = updated
        self._maybe_save()
        return updated

    def complete_task(
        self,
        task_id: str,
        actual_hours: float | int | str | None = None,
        completed_at: str | None = None,
    ) -> Task:
        """Mark a task as Completed and optionally record actual hours."""
        return self.update_task(
            task_id,
            status="Completed",
            actual_hours=actual_hours,
            completed_at=completed_at or date.today().isoformat(),
        )

    def delete_task(self, task_id: str) -> Task:
        """Delete a task by ID and return the removed Task."""
        task = self.get_task(task_id)
        del self._tasks[task.task_id]
        self._maybe_save()
        return task

    def list_tasks(
        self,
        sort_by: str = "urgency",
        reference_date: date | None = None,
    ) -> list[Task]:
        """Return all tasks sorted by 'urgency', 'due_date', 'id', or 'status'."""
        tasks = list(self._tasks.values())
        ref = reference_date or date.today()
        key_funcs = {
            "urgency": lambda t: (-t.urgency_score(ref), t.due_date, t.task_id),
            "due_date": lambda t: (t.due_date, -t.urgency_score(ref), t.task_id),
            "id": lambda t: t.task_id,
            "status": lambda t: (t.status not in ACTIVE_STATUSES, t.status, t.due_date, t.task_id),
        }
        if sort_by not in key_funcs:
            raise ValidationError(
                f"Invalid sort_by '{sort_by}'. Choose from: {', '.join(key_funcs)}."
            )
        return sorted(tasks, key=key_funcs[sort_by])

    def search_tasks(
        self,
        *,
        keyword: str | None = None,
        category: str | None = None,
        priority: str | None = None,
        status: str | None = None,
        due_before: str | None = None,
        due_after: str | None = None,
        overdue_only: bool = False,
        reference_date: date | None = None,
    ) -> list[Task]:
        """Filter tasks across multiple optional criteria."""
        ref = reference_date or date.today()
        before_dt = parse_iso_date(due_before, "due_before") if due_before else None
        after_dt = parse_iso_date(due_after, "due_after") if due_after else None

        kw = keyword.strip().lower() if keyword else None
        cat = category.strip().lower() if category else None
        prio = priority.strip().lower() if priority else None
        stat = status.strip().lower().replace("_", " ") if status else None

        results: list[Task] = []
        for task in self.list_tasks(sort_by="urgency", reference_date=ref):
            if kw:
                haystack = " ".join(
                    [task.task_id, task.title, task.description, " ".join(task.tags)]
                ).lower()
                if kw not in haystack:
                    continue
            if cat and task.category.lower() != cat:
                continue
            if prio and task.priority.lower() != prio:
                continue
            if stat and task.status.lower() != stat:
                continue
            task_due = parse_iso_date(task.due_date, "due_date")
            if before_dt and task_due > before_dt:
                continue
            if after_dt and task_due < after_dt:
                continue
            if overdue_only and not task.is_overdue(ref):
                continue
            results.append(task)
        return results

    def replace_all(self, tasks: Iterable[Task]) -> int:
        """Replace all tasks in memory and persist them."""
        new_map: dict[str, Task] = {}
        for task in tasks:
            if task.task_id in new_map:
                raise DuplicateTaskError(f"Duplicate task_id '{task.task_id}'.")
            new_map[task.task_id] = task
        self._tasks = new_map
        self._maybe_save()
        return len(self._tasks)

    def export_csv(self, csv_path: str | Path) -> Path:
        """Export current tasks to CSV."""
        return TaskStorage.export_csv(self.list_tasks(sort_by="id"), csv_path)

    def import_csv(self, csv_path: str | Path, replace: bool = True) -> int:
        """Import tasks from CSV, replacing or merging with current tasks."""
        imported = TaskStorage.import_csv(csv_path)
        if replace:
            return self.replace_all(imported)
        added = 0
        for task in imported:
            if task.task_id in self._tasks:
                raise DuplicateTaskError(
                    f"Cannot merge CSV: task_id '{task.task_id}' already exists."
                )
            self._tasks[task.task_id] = task
            added += 1
        self._maybe_save()
        return added
