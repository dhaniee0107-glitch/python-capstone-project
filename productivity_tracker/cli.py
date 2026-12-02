"""Unified CLI interface for TaskPulse (interactive menu + command flags)."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Callable, TextIO

from .analytics import ProductivityAnalyzer
from .exceptions import ProductivityError, ValidationError
from .manager import TaskManager
from .models import (
    CATEGORIES,
    MAX_ESTIMATED_HOURS,
    MIN_ESTIMATED_HOURS,
    PRIORITIES,
    STATUSES,
    Task,
    parse_iso_date,
    validate_description,
    validate_hours,
    validate_tags,
    validate_title,
)
from .storage import TaskStorage
from .visualizer import ProductivityVisualizer

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_FILE = BASE_DIR / "data" / "tasks.json"
SAMPLE_DATA_FILE = BASE_DIR / "data" / "sample_tasks.json"
DEFAULT_CHARTS_DIR = BASE_DIR / "outputs" / "charts"
DEFAULT_REPORT_FILE = BASE_DIR / "outputs" / "reports" / "analytics_summary.txt"
DEFAULT_CSV_EXPORT = BASE_DIR / "data" / "tasks_export.csv"


def format_task_table(tasks: list[Task], reference_date: date | None = None) -> str:
    """Format a list of tasks into an aligned ASCII table."""
    if not tasks:
        return "No matching tasks found."

    ref = reference_date or date.today()
    header = (
        f"{'ID':<8} {'Title':<30} {'Category':<9} {'Priority':<8} "
        f"{'Status':<11} {'Due Date':<10} {'Urg':>4} {'Est/Act':>11} {'Flag':<7}"
    )
    sep = "-" * len(header)
    lines = [sep, header, sep]
    for task in tasks:
        title = task.title if len(task.title) <= 29 else task.title[:26] + "..."
        flag = "OVERDUE" if task.is_overdue(ref) else ""
        hours = f"{task.estimated_hours:.1f}/{task.actual_hours:.1f}h"
        lines.append(
            f"{task.task_id:<8} {title:<30} {task.category:<9} {task.priority:<8} "
            f"{task.status:<11} {task.due_date:<10} {task.urgency_score(ref):>4} "
            f"{hours:>11} {flag:<7}"
        )
    lines.append(sep)
    lines.append(f"Total displayed: {len(tasks)}")
    return "\n".join(lines)


class TaskPulseCLI:
    """Interactive menu-driven controller for TaskPulse."""

    def __init__(
        self,
        manager: TaskManager,
        *,
        charts_dir: Path = DEFAULT_CHARTS_DIR,
        report_file: Path = DEFAULT_REPORT_FILE,
        csv_export_file: Path = DEFAULT_CSV_EXPORT,
        sample_file: Path = SAMPLE_DATA_FILE,
        reference_date: date | None = None,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
    ) -> None:
        self.manager = manager
        self.charts_dir = charts_dir
        self.report_file = report_file
        self.csv_export_file = csv_export_file
        self.sample_file = sample_file
        self.reference_date = reference_date or date.today()
        self.stdin = stdin or sys.stdin
        self.stdout = stdout or sys.stdout

    def _print(self, text: str = "") -> None:
        self.stdout.write(text + "\n")
        self.stdout.flush()

    def _prompt(self, label: str, default: str | None = None) -> str:
        suffix = f" [{default}]" if default is not None else ""
        self.stdout.write(f"{label}{suffix}: ")
        self.stdout.flush()
        line = self.stdin.readline()
        if line == "":
            raise EOFError("End of input reached.")
        value = line.strip()
        if not value and default is not None:
            return default
        return value

    def _print_menu(self) -> None:
        self._print("\n" + "=" * 54)
        self._print("  TASKPULSE - Integrated Productivity Management System")
        self._print("=" * 54)
        self._print("  1. Add New Task")
        self._print("  2. Display All Tasks")
        self._print("  3. Search / Filter Tasks")
        self._print("  4. Update Task / Mark Completed")
        self._print("  5. Delete Task")
        self._print("  6. Run Productivity Analytics & Insights (Pandas)")
        self._print("  7. Generate Visual Charts (Matplotlib)")
        self._print("  8. Export CSV / Load Sample Dataset")
        self._print("  0. Save & Exit")
        self._print("-" * 54)

    def run_interactive(self) -> int:
        """Start the interactive menu loop and handle errors gracefully."""
        actions: dict[str, Callable[[], None]] = {
            "1": self.handle_add_task,
            "2": self.handle_display_tasks,
            "3": self.handle_search_tasks,
            "4": self.handle_update_task,
            "5": self.handle_delete_task,
            "6": self.handle_analytics,
            "7": self.handle_charts,
            "8": self.handle_data_utilities,
        }

        self._print(
            f"Loaded {len(self.manager.list_tasks())} task(s) from '{self.manager.storage.json_path}'."
        )
        while True:
            self._print_menu()
            try:
                choice = self._prompt("Select an option (0-8)")
            except EOFError:
                self._print("\nInput stream closed. Saving and exiting.")
                self.manager.save()
                return 0

            if choice == "0":
                saved_path = self.manager.save()
                self._print(f"All changes saved to '{saved_path}'. Goodbye!")
                return 0

            action = actions.get(choice)
            if action is None:
                self._print(f"[Error] Invalid menu choice '{choice}'. Enter a number 0-8.")
                continue

            try:
                action()
            except EOFError:
                self._print("\nInput stream closed. Saving and exiting.")
                self.manager.save()
                return 0
            except ProductivityError as exc:
                self._print(f"[Handled Error] {exc}")
            except Exception as exc:  # pragma: no cover - defensive fallback
                self._print(f"[Unexpected Error] {exc}")

    def handle_add_task(self) -> None:
        self._print("\n--- Add New Task ---")
        title = validate_title(self._prompt("Title (3-120 chars)"))
        description = validate_description(self._prompt("Description (optional)", ""))
        self._print(f"Categories: {', '.join(CATEGORIES)}")
        category = self._prompt("Category", "Work")
        self._print(f"Priorities: {', '.join(PRIORITIES)}")
        priority = self._prompt("Priority", "Medium")
        due_date = parse_iso_date(
            self._prompt("Due Date (YYYY-MM-DD)", self.reference_date.isoformat()),
            "due_date",
        ).isoformat()
        est_hours = validate_hours(
            self._prompt("Estimated Hours (0.25-200)", "2.0"),
            "estimated_hours",
            MIN_ESTIMATED_HOURS,
            MAX_ESTIMATED_HOURS,
        )
        tags = validate_tags(self._prompt("Tags (comma/semicolon separated, optional)", ""))

        task = self.manager.add_task(
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            estimated_hours=est_hours,
            created_at=self.reference_date.isoformat(),
            tags=tags,
        )
        self._print(
            f"[Success] Added {task.task_id}: '{task.title}' "
            f"(Urgency Score: {task.urgency_score(self.reference_date)})"
        )

    def handle_display_tasks(self) -> None:
        self._print("\n--- Display All Tasks ---")
        sort_by = self._prompt("Sort by (urgency / due_date / id / status)", "urgency")
        tasks = self.manager.list_tasks(sort_by=sort_by, reference_date=self.reference_date)
        self._print(format_task_table(tasks, self.reference_date))

    def handle_search_tasks(self) -> None:
        self._print("\n--- Search & Filter Tasks (leave blank to skip filter) ---")
        keyword = self._prompt("Keyword (title/desc/tags)", "") or None
        category = self._prompt(f"Category ({'/'.join(CATEGORIES)})", "") or None
        priority = self._prompt(f"Priority ({'/'.join(PRIORITIES)})", "") or None
        status = self._prompt(f"Status ({'/'.join(STATUSES)})", "") or None
        overdue_ans = self._prompt("Overdue only? (y/n)", "n").lower()
        if overdue_ans not in ("y", "n", "yes", "no"):
            raise ValidationError("Overdue filter must be 'y' or 'n'.")

        results = self.manager.search_tasks(
            keyword=keyword,
            category=category,
            priority=priority,
            status=status,
            overdue_only=overdue_ans in ("y", "yes"),
            reference_date=self.reference_date,
        )
        self._print(format_task_table(results, self.reference_date))

    def handle_update_task(self) -> None:
        self._print("\n--- Update Task ---")
        task_id = self._prompt("Task ID (e.g. TSK-001)")
        existing = self.manager.get_task(task_id)
        self._print(f"Editing {existing.task_id}: {existing.title} [{existing.status}]")
        self._print("Press Enter to keep the current value.")

        title = self._prompt("Title", existing.title)
        category = self._prompt("Category", existing.category)
        priority = self._prompt("Priority", existing.priority)
        status = self._prompt(f"Status ({'/'.join(STATUSES)})", existing.status)
        due_date = self._prompt("Due Date (YYYY-MM-DD)", existing.due_date)
        est_hours = self._prompt("Estimated Hours", str(existing.estimated_hours))
        act_hours = self._prompt("Actual Hours", str(existing.actual_hours))

        completed_at: str | None = None
        if status.strip().lower() == "completed":
            default_comp = existing.completed_at or self.reference_date.isoformat()
            completed_at = self._prompt("Completed Date (YYYY-MM-DD)", default_comp)

        updated = self.manager.update_task(
            existing.task_id,
            title=title,
            category=category,
            priority=priority,
            status=status,
            due_date=due_date,
            completed_at=completed_at,
            estimated_hours=est_hours,
            actual_hours=act_hours,
        )
        self._print(f"[Success] Updated {updated.task_id} -> Status: {updated.status}")

    def handle_delete_task(self) -> None:
        self._print("\n--- Delete Task ---")
        task_id = self._prompt("Task ID to delete (e.g. TSK-001)")
        existing = self.manager.get_task(task_id)
        confirm = self._prompt(
            f"Confirm delete '{existing.task_id}: {existing.title}'? (y/n)", "n"
        ).lower()
        if confirm in ("y", "yes"):
            removed = self.manager.delete_task(existing.task_id)
            self._print(f"[Success] Deleted {removed.task_id}: '{removed.title}'.")
        else:
            self._print("Deletion cancelled.")

    def handle_analytics(self) -> None:
        self._print("\n--- Productivity Analytics (Pandas) ---")
        tasks = self.manager.list_tasks(sort_by="id", reference_date=self.reference_date)
        report = ProductivityAnalyzer.analyze(tasks, reference_date=self.reference_date)
        self._print(report.format_text())
        saved = ProductivityAnalyzer.save_report(report, self.report_file)
        self._print(f"[Success] Saved analytics report to '{saved}'.")

    def handle_charts(self) -> None:
        self._print("\n--- Generating Visual Insights (Matplotlib) ---")
        tasks = self.manager.list_tasks(sort_by="id", reference_date=self.reference_date)
        report = ProductivityAnalyzer.analyze(tasks, reference_date=self.reference_date)
        chart_paths = ProductivityVisualizer.generate_all_charts(report, self.charts_dir)
        for path in chart_paths:
            self._print(f"  Created chart: {path}")

    def handle_data_utilities(self) -> None:
        self._print("\n--- Data Utilities ---")
        self._print("  1. Export current tasks to CSV")
        self._print("  2. Load sample dataset (replaces current working tasks)")
        sub = self._prompt("Choose (1-2)")
        if sub == "1":
            out = self.manager.export_csv(self.csv_export_file)
            self._print(f"[Success] Exported tasks to '{out}'.")
        elif sub == "2":
            sample_storage = TaskStorage(self.sample_file)
            sample_tasks = sample_storage.load_tasks()
            count = self.manager.replace_all(sample_tasks)
            self._print(f"[Success] Loaded {count} sample task(s) into '{self.manager.storage.json_path}'.")
        else:
            raise ValidationError(f"Invalid data utility option '{sub}'.")

    def run_full_demo(self) -> int:
        """Execute a complete non-interactive end-to-end demonstration trace."""
        self._print("=" * 72)
        self._print("TASKPULSE END-TO-END SYSTEM DEMONSTRATION")
        self._print("=" * 72)

        sample_storage = TaskStorage(self.sample_file)
        sample_tasks = sample_storage.load_tasks()
        loaded = self.manager.replace_all(sample_tasks)
        self._print(f"[1/6] Loaded {loaded} curated sample tasks from '{self.sample_file.name}'.")

        added = self.manager.add_task(
            title="Finalize Capstone Presentation Slides",
            description="Add chart screenshots and Phase 4 test evidence.",
            category="Project",
            priority="High",
            due_date=self.reference_date.isoformat(),
            estimated_hours=2.5,
            created_at=self.reference_date.isoformat(),
            tags=["capstone", "presentation"],
        )
        self._print(
            f"[2/6] Added new task {added.task_id}: '{added.title}' "
            f"(Urgency={added.urgency_score(self.reference_date)})."
        )

        completed = self.manager.complete_task(
            added.task_id,
            actual_hours=2.25,
            completed_at=self.reference_date.isoformat(),
        )
        self._print(
            f"[3/6] Marked {completed.task_id} as '{completed.status}' "
            f"(Actual={completed.actual_hours}h)."
        )

        overdue_tasks = self.manager.search_tasks(
            overdue_only=True,
            reference_date=self.reference_date,
        )
        self._print(f"[4/6] Search (overdue_only=True) found {len(overdue_tasks)} overdue task(s):")
        self._print(format_task_table(overdue_tasks, self.reference_date))

        csv_out = self.manager.export_csv(self.csv_export_file)
        self._print(f"[5/6] Exported all tasks to CSV: '{csv_out}'.")

        all_tasks = self.manager.list_tasks(sort_by="id", reference_date=self.reference_date)
        report = ProductivityAnalyzer.analyze(all_tasks, reference_date=self.reference_date)
        report_path = ProductivityAnalyzer.save_report(report, self.report_file)
        charts = ProductivityVisualizer.generate_all_charts(report, self.charts_dir)

        self._print(f"[6/6] Generated Pandas report ('{report_path}') and {len(charts)} Matplotlib charts:")
        for cpath in charts:
            self._print(f"      - {cpath}")
        self._print("")
        self._print(report.format_text())
        return 0


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="taskpulse",
        description="TaskPulse: Integrated Python Productivity Management System",
    )
    parser.add_argument(
        "--data-file",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help="Path to the JSON task store (default: data/tasks.json).",
    )
    parser.add_argument(
        "--reference-date",
        type=str,
        default=None,
        help="Override reference date YYYY-MM-DD for deterministic analysis.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a full automated end-to-end demonstration (CRUD + Pandas + Matplotlib).",
    )
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="Run Pandas productivity analysis and print/save the report.",
    )
    parser.add_argument(
        "--charts",
        action="store_true",
        help="Generate all Matplotlib productivity charts in outputs/charts/.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Application entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        ref_date = (
            parse_iso_date(args.reference_date, "reference-date")
            if args.reference_date
            else date.today()
        )
        storage = TaskStorage(args.data_file)
        manager = TaskManager(storage)
        cli = TaskPulseCLI(manager, reference_date=ref_date)

        if args.demo:
            return cli.run_full_demo()
        if args.analyze or args.charts:
            if args.analyze:
                cli.handle_analytics()
            if args.charts:
                cli.handle_charts()
            return 0
        return cli.run_interactive()
    except ProductivityError as exc:
        sys.stderr.write(f"[Error] {exc}\n")
        return 1
