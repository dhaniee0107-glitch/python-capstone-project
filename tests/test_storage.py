"""Tests for JSON and CSV persistence, atomic backups, and error recovery."""

from pathlib import Path

import pytest

from productivity_tracker.exceptions import StorageError
from productivity_tracker.models import Task
from productivity_tracker.storage import TaskStorage


def _sample_tasks() -> list[Task]:
    return [
        Task(
            task_id="TSK-001",
            title="Design database schema",
            category="Project",
            priority="High",
            status="Completed",
            created_at="2026-11-20",
            due_date="2026-11-22",
            completed_at="2026-11-22",
            estimated_hours=3.0,
            actual_hours=2.5,
            tags=["db", "design"],
        ),
        Task(
            task_id="TSK-002",
            title="Study statistics notes",
            category="Study",
            priority="Medium",
            status="Pending",
            created_at="2026-11-25",
            due_date="2026-12-05",
            estimated_hours=2.0,
            tags=["exam"],
        ),
    ]


def test_json_save_load_and_backup(tmp_path: Path):
    json_file = tmp_path / "tasks.json"
    storage = TaskStorage(json_file)

    assert storage.load_tasks() == []

    tasks = _sample_tasks()
    storage.save_tasks(tasks)
    loaded = storage.load_tasks()
    assert len(loaded) == 2
    assert loaded[0].task_id == "TSK-001"
    assert loaded[1].tags == ["exam"]

    # Second save creates a .bak file
    storage.save_tasks(tasks[:1])
    assert json_file.with_suffix(".json.bak").exists()
    assert len(storage.load_tasks()) == 1


def test_corrupted_json_raises_storage_error(tmp_path: Path):
    bad_file = tmp_path / "corrupt.json"
    bad_file.write_text("{ invalid json !!!", encoding="utf-8")
    storage = TaskStorage(bad_file)

    with pytest.raises(StorageError, match="Corrupted JSON"):
        storage.load_tasks()


def test_duplicate_id_in_json_raises_storage_error(tmp_path: Path):
    dup_file = tmp_path / "dup.json"
    dup_file.write_text(
        '{"tasks": ['
        '{"task_id": "TSK-001", "title": "One task", "category": "Work", "priority": "Low", "due_date": "2026-12-05", "created_at": "2026-12-01", "estimated_hours": 1.0},'
        '{"task_id": "TSK-001", "title": "Dup task", "category": "Work", "priority": "Low", "due_date": "2026-12-05", "created_at": "2026-12-01", "estimated_hours": 1.0}'
        "]}",
        encoding="utf-8",
    )
    with pytest.raises(StorageError, match="Duplicate task_id"):
        TaskStorage(dup_file).load_tasks()


def test_csv_export_and_import_roundtrip(tmp_path: Path):
    csv_file = tmp_path / "export.csv"
    tasks = _sample_tasks()
    TaskStorage.export_csv(tasks, csv_file)

    imported = TaskStorage.import_csv(csv_file)
    assert len(imported) == 2
    assert imported[0].to_dict() == tasks[0].to_dict()
    assert imported[1].to_dict() == tasks[1].to_dict()


def test_csv_missing_or_invalid_headers(tmp_path: Path):
    with pytest.raises(StorageError, match="does not exist"):
        TaskStorage.import_csv(tmp_path / "missing.csv")

    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    with pytest.raises(StorageError, match="missing required columns"):
        TaskStorage.import_csv(bad_csv)
