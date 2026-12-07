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

## Test results

Both sample datasets were built, verified with `check_app.py`, and opened in a browser: the filters, KPI values
and all chart types were checked. Details and limits of the testing are in the
["Tested with"](dashboard-builder/README.md#tested-with) section.
