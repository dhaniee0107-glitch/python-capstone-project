"""Tests for Pandas analytics calculations and Matplotlib chart generation."""

from datetime import date
from pathlib import Path

import pytest

from productivity_tracker.analytics import ProductivityAnalyzer
from productivity_tracker.exceptions import AnalyticsError
from productivity_tracker.storage import TaskStorage
from productivity_tracker.visualizer import ProductivityVisualizer


def test_empty_task_list_raises_analytics_error():
    with pytest.raises(AnalyticsError, match="empty task list"):
        ProductivityAnalyzer.analyze([])


def test_sample_dataset_analytics_and_charts(tmp_path: Path):
    sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_tasks.json"
    tasks = TaskStorage(sample_path).load_tasks()
    ref = date(2026, 12, 2)

    report = ProductivityAnalyzer.analyze(tasks, reference_date=ref)
    assert report.kpis["total_tasks"] == 24
    assert report.kpis["completed_tasks"] == 16
    assert report.kpis["overdue_tasks"] == 2  # TSK-018 and TSK-020
    assert report.kpis["completion_rate_pct"] == pytest.approx(66.67, abs=0.05)
    assert len(report.insights) >= 4

    text_report = report.format_text()
    assert "TASKPULSE PRODUCTIVITY ANALYTICS REPORT" in text_report
    assert "ACTIONABLE PRODUCTIVITY INSIGHTS" in text_report

    charts = ProductivityVisualizer.generate_all_charts(report, tmp_path / "charts")
    assert len(charts) == 4
    for chart_path in charts:
        assert chart_path.exists()
        assert chart_path.stat().st_size > 10_000
