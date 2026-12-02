# Capstone Final Report: TaskPulse — Integrated Python Productivity Management System

## 1. Executive Summary
**TaskPulse** is a single, modular Python application built to manage personal and academic tasks, enforce validation and data integrity, analyze productivity patterns with **Pandas**, and generate labelled **Matplotlib** visualizations. All five capstone phases are integrated into one cohesive CLI application (`main.py`) backed by persistent JSON and CSV storage and a 35-case automated `pytest` suite.

---

## 2. Phase-by-Phase Implementation Summary

### Phase 1: Task Management Design and Planning
- Detailed in [phase1_design_plan.md](phase1_design_plan.md).
- Defined a 12-field `Task` schema (`task_id`, `title`, `description`, `category`, `priority`, `status`, `created_at`, `due_date`, `completed_at`, `estimated_hours`, `actual_hours`, `tags`).
- Established 6 life/work categories (`Work`, `Study`, `Project`, `Health`, `Finance`, `Personal`), 4 priority levels (`Low`, `Medium`, `High`, `Critical`), and a dynamic **Urgency Score** combining base priority weights (`25`–`100`) with deadline proximity boosts (`+5` to `+50` when overdue).

### Phase 2: Task Implementation and File Storage
- Implemented modular packages under `productivity_tracker/`:
  - `models.py`: Dataclass model, strict field validation, case-insensitive normalization, and urgency scoring.
  - `storage.py`: Atomic JSON persistence (`data/tasks.json`) using temp-file write + `.bak` backup + `os.replace`, plus UTF-8 CSV export/import (`data/tasks_export.csv`).
  - `manager.py`: `TaskManager` service supporting `add_task`, `update_task`, `complete_task`, `delete_task`, multi-criteria `search_tasks`, and multi-mode `list_tasks` sorting.
  - `cli.py` & `main.py`: Unified menu-driven CLI (`0`–`8`) plus non-interactive flags (`--demo`, `--analyze`, `--charts`, `--reference-date`).

### Phase 3: Productivity Analysis and Visualization
- `analytics.py` (`ProductivityAnalyzer`) converts tasks into an enriched Pandas `DataFrame`, calculating completion rates, on-time delivery, overdue counts, estimation variance (`actual_hours - estimated_hours`), efficiency ratios, category/priority aggregations, daily cumulative trends, and 6 automated plain-English insights.
- `visualizer.py` (`ProductivityVisualizer`) generates four labelled 150-DPI PNG charts in `outputs/charts/`:
  1. `completion_trend.png` — Daily completions + cumulative created vs. completed lines.
  2. `category_breakdown.png` — Horizontal stacked bars with exact completion fractions & percentages.
  3. `priority_status_matrix.png` — Stacked workload distribution across priority levels and lifecycle statuses.
  4. `time_estimation_accuracy.png` — Grouped bars comparing estimated vs. actual hours per category.

### Phase 4: Testing and Exception Handling
- Implemented a custom exception hierarchy in `exceptions.py` (`ProductivityError`, `ValidationError`, `TaskNotFoundError`, `DuplicateTaskError`, `StorageError`, `AnalyticsError`).
- Every interactive handler catches `ProductivityError` cleanly without crashing, preserving user state and saving on exit.
- Built 35 automated test cases across 5 test files (`tests/`) covering valid inputs, invalid categories/dates/hours, boundary limits (3 and 120 title chars; 0.25 and 200.0 hours; leap-year `2024-02-29` vs. invalid `2025-02-29`), corrupted JSON recovery errors, missing CSV headers, empty analytics guards, and scripted CLI end-to-end flows.
- Result: **35 passed in 4.91s** (recorded in [test_results.txt](../outputs/traces/test_results.txt)) plus an interactive error-handling transcript ([error_handling_trace.txt](../outputs/traces/error_handling_trace.txt)).

---

## 3. Demonstration Results & Insights
Running the unified demonstration (`python main.py --demo --reference-date 2026-12-02`) loaded 24 curated sample tasks, added and completed `TSK-025`, detected overdue tasks, exported CSV, and generated the Pandas report ([analytics_summary.txt](../outputs/reports/analytics_summary.txt)) and all 4 charts:

| Metric | Observed Value |
| :--- | :--- |
| Total Tasks | 25 |
| Completed Tasks | 17 (68.0%) |
| In Progress / Pending / Cancelled | 3 / 4 / 1 |
| Overdue Active Tasks | 2 (`TSK-018`, `TSK-020`) |
| On-Time Completion Rate | 82.3% |
| Total Estimated vs. Actual Hours | 59.00 h vs. 51.15 h |
| Average Estimation Variance (Completed) | +0.20 h |
| Mean Active Urgency Score | 88.0 |

### Key Takeaways from Charts & Analytics
- **Execution Pace**: Completion rate reached **68.0%** with **82.3%** of finished tasks delivered on or before their due date; peak throughput occurred on **2026-11-22** (2 completions) and **2026-11-29** (2 completions).
- **Category Balance**: `Work`, `Study`, and `Project` lead at **75.0%** completion, whereas `Personal` trails at **33.3%**.
- **Bottleneck Alert**: Two active tasks are overdue — `TSK-018` (*Submit Quarterly Tax Estimate*, Critical, Urgency `134`) and `TSK-020` (*Read Chapter 7: Software Testing*, Medium, Urgency `82`).
- **Time Calibration**: Estimation accuracy is tight overall (`+0.20 h` mean variance), though `Project` tasks slightly overrun (`22.5 h` estimated vs. `25.0 h` actual), suggesting a ~10% buffer for engineering tasks.

---

## 4. Conclusion
TaskPulse demonstrates how clean object-oriented Python design, atomic file storage, Pandas data engineering, Matplotlib visualization, and thorough pytest validation combine into a practical, resilient productivity management application.
