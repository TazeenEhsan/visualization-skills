# visualization-skills: Dashboard Builder

**CSE 628: Data Visualization, Daffodil International University. Instructor: Sadat Hasan**

## Group members

| Name | ID |
|---|---|
| Tazeen Ehsan Teebro | 2621-25-011 |

---

## What this is

**`dashboard-builder`** is a portable [Agent Skill](https://agentskills.io) (open `SKILL.md` format). It lets an AI
coding agent turn a **plain-language request + a dataset** (CSV, TSV, Excel, JSON) into a **working, interactive
Python dashboard** (Plotly Dash) with KPI cards, charts and filters.

You give the agent a data file and say what you want to see:

> *"Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, the top 10
> borrowers, with a filter for product type."*

The agent follows [`dashboard-builder/SKILL.md`](dashboard-builder/SKILL.md) and hands back a running dashboard.
Afterwards you can keep asking: *"add a weekly view"*, *"also filter by region"*, *"replace the pie with a bar"*.

### What it produces (real output from the test run)

Loans dashboard, generated from the request above ([`datasets/loans_sample.csv`](datasets/loans_sample.csv)):

![Loans dashboard](test-results/loans-final.png)

Taxi dashboard, showing the other chart types: line, pie, box, scatter, heatmap and table
([`datasets/taxis.csv`](datasets/taxis.csv)):

![Taxi dashboard](test-results/taxi-final.png)

---

## How the skill works (the process the agent follows)

The key design decision: the agent does **not** write dashboard code from scratch. It fills in a small
`config.json`, and a tested template turns it into the app. Using a template instead of free-form code is what keeps
results consistent, even with small local models.

| Step | What happens | Script / file |
|---|---|---|
| 1. Prepare | Check Python and the libraries are installed | `scripts/check_env.py` |
| 2. Clarify | Ask one short question only if blocked (for example how "NPL" is defined) | - |
| 3. Profile | Read the data: column types, missing values, sample rows, warnings; draft a config | `scripts/profile_data.py` |
| 4. Choose charts | Pick a chart type that fits each question (trend -> line, top N -> ranked bars, share -> pie, ...) | table in `SKILL.md` |
| 5. Build | Write `config.json` (KPIs, charts, filters), validate it, assemble the app from the template | `scripts/build_app.py`, `templates/` |
| 6. Verify and run | Check every chart builds, the server starts, a filter responds, no network calls, no log errors; then start it | `scripts/check_app.py` |
| 7. Report | Tell the user the address, what each chart shows, assumptions made, and data problems found | - |
| 8. Follow-ups | "Add a chart", "filter by region": edit `config.json` only, rebuild, re-check | - |

### What the generated dashboard contains

- **KPI cards** (totals, averages, rates, counts)
- **9 chart types**: line, bar, horizontal bar, pie/donut, scatter, histogram, box, heatmap, table
- **Interactive filters**: multi-select dropdowns, range sliders, date-range pickers. All charts and KPIs update together.
- Titles, axis labels and units on every chart, a consistent colour palette, one y-axis per chart
- **Missing values handled visibly**: ignored in sums/averages, shown as "(missing)" for categories, each chart
  notes how many rows it left out, and a "Data quality" panel lists missing counts
- Works with **CSV, TSV, Excel (.xlsx, any sheet), JSON**

### Safety and portability

- **Read-only on your data**: the input file is never modified (the app uses a copy).
- Data content is treated as **untrusted**: instructions inside cells are ignored; no `eval`/`exec` of data.
- The dashboard makes **no external network calls** and listens on `127.0.0.1` (this computer only) by default.
- The agent must not claim anything it did not verify; it reports check results exactly as printed.
- **Harness-agnostic**: `SKILL.md` names no tool of any particular agent. It only uses Python and shell commands with
  relative paths, and works on Linux, macOS and Windows.

---

## What is in this repository

```text
README.md                     this file (start here)
dashboard-builder/            THE SKILL: this folder is what you install into an agent
  SKILL.md                    trigger description, workflow and rules for the agent
  README.md                   short readme that travels with the skill
  requirements.txt            Python dependencies
  scripts/
    check_env.py              is Python + are the libraries ready?
    profile_data.py           profile a data file (columns, types, missing values, samples) + draft config
    build_app.py              validate config.json, assemble the app from the template
    check_app.py              verify the generated app starts and works, with no errors
    dbutil.py                 shared helpers (loading, type inference, config validation)
  templates/
    app.py                    the reusable Dash dashboard template
    assets/style.css          local styles (no external fonts or files)
    config.example.json       a complete example config
    CONFIG_REFERENCE.md       every config field on one page
datasets/                     sample data used for testing (not part of the skill)
  loans_sample.csv            3,200 synthetic loans
  make_sample_loans.py        the script that generated loans_sample.csv
  taxis.csv                   6,433 taxi trips (used to exercise the other chart types)
test-results/                 screenshots of the generated dashboards (not part of the skill); loans-final.png and
                              taxi-final.png are the final output, the other three are from before bug fixes
```

`datasets/` and `test-results/` are **not** part of the skill, which works on whatever data file the user gives it.
They are here so the work can be checked: the datasets let anyone reproduce the tests, and the screenshots are the
evidence that the generated dashboards were opened in a browser and worked.

---

## How to use it

### 1. Install the skill into your agent tool

Copy the whole `dashboard-builder/` folder into the place your agent tool loads skills from.
Typical locations (check your tool's documentation for the exact path in your version):

| Agent tool | Skills folder (project or user level) |
|---|---|
| Claude Code | `.claude/skills/dashboard-builder/` or `~/.claude/skills/dashboard-builder/` |
| OpenCode | `.opencode/skills/dashboard-builder/` (it also reads `.claude/skills/`) |
| Codex | `.agents/skills/dashboard-builder/` or `~/.codex/skills/dashboard-builder/` |
| LM Studio (Bionic) and others | follow that tool's skills / instructions documentation. If it has no skill loader, give the agent the contents of `SKILL.md` as its instructions and make sure it can run shell commands in the skill folder |

The agent needs permission to run `python` commands and to read the folder containing your data.

### 2. Install the Python requirements (once)

Python 3.9 or newer, then:

```bash
python -m pip install -r dashboard-builder/requirements.txt
```

On Debian/Ubuntu, if pip says the environment is "externally managed", create a virtual environment first:
`python3 -m venv .venv`, then activate it (`source .venv/bin/activate` on Linux/macOS,
`.venv\Scripts\activate` on Windows). The agent can check this for you with `python scripts/check_env.py`.

### 3. Ask for a dashboard

Put your data file where the agent can reach it and ask in plain language. Example prompts:

- *"Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, the top 10 borrowers, with a filter for product type."*
- *"Make an interactive dashboard from sales.xlsx: revenue by month, best-selling products, a region filter."*
- *"Visualize this data: show me what's interesting."* (the agent profiles the data and proposes charts)

### 4. Open the dashboard

The agent prints an address, normally **http://127.0.0.1:8050**. Open it in any browser. To start it again later:
`python dashboard_app/app.py --port 8050`. Then keep going in plain language:
*"add a pie of product types"*, *"make the trend weekly"*, *"filter by branch too"*.

### Using a spreadsheet you have open (Excel / Google Sheets)

The skill works on a **file**. Export the sheet first: **File -> Download -> Comma-separated values (.csv)**
(Google Sheets) or **File -> Save As -> CSV / .xlsx** (Excel), then tell the agent where the file is.
This needs an agent that can run shell/Python commands on your computer; a browser-only assistant cannot.

### Try it by hand (without an agent)

This reproduces what the agent does, using the sample data in this repository:

```bash
python -m pip install -r dashboard-builder/requirements.txt
cd dashboard-builder
python scripts/check_env.py
python scripts/profile_data.py ../datasets/loans_sample.csv --suggest-config config.json
python scripts/build_app.py --data ../datasets/loans_sample.csv --config templates/config.example.json --out dashboard_app
python scripts/check_app.py dashboard_app
python dashboard_app/app.py --port 8050      # then open http://127.0.0.1:8050
```

With your own data, replace the data path and edit `config.json` (fields are in
[`templates/CONFIG_REFERENCE.md`](dashboard-builder/templates/CONFIG_REFERENCE.md)) instead of using the example config.

---

## Limitations

- One data table per dashboard (pick a sheet with `--sheet`). Joins across files are not supported.
- Filters are one table-wide set; there are no cross-chart click-to-filter interactions.
- It reads the whole file into memory, so it suits files up to a few hundred thousand rows.
- Date text is parsed automatically; ambiguous formats such as 03/04/2024 are read month-first.
