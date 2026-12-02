"""Pandas-based productivity analysis, KPIs, and automated insight generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from .exceptions import AnalyticsError
from .models import CATEGORIES, PRIORITIES, STATUSES, Task


@dataclass
class AnalyticsReport:
    """Container for computed Pandas metrics, tables, and textual insights."""

    dataframe: pd.DataFrame
    kpis: dict[str, Any]
    category_summary: pd.DataFrame
    priority_summary: pd.DataFrame
    daily_trend: pd.DataFrame
    insights: list[str]

    def format_text(self) -> str:
        """Render a structured plain-text summary report."""
        k = self.kpis
        lines = [
            "=" * 72,
            "TASKPULSE PRODUCTIVITY ANALYTICS REPORT",
            f"Reference Date: {k['reference_date']}",
            "=" * 72,
            "",
            "1. KEY PERFORMANCE INDICATORS (KPIs)",
            "-" * 40,
            f"  Total Tasks            : {k['total_tasks']}",
            f"  Completed              : {k['completed_tasks']} ({k['completion_rate_pct']:.1f}%)",
            f"  In Progress            : {k['in_progress_tasks']}",
            f"  Pending                : {k['pending_tasks']}",
            f"  Cancelled              : {k['cancelled_tasks']}",
            f"  Overdue Active Tasks   : {k['overdue_tasks']}",
            f"  On-Time Completion Rate: {k['on_time_rate_pct']:.1f}%",
            f"  Total Estimated Hours  : {k['total_estimated_hours']:.2f} h",
            f"  Total Actual Hours     : {k['total_actual_hours']:.2f} h",
            f"  Avg Estimation Variance: {k['avg_hours_variance']:+.2f} h (actual - estimated)",
            f"  Mean Urgency Score     : {k['avg_active_urgency']:.1f}",
            "",
            "2. CATEGORY BREAKDOWN",
            "-" * 40,
            self.category_summary.to_string(),
            "",
            "3. PRIORITY BREAKDOWN",
            "-" * 40,
            self.priority_summary.to_string(),
            "",
            "4. ACTIONABLE PRODUCTIVITY INSIGHTS",
            "-" * 40,
        ]
        for idx, insight in enumerate(self.insights, start=1):
            lines.append(f"  {idx}. {insight}")
        lines.append("=" * 72)
        return "\n".join(lines)


class ProductivityAnalyzer:
    """Converts Task records into Pandas DataFrames to derive metrics and trends."""

    @staticmethod
    def tasks_to_dataframe(
        tasks: Iterable[Task],
        reference_date: date | None = None,
    ) -> pd.DataFrame:
        """Build an enriched Pandas DataFrame from Task objects."""
        task_list = list(tasks)
        if not task_list:
            raise AnalyticsError("Cannot run productivity analysis on an empty task list.")

        ref = reference_date or date.today()
        ref_ts = pd.Timestamp(ref)

        records = [t.to_dict() for t in task_list]
        df = pd.DataFrame(records)
        df["created_at_dt"] = pd.to_datetime(df["created_at"])
        df["due_date_dt"] = pd.to_datetime(df["due_date"])
        df["completed_at_dt"] = pd.to_datetime(df["completed_at"], errors="coerce")

        df["urgency_score"] = [t.urgency_score(ref) for t in task_list]
        df["is_overdue"] = [t.is_overdue(ref) for t in task_list]
        df["is_completed"] = df["status"] == "Completed"

        df["on_time"] = pd.NA
        completed_mask = df["is_completed"] & df["completed_at_dt"].notna()
        df.loc[completed_mask, "on_time"] = (
            df.loc[completed_mask, "completed_at_dt"] <= df.loc[completed_mask, "due_date_dt"]
        )

        df["delay_days"] = (df["completed_at_dt"] - df["due_date_dt"]).dt.days
        df["hours_variance"] = df["actual_hours"] - df["estimated_hours"]
        df["efficiency_ratio"] = pd.NA
        eff_mask = (df["is_completed"]) & (df["actual_hours"] > 0)
        df.loc[eff_mask, "efficiency_ratio"] = (
            df.loc[eff_mask, "estimated_hours"] / df.loc[eff_mask, "actual_hours"]
        ).round(2)

        df["days_until_due"] = (df["due_date_dt"] - ref_ts).dt.days
        return df

    @classmethod
    def analyze(
        cls,
        tasks: Iterable[Task],
        reference_date: date | None = None,
    ) -> AnalyticsReport:
        """Compute KPIs, grouped summaries, daily trends, and textual insights."""
        ref = reference_date or date.today()
        df = cls.tasks_to_dataframe(tasks, reference_date=ref)

        total = len(df)
        completed_df = df[df["status"] == "Completed"]
        completed_count = len(completed_df)
        in_progress_count = int((df["status"] == "In Progress").sum())
        pending_count = int((df["status"] == "Pending").sum())
        cancelled_count = int((df["status"] == "Cancelled").sum())
        overdue_count = int(df["is_overdue"].sum())

        completion_rate = (completed_count / total) * 100.0 if total else 0.0
        on_time_series = completed_df["on_time"].dropna()
        on_time_rate = (
            (float(on_time_series.sum()) / len(on_time_series)) * 100.0
            if len(on_time_series) > 0
            else 0.0
        )

        avg_hours_variance = (
            float(completed_df["hours_variance"].mean())
            if completed_count > 0
            else 0.0
        )
        active_df = df[df["status"].isin(["Pending", "In Progress"])]
        avg_active_urgency = (
            float(active_df["urgency_score"].mean()) if len(active_df) > 0 else 0.0
        )

        kpis = {
            "reference_date": ref.isoformat(),
            "total_tasks": total,
            "completed_tasks": completed_count,
            "in_progress_tasks": in_progress_count,
            "pending_tasks": pending_count,
            "cancelled_tasks": cancelled_count,
            "overdue_tasks": overdue_count,
            "completion_rate_pct": round(completion_rate, 2),
            "on_time_rate_pct": round(on_time_rate, 2),
            "total_estimated_hours": round(float(df["estimated_hours"].sum()), 2),
            "total_actual_hours": round(float(df["actual_hours"].sum()), 2),
            "avg_hours_variance": round(avg_hours_variance, 2),
            "avg_active_urgency": round(avg_active_urgency, 2),
        }

        category_summary = cls._build_group_summary(df, "category", list(CATEGORIES))
        priority_summary = cls._build_group_summary(df, "priority", list(PRIORITIES))
        daily_trend = cls._build_daily_trend(df)
        insights = cls._generate_insights(df, kpis, category_summary, daily_trend)

        return AnalyticsReport(
            dataframe=df,
            kpis=kpis,
            category_summary=category_summary,
            priority_summary=priority_summary,
            daily_trend=daily_trend,
            insights=insights,
        )

    @staticmethod
    def _build_group_summary(
        df: pd.DataFrame,
        column: str,
        order: list[str],
    ) -> pd.DataFrame:
        """Aggregate count, completion rate, overdue count, and hours by a dimension."""
        grouped = (
            df.groupby(column, observed=False)
            .agg(
                total_tasks=("task_id", "count"),
                completed=("is_completed", "sum"),
                overdue=("is_overdue", "sum"),
                est_hours=("estimated_hours", "sum"),
                act_hours=("actual_hours", "sum"),
            )
            .reindex(order, fill_value=0)
        )
        grouped["completed"] = grouped["completed"].astype(int)
        grouped["overdue"] = grouped["overdue"].astype(int)
        grouped["completion_rate_pct"] = (
            grouped["completed"]
            .div(grouped["total_tasks"].replace(0, pd.NA))
            .mul(100.0)
            .fillna(0.0)
            .round(1)
        )
        grouped["est_hours"] = grouped["est_hours"].round(2)
        grouped["act_hours"] = grouped["act_hours"].round(2)
        return grouped

    @staticmethod
    def _build_daily_trend(df: pd.DataFrame) -> pd.DataFrame:
        """Build a chronological daily table of tasks created vs. completed."""
        created_counts = (
            df.groupby(df["created_at_dt"].dt.date)["task_id"]
            .count()
            .rename("created")
        )
        completed_df = df[df["completed_at_dt"].notna()]
        completed_counts = (
            completed_df.groupby(completed_df["completed_at_dt"].dt.date)["task_id"]
            .count()
            .rename("completed")
        )
        all_dates = sorted(set(created_counts.index).union(set(completed_counts.index)))
        trend = pd.DataFrame(index=pd.Index(all_dates, name="date"))
        trend["created"] = created_counts.reindex(all_dates, fill_value=0).astype(int)
        trend["completed"] = completed_counts.reindex(all_dates, fill_value=0).astype(int)
        trend["cumulative_created"] = trend["created"].cumsum()
        trend["cumulative_completed"] = trend["completed"].cumsum()
        return trend

    @staticmethod
    def _generate_insights(
        df: pd.DataFrame,
        kpis: dict[str, Any],
        category_summary: pd.DataFrame,
        daily_trend: pd.DataFrame,
    ) -> list[str]:
        """Generate plain-English insights grounded in the computed metrics."""
        insights: list[str] = []

        insights.append(
            f"Overall completion stands at {kpis['completion_rate_pct']:.1f}% "
            f"({kpis['completed_tasks']}/{kpis['total_tasks']} tasks), with "
            f"{kpis['on_time_rate_pct']:.1f}% of completed tasks finished on or before deadline."
        )

        if kpis["overdue_tasks"] > 0:
            overdue_titles = df.loc[df["is_overdue"], "task_id"].tolist()
            preview = ", ".join(overdue_titles[:4])
            suffix = "..." if len(overdue_titles) > 4 else ""
            insights.append(
                f"Attention needed: {kpis['overdue_tasks']} active task(s) are overdue "
                f"({preview}{suffix}). Prioritize high-urgency items first."
            )
        else:
            insights.append("Schedule health is strong: zero active tasks are currently overdue.")

        active_cats = category_summary[category_summary["total_tasks"] > 0]
        if not active_cats.empty:
            top_cat = active_cats["completion_rate_pct"].idxmax()
            top_rate = active_cats.loc[top_cat, "completion_rate_pct"]
            low_cat = active_cats["completion_rate_pct"].idxmin()
            low_rate = active_cats.loc[low_cat, "completion_rate_pct"]
            insights.append(
                f"Strongest execution is in '{top_cat}' ({top_rate:.1f}% completed), "
                f"while '{low_cat}' has the lowest completion rate ({low_rate:.1f}%)."
            )

        variance = kpis["avg_hours_variance"]
        if kpis["completed_tasks"] > 0:
            if variance > 0.25:
                insights.append(
                    f"Tasks take {variance:+.2f}h longer than estimated on average; "
                    "consider adding a ~15-20% time buffer to complex estimates."
                )
            elif variance < -0.25:
                insights.append(
                    f"Tasks finish {abs(variance):.2f}h faster than estimated on average, "
                    "indicating conservative time estimation."
                )
            else:
                insights.append(
                    f"Time estimation is well-calibrated (average variance: {variance:+.2f}h)."
                )

        if not daily_trend.empty and daily_trend["completed"].sum() > 0:
            peak_day = daily_trend["completed"].idxmax()
            peak_count = int(daily_trend.loc[peak_day, "completed"])
            insights.append(
                f"Peak completion day was {peak_day.isoformat()} with {peak_count} task(s) completed."
            )

        # Priority distribution check
        high_open = df[
            df["priority"].isin(["High", "Critical"])
            & df["status"].isin(["Pending", "In Progress"])
        ]
        if not high_open.empty:
            insights.append(
                f"{len(high_open)} High/Critical priority task(s) remain open and account for "
                f"{high_open['estimated_hours'].sum():.1f} estimated hours."
            )

        return insights

    @staticmethod
    def save_report(report: AnalyticsReport, output_path: str | Path) -> Path:
        """Write the formatted text analytics report to disk."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(report.format_text() + "\n", encoding="utf-8")
        return target
