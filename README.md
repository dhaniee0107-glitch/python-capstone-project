# TaskPulse — Integrated Python Productivity Management System

**TaskPulse** is a complete, unified Python capstone application for managing tasks, enforcing strict validation and atomic file storage, analyzing productivity trends with **Pandas**, and generating visual insights with **Matplotlib**.

---

## Key Features

- **Unified Single-Application CLI (`main.py`)**: Interactive menu-driven workspace (`0`–`8`) plus CLI flags (`--demo`, `--analyze`, `--charts`, `--reference-date`).
- **Full Task Lifecycle (CRUD + Search)**: Add, display (sorted by dynamic urgency, due date, ID, or status), search/filter across multiple fields, update, mark completed, and delete tasks.
- **Dynamic Urgency Scoring**: Ranks active tasks using priority weights (`Critical=100`, `High=75`, `Medium=50`, `Low=25`) combined with deadline proximity and overdue penalties.
- **Atomic JSON & CSV Storage**: Saves tasks to `data/tasks.json` via temporary files with `.bak` backups and supports UTF-8 CSV export/import (`data/tasks_export.csv`).
- **Pandas Productivity Analytics**: Computes KPIs (completion rate, on-time rate, overdue count, hours variance, mean urgency), category/priority summaries, daily cumulative trends, and automated plain-English insights.
- **Matplotlib Visual Suite**: Generates four labelled 150-DPI PNG charts in `outputs/charts/`.
- **Robust Exception Handling & 35 Automated Tests**: Custom `ProductivityError` hierarchy tested across valid, invalid, and boundary inputs using `pytest`.

---

## Project Structure

```text
productivity-capstone/
├── main.py                              # Unified application entry point
├── requirements.txt                     # Python dependencies (pandas, matplotlib, pytest)
├── pytest.ini                           # Pytest configuration
├── productivity_tracker/
│   ├── __init__.py
│   ├── exceptions.py                    # Custom application exception hierarchy
│   ├── models.py                        # Task dataclass, validators, and urgency scoring
│   ├── storage.py                       # Atomic JSON R/W with backup + CSV import/export
│   ├── manager.py                       # TaskManager CRUD, search, and sorting service
│   ├── analytics.py                     # Pandas DataFrame pipeline, KPIs, and insights
│   ├── visualizer.py                    # Matplotlib chart generation (4 charts)
│   └── cli.py                           # Interactive CLI & --demo / --analyze / --charts
├── data/
│   ├── sample_tasks.json                # 24 curated sample records across 6 categories
│   ├── tasks.json                       # Working JSON task store (populated by --demo)
│   └── tasks_export.csv                 # CSV export generated from task records
├── outputs/
│   ├── charts/
│   │   ├── completion_trend.png
│   │   ├── category_breakdown.png
│   │   ├── priority_status_matrix.png
│   │   └── time_estimation_accuracy.png
│   ├── reports/
│   │   └── analytics_summary.txt        # Generated Pandas KPI & insight report
│   └── traces/
│       ├── cli_demo_trace.txt           # Full end-to-end demonstration output trace
│       ├── error_handling_trace.txt     # Interactive invalid/boundary error recovery trace
│       └── test_results.txt             # Pytest execution output (35 passed)
├── docs/
│   ├── phase1_design_plan.md            # Phase 1 architecture, schema, and rules
│   └── final_report.md                  # Phase 5 capstone summary report
└── tests/
    ├── test_models_validation.py
    ├── test_storage.py
    ├── test_manager.py
    ├── test_analytics_charts.py
    └── test_cli_flow.py
```

---

## Setup & Execution Steps

### 1. Clone and Install Dependencies
```bash
git clone <your-repo-url>
cd productivity-capstone
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell)**:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux**:
  ```bash
  source .venv/bin/activate
  ```

Install required packages:
```bash
pip install -r requirements.txt
```

### 2. Run the Application
- **Interactive Mode (Full Menu)**:
  ```bash
  python main.py
  ```
- **Automated End-to-End Demo** (loads sample records, runs CRUD, exports CSV, runs Pandas analytics, and generates all 4 charts):
  ```bash
  python main.py --demo --reference-date 2026-12-02
  ```
- **Analytics & Charts Only**:
  ```bash
  python main.py --analyze --charts
  ```

### 3. Run the Automated Test Suite
```bash
pytest -v
```

---

## Generated Visual Insights

| Completion Trend | Category Breakdown |
| :---: | :---: |
| ![Completion Trend](outputs/charts/completion_trend.png) | ![Category Breakdown](outputs/charts/category_breakdown.png) |

| Priority vs. Status Matrix | Estimated vs. Actual Hours |
| :---: | :---: |
| ![Priority Status Matrix](outputs/charts/priority_status_matrix.png) | ![Time Estimation Accuracy](outputs/charts/time_estimation_accuracy.png) |

---

## Capstone Rubric Alignment

| Phase | Deliverable | Evidence in Repository |
| :--- | :--- | :--- |
| **Phase 1** | Task Management Design & Planning | [docs/phase1_design_plan.md](docs/phase1_design_plan.md) |
| **Phase 2** | Task Implementation & File Storage | `productivity_tracker/models.py`, `storage.py`, `manager.py`, `cli.py` |
| **Phase 3** | Productivity Analysis & Visualization | `productivity_tracker/analytics.py`, `visualizer.py`, `outputs/charts/`, `outputs/reports/` |
| **Phase 4** | Testing & Exception Handling | `productivity_tracker/exceptions.py`, `tests/`, `outputs/traces/test_results.txt`, `outputs/traces/error_handling_trace.txt` |
| **Phase 5** | Final Report & Demonstration | `README.md`, [docs/final_report.md](docs/final_report.md), `outputs/traces/cli_demo_trace.txt` |
