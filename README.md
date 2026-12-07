# visualization-skills

**CSE 628: Data Visualization, Daffodil International University. Instructor: Sadat Hasan**

Group member: Tazeen Ehsan Teebro (2621-25-011)

This repository contains **`dashboard-builder`**, an [Agent Skill](https://agentskills.io) that lets an AI coding
agent turn a plain-language request plus a dataset (CSV, Excel, JSON) into a working, interactive Python
(Plotly Dash) dashboard with KPI cards, charts and filters.

## Where to look

| Path | What it is |
|---|---|
| [`dashboard-builder/SKILL.md`](dashboard-builder/SKILL.md) | **The skill itself**: trigger description, workflow and rules for the agent |
| [`dashboard-builder/README.md`](dashboard-builder/README.md) | Full documentation: what it does, how to install and use it, limitations, test results |
| `dashboard-builder/scripts/` | Helper scripts the agent runs: environment check, data profiling, app build, app verification |
| `dashboard-builder/templates/` | The tested Dash app template, example config, and the config reference |
| `datasets/` | Sample data used for testing (`loans_sample.csv` and its generator, `taxis.csv`) |
| `test-results/` | Screenshots from the browser test of the generated dashboards |

## Quick start

```bash
python -m pip install -r dashboard-builder/requirements.txt
cd dashboard-builder
python scripts/profile_data.py ../datasets/loans_sample.csv --suggest-config config.json
python scripts/build_app.py --data ../datasets/loans_sample.csv --config templates/config.example.json --out dashboard_app
python scripts/check_app.py dashboard_app
python dashboard_app/app.py --port 8050      # then open http://127.0.0.1:8050
```

To use it with an agent, copy the `dashboard-builder/` folder into the agent's skills folder
(for example `.claude/skills/dashboard-builder/`) and ask: *"Here is loans_sample.csv. Build a dashboard
showing monthly disbursement trend, NPL % by branch, the top 10 borrowers, with a filter for product type."*

## The whole process, step by step

### 1. How the skill works (what the agent does when a user asks for a dashboard)

The agent follows [`SKILL.md`](dashboard-builder/SKILL.md). The key design decision: the agent does **not** write
dashboard code from scratch. It fills in a small `config.json` and a tested template turns it into the app, which
keeps results consistent even with small local models.

| Step | What happens | Script / file |
|---|---|---|
| 1. Prepare | Check Python and libraries are installed | `scripts/check_env.py` |
| 2. Clarify | Ask one short question only if blocked (for example how "NPL" is defined) | - |
| 3. Profile | Read the data: column types, missing values, sample rows, warnings; draft a config | `scripts/profile_data.py` |
| 4. Choose charts | Pick a chart type that fits each question (trend -> line, top N -> ranked bars, ...) | table in `SKILL.md` |
| 5. Build | Write `config.json` (KPIs, charts, filters), validate it, assemble the app from the template | `scripts/build_app.py`, `templates/` |
| 6. Verify and run | Check every chart builds, the server starts, a filter responds, no network calls, no log errors; then start it | `scripts/check_app.py` |
| 7. Report | Tell the user the address, what each chart shows, assumptions, and data problems found | - |
| 8. Follow-ups | "Add a chart", "filter by region": edit `config.json` only, rebuild, re-check | - |

Safety rules built into the skill: the user's data file is never modified, text inside the data is treated as
untrusted (never followed as instructions), the dashboard makes no external network calls, and the agent must not
claim anything it did not verify.

### 2. How it was tested

1. Installed the dependencies in an isolated environment (`requirements.txt`).
2. Ran the skill's pipeline (`profile_data.py` -> `build_app.py` -> `check_app.py`) on two datasets:
   `loans_sample.csv` (loan portfolio: trend, NPL % by branch, top borrowers, histogram) and `taxis.csv`
   (taxi trips: daily line, pie, box, scatter, heatmap, table).
3. Started each generated dashboard and opened it in a browser. Checked that it renders without console errors,
   used the filters (product type, date range), and compared the KPI numbers on screen with numbers computed
   separately with pandas. Checked that the page makes no requests outside `127.0.0.1`.
4. Fixed the two bugs this found (a number suffix that was 10x too small, for example 119,125 shown as "11.91K",
   and "top N" bars drawn smallest-first), rebuilt, re-ran the checks and re-verified in the browser.

The results table, and what was **not** tested (other browsers, other agent tools, `.xlsx`/`.json` inputs, large
files), are in the ["Tested with"](dashboard-builder/README.md#tested-with) section of the skill's README.

### 3. Why `datasets/` and `test-results/` are in this repository

They are **not** part of the skill. The skill is the `dashboard-builder/` folder alone, and it works on whatever
data file the user gives it. They are included so the work can be checked:

- `datasets/loans_sample.csv`, `datasets/taxis.csv`: the exact files used in the tests above, so anyone can
  reproduce them with the quick start. `datasets/make_sample_loans.py` is the script that generated the loans sample.
- `test-results/`: screenshots of the generated dashboards from the browser test
  - `loans-initial.png`: loans dashboard on first load (before the fixes: the top-10 bars are smallest-first).
  - `loans-housing.png`: loans dashboard after filtering product type to Housing (609 rows).
  - `loans-fixed.png`: loans dashboard after the bar-order fix (largest borrower at the top).
  - `taxi-initial.png`: taxi dashboard on first load, **before** the number-suffix fix, so "Total revenue" shows
    the wrong "11.91K USD". After the fix it shows the correct 119.12K USD.

### 4. How to try it yourself

Use the quick start above, or install the `dashboard-builder/` folder into your agent tool's skills folder and
ask for a dashboard in plain language. Full instructions are in [`dashboard-builder/README.md`](dashboard-builder/README.md).
