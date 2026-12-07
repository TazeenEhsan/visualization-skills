# Dashboard Builder: a portable agent skill

CSE 628: Data Visualization, Daffodil International University. Instructor: Sadat Hasan.
Group members: Tazeen Ehsan Teebro (261-25-011), Md. Abdur Razzak (261-25-012), Farjana Nasrin (261-25-014),
Anika Tahsin Prova (252-25-016), Md Jubaier Hasan Emon (261-25-029).

An [Agent Skill](https://agentskills.io) (open `SKILL.md` format) that lets an AI coding agent turn a
**plain-language request + a dataset** (CSV, TSV, Excel, JSON) into a **working, interactive Python dashboard**
(Plotly Dash) with KPI cards, charts and filters.

> This is the short readme that travels with the skill. The full documentation, screenshots of the output and the
> test results are in the **top-level [README.md](../README.md)** of the repository.

## Install

1. Copy this whole `dashboard-builder/` folder into your agent tool's skills folder, for example
   `.claude/skills/dashboard-builder/` (Claude Code), `.opencode/skills/dashboard-builder/` (OpenCode) or
   `.agents/skills/dashboard-builder/` (Codex). If the tool has no skill loader, give the agent the contents of
   `SKILL.md` as its instructions and let it run shell commands in this folder.
2. Install the Python requirements (Python 3.9+):
   `python -m pip install -r requirements.txt`
   (On Debian/Ubuntu, if pip reports an "externally managed" environment, create a virtual environment first.)

## Use

Give the agent a data file and ask in plain language, for example:

> *"Here is loans.csv. Build a dashboard showing monthly disbursement trend, NPL % by branch, the top 10
> borrowers, with a filter for product type."*

The agent profiles the data, picks charts, builds the app from the template, verifies it, and gives you an address
(normally http://127.0.0.1:8050). Ask for changes the same way: *"add a pie of product types"*.

## Files

```text
SKILL.md               the skill: trigger description, workflow, rules (short on purpose)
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
  CONFIG_REFERENCE.md  every config field on one page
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

## Safety

The input file is never modified. Text inside the data is treated as untrusted. The dashboard makes no external
network calls and listens on `127.0.0.1` only.
