# SQL_Server_to_Snowflake_Openflow_Project

End-to-end implementation of replicating an on-prem SQL Server data warehouse (`AdventureWorksDW2022`, Fact and Dim tables) into Snowflake with **Snowflake Openflow**, then building a governed analytics layer on top of it with **Semantic Views** and a **Business Ontology**.

| Layer | What it delivers |
|---|---|
| Ingestion | 31 tables (~1.06M rows) replicated from SQL Server 2022 Express to `ADVENTUREWORKSDW2022.DBO` (snapshot + ongoing Change Tracking replication) |
| Validation | Source vs target row-count reconciliation: **31/31 tables PASS** |
| Semantic layer | 6 semantic views (internet sales, reseller sales, finance, inventory, currency rates, customer & marketing) |
| Business Ontology | Domain `Adventure_Works_DWH_Business_Ontology`: 48 concepts, 42 relationships, 76 links to semantic views |
| Documentation | Developer Guide (.docx), ER/architecture diagrams, runbooks |

## Architecture

```
SQL Server (laptop, TCP 1433, Change Tracking)
      ^
      |  DCP agent (Docker on the PC, outbound 443 only)
      v
Snowflake Data Connectivity Proxy SQLSERVER_DCP  +  EAI SQLSERVER_DCP_EAI
      |
Openflow runtime OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M (MEDIUM)
      |   connector: sqlserver-multidatabase (gen 1, configured via nipyapi)
      v
ADVENTUREWORKSDW2022.DBO  (31 tables + *_JOURNAL_* staging tables)
      |
Semantic Views (SV_*)  -->  Business Ontology  -->  Cortex Analyst / Cortex Agents
```

The Openflow deployment runs in Snowflake's cloud and cannot reach `localhost`. The Data Connectivity Proxy (DCP) gives it private access to the SQL Server without inbound firewall ports or a public IP.

## Repository structure

```
.
├── README.md
├── SKILL.md                         # End-to-end setup runbook (phases 0-9)
├── SQLServer.json                   # Full Openflow connector flow export
├── Snapshot_Load.json               # Snapshot Load process group export
├── Incremental_Load.json            # Incremental Load process group export
├── Snowflake_*.PNG                  # Screenshots of the deployed solution
├── Business_Ontology/               # Ontology model, build SQL, generators, docs
├── Data_Validations/                # Row-count reconciliation script + report
├── Developer_Guide/                 # Word developer guide, generators, diagrams
├── Semantic_Views/                  # 6 semantic view YAMLs, build scripts, runbook
└── .vscode/settings.json            # Editor file associations only
```


**End to End Developer Guide chapters:**

1. Introduction
2. Solution Architecture
3. Prerequisites
4. SQL Server Installation and Configuration
5. Source Data Model
6. Preparing SQL Server for Replication
7. Snowflake Configuration
8. Data Connectivity Proxy Agent (Docker)
9. Runtime API Access (nipyapi and PAT)
10. Deploying and Configuring the Connector
11. Target Data Model in Snowflake
12. Validation
13. Security Model
14. Operations and Monitoring
15. Troubleshooting

Appendices: A `sqlserver_prep.sql`, B object inventory, C teardown, D references.


## 1. Setup runbook: `SKILL.md`

A step-by-step runbook, proven on SQL Server 2022 Express (`localhost\SQLEXPRESS`), Windows 10, Docker Desktop and the Openflow deployment `Snowflake_SQL_Server_Deployment`.

| Phase | Summary |
|---|---|
| 0. Discovery | Find the SQL Server instance, inventory tables/PKs, and check the Openflow deployment, runtimes and DCP availability |
| 1. Prepare SQL Server | Add missing primary keys, enable **Change Tracking** (2-day retention), create the `openflow_user` login and grants, enable mixed-mode auth and TCP 1433 |
| 2. Snowflake base objects | `ADVENTUREWORKSDW2022`, `OPENFLOW_DB.INFRA`, role `OPENFLOW_SQLSERVER_ROLE`, warehouse grants |
| 3. Runtime | `OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M` (must be MEDIUM or larger; the node type can't be changed after creation) |
| 4. DCP networking | Network rule (`DATA_CONNECTIVITY_PROXY_EGRESS`, FQDN `host.local:1433`), EAI, DCP object |
| 5. DCP agent | Bootstrap token, `snowflakedb/dcp-client` Docker container with `--add-host` |
| 6. nipyapi + PAT | Runtime API access with a programmatic access token; network policy requirement for PATs |
| 7. Connector | Deploy `sqlserver-multidatabase`, set parameters, upload the MSSQL JDBC driver |
| 8. Verify & start | `verify_config`, `start_flow`, row-count check |
| 9. Canvas sign-in | Use the `OPENFLOW_ADMIN` default role (admin default roles block canvas sign-in) |

It also includes an operations checklist and a troubleshooting map of the pitfalls hit during the build.

## 2. Openflow flow definitions (`*.json`)

`SQLServer.json` is the full connector. `Snapshot_Load.json` and `Incremental_Load.json` are standalone exports of its two main subtrees.

```
SQLServer
├── Stream Staleness Prevention   # SHOW STREAMS + SYSTEM$STREAM_HAS_DATA keeps journal streams fresh
├── Incremental Load              # Reads CT changes -> Snowpipe Streaming -> journal table -> MERGE
│   └── Create Journal Table      # Journal table + stream creation
├── Metrics                       # Latency, ingestion-time and table-status metrics
└── Snapshot Load                 # Table discovery, schema/table creation, initial load
    └── Perform Snapshot Load
        └── Reload Existing Snapshot Table   # _ARCHIVE_<epoch> clone, TRUNCATE, schema reconcile
```

- **Parameter contexts:**
  - *SQLServer Source Parameters* (connection URL, credentials, JDBC driver, 10-second query interval)
  - *SQLServer Destination Parameters* (database, schema pattern, role, warehouse, authentication strategy)
  - *SQLServer Ingestion Parameters* (table regex, ingestion type, batch size, merge CRON)
- **Key settings:**

  | Parameter | Value |
  |---|---|
  | Destination Database | `ADVENTUREWORKSDW2022` |
  | Destination Schema Pattern | `${source.schema.name}` (gives schema `DBO`) |
  | Snowflake Role | `OPENFLOW_SQLSERVER_ROLE` |
  | Snowflake Warehouse | `COMPUTE_WH` |
  | Authentication Strategy | `SNOWFLAKE_MANAGED` |
  | Object Identifier Resolution | `CASE_INSENSITIVE` |
  | Included Table Regex | `AdventureWorksDW2022\.dbo\..*` |
  | Ingestion Type | `full` (snapshot, then incremental) |
  | Table Storage Format | `STANDARD` |
  | Merge Task Schedule CRON | `0 * * * * ?` |

- **Target objects per table:**
  - the destination table, with `_SNOWFLAKE_*` audit columns
  - a journal table, `<TABLE>_JOURNAL_<epoch>_<n>`, with a stream on it
  - soft deletes are recorded in `_SNOWFLAKE_DELETED`

## 3. Data validation: `Data_Validations/`

| File | Purpose |
|---|---|
| `validate_counts.py` | Counts SQL Server rows live (pyodbc, `COUNT_BIG(*)`), compares them with Snowflake counts, and writes the report |
| `snowflake_counts.csv` | Snowflake per-table total rows, soft-deleted rows and last-updated time (31 tables) |
| `Data_Validation_Report.md` | Reconciliation report: **PASS, 31/31 tables, 1,060,820 rows on both sides, 0 soft deletes** |

Run: `python validate_counts.py snowflake_counts.csv`. The Snowflake export query is in the report.

## 4. Semantic Views: `Semantic_Views/`

Six semantic views in `ADVENTUREWORKSDW2022.DBO`, owned by `OPENFLOW_ADMIN`. Journal tables, system tables, `_SNOWFLAKE_*` columns and binary photo columns are excluded.

| Semantic view | Scope | Tables | Relationships | Metrics |
|---|---|---|---|---|
| `SV_INTERNET_SALES` | Online sales, customers, promotions, territories, sales reasons | 13 | 12 | 8 |
| `SV_RESELLER_SALES` | Reseller sales and sales-rep quotas | 13 | 12 | 9 |
| `SV_FINANCE` | General-ledger amounts by account, organization, department group and scenario | 6 | 5 | 1 |
| `SV_INVENTORY` | Daily inventory snapshots: units in/out, balance, value | 5 | 4 | 4 |
| `SV_CURRENCY_RATES` | Daily average and end-of-day FX rates vs USD | 4 | 4 | 2 |
| `SV_CUSTOMER_MARKETING` | Call center, surveys, prospective buyers | 8 | 6 | 6 |

| File | Purpose |
|---|---|
| `*.sv.yaml` | Semantic view definitions (one per view) |
| `gen.py` | Step 1: generates draft YAML with `cortex agent-studio sv-generate` (FastGen) |
| `post.py` | Step 2: sets primary keys, curated many-to-one joins and metrics; strips audit and binary columns |
| `runbook.py` | Runs test queries via `SEMANTIC_VIEW(...)` and writes the runbook |
| `Semantic_Views_Runbook.md` | Per-view tables, joins, metrics, caveats, test results (all PASS), operations and troubleshooting |
| `Semantic_View_Validations.PNG` | Screenshot of the validation results |

Build flow: generate, post-process, `sv-validate`, `sv-deploy`, then verify with `DESCRIBE SEMANTIC VIEW` and the tests.

Usage caveats:
- Inventory balances are semi-additive, so filter to one date.
- Filter finance amounts by scenario.
- Use distinct order counts with sales reasons (bridge-table fan-out).

## 5. Business Ontology: `Business_Ontology/`

Domain **`Adventure_Works_DWH_Business_Ontology`** defines what business terms mean and which semantic view metric implements each one. Cortex Analyst and Cortex Agents use it to map words like "revenue" to the right metric.

The concepts cover six business areas: Sales, Product, Reference, Finance, Supply Chain, and Customer & Marketing. The 48 concepts are 23 entities or dimensions and 25 metrics. The 42 relationships use the types `HAS_PART`, `HAS_VARIANT`, `DERIVES`, `MEASURES`, `CLASSIFIES`, `SCOPES` and `RELATED_TO`. The 76 links to the six semantic views are stored as `RELATED_SEMANTIC_VIEW` representations.

| File | Purpose |
|---|---|
| `build_ontology (1).py` | Source of truth for the concept/relationship model; generates the build SQL and `model.json` |
| `model.json` | Machine-readable ontology model |
| `Adventure_Works_DWH_Business_Ontology_build.sql` | Ordered build: create domain, draft and approve 48 terms, create 42 relationships and 76 associations, verify |
| `run_build.py` | Runs the build SQL statement by statement via `snow sql` and logs errors |
| `make_md.py` | Runs concept tests against the semantic views and regenerates the documentation |
| `Business_Ontology.md` | Concept catalog, relationship graph, access grants, build steps, usage, tests, governance and troubleshooting |

Prerequisite: `GRANT CREATE ONTOLOGY DOMAIN ON ACCOUNT TO ROLE OPENFLOW_ADMIN;`, run as ACCOUNTADMIN.

Test status from `Business_Ontology.md`:
- Concept tests O1–O8 against the semantic views: PASS.
- Ontology build tests B1–B8: PENDING until the domain is created.

## 6. Developer Guide: `Developer_Guide/`

| File | Purpose |
|---|---|
| `SQLServer_to_Snowflake_Openflow_Developer_Guide.docx` | Full developer guide (15 chapters + appendices) |
| `build_guide.py` | Generates the .docx (python-docx, pyodbc) |
| `diagrams.py` | Generates the diagrams (matplotlib, pyodbc) |
| `Adventure_Works_DWH_ER_Diagrams/` | `architecture`, `cdc_flow`, `network_flow`, `security`, and ER diagrams: `er_overview`, `er_internet_sales`, `er_reseller_sales`, `er_finance`, `er_inventory_other` |


## 7. Screenshots

| Image | Shows |
|---|---|
| `Snowflake_Openflow_SQL_Server_Connector_Details.PNG` | Connector configuration |
| `Snowflake_Openflow_SQL_Server_Canvas_Details.PNG` | Openflow canvas |
| `Snowflake_Openflow_SQL_Server_Snapshot_CDC_Pipeline_Details.PNG` | Snapshot + change-capture pipeline |
| `Snowflake_Openflow_Snapshot_Transformations_Details.PNG` | Snapshot Load process group |
| `Snowflake_Openflow_Data_Ingestion_Details.PNG` | Incremental ingestion |
| `Snowflake_Openflow_Metrics_Transformations.PNG` | Metrics process group |
| `Snowflake_Openflow_Stream_Staleness_Details.PNG` | Stream Staleness Prevention group |
| `Snowflake_DBO_Schema_Tables_Details.PNG` | Replicated tables in `ADVENTUREWORKSDW2022.DBO` |

## Key Snowflake objects

| Object | Name |
|---|---|
| Target database.schema | `ADVENTUREWORKSDW2022.DBO` |
| Infra database.schema | `OPENFLOW_DB.INFRA` |
| Openflow deployment / runtime | `Snowflake_SQL_Server_Deployment` / `OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M` |
| Roles | `OPENFLOW_SQLSERVER_ROLE` (runtime), `OPENFLOW_ADMIN` (canvas, semantic views, ontology) |
| Networking | `SQLSERVER_DCP_NETWORK_RULE`, `SQLSERVER_DCP_EAI`, `SQLSERVER_DCP` |
| Warehouse | `COMPUTE_WH` |

## Prerequisites and tools

- **Platform:** SQL Server 2022 (Express works) with Change Tracking, Docker Desktop, and a Snowflake account with an Openflow deployment.
- **CLIs:** `nipyapi[cli]`, Snowflake CLI (`snow`), Cortex Code CLI (`cortex`).
- **Python packages:** `pyodbc`, `pyyaml`, `python-docx`, `matplotlib`.
- **Note:** some generator scripts write to hard-coded `/workspace/...` paths and must be edited before running locally.

## Security notes

Passwords, DCP tokens and PATs are never stored in this repo. Keep them in `%USERPROFILE%\.openflow\` with ACLs restricted to your Windows user.
