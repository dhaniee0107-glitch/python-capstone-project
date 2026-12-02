"""End-to-end tests for unified CLI interaction, error recovery, and demo mode."""

import io
from datetime import date
from pathlib import Path

from productivity_tracker.cli import TaskPulseCLI, main
from productivity_tracker.manager import TaskManager
from productivity_tracker.storage import TaskStorage


def test_cli_interactive_valid_and_invalid_inputs(tmp_path: Path):
    data_file = tmp_path / "cli_tasks.json"
    manager = TaskManager(TaskStorage(data_file))

    # Simulate:
    # 99 (invalid menu) -> 1 (add invalid title then valid add) ->
    # 1 (add valid task) -> 5 (delete missing ID) -> 2 (display) -> 0 (save & exit)
    scripted_inputs = "\n".join(
        [
            "99",
            "1",
            "No",  # invalid title (< 3 chars) -> handled cleanly
            "1",
            "CLI Integration Task",
            "Verify interactive workflow",
            "Project",
            "High",
            "2026-12-05",
            "3.0",
            "cli;test",
            "5",
            "TSK-999",  # missing ID -> handled cleanly
            "2",
            "urgency",
            "0",
        ]
    ) + "\n"

    stdout = io.StringIO()
    cli = TaskPulseCLI(
        manager,
        charts_dir=tmp_path / "charts",
        report_file=tmp_path / "report.txt",
        csv_export_file=tmp_path / "export.csv",
        reference_date=date(2026, 12, 2),
        stdin=io.StringIO(scripted_inputs),
        stdout=stdout,
    )

    exit_code = cli.run_interactive()
    output = stdout.getvalue()

    assert exit_code == 0
    assert "Invalid menu choice '99'" in output
    assert "[Handled Error] Title must be at least 3 characters long." in output
    assert "[Success] Added TSK-001: 'CLI Integration Task'" in output
    assert "[Handled Error] Task 'TSK-999' was not found." in output
    assert "All changes saved" in output
    assert len(TaskStorage(data_file).load_tasks()) == 1


def test_cli_demo_flag(tmp_path: Path):
    data_file = tmp_path / "demo_tasks.json"
    rc = main(["--data-file", str(data_file), "--reference-date", "2026-12-02", "--demo"])
    assert rc == 0
    tasks = TaskStorage(data_file).load_tasks()
    assert len(tasks) == 25
