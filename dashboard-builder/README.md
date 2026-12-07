# Dashboard Builder: a portable agent skill

**CSE 628: Data Visualization, Daffodil International University. Instructor: Sadat Hasan**

An [Agent Skill](https://agentskills.io) (open `SKILL.md` format) that lets an AI coding agent turn a
**plain-language request + a dataset** into a **working, interactive Python dashboard** (Plotly Dash).

## Group members

| Name | ID |
|---|---|
| Tazeen Ehsan Teebro | 2621-25-011 |
| *(more members to be added)* | |

---

## What it does

You give the agent a data file and say what you want to see:

> *"Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, the top 10
> borrowers, with a filter for product type."*

The agent, following `SKILL.md`, will:

1. **Clarify** only what blocks it (for example how "NPL" is defined).
2. **Profile** the data: column types, missing values, sample rows (`scripts/profile_data.py`).
3. **Choose charts** that fit each question (trend -> line, top N -> ranked bars, share -> pie, ...).
4. **Generate** the app from a tested template plus a small `config.json` (`scripts/build_app.py`).
   Using a template instead of free-form code is what keeps results consistent, even with small local models.
5. **Run and verify** it without a browser: every chart builds, the server starts, a filter callback
   responds, and nothing reaches out to the network (`scripts/check_app.py`).
6. **Report back** with the address, what each chart shows, assumptions, and data problems it found.

Later you can keep asking: *"add a weekly view"*, *"also filter by region"*, *"replace the pie with a bar"*.
The agent edits the config, rebuilds, re-checks, and reports.

### What the generated dashboard contains

- **KPI cards** (totals, averages, rates, counts)
- **9 chart types**: line, bar, horizontal bar, pie/donut, scatter, histogram, box, heatmap, table
- **Interactive filters**: multi-select dropdowns, range sliders, date-range pickers. All charts and KPIs update together.
- Titles, axis labels and units on every chart, consistent colour palette, one y-axis per chart
- **Missing values handled visibly**: ignored in sums/averages, shown as "(missing)" for categories,
  each chart notes how many rows it left out, and a "Data quality" panel lists missing counts
- Works with **CSV, TSV, Excel (.xlsx, any sheet), JSON**

### Safety and portability

- **Read-only on your data**: the input file is never modified (the app uses a copy).
- Data content is treated as **untrusted** (instructions inside cells are ignored; no `eval`/`exec` of data).
- The dashboard makes **no external network calls** and listens on `127.0.0.1` (this computer only) by default.
- **Harness-agnostic**: `SKILL.md` names no tool of any particular agent. It only uses Python and shell
  commands with relative paths, and works on Linux, macOS and Windows.

---

## How to use

### 1. Install the skill into your agent tool

Copy this whole `dashboard-builder/` folder into the place your agent tool loads skills from.
Typical locations (check your tool's documentation for the exact path in your version):

| Agent tool | Skills folder (project or user level) |
|---|---|
| Claude Code | `.claude/skills/dashboard-builder/` or `~/.claude/skills/dashboard-builder/` |
| OpenCode | `.opencode/skills/dashboard-builder/` (it also reads `.claude/skills/`) |
| Codex | `.agents/skills/dashboard-builder/` or `~/.codex/skills/dashboard-builder/` |
| LM Studio (Bionic) and others | follow that tool's skills / instructions documentation. If it has no skill loader, give the agent the contents of `SKILL.md` as its instructions and make sure it can run shell commands in this folder |

The agent needs permission to run `python` commands and to read the folder containing your data.

### 2. Install Python requirements (once)

Python 3.9 or newer. Then:

```bash
python -m pip install -r dashboard-builder/requirements.txt
```

(On Debian/Ubuntu, if pip says the environment is "externally managed", create a virtual environment first:
`python3 -m venv .venv`, then activate it: `source .venv/bin/activate` on Linux/macOS, `.venv\Scripts\activate` on Windows.)
The agent can check this for you with `python scripts/check_env.py`.

### 3. Ask for a dashboard

Put your data file where the agent can reach it and ask in plain language. Example prompts:

- *"Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, the top 10 borrowers, with a filter for product type."*
- *"Make an interactive dashboard from sales.xlsx: revenue by month, best-selling products, a region filter."*
- *"Visualize this data: show me what's interesting."* (the agent profiles the data and proposes charts)

### 4. Open the dashboard

The agent prints an address, normally **http://127.0.0.1:8050**. Open it in any browser.
To start it again later:

```bash
python dashboard_app/app.py --port 8050
```

### 5. Keep going

Ask for changes in plain language: *"add a pie of product types"*, *"make the trend weekly"*, *"filter by branch too"*.

### Using a spreadsheet you have open (Excel / Google Sheets)

The skill works on a **file**. If your data is open in a spreadsheet in your browser or in Excel:

1. Export it: **File -> Download -> Comma-separated values (.csv)** (Google Sheets) or
   **File -> Save As -> CSV / .xlsx** (Excel).
2. Tell the agent where the file is, or paste its path, and describe the dashboard you want.

This needs an agent that can run shell/Python commands on your computer (a coding agent or desktop agent).
A browser-only assistant that cannot run commands cannot execute the scripts.

---

## Folder structure

```text
dashboard-builder/
  SKILL.md               the skill: trigger description, workflow, rules (short on purpose)
  README.md              this file
  requirements.txt       Python dependencies
  scripts/
    check_env.py         is Python + are the libraries ready?
    profile_data.py      profile a data file (columns, types, missing values, samples) + draft config
    build_app.py         validate config.json, assemble the app from the template
    check_app.py         verify the generated app starts and works, with no errors
    dbutil.py            shared helpers (loading, type inference, config validation)
  templates/
    app.py               the reusable Dash dashboard template
    assets/style.css     local styles (no external fonts or files)
    config.example.json  a complete example config
    CONFIG_REFERENCE.md  every config field in one page
```

## Run the scripts by hand (without an agent)

```bash
python scripts/check_env.py
python scripts/profile_data.py data.csv --suggest-config config.json
# edit config.json, then:
python scripts/build_app.py --data data.csv --config config.json --out dashboard_app
python scripts/check_app.py dashboard_app
python dashboard_app/app.py --port 8050
```

## Limitations

- One data table per dashboard (pick a sheet with `--sheet`). Joins across files are not supported.
- Filters are one table-wide set; there are no cross-chart click-to-filter interactions.
- It reads the whole file into memory, so it suits files up to a few hundred thousand rows.
- Date text is parsed automatically; ambiguous formats such as 03/04/2024 are read month-first.

## Tested with

Test date: 2026-12-07. Linux, Python 3.12, dash 4.5.2, plotly 7.2.0, pandas 3.1.2.

| Dataset | Dashboard | `check_app.py` | Browser test (Chromium driven by Playwright) |
|---|---|---|---|
| `loans_sample.csv` (3,200 rows) | 4 KPIs, line / bar / hbar / histogram, 3 filters | CHECK PASSED | Rendered with no console errors. Product-type filter (Housing) and date filter (from 2024-01-01) gave 609 and 212 rows; the KPI values matched figures computed separately with pandas. "Data quality" panel opens and lists missing values. |
| `taxis.csv` (6,433 rows) | 4 KPIs, line / pie / box / scatter / heatmap / table, 4 filters | CHECK PASSED | All 6 chart types rendered with no console errors; KPI values checked against pandas. No requests to any host other than 127.0.0.1. |

Bugs found by this browser test and fixed: the "K" number suffix was 10x too small (119,125 showed as "11.91K"),
and horizontal "top N" bars were drawn smallest-first instead of largest at the top.

Not tested: Firefox/Safari, a real agent loading this skill through its own skill loader (the steps in `SKILL.md`
were followed by hand with the scripts), `.xlsx` and `.json` inputs, other agent tools or local models, and
datasets above a few thousand rows.
