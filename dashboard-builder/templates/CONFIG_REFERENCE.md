# config.json reference

The dashboard is described by one JSON file. Copy `config.example.json` and edit it.
Column names must match the data exactly (`profile_data.py` lists them).
`build_app.py` validates everything and prints exactly what to fix.

## Top level

| key | meaning |
|---|---|
| `title` | dashboard title |
| `data_file` | data file name (build_app.py copies the file and fixes this path) |
| `sheet` | optional, for .xlsx: sheet name or number |
| `kpis` | list of KPI cards, **at least 2**: `{"label": "...", "metric": {...}}` |
| `charts` | list of charts, **at least 3 different types** |
| `filters` | list of filters, **at least 1**: `{"column": "...", "label": "..."}` or just `"column"` |

Filter widget is chosen from the column: few distinct values -> multi-select dropdown,
many numbers -> range slider, dates -> date range picker.
An untouched filter never removes rows (including rows with missing values).

## Metric `{...}`

| agg | needs | result |
|---|---|---|
| `count` | - | number of rows |
| `sum` `mean` `median` `min` `max` | `column` (numeric) | the statistic; missing values ignored |
| `nunique` | `column` | number of distinct values |
| `rate` | `column`, optional `values` list | % of rows whose value is in `values` (rows with a missing value are not counted). Example NPL %: `{"agg":"rate","column":"status","values":["NPL"]}`. Without `values` it means 1/true/yes. |
| `ratio_pct` | `numerator`, `denominator` (numeric columns) | 100 x sum(numerator) / sum(denominator) |

Optional on any metric: `label` (axis/KPI text), `unit` (`"%"`, `"BDT"`, `"USD"`...), `decimals`.
`rate` and `ratio_pct` default to unit `%`.

## Charts

Every chart needs `type` and `title`. Optional on all: `subtitle`, `wide` (true = full width),
`x_label`, `y_label`, `x_unit`, `y_unit` (axis text for raw columns), `top_n`.

| type | fields | use for |
|---|---|---|
| `line` | `x` (date col), `y` (metric), `time_freq` D/W/M/Q/Y (default M), optional `color` | trend over time |
| `bar` | `x` (category), `y` (metric), optional `color`, `sort` desc/asc/x, `top_n` | compare categories |
| `hbar` | same as bar, default `top_n` 10 | rankings / top N / long labels |
| `pie` | `x` (category), `y` (metric: count or sum only), `top_n` (default 5, max 7) | share of a whole, <= 6 slices |
| `scatter` | `x`, `y` (numeric columns), optional `color`, `size` | relationship of two numbers |
| `histogram` | `x` (numeric column), optional `nbins` | distribution |
| `box` | `y` (numeric column), optional `x` (category) | spread by group |
| `heatmap` | `x`, `y` (category columns), `value` (metric) | two categories vs one measure |
| `table` | `x` (category), `metrics` (list of metrics), `top_n` | ranked detail with several numbers |

Rules applied automatically: one y-axis only; bars start at zero; categories beyond 8 colours
are grouped as "Other"; scatter shows at most 5,000 points; missing text becomes "(missing)";
rows missing a date/number a chart needs are left out and the chart says how many.
