#!/usr/bin/env python
"""Validate a dashboard config and assemble a runnable app folder from the template.

Usage:
  python scripts/build_app.py --data DATA_FILE --config config.json [--out dashboard_app] [--sheet NAME] [--force]

The data file is only READ; a copy is placed in <out>/data/. Exit code 0 = built, 2 = problem
(the messages say exactly what to fix).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))

from dbutil import load_table, prepare, validate_config  # noqa: E402


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="dashboard_app")
    ap.add_argument("--sheet", help="sheet name or number for .xlsx files")
    ap.add_argument("--force", action="store_true", help="overwrite files in a non-empty output folder")
    a = ap.parse_args()

    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: config file not found: {a.config}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print(f"ERROR: {a.config} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}", file=sys.stderr)
        return 2

    sheet = a.sheet if a.sheet is not None else cfg.get("sheet")
    if isinstance(sheet, str) and sheet.isdigit():
        sheet = int(sheet)
    try:
        raw = load_table(a.data, sheet)
    except Exception as e:
        print(f"ERROR: could not read data '{a.data}': {e}", file=sys.stderr)
        return 2
    df, kinds, _notes = prepare(raw)

    errors, warns = validate_config(cfg, df, kinds)
    for w in warns:
        print(f"WARNING: {w}")
    if errors:
        print(f"\n{len(errors)} problem(s) in {a.config}:")
        for e in errors:
            print(f"  - {e}")
        print("\nColumns in the data: " + ", ".join(f"{c} [{kinds[c]}]" for c in df.columns))
        print("See templates/CONFIG_REFERENCE.md and templates/config.example.json, fix the config, and re-run.")
        return 2

    out = Path(a.out)
    src = Path(a.data)
    if out.exists() and any(out.iterdir()) and not a.force:
        print(f"ERROR: '{out}' already exists and is not empty. Use --force to overwrite the app files, "
              f"or choose another --out.", file=sys.stderr)
        return 2
    if out.resolve() in (SKILL, HERE, SKILL / "templates"):
        print("ERROR: choose an --out folder outside the skill folder.", file=sys.stderr)
        return 2

    (out / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SKILL / "templates" / "app.py", out / "app.py")
    shutil.copytree(SKILL / "templates" / "assets", out / "assets", dirs_exist_ok=True)
    shutil.copy2(HERE / "dbutil.py", out / "dbutil.py")
    shutil.copy2(SKILL / "requirements.txt", out / "requirements.txt")
    dst = out / "data" / src.name
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)           # copy: the original file is never touched

    final = {k: v for k, v in cfg.items() if not k.startswith("_")}
    final["data_file"] = f"data/{src.name}"
    if sheet is not None:
        final["sheet"] = sheet
    (out / "config.json").write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Built dashboard app in '{out}' ({len(final['charts'])} charts, {len(final['kpis'])} KPIs, "
          f"{len(final['filters'])} filters).")
    print(f"Next:  python scripts/check_app.py {out}")
    print(f"Run:   python {Path(a.out) / 'app.py'} --port 8050")
    return 0


if __name__ == "__main__":
    sys.exit(main())
