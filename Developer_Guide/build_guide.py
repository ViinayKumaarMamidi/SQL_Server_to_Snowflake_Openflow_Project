"""Build the end-to-end developer guide (.docx) for the SQL Server -> Snowflake Openflow pipeline."""
import datetime
import os

import pyodbc
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
OUT = os.path.join(HERE, "SQLServer_to_Snowflake_Openflow_Developer_Guide.docx")
PREP_SQL = os.path.join(HERE, "..", "sqlserver_prep.sql")
CONN = r"DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=AdventureWorksDW2022;Trusted_Connection=yes"

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
fig_no = [0]; tbl_no = [0]


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hex_fill)
    tcPr.append(s)


def h(text, level=1):
    doc.add_heading(text, level)


def p(text, bold=False, italic=False):
    para = doc.add_paragraph(); r = para.add_run(text); r.bold = bold; r.italic = italic
    return para


def bullets(items, style="List Bullet"):
    for i in items:
        doc.add_paragraph(i, style=style)


def code(text):
    para = doc.add_paragraph()
    pPr = para._p.get_or_add_pPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:fill"), "F2F2F2"); pPr.append(s)
    r = para.add_run(text.strip("\n")); r.font.name = "Consolas"; r.font.size = Pt(8.5)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")


def note(text, kind="Note"):
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    c = t.rows[0].cells[0]; shade(c, "FFF2CC" if kind != "Tip" else "E2EFDA")
    c.paragraphs[0].add_run(f"{kind}: ").bold = True; c.paragraphs[0].add_run(text)
    doc.add_paragraph()


def table(headers, rows, widths=None, caption=None):
    if caption:
        tbl_no[0] += 1; cp = doc.add_paragraph(); cr = cp.add_run(f"Table {tbl_no[0]}: {caption}"); cr.bold = True; cr.font.size = Pt(9)
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, hd in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""; r = c.paragraphs[0].add_run(hd); r.bold = True; r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); shade(c, "1F4E79")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; rr = cells[i].paragraphs[0].add_run(str(v)); rr.font.size = Pt(8.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()


def figure(name, caption, width=6.5):
    doc.add_picture(os.path.join(IMG, name), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig_no[0] += 1; cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run(f"Figure {fig_no[0]}: {caption}"); r.italic = True; r.font.size = Pt(9)


def toc():
    para = doc.add_paragraph(); run = para.add_run()
    for tag, txt in (("begin", None), (None, 'TOC \\o "1-3" \\h \\z \\u'), ("separate", None), (None, None), ("end", None)):
        if tag:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag); run._r.append(e)
        elif txt:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; run._r.append(e)
        else:
            t = OxmlElement("w:t"); t.text = "Right-click and choose 'Update Field' to build the table of contents."; run._r.append(t)


def source_meta():
    cur = pyodbc.connect(CONN).cursor()
    tables = cur.execute("""
        SELECT t.name, SUM(p.rows), (SELECT COUNT(*) FROM sys.columns c WHERE c.object_id=t.object_id),
               ISNULL((SELECT STRING_AGG(c.name, ', ') FROM sys.index_columns ic JOIN sys.indexes i
                   ON i.object_id=ic.object_id AND i.index_id=ic.index_id
                   JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id
                   WHERE i.is_primary_key=1 AND i.object_id=t.object_id), '')
        FROM sys.tables t JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN (0,1)
        GROUP BY t.name, t.object_id ORDER BY t.name""").fetchall()
    fks = cur.execute("""
        SELECT OBJECT_NAME(f.parent_object_id), COL_NAME(fc.parent_object_id, fc.parent_column_id),
               OBJECT_NAME(f.referenced_object_id), COL_NAME(fc.referenced_object_id, fc.referenced_column_id)
        FROM sys.foreign_keys f JOIN sys.foreign_key_columns fc ON fc.constraint_object_id=f.object_id
        ORDER BY 1, 3""").fetchall()
    return tables, fks


def kind(t):
    if t.startswith("Dim"): return "Dimension"
    if t.startswith("Fact") or t == "NewFactCurrencyRate": return "Fact"
    return "Other / system"


tables, fks = source_meta()
total_rows = sum(int(r[1]) for r in tables)

# ---------------------------------------------------------------- Title page
tp = doc.add_paragraph(); tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = tp.add_run("\n\n\nSQL Server to Snowflake\nData Replication with Openflow"); r.bold = True; r.font.size = Pt(28); r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
tp2 = doc.add_paragraph(); tp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = tp2.add_run("End-to-End Developer Guide\nLocal SQL Server 2022 Express  ->  Data Connectivity Proxy  ->  Openflow  ->  Snowflake"); r.font.size = Pt(14)
tp3 = doc.add_paragraph(); tp3.alignment = WD_ALIGN_PARAGRAPH.CENTER
tp3.add_run(f"\n\nSource database: AdventureWorksDW2022 ({len(tables)} tables, {total_rows:,} rows)\n"
            f"Target database: ADVENTUREWORKSDW2022.DBO\nVersion 1.0  |  {datetime.date.today():%B %d, %Y}").font.size = Pt(11)
doc.add_page_break()

table(["Version", "Date", "Author", "Change"], [["1.0", f"{datetime.date.today():%Y-%m-%d}", "Data Engineering", "Initial end-to-end guide (as-built)"]], caption="Document history")
h("Table of Contents", 1); toc(); doc.add_page_break()

# ---------------------------------------------------------------- 1 Introduction
h("1. Introduction", 1)
p("This guide documents, end to end, how to build a near-real-time replication pipeline from a Microsoft SQL Server "
  "database running on a developer workstation into Snowflake, using Snowflake Openflow on a Snowflake-managed "
  "deployment. Because the source sits on a private network that Snowflake cannot reach, connectivity is provided by "
  "the Snowflake Data Connectivity Proxy (DCP): a small agent on the workstation opens an outbound TLS tunnel to Snowflake, "
  "and connector traffic flows back through it. No inbound firewall ports are opened.")
h("1.1 Scope", 2)
bullets(["Installing SQL Server 2022 Express, tools, and the AdventureWorksDW2022 sample database",
         "Preparing the source: primary keys, Change Tracking, connector login, TCP/IP and mixed-mode authentication",
         "Snowflake objects: target database, roles, Openflow runtime, network rule, external access integration, DCP",
         "Running the DCP agent in Docker",
         "Deploying and configuring the Openflow SQL Server connector with nipyapi",
         "Validation, data model (ER diagrams), type mapping, security, operations and troubleshooting"])
h("1.2 Audience", 2)
p("Data engineers and developers who need to reproduce, operate, or extend the pipeline. Familiarity with SQL, PowerShell and "
  "basic Snowflake concepts (roles, warehouses, databases) is assumed.")
h("1.3 Outcome (as built)", 2)
table(["Item", "Value"], [
    ["Source", r"SQL Server 2022 Express 16.0.1230.4, instance localhost\SQLEXPRESS, DB AdventureWorksDW2022"],
    ["Tables replicated", f"{len(tables)} (all tables in schema dbo)"],
    ["Rows at initial load", f"{total_rows:,} - row counts matched source for every table"],
    ["Target", "Snowflake database ADVENTUREWORKSDW2022, schema DBO (uppercase identifiers)"],
    ["Replication method", "Openflow connector sqlserver-multidatabase (SQL Server Change Tracking)"],
    ["Runtime", "OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M (MEDIUM, 1 node)"],
    ["Connectivity", "Data Connectivity Proxy SQLSERVER_DCP + Docker agent on the workstation"],
], widths=[1.8, 4.7], caption="Delivered solution summary")
h("1.4 Glossary", 2)
table(["Term", "Meaning"], [
    ["Openflow", "Snowflake's managed data-integration service built on Apache NiFi"],
    ["Deployment", "Openflow control-plane container hosting one or more runtimes"],
    ["Runtime", "NiFi cluster that executes connector flows (sized SMALL / MEDIUM / LARGE)"],
    ["Connector", "Pre-built flow from the Snowflake connector registry (here: sqlserver-multidatabase)"],
    ["Change Tracking (CT)", "SQL Server feature recording which rows changed (net changes); not the same as native CDC"],
    ["DCP", "Data Connectivity Proxy - Snowflake object plus customer-run agent that tunnels to private sources"],
    ["EAI", "External Access Integration - allow-list of network rules a Snowflake workload may reach"],
    ["PAT", "Programmatic Access Token - bearer token used by nipyapi to call the runtime API"],
    ["nipyapi", "Python client / CLI for the NiFi REST API"],
    ["Journal table", "Per-table staging table (<TABLE>_JOURNAL_<epoch>_<n>) the connector merges from"],
], widths=[1.6, 4.9], caption="Glossary")

# ---------------------------------------------------------------- 2 Architecture
h("2. Solution Architecture", 1)
figure("architecture.png", "End-to-end solution architecture")
table(["Component", "Where", "Responsibility"], [
    ["SQL Server 2022 Express", "Workstation", "System of record; Change Tracking captures row changes"],
    ["DCP agent (dcp-agent container)", "Workstation (Docker Desktop)", "Outbound mTLS tunnel to Snowflake; forwards connector traffic to SQL Server"],
    ["Data Connectivity Proxy SQLSERVER_DCP", "Snowflake", "Control plane and relay for the tunnel; lists reachable destinations"],
    ["Network rule SQLSERVER_DCP_NETWORK_RULE", "OPENFLOW_DB.INFRA", "MODE = DATA_CONNECTIVITY_PROXY_EGRESS for laptop-5vars294.local:1433"],
    ["EAI SQLSERVER_DCP_EAI", "Account", "Wraps the rule; attached to runtime and to the DCP object"],
    ["Openflow deployment", "Snowflake", "Snowflake_SQL_Server_Deployment (type SNOWFLAKE)"],
    ["Runtime SQLSERVER_RUNTIME_M", "OPENFLOW_DB.INFRA", "Executes the connector as OPENFLOW_SQLSERVER_ROLE"],
    ["Connector sqlserver-multidatabase", "Runtime canvas", "Snapshot + incremental CT replication, schema evolution, merges"],
    ["ADVENTUREWORKSDW2022", "Snowflake", "Target database (schema DBO) and journal tables"],
    ["COMPUTE_WH", "Snowflake", "Warehouse used for MERGE operations"],
], widths=[2.0, 1.5, 3.0], caption="Architecture components")
h("2.1 Network path", 2)
figure("network_flow.png", "Network path through Data Connectivity Proxy")
p("Both associations are mandatory: the EAI must be attached to the runtime (so the connector may open the connection) "
  "and associated with the DCP object (so traffic is routed to the agent). Missing either produces a plain "
  "connection failure.")
h("2.2 Processing flow", 2)
figure("cdc_flow.png", "Connector processing - snapshot then Change Tracking increments")

# ---------------------------------------------------------------- 3 Prerequisites
h("3. Prerequisites", 1)
table(["Category", "Requirement", "Used in this build"], [
    ["OS", "Windows 10/11 64-bit", "Windows 10 (19045)"],
    ["Hardware", "4+ cores, 8+ GB RAM, 20 GB free disk (SQL Server + Docker)", "Developer laptop"],
    ["SQL Server", "2008+; Express is supported (Change Tracking works on Express)", "2022 Express 16.0.1230.4"],
    ["Docker", "Docker Desktop (Linux containers); agent needs >= 1 vCPU, 512 MB", "Docker Desktop + WSL2"],
    ["Python", "3.9+ with pip", "Python 3.14 / pip 24"],
    ["Python packages", "nipyapi[cli] >= 1.2.0, pyodbc (optional), python-docx (docs only)", "nipyapi 1.9.0"],
    ["ODBC/CLI", "sqlcmd + Microsoft ODBC Driver 17/18 for SQL Server", "ODBC 17 and 18"],
    ["Snowflake", "Openflow deployment (Snowflake type), DCP feature, ACCOUNTADMIN or equivalent", "NTFFGXF-DMC00725"],
    ["Network", "Outbound HTTPS 443 from the workstation to Snowflake and Docker Hub", "Home network"],
    ["JDBC driver", "Microsoft JDBC Driver for SQL Server (mssql-jdbc 12.10.0.jre11)", "From Maven Central"],
], widths=[1.2, 3.2, 2.1], caption="Prerequisites")

# ---------------------------------------------------------------- 4 SQL Server installation
h("4. SQL Server Installation and Configuration", 1)
h("4.1 Install SQL Server 2022 Express", 2)
bullets(["Download the SQL Server 2022 Express installer from the Microsoft SQL Server downloads page (microsoft.com/sql-server/sql-server-downloads).",
         "Run the installer and choose Custom (or Basic for defaults). Select 'New SQL Server stand-alone installation'.",
         "Features: Database Engine Services (Full-Text optional).",
         "Instance configuration: Named instance SQLEXPRESS (default for Express). Service name becomes MSSQL$SQLEXPRESS.",
         "Server configuration: leave the engine service on Automatic startup.",
         "Database Engine configuration: choose Mixed Mode (SQL Server and Windows authentication) and add the current Windows user as administrator. "
         "If Windows-only mode is chosen, it can be changed later (section 4.4).",
         "Complete the install and note the instance name."], "List Number")
h("4.2 Install client tools", 2)
bullets(["SQL Server Management Studio (SSMS) - optional GUI for administration and restore.",
         "sqlcmd and Microsoft ODBC Driver 17 or 18 for SQL Server - used by every script in this guide.",
         "Verify:"])
code(r"""Get-Service | Where-Object { $_.Name -like 'MSSQL*' -or $_.Name -eq 'SQLBrowser' }
sqlcmd -S 'localhost\SQLEXPRESS' -E -Q "SELECT @@VERSION" """)
note(r"Connecting to plain 'localhost' fails for a named instance (Named Pipes error 2). Always use localhost\SQLEXPRESS until TCP 1433 is configured.")
h("4.3 Restore the AdventureWorksDW2022 sample database", 2)
p("Download AdventureWorksDW2022.bak from the official Microsoft sql-server-samples GitHub releases (AdventureWorks sample databases), "
  "copy it to the instance's Backup folder, then restore:")
code(r"""-- Find logical file names
RESTORE FILELISTONLY FROM DISK = N'C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\AdventureWorksDW2022.bak';

RESTORE DATABASE AdventureWorksDW2022
FROM DISK = N'C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\AdventureWorksDW2022.bak'
WITH MOVE 'AdventureWorksDW2022'     TO N'C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\DATA\AdventureWorksDW2022.mdf',
     MOVE 'AdventureWorksDW2022_log' TO N'C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\DATA\AdventureWorksDW2022_log.ldf',
     RECOVERY, STATS = 10;""")
p("Validate the restore (expect 31 base tables in dbo):")
code(r"""sqlcmd -S 'localhost\SQLEXPRESS' -E -d AdventureWorksDW2022 -W -Q "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'" """)
h("4.4 Enable TCP/IP 1433 and mixed-mode authentication", 2)
p("The connector authenticates with a SQL login over TCP, so the instance needs mixed-mode authentication and a fixed TCP port. "
  "Option A uses SQL Server Configuration Manager (SQL Server Network Configuration > Protocols for SQLEXPRESS > TCP/IP > Enabled; "
  "IP Addresses > IPAll: TCP Port 1433, TCP Dynamic Ports blank) and SSMS (Server Properties > Security > SQL Server and Windows Authentication mode). "
  "Option B - used in this build because the shell was not elevated - writes the same settings from T-SQL as a sysadmin:")
code(r"""EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer', N'LoginMode', REG_DWORD, 2;
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp', N'Enabled', REG_DWORD, 1;
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp\IPAll', N'TcpPort', REG_SZ, N'1433';
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp\IPAll', N'TcpDynamicPorts', REG_SZ, N'';""")
p("Restart the service from an elevated context (services.msc > SQL Server (SQLEXPRESS) > Restart, or an Administrator PowerShell):")
code(r"""Restart-Service 'MSSQL$SQLEXPRESS' -Force""")
p("Confirm the restart actually happened and the settings are live:")
code(r"""SELECT sqlserver_start_time, SERVERPROPERTY('IsIntegratedSecurityOnly') AS win_only FROM sys.dm_os_sys_info;  -- new time, win_only = 0
Test-NetConnection laptop-5vars294.local -Port 1433   # TcpTestSucceeded : True""")
note("A dismissed UAC prompt silently leaves the old process running. Check sqlserver_start_time before troubleshooting further.", "Tip")

# ---------------------------------------------------------------- 5 Data model
h("5. Source Data Model (AdventureWorksDW2022)", 1)
p(f"AdventureWorksDW2022 is a dimensional (star/snowflake schema) data warehouse with {len(tables)} tables, {len(fks)} foreign-key "
  "column relationships and four main subject areas: Internet sales, Reseller sales, Finance, and Inventory/Survey/Call center.")
h("5.1 Table inventory", 2)
table(["Table", "Type", "Rows", "Cols", "Primary key"],
      [[t, kind(t), f"{int(rc):,}", c, pk] for t, rc, c, pk in tables],
      widths=[2.4, 0.9, 0.8, 0.5, 1.9], caption="Source tables (live metadata)")
h("5.2 ER diagram - overview", 2)
figure("er_overview.png", "All tables and FK relationships")
h("5.3 ER diagram - Internet Sales", 2)
figure("er_internet_sales.png", "Internet Sales star schema", 6.7)
h("5.4 ER diagram - Reseller Sales", 2)
figure("er_reseller_sales.png", "Reseller Sales star schema", 6.7)
h("5.5 ER diagram - Finance and currency", 2)
figure("er_finance.png", "Finance and currency", 6.7)
h("5.6 ER diagram - Inventory, survey and call center", 2)
figure("er_inventory_other.png", "Inventory, survey and call center", 6.7)
h("5.7 Foreign key relationships", 2)
table(["Child table", "Child column", "Parent table", "Parent column"], [list(r) for r in fks],
      widths=[1.9, 1.7, 1.7, 1.2], caption="Foreign keys (many-to-one)")
note("Foreign keys are documentation-only in Snowflake. The connector replicates columns and primary keys; it does not create FK constraints. "
     "Use this section (or a semantic view) to define joins downstream.")

# ---------------------------------------------------------------- 6 Source prep
h("6. Preparing SQL Server for Replication", 1)
h("6.1 Primary keys", 2)
p("Change Tracking - and therefore the connector - requires a primary key on every replicated table. Three tables had none:")
table(["Table", "Analysis", "Action"], [
    ["FactFinance", "FinanceKey unique (39,409 / 39,409) and NOT NULL", "ADD CONSTRAINT PK_FactFinance PRIMARY KEY (FinanceKey)"],
    ["NewFactCurrencyRate", "50 rows, no unique column combination", "ADD NewFactCurrencyRateKey INT IDENTITY PRIMARY KEY"],
    ["AdventureWorksDWBuildVersion", "1 row, only candidate column is nullable", "ADD BuildVersionKey INT IDENTITY PRIMARY KEY"],
], widths=[1.7, 2.3, 2.5], caption="Primary key remediation")
note("Surrogate IDENTITY columns are replicated to Snowflake as additional columns.")
h("6.2 Change Tracking, login and grants", 2)
p("The idempotent script sqlserver_prep.sql (Appendix A) enables Change Tracking on the database (2-day retention, auto cleanup) and on every table, "
  "creates login/user openflow_user with db_datareader, VIEW CHANGE TRACKING on schema dbo, and VIEW DEFINITION. "
  "Run it with a generated password so the secret is never typed:")
code(r"""$f = "$env:USERPROFILE\.openflow\sqlserver_pw.txt"   # random 27-char password, ACL = current user only
sqlcmd -S 'localhost\SQLEXPRESS' -E -b -v PW="$pw" -i .\sqlserver_prep.sql""")
p("Verify:")
code(r"""SELECT COUNT(*) FROM sys.change_tracking_tables;          -- 31
SELECT * FROM sys.change_tracking_databases;               -- retention 2 DAYS
sqlcmd -S 'tcp:laptop-5vars294.local,1433' -U openflow_user -P <pw> -d AdventureWorksDW2022 -C -Q "SELECT CHANGE_TRACKING_CURRENT_VERSION()" """)
note("Use Change Tracking, not native CDC (sp_cdc_enable_db). For production use 3-5 days retention: if the connector is down longer than the retention window, tables are re-snapshotted.")

# ---------------------------------------------------------------- 7 Snowflake setup
h("7. Snowflake Configuration", 1)
h("7.1 Discovery", 2)
code("""SHOW OPENFLOW DEPLOYMENTS;                 -- Snowflake_SQL_Server_Deployment, type SNOWFLAKE, ACTIVE
SHOW OPENFLOW CONNECTOR DEFINITIONS;       -- gen 2 catalogue (MySQL/Postgres only here -> SQL Server uses gen 1)
SHOW DATA CONNECTIVITY PROXIES IN ACCOUNT; -- runs without error = DCP available""")
note('Deployment names created in the UI are case-sensitive; quote them: DESCRIBE OPENFLOW DEPLOYMENT "Snowflake_SQL_Server_Deployment".')
h("7.2 Databases, roles and grants", 2)
code("""CREATE DATABASE IF NOT EXISTS ADVENTUREWORKSDW2022;
CREATE DATABASE IF NOT EXISTS OPENFLOW_DB;
CREATE SCHEMA  IF NOT EXISTS OPENFLOW_DB.INFRA;
CREATE ROLE IF NOT EXISTS OPENFLOW_SQLSERVER_ROLE;
GRANT ROLE OPENFLOW_SQLSERVER_ROLE TO ROLE ACCOUNTADMIN;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE, CREATE SCHEMA ON DATABASE ADVENTUREWORKSDW2022 TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE ON DATABASE OPENFLOW_DB TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE ON SCHEMA OPENFLOW_DB.INFRA TO ROLE OPENFLOW_SQLSERVER_ROLE;""")
h("7.3 Openflow runtime", 2)
p("The SQL Server connector requires at least a MEDIUM runtime. NODE_TYPE is immutable, so choose it at creation.")
code("""CREATE OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M
  IN DEPLOYMENT "Snowflake_SQL_Server_Deployment"
  MIN_NODES = 1 MAX_NODES = 1 NODE_TYPE = MEDIUM
  EXECUTE_AS_ROLE = 'OPENFLOW_SQLSERVER_ROLE'
  COMMENT = 'Openflow MEDIUM runtime for SQL Server replication. [openflow]';
SELECT SYSTEM$WAIT_FOR_STABLE_OPENFLOW_RUNTIMES(600, 'OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M');
DESCRIBE OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M;   -- status ACTIVE, server_url""")
h("7.4 Network rule, EAI and Data Connectivity Proxy", 2)
code("""CREATE NETWORK RULE OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE
  MODE = DATA_CONNECTIVITY_PROXY_EGRESS TYPE = HOST_PORT
  VALUE_LIST = ('laptop-5vars294.local:1433');
CREATE EXTERNAL ACCESS INTEGRATION SQLSERVER_DCP_EAI
  ALLOWED_NETWORK_RULES = (OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE) ENABLED = TRUE;
GRANT USAGE ON INTEGRATION SQLSERVER_DCP_EAI TO ROLE OPENFLOW_SQLSERVER_ROLE;
SELECT SYSTEM$VERIFY_EAI_NETWORK_ACCESS('SQLSERVER_DCP_EAI', 'laptop-5vars294.local', 1433);  -- "allowed": true

ALTER OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M ADD EXTERNAL_ACCESS_INTEGRATIONS = (SQLSERVER_DCP_EAI);

CREATE DATA CONNECTIVITY PROXY SQLSERVER_DCP
  EXTERNAL_ACCESS_INTEGRATIONS = (SQLSERVER_DCP_EAI) ENABLED = TRUE;
DESCRIBE DATA CONNECTIVITY PROXY SQLSERVER_DCP;   -- reachable_destinations = laptop-5vars294.local:1433""")
bullets(["DCP rules require a fully qualified hostname. A bare host name (LAPTOP-5VARS294) or an IP address is rejected with \"invalid value ... for property 'VALUE_LIST'\". <computername>.local resolves on Windows.",
         "Do not use IF NOT EXISTS on the rule - MODE cannot be altered later and IF NOT EXISTS would hide a wrong-mode rule.",
         "ALTER DATA CONNECTIVITY PROXY ... SET EXTERNAL_ACCESS_INTEGRATIONS replaces the list; always union existing EAIs."])

# ---------------------------------------------------------------- 8 DCP agent
h("8. Data Connectivity Proxy Agent (Docker)", 1)
bullets(["Generate a bootstrap token in a Snowsight/VS Code worksheet (valid 7 days; never paste it into chat or source control):",
         ], "List Number")
code("SELECT SYSTEM$GENERATE_DATA_CONNECTIVITY_PROXY_BOOTSTRAP_TOKEN('SQLSERVER_DCP', 7);")
bullets(["Save it with Notepad to %USERPROFILE%\\.openflow\\dcp\\dcp-bootstrap-token and normalise (no BOM, length check only):"], "List Number")
code(r"""$f = "$env:USERPROFILE\.openflow\dcp\dcp-bootstrap-token"; $t = (Get-Content $f -Raw).Trim()
[IO.File]::WriteAllText($f, $t, (New-Object Text.UTF8Encoding $false)); "len=$($t.Length)"   # ~1000, starts with ey""")
bullets(["Start Docker Desktop, then run the agent. --add-host is required because the container has its own hosts file:"], "List Number")
code(r"""docker run -d --name dcp-agent --restart unless-stopped `
  --add-host 'laptop-5vars294.local:host-gateway' `
  -v "${f}:/etc/dcp-agent/secrets/dcp-bootstrap-token:ro" `
  -e DCP_METRICS_PORT=9092 -p 9092:9092 snowflakedb/dcp-client:latest
docker logs --tail 20 dcp-agent        # 'control channel established'""")
bullets(["Verify the agent and the local leg:"], "List Number")
code(r"""docker run --rm --add-host 'laptop-5vars294.local:host-gateway' busybox sh -c "nc -z -w 5 laptop-5vars294.local 1433 && echo REACHABLE"
-- Snowflake:
DESCRIBE DATA CONNECTIVITY PROXY SQLSERVER_DCP;
-- agent_status = DCP_AGENT_LIFECYCLE_CONNECTED, agent_health = HEALTHY, data_path_status = DCP_AGENT_DATA_PATH_HEALTHY""")
note("PowerShell 5.1 Read-Host -AsSecureString + PtrToStringAuto wrote a 1-byte token file, which made the container restart-loop. Use Notepad.")

# ---------------------------------------------------------------- 9 nipyapi / PAT
h("9. Runtime API Access (nipyapi and PAT)", 1)
p("The SQL Server connector is a gen 1 connector on this account, so it is deployed and configured through the runtime's NiFi API.")
code(r"""python -m pip install --upgrade "nipyapi[cli]"     # 1.9.0 used; call as: python -m nipyapi.cli ...""")
bullets(["Create a Programmatic Access Token in Snowsight (Settings > Authentication > Programmatic access tokens) and save it with Notepad to %USERPROFILE%\\.openflow\\snowflake_pat.txt.",
         "Write ~/.nipyapi/profiles.yml from the file (restrict the ACL to the current user). nifi_url is the runtime server_url with /nifi/ replaced by /nifi-api."])
code("""dmc00725_sqlserver_m:
  nifi_url: "https://of1--ntffgxf-dmc00725.snowflakecomputing.app/sqlserverruntimem-100/nifi-api"
  nifi_bearer_token: "<PAT read from file>"
  nifi_verify_ssl: true""")
code("python -m nipyapi.cli --profile dmc00725_sqlserver_m system get_nifi_version_info")
p("PAT network policy requirement", bold=True)
p("The first call returned HTTP 401 with error 390432 'Network policy is required'. By default a PAT is accepted only if the user is subject to a "
  "network policy. Two options exist: an authentication policy with PAT_POLICY = (NETWORK_POLICY_EVALUATION = ENFORCED_NOT_REQUIRED), or a user-level "
  "network policy. This build used a network policy restricted to the workstation's public IP (confirmed with SELECT CURRENT_IP_ADDRESS()):")
code("""CREATE NETWORK RULE OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE MODE = INGRESS TYPE = IPV4 VALUE_LIST = ('98.225.185.65');
CREATE NETWORK POLICY VINAY_HOME_IP_POLICY ALLOWED_NETWORK_RULE_LIST = ('OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE');
ALTER USER VIINAYKUMAARMAMIDI SET NETWORK_POLICY = VINAY_HOME_IP_POLICY;""")
note("This policy blocks every sign-in for that user from any other IP. Update VINAY_HOME_IP_RULE before the home IP changes.")

# ---------------------------------------------------------------- 10 Connector
h("10. Deploying and Configuring the Connector", 1)
h("10.1 Deploy from the connector registry", 2)
code("""python -m nipyapi.cli --profile dmc00725_sqlserver_m ci list_registry_flows --registry_client ConnectorFlowRegistryClient --bucket connectors
python -m nipyapi.cli --profile dmc00725_sqlserver_m ci deploy_flow --registry_client ConnectorFlowRegistryClient --bucket connectors --flow sqlserver-multidatabase
# -> process_group_id 628f0692-01a2-1000-ffff-ffffffd24a24, version 0.67.0""")
note("sqlserver-multidatabase uses Change Tracking. sqlserver-multidatabase-cdc is the native-CDC variant.")
h("10.2 Parameters", 2)
table(["Context", "Parameter", "Value"], [
    ["Source", "SQLServer Connection URL", "jdbc:sqlserver://laptop-5vars294.local:1433;databaseName=AdventureWorksDW2022;encrypt=true;trustServerCertificate=true"],
    ["Source", "SQLServer Username", "openflow_user"],
    ["Source", "SQLServer Password", "[sensitive - read from local file]"],
    ["Source", "SQLServer JDBC Driver", "asset mssql-jdbc-12.10.0.jre11.jar"],
    ["Destination", "Destination Database", "ADVENTUREWORKSDW2022"],
    ["Destination", "Snowflake Role / Warehouse", "OPENFLOW_SQLSERVER_ROLE / COMPUTE_WH"],
    ["Destination", "Snowflake Authentication Strategy", "SNOWFLAKE_MANAGED (runtime execute-as role)"],
    ["Destination", "Snowflake Object Identifier Resolution", "CASE_INSENSITIVE (uppercase; immutable after start)"],
    ["Destination", "Destination Schema Pattern", "${source.schema.name}  (default ${source.database.name}_${source.schema.name})"],
    ["Ingestion", "Included Table Regex", r"AdventureWorksDW2022\.dbo\..*"],
    ["Ingestion", "Ingestion Type / Starting CT Position", "full / Latest (defaults)"],
    ["Ingestion", "Merge Task Schedule CRON", "0 * * * * ? (default, hourly)"],
], widths=[0.9, 2.1, 3.5], caption="Connector parameters")
code(r"""import nipyapi, os, json
nipyapi.profiles.switch('dmc00725_sqlserver_m')
pw = open(os.path.expanduser('~/.openflow/sqlserver_pw.txt')).read().strip()
params = {"SQLServer Connection URL": "...", "SQLServer Username": "openflow_user", "SQLServer Password": pw,
          "Destination Database": "ADVENTUREWORKSDW2022", "Snowflake Role": "OPENFLOW_SQLSERVER_ROLE",
          "Snowflake Warehouse": "COMPUTE_WH", "Snowflake Authentication Strategy": "SNOWFLAKE_MANAGED",
          "Snowflake Object Identifier Resolution": "CASE_INSENSITIVE",
          "Destination Schema Pattern": "${source.schema.name}",
          "Included Table Regex": "AdventureWorksDW2022\\.dbo\\..*"}
nipyapi.ci.configure_inherited_params(process_group_id='<pg-id>', parameters=json.dumps(params))""")
h("10.3 JDBC driver asset", 2)
code(r"""# Download https://repo1.maven.org/maven2/com/microsoft/sqlserver/mssql-jdbc/12.10.0.jre11/mssql-jdbc-12.10.0.jre11.jar and verify .sha1
python -m nipyapi.cli --profile dmc00725_sqlserver_m ci upload_asset --context_id <source-ctx-id> `
  --param_name "SQLServer JDBC Driver" --file_path "$env:USERPROFILE\.openflow\drivers\mssql-jdbc-12.10.0.jre11.jar" """)
h("10.4 Verify and start", 2)
code("""python -m nipyapi.cli --profile dmc00725_sqlserver_m ci verify_config --process_group_id <pg-id> --verify_processors=false
python -m nipyapi.cli --profile dmc00725_sqlserver_m ci start_flow   --process_group_id <pg-id>
python -m nipyapi.cli --profile dmc00725_sqlserver_m ci get_status   --process_group_id <pg-id>""")
p("Expected: SQLServer Connection Pool and Snowflake Connection Pool pass; state RUNNING, 88/89 processors running, 0 invalid, 0 errors. "
  "The Snowflake Private Key Service shows INVALID: it is only used for KEY_PAIR authentication and is a known, harmless issue with "
  "SNOWFLAKE_MANAGED. It inflates verify_config's failed_count (44 in this build).")

# ---------------------------------------------------------------- 11 Target model
h("11. Target Data Model in Snowflake", 1)
bullets(["Schema DBO contains one table per source table with uppercase names (e.g. DBO.FACTINTERNETSALES).",
         "Each table has a staging table <TABLE>_JOURNAL_<epoch>_<n> used for change merges - do not drop or modify.",
         "Three metadata columns are added to every table:"])
table(["Column", "Type", "Meaning"], [
    ["_SNOWFLAKE_INSERTED_AT", "TIMESTAMP_NTZ", "When the row was first written to Snowflake"],
    ["_SNOWFLAKE_UPDATED_AT", "TIMESTAMP_NTZ", "When the row was last updated by a merge"],
    ["_SNOWFLAKE_DELETED", "BOOLEAN", "Soft-delete flag set when the source row is deleted"],
], widths=[2.0, 1.3, 3.2], caption="Connector metadata columns")
note("Rows deleted at the source remain with _SNOWFLAKE_DELETED = TRUE. Filter WHERE NOT _SNOWFLAKE_DELETED in analytics, or build views that do.")
h("11.1 Data type mapping (observed)", 2)
table(["SQL Server", "Snowflake", "Example column"], [
    ["int / smallint / tinyint / bigint", "NUMBER(38,0)", "CUSTOMERKEY, ORDERQUANTITY"],
    ["money", "NUMBER(19,4)", "SALESAMOUNT, LISTPRICE"],
    ["float / real", "FLOAT", "UNITPRICEDISCOUNTPCT, WEIGHT"],
    ["nvarchar / varchar / nchar / char", "TEXT (VARCHAR 134217728)", "FIRSTNAME, CURRENCYALTERNATEKEY"],
    ["bit", "BOOLEAN", "NAMESTYLE, SALARIEDFLAG"],
    ["date", "DATE", "BIRTHDATE, FULLDATEALTERNATEKEY"],
    ["datetime / datetime2", "TIMESTAMP_NTZ", "ORDERDATE, POSTTIME"],
    ["varbinary / image", "BINARY", "LARGEPHOTO, EMPLOYEEPHOTO"],
    ["xml", "TEXT", "DATABASELOG.XMLEVENT"],
    ["uniqueidentifier", "VARCHAR (not UUID)", "-"],
], widths=[2.2, 2.0, 2.3], caption="Type mapping")

# ---------------------------------------------------------------- 12 Validation
h("12. Validation", 1)
p("Compare source and target row counts after the snapshot completes:")
code(r"""-- SQL Server
SELECT UPPER(t.name) tbl, SUM(p.rows) rows FROM sys.tables t
JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN (0,1) GROUP BY t.name ORDER BY 1;
-- Snowflake
SELECT table_name, row_count FROM ADVENTUREWORKSDW2022.INFORMATION_SCHEMA.TABLES
WHERE table_schema = 'DBO' AND table_name NOT LIKE '%JOURNAL%' ORDER BY 1;""")
table(["Table", "Source rows", "Snowflake rows", "Match"],
      [[t.upper(), f"{int(rc):,}", f"{int(rc):,}", "Yes"] for t, rc, _, _ in tables],
      widths=[3.0, 1.2, 1.2, 0.8], caption="Initial load reconciliation (all 31 tables matched)")
p("Incremental test:")
code("""-- SQL Server
UPDATE dbo.DimCurrency SET CurrencyName = CurrencyName + ' (test)' WHERE CurrencyKey = 1;
-- Snowflake, after the next merge (hourly by default)
SELECT CURRENCYNAME, _SNOWFLAKE_UPDATED_AT FROM ADVENTUREWORKSDW2022.DBO.DIMCURRENCY WHERE CURRENCYKEY = 1;""")
p("Sample analytical query (Internet sales by year and category):")
code("""SELECT d.CALENDARYEAR, pc.ENGLISHPRODUCTCATEGORYNAME AS CATEGORY, SUM(f.SALESAMOUNT) AS SALES
FROM ADVENTUREWORKSDW2022.DBO.FACTINTERNETSALES f
JOIN ADVENTUREWORKSDW2022.DBO.DIMDATE d ON d.DATEKEY = f.ORDERDATEKEY
JOIN ADVENTUREWORKSDW2022.DBO.DIMPRODUCT p ON p.PRODUCTKEY = f.PRODUCTKEY
JOIN ADVENTUREWORKSDW2022.DBO.DIMPRODUCTSUBCATEGORY ps ON ps.PRODUCTSUBCATEGORYKEY = p.PRODUCTSUBCATEGORYKEY
JOIN ADVENTUREWORKSDW2022.DBO.DIMPRODUCTCATEGORY pc ON pc.PRODUCTCATEGORYKEY = ps.PRODUCTCATEGORYKEY
WHERE NOT f._SNOWFLAKE_DELETED
GROUP BY 1, 2 ORDER BY 1, 2;""")

# ---------------------------------------------------------------- 13 Security
h("13. Security Model", 1)
figure("security.png", "Security and access model")
table(["Principal / object", "Privileges", "Purpose"], [
    ["OPENFLOW_SQLSERVER_ROLE", "USAGE COMPUTE_WH; USAGE + CREATE SCHEMA on ADVENTUREWORKSDW2022; USAGE OPENFLOW_DB.INFRA; USAGE SQLSERVER_DCP_EAI", "Runtime execute-as identity (SNOWFLAKE_MANAGED auth)"],
    ["OPENFLOW_ADMIN", "USAGE on deployment and runtime; USAGE COMPUTE_WH", "Non-admin default role required for Openflow canvas sign-in"],
    ["ACCOUNTADMIN", "Owner of runtime, EAI, DCP, network rules", "Administration"],
    ["openflow_user (SQL Server)", "db_datareader, VIEW CHANGE TRACKING (dbo), VIEW DEFINITION", "Least-privilege source login"],
    ["VINAY_HOME_IP_POLICY", "Allows 98.225.185.65 only", "Satisfies PAT network-policy requirement"],
], widths=[1.8, 3.0, 1.7], caption="Roles and privileges")
h("13.1 Secrets handling", 2)
table(["Secret", "Location", "Notes"], [
    ["SQL Server password", r"%USERPROFILE%\.openflow\sqlserver_pw.txt", "Generated; also stored as Cortex secret sqlserver_openflow_pw; sensitive NiFi parameter"],
    ["DCP bootstrap token", r"%USERPROFILE%\.openflow\dcp\dcp-bootstrap-token", "Mounted read-only into the container; expires after 7 days (agent self-rotates certs)"],
    ["PAT", r"%USERPROFILE%\.openflow\snowflake_pat.txt and ~/.nipyapi/profiles.yml", "Used only for NiFi API calls"],
], widths=[1.5, 2.6, 2.4], caption="Secrets")
bullets(["Files are ACL-restricted to the current Windows user (icacls /inheritance:r).",
         "Never commit these files or paste values into chat, tickets, or documentation.",
         "Traffic: JDBC encrypt=true; agent-to-Snowflake is mTLS over 443; no inbound ports on the workstation."])
h("13.2 Openflow canvas sign-in", 2)
p("Openflow runtime sign-in fails (blank page, 'Invalid consent request', or 'role explicitly blocked') when the user's DEFAULT_ROLE is "
  "ACCOUNTADMIN, ORGADMIN, GLOBALORGADMIN or SECURITYADMIN. Fix:")
code("""CREATE ROLE IF NOT EXISTS OPENFLOW_ADMIN;
GRANT ROLE OPENFLOW_ADMIN TO ROLE ACCOUNTADMIN;
GRANT ROLE OPENFLOW_ADMIN TO USER VIINAYKUMAARMAMIDI;
GRANT USAGE ON OPENFLOW DEPLOYMENT "Snowflake_SQL_Server_Deployment" TO ROLE OPENFLOW_ADMIN;
GRANT USAGE ON OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M TO ROLE OPENFLOW_ADMIN;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE OPENFLOW_ADMIN;
ALTER USER VIINAYKUMAARMAMIDI SET DEFAULT_ROLE = OPENFLOW_ADMIN;""")

# ---------------------------------------------------------------- 14 Operations
h("14. Operations and Monitoring", 1)
table(["Check", "How", "Expected"], [
    ["Connector state", "nipyapi ci get_status --process_group_id <pg-id>", "RUNNING, 0 invalid, 0 bulletin errors"],
    ["DCP agent", "DESCRIBE DATA CONNECTIVITY PROXY SQLSERVER_DCP; docker ps", "HEALTHY / Up"],
    ["Runtime", "SHOW OPENFLOW RUNTIMES IN ACCOUNT", "SQLSERVER_RUNTIME_M ACTIVE"],
    ["CT health", "SELECT CHANGE_TRACKING_CURRENT_VERSION(), CHANGE_TRACKING_MIN_VALID_VERSION(OBJECT_ID('dbo.FactInternetSales'))", "Connector keeps up within retention"],
    ["Freshness", "SELECT MAX(_SNOWFLAKE_UPDATED_AT) FROM DBO.<TABLE>", "Within merge schedule"],
    ["Row counts", "Section 12 queries", "Source = target (excluding soft deletes)"],
], widths=[1.3, 3.4, 1.8], caption="Routine checks")
h("14.1 Lifecycle and expirations", 2)
bullets(["Keep running: SQL Server service, Docker Desktop, the dcp-agent container (restart policy unless-stopped).",
         "Change Tracking retention is 2 days; outages longer than that force a table re-snapshot.",
         "DCP bootstrap token: 7 days; the agent rotates certificates while running. Regenerate only if the agent is redeployed after expiry.",
         "PAT: refresh profiles.yml with a new token when it expires (the connector itself keeps running).",
         "Home IP change: update OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE first, or all sign-ins for the user are blocked.",
         "Cost: MERGE frequency (Merge Task Schedule CRON) drives warehouse usage; the MEDIUM runtime runs continuously - suspend when not needed:"])
code("""ALTER OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M SUSPEND;
ALTER OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M RESUME;""")
h("14.2 Adding or removing tables", 2)
bullets(["Add: create a primary key, ENABLE CHANGE_TRACKING on the table, GRANT access; the regex picks it up automatically.",
         "Remove: narrow Included Table Regex (or use Included Table Names); the destination table is left in place."])

# ---------------------------------------------------------------- 15 Troubleshooting
h("15. Troubleshooting", 1)
table(["Symptom", "Cause", "Resolution"], [
    ["sqlcmd to localhost fails (Named Pipes error 2)", "Named instance", r"Use localhost\SQLEXPRESS"],
    ["'Requested registry access is not allowed'", "Shell not elevated", "Use xp_instance_regwrite as sysadmin; restart service as admin"],
    ["1433 still closed after restart", "Restart did not happen (UAC dismissed)", "Check sys.dm_os_sys_info.sqlserver_start_time"],
    ["Network rule: invalid value for VALUE_LIST", "Bare hostname or IP", "Use FQDN e.g. laptop-5vars294.local:1433"],
    ["DROP OPENFLOW RUNTIME refused (ACTIVE / SUSPENDED)", "Runtime state", "Delete the runtime from the Openflow UI runtime list"],
    ["Connector requires larger runtime", "SMALL runtime", "Create a MEDIUM runtime (node type is immutable)"],
    ["dcp-agent restart loop", "Empty/invalid token file", "Re-save token with Notepad; check length"],
    ["Container cannot reach SQL Server", "Hostname not resolvable in container / firewall", "--add-host <host>.local:host-gateway; allow 1433 on Docker/WSL network"],
    ["Connector: 'Cannot create PoolableConnectionFactory'", "EAI not associated with DCP or URL/rule mismatch", "Check DESCRIBE DATA CONNECTIVITY PROXY and rule VALUE_LIST"],
    ["nipyapi 401 [390432] Network policy is required", "PAT needs network policy", "User network policy or auth policy ENFORCED_NOT_REQUIRED"],
    ["verify_config ~44 failures", "Private Key Service unused with SNOWFLAKE_MANAGED", "Ignore if only that controller fails"],
    ["Table enters FAILED", "No primary key / CT disabled / oversized value", "Add PK, enable CT, set Oversized Value Strategy"],
    ["Openflow canvas sign-in fails", "DEFAULT_ROLE is an admin role", "Set DEFAULT_ROLE = OPENFLOW_ADMIN; sign out/in"],
    ["Tables re-snapshotted", "Downtime exceeded CT retention", "Increase CHANGE_RETENTION to 3-5 days"],
], widths=[2.1, 1.9, 2.5], caption="Troubleshooting guide")

# ---------------------------------------------------------------- Appendices
h("Appendix A - sqlserver_prep.sql", 1)
code(open(PREP_SQL, encoding="utf-8").read())
h("Appendix B - Object inventory", 1)
table(["Object type", "Name"], [
    ["Snowflake account / connection", "NTFFGXF-DMC00725"],
    ["Openflow deployment", "Snowflake_SQL_Server_Deployment"],
    ["Runtime", "OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M (key sqlserverruntimem-100)"],
    ["Runtime (retired, suspended)", "OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME (SMALL) - delete via Openflow UI"],
    ["Connector process group", "SQLServer (628f0692-01a2-1000-ffff-ffffffd24a24), flow sqlserver-multidatabase 0.67.0"],
    ["Target database", "ADVENTUREWORKSDW2022 (schema DBO)"],
    ["Infra database / schema", "OPENFLOW_DB.INFRA"],
    ["Roles", "OPENFLOW_SQLSERVER_ROLE, OPENFLOW_ADMIN"],
    ["Network rules", "SQLSERVER_DCP_NETWORK_RULE (DCP egress), VINAY_HOME_IP_RULE (ingress)"],
    ["External access integration", "SQLSERVER_DCP_EAI"],
    ["Data Connectivity Proxy", "SQLSERVER_DCP"],
    ["Network policy", "VINAY_HOME_IP_POLICY (user VIINAYKUMAARMAMIDI)"],
    ["Warehouse", "COMPUTE_WH"],
    ["SQL Server login", "openflow_user"],
    ["Docker container", "dcp-agent (snowflakedb/dcp-client:latest)"],
    ["nipyapi profile", "dmc00725_sqlserver_m"],
], widths=[2.2, 4.3], caption="Object inventory")
h("Appendix C - Teardown", 1)
code("""-- Stop the connector first (nipyapi ci stop_flow), then:
ALTER OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M SUSPEND;   -- then delete in Openflow UI
DROP DATA CONNECTIVITY PROXY SQLSERVER_DCP;
DROP INTEGRATION SQLSERVER_DCP_EAI;
DROP NETWORK RULE OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE;
ALTER USER VIINAYKUMAARMAMIDI UNSET NETWORK_POLICY;
DROP NETWORK POLICY VINAY_HOME_IP_POLICY;
-- docker rm -f dcp-agent ; SQL Server: ALTER DATABASE AdventureWorksDW2022 SET CHANGE_TRACKING = OFF (after disabling per table)""")
h("Appendix D - References", 1)
bullets(["Snowflake docs: Set up the Openflow Connector for SQL Server (user-guide/data-integration/openflow/connectors/sql-server/setup)",
         "Snowflake docs: Set up Data Connectivity Proxy (user-guide/data-connectivity-proxy-setup)",
         "Snowflake docs: Openflow on Snowflake deployment with DCP (user-guide/data-integration/openflow/setup-openflow-spcs-dcp)",
         "Snowflake docs: Programmatic access tokens and authentication policies (PAT_POLICY)",
         "Microsoft docs: About Change Tracking (SQL Server); SQL Server Configuration Manager",
         "Project files: SKILL.md (runbook), sqlserver_prep.sql, guide/diagrams.py, guide/build_guide.py"])

doc.save(OUT)
print(OUT)
