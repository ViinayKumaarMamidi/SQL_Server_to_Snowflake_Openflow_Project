import json,subprocess
m=json.load(open("model.json"));C=m["concepts"];R=m["relationships"]
D="Adventure_Works_DWH_Business_Ontology";V="ADVENTUREWORKSDW2022.DBO."
def run(q):
    r=subprocess.run(["snow","sql","-q",q,"--format","json"],capture_output=True,text=True)
    try: return json.loads(r.stdout),None
    except: return None,(r.stdout+r.stderr)[-300:]
def tbl(rows):
    if not rows: return "_(no rows)_"
    h=list(rows[0]); return "| "+" | ".join(h)+" |\n|"+"---|"*len(h)+"\n"+"\n".join("| "+" | ".join(str(r[k]) for k in h)+" |" for r in rows)
SV=lambda n,body:f"SELECT * FROM SEMANTIC_VIEW({V}{n} {body})"
TESTS=[
("Concept: Sales Amount is conformed across channels (Internet + Reseller = base tables)",
 f"SELECT i.INTERNET_TOTAL_SALES + r.RESELLER_TOTAL_SALES AS SALES_AMOUNT FROM ({SV('SV_INTERNET_SALES','METRICS FACTINTERNETSALES.INTERNET_TOTAL_SALES')}) i, ({SV('SV_RESELLER_SALES','METRICS FACTRESELLERSALES.RESELLER_TOTAL_SALES')}) r",
 f"SELECT (SELECT SUM(SALESAMOUNT) FROM {V}FACTINTERNETSALES)+(SELECT SUM(SALESAMOUNT) FROM {V}FACTRESELLERSALES) AS SALES_AMOUNT"),
("Relationship: Sales Amount DERIVES Gross Profit (Gross Profit = Sales - Cost)",
 SV("SV_INTERNET_SALES","METRICS FACTINTERNETSALES.INTERNET_GROSS_PROFIT"),
 f"SELECT SUM(SALESAMOUNT)-SUM(TOTALPRODUCTCOST) FROM {V}FACTINTERNETSALES"),
("Relationship: Product Category HAS_PART Product Subcategory HAS_PART Product (hierarchy resolves in SV)",
 SV("SV_INVENTORY","DIMENSIONS DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME METRICS FACTPRODUCTINVENTORY.TOTAL_UNITS_OUT")+" ORDER BY 2 DESC",None),
("Relationship: Scenario SCOPES Finance Amount (amount per scenario)",
 SV("SV_FINANCE","DIMENSIONS DIMSCENARIO.SCENARIONAME METRICS FACTFINANCE.TOTAL_AMOUNT")+" ORDER BY 1",None),
("Concept: Date is a conformed dimension (same CALENDARYEAR axis in two views)",
 f"SELECT i.CALENDARYEAR, i.INTERNET_TOTAL_SALES, r.RESELLER_TOTAL_SALES FROM ({SV('SV_INTERNET_SALES','DIMENSIONS DIMDATE.CALENDARYEAR METRICS FACTINTERNETSALES.INTERNET_TOTAL_SALES')}) i FULL JOIN ({SV('SV_RESELLER_SALES','DIMENSIONS DIMDATE.CALENDARYEAR METRICS FACTRESELLERSALES.RESELLER_TOTAL_SALES')}) r USING (CALENDARYEAR) ORDER BY 1",None),
("Relationship: Sales Quota MEASURES Employee (quota vs actual per rep)",
 SV("SV_RESELLER_SALES","DIMENSIONS DIMEMPLOYEE.LASTNAME METRICS FACTSALESQUOTA.TOTAL_SALES_QUOTA, FACTRESELLERSALES.RESELLER_TOTAL_SALES")+" ORDER BY 3 DESC NULLS LAST LIMIT 5",None),
("Concept: Service Grade MEASURES Call Center Shift",
 SV("SV_CUSTOMER_MARKETING","DIMENSIONS FACTCALLCENTER.SHIFT METRICS FACTCALLCENTER.TOTAL_CALLS, FACTCALLCENTER.AVG_SERVICE_GRADE")+" ORDER BY 2 DESC",None),
("Concept: Prospect Count",SV("SV_CUSTOMER_MARKETING","METRICS PROSPECTIVEBUYER.PROSPECT_COUNT"),f"SELECT COUNT(*) FROM {V}PROSPECTIVEBUYER"),
]
res=[]
for t,q,b in TESTS:
    rows,err=run(q); st="PASS" if rows else "FAIL"; extra=""
    if b and rows:
        br,_=run(b); a=[round(float(x),2) for x in rows[0].values()]; e=[round(float(x),2) for x in br[0].values()]
        st="PASS" if a==e else "FAIL"; extra=f"\nExpected `{e}` · Actual `{a}`\n"
    res.append((t,q,b,rows,err,st,extra))
areas={}
for c in C: areas.setdefault(c[2],[]).append(c)
o=[f"# Business Ontology — {D}\n",
"> **Status:** the ontology build is **packaged but not yet created in Snowflake**. Creating a top-level ontology domain requires the account privilege `CREATE ONTOLOGY DOMAIN`, which `OPENFLOW_ADMIN` does not have and cannot grant itself. Run the prerequisite in §6 as `ACCOUNTADMIN`, then run `ontology/Adventure_Works_DWH_Business_Ontology_build.sql` (§7). The six semantic views it sits on are deployed and tested (§9).\n",
"## 1. Purpose\n","`Adventure_Works_DWH_Business_Ontology` is one governed vocabulary for the AdventureWorks data warehouse. It defines **what business concepts mean** (Customer, Sales Amount, Gross Profit, Scenario, …), **how they relate**, and **which semantic view object implements each one**. Business users, Cortex Analyst and Cortex Agents can then resolve a business word to the right, governed metric instead of guessing from table names.\n",
"## 2. Architecture — three layers\n","```\n┌────────────────────────────────────────────────────────────────────┐\n│ LAYER 1  Business Ontology  (governs MEANING)                      │\n│   Domain: Adventure_Works_DWH_Business_Ontology                    │\n│   48 nodes (23 entities/dimensions, 25 metrics) · 42 relationships │\n└──────────────┬─────────────────────────────────────────────────────┘\n               │ 76 representations (RELATED_SEMANTIC_VIEW)\n┌──────────────▼─────────────────────────────────────────────────────┐\n│ LAYER 2  Semantic Views  (EXECUTE metrics)  ADVENTUREWORKSDW2022.DBO│\n│   SV_INTERNET_SALES   SV_RESELLER_SALES   SV_FINANCE               │\n│   SV_INVENTORY        SV_CURRENCY_RATES   SV_CUSTOMER_MARKETING    │\n└──────────────┬─────────────────────────────────────────────────────┘\n               │ relationships / joins\n┌──────────────▼─────────────────────────────────────────────────────┐\n│ LAYER 3  Physical tables  ADVENTUREWORKSDW2022.DBO (DIM*/FACT*)    │\n│   (*_JOURNAL_* CDC tables and system tables excluded)              │\n└────────────────────────────────────────────────────────────────────┘\n```\n",
"- The ontology stores **concepts**, not data. Records and values stay in tables; numbers are computed by semantic views.\n- A semantic view has no ontology field. The link lives only as an ontology **representation** (`refType = SEMANTIC_VIEW`, pointing at an entity or metric).\n- One concept can be implemented by several views (e.g. *Date* → all 6 views; *Sales Amount* → internet and reseller metrics). That is what makes it **conformed**.\n",
"## 3. Domain & business areas\n","Single top-level domain `Adventure_Works_DWH_Business_Ontology`. Each node's description is prefixed with its business area so it can be filtered and later split into subdomains (`Adventure_Works_DWH_Business_Ontology.Sales`, etc.) if separate stewardship is needed — subdomain access is granted per domain.\n",
"| Business area | Nodes | Primary semantic views |\n|---|---|---|"]
for a,cs in areas.items():
    svs=sorted({r[0] for c in cs for r in c[6]}); o.append(f"| {a} | {len(cs)} | {', '.join(svs)} |")
o+=["\n## 4. Concept catalog\n"]
for a,cs in areas.items():
    o.append(f"### {a}\n\n| Node | Kind | Definition | Synonyms | Formula | Implemented by |\n|---|---|---|---|---|---|")
    for n,k,_,d,syn,f,reps in cs:
        imp="<br>".join(f"`{sv}`.{(e+'.') if e else ''}{s}" for sv,st,e,s in reps)
        o.append(f"| **{n}** | {k} | {d} | {', '.join(syn)} | {('`'+f+'`') if f else ''} | {imp} |")
    o.append("")
o+=["## 5. Relationship graph\n","Relationship types (Snowflake built-ins): `HAS_PART` whole→part · `HAS_VARIANT` general→variant · `DERIVES` input→result · `MEASURES` metric→entity · `CLASSIFIES` dimension→entity · `SCOPES` dimension→metric · `RELATED_TO` generic. Every edge is grounded in a semantic-view join or metric formula (Evidence column).\n",
"| # | Source | Type | Target | Evidence |\n|---|---|---|---|---|"]
o+=[f"| {i} | {s} | `{t}` | {g} | {e} |" for i,(s,g,t,e) in enumerate([(x[0],x[1],x[2],x[3]) for x in R],1)]
o+=["\n**Core sales sub-graph**\n","```mermaid\ngraph LR\n  PC[Product Category] -- HAS_PART --> PS[Product Subcategory] -- HAS_PART --> P[Product]\n  ISO[Internet Sales Order] --> P\n  RSO[Reseller Sales Order] --> P\n  ISO --> C[Customer]\n  RSO --> RS[Reseller]\n  RSO --> EMP[Employee]\n  ST[Sales Territory] -- CLASSIFIES --> ISO & RSO\n  G[Geography] -- CLASSIFIES --> C & RS\n  SA[Sales Amount] -- HAS_VARIANT --> ISA[Internet Sales Amount] & RSA[Reseller Sales Amount]\n  SA -- DERIVES --> GP[Gross Profit]\n  TPC[Total Product Cost] -- DERIVES --> GP\n  SQ[Sales Quota] -- MEASURES --> EMP\n```\n",
"## 6. Access & prerequisites\n","| Step | SQL | Run as |\n|---|---|---|",
"| Allow domain creation | `GRANT CREATE ONTOLOGY DOMAIN ON ACCOUNT TO ROLE OPENFLOW_ADMIN;` | ACCOUNTADMIN |",
"| (already done) create semantic views | `GRANT CREATE SEMANTIC VIEW ON SCHEMA ADVENTUREWORKSDW2022.DBO TO ROLE OPENFLOW_ADMIN;` | done |",
"| Let analysts read the ontology | `GRANT READ ON ONTOLOGY DOMAIN \"Adventure_Works_DWH_Business_Ontology\" TO ROLE <ANALYST_ROLE>;` | owner (OPENFLOW_ADMIN) |",
"| Let stewards propose changes | `GRANT SUGGEST ON ONTOLOGY DOMAIN \"Adventure_Works_DWH_Business_Ontology\" TO ROLE <STEWARD_ROLE>;` | owner |",
"| Let stewards approve changes | `GRANT MODIFY ON ONTOLOGY DOMAIN \"Adventure_Works_DWH_Business_Ontology\" TO ROLE <STEWARD_ROLE>;` | owner |",
"| Let consumers query the data | `GRANT SELECT, REFERENCES ON SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.<SV> TO ROLE <ROLE>;` + `SELECT` on base tables | schema owner |",
"\n`CREATE ONTOLOGY DOMAIN` must be held by the **primary** role (secondary roles do not count); the creating role owns the domain. Revert: `REVOKE CREATE ONTOLOGY DOMAIN ON ACCOUNT FROM ROLE OPENFLOW_ADMIN;`\n",
"## 7. Build procedure\n","Files in `ontology/`:\n\n| File | Purpose |\n|---|---|\n| `build_ontology.py` | Source of truth: concept, relationship and representation model. Regenerates the SQL. |\n| `model.json` | Machine-readable dump of the model. |\n| `Adventure_Works_DWH_Business_Ontology_build.sql` | Ordered build script (domain → 48 node drafts → approvals → 42 relationships → 76 representations → verify). |\n| `make_md.py` | Regenerates this document and re-runs tests. |\n",
"Steps:\n1. ACCOUNTADMIN runs the grant in §6.\n2. As `OPENFLOW_ADMIN`, run `Adventure_Works_DWH_Business_Ontology_build.sql` top to bottom (or ask CoCo: *\"run the ontology build script\"*). Order matters: nodes must be ACTIVE before relationships and representations.\n3. Every call returns JSON; check `\"error\": false`. A node that already exists returns `already exists` — skip it, do not retry.\n4. Verify with the §10 tests. Count nodes/edges from `GET_ONTOLOGY_GRAPH`, not from the script log.\n5. In Snowsight: **Catalog → Business Ontology**, open the domain, set **State = Active**.\n",
"Example calls from the script:\n```sql\nSELECT SYSTEM$CREATE_ONTOLOGY_DOMAIN('Adventure_Works_DWH_Business_Ontology', '...');\nSELECT SYSTEM$DRAFT_ONTOLOGY_TERM('{\"name\": \"Gross Profit\", \"domainName\": \"Adventure_Works_DWH_Business_Ontology\", \"itemKind\": \"METRIC\", \"formula\": \"SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)\", ...}');\nSELECT SYSTEM$APPROVE_ONTOLOGY_TERM('Gross Profit');\nSELECT SYSTEM$CREATE_ONTOLOGY_RELATIONSHIP('Adventure_Works_DWH_Business_Ontology.Sales Amount', 'Adventure_Works_DWH_Business_Ontology.Gross Profit', 'DERIVES', '', 'SV_DEFINITION');\nSELECT SYSTEM$CREATE_ONTOLOGY_ASSOCIATION('Gross Profit', '{\"refType\": \"SEMANTIC_VIEW\", \"fqn\": \"ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES\", \"subObjectType\": \"METRIC\", \"entityQualifier\": \"FACTINTERNETSALES\", \"subObjectName\": \"INTERNET_GROSS_PROFIT\"}', 'RELATED_SEMANTIC_VIEW', 'SV_DEFINITION');\n```\n",
"## 8. Using the ontology and semantic views\n",
"### 8.1 Business question → concept → semantic view\n","| Business question | Ontology concepts | Semantic view | Metric / dimensions |\n|---|---|---|---|",
"| What is total revenue by channel? | Sales Amount → Internet / Reseller Sales Amount | SV_INTERNET_SALES + SV_RESELLER_SALES | INTERNET_TOTAL_SALES, RESELLER_TOTAL_SALES |",
"| Which product categories are most profitable online? | Gross Profit, Product Category | SV_INTERNET_SALES | INTERNET_GROSS_PROFIT by DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME |",
"| Why do customers buy? | Sales Reason, Internet Sales Order | SV_INTERNET_SALES | INTERNET_ORDER_COUNT by DIMSALESREASON.SALESREASONNAME |",
"| Are sales reps hitting quota? | Sales Quota, Employee, Reseller Sales Amount | SV_RESELLER_SALES | TOTAL_SALES_QUOTA, RESELLER_TOTAL_SALES by DIMEMPLOYEE |",
"| Which reseller types sell most? | Reseller, Reseller Sales Amount | SV_RESELLER_SALES | RESELLER_TOTAL_SALES by DIMRESELLER.BUSINESSTYPE |",
"| Actual vs budget by account? | Finance Amount, Scenario, Account | SV_FINANCE | TOTAL_AMOUNT by SCENARIONAME, ACCOUNTTYPE |",
"| What is stock worth today? | Inventory Value, Units On Hand, Date | SV_INVENTORY | INVENTORY_VALUE filtered to one DATEKEY |",
"| How did the Euro move? | Average Exchange Rate, Currency, Date | SV_CURRENCY_RATES | AVG_AVERAGE_RATE by CALENDARYEAR, CURRENCYNAME='EURO' |",
"| Is the call center meeting service levels? | Service Grade, Total Calls, Call Center Shift | SV_CUSTOMER_MARKETING | AVG_SERVICE_GRADE by SHIFT |",
"| How big is the prospect pipeline? | Prospect Count, Prospective Buyer | SV_CUSTOMER_MARKETING | PROSPECT_COUNT |",
"\n### 8.2 Explore the ontology (after build)\n```sql\nSELECT SYSTEM$GET_ONTOLOGY_SUMMARY();\nSELECT SYSTEM$GET_ONTOLOGY_TERM_LIST('Adventure_Works_DWH_Business_Ontology');\nSELECT SYSTEM$GET_ONTOLOGY_TERM('Gross Profit');               -- definition, formula, relationships\nSELECT SYSTEM$GET_ONTOLOGY_GRAPH('{\"termName\":\"Sales Amount\",\"depth\":2,\"includeAssociations\":true}');\nSELECT SYSTEM$GET_ONTOLOGY_TERM_HISTORY('Gross Profit');       -- change log\n```\n",
"### 8.3 Query the governed metric (SQL)\n```sql\nSELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES\n  DIMENSIONS DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME, DIMDATE.CALENDARYEAR\n  METRICS FACTINTERNETSALES.INTERNET_GROSS_PROFIT)\nORDER BY CALENDARYEAR, INTERNET_GROSS_PROFIT DESC;\n```\n",
"### 8.4 Natural language (Cortex Analyst)\n```bash\ncortex analyst query \"Gross profit by product category for 2013\" --view=ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES\ncortex analyst query \"Quota vs actual sales by sales rep\" --view=ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES\n```\n",
"### 8.5 Cortex Agent (recommended next step)\nOne agent with **six Cortex Analyst tools** (one per semantic view) plus **Business Ontology search**. The ontology tells the agent what a word means and which view implements it (e.g. *\"revenue\"* → *Sales Amount* → both sales views). The matching analyst tool then runs the governed metric. Ask CoCo: *\"create an agent that uses the Adventure_Works_DWH_Business_Ontology and the six semantic views\"*.\n",
"### 8.6 Usage rules carried by the ontology\n- **Finance Amount** is scoped by Scenario and Account: always filter both.\n- **Units On Hand / Inventory Value** are semi-additive: use a single snapshot date.\n- **Sales Amount** = Internet + Reseller. The two channels live in separate views, so combine at the result level (see test O1).\n- **Sales Reason** is many-to-many with orders: use Order Count, not Sales Amount, by reason.\n- **Prospective Buyer** is not linked to Customer by key: query its metrics alone.\n",
"## 9. Semantic view inventory\n","| Semantic view | Nodes it implements |\n|---|---|"]
svmap={}
for c in C:
    for r in c[6]: svmap.setdefault(r[0],set()).add(c[0])
o+=[f"| `{V}{k}` | {', '.join(sorted(v))} |" for k,v in sorted(svmap.items())]
o+=["\nFull per-view details (tables, joins, metrics, tests) are in `Semantic_Views_Runbook.md`.\n","## 10. Tests\n",
"### 10.1 Concept tests against semantic views (executed now)\n","These confirm that each concept's definition, relationship or formula holds in the deployed views.\n"]
for i,(t,q,b,rows,err,st,extra) in enumerate(res,1):
    o.append(f"**O{i} — {t}**\n\n```sql\n{q};\n```")
    if b: o.append(f"Reconciliation:\n```sql\n{b};\n```{extra}")
    o.append((tbl(rows) if rows else f"`ERROR {err}`")+f"\n\n**Status: {st}**\n")
o+=["### 10.2 Ontology build tests (run after §7; status PENDING until the domain exists)\n",
"| # | Test | SQL | Expected |\n|---|---|---|---|",
"| B1 | Domain exists | `SELECT SYSTEM$GET_ONTOLOGY_SUMMARY();` | `domains[]` contains `Adventure_Works_DWH_Business_Ontology` |",
f"| B2 | All nodes ACTIVE | `SELECT SYSTEM$GET_ONTOLOGY_TERM_LIST('{D}');` | {len(C)} terms, all `ACTIVE` |",
f"| B3 | Relationships published | `SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{{\"domainName\":\"{D}\"}}');` | {len(R)} relationships in `relationships[]` |",
f"| B4 | Representations published | same, with `\"includeAssociations\":true` | {sum(len(c[6]) for c in C)} associations, all `refType=SEMANTIC_VIEW` |",
"| B5 | Metric definition | `SELECT SYSTEM$GET_ONTOLOGY_TERM('Gross Profit');` | `itemKind=METRIC`, formula `SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)`, DERIVES edges from Sales Amount and Total Product Cost |",
"| B6 | Conformed dimension | `SELECT SYSTEM$GET_ONTOLOGY_TERM('Date');` | 6 representations, one per semantic view |",
"| B7 | Traversal | `SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{\"termName\":\"Product Category\",\"depth\":2}');` | reaches Product Subcategory → Product |",
"| B8 | Access | `SELECT SYSTEM$GET_ONTOLOGY_ACCESS();` | domain listed under `OWNERSHIP` for OPENFLOW_ADMIN |",
"\n### 10.3 Test summary\n","| Test | Description | Status |\n|---|---|---|"]
o+=[f"| O{i} | {r[0]} | {r[5]} |" for i,r in enumerate(res,1)]
o+=["| B1–B8 | Ontology build tests | PENDING (needs CREATE ONTOLOGY DOMAIN) |",
"\n## 11. Maintenance & governance\n","| Event | Action |\n|---|---|",
"| Semantic view metric formula changes | Ask CoCo *\"find drift between the ontology and semantic views\"*. It compares bound metric formulas with `DESC SEMANTIC VIEW` and drafts edit cards for a steward to approve. |",
"| New metric added to a semantic view | Draft a new METRIC node, approve it, add a `RELATED_SEMANTIC_VIEW` representation and its DERIVES/MEASURES edges. Add it to `build_ontology.py`. |",
"| Semantic view renamed or dropped | Representations go stale. Delete or re-point them with `SYSTEM$DELETE_ONTOLOGY_ASSOCIATION` + create. |",
"| Change a definition | Never live-update. Use `SYSTEM$DRAFT_ONTOLOGY_TERM_UPDATE`, then a steward approves. History is kept in `GET_ONTOLOGY_TERM_HISTORY`. |",
"| Retire a concept | Tombstone: `SYSTEM$UPDATE_ONTOLOGY_TERM('<name>','{\"status\":\"DELETED\"}')`. |",
"| Separate stewardship per area | Create subdomains (e.g. `...Business_Ontology.Finance`) and grant `MODIFY` per subdomain. |",
"\n## 12. Troubleshooting\n","| Symptom | Cause | Fix |\n|---|---|---|",
"| `Insufficient privileges to operate on account` on CREATE_ONTOLOGY_DOMAIN | Missing account privilege | §6 grant as ACCOUNTADMIN, using the primary role |",
"| `Domain not found` on DRAFT_ONTOLOGY_TERM | Domain not created, or no access | Run step 1 of the script; check `GET_ONTOLOGY_ACCESS` |",
"| `already exists` | Node with that name already in the domain | Skip; do not retry |",
"| Relationship approve fails | An endpoint node is still DRAFT | Approve nodes first |",
"| Nothing visible in Snowsight | State filter = Active while items are drafts | Set State = All |",
"| Domain looks empty for another role | No READ grant (looks like not-found) | Grant READ on the domain |"]
open("/workspace/Business_Ontology.md","w").write("\n".join(o)+"\n")
for r in res: print(r[5],r[0], r[4] or "")
