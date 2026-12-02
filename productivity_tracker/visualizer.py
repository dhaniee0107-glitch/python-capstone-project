"""Matplotlib visualization suite for TaskPulse productivity charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Headless-safe backend for CLI and CI runs
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from .analytics import AnalyticsReport
from .exceptions import AnalyticsError
from .models import PRIORITIES, STATUSES


class ProductivityVisualizer:
    """Generates labelled PNG charts from an AnalyticsReport."""

    PALETTE = {
        "Completed": "#2E8B57",
        "In Progress": "#1F77B4",
        "Pending": "#F39C12",
        "Cancelled": "#7F8C8D",
    }

    @classmethod
    def generate_all_charts(
        cls,
        report: AnalyticsReport,
        output_dir: str | Path,
    ) -> list[Path]:
        """Generate all four productivity charts and return their file paths."""
        if report.dataframe.empty:
            raise AnalyticsError("Cannot generate charts from an empty report.")

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        plt.rcParams.update(
            {
                "figure.facecolor": "white",
                "axes.facecolor": "#FAFAFA",
                "axes.edgecolor": "#CCCCCC",
                "axes.grid": True,
                "grid.alpha": 0.35,
                "font.size": 10,
            }
        )

        return [
            cls.plot_completion_trend(report, out_path / "completion_trend.png"),
            cls.plot_category_breakdown(report, out_path / "category_breakdown.png"),
            cls.plot_priority_status_matrix(report, out_path / "priority_status_matrix.png"),
            cls.plot_time_estimation_accuracy(report, out_path / "time_estimation_accuracy.png"),
        ]

    @classmethod
    def plot_completion_trend(cls, report: AnalyticsReport, save_path: Path) -> Path:
        """Plot cumulative tasks created vs. completed and daily completions."""
        trend = report.daily_trend.copy()
        dates = pd.to_datetime(trend.index)

        fig, ax1 = plt.subplots(figsize=(10, 5.5), dpi=150)
        ax1.bar(
            dates,
            trend["completed"],
            width=0.6,
            color="#A9DFBF",
            edgecolor="#2E8B57",
            label="Daily Completed Tasks",
            alpha=0.85,
        )
        ax1.set_xlabel("Date")
        ax1.set_ylabel("Daily Completed Count", color="#1E6B40")
        ax1.tick_params(axis="y", labelcolor="#1E6B40")

        ax2 = ax1.twinx()
        ax2.plot(
            dates,
            trend["cumulative_created"],
            marker="o",
            linewidth=2.2,
            color="#1F77B4",
            label="Cumulative Created",
        )
        ax2.plot(
            dates,
            trend["cumulative_completed"],
            marker="s",
            linewidth=2.2,
            color="#2E8B57",
            label="Cumulative Completed",
        )
        ax2.set_ylabel("Cumulative Task Count", color="#1F4E78")
        ax2.tick_params(axis="y", labelcolor="#1F4E78")
        ax2.grid(False)

        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        fig.autofmt_xdate(rotation=30)
        ax1.set_title(
            "Task Creation vs. Completion Trend Over Time",
            fontsize=13,
            fontweight="bold",
            pad=12,
        )

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

        fig.tight_layout()
        fig.savefig(save_path)
        plt.close(fig)
        return save_path

    @classmethod
    def plot_category_breakdown(cls, report: AnalyticsReport, save_path: Path) -> Path:
        """Plot task counts and completion rates across categories."""
        cat = report.category_summary.copy()
        cat = cat[cat["total_tasks"] > 0]
        if cat.empty:
            cat = report.category_summary.copy()

        fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=150)
        y_pos = range(len(cat))
        remaining = cat["total_tasks"] - cat["completed"]

        bars_done = ax.barh(
            y_pos,
            cat["completed"],
            color="#2E8B57",
            label="Completed",
            height=0.55,
        )
        ax.barh(
            y_pos,
            remaining,
            left=cat["completed"],
            color="#D5DBDB",
            edgecolor="#7F8C8D",
            label="Remaining / Other",
            height=0.55,
        )

        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(cat.index)
        ax.invert_yaxis()
        ax.set_xlabel("Number of Tasks")
        ax.set_title(
            "Task Distribution & Completion Rate by Category",
            fontsize=13,
            fontweight="bold",
            pad=12,
        )

        max_total = max(int(cat["total_tasks"].max()), 1)
        ax.set_xlim(0, max_total * 1.25)

        for idx, (_, row) in enumerate(cat.iterrows()):
            total = int(row["total_tasks"])
            rate = row["completion_rate_pct"]
            ax.text(
                total + max_total * 0.02,
                idx,
                f"{int(row['completed'])}/{total} ({rate:.0f}%)",
                va="center",
                fontsize=9,
                fontweight="bold",
                color="#2C3E50",
            )

        ax.legend(loc="lower right", frameon=True)
        fig.tight_layout()
        fig.savefig(save_path)
        plt.close(fig)
        return save_path

    @classmethod
    def plot_priority_status_matrix(cls, report: AnalyticsReport, save_path: Path) -> Path:
        """Plot stacked bar breakdown of task status within each priority level."""
        df = report.dataframe
        pivot = (
            pd.crosstab(df["priority"], df["status"])
            .reindex(index=list(PRIORITIES), columns=list(STATUSES), fill_value=0)
        )

        fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=150)
        bottom = pd.Series(0, index=pivot.index)

        for status in STATUSES:
            values = pivot[status]
            ax.bar(
                pivot.index,
                values,
                bottom=bottom,
                label=status,
                color=cls.PALETTE[status],
                width=0.55,
            )
            for idx, val in enumerate(values):
                if val > 0:
                    ax.text(
                        idx,
                        bottom.iloc[idx] + val / 2.0,
                        str(int(val)),
                        ha="center",
                        va="center",
                        color="white",
                        fontweight="bold",
                        fontsize=9,
                    )
            bottom = bottom + values

        ax.set_xlabel("Priority Level")
        ax.set_ylabel("Number of Tasks")
        ax.set_title(
            "Workload Status Distribution by Priority Level",
            fontsize=13,
            fontweight="bold",
            pad=12,
        )
        ax.legend(title="Status", loc="upper right", frameon=True)
        fig.tight_layout()
        fig.savefig(save_path)
        plt.close(fig)
        return save_path

    @classmethod
    def plot_time_estimation_accuracy(cls, report: AnalyticsReport, save_path: Path) -> Path:
        """Compare total estimated vs. actual hours across categories for completed tasks."""
        df = report.dataframe
        completed = df[df["status"] == "Completed"]
        if completed.empty:
            subset = report.category_summary
        else:
            subset = (
                completed.groupby("category", observed=False)[["estimated_hours", "actual_hours"]]
                .sum()
                .rename(columns={"estimated_hours": "est_hours", "actual_hours": "act_hours"})
            )
            subset = subset[subset["est_hours"] + subset["act_hours"] > 0]

        if subset.empty:
            subset = report.category_summary[["est_hours", "act_hours"]]

        fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=150)
        x = list(range(len(subset)))
        width = 0.36

        bars_est = ax.bar(
            [i - width / 2 for i in x],
            subset["est_hours"],
            width=width,
            label="Estimated Hours",
            color="#5DADE2",
        )
        bars_act = ax.bar(
            [i + width / 2 for i in x],
            subset["act_hours"],
            width=width,
            label="Actual Hours",
            color="#E67E22",
        )

        ax.set_xticks(x)
        ax.set_xticklabels(subset.index)
        ax.set_xlabel("Category")
        ax.set_ylabel("Hours (Completed Tasks)")
        ax.set_title(
            "Estimated vs. Actual Hours by Category",
            fontsize=13,
            fontweight="bold",
            pad=12,
        )

        for bars in (bars_est, bars_act):
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        height + 0.3,
                        f"{height:.1f}h",
                        ha="center",
                        va="bottom",
                        fontsize=8.5,
                    )

        ax.legend(frameon=True)
        fig.tight_layout()
        fig.savefig(save_path)
        plt.close(fig)
        return save_path
