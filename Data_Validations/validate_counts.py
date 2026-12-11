"""Record-count reconciliation: SQL Server AdventureWorksDW2022 vs Snowflake ADVENTUREWORKSDW2022.DBO.

Usage: python validate_counts.py <snowflake_counts.csv>
The CSV holds T,TOTAL_ROWS,DELETED_ROWS,LAST_UPDATED from the Snowflake query in the report (section 5).
"""
import csv
import datetime
import os
import sys

import pyodbc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Data_Validation_Report.md")
CONN = r"DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=AdventureWorksDW2022;Trusted_Connection=yes"

SF_QUERY = r"""DECLARE q STRING DEFAULT ''; rs RESULTSET;
BEGIN
  SELECT LISTAGG('SELECT ''' || table_name || ''' AS T, COUNT(*) AS TOTAL_ROWS, COUNT_IF(_SNOWFLAKE_DELETED) AS DELETED_ROWS, '
               || 'MAX(_SNOWFLAKE_UPDATED_AT) AS LAST_UPDATED FROM ADVENTUREWORKSDW2022.DBO."' || table_name || '"', ' UNION ALL ') INTO :q
  FROM ADVENTUREWORKSDW2022.INFORMATION_SCHEMA.TABLES
  WHERE table_schema = 'DBO' AND table_type = 'BASE TABLE' AND table_name NOT LIKE '%\\_JOURNAL\\_%' ESCAPE '\\';
  rs := (EXECUTE IMMEDIATE :q || ' ORDER BY T');
  RETURN TABLE(rs);
END;"""

SRC_QUERY = """-- User tables only (excludes MSchange_tracking_history created by Change Tracking)
SELECT name FROM sys.tables WHERE is_ms_shipped = 0 ORDER BY name;
-- then, for each table:
SELECT COUNT_BIG(*) FROM dbo.<TableName>;"""


def load_target(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["T"]: (int(r["TOTAL_ROWS"]), int(r["DELETED_ROWS"]), r["LAST_UPDATED"].strip('"')[:19])
                for r in csv.DictReader(f)}


def main(csv_path):
    tgt = load_target(csv_path)
    cur = pyodbc.connect(CONN).cursor()
    names = [r[0] for r in cur.execute("SELECT name FROM sys.tables WHERE is_ms_shipped = 0 ORDER BY name")]
    src = {n: int(cur.execute(f"SELECT COUNT_BIG(*) FROM dbo.[{n}]").fetchone()[0]) for n in names}
    ct_version = cur.execute("SELECT CHANGE_TRACKING_CURRENT_VERSION()").fetchone()[0]

    upper = {n.upper() for n in names}
    missing = [n for n in names if n.upper() not in tgt]
    extra = sorted(t for t in tgt if t not in upper)
    rows, matched, s_tot, t_tot, a_tot = [], 0, 0, 0, 0
    for n in names:
        s = src[n]
        kind = "Dimension" if n.startswith("Dim") else "Fact" if "Fact" in n else "Other"
        if n.upper() not in tgt:
            rows.append(f"| {n} | - | {kind} | {s:,} | - | - | - | - | **FAIL (missing)** | - |")
            s_tot += s
            continue
        t, d, last = tgt[n.upper()]
        a = t - d
        ok = a == s
        matched += ok; s_tot += s; t_tot += t; a_tot += a
        rows.append(f"| {n} | `{n.upper()}` | {kind} | {s:,} | {t:,} | {d:,} | {a:,} | {a - s:+,} | "
                    f"{'PASS' if ok else '**FAIL**'} | {last} |")

    status = "PASS" if matched == len(names) and not missing and not extra else "FAIL"
    biggest = max(src, key=src.get)
    fails = [n for n in names if n.upper() in tgt and tgt[n.upper()][0] - tgt[n.upper()][1] != src[n]]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    obs = []
    if status == "PASS":
        obs.append(f"All {len(names)} tables reconcile exactly; no tables are missing in Snowflake and none are extra.")
    if fails:
        obs.append("Mismatched tables: " + ", ".join(f"`{n}`" for n in fails)
                   + ". If the source changed recently, re-run after the next merge before investigating.")
    if missing:
        obs.append("Missing in target: " + ", ".join(f"`{n}`" for n in missing) + ".")
    if extra:
        obs.append("In target but not in source: " + ", ".join(f"`{n}`" for n in extra) + ".")
    obs.append("No soft-deleted rows exist, so total and active target counts are equal." if t_tot == a_tot
               else f"{t_tot - a_tot:,} soft-deleted rows are excluded from the active count.")
    obs.append(f"Largest table: `{biggest}` ({src[biggest]:,} rows).")
    obs.append("Source changes are merged into the target hourly (`Merge Task Schedule CRON = 0 * * * * ?`), "
               "so counts taken shortly after a source change can differ until the next merge.")
    obs.append("`MSchange_tracking_history` is a SQL Server system table created by Change Tracking. "
               "It is excluded from the comparison and isn't replicated.")

    md = f"""# Data Validation Report - Record Count Reconciliation

**Pipeline:** SQL Server `AdventureWorksDW2022` -> Openflow (`sqlserver-multidatabase`) -> Snowflake `ADVENTUREWORKSDW2022.DBO`
**Report generated:** {now} (local time)
**Overall result:** **{status}** ({matched} of {len(names)} tables match)

## 1. Summary

| Metric | Value |
|---|---|
| Source | `localhost\\SQLEXPRESS` / `AdventureWorksDW2022` / schema `dbo` |
| Target | Snowflake account `NTFFGXF-DMC00725` / `ADVENTUREWORKSDW2022` / schema `DBO` |
| Tables in source (user tables) | {len(names)} |
| Tables in target (excluding `*_JOURNAL_*`) | {len(tgt)} |
| Tables missing in target | {len(missing)} |
| Extra tables in target | {len(extra)} |
| Tables matched | {matched} |
| Tables mismatched | {len(names) - matched} |
| Total source rows | {s_tot:,} |
| Total target rows (all) | {t_tot:,} |
| Soft-deleted rows in target | {t_tot - a_tot:,} |
| Active rows in target | {a_tot:,} |
| Net difference (active - source) | {a_tot - s_tot:+,} |
| Source Change Tracking version at check | {ct_version} |

## 2. Method

- **Source count:** exact `COUNT_BIG(*)` per user table on SQL Server, not partition metadata.
- **Target count:** exact `COUNT(*)` per table in Snowflake, plus `COUNT_IF(_SNOWFLAKE_DELETED)`.
- **Active rows** = target rows minus soft-deleted rows. Rows deleted in the source stay in Snowflake with `_SNOWFLAKE_DELETED = TRUE`, so the active count is the one that should equal the source.
- **PASS** means active target rows equal source rows.
- Connector staging tables (`<TABLE>_JOURNAL_<epoch>_<n>`) and SQL Server system tables are excluded.
- **Last updated** = `MAX(_SNOWFLAKE_UPDATED_AT)` in the target, in UTC.

## 3. Table-level reconciliation

| Source table | Target table | Type | Source rows | Target rows | Soft-deleted | Target active | Diff | Result | Last updated (UTC) |
|---|---|---|---:|---:|---:|---:|---:|---|---|
{chr(10).join(rows)}
| **Total** | | | **{s_tot:,}** | **{t_tot:,}** | **{t_tot - a_tot:,}** | **{a_tot:,}** | **{a_tot - s_tot:+,}** | **{status}** | |

## 4. Observations

{chr(10).join('- ' + o for o in obs)}

## 5. How to re-run

1. Run this query in Snowflake and export the result as `snowflake_counts.csv` (columns `T,TOTAL_ROWS,DELETED_ROWS,LAST_UPDATED`):

```sql
{SF_QUERY}
```

2. Run `python validate_counts.py snowflake_counts.csv`. It counts the source live and rewrites this report. The source side runs:

```sql
{SRC_QUERY}
```
"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(md)
    print(status, f"{matched}/{len(names)}", s_tot, a_tot, OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "snowflake_counts.csv"))
