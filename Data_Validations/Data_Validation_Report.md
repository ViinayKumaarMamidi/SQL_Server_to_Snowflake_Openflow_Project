# Data Validation Report - Record Count Reconciliation

**Pipeline:** SQL Server `AdventureWorksDW2022` -> Openflow (`sqlserver-multidatabase`) -> Snowflake `ADVENTUREWORKSDW2022.DBO`
**Report generated:** 2026-12-10 20:44:45 (local time)
**Overall result:** **PASS** (31 of 31 tables match)

## 1. Summary

| Metric | Value |
|---|---|
| Source | `localhost\SQLEXPRESS` / `AdventureWorksDW2022` / schema `dbo` |
| Target | Snowflake account `NTFFGXF-DMC00725` / `ADVENTUREWORKSDW2022` / schema `DBO` |
| Tables in source (user tables) | 31 |
| Tables in target (excluding `*_JOURNAL_*`) | 31 |
| Tables missing in target | 0 |
| Extra tables in target | 0 |
| Tables matched | 31 |
| Tables mismatched | 0 |
| Total source rows | 1,060,820 |
| Total target rows (all) | 1,060,820 |
| Soft-deleted rows in target | 0 |
| Active rows in target | 1,060,820 |
| Net difference (active - source) | +0 |
| Source Change Tracking version at check | 0 |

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
| AdventureWorksDWBuildVersion | `ADVENTUREWORKSDWBUILDVERSION` | Other | 1 | 1 | 0 | 1 | +0 | PASS | 2026-12-11 00:50:39 |
| DatabaseLog | `DATABASELOG` | Other | 96 | 96 | 0 | 96 | +0 | PASS | 2026-12-11 00:50:23 |
| DimAccount | `DIMACCOUNT` | Dimension | 99 | 99 | 0 | 99 | +0 | PASS | 2026-12-11 00:50:38 |
| DimCurrency | `DIMCURRENCY` | Dimension | 105 | 105 | 0 | 105 | +0 | PASS | 2026-12-11 00:50:26 |
| DimCustomer | `DIMCUSTOMER` | Dimension | 18,484 | 18,484 | 0 | 18,484 | +0 | PASS | 2026-12-11 00:50:33 |
| DimDate | `DIMDATE` | Dimension | 3,652 | 3,652 | 0 | 3,652 | +0 | PASS | 2026-12-11 00:50:21 |
| DimDepartmentGroup | `DIMDEPARTMENTGROUP` | Dimension | 7 | 7 | 0 | 7 | +0 | PASS | 2026-12-11 00:50:22 |
| DimEmployee | `DIMEMPLOYEE` | Dimension | 296 | 296 | 0 | 296 | +0 | PASS | 2026-12-11 00:50:24 |
| DimGeography | `DIMGEOGRAPHY` | Dimension | 655 | 655 | 0 | 655 | +0 | PASS | 2026-12-11 00:50:30 |
| DimOrganization | `DIMORGANIZATION` | Dimension | 14 | 14 | 0 | 14 | +0 | PASS | 2026-12-11 00:50:27 |
| DimProduct | `DIMPRODUCT` | Dimension | 606 | 606 | 0 | 606 | +0 | PASS | 2026-12-11 00:50:31 |
| DimProductCategory | `DIMPRODUCTCATEGORY` | Dimension | 4 | 4 | 0 | 4 | +0 | PASS | 2026-12-11 00:50:42 |
| DimProductSubcategory | `DIMPRODUCTSUBCATEGORY` | Dimension | 37 | 37 | 0 | 37 | +0 | PASS | 2026-12-11 00:50:35 |
| DimPromotion | `DIMPROMOTION` | Dimension | 16 | 16 | 0 | 16 | +0 | PASS | 2026-12-11 00:50:29 |
| DimReseller | `DIMRESELLER` | Dimension | 701 | 701 | 0 | 701 | +0 | PASS | 2026-12-11 00:50:36 |
| DimSalesReason | `DIMSALESREASON` | Dimension | 10 | 10 | 0 | 10 | +0 | PASS | 2026-12-11 00:50:37 |
| DimSalesTerritory | `DIMSALESTERRITORY` | Dimension | 11 | 11 | 0 | 11 | +0 | PASS | 2026-12-11 00:50:40 |
| DimScenario | `DIMSCENARIO` | Dimension | 3 | 3 | 0 | 3 | +0 | PASS | 2026-12-11 00:50:41 |
| FactAdditionalInternationalProductDescription | `FACTADDITIONALINTERNATIONALPRODUCTDESCRIPTION` | Fact | 15,168 | 15,168 | 0 | 15,168 | +0 | PASS | 2026-12-11 00:50:45 |
| FactCallCenter | `FACTCALLCENTER` | Fact | 120 | 120 | 0 | 120 | +0 | PASS | 2026-12-11 00:50:43 |
| FactCurrencyRate | `FACTCURRENCYRATE` | Fact | 14,264 | 14,264 | 0 | 14,264 | +0 | PASS | 2026-12-11 00:50:44 |
| FactFinance | `FACTFINANCE` | Fact | 39,409 | 39,409 | 0 | 39,409 | +0 | PASS | 2026-12-11 00:50:47 |
| FactInternetSales | `FACTINTERNETSALES` | Fact | 60,398 | 60,398 | 0 | 60,398 | +0 | PASS | 2026-12-11 00:50:57 |
| FactInternetSalesReason | `FACTINTERNETSALESREASON` | Fact | 64,515 | 64,515 | 0 | 64,515 | +0 | PASS | 2026-12-11 00:50:48 |
| FactProductInventory | `FACTPRODUCTINVENTORY` | Fact | 776,286 | 776,286 | 0 | 776,286 | +0 | PASS | 2026-12-11 00:50:56 |
| FactResellerSales | `FACTRESELLERSALES` | Fact | 60,855 | 60,855 | 0 | 60,855 | +0 | PASS | 2026-12-11 00:51:00 |
| FactSalesQuota | `FACTSALESQUOTA` | Fact | 163 | 163 | 0 | 163 | +0 | PASS | 2026-12-11 00:51:04 |
| FactSurveyResponse | `FACTSURVEYRESPONSE` | Fact | 2,727 | 2,727 | 0 | 2,727 | +0 | PASS | 2026-12-11 00:51:05 |
| NewFactCurrencyRate | `NEWFACTCURRENCYRATE` | Fact | 50 | 50 | 0 | 50 | +0 | PASS | 2026-12-11 00:51:03 |
| ProspectiveBuyer | `PROSPECTIVEBUYER` | Other | 2,059 | 2,059 | 0 | 2,059 | +0 | PASS | 2026-12-11 00:51:06 |
| sysdiagrams | `SYSDIAGRAMS` | Other | 9 | 9 | 0 | 9 | +0 | PASS | 2026-12-11 00:51:07 |
| **Total** | | | **1,060,820** | **1,060,820** | **0** | **1,060,820** | **+0** | **PASS** | |

## 4. Observations

- All 31 tables reconcile exactly; no tables are missing in Snowflake and none are extra.
- No soft-deleted rows exist, so total and active target counts are equal.
- Largest table: `FactProductInventory` (776,286 rows).
- Source changes are merged into the target hourly (`Merge Task Schedule CRON = 0 * * * * ?`), so counts taken shortly after a source change can differ until the next merge.
- `MSchange_tracking_history` is a SQL Server system table created by Change Tracking. It is excluded from the comparison and isn't replicated.

## 5. How to re-run

1. Run this query in Snowflake and export the result as `snowflake_counts.csv` (columns `T,TOTAL_ROWS,DELETED_ROWS,LAST_UPDATED`):

```sql
DECLARE q STRING DEFAULT ''; rs RESULTSET;
BEGIN
  SELECT LISTAGG('SELECT ''' || table_name || ''' AS T, COUNT(*) AS TOTAL_ROWS, COUNT_IF(_SNOWFLAKE_DELETED) AS DELETED_ROWS, '
               || 'MAX(_SNOWFLAKE_UPDATED_AT) AS LAST_UPDATED FROM ADVENTUREWORKSDW2022.DBO."' || table_name || '"', ' UNION ALL ') INTO :q
  FROM ADVENTUREWORKSDW2022.INFORMATION_SCHEMA.TABLES
  WHERE table_schema = 'DBO' AND table_type = 'BASE TABLE' AND table_name NOT LIKE '%\\_JOURNAL\\_%' ESCAPE '\\';
  rs := (EXECUTE IMMEDIATE :q || ' ORDER BY T');
  RETURN TABLE(rs);
END;
```

2. Run `python validate_counts.py snowflake_counts.csv`. It counts the source live and rewrites this report. The source side runs:

```sql
-- User tables only (excludes MSchange_tracking_history created by Change Tracking)
SELECT name FROM sys.tables WHERE is_ms_shipped = 0 ORDER BY name;
-- then, for each table:
SELECT COUNT_BIG(*) FROM dbo.<TableName>;
```
