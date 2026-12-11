# Business Ontology — Adventure_Works_DWH_Business_Ontology


## 1. Purpose

`Adventure_Works_DWH_Business_Ontology` is one governed vocabulary for the AdventureWorks data warehouse. It defines **what business concepts mean** (Customer, Sales Amount, Gross Profit, Scenario, …), **how they relate**, and **which semantic view object implements each one**. Business users, Cortex Analyst and Cortex Agents can then resolve a business word to the right, governed metric instead of guessing from table names.

## 2. Architecture — three layers

```
┌────────────────────────────────────────────────────────────────────┐
│ LAYER 1  Business Ontology  (governs MEANING)                      │
│   Domain: Adventure_Works_DWH_Business_Ontology                    │
│   48 nodes (23 entities/dimensions, 25 metrics) · 42 relationships │
└──────────────┬─────────────────────────────────────────────────────┘
               │ 76 representations (RELATED_SEMANTIC_VIEW)
┌──────────────▼─────────────────────────────────────────────────────┐
│ LAYER 2  Semantic Views  (EXECUTE metrics)  ADVENTUREWORKSDW2022.DBO│
│   SV_INTERNET_SALES   SV_RESELLER_SALES   SV_FINANCE               │
│   SV_INVENTORY        SV_CURRENCY_RATES   SV_CUSTOMER_MARKETING    │
└──────────────┬─────────────────────────────────────────────────────┘
               │ relationships / joins
┌──────────────▼─────────────────────────────────────────────────────┐
│ LAYER 3  Physical tables  ADVENTUREWORKSDW2022.DBO (DIM*/FACT*)    │
│   (*_JOURNAL_* CDC tables and system tables excluded)              │
└────────────────────────────────────────────────────────────────────┘
```

- The ontology stores **concepts**, not data. Records and values stay in tables; numbers are computed by semantic views.
- A semantic view has no ontology field. The link lives only as an ontology **representation** (`refType = SEMANTIC_VIEW`, pointing at an entity or metric).
- One concept can be implemented by several views (e.g. *Date* → all 6 views; *Sales Amount* → internet and reseller metrics). That is what makes it **conformed**.

## 3. Domain & business areas

Single top-level domain `Adventure_Works_DWH_Business_Ontology`. Each node's description is prefixed with its business area so it can be filtered and later split into subdomains (`Adventure_Works_DWH_Business_Ontology.Sales`, etc.) if separate stewardship is needed — subdomain access is granted per domain.

| Business area | Nodes | Primary semantic views |
|---|---|---|
| Sales | 20 | SV_CUSTOMER_MARKETING, SV_INTERNET_SALES, SV_RESELLER_SALES |
| Product | 3 | SV_CUSTOMER_MARKETING, SV_INTERNET_SALES, SV_INVENTORY, SV_RESELLER_SALES |
| Reference | 6 | SV_CURRENCY_RATES, SV_CUSTOMER_MARKETING, SV_FINANCE, SV_INTERNET_SALES, SV_INVENTORY, SV_RESELLER_SALES |
| Finance | 5 | SV_FINANCE |
| Supply Chain | 5 | SV_INVENTORY |
| Customer & Marketing | 9 | SV_CUSTOMER_MARKETING |

## 4. Concept catalog

### Sales

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Customer** | ENTITY | An individual consumer who buys Adventure Works products through the internet channel; one row per customer in DIMCUSTOMER. | Internet Customer, Buyer |  | `SV_INTERNET_SALES`.DIMCUSTOMER<br>`SV_CUSTOMER_MARKETING`.DIMCUSTOMER |
| **Reseller** | ENTITY | A business (store, warehouse or specialty bike shop) that buys Adventure Works products for resale. | Dealer, Channel Partner |  | `SV_RESELLER_SALES`.DIMRESELLER |
| **Employee** | ENTITY | An Adventure Works employee; sales representatives own reseller orders and carry sales quotas. | Sales Rep, Sales Person |  | `SV_RESELLER_SALES`.DIMEMPLOYEE |
| **Sales Territory** | DIMENSION | Geographic sales region (region, country, group such as North America / Europe / Pacific) credited with a sale. | Territory, Sales Region |  | `SV_INTERNET_SALES`.DIMSALESTERRITORY<br>`SV_RESELLER_SALES`.DIMSALESTERRITORY |
| **Promotion** | DIMENSION | A discount or marketing offer applied to a sales order line (e.g. Volume Discount, Seasonal Discount, No Discount). | Discount, Offer |  | `SV_INTERNET_SALES`.DIMPROMOTION<br>`SV_RESELLER_SALES`.DIMPROMOTION |
| **Internet Sales Order** | ENTITY | A direct-to-customer online order, identified by SALESORDERNUMBER with one or more order lines. | Online Order, Web Order |  | `SV_INTERNET_SALES`.FACTINTERNETSALES |
| **Reseller Sales Order** | ENTITY | An order placed by a reseller and handled by a sales representative, identified by SALESORDERNUMBER. | Channel Order, Reseller Order |  | `SV_RESELLER_SALES`.FACTRESELLERSALES |
| **Sales Reason** | DIMENSION | Customer-stated reason for an internet purchase (e.g. Price, Quality, Promotion, Review). | Purchase Reason |  | `SV_INTERNET_SALES`.DIMSALESREASON |
| **Sales Amount** | METRIC | Total sales revenue across channels: sum of SALESAMOUNT on order lines (after discounts, before tax and freight). | Revenue, Net Sales | `SUM(SALESAMOUNT)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_TOTAL_SALES<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_TOTAL_SALES |
| **Internet Sales Amount** | METRIC | Sales revenue from the internet channel. | Online Revenue | `SUM(FACTINTERNETSALES.SALESAMOUNT)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_TOTAL_SALES |
| **Reseller Sales Amount** | METRIC | Sales revenue from the reseller channel. | Channel Revenue | `SUM(FACTRESELLERSALES.SALESAMOUNT)` | `SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_TOTAL_SALES |
| **Total Product Cost** | METRIC | Standard cost of products sold: sum of TOTALPRODUCTCOST on order lines. | COGS, Cost of Goods Sold | `SUM(TOTALPRODUCTCOST)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_TOTAL_COST<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_TOTAL_COST |
| **Gross Profit** | METRIC | Sales Amount minus Total Product Cost. | Gross Margin Amount | `SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_GROSS_PROFIT<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_GROSS_PROFIT |
| **Order Count** | METRIC | Number of distinct sales orders. | Number of Orders | `COUNT(DISTINCT SALESORDERNUMBER)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_ORDER_COUNT<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_ORDER_COUNT |
| **Units Sold** | METRIC | Total quantity of product units ordered. | Order Quantity | `SUM(ORDERQUANTITY)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_UNITS_SOLD<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_UNITS_SOLD |
| **Tax Amount** | METRIC | Total sales tax charged on orders. | Tax | `SUM(TAXAMT)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_TAX<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_TAX |
| **Freight** | METRIC | Total shipping/freight charged on orders. | Shipping Cost | `SUM(FREIGHT)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_FREIGHT<br>`SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_FREIGHT |
| **Customer Count** | METRIC | Number of distinct customers with internet orders. | Active Customers | `COUNT(DISTINCT FACTINTERNETSALES.CUSTOMERKEY)` | `SV_INTERNET_SALES`.FACTINTERNETSALES.INTERNET_CUSTOMER_COUNT |
| **Reseller Count** | METRIC | Number of distinct resellers with orders. | Active Resellers | `COUNT(DISTINCT FACTRESELLERSALES.RESELLERKEY)` | `SV_RESELLER_SALES`.FACTRESELLERSALES.RESELLER_COUNT |
| **Sales Quota** | METRIC | Sales amount target assigned to a sales representative per quarter. | Quota, Sales Target | `SUM(FACTSALESQUOTA.SALESAMOUNTQUOTA)` | `SV_RESELLER_SALES`.FACTSALESQUOTA.TOTAL_SALES_QUOTA |

### Product

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Product** | ENTITY | A sellable item (bike, component, clothing or accessory) identified by PRODUCTKEY in DIMPRODUCT. | Item, SKU |  | `SV_INTERNET_SALES`.DIMPRODUCT<br>`SV_RESELLER_SALES`.DIMPRODUCT<br>`SV_INVENTORY`.DIMPRODUCT |
| **Product Subcategory** | DIMENSION | Second level of the product hierarchy (e.g. Mountain Bikes, Helmets) grouping products. | Subcategory |  | `SV_INTERNET_SALES`.DIMPRODUCTSUBCATEGORY<br>`SV_RESELLER_SALES`.DIMPRODUCTSUBCATEGORY<br>`SV_INVENTORY`.DIMPRODUCTSUBCATEGORY<br>`SV_CUSTOMER_MARKETING`.DIMPRODUCTSUBCATEGORY |
| **Product Category** | DIMENSION | Top level of the product hierarchy: Bikes, Components, Clothing, Accessories. | Category |  | `SV_INTERNET_SALES`.DIMPRODUCTCATEGORY<br>`SV_RESELLER_SALES`.DIMPRODUCTCATEGORY<br>`SV_INVENTORY`.DIMPRODUCTCATEGORY<br>`SV_CUSTOMER_MARKETING`.DIMPRODUCTCATEGORY |

### Reference

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Geography** | DIMENSION | Location hierarchy of city, state/province, postal code and country for customers and resellers. | Location, Address Geography |  | `SV_INTERNET_SALES`.DIMGEOGRAPHY<br>`SV_RESELLER_SALES`.DIMGEOGRAPHY<br>`SV_CUSTOMER_MARKETING`.DIMGEOGRAPHY |
| **Currency** | DIMENSION | Currency in which a transaction was recorded or a rate is quoted. | Currency Code |  | `SV_INTERNET_SALES`.DIMCURRENCY<br>`SV_RESELLER_SALES`.DIMCURRENCY<br>`SV_CURRENCY_RATES`.DIMCURRENCY |
| **Date** | DIMENSION | Calendar and fiscal date hierarchy (day, month, quarter, year) used to analyse every fact over time. | Calendar, Order Date, Fiscal Period |  | `SV_INTERNET_SALES`.DIMDATE<br>`SV_RESELLER_SALES`.DIMDATE<br>`SV_FINANCE`.DIMDATE<br>`SV_INVENTORY`.DIMDATE<br>`SV_CURRENCY_RATES`.DIMDATE<br>`SV_CUSTOMER_MARKETING`.DIMDATE |
| **Currency Rate** | ENTITY | Daily average and end-of-day exchange rate of a currency against USD. | Exchange Rate, FX Rate |  | `SV_CURRENCY_RATES`.FACTCURRENCYRATE<br>`SV_CURRENCY_RATES`.NEWFACTCURRENCYRATE |
| **Average Exchange Rate** | METRIC | Mean of daily average exchange rates against USD. | Avg FX Rate | `AVG(FACTCURRENCYRATE.AVERAGERATE)` | `SV_CURRENCY_RATES`.FACTCURRENCYRATE.AVG_AVERAGE_RATE |
| **End of Day Exchange Rate** | METRIC | Mean of end-of-day exchange rates against USD. | Closing Rate | `AVG(FACTCURRENCYRATE.ENDOFDAYRATE)` | `SV_CURRENCY_RATES`.FACTCURRENCYRATE.AVG_END_OF_DAY_RATE |

### Finance

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Account** | DIMENSION | General-ledger account in the chart of accounts (assets, liabilities, revenue, expenditures, etc.). | GL Account, Chart of Accounts |  | `SV_FINANCE`.DIMACCOUNT |
| **Organization** | DIMENSION | Legal/operating entity in the Adventure Works corporate hierarchy that books finance amounts. | Business Unit, Entity |  | `SV_FINANCE`.DIMORGANIZATION |
| **Department Group** | DIMENSION | Grouping of departments (e.g. Sales and Marketing, Manufacturing, Executive General) for finance reporting. | Department |  | `SV_FINANCE`.DIMDEPARTMENTGROUP |
| **Scenario** | DIMENSION | Planning scenario for a finance amount: Actual, Budget or Forecast. | Plan Version |  | `SV_FINANCE`.DIMSCENARIO |
| **Finance Amount** | METRIC | General-ledger amount; only meaningful when filtered by Scenario and Account. | GL Amount | `SUM(FACTFINANCE.AMOUNT)` | `SV_FINANCE`.FACTFINANCE.TOTAL_AMOUNT |

### Supply Chain

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Inventory Snapshot** | ENTITY | Daily record of a product's inventory movement and on-hand balance at unit cost. | Stock Position |  | `SV_INVENTORY`.FACTPRODUCTINVENTORY |
| **Units In** | METRIC | Inventory units received. | Receipts | `SUM(FACTPRODUCTINVENTORY.UNITSIN)` | `SV_INVENTORY`.FACTPRODUCTINVENTORY.TOTAL_UNITS_IN |
| **Units Out** | METRIC | Inventory units shipped/consumed. | Issues, Shipments | `SUM(FACTPRODUCTINVENTORY.UNITSOUT)` | `SV_INVENTORY`.FACTPRODUCTINVENTORY.TOTAL_UNITS_OUT |
| **Units On Hand** | METRIC | Inventory unit balance; semi-additive, valid for a single snapshot date. | Stock Balance, Units Balance | `SUM(FACTPRODUCTINVENTORY.UNITSBALANCE)` | `SV_INVENTORY`.FACTPRODUCTINVENTORY.TOTAL_UNITS_BALANCE |
| **Inventory Value** | METRIC | Units On Hand multiplied by unit cost; valid for a single snapshot date. | Stock Value | `SUM(UNITSBALANCE * UNITCOST)` | `SV_INVENTORY`.FACTPRODUCTINVENTORY.INVENTORY_VALUE |

### Customer & Marketing

| Node | Kind | Definition | Synonyms | Formula | Implemented by |
|---|---|---|---|---|---|
| **Call Center Shift** | ENTITY | One call-center shift on a date: operators, calls, orders, issues and service grade. | Call Center Day |  | `SV_CUSTOMER_MARKETING`.FACTCALLCENTER |
| **Survey Response** | ENTITY | A customer's response to a product-interest survey, tied to a product category/subcategory. | Customer Survey |  | `SV_CUSTOMER_MARKETING`.FACTSURVEYRESPONSE |
| **Prospective Buyer** | ENTITY | A marketing prospect (not yet a customer) with demographic attributes used for targeting. | Prospect, Lead |  | `SV_CUSTOMER_MARKETING`.PROSPECTIVEBUYER |
| **Total Calls** | METRIC | Total inbound calls handled by the call center. | Call Volume | `SUM(FACTCALLCENTER.CALLS)` | `SV_CUSTOMER_MARKETING`.FACTCALLCENTER.TOTAL_CALLS |
| **Call Center Orders** | METRIC | Orders taken by the call center. |  | `SUM(FACTCALLCENTER.ORDERS)` | `SV_CUSTOMER_MARKETING`.FACTCALLCENTER.TOTAL_CALL_CENTER_ORDERS |
| **Issues Raised** | METRIC | Customer issues raised during call-center shifts. | Complaints | `SUM(FACTCALLCENTER.ISSUESRAISED)` | `SV_CUSTOMER_MARKETING`.FACTCALLCENTER.TOTAL_ISSUES_RAISED |
| **Service Grade** | METRIC | Average call-center service grade (share of calls abandoned/served per SLA). | Service Level | `AVG(FACTCALLCENTER.SERVICEGRADE)` | `SV_CUSTOMER_MARKETING`.FACTCALLCENTER.AVG_SERVICE_GRADE |
| **Survey Response Count** | METRIC | Number of customer survey responses. |  | `COUNT(FACTSURVEYRESPONSE.SURVEYRESPONSEKEY)` | `SV_CUSTOMER_MARKETING`.FACTSURVEYRESPONSE.SURVEY_RESPONSE_COUNT |
| **Prospect Count** | METRIC | Number of prospective buyers. | Lead Count | `COUNT(PROSPECTIVEBUYER.PROSPECTIVEBUYERKEY)` | `SV_CUSTOMER_MARKETING`.PROSPECTIVEBUYER.PROSPECT_COUNT |

## 5. Relationship graph

Relationship types (Snowflake built-ins): `HAS_PART` whole→part · `HAS_VARIANT` general→variant · `DERIVES` input→result · `MEASURES` metric→entity · `CLASSIFIES` dimension→entity · `SCOPES` dimension→metric · `RELATED_TO` generic. Every edge is grounded in a semantic-view join or metric formula (Evidence column).

| # | Source | Type | Target | Evidence |
|---|---|---|---|---|
| 1 | Product Category | `HAS_PART` | Product Subcategory | DIMPRODUCTSUBCATEGORY.PRODUCTCATEGORYKEY join |
| 2 | Product Subcategory | `HAS_PART` | Product | DIMPRODUCT.PRODUCTSUBCATEGORYKEY join |
| 3 | Internet Sales Order | `RELATED_TO` | Product | FACTINTERNETSALES.PRODUCTKEY join |
| 4 | Reseller Sales Order | `RELATED_TO` | Product | FACTRESELLERSALES.PRODUCTKEY join |
| 5 | Internet Sales Order | `RELATED_TO` | Customer | FACTINTERNETSALES.CUSTOMERKEY join |
| 6 | Reseller Sales Order | `RELATED_TO` | Reseller | FACTRESELLERSALES.RESELLERKEY join |
| 7 | Reseller Sales Order | `RELATED_TO` | Employee | FACTRESELLERSALES.EMPLOYEEKEY join |
| 8 | Sales Territory | `CLASSIFIES` | Internet Sales Order | FACTINTERNETSALES.SALESTERRITORYKEY join |
| 9 | Sales Territory | `CLASSIFIES` | Reseller Sales Order | FACTRESELLERSALES.SALESTERRITORYKEY join |
| 10 | Promotion | `CLASSIFIES` | Internet Sales Order | FACTINTERNETSALES.PROMOTIONKEY join |
| 11 | Promotion | `CLASSIFIES` | Reseller Sales Order | FACTRESELLERSALES.PROMOTIONKEY join |
| 12 | Sales Reason | `CLASSIFIES` | Internet Sales Order | FACTINTERNETSALESREASON bridge |
| 13 | Geography | `CLASSIFIES` | Customer | DIMCUSTOMER.GEOGRAPHYKEY join |
| 14 | Geography | `CLASSIFIES` | Reseller | DIMRESELLER.GEOGRAPHYKEY join |
| 15 | Product Category | `CLASSIFIES` | Survey Response | FACTSURVEYRESPONSE.PRODUCTCATEGORYKEY join |
| 16 | Survey Response | `RELATED_TO` | Customer | FACTSURVEYRESPONSE.CUSTOMERKEY join |
| 17 | Account | `SCOPES` | Finance Amount | FACTFINANCE.ACCOUNTKEY join |
| 18 | Scenario | `SCOPES` | Finance Amount | FACTFINANCE.SCENARIOKEY join; amount meaningful only per scenario |
| 19 | Organization | `SCOPES` | Finance Amount | FACTFINANCE.ORGANIZATIONKEY join |
| 20 | Department Group | `SCOPES` | Finance Amount | FACTFINANCE.DEPARTMENTGROUPKEY join |
| 21 | Inventory Snapshot | `RELATED_TO` | Product | FACTPRODUCTINVENTORY.PRODUCTKEY join |
| 22 | Currency Rate | `RELATED_TO` | Currency | FACTCURRENCYRATE.CURRENCYKEY join |
| 23 | Currency | `CLASSIFIES` | Internet Sales Order | FACTINTERNETSALES.CURRENCYKEY join |
| 24 | Currency | `CLASSIFIES` | Reseller Sales Order | FACTRESELLERSALES.CURRENCYKEY join |
| 25 | Sales Amount | `HAS_VARIANT` | Internet Sales Amount | Internet channel variant of Sales Amount |
| 26 | Sales Amount | `HAS_VARIANT` | Reseller Sales Amount | Reseller channel variant of Sales Amount |
| 27 | Sales Amount | `DERIVES` | Gross Profit | Gross Profit = SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST) |
| 28 | Total Product Cost | `DERIVES` | Gross Profit | Gross Profit formula |
| 29 | Units On Hand | `DERIVES` | Inventory Value | INVENTORY_VALUE = SUM(UNITSBALANCE * UNITCOST) |
| 30 | Sales Amount | `MEASURES` | Internet Sales Order | SALESAMOUNT on FACTINTERNETSALES |
| 31 | Sales Amount | `MEASURES` | Reseller Sales Order | SALESAMOUNT on FACTRESELLERSALES |
| 32 | Order Count | `MEASURES` | Internet Sales Order | COUNT DISTINCT SALESORDERNUMBER |
| 33 | Customer Count | `MEASURES` | Customer | COUNT DISTINCT CUSTOMERKEY |
| 34 | Reseller Count | `MEASURES` | Reseller | COUNT DISTINCT RESELLERKEY |
| 35 | Sales Quota | `MEASURES` | Employee | FACTSALESQUOTA.EMPLOYEEKEY join |
| 36 | Units On Hand | `MEASURES` | Inventory Snapshot | UNITSBALANCE on FACTPRODUCTINVENTORY |
| 37 | Average Exchange Rate | `MEASURES` | Currency Rate | AVERAGERATE |
| 38 | Total Calls | `MEASURES` | Call Center Shift | CALLS on FACTCALLCENTER |
| 39 | Service Grade | `MEASURES` | Call Center Shift | SERVICEGRADE on FACTCALLCENTER |
| 40 | Survey Response Count | `MEASURES` | Survey Response | COUNT of responses |
| 41 | Prospect Count | `MEASURES` | Prospective Buyer | COUNT of prospects |
| 42 | Prospective Buyer | `RELATED_TO` | Customer | Prospects are the marketing pipeline of future customers (no physical key) |

**Core sales sub-graph**

```mermaid
graph LR
  PC[Product Category] -- HAS_PART --> PS[Product Subcategory] -- HAS_PART --> P[Product]
  ISO[Internet Sales Order] --> P
  RSO[Reseller Sales Order] --> P
  ISO --> C[Customer]
  RSO --> RS[Reseller]
  RSO --> EMP[Employee]
  ST[Sales Territory] -- CLASSIFIES --> ISO & RSO
  G[Geography] -- CLASSIFIES --> C & RS
  SA[Sales Amount] -- HAS_VARIANT --> ISA[Internet Sales Amount] & RSA[Reseller Sales Amount]
  SA -- DERIVES --> GP[Gross Profit]
  TPC[Total Product Cost] -- DERIVES --> GP
  SQ[Sales Quota] -- MEASURES --> EMP
```

## 6. Access & prerequisites

| Step | SQL | Run as |
|---|---|---|
| Allow domain creation | `GRANT CREATE ONTOLOGY DOMAIN ON ACCOUNT TO ROLE OPENFLOW_ADMIN;` | ACCOUNTADMIN |
| (already done) create semantic views | `GRANT CREATE SEMANTIC VIEW ON SCHEMA ADVENTUREWORKSDW2022.DBO TO ROLE OPENFLOW_ADMIN;` | done |
| Let analysts read the ontology | `GRANT READ ON ONTOLOGY DOMAIN "Adventure_Works_DWH_Business_Ontology" TO ROLE <ANALYST_ROLE>;` | owner (OPENFLOW_ADMIN) |
| Let stewards propose changes | `GRANT SUGGEST ON ONTOLOGY DOMAIN "Adventure_Works_DWH_Business_Ontology" TO ROLE <STEWARD_ROLE>;` | owner |
| Let stewards approve changes | `GRANT MODIFY ON ONTOLOGY DOMAIN "Adventure_Works_DWH_Business_Ontology" TO ROLE <STEWARD_ROLE>;` | owner |
| Let consumers query the data | `GRANT SELECT, REFERENCES ON SEMANTIC VIEW ADVENTUREWORKSDW2022.DBO.<SV> TO ROLE <ROLE>;` + `SELECT` on base tables | schema owner |

`CREATE ONTOLOGY DOMAIN` must be held by the **primary** role (secondary roles do not count); the creating role owns the domain. Revert: `REVOKE CREATE ONTOLOGY DOMAIN ON ACCOUNT FROM ROLE OPENFLOW_ADMIN;`

## 7. Build procedure

Files in `ontology/`:

| File | Purpose |
|---|---|
| `build_ontology.py` | Source of truth: concept, relationship and representation model. Regenerates the SQL. |
| `model.json` | Machine-readable dump of the model. |
| `Adventure_Works_DWH_Business_Ontology_build.sql` | Ordered build script (domain → 48 node drafts → approvals → 42 relationships → 76 representations → verify). |
| `make_md.py` | Regenerates this document and re-runs tests. |

Steps:
1. ACCOUNTADMIN runs the grant in §6.
2. As `OPENFLOW_ADMIN`, run `Adventure_Works_DWH_Business_Ontology_build.sql` top to bottom (or ask CoCo: *"run the ontology build script"*). Order matters: nodes must be ACTIVE before relationships and representations.
3. Every call returns JSON; check `"error": false`. A node that already exists returns `already exists` — skip it, do not retry.
4. Verify with the §10 tests. Count nodes/edges from `GET_ONTOLOGY_GRAPH`, not from the script log.
5. In Snowsight: **Catalog → Business Ontology**, open the domain, set **State = Active**.

Example calls from the script:
```sql
SELECT SYSTEM$CREATE_ONTOLOGY_DOMAIN('Adventure_Works_DWH_Business_Ontology', '...');
SELECT SYSTEM$DRAFT_ONTOLOGY_TERM('{"name": "Gross Profit", "domainName": "Adventure_Works_DWH_Business_Ontology", "itemKind": "METRIC", "formula": "SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)", ...}');
SELECT SYSTEM$APPROVE_ONTOLOGY_TERM('Gross Profit');
SELECT SYSTEM$CREATE_ONTOLOGY_RELATIONSHIP('Adventure_Works_DWH_Business_Ontology.Sales Amount', 'Adventure_Works_DWH_Business_Ontology.Gross Profit', 'DERIVES', '', 'SV_DEFINITION');
SELECT SYSTEM$CREATE_ONTOLOGY_ASSOCIATION('Gross Profit', '{"refType": "SEMANTIC_VIEW", "fqn": "ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES", "subObjectType": "METRIC", "entityQualifier": "FACTINTERNETSALES", "subObjectName": "INTERNET_GROSS_PROFIT"}', 'RELATED_SEMANTIC_VIEW', 'SV_DEFINITION');
```

## 8. Using the ontology and semantic views

### 8.1 Business question → concept → semantic view

| Business question | Ontology concepts | Semantic view | Metric / dimensions |
|---|---|---|---|
| What is total revenue by channel? | Sales Amount → Internet / Reseller Sales Amount | SV_INTERNET_SALES + SV_RESELLER_SALES | INTERNET_TOTAL_SALES, RESELLER_TOTAL_SALES |
| Which product categories are most profitable online? | Gross Profit, Product Category | SV_INTERNET_SALES | INTERNET_GROSS_PROFIT by DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME |
| Why do customers buy? | Sales Reason, Internet Sales Order | SV_INTERNET_SALES | INTERNET_ORDER_COUNT by DIMSALESREASON.SALESREASONNAME |
| Are sales reps hitting quota? | Sales Quota, Employee, Reseller Sales Amount | SV_RESELLER_SALES | TOTAL_SALES_QUOTA, RESELLER_TOTAL_SALES by DIMEMPLOYEE |
| Which reseller types sell most? | Reseller, Reseller Sales Amount | SV_RESELLER_SALES | RESELLER_TOTAL_SALES by DIMRESELLER.BUSINESSTYPE |
| Actual vs budget by account? | Finance Amount, Scenario, Account | SV_FINANCE | TOTAL_AMOUNT by SCENARIONAME, ACCOUNTTYPE |
| What is stock worth today? | Inventory Value, Units On Hand, Date | SV_INVENTORY | INVENTORY_VALUE filtered to one DATEKEY |
| How did the Euro move? | Average Exchange Rate, Currency, Date | SV_CURRENCY_RATES | AVG_AVERAGE_RATE by CALENDARYEAR, CURRENCYNAME='EURO' |
| Is the call center meeting service levels? | Service Grade, Total Calls, Call Center Shift | SV_CUSTOMER_MARKETING | AVG_SERVICE_GRADE by SHIFT |
| How big is the prospect pipeline? | Prospect Count, Prospective Buyer | SV_CUSTOMER_MARKETING | PROSPECT_COUNT |

### 8.2 Explore the ontology (after build)
```sql
SELECT SYSTEM$GET_ONTOLOGY_SUMMARY();
SELECT SYSTEM$GET_ONTOLOGY_TERM_LIST('Adventure_Works_DWH_Business_Ontology');
SELECT SYSTEM$GET_ONTOLOGY_TERM('Gross Profit');               -- definition, formula, relationships
SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{"termName":"Sales Amount","depth":2,"includeAssociations":true}');
SELECT SYSTEM$GET_ONTOLOGY_TERM_HISTORY('Gross Profit');       -- change log
```

### 8.3 Query the governed metric (SQL)
```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES
  DIMENSIONS DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME, DIMDATE.CALENDARYEAR
  METRICS FACTINTERNETSALES.INTERNET_GROSS_PROFIT)
ORDER BY CALENDARYEAR, INTERNET_GROSS_PROFIT DESC;
```

### 8.4 Natural language (Cortex Analyst)
```bash
cortex analyst query "Gross profit by product category for 2013" --view=ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES
cortex analyst query "Quota vs actual sales by sales rep" --view=ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES
```

### 8.5 Cortex Agent (recommended next step)
One agent with **six Cortex Analyst tools** (one per semantic view) plus **Business Ontology search**. The ontology tells the agent what a word means and which view implements it (e.g. *"revenue"* → *Sales Amount* → both sales views). The matching analyst tool then runs the governed metric. Ask CoCo: *"create an agent that uses the Adventure_Works_DWH_Business_Ontology and the six semantic views"*.

### 8.6 Usage rules carried by the ontology
- **Finance Amount** is scoped by Scenario and Account: always filter both.
- **Units On Hand / Inventory Value** are semi-additive: use a single snapshot date.
- **Sales Amount** = Internet + Reseller. The two channels live in separate views, so combine at the result level (see test O1).
- **Sales Reason** is many-to-many with orders: use Order Count, not Sales Amount, by reason.
- **Prospective Buyer** is not linked to Customer by key: query its metrics alone.

## 9. Semantic view inventory

| Semantic view | Nodes it implements |
|---|---|
| `ADVENTUREWORKSDW2022.DBO.SV_CURRENCY_RATES` | Average Exchange Rate, Currency, Currency Rate, Date, End of Day Exchange Rate |
| `ADVENTUREWORKSDW2022.DBO.SV_CUSTOMER_MARKETING` | Call Center Orders, Call Center Shift, Customer, Date, Geography, Issues Raised, Product Category, Product Subcategory, Prospect Count, Prospective Buyer, Service Grade, Survey Response, Survey Response Count, Total Calls |
| `ADVENTUREWORKSDW2022.DBO.SV_FINANCE` | Account, Date, Department Group, Finance Amount, Organization, Scenario |
| `ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES` | Currency, Customer, Customer Count, Date, Freight, Geography, Gross Profit, Internet Sales Amount, Internet Sales Order, Order Count, Product, Product Category, Product Subcategory, Promotion, Sales Amount, Sales Reason, Sales Territory, Tax Amount, Total Product Cost, Units Sold |
| `ADVENTUREWORKSDW2022.DBO.SV_INVENTORY` | Date, Inventory Snapshot, Inventory Value, Product, Product Category, Product Subcategory, Units In, Units On Hand, Units Out |
| `ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES` | Currency, Date, Employee, Freight, Geography, Gross Profit, Order Count, Product, Product Category, Product Subcategory, Promotion, Reseller, Reseller Count, Reseller Sales Amount, Reseller Sales Order, Sales Amount, Sales Quota, Sales Territory, Tax Amount, Total Product Cost, Units Sold |

Full per-view details (tables, joins, metrics, tests) are in `Semantic_Views_Runbook.md`.

## 10. Tests

### 10.1 Concept tests against semantic views (executed now)

These confirm that each concept's definition, relationship or formula holds in the deployed views.

**O1 — Concept: Sales Amount is conformed across channels (Internet + Reseller = base tables)**

```sql
SELECT i.INTERNET_TOTAL_SALES + r.RESELLER_TOTAL_SALES AS SALES_AMOUNT FROM (SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES METRICS FACTINTERNETSALES.INTERNET_TOTAL_SALES)) i, (SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES METRICS FACTRESELLERSALES.RESELLER_TOTAL_SALES)) r;
```
Reconciliation:
```sql
SELECT (SELECT SUM(SALESAMOUNT) FROM ADVENTUREWORKSDW2022.DBO.FACTINTERNETSALES)+(SELECT SUM(SALESAMOUNT) FROM ADVENTUREWORKSDW2022.DBO.FACTRESELLERSALES) AS SALES_AMOUNT;
```
Expected `[109809274.2]` · Actual `[109809274.2]`

| SALES_AMOUNT |
|---|
| 109809274.2030 |

**Status: PASS**

**O2 — Relationship: Sales Amount DERIVES Gross Profit (Gross Profit = Sales - Cost)**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES METRICS FACTINTERNETSALES.INTERNET_GROSS_PROFIT);
```
Reconciliation:
```sql
SELECT SUM(SALESAMOUNT)-SUM(TOTALPRODUCTCOST) FROM ADVENTUREWORKSDW2022.DBO.FACTINTERNETSALES;
```
Expected `[12080883.64]` · Actual `[12080883.64]`

| INTERNET_GROSS_PROFIT |
|---|
| 12080883.6450 |

**Status: PASS**

**O3 — Relationship: Product Category HAS_PART Product Subcategory HAS_PART Product (hierarchy resolves in SV)**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INVENTORY DIMENSIONS DIMPRODUCTCATEGORY.ENGLISHPRODUCTCATEGORYNAME METRICS FACTPRODUCTINVENTORY.TOTAL_UNITS_OUT) ORDER BY 2 DESC;
```
| ENGLISHPRODUCTCATEGORYNAME | TOTAL_UNITS_OUT |
|---|---|
| Bikes | 90220 |
| Clothing | 73598 |
| Accessories | 61931 |
| Components | 49027 |
| None | 0 |

**Status: PASS**

**O4 — Relationship: Scenario SCOPES Finance Amount (amount per scenario)**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_FINANCE DIMENSIONS DIMSCENARIO.SCENARIONAME METRICS FACTFINANCE.TOTAL_AMOUNT) ORDER BY 1;
```
| SCENARIONAME | TOTAL_AMOUNT |
|---|---|
| Actual | 1316228562.7 |
| Budget | 42411850.0 |

**Status: PASS**

**O5 — Concept: Date is a conformed dimension (same CALENDARYEAR axis in two views)**

```sql
SELECT i.CALENDARYEAR, i.INTERNET_TOTAL_SALES, r.RESELLER_TOTAL_SALES FROM (SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_INTERNET_SALES DIMENSIONS DIMDATE.CALENDARYEAR METRICS FACTINTERNETSALES.INTERNET_TOTAL_SALES)) i FULL JOIN (SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES DIMENSIONS DIMDATE.CALENDARYEAR METRICS FACTRESELLERSALES.RESELLER_TOTAL_SALES)) r USING (CALENDARYEAR) ORDER BY 1;
```
| CALENDARYEAR | INTERNET_TOTAL_SALES | RESELLER_TOTAL_SALES |
|---|---|---|
| 2010 | 43421.0364 | 489328.5787 |
| 2011 | 7075525.9291 | 18192802.7143 |
| 2012 | 5842485.1952 | 28193631.5321 |
| 2013 | 16351550.3400 | 33574834.1572 |
| 2014 | 45694.7200 | None |

**Status: PASS**

**O6 — Relationship: Sales Quota MEASURES Employee (quota vs actual per rep)**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_RESELLER_SALES DIMENSIONS DIMEMPLOYEE.LASTNAME METRICS FACTSALESQUOTA.TOTAL_SALES_QUOTA, FACTRESELLERSALES.RESELLER_TOTAL_SALES) ORDER BY 3 DESC NULLS LAST LIMIT 5;
```
| LASTNAME | TOTAL_SALES_QUOTA | RESELLER_TOTAL_SALES |
|---|---|---|
| Mitchell | 11786000.0000 | 10367007.4286 |
| Carson | 12198000.0000 | 10065803.5429 |
| Blythe | 11162000.0000 | 9293903.0055 |
| Pak | 10514000.0000 | 8503338.6472 |
| Reiter | 8541000.0000 | 7171012.7514 |

**Status: PASS**

**O7 — Concept: Service Grade MEASURES Call Center Shift**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_CUSTOMER_MARKETING DIMENSIONS FACTCALLCENTER.SHIFT METRICS FACTCALLCENTER.TOTAL_CALLS, FACTCALLCENTER.AVG_SERVICE_GRADE) ORDER BY 2 DESC;
```
| SHIFT | TOTAL_CALLS | AVG_SERVICE_GRADE |
|---|---|---|
| PM2 | 15378 | 0.10066666666666667 |
| PM1 | 12596 | 0.09866666666666667 |
| AM | 9743 | 0.09566666666666666 |
| midnight | 5632 | 0.1 |

**Status: PASS**

**O8 — Concept: Prospect Count**

```sql
SELECT * FROM SEMANTIC_VIEW(ADVENTUREWORKSDW2022.DBO.SV_CUSTOMER_MARKETING METRICS PROSPECTIVEBUYER.PROSPECT_COUNT);
```
Reconciliation:
```sql
SELECT COUNT(*) FROM ADVENTUREWORKSDW2022.DBO.PROSPECTIVEBUYER;
```
Expected `[2059.0]` · Actual `[2059.0]`

| PROSPECT_COUNT |
|---|
| 2059 |

**Status: PASS**

### 10.2 Ontology build tests (run after §7; status PENDING until the domain exists)

| # | Test | SQL | Expected |
|---|---|---|---|
| B1 | Domain exists | `SELECT SYSTEM$GET_ONTOLOGY_SUMMARY();` | `domains[]` contains `Adventure_Works_DWH_Business_Ontology` |
| B2 | All nodes ACTIVE | `SELECT SYSTEM$GET_ONTOLOGY_TERM_LIST('Adventure_Works_DWH_Business_Ontology');` | 48 terms, all `ACTIVE` |
| B3 | Relationships published | `SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{"domainName":"Adventure_Works_DWH_Business_Ontology"}');` | 42 relationships in `relationships[]` |
| B4 | Representations published | same, with `"includeAssociations":true` | 76 associations, all `refType=SEMANTIC_VIEW` |
| B5 | Metric definition | `SELECT SYSTEM$GET_ONTOLOGY_TERM('Gross Profit');` | `itemKind=METRIC`, formula `SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)`, DERIVES edges from Sales Amount and Total Product Cost |
| B6 | Conformed dimension | `SELECT SYSTEM$GET_ONTOLOGY_TERM('Date');` | 6 representations, one per semantic view |
| B7 | Traversal | `SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{"termName":"Product Category","depth":2}');` | reaches Product Subcategory → Product |
| B8 | Access | `SELECT SYSTEM$GET_ONTOLOGY_ACCESS();` | domain listed under `OWNERSHIP` for OPENFLOW_ADMIN |

### 10.3 Test summary

| Test | Description | Status |
|---|---|---|
| O1 | Concept: Sales Amount is conformed across channels (Internet + Reseller = base tables) | PASS |
| O2 | Relationship: Sales Amount DERIVES Gross Profit (Gross Profit = Sales - Cost) | PASS |
| O3 | Relationship: Product Category HAS_PART Product Subcategory HAS_PART Product (hierarchy resolves in SV) | PASS |
| O4 | Relationship: Scenario SCOPES Finance Amount (amount per scenario) | PASS |
| O5 | Concept: Date is a conformed dimension (same CALENDARYEAR axis in two views) | PASS |
| O6 | Relationship: Sales Quota MEASURES Employee (quota vs actual per rep) | PASS |
| O7 | Concept: Service Grade MEASURES Call Center Shift | PASS |
| O8 | Concept: Prospect Count | PASS |
| B1–B8 | Ontology build tests | PENDING (needs CREATE ONTOLOGY DOMAIN) |

## 11. Maintenance & governance

| Event | Action |
|---|---|
| Semantic view metric formula changes | Ask CoCo *"find drift between the ontology and semantic views"*. It compares bound metric formulas with `DESC SEMANTIC VIEW` and drafts edit cards for a steward to approve. |
| New metric added to a semantic view | Draft a new METRIC node, approve it, add a `RELATED_SEMANTIC_VIEW` representation and its DERIVES/MEASURES edges. Add it to `build_ontology.py`. |
| Semantic view renamed or dropped | Representations go stale. Delete or re-point them with `SYSTEM$DELETE_ONTOLOGY_ASSOCIATION` + create. |
| Change a definition | Never live-update. Use `SYSTEM$DRAFT_ONTOLOGY_TERM_UPDATE`, then a steward approves. History is kept in `GET_ONTOLOGY_TERM_HISTORY`. |
| Retire a concept | Tombstone: `SYSTEM$UPDATE_ONTOLOGY_TERM('<name>','{"status":"DELETED"}')`. |
| Separate stewardship per area | Create subdomains (e.g. `...Business_Ontology.Finance`) and grant `MODIFY` per subdomain. |

## 12. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Insufficient privileges to operate on account` on CREATE_ONTOLOGY_DOMAIN | Missing account privilege | §6 grant as ACCOUNTADMIN, using the primary role |
| `Domain not found` on DRAFT_ONTOLOGY_TERM | Domain not created, or no access | Run step 1 of the script; check `GET_ONTOLOGY_ACCESS` |
| `already exists` | Node with that name already in the domain | Skip; do not retry |
| Relationship approve fails | An endpoint node is still DRAFT | Approve nodes first |
| Nothing visible in Snowsight | State filter = Active while items are drafts | Set State = All |
| Domain looks empty for another role | No READ grant (looks like not-found) | Grant READ on the domain |
