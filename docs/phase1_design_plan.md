# Phase 1: Task Management Design and Planning

## 1. Problem Statement & Objectives
Knowledge workers and students often struggle to track tasks across multiple life domains while understanding *where* their time goes and *why* deadlines slip. Standard to-do lists only record pending items without capturing effort estimates, actual time spent, or completion trends.

**TaskPulse** (Integrated Python Productivity Management System) solves this by combining:
1. **Structured Task Management** — full CRUD operations, search/filtering, validation, and persistent JSON/CSV storage in one unified CLI application.
2. **Rule-Based Priority & Urgency Scoring** — dynamic priority scoring combining base priority weight, deadline proximity, and overdue status.
3. **Data-Driven Productivity Analytics** — Pandas-powered statistical summaries, completion rate tracking, estimation accuracy analysis, and automated actionable insights.
4. **Visual Insights** — publication-ready Matplotlib charts summarizing completion trends, category breakdown, priority-status distribution, and time-estimation accuracy.

---

## 2. System Architecture & Task-Flow Plan

```
+-----------------------------------------------------------------------+
|                        Unified CLI Application                        |
|                              (main.py)                                |
+-----------------------------------------------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|                       Interactive Menu / Subcommands                  |
|                        (productivity_tracker/cli.py)                  |
+---------+-------------------------+-------------------------+---------+
          |                         |                         |
          v                         v                         v
+-------------------+   +-----------------------+   +-------------------+
|   Task Manager    |   |   Pandas Analytics    |   |  Matplotlib Viz   |
|  (manager.py)     |   |    (analytics.py)     |   |  (visualizer.py)  |
| - Add / Update    |   | - DataFrame pipeline  |   | - Completion trend|
| - Delete / Search |   | - KPIs & aggregation  |   | - Category chart  |
| - Priority rules  |   | - Trend & insights    |   | - Priority matrix |
+---------+---------+   +-----------+-----------+   | - Time accuracy   |
          |                         |               +---------+---------+
          v                         v                         |
+-------------------+   +-----------------------+             v
|  Domain & Rules   |   |   Storage Engine      |   +-------------------+
|   (models.py &    |   |    (storage.py)       |   |  outputs/charts/  |
|   exceptions.py)  |   | - Atomic JSON R/W     |   |  outputs/reports/ |
+-------------------+   | - Backup & Recovery   |   |  outputs/traces/  |
                        | - CSV Export / Import |   +-------------------+
                        +-----------------------+
```

### Interactive Task-Management Flow
1. **Startup**: Application loads existing tasks from `data/tasks.json` (or initializes cleanly / loads `data/sample_tasks.json` on request).
2. **Menu Loop**: User selects actions (`1`–`9`, `0` to save & exit):
   - **Manage**: Add, View (sorted), Search/Filter, Update/Complete, Delete.
   - **Analyze**: Generate Pandas productivity KPIs, category summaries, and automated insights.
   - **Visualize**: Render 4 labelled PNG charts into `outputs/charts/`.
   - **Data Utilities**: Export to CSV, import CSV, or load the curated sample dataset.
3. **Persistence & Recovery**: Every mutation saves atomically to JSON with backup creation, preventing partial-write corruption.

---

## 3. Task Data Schema (Fields & Constraints)

| Field | Type | Constraints / Validation | Description |
| :--- | :--- | :--- | :--- |
| `task_id` | `str` | Unique, auto-generated (`TSK-001`, `TSK-002`, ...) | Primary task identifier |
| `title` | `str` | Non-empty, 3–120 characters | Short actionable task title |
| `description` | `str` | Optional, 0–500 characters | Detailed context or acceptance notes |
| `category` | `str` | Enum: `Work`, `Study`, `Personal`, `Health`, `Finance`, `Project` | Domain classification |
| `priority` | `str` | Enum: `Low`, `Medium`, `High`, `Critical` | Base importance level |
| `status` | `str` | Enum: `Pending`, `In Progress`, `Completed`, `Cancelled` | Lifecycle state |
| `created_at` | `str` | ISO date `YYYY-MM-DD`, valid calendar date | Creation date |
| `due_date` | `str` | ISO date `YYYY-MM-DD`, `>= created_at` | Target deadline |
| `completed_at` | `str \| None` | ISO date `YYYY-MM-DD` or `None`; auto-set when `Completed` | Actual completion date |
| `estimated_hours` | `float` | `0.25 <= x <= 200.0` | Planned effort in hours |
| `actual_hours` | `float` | `0.0 <= x <= 500.0` | Logged actual effort in hours |
| `tags` | `list[str]` | Optional lowercase tags (max 10 tags) | Cross-cutting labels |

---

## 4. Category Logic & Priority Scoring Rules

### Category Logic
Tasks are organized into six mutually exclusive categories tailored for balanced academic and personal productivity:
- **Work**: Professional deliverables, meetings, client follow-ups.
- **Study**: Coursework, exam prep, reading, research notes.
- **Project**: Capstone/engineering builds, coding milestones, architecture.
- **Health**: Exercise, sleep routines, medical checkups.
- **Finance**: Budgeting, bills, reimbursements, tax prep.
- **Personal**: Errands, household organization, family commitments.

### Priority & Dynamic Urgency Rules
Each active task (`Pending` or `In Progress`) receives a dynamic **Urgency Score** (`0` to `150+`) used to sort work queues automatically:
1. **Base Priority Weight**:
   - `Critical`: `100`
   - `High`: `75`
   - `Medium`: `50`
   - `Low`: `25`
2. **Deadline Proximity Adjustment** (relative to reference date):
   - Overdue (`days_remaining < 0`): `+30 + min(abs(days_remaining) * 2, 20)` (flags task as **OVERDUE**).
   - Due Today (`days_remaining == 0`): `+25`.
   - Due within 1–2 days: `+15`.
   - Due within 3–7 days: `+5`.
3. **Completed / Cancelled Tasks**: Urgency score is `0` so active work always surfaces first.

---

## 5. Storage Method & Expected Output Format

### Storage Method
- **Primary Store (`JSON`)**: `data/tasks.json` stores a UTF-8 JSON object containing `schema_version`, `updated_at`, and `tasks` array. Writes go to a temporary file (`tasks.json.tmp`) and atomically replace `tasks.json` after creating `tasks.json.bak`.
- **Interchange Store (`CSV`)**: `data/tasks.csv` supports spreadsheet-compatible export and import, serializing `tags` as semicolon-separated strings (`python;capstone`).

### Expected Output Formats
1. **Formatted CLI Tables**: Aligned columns showing ID, Title, Category, Priority, Status, Due Date, Urgency Score, and Est/Act Hours.
2. **Pandas Analytics Summary**: Console + `outputs/reports/analytics_summary.txt` containing:
   - Overall KPIs (Total, Completed, Pending, In Progress, Overdue, Completion %, On-Time %)
   - Category & Priority breakdown tables
   - Time estimation variance (`actual - estimated`) and efficiency ratio
   - Human-readable insight bullet points
3. **Matplotlib Visual Charts (`outputs/charts/`)**:
   - `completion_trend.png`
   - `category_breakdown.png`
   - `priority_status_matrix.png`
   - `time_estimation_accuracy.png`
