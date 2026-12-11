import yaml, json, subprocess
V="ADVENTUREWORKSDW2022.DBO."
def sv(n,dims,mets,extra=""):
    d=f"DIMENSIONS {', '.join(dims)} " if dims else ""
    return f"SELECT * FROM SEMANTIC_VIEW({V}{n} {d}METRICS {', '.join(mets)}) {extra}".strip()
T={
"SV_INTERNET_SALES":[
 ("Grand totals reconcile to base table",sv("SV_INTERNET_SALES",[],["FACTINTERNETSALES.INTERNET_TOTAL_SALES","FACTINTERNETSALES.INTERNET_ORDER_COUNT"]),
  "SELECT SUM(SALESAMOUNT) total_sales, COUNT(DISTINCT SALESORDERNUMBER) orders FROM ADVENTUREWORKSDW2022.DBO.FACTINTERNETSALES"),
 ("Sales by product category (snowflake join path)",sv("SV_INTERNET_SALES",["DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME"],["FACTINTERNETSALES.INTERNET_TOTAL_SALES","FACTINTERNETSALES.INTERNET_GROSS_PROFIT"],"ORDER BY 2 DESC"),None),
 ("Sales by calendar year and territory country",sv("SV_INTERNET_SALES",["DIMDATE.CALENDARYEAR","DIMSALESTERRITORY.SALESTERRITORYCOUNTRY"],["FACTINTERNETSALES.INTERNET_TOTAL_SALES"],"ORDER BY 1,3 DESC LIMIT 8"),None),
 ("Order lines by sales reason (bridge table)",sv("SV_INTERNET_SALES",["DIMSALESREASON.SALESREASONNAME"],["FACTINTERNETSALES.INTERNET_ORDER_COUNT"],"ORDER BY 2 DESC"),None)],
"SV_RESELLER_SALES":[
 ("Grand totals reconcile to base table",sv("SV_RESELLER_SALES",[],["FACTRESELLERSALES.RESELLER_TOTAL_SALES","FACTRESELLERSALES.RESELLER_ORDER_COUNT"]),
  "SELECT SUM(SALESAMOUNT), COUNT(DISTINCT SALESORDERNUMBER) FROM ADVENTUREWORKSDW2022.DBO.FACTRESELLERSALES"),
 ("Sales by reseller business type",sv("SV_RESELLER_SALES",["DIMRESELLER.BUSINESSTYPE"],["FACTRESELLERSALES.RESELLER_TOTAL_SALES","FACTRESELLERSALES.RESELLER_COUNT"],"ORDER BY 2 DESC"),None),
 ("Quota vs actual by sales rep (multi-fact via DIMEMPLOYEE)",sv("SV_RESELLER_SALES",["DIMEMPLOYEE.LASTNAME"],["FACTSALESQUOTA.TOTAL_SALES_QUOTA","FACTRESELLERSALES.RESELLER_TOTAL_SALES"],"ORDER BY 3 DESC NULLS LAST LIMIT 5"),None)],
"SV_FINANCE":[
 ("Grand total reconciles to base table",sv("SV_FINANCE",[],["FACTFINANCE.TOTAL_AMOUNT"]),"SELECT SUM(AMOUNT) FROM ADVENTUREWORKSDW2022.DBO.FACTFINANCE"),
 ("Amount by scenario",sv("SV_FINANCE",["DIMSCENARIO.SCENARIONAME"],["FACTFINANCE.TOTAL_AMOUNT"],"ORDER BY 1"),None),
 ("Actual amount by account type",f"SELECT * FROM SEMANTIC_VIEW({V}SV_FINANCE DIMENSIONS DIMACCOUNT.ACCOUNTTYPE METRICS FACTFINANCE.TOTAL_AMOUNT WHERE DIMSCENARIO.SCENARIONAME = 'Actual') ORDER BY 2 DESC",None)],
"SV_INVENTORY":[
 ("Grand totals reconcile to base table",sv("SV_INVENTORY",[],["FACTPRODUCTINVENTORY.TOTAL_UNITS_IN","FACTPRODUCTINVENTORY.TOTAL_UNITS_OUT"]),
  "SELECT SUM(UNITSIN), SUM(UNITSOUT) FROM ADVENTUREWORKSDW2022.DBO.FACTPRODUCTINVENTORY"),
 ("Units movement by product category",sv("SV_INVENTORY",["DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME"],["FACTPRODUCTINVENTORY.TOTAL_UNITS_IN","FACTPRODUCTINVENTORY.TOTAL_UNITS_OUT"],"ORDER BY 2 DESC"),None),
 ("Inventory value on latest snapshot date",f"SELECT * FROM SEMANTIC_VIEW({V}SV_INVENTORY METRICS FACTPRODUCTINVENTORY.INVENTORY_VALUE, FACTPRODUCTINVENTORY.TOTAL_UNITS_BALANCE WHERE FACTPRODUCTINVENTORY.DATEKEY = (SELECT MAX(DATEKEY) FROM ADVENTUREWORKSDW2022.DBO.FACTPRODUCTINVENTORY))",None)],
"SV_CURRENCY_RATES":[
 ("Row-level averages reconcile",sv("SV_CURRENCY_RATES",[],["FACTCURRENCYRATE.AVG_AVERAGE_RATE"]),"SELECT AVG(AVERAGERATE) FROM ADVENTUREWORKSDW2022.DBO.FACTCURRENCYRATE"),
 ("Average rate by currency",sv("SV_CURRENCY_RATES",["DIMCURRENCY.CURRENCYNAME"],["FACTCURRENCYRATE.AVG_AVERAGE_RATE","FACTCURRENCYRATE.AVG_END_OF_DAY_RATE"],"ORDER BY 1 LIMIT 8"),None),
 ("Euro rate by calendar year",f"SELECT * FROM SEMANTIC_VIEW({V}SV_CURRENCY_RATES DIMENSIONS DIMDATE.CALENDARYEAR METRICS FACTCURRENCYRATE.AVG_AVERAGE_RATE WHERE DIMCURRENCY.CURRENCYNAME = 'EURO') ORDER BY 1",None)],
"SV_CUSTOMER_MARKETING":[
 ("Call center totals reconcile",sv("SV_CUSTOMER_MARKETING",[],["FACTCALLCENTER.TOTAL_CALLS","FACTCALLCENTER.TOTAL_ISSUES_RAISED"]),"SELECT SUM(CALLS), SUM(ISSUESRAISED) FROM ADVENTUREWORKSDW2022.DBO.FACTCALLCENTER"),
 ("Calls and service grade by shift",sv("SV_CUSTOMER_MARKETING",["FACTCALLCENTER.SHIFT"],["FACTCALLCENTER.TOTAL_CALLS","FACTCALLCENTER.AVG_SERVICE_GRADE"],"ORDER BY 2 DESC"),None),
 ("Survey responses by customer country",sv("SV_CUSTOMER_MARKETING",["DIMGEOGRAPHY.ENGLISHCOUNTRYREGIONNAME"],["FACTSURVEYRESPONSE.SURVEY_RESPONSE_COUNT"],"ORDER BY 2 DESC"),None),
 ("Prospective buyer count",sv("SV_CUSTOMER_MARKETING",[],["PROSPECTIVEBUYER.PROSPECT_COUNT"]),"SELECT COUNT(*) FROM ADVENTUREWORKSDW2022.DBO.PROSPECTIVEBUYER")]}
PURPOSE={"SV_INTERNET_SALES":"Direct-to-customer online sales: revenue, cost, profit, orders, units, customers, promotions, territories and purchase reasons.",
"SV_RESELLER_SALES":"Channel (reseller) sales plus sales-rep quotas, by reseller, employee, product, promotion, territory and order date.",
"SV_FINANCE":"General-ledger amounts by account, organization, department group, scenario (Actual/Budget/Forecast) and date.",
"SV_INVENTORY":"Daily product inventory snapshots: units in/out, unit balance and inventory value by product hierarchy and date.",
"SV_CURRENCY_RATES":"Daily average and end-of-day exchange rates (vs USD) by currency and date, plus the NEWFACTCURRENCYRATE feed.",
"SV_CUSTOMER_MARKETING":"Call-center operations, customer survey responses and prospective-buyer demographics."}
NOTES={"SV_INTERNET_SALES":["DIMDATE joins on ORDERDATEKEY only; DUEDATE/SHIPDATE are available as time dimensions on the fact.","DIMGEOGRAPHY is reached via DIMCUSTOMER (customer location); territory comes directly from the fact.","Joining FACTINTERNETSALESREASON fans out orders with multiple reasons - use ORDER_COUNT (distinct) with reason, not SUM of sales."],
"SV_RESELLER_SALES":["DIMDATE joins on ORDERDATEKEY only.","FACTSALESQUOTA connects to sales only through DIMEMPLOYEE (no date join), so quota totals are all-time per employee.","DIMEMPLOYEE -> DIMSALESTERRITORY intentionally omitted to avoid a second path to territory."],
"SV_FINANCE":["TOTAL_AMOUNT mixes scenarios and account signs - always filter on DIMSCENARIO.SCENARIONAME and an account dimension.","DIMORGANIZATION currency link not modeled."],
"SV_INVENTORY":["UNITSBALANCE and INVENTORY_VALUE are semi-additive - only meaningful for a single snapshot date.","FACTPRODUCTINVENTORY has ~776K rows; prefer filtered queries."],
"SV_CURRENCY_RATES":["Rate metrics are AVG, not SUM.","NEWFACTCURRENCYRATE is a small (50 row) separate feed; no metrics defined on it, query its facts directly."],
"SV_CUSTOMER_MARKETING":["PROSPECTIVEBUYER has no relationships - query it alone; mixing with other tables' dimensions will fail.","FACTCALLCENTER and FACTSURVEYRESPONSE only share DIMDATE.","Survey subcategory -> category relationship omitted (fact links to both directly)."]}
def run(q):
    r=subprocess.run(["snow","sql","-q",q,"--format","json"],capture_output=True,text=True)
    try: return json.loads(r.stdout), None
    except: return None,(r.stdout+r.stderr).strip()[-400:]
def md(rows):
    if not rows: return "_(no rows)_\n"
    h=list(rows[0]); s="| "+" | ".join(h)+" |\n|"+"---|"*len(h)+"\n"
    for r in rows: s+="| "+" | ".join(str(r[k]) for k in h)+" |\n"
    return s
out=["# Semantic Views Runbook - ADVENTUREWORKSDW2022.DBO\n",
"## 1. Overview\n","Six semantic views built over `ADVENTUREWORKSDW2022.DBO`. Excluded: all `*_JOURNAL_*` CDC tables and system tables (`ADVENTUREWORKSDWBUILDVERSION`, `DATABASELOG`, `SYSDIAGRAMS`). `_SNOWFLAKE_*` replication audit columns and photo (binary) columns were removed from all views.\n",
"| Semantic view | Purpose | Tables | Relationships | Metrics |\n|---|---|---|---|---|"]
Y={n:yaml.safe_load(open(f"{n}.sv.yaml")) for n in T}
for n,y in Y.items():
    out.append(f"| `{n}` | {PURPOSE[n]} | {len(y['tables'])} | {len(y.get('relationships',[]))} | {sum(len(t.get('metrics',[])) for t in y['tables'])} |")
out+=["\n## 2. Environment & Access\n","| Item | Value |\n|---|---|","| Database.Schema | `ADVENTUREWORKSDW2022.DBO` |","| Owner role | `OPENFLOW_ADMIN` |","| Warehouse | `COMPUTE_WH` |","| Source YAML | `sv_build/cortex_project/<VIEW>.sv.yaml` |",
"\nPrivileges granted for this build:\n```sql\nGRANT CREATE SEMANTIC VIEW ON SCHEMA ADVENTUREWORKSDW2022.DBO TO ROLE OPENFLOW_ADMIN;\n-- revert:\nREVOKE CREATE SEMANTIC VIEW ON SCHEMA ADVENTUREWORKSDW2022.DBO FROM ROLE OPENFLOW_ADMIN;\n```",
"\nTo let other roles query a view:\n```sql\nGRANT USAGE ON DATABASE ADVENTUREWORKSDW2022 TO ROLE <ROLE>;\nGRANT USAGE ON SCHEMA ADVENTUREWORKSDW2022.DBO TO ROLE <ROLE>;\nGRANT SELECT ON ALL TABLES IN SCHEMA ADVENTUREWORKSDW2022.DBO TO ROLE <ROLE>;\nGRANT SELECT, REFERENCES ON SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.<VIEW> TO ROLE <ROLE>;\n```",
"\n## 3. Build, Validate & Deploy Procedure\n",
"1. Generate: `cortex agent-studio sv-generate --file-path <VIEW>_proto.json --out-path <VIEW>_resp.json` (FastGen; script `sv_build/gen.py`).",
"2. Post-process (`sv_build/post.py`): set primary keys, add relationships & metrics, strip `_SNOWFLAKE_*`/binary columns.",
"3. Save: `cortex agent-studio sv-write --yaml-content \"$(cat <VIEW>.sv.yaml)\" --source-object ADVENTUREWORKSDW2022.DBO.<VIEW>`",
"4. Validate: `cortex agent-studio sv-validate --file-path <VIEW>.sv.yaml --fqn ADVENTUREWORKSDW2022.DBO.<VIEW>`",
"5. Deploy: `cortex agent-studio sv-deploy --file-path <VIEW>.sv.yaml --fqn ADVENTUREWORKSDW2022.DBO.<VIEW>`",
"6. Verify: `SHOW SEMANTIC VIEWS IN SCHEMA ADVENTUREWORKSDW2022.DBO;` and `DESCRIBE SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.<VIEW>;` then run the tests in each section below.",
"\nRedeploying after edits repeats steps 4-6. Rollback: `DROP SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.<VIEW>;` then redeploy the previous YAML.\n",
"## 4. Semantic View Details\n"]
summary=[]
for i,(n,y) in enumerate(Y.items(),1):
    out.append(f"### 4.{i} {n}\n\n**FQN:** `{V}{n}`  \n**Purpose:** {PURPOSE[n]}\n\n**Tables**\n\n| Logical table | Base table | Primary key | Dims | Time dims | Facts | Metrics |\n|---|---|---|---|---|---|---|")
    for t in y["tables"]:
        out.append(f"| {t['name']} | {t['base_table']['table']} | {', '.join(t.get('primary_key',{}).get('columns',[]))} | {len(t.get('dimensions',[]))} | {len(t.get('time_dimensions',[]))} | {len(t.get('facts',[]))} | {len(t.get('metrics',[]))} |")
    out.append("\n**Relationships** (all many-to-one, left outer)\n\n| Left (many) | Right (one) | Join columns |\n|---|---|---|")
    for r in y.get("relationships",[]):
        out.append(f"| {r['left_table']} | {r['right_table']} | {', '.join(c['left_column']+' = '+c['right_column'] for c in r['relationship_columns'])} |")
    out.append("\n**Metrics**\n\n| Metric | Expression | Description |\n|---|---|---|")
    for t in y["tables"]:
        for m in t.get("metrics",[]): out.append(f"| {t['name']}.{m['name']} | `{m['expr']}` | {m.get('description','')} |")
    out.append("\n**Design notes / caveats**\n"); out+= [f"- {x}" for x in NOTES[n]]
    out.append("\n**Tests**\n")
    for j,(title,q,base) in enumerate(T[n],1):
        rows,err=run(q); st="PASS" if rows is not None and len(rows)>0 else "FAIL"
        out.append(f"**T{i}.{j} - {title}**\n\n```sql\n{q};\n```")
        if base:
            b,berr=run(base); out.append(f"Reconciliation query:\n```sql\n{base};\n```")
            if rows and b:
                sv_vals=[round(float(v),2) for v in rows[0].values()]; b_vals=[round(float(v),2) for v in b[0].values()]
                st="PASS" if sv_vals==b_vals else "FAIL"; out.append(f"Expected (base table): `{b_vals}`  Actual (semantic view): `{sv_vals}`\n")
        out.append("Result:\n\n"+(md(rows) if rows is not None else f"`ERROR: {err}`\n")+f"\n**Status: {st}**\n")
        summary.append((n,f"T{i}.{j}",title,st))
out.append("## 5. Test Summary\n\n| View | Test | Description | Status |\n|---|---|---|---|")
out+= [f"| {a} | {b} | {c} | {d} |" for a,b,c,d in summary]
out+=["\n## 6. Operations & Troubleshooting\n","| Symptom | Cause | Fix |\n|---|---|---|",
"| `Insufficient privileges ... CREATE SEMANTIC VIEW` | Role lacks schema privilege | Grant as in section 2 |",
"| `Object ... does not exist or not authorized` when querying | Missing SELECT on base tables or the view | Grant SELECT on tables + SELECT/REFERENCES on view |",
"| Ambiguous join / multiple paths error after edits | Added a second path to the same table | Keep one relationship path per fact->dimension |",
"| Inflated totals by sales reason | Bridge-table fan-out | Use distinct-count metrics with reason dimension |",
"| Inventory balance looks too large | Semi-additive balance summed across dates | Filter to a single DATEKEY |",
"| Finance total not meaningful | Scenarios mixed | Filter DIMSCENARIO.SCENARIONAME |",
"| Source schema change (new/renamed columns) | Replicated tables evolved | Re-run gen.py + post.py, validate, deploy |",
"\n**Inspect a deployed view:**\n```sql\nSHOW SEMANTIC VIEWS IN SCHEMA ADVENTUREWORKSDW2022.DBO;\nDESCRIBE SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES;\nSELECT GET_DDL('SEMANTIC_VIEW','ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES');\nSHOW SEMANTIC METRICS IN ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES;\n```",
"\n**Query via Cortex Analyst (natural language):**\n```bash\ncortex analyst query \"What were internet sales by product category in 2013?\" --view=ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES\n```\n"]
open("/workspace/Semantic_Views_Runbook.md","w").write("\n".join(out))
for s in summary: print(s)
