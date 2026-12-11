---
name: sqlserver-to-snowflake-openflow-dcp
description: Replicate all tables from a local (on-prem / laptop) SQL Server database into a new Snowflake database using Openflow on a Snowflake deployment, reaching the private SQL Server through Data Connectivity Proxy (DCP). Covers SQL Server Change Tracking prep, Snowflake runtime/EAI/DCP setup, the gen 1 sqlserver-multidatabase connector via nipyapi, validation, and known pitfalls (PAT network policy, ACCOUNTADMIN canvas sign-in, runtime sizing).
---

# SQL Server (local) -> Snowflake via Openflow + Data Connectivity Proxy

End-to-end runbook, proven on: SQL Server 2022 Express (`localhost\SQLEXPRESS`), database
`AdventureWorksDW2022` (31 tables, ~1.06M rows), Windows 10 + PowerShell 5.1, Docker Desktop,
Openflow Snowflake deployment `Snowflake_SQL_Server_Deployment`.

Result: all 31 tables in `ADVENTUREWORKSDW2022.DBO`, row counts matching source, ongoing CT replication.

## Architecture

```
SQL Server (PC, TCP 1433)  <--  DCP agent (Docker on PC, outbound 443 only)
                                      |
                              Snowflake DCP object SQLSERVER_DCP
                                      |
            EAI SQLSERVER_DCP_EAI (network rule MODE = DATA_CONNECTIVITY_PROXY_EGRESS)
                                      |
        Openflow runtime OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M (MEDIUM)
                                      |
          Connector sqlserver-multidatabase  -->  ADVENTUREWORKSDW2022.DBO
```

A Snowflake deployment runs in Snowflake's cloud and can NOT reach `localhost`. DCP is the
recommended path for a private/on-prem source: no inbound firewall ports, no public IP.

## Object inventory (names used in this runbook)

| Object | Name |
|---|---|
| Target database | `ADVENTUREWORKSDW2022` (connector creates schema `DBO`) |
| Infra DB/schema | `OPENFLOW_DB.INFRA` |
| Runtime execute-as role | `OPENFLOW_SQLSERVER_ROLE` |
| Canvas sign-in default role | `OPENFLOW_ADMIN` |
| Runtime | `OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M` (MEDIUM, 1 node) |
| DCP network rule | `OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE` |
| EAI | `SQLSERVER_DCP_EAI` |
| DCP object | `SQLSERVER_DCP` |
| User network policy | `VINAY_HOME_IP_POLICY` / rule `OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE` |
| SQL Server login | `openflow_user` |
| nipyapi profile | `dmc00725_sqlserver_m` |
| Local secrets folder | `%USERPROFILE%\.openflow\` (password, DCP token, PAT, JDBC jar) |

Never paste passwords/tokens into chat or files under version control. Keep them in
`%USERPROFILE%\.openflow\` with ACLs restricted to the current Windows user.

---

## Phase 0 - Discovery

1. Find the SQL Server instance (default instance may not exist):
   ```powershell
   Get-Service | Where-Object { $_.Name -like 'MSSQL*' -or $_.Name -eq 'SQLBrowser' }
   ```
   Use `localhost\SQLEXPRESS` for named instance `MSSQL$SQLEXPRESS`.
2. Inventory tables, row counts, PKs, edition:
   ```powershell
   sqlcmd -S 'localhost\SQLEXPRESS' -E -d AdventureWorksDW2022 -W -s "," -Q "SET NOCOUNT ON;
   SELECT t.name, SUM(p.rows) rows,
     MAX(CASE WHEN i.is_primary_key=1 THEN 1 ELSE 0 END) has_pk
   FROM sys.tables t JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN (0,1)
   LEFT JOIN sys.indexes i ON i.object_id=t.object_id
   GROUP BY t.name ORDER BY has_pk, t.name;
   SELECT SERVERPROPERTY('Edition'), SERVERPROPERTY('ProductVersion'), IS_SRVROLEMEMBER('sysadmin');"
   ```
3. Snowflake side:
   ```sql
   SHOW OPENFLOW DEPLOYMENTS;               -- deployment exists, type SNOWFLAKE, ACTIVE
   SHOW OPENFLOW CONNECTOR DEFINITIONS;     -- gen 2 catalogue
   SHOW OPENFLOW RUNTIMES IN ACCOUNT;
   SHOW DATA CONNECTIVITY PROXIES IN ACCOUNT;  -- no error = DCP available
   ```
   - In this account gen 2 only offered MySQL/Postgres, so SQL Server uses the **gen 1**
     connector `sqlserver-multidatabase` (configured via NiFi API / nipyapi, not SQL).
   - Deployment names created in the UI are case-sensitive: quote them,
     e.g. `DESCRIBE OPENFLOW DEPLOYMENT "Snowflake_SQL_Server_Deployment"`.

## Phase 1 - Prepare SQL Server

### 1.1 Primary keys (Change Tracking requires a PK on every table)
Check candidate keys before adding: unique + NOT NULL column -> PK on it; otherwise add an
`IDENTITY` surrogate PK (note: the new column is replicated to Snowflake too).

### 1.2 Change Tracking, login, grants - `sqlserver_prep.sql`
Run with a generated password (never typed into chat):
```powershell
$d = "$env:USERPROFILE\.openflow"; New-Item -ItemType Directory -Force $d | Out-Null
$f = "$d\sqlserver_pw.txt"
$chars='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'.ToCharArray()
$b=New-Object byte[] 24; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
$pw=(-join ($b | % { $chars[$_ % $chars.Length] }))+'a9Z'
[IO.File]::WriteAllText($f,$pw); icacls $f /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
sqlcmd -S 'localhost\SQLEXPRESS' -E -b -v PW="$pw" -i .\sqlserver_prep.sql
```
The script (idempotent):
- adds PKs (`PK_FactFinance` on `FinanceKey`; identity PKs on `NewFactCurrencyRate`, `AdventureWorksDWBuildVersion`)
- `ALTER DATABASE ... SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 2 DAYS, AUTO_CLEANUP = ON)`
- `ALTER TABLE ... ENABLE CHANGE_TRACKING` on every user table
- `CREATE LOGIN openflow_user`, user in DB, `db_datareader`, `GRANT VIEW CHANGE TRACKING ON SCHEMA::dbo`, `GRANT VIEW DEFINITION`

Verify: `SELECT COUNT(*) FROM sys.change_tracking_tables;` = table count.
Use Change Tracking, **not** native CDC (`sp_cdc_enable_db`). CT works on Express.
Consider 3-5 days retention for production; if the pipeline is down longer than retention, tables re-snapshot.

### 1.3 Mixed-mode auth + TCP 1433
Registry edits from a non-elevated shell fail ("Requested registry access is not allowed").
As a sysadmin login, do it through SQL Server instead:
```sql
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer', N'LoginMode', REG_DWORD, 2;
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp', N'Enabled', REG_DWORD, 1;
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp\IPAll', N'TcpPort', REG_SZ, N'1433';
EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer\SuperSocketNetLib\Tcp\IPAll', N'TcpDynamicPorts', REG_SZ, N'';
```
Then the **user restarts the service as admin** (services.msc -> SQL Server (SQLEXPRESS) -> Restart,
or elevated `Restart-Service 'MSSQL$SQLEXPRESS' -Force`).

Verify the restart really happened (a dismissed UAC prompt is common):
```sql
SELECT sqlserver_start_time, SERVERPROPERTY('IsIntegratedSecurityOnly') FROM sys.dm_os_sys_info;  -- new time, 0
```
```powershell
Test-NetConnection <host>.local -Port 1433   # TcpTestSucceeded = True
sqlcmd -S 'tcp:<host>.local,1433' -U openflow_user -P $pw -d AdventureWorksDW2022 -C -Q "SELECT 1"
```

## Phase 2 - Snowflake base objects

```sql
CREATE DATABASE IF NOT EXISTS ADVENTUREWORKSDW2022;
CREATE DATABASE IF NOT EXISTS OPENFLOW_DB;
CREATE SCHEMA  IF NOT EXISTS OPENFLOW_DB.INFRA;
CREATE ROLE IF NOT EXISTS OPENFLOW_SQLSERVER_ROLE;
GRANT ROLE OPENFLOW_SQLSERVER_ROLE TO ROLE ACCOUNTADMIN;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE, CREATE SCHEMA ON DATABASE ADVENTUREWORKSDW2022 TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE ON DATABASE OPENFLOW_DB TO ROLE OPENFLOW_SQLSERVER_ROLE;
GRANT USAGE ON SCHEMA OPENFLOW_DB.INFRA TO ROLE OPENFLOW_SQLSERVER_ROLE;
```

## Phase 3 - Runtime (must be MEDIUM or larger)

The SQL Server connector requires **at least a Medium** runtime. NODE_TYPE cannot be changed
after creation - pick MEDIUM up front.
```sql
CREATE OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M
  IN DEPLOYMENT "Snowflake_SQL_Server_Deployment"
  MIN_NODES = 1 MAX_NODES = 1 NODE_TYPE = MEDIUM
  EXECUTE_AS_ROLE = 'OPENFLOW_SQLSERVER_ROLE'
  COMMENT = 'Openflow MEDIUM runtime for SQL Server replication. [openflow]';
SELECT SYSTEM$WAIT_FOR_STABLE_OPENFLOW_RUNTIMES(600, 'OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M');
DESCRIBE OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M;  -- status ACTIVE, server_url
```
Note: a mistakenly created runtime must be suspended before drop, and DROP may still be refused
while SUSPENDED - delete it from the Openflow UI runtime list.

## Phase 4 - DCP networking (Snowflake side)

DCP network rules need a **fully qualified hostname** (bare `LAPTOP-XXXX` and IPs are rejected
with `invalid value ... for property 'VALUE_LIST'`). `<computername>.local` resolved fine on Windows.
Do not use `IF NOT EXISTS` (it hides a wrong-MODE rule); MODE cannot be altered later.
```sql
CREATE NETWORK RULE OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE
  MODE = DATA_CONNECTIVITY_PROXY_EGRESS TYPE = HOST_PORT
  VALUE_LIST = ('laptop-5vars294.local:1433');
CREATE EXTERNAL ACCESS INTEGRATION SQLSERVER_DCP_EAI
  ALLOWED_NETWORK_RULES = (OPENFLOW_DB.INFRA.SQLSERVER_DCP_NETWORK_RULE) ENABLED = TRUE;
GRANT USAGE ON INTEGRATION SQLSERVER_DCP_EAI TO ROLE OPENFLOW_SQLSERVER_ROLE;
SELECT SYSTEM$VERIFY_EAI_NETWORK_ACCESS('SQLSERVER_DCP_EAI','laptop-5vars294.local',1433); -- allowed:true

ALTER OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M
  ADD EXTERNAL_ACCESS_INTEGRATIONS = (SQLSERVER_DCP_EAI);

-- BOTH links are required: EAI on the runtime AND on the DCP object
CREATE DATA CONNECTIVITY PROXY SQLSERVER_DCP
  EXTERNAL_ACCESS_INTEGRATIONS = (SQLSERVER_DCP_EAI) ENABLED = TRUE;
DESCRIBE DATA CONNECTIVITY PROXY SQLSERVER_DCP;  -- reachable_destinations lists host:1433
```
If the proxy already exists, `ALTER ... SET EXTERNAL_ACCESS_INTEGRATIONS` replaces the list - union existing EAIs.

## Phase 5 - DCP agent (Docker on the PC)

1. Generate the bootstrap token (user runs it in a worksheet so the token never hits chat):
   ```sql
   SELECT SYSTEM$GENERATE_DATA_CONNECTIVITY_PROXY_BOOTSTRAP_TOKEN('SQLSERVER_DCP', 7);
   ```
2. Save it with **Notepad** to `%USERPROFILE%\.openflow\dcp\dcp-bootstrap-token`.
   Do NOT use `Read-Host -AsSecureString` + `PtrToStringAuto` on PowerShell 5.1 - it wrote a 1-byte file.
   Rewrite without BOM and sanity-check length only (~1000 chars, starts with `ey`, not `PAT_`):
   ```powershell
   $f="$env:USERPROFILE\.openflow\dcp\dcp-bootstrap-token"; $t=(Get-Content $f -Raw).Trim()
   [IO.File]::WriteAllText($f,$t,(New-Object Text.UTF8Encoding $false)); "len=$($t.Length)"
   ```
3. Start Docker Desktop, then run the agent. `--add-host <host>.local:host-gateway` is required:
   the container has its own `/etc/hosts` and can't otherwise resolve the PC's name.
   ```powershell
   docker run -d --name dcp-agent --restart unless-stopped `
     --add-host 'laptop-5vars294.local:host-gateway' `
     -v "${f}:/etc/dcp-agent/secrets/dcp-bootstrap-token:ro" `
     -e DCP_METRICS_PORT=9092 -p 9092:9092 snowflakedb/dcp-client:latest
   docker logs --tail 20 dcp-agent   # "control channel established"
   ```
4. Verify:
   ```powershell
   docker run --rm --add-host 'laptop-5vars294.local:host-gateway' busybox sh -c "nc -z -w 5 laptop-5vars294.local 1433 && echo REACHABLE"
   ```
   ```sql
   DESCRIBE DATA CONNECTIVITY PROXY SQLSERVER_DCP;
   -- agent_status DCP_AGENT_LIFECYCLE_CONNECTED, agent_health HEALTHY, data_path_status HEALTHY
   ```
   A restart-looping container usually means an empty/invalid token file.

## Phase 6 - nipyapi + PAT authentication

1. `python -m pip install --upgrade "nipyapi[cli]"` (1.2.0+; used 1.9.0). On Windows call it as
   `python -m nipyapi.cli --profile <p> ...` (no `nipyapi` shim on PATH).
2. User creates a PAT in Snowsight (Settings -> Authentication -> Programmatic access tokens) and
   saves it with Notepad to `%USERPROFILE%\.openflow\snowflake_pat.txt`.
3. Write `%USERPROFILE%\.nipyapi\profiles.yml` from the file (never echo the token), ACL to user:
   ```yaml
   dmc00725_sqlserver_m:
     nifi_url: "https://of1--<org>-<account>.snowflakecomputing.app/<runtime_key>/nifi-api"
     nifi_bearer_token: "<from file>"
     nifi_verify_ssl: true
   ```
   `nifi_url` = runtime `server_url` with `/nifi/` replaced by `/nifi-api`.
4. Test: `python -m nipyapi.cli --profile dmc00725_sqlserver_m system get_nifi_version_info`

**Pitfall - 401 `[390432] Network policy is required`:** by default a PAT only works if the user
is subject to a network policy. Options:
- Authentication policy: `PAT_POLICY = (NETWORK_POLICY_EVALUATION = ENFORCED_NOT_REQUIRED)` (no IP lock), or
- User network policy (chosen here) - confirm the IP Snowflake sees first with `SELECT CURRENT_IP_ADDRESS();`:
  ```sql
  CREATE NETWORK RULE OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE MODE = INGRESS TYPE = IPV4 VALUE_LIST = ('<public_ip>');
  CREATE NETWORK POLICY VINAY_HOME_IP_POLICY ALLOWED_NETWORK_RULE_LIST = ('OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE');
  ALTER USER <user> SET NETWORK_POLICY = VINAY_HOME_IP_POLICY;
  ```
  Warning: this blocks ALL sign-ins for that user from other IPs. Update the rule if the home IP changes.

## Phase 7 - Deploy and configure the connector

```powershell
$P = 'dmc00725_sqlserver_m'
python -m nipyapi.cli --profile $P ci list_flows
python -m nipyapi.cli --profile $P ci list_registry_flows --registry_client ConnectorFlowRegistryClient --bucket connectors
python -m nipyapi.cli --profile $P ci deploy_flow --registry_client ConnectorFlowRegistryClient --bucket connectors --flow sqlserver-multidatabase
# -> process_group_id (record it)
```
Use `sqlserver-multidatabase` (Change Tracking). `sqlserver-multidatabase-cdc` is native CDC.

Configure parameters (Python so the password is read from file, never printed):
```python
import nipyapi, os, json
nipyapi.profiles.switch('dmc00725_sqlserver_m')
pw = open(os.path.expanduser('~/.openflow/sqlserver_pw.txt')).read().strip()
params = {
  "SQLServer Connection URL": "jdbc:sqlserver://laptop-5vars294.local:1433;databaseName=AdventureWorksDW2022;encrypt=true;trustServerCertificate=true",
  "SQLServer Username": "openflow_user",
  "SQLServer Password": pw,
  "Destination Database": "ADVENTUREWORKSDW2022",
  "Snowflake Role": "OPENFLOW_SQLSERVER_ROLE",
  "Snowflake Warehouse": "COMPUTE_WH",
  "Snowflake Authentication Strategy": "SNOWFLAKE_MANAGED",
  "Snowflake Object Identifier Resolution": "CASE_INSENSITIVE",   # cannot change after start
  "Destination Schema Pattern": "${source.schema.name}",          # default is <db>_<schema>
  "Included Table Regex": "AdventureWorksDW2022\\.dbo\\..*",
}
nipyapi.ci.configure_inherited_params(process_group_id='<pg-id>', parameters=json.dumps(params))
```
Connection URL host:port must match the DCP network rule VALUE_LIST exactly.

Upload the JDBC driver (download from Maven Central and verify SHA1 first):
```powershell
# https://repo1.maven.org/maven2/com/microsoft/sqlserver/mssql-jdbc/12.10.0.jre11/mssql-jdbc-12.10.0.jre11.jar
python -m nipyapi.cli --profile $P ci upload_asset --context_id <SQLServer Source Parameters ctx id> `
  --param_name "SQLServer JDBC Driver" --file_path "$env:USERPROFILE\.openflow\drivers\mssql-jdbc-12.10.0.jre11.jar"
```

## Phase 8 - Verify, start, validate

```powershell
python -m nipyapi.cli --profile $P ci verify_config --process_group_id <pg-id> --verify_processors=false
```
Read `controller_results[]`: `SQLServer Connection Pool` and `Snowflake Connection Pool` must be
`success: true`. `Snowflake Private Key Service` INVALID is a **known harmless issue** with
`SNOWFLAKE_MANAGED` auth and inflates `failed_count` (44 here) - ignore it.

```powershell
python -m nipyapi.cli --profile $P ci start_flow --process_group_id <pg-id>
python -m nipyapi.cli --profile $P ci get_status --process_group_id <pg-id>
# expect RUNNING, invalid_processors 0, bulletin_errors 0
```

Validate row counts (source vs target):
```sql
SELECT table_name, row_count FROM ADVENTUREWORKSDW2022.INFORMATION_SCHEMA.TABLES
WHERE table_schema = 'DBO' AND table_name NOT LIKE '%\\_JOURNAL\\_%' ESCAPE '\\' ORDER BY 1;
```
`*_JOURNAL_*` tables are connector staging - do not drop. Merges run hourly by default
(`Merge Task Schedule CRON`).

## Phase 9 - Openflow canvas sign-in

**Pitfall:** canvas sign-in fails (blank screen / "Invalid consent request" / "role explicitly
blocked") when the user's DEFAULT_ROLE is ACCOUNTADMIN, ORGADMIN, GLOBALORGADMIN or SECURITYADMIN.
```sql
CREATE ROLE IF NOT EXISTS OPENFLOW_ADMIN;
GRANT ROLE OPENFLOW_ADMIN TO ROLE ACCOUNTADMIN;
GRANT ROLE OPENFLOW_ADMIN TO USER <user>;
GRANT USAGE ON OPENFLOW DEPLOYMENT "Snowflake_SQL_Server_Deployment" TO ROLE OPENFLOW_ADMIN;
GRANT USAGE ON OPENFLOW RUNTIME OPENFLOW_DB.INFRA.SQLSERVER_RUNTIME_M TO ROLE OPENFLOW_ADMIN;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE OPENFLOW_ADMIN;
ALTER USER <user> SET DEFAULT_ROLE = OPENFLOW_ADMIN;
```
Sign out fully (or private window) and sign in again. With DEFAULT_SECONDARY_ROLES = ALL the
user keeps ACCOUNTADMIN privileges inside Openflow. Diagnose sign-in issues with
`INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` first (rules out network policy blocks).

---

## Operations checklist

- Keep running: SQL Server service, Docker Desktop, `dcp-agent` container.
- CT retention 2 days: outages longer than that force table re-snapshots.
- DCP bootstrap token: valid 7 days; agent rotates certs automatically while running. Regenerate
  only if the agent is redeployed after expiry.
- PAT expiry: refresh `profiles.yml` with a new PAT (connector keeps running regardless).
- Home IP change: update `OPENFLOW_DB.INFRA.VINAY_HOME_IP_RULE` or all user sign-ins are blocked.

## Troubleshooting quick map

| Symptom | Cause / fix |
|---|---|
| sqlcmd to `localhost` fails | Named instance - use `localhost\SQLEXPRESS` |
| Registry access denied / service won't restart | Shell not elevated - use `xp_instance_regwrite`, user restarts service as admin |
| 1433 still closed after "restart" | Check `sqlserver_start_time`; restart didn't happen |
| Network rule `invalid value` | Use FQDN (`<host>.local:1433`), not bare hostname or IP |
| Secret injection `VAR="<key>"` not resolving in PowerShell | Use protected local files instead |
| `snow` not found | Generate tokens in a worksheet; user saves via Notepad |
| DCP agent restart loop | Token file empty/invalid - re-save with Notepad |
| Container can't reach SQL Server | Missing `--add-host <host>.local:host-gateway`, or firewall on 1433 |
| nipyapi empty ValueError | Probe the API with Invoke-WebRequest to see the HTTP status / WWW-Authenticate |
| 401 `390432 Network policy is required` | PAT needs a user network policy or auth policy `ENFORCED_NOT_REQUIRED` |
| Connector unsupported on SMALL | Create a MEDIUM runtime (node type is immutable) |
| verify_config shows ~44 failures | Only Private Key Service failed -> harmless with SNOWFLAKE_MANAGED |
| Canvas sign-in fails | DEFAULT_ROLE is an admin role - set `OPENFLOW_ADMIN` |

## Files in this project

- `sqlserver_prep.sql` - PKs, Change Tracking, connector login/grants (run with `-v PW=...`)
- `SKILL.md` - this runbook
