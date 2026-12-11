"""Generate architecture and ER diagrams (PNG) for the developer guide."""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pyodbc

OUT = os.path.join(os.path.dirname(__file__), "img")
os.makedirs(OUT, exist_ok=True)
CONN = r"DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=AdventureWorksDW2022;Trusted_Connection=yes"


def box(ax, x, y, w, h, text, fc, ec="#333333", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2, label="", color="#1f4e79", style="-|>", ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=color, lw=1.6, linestyle=ls))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label, ha="center", fontsize=7.5,
                color=color, bbox=dict(fc="white", ec="none", pad=1))


def zone(ax, x, y, w, h, title, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc=fc, ec="#7f7f7f", lw=1, ls="--", alpha=0.6))
    ax.text(x + 0.15, y + h - 0.3, title, fontsize=10, fontweight="bold", color="#404040")


def save(fig, name):
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def architecture():
    fig, ax = plt.subplots(figsize=(14, 7.5))
    ax.set_xlim(0, 14); ax.set_ylim(0, 7.5); ax.axis("off")
    zone(ax, 0.2, 0.3, 4.6, 6.9, "Developer PC (on-premises, private network)", "#e8f1fb")
    zone(ax, 5.6, 0.3, 8.2, 6.9, "Snowflake account (NTFFGXF-DMC00725)", "#eef7ee")
    box(ax, 0.5, 5.0, 4.0, 1.4, "SQL Server 2022 Express\nlocalhost\\SQLEXPRESS : TCP 1433\nDB: AdventureWorksDW2022\nChange Tracking ON (31 tables)", "#ffffff", fs=8.5)
    box(ax, 0.5, 2.9, 4.0, 1.3, "Docker Desktop\ncontainer: dcp-agent\nsnowflakedb/dcp-client\n--add-host laptop-5vars294.local", "#fff4e0", fs=8.5)
    box(ax, 0.5, 0.8, 4.0, 1.4, "Developer tools\nVS Code + Cortex Code, sqlcmd,\nPython + nipyapi (NiFi API)\n~/.openflow (secrets, JDBC jar)", "#f2f2f2", fs=8.5)
    arrow(ax, 2.5, 4.2, 2.5, 5.0, "JDBC 1433 (local)")
    box(ax, 5.9, 5.3, 3.3, 1.3, "Data Connectivity Proxy\nSQLSERVER_DCP\n(control plane + relay)", "#ffffff", fs=8.5)
    box(ax, 5.9, 3.5, 3.3, 1.2, "External Access Integration\nSQLSERVER_DCP_EAI\nrule: DCP_EGRESS host:1433", "#ffffff", fs=8.5)
    box(ax, 9.7, 3.0, 3.8, 3.6, "Openflow deployment\nSnowflake_SQL_Server_Deployment\n\nRuntime SQLSERVER_RUNTIME_M\n(MEDIUM, 1 node)\nexecute-as: OPENFLOW_SQLSERVER_ROLE\n\nConnector: sqlserver-multidatabase\n(Change Tracking CDC)", "#e2f0d9", fs=8.5)
    box(ax, 9.7, 0.7, 3.8, 1.7, "Database ADVENTUREWORKSDW2022\nschema DBO\n31 tables + *_JOURNAL_* tables\nwarehouse COMPUTE_WH", "#dae3f3", fs=8.5)
    box(ax, 5.9, 0.7, 3.3, 1.7, "Snowsight / Openflow UI\n(default role OPENFLOW_ADMIN)\nnipyapi via PAT\n(user network policy)", "#f2f2f2", fs=8.5)
    arrow(ax, 4.5, 3.6, 5.9, 5.7, "outbound TLS 443 (mTLS tunnel)", "#c55a11")
    arrow(ax, 7.55, 4.7, 7.55, 5.3, "associated")
    arrow(ax, 9.2, 4.1, 9.7, 4.6, "attached")
    arrow(ax, 11.6, 3.0, 11.6, 2.4, "Snowpipe Streaming\n+ MERGE")
    arrow(ax, 4.5, 1.5, 5.9, 1.5, "HTTPS 443", "#7f7f7f")
    arrow(ax, 9.2, 1.9, 9.7, 3.3, "manage", "#7f7f7f")
    ax.set_title("Figure: End-to-end solution architecture", fontsize=13, fontweight="bold")
    return save(fig, "architecture.png")


def network_flow():
    fig, ax = plt.subplots(figsize=(14, 4.2))
    ax.set_xlim(0, 14); ax.set_ylim(0, 4.2); ax.axis("off")
    steps = [("Connector JDBC\nlaptop-5vars294.local:1433", "#e2f0d9"),
             ("Runtime egress\nchecks EAI rules", "#e2f0d9"),
             ("Rule MODE =\nDATA_CONNECTIVITY_\nPROXY_EGRESS", "#ffffff"),
             ("DCP relay\n(Snowflake)", "#ffffff"),
             ("DCP agent\n(Docker, PC)", "#fff4e0"),
             ("host-gateway ->\nSQL Server 1433", "#e8f1fb")]
    w, gap = 1.9, 0.38
    for i, (t, c) in enumerate(steps):
        x = 0.2 + i * (w + gap)
        box(ax, x, 1.6, w, 1.4, t, c, fs=8.5)
        if i:
            arrow(ax, x - gap, 2.3, x, 2.3)
    ax.text(7, 0.9, "Return traffic flows back over the same agent-initiated tunnel. No inbound ports are opened on the PC.",
            ha="center", fontsize=9, style="italic")
    ax.set_title("Figure: Network path through Data Connectivity Proxy", fontsize=12, fontweight="bold")
    return save(fig, "network_flow.png")


def cdc_flow():
    fig, ax = plt.subplots(figsize=(14, 5.6))
    ax.set_xlim(0, 14); ax.set_ylim(0, 5.6); ax.axis("off")
    box(ax, 0.2, 3.6, 2.6, 1.3, "1. List & pick tables\n(Included Table Regex)", "#e8f1fb", fs=8.5)
    box(ax, 3.2, 3.6, 2.6, 1.3, "2. Fetch schema\ncreate DBO table\n+ journal + stream", "#e8f1fb", fs=8.5)
    box(ax, 6.2, 3.6, 2.6, 1.3, "3. Snapshot load\nSELECT * (partitioned)\n-> Snowpipe Streaming", "#e2f0d9", fs=8.5)
    box(ax, 9.2, 3.6, 2.6, 1.3, "4. Mark snapshot\ncomplete -> INCREMENTAL", "#e2f0d9", fs=8.5)
    box(ax, 0.2, 0.9, 3.4, 1.5, "5. Poll CHANGETABLE(CHANGES ...)\nevery 10 s from last\nCT version (stored in state)", "#fff4e0", fs=8.5)
    box(ax, 4.2, 0.9, 3.0, 1.5, "6. Write I/U/D rows to\n<TABLE>_JOURNAL_<epoch>_<n>", "#fff4e0", fs=8.5)
    box(ax, 7.8, 0.9, 3.0, 1.5, "7. Scheduled MERGE\n(CRON 0 * * * * ?)\njournal -> DBO.<TABLE>", "#dae3f3", fs=8.5)
    box(ax, 11.3, 0.9, 2.5, 1.5, "8. Target table\n_SNOWFLAKE_INSERTED_AT\n_UPDATED_AT, _DELETED", "#dae3f3", fs=8.5)
    for a, b in [((2.8, 4.25), (3.2, 4.25)), ((5.8, 4.25), (6.2, 4.25)), ((8.8, 4.25), (9.2, 4.25)),
                 ((3.6, 1.65), (4.2, 1.65)), ((7.2, 1.65), (7.8, 1.65)), ((10.8, 1.65), (11.3, 1.65))]:
        arrow(ax, *a, *b)
    arrow(ax, 10.5, 3.6, 1.9, 2.4, "then continuous", "#c55a11")
    ax.set_title("Figure: Connector processing - snapshot then Change Tracking increments", fontsize=12, fontweight="bold")
    return save(fig, "cdc_flow.png")


def security():
    fig, ax = plt.subplots(figsize=(13, 6))
    ax.set_xlim(0, 13); ax.set_ylim(0, 6); ax.axis("off")
    box(ax, 0.3, 4.3, 3.2, 1.2, "User VIINAYKUMAARMAMIDI\ndefault role OPENFLOW_ADMIN\nsecondary roles ALL", "#f2f2f2", fs=8.5)
    box(ax, 0.3, 2.4, 3.2, 1.2, "Network policy\nVINAY_HOME_IP_POLICY\n(required for PAT)", "#fde9d9", fs=8.5)
    box(ax, 0.3, 0.5, 3.2, 1.2, "PAT -> nipyapi profile\n~/.nipyapi/profiles.yml", "#fde9d9", fs=8.5)
    box(ax, 4.6, 4.3, 3.6, 1.2, "ACCOUNTADMIN\n(owns runtime, EAI, DCP)", "#dae3f3", fs=8.5)
    box(ax, 4.6, 2.4, 3.6, 1.2, "OPENFLOW_ADMIN\nUSAGE deployment + runtime\nUSAGE COMPUTE_WH", "#dae3f3", fs=8.5)
    box(ax, 4.6, 0.5, 3.6, 1.2, "OPENFLOW_SQLSERVER_ROLE\n(runtime execute-as,\nSNOWFLAKE_MANAGED auth)", "#e2f0d9", fs=8.5)
    box(ax, 9.3, 4.3, 3.4, 1.2, "SQLSERVER_DCP_EAI\nUSAGE -> execute-as role", "#ffffff", fs=8.5)
    box(ax, 9.3, 2.4, 3.4, 1.2, "ADVENTUREWORKSDW2022\nUSAGE, CREATE SCHEMA", "#ffffff", fs=8.5)
    box(ax, 9.3, 0.5, 3.4, 1.2, "SQL Server login openflow_user\ndb_datareader +\nVIEW CHANGE TRACKING", "#e8f1fb", fs=8.5)
    arrow(ax, 3.5, 4.9, 4.6, 4.9, "granted"); arrow(ax, 3.5, 4.6, 4.6, 3.0, "default")
    arrow(ax, 1.9, 2.4, 1.9, 1.7, "enables"); arrow(ax, 6.4, 4.3, 6.4, 3.6, "inherits")
    arrow(ax, 8.2, 1.1, 9.3, 4.6, ""); arrow(ax, 8.2, 1.1, 9.3, 3.0, "")
    arrow(ax, 8.2, 0.9, 9.3, 0.9, "connector reads as")
    ax.set_title("Figure: Security and access model", fontsize=12, fontweight="bold")
    return save(fig, "security.png")


def load_meta():
    cur = pyodbc.connect(CONN).cursor()
    cols = {}
    for t, c, typ, ln, pk in cur.execute("""
        SELECT t.name, c.name, ty.name, c.max_length,
               CASE WHEN EXISTS (SELECT 1 FROM sys.index_columns ic JOIN sys.indexes i
                    ON i.object_id=ic.object_id AND i.index_id=ic.index_id
                    WHERE i.is_primary_key=1 AND ic.object_id=c.object_id AND ic.column_id=c.column_id)
                    THEN 1 ELSE 0 END
        FROM sys.tables t JOIN sys.columns c ON c.object_id=t.object_id
        JOIN sys.types ty ON ty.user_type_id=c.user_type_id ORDER BY t.name, c.column_id"""):
        cols.setdefault(t, []).append((c, typ, pk))
    fks = [tuple(r) for r in cur.execute("""
        SELECT OBJECT_NAME(f.parent_object_id), COL_NAME(fc.parent_object_id, fc.parent_column_id),
               OBJECT_NAME(f.referenced_object_id), COL_NAME(fc.referenced_object_id, fc.referenced_column_id)
        FROM sys.foreign_keys f JOIN sys.foreign_key_columns fc ON fc.constraint_object_id=f.object_id""")]
    return cols, fks


def entity(ax, x, y, name, rows, fkcols, color):
    """Draw an entity box listing key columns (PK/FK) plus a few attributes."""
    w, lh = 2.6, 0.22
    keys = [r for r in rows if r[2] or r[0] in fkcols]
    attrs = [r for r in rows if r not in keys][:3]
    shown = keys + attrs
    more = len(rows) - len(shown)
    h = lh * (len(shown) + (1 if more > 0 else 0)) + 0.35
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="square,pad=0", fc="white", ec="#333", lw=1))
    ax.add_patch(FancyBboxPatch((x, y - 0.35), w, 0.35, boxstyle="square,pad=0", fc=color, ec="#333", lw=1))
    ax.text(x + w / 2, y - 0.175, name, ha="center", va="center", fontsize=8, fontweight="bold")
    for i, (c, typ, pk) in enumerate(shown):
        tag = "PK" if pk else ("FK" if c in fkcols else "  ")
        yy = y - 0.35 - lh * (i + 0.5)
        ax.text(x + 0.06, yy, tag, fontsize=6.5, va="center", color="#c00000" if pk else "#1f4e79", fontweight="bold")
        ax.text(x + 0.38, yy, f"{c[:24]} : {typ}", fontsize=6.5, va="center")
    if more > 0:
        ax.text(x + 0.38, y - 0.35 - lh * (len(shown) + 0.5), f"... +{more} more columns", fontsize=6.3, va="center", style="italic", color="#595959")
    return (x, y, w, h)


def er(name, title, center, dims, cols, fks, extra_children=()):
    tables = [center] + list(dims) + list(extra_children)
    fkmap = {t: {c for (ch, c, p, pc) in fks if ch == t} for t in tables}
    n = len(dims) + len(extra_children)
    R = 5.2
    fig, ax = plt.subplots(figsize=(15, 12))
    ax.set_xlim(-8.6, 8.6); ax.set_ylim(-7.4, 7.2); ax.axis("off")
    pos = {}
    pos[center] = entity(ax, -1.3, 1.6, center, cols[center], fkmap[center], "#f8cbad")
    others = list(dims) + list(extra_children)
    for i, t in enumerate(others):
        a = math.pi / 2 - 2 * math.pi * i / n
        x, y = R * 1.25 * math.cos(a) - 1.3, R * math.sin(a) + 0.9
        pos[t] = entity(ax, x, y, t, cols[t], fkmap[t], "#bdd7ee" if t.startswith("Dim") else "#f8cbad")
    def mid(t):
        x, y, w, h = pos[t]; return x + w / 2, y - h / 2
    drawn = set()
    for ch, c, p, pc in fks:
        if ch in pos and p in pos and ch != p and (ch, p) not in drawn:
            drawn.add((ch, p))
            labels = sorted({cc for (a, cc, b, _) in fks if a == ch and b == p})
            (x1, y1), (x2, y2) = mid(ch), mid(p)
            ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                        arrowprops=dict(arrowstyle="-|>", color="#7f7f7f", lw=1, shrinkA=40, shrinkB=40))
            ax.text(x1 + (x2 - x1) * 0.55, y1 + (y2 - y1) * 0.55, ", ".join(labels), fontsize=6, color="#1f4e79",
                    ha="center", bbox=dict(fc="white", ec="none", pad=0.5))
    for ch, c, p, pc in fks:
        if ch == p and ch in pos:
            x, y, w, h = pos[ch]
            ax.text(x + w, y - 0.1, f"  self: {c}", fontsize=6, color="#c55a11")
    ax.set_title(title + "\n(arrow = many-to-one, child -> parent; PK red, FK blue)", fontsize=12, fontweight="bold")
    return save(fig, name)


def er_overview(cols, fks):
    fig, ax = plt.subplots(figsize=(15, 10))
    ax.set_xlim(0, 15); ax.set_ylim(0, 10); ax.axis("off")
    facts = ["FactInternetSales", "FactResellerSales", "FactFinance", "FactProductInventory", "FactCurrencyRate",
             "FactSalesQuota", "FactSurveyResponse", "FactCallCenter", "FactInternetSalesReason"]
    dims = ["DimDate", "DimProduct", "DimProductSubcategory", "DimProductCategory", "DimCustomer", "DimGeography",
            "DimSalesTerritory", "DimCurrency", "DimPromotion", "DimReseller", "DimEmployee", "DimSalesReason",
            "DimAccount", "DimOrganization", "DimDepartmentGroup", "DimScenario"]
    p = {}
    for i, t in enumerate(facts):
        p[t] = (0.4 + (i % 3) * 2.3, 8.6 - (i // 3) * 3.0)
    for i, t in enumerate(dims):
        p[t] = (8.0 + (i % 3) * 2.35, 9.0 - (i // 3) * 1.75)
    for ch, c, par, pc in fks:
        if ch in p and par in p and ch != par:
            (x1, y1), (x2, y2) = p[ch], p[par]
            ax.plot([x1 + 1.0, x2 + 1.0], [y1 - 0.25, y2 - 0.25], color="#a6a6a6", lw=0.6, zorder=0)
    for t, (x, y) in p.items():
        box(ax, x, y - 0.5, 2.05, 0.55, f"{t}\n({len(cols[t])} cols)", "#f8cbad" if t.startswith("Fact") else "#bdd7ee", fs=7)
    standalone = ["DatabaseLog", "AdventureWorksDWBuildVersion", "NewFactCurrencyRate", "ProspectiveBuyer",
                  "FactAdditionalInternationalProductDescription", "sysdiagrams"]
    ax.text(0.4, 0.95, "No FK relationships: " + ", ".join(standalone), fontsize=8, style="italic")
    ax.set_title("Figure: AdventureWorksDW2022 - all 31 tables and FK relationships (45 FKs)", fontsize=12, fontweight="bold")
    return save(fig, "er_overview.png")


def main():
    cols, fks = load_meta()
    out = [architecture(), network_flow(), cdc_flow(), security(), er_overview(cols, fks)]
    out.append(er("er_internet_sales.png", "ER: Internet Sales star schema", "FactInternetSales",
                  ["DimDate", "DimProduct", "DimCustomer", "DimPromotion", "DimCurrency", "DimSalesTerritory",
                   "DimGeography", "DimProductSubcategory", "DimProductCategory"], cols, fks,
                  ["FactInternetSalesReason", "DimSalesReason"]))
    out.append(er("er_reseller_sales.png", "ER: Reseller Sales star schema", "FactResellerSales",
                  ["DimDate", "DimProduct", "DimReseller", "DimEmployee", "DimPromotion", "DimCurrency",
                   "DimSalesTerritory", "DimGeography"], cols, fks, ["FactSalesQuota"]))
    out.append(er("er_finance.png", "ER: Finance and currency", "FactFinance",
                  ["DimDate", "DimAccount", "DimOrganization", "DimDepartmentGroup", "DimScenario", "DimCurrency"],
                  cols, fks, ["FactCurrencyRate"]))
    out.append(er("er_inventory_other.png", "ER: Inventory, survey and call center", "FactProductInventory",
                  ["DimDate", "DimProduct", "DimCustomer"], cols, fks, ["FactSurveyResponse", "FactCallCenter"]))
    for p in out:
        print(p)


if __name__ == "__main__":
    main()
