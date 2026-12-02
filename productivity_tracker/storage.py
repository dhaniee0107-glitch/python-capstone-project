"""Persistent JSON and CSV storage engine with atomic writes and validation."""

from __future__ import annotations

import csv
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .exceptions import StorageError, ValidationError
from .models import Task

SCHEMA_VERSION = "1.0"

CSV_COLUMNS: tuple[str, ...] = (
    "task_id",
    "title",
    "description",
    "category",
    "priority",
    "status",
    "created_at",
    "due_date",
    "completed_at",
    "estimated_hours",
    "actual_hours",
    "tags",
)


class TaskStorage:
    """Handles reading and writing Task objects to JSON and CSV files."""

    def __init__(self, json_path: str | Path) -> None:
        self.json_path = Path(json_path)

    def load_tasks(self) -> list[Task]:
        """Load tasks from the primary JSON store, returning an empty list if absent."""
        if not self.json_path.exists():
            return []
        try:
            raw_text = self.json_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(
                f"Failed to read task file '{self.json_path}': {exc}"
            ) from exc

        if not raw_text.strip():
            return []

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"Corrupted JSON in '{self.json_path}' at line {exc.lineno}: {exc.msg}"
            ) from exc

        if isinstance(payload, dict):
            records = payload.get("tasks")
            if not isinstance(records, list):
                raise StorageError(
                    f"Invalid JSON structure in '{self.json_path}': 'tasks' must be a list."
                )
        elif isinstance(payload, list):
            records = payload
        else:
            raise StorageError(
                f"Invalid JSON root type in '{self.json_path}': expected object or list."
            )

        tasks: list[Task] = []
        seen_ids: set[str] = set()
        for idx, item in enumerate(records, start=1):
            try:
                task = Task.from_dict(item)
            except ValidationError as exc:
                raise StorageError(
                    f"Invalid task record #{idx} in '{self.json_path}': {exc}"
                ) from exc
            if task.task_id in seen_ids:
                raise StorageError(
                    f"Duplicate task_id '{task.task_id}' found in '{self.json_path}'."
                )
            seen_ids.add(task.task_id)
            tasks.append(task)
        return tasks

    def save_tasks(self, tasks: Iterable[Task]) -> Path:
        """Persist tasks atomically to JSON with a backup of any existing file."""
        task_list = [task.to_dict() for task in tasks]
        payload = {
            "schema_version": SCHEMA_VERSION,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "task_count": len(task_list),
            "tasks": task_list,
        }

        try:
            self.json_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.json_path.with_suffix(".json.tmp")
            tmp_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            if self.json_path.exists():
                backup_path = self.json_path.with_suffix(".json.bak")
                shutil.copy2(self.json_path, backup_path)
            os.replace(tmp_path, self.json_path)
        except OSError as exc:
            raise StorageError(
                f"Failed to save tasks to '{self.json_path}': {exc}"
            ) from exc
        return self.json_path

    @staticmethod
    def export_csv(tasks: Iterable[Task], csv_path: str | Path) -> Path:
        """Export tasks to a UTF-8 CSV file."""
        target = Path(csv_path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
                writer.writeheader()
                for task in tasks:
                    row = task.to_dict()
                    row["completed_at"] = row["completed_at"] or ""
                    row["tags"] = ";".join(row["tags"])
                    writer.writerow(row)
        except OSError as exc:
            raise StorageError(f"Failed to export CSV '{target}': {exc}") from exc
        return target

    @staticmethod
    def import_csv(csv_path: str | Path) -> list[Task]:
        """Import and validate tasks from a CSV file."""
        source = Path(csv_path)
        if not source.exists():
            raise StorageError(f"CSV file '{source}' does not exist.")
        try:
            with source.open("r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                if reader.fieldnames is None:
                    raise StorageError(f"CSV file '{source}' is empty or missing headers.")
                missing_cols = [c for c in ("task_id", "title", "category", "priority", "due_date", "estimated_hours") if c not in reader.fieldnames]
                if missing_cols:
                    raise StorageError(
                        f"CSV file '{source}' missing required columns: {', '.join(missing_cols)}."
                    )
                tasks: list[Task] = []
                for idx, row in enumerate(reader, start=2):
                    try:
                        task_data = {
                            "task_id": row["task_id"],
                            "title": row["title"],
                            "description": row.get("description", ""),
                            "category": row["category"],
                            "priority": row["priority"],
                            "status": row.get("status") or "Pending",
                            "created_at": row.get("created_at") or None,
                            "due_date": row["due_date"],
                            "completed_at": row.get("completed_at") or None,
                            "estimated_hours": row["estimated_hours"],
                            "actual_hours": row.get("actual_hours") or 0.0,
                            "tags": row.get("tags", ""),
                        }
                        tasks.append(Task.from_dict(task_data))
                    except ValidationError as exc:
                        raise StorageError(
                            f"Invalid record on CSV line {idx} in '{source}': {exc}"
                        ) from exc
                return tasks
        except OSError as exc:
            raise StorageError(f"Failed to read CSV '{source}': {exc}") from exc
