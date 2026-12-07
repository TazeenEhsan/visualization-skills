"""Shared helpers for the dashboard-builder skill (pure pandas, no network).

- load_table():      read csv / tsv / txt / xlsx / json into a DataFrame (read-only).
- prepare():         clean + infer a "kind" for every column (in memory only).
- validate_config(): check a dashboard config against the data, with helpful messages.
- suggest_config():  build a sensible draft config from the data profile.

Nothing here ever writes to, or modifies, the user's input file.
"""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SUPPORTED_EXT = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".json"}
MAX_CATEGORICAL = 50          # a text column with <= this many distinct values is "categorical"
MAX_COLOR_GROUPS = 8          # categorical colour slots; the rest fold into "Other"
CHART_TYPES = ["line", "bar", "hbar", "pie", "scatter", "histogram", "box", "heatmap", "table"]
AGGS = ["count", "sum", "mean", "median", "min", "max", "nunique", "rate", "ratio_pct"]
NUMERIC_AGGS = {"sum", "mean", "median", "min", "max"}
TIME_FREQS = ["D", "W", "M", "Q", "Y"]
GROUPABLE = {"categorical", "text", "id", "boolean", "numeric"}
BOOL_WORDS = {"true", "false", "yes", "no", "y", "n", "t", "f", "0", "1"}


# --------------------------------------------------------------------------- loading
def load_table(path, sheet=None) -> pd.DataFrame:
    """Read a data file. Read-only: the file is never modified.
    `sheet` (name or 0-based number) only applies to .xlsx/.xls files; default is the first sheet."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Data file not found: {p}")
    ext = p.suffix.lower()
    if ext not in SUPPORTED_EXT:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXT))}")
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(p, sheet_name=0 if sheet is None else sheet)
    elif ext == ".json":
        df = pd.read_json(p)
    else:
        df = None
        last_err = None
        for enc in ("utf-8-sig", "latin-1"):
            try:
                kw = {"encoding": enc}
                if ext == ".tsv":
                    kw.update(sep="\t", low_memory=False)
                elif ext == ".txt":
                    kw.update(sep=None, engine="python")
                else:
                    kw.update(low_memory=False)
                df = pd.read_csv(p, **kw)
                break
            except UnicodeDecodeError as e:  # try the next encoding
                last_err = e
        if df is None:
            raise ValueError(f"Could not decode {p}: {last_err}")
    # tidy column names (in memory only) and make them unique
    seen, names = {}, []
    for c in df.columns:
        c = re.sub(r"\s+", " ", str(c)).strip() or "unnamed"
        seen[c] = seen.get(c, 0) + 1
        names.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    df.columns = names
    return df


# --------------------------------------------------------------------------- type inference
def _id_name(name: str) -> bool:
    n = name.lower()
    return bool(re.search(r"(^|[^a-z])id$|^id([^a-z]|$)|uuid|guid", n))


def _numeric_kind(name, s, nn) -> str:
    if nn.nunique() <= 2 and set(nn.unique()) <= {0, 1, 0.0, 1.0}:
        return "boolean"
    integer_valued = bool((nn % 1 == 0).all())
    unique_ratio = nn.nunique() / max(len(nn), 1)
    if integer_valued and len(nn) >= 20:
        if _id_name(name) and unique_ratio > 0.9:
            return "id"
        if unique_ratio == 1 and nn.is_monotonic_increasing and (nn.diff().dropna() == 1).all():
            return "id"
    return "numeric"


def _infer(name, s):
    """Return (kind, converted_series, note_or_None)."""
    if pd.api.types.is_bool_dtype(s):
        return ("boolean" if s.notna().any() else "empty"), s, None
    if pd.api.types.is_datetime64_any_dtype(s):
        if getattr(s.dt, "tz", None) is not None:
            s = s.dt.tz_localize(None)
        return ("datetime" if s.notna().any() else "empty"), s, None
    if pd.api.types.is_numeric_dtype(s):
        nn = s.dropna()
        if nn.empty:
            return "empty", s, None
        return _numeric_kind(name, s, nn), s, None

    # ---- text-like column: normalise blanks, then try numbers, dates, booleans
    st = s.astype("string").str.strip()
    st = st.where((st != "").fillna(True), pd.NA)
    s = st.astype(object).where(st.notna(), np.nan)
    nn_str = st.dropna().astype(str)
    if nn_str.empty:
        return "empty", s, None

    # numbers stored as text ("1,200", "$5", "12%")
    cleaned = st.str.replace(r"[,$€£৳%]", "", regex=True).str.strip()
    num = pd.to_numeric(cleaned, errors="coerce")
    ok_ratio = num[st.notna()].notna().mean()
    if ok_ratio >= 0.95 and not nn_str.str.match(r"^[-+]?0\d").any():
        bad = int((num.isna() & st.notna()).sum())
        note = f"column '{name}': read as numbers; {bad} non-numeric value(s) treated as missing" if bad else None
        nn = num.dropna()
        return _numeric_kind(name, num, nn), num.astype(float), note

    # dates stored as text
    sample = nn_str.head(500)
    if (sample.str.contains(r"\d").all() and sample.str.len().mean() >= 6
            and sample.str.contains(r"[-/:.]").mean() > 0.9):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(sample, errors="coerce", format="mixed", utc=True)
                if parsed.notna().mean() >= 0.95:
                    full = pd.to_datetime(s, errors="coerce", format="mixed", utc=True).dt.tz_localize(None)
                    bad = int((full.isna() & s.notna()).sum())
                    note = f"column '{name}': read as dates; {bad} unparseable value(s) treated as missing" if bad else None
                    return "datetime", full, note
        except (ValueError, TypeError, OverflowError):
            pass

    lower = set(nn_str.str.lower().unique())
    if lower <= BOOL_WORDS and len(lower) <= 2:
        return "boolean", s, None

    n, n_unique = len(nn_str), nn_str.nunique()
    ratio = n_unique / n
    if _id_name(name) and ratio > 0.9:
        return "id", s, None
    if n_unique <= MAX_CATEGORICAL and (n_unique <= 0.5 * n or n < 30):
        return "categorical", s, None
    if ratio == 1 and n >= 20 and not nn_str.str.contains(r"\s").any():
        return "id", s, None
    return "text", s, None


def prepare(df: pd.DataFrame):
    """Return (clean_df, kinds, notes). `df` itself is left untouched."""
    cols, kinds, notes = {}, {}, []
    for c in df.columns:
        kind, series, note = _infer(c, df[c])
        cols[c], kinds[c] = series, kind
        if note:
            notes.append(note)
    return pd.DataFrame(cols, index=df.index), kinds, notes


# --------------------------------------------------------------------------- config helpers
def normalize_config(cfg: dict) -> dict:
    """Fill defaults and accept shorthand (a filter given as just a column name)."""
    cfg = dict(cfg)
    cfg["filters"] = [{"column": f} if isinstance(f, str) else dict(f) for f in cfg.get("filters", [])]
    cfg["kpis"] = list(cfg.get("kpis", []))
    cfg["charts"] = list(cfg.get("charts", []))
    return cfg


def _is_num(df, col) -> bool:
    return pd.api.types.is_numeric_dtype(df[col])


def validate_config(cfg: dict, df: pd.DataFrame, kinds: dict):
    """Return (errors, warnings). Errors must be fixed before the app can be built."""
    cfg = normalize_config(cfg)
    errors, warns = [], []
    cols = list(df.columns)
    avail = ", ".join(f"{c} [{kinds[c]}]" for c in cols)

    def need_col(name, where, numeric=False, kinds_ok=None):
        if not name or not isinstance(name, str):
            errors.append(f"{where}: a column name is required.")
            return False
        if name not in kinds:
            errors.append(f"{where}: column '{name}' does not exist. Available columns: {avail}")
            return False
        if numeric and not _is_num(df, name):
            errors.append(f"{where}: column '{name}' is {kinds[name]}, but a numeric column is required.")
            return False
        if kinds_ok and kinds[name] not in kinds_ok:
            errors.append(f"{where}: column '{name}' is {kinds[name]}; allowed: {', '.join(sorted(kinds_ok))}.")
            return False
        return True

    def check_metric(m, where):
        if not isinstance(m, dict):
            errors.append(f'{where}: a metric is an object like {{"agg": "sum", "column": "amount"}}.')
            return
        agg = m.get("agg")
        if agg not in AGGS:
            errors.append(f"{where}: agg '{agg}' is invalid. Use one of: {', '.join(AGGS)}.")
        elif agg in NUMERIC_AGGS:
            need_col(m.get("column"), f"{where}.column", numeric=True)
        elif agg in ("nunique", "rate"):
            need_col(m.get("column"), f"{where}.column")
        elif agg == "ratio_pct":
            need_col(m.get("numerator"), f"{where}.numerator", numeric=True)
            need_col(m.get("denominator"), f"{where}.denominator", numeric=True)
        if agg == "rate" and "values" in m and not isinstance(m["values"], list):
            errors.append(f'{where}.values must be a list, e.g. ["NPL"].')

    # ---- KPIs
    if len(cfg["kpis"]) < 2:
        errors.append("kpis: define at least 2 KPI cards (3-4 is better).")
    for i, k in enumerate(cfg["kpis"]):
        w = f"kpis[{i}]"
        if not isinstance(k, dict) or "metric" not in k:
            errors.append(f'{w}: expected {{"label": "...", "metric": {{...}}}}.')
            continue
        if not k.get("label"):
            errors.append(f"{w}: a label is required.")
        check_metric(k["metric"], f"{w}.metric")

    # ---- charts
    if not cfg["charts"]:
        errors.append("charts: define at least one chart.")
    seen_types = set()
    for i, c in enumerate(cfg["charts"]):
        w = f"charts[{i}]"
        if not isinstance(c, dict):
            errors.append(f"{w}: must be an object.")
            continue
        t = c.get("type")
        if t not in CHART_TYPES:
            errors.append(f"{w}: type '{t}' is invalid. Use one of: {', '.join(CHART_TYPES)}.")
            continue
        seen_types.add(t)
        if not c.get("title"):
            errors.append(f"{w}: a title is required (say what the chart shows).")
        if c.get("top_n") is not None and not (isinstance(c["top_n"], int) and c["top_n"] > 0):
            errors.append(f"{w}.top_n must be a positive whole number.")
        if c.get("color"):
            if need_col(c["color"], f"{w}.color", kinds_ok={"categorical", "boolean", "text", "id"}):
                if df[c["color"]].nunique() > MAX_COLOR_GROUPS:
                    warns.append(f"{w}: colour column '{c['color']}' has more than {MAX_COLOR_GROUPS} values; "
                                 f"the rarest are grouped as 'Other'.")
        if t == "line":
            need_col(c.get("x"), f"{w}.x", kinds_ok={"datetime"})
            check_metric(c.get("y"), f"{w}.y")
            if c.get("time_freq", "M") not in TIME_FREQS:
                errors.append(f"{w}.time_freq must be one of {', '.join(TIME_FREQS)} (day, week, month, quarter, year).")
        elif t in ("bar", "hbar", "pie"):
            need_col(c.get("x"), f"{w}.x", kinds_ok=GROUPABLE)
            check_metric(c.get("y"), f"{w}.y")
            y = c.get("y")
            if t == "pie" and isinstance(y, dict) and y.get("agg") not in ("count", "sum"):
                errors.append(f"{w}: a pie chart only makes sense for parts of a whole - use agg 'count' or 'sum'.")
            if t == "pie" and c.get("color"):
                warns.append(f"{w}: 'color' is ignored for pie charts.")
        elif t == "scatter":
            need_col(c.get("x"), f"{w}.x", numeric=True)
            need_col(c.get("y"), f"{w}.y", numeric=True)
            if c.get("size"):
                need_col(c["size"], f"{w}.size", numeric=True)
        elif t == "histogram":
            need_col(c.get("x"), f"{w}.x", numeric=True)
        elif t == "box":
            need_col(c.get("y"), f"{w}.y", numeric=True)
            if c.get("x"):
                need_col(c["x"], f"{w}.x", kinds_ok=GROUPABLE)
        elif t == "heatmap":
            need_col(c.get("x"), f"{w}.x", kinds_ok=GROUPABLE)
            need_col(c.get("y"), f"{w}.y", kinds_ok=GROUPABLE)
            check_metric(c.get("value"), f"{w}.value")
        elif t == "table":
            need_col(c.get("x"), f"{w}.x", kinds_ok=GROUPABLE)
            ms = c.get("metrics")
            if not isinstance(ms, list) or not ms:
                errors.append(f"{w}.metrics: a non-empty list of metrics is required.")
            else:
                for j, m in enumerate(ms):
                    check_metric(m, f"{w}.metrics[{j}]")
    if len(seen_types) < 3:
        errors.append(f"charts: use at least 3 different chart types (currently {len(seen_types)}: "
                      f"{', '.join(sorted(seen_types)) or 'none'}).")

    # ---- filters
    filterable = [c for c in cols if kinds[c] in ("categorical", "boolean", "numeric", "datetime")]
    if not cfg["filters"]:
        (errors if filterable else warns).append(
            "filters: define at least 1 interactive filter" + (f" (e.g. on '{filterable[0]}')." if filterable else "."))
    for i, f in enumerate(cfg["filters"]):
        w = f"filters[{i}]"
        if need_col(f.get("column"), f"{w}.column", kinds_ok={"categorical", "boolean", "numeric", "datetime"}):
            if kinds[f["column"]] in ("numeric", "datetime") and df[f["column"]].nunique() < 2:
                errors.append(f"{w}: column '{f['column']}' has a single value, so a filter is useless.")
    return errors, warns


# --------------------------------------------------------------------------- draft config
def _nice(name: str) -> str:
    return re.sub(r"[_\s]+", " ", name).strip().capitalize()


def suggest_config(df, kinds, data_file: str, title: str | None = None) -> dict:
    """A reasonable starting point. The agent must edit it to match the user's request."""
    cols = list(df.columns)
    measures = [c for c in cols if kinds[c] == "numeric"]
    dims = sorted([c for c in cols if kinds[c] == "categorical" and df[c].nunique() >= 2],
                  key=lambda c: df[c].nunique())
    ranked = [c for c in cols if kinds[c] in ("text", "id")]
    dates = [c for c in cols if kinds[c] == "datetime"]
    m1 = measures[0] if measures else None
    m2 = measures[1] if len(measures) > 1 else None
    total = {"agg": "sum", "column": m1} if m1 else {"agg": "count"}

    kpis = [{"label": "Rows", "metric": {"agg": "count"}}]
    if m1:
        kpis += [{"label": f"Total {_nice(m1).lower()}", "metric": {"agg": "sum", "column": m1}},
                 {"label": f"Average {_nice(m1).lower()}", "metric": {"agg": "mean", "column": m1}}]
    if m2:
        kpis.append({"label": f"Average {_nice(m2).lower()}", "metric": {"agg": "mean", "column": m2}})
    elif dims:
        kpis.append({"label": f"Distinct {_nice(dims[0]).lower()}", "metric": {"agg": "nunique", "column": dims[0]}})

    charts = []
    if dates:
        charts.append({"type": "line", "title": f"{_nice(m1) if m1 else 'Rows'} over time (monthly)",
                       "x": dates[0], "y": total, "time_freq": "M", "wide": True})
    top_dim = ranked[0] if ranked else (dims[0] if dims else None)
    if top_dim:
        charts.append({"type": "hbar", "title": f"Top 10 {_nice(top_dim).lower()} by "
                       f"{'total ' + _nice(m1).lower() if m1 else 'row count'}",
                       "x": top_dim, "y": total, "top_n": 10})
    if dims:
        d2 = dims[1] if len(dims) > 1 else dims[0]
        y = {"agg": "mean", "column": m1} if m1 else {"agg": "count"}
        charts.append({"type": "bar", "title": f"{'Average ' + _nice(m1).lower() if m1 else 'Rows'} by {_nice(d2).lower()}",
                       "x": d2, "y": y})
    if m1:
        charts.append({"type": "histogram", "title": f"Distribution of {_nice(m1).lower()}", "x": m1})
    if m1 and m2:
        charts.append({"type": "scatter", "title": f"{_nice(m1)} vs {_nice(m2).lower()}", "x": m1, "y": m2})
    elif m1 and dims:
        charts.append({"type": "box", "title": f"{_nice(m1)} by {_nice(dims[0]).lower()}", "x": dims[0], "y": m1})
    if dims and df[dims[0]].nunique() <= 6:
        charts.append({"type": "pie", "title": f"Share of rows by {_nice(dims[0]).lower()}",
                       "x": dims[0], "y": {"agg": "count"}})

    filters = [d for d in dims if df[d].nunique() <= 30][:3]
    if dates:
        filters.append(dates[0])
    if not filters and measures:
        filters.append(measures[0])
    return {
        "_note": "DRAFT generated by profile_data.py - edit titles, columns and metrics to match the user's request.",
        "title": title or _nice(Path(data_file).stem) + " dashboard",
        "data_file": data_file,
        "kpis": kpis,
        "charts": charts,
        "filters": filters,
    }
