import json
D="Adventure_Works_DWH_Business_Ontology"; DB="ADVENTUREWORKSDW2022.DBO."
IS,RS,FI,IN,CR,CM="SV_INTERNET_SALES","SV_RESELLER_SALES","SV_FINANCE","SV_INVENTORY","SV_CURRENCY_RATES","SV_CUSTOMER_MARKETING"
# name, kind, area, description, synonyms, formula, reps[(sv, subtype, entity, subname)]
def E(sv,t): return (sv,"TABLE",None,t)
def M(sv,t,m): return (sv,"METRIC",t,m)
C=[
("Customer","ENTITY","Sales","An individual consumer who buys Adventure Works products through the internet channel; one row per customer in DIMCUSTOMER.",["Internet Customer","Buyer"],None,[E(IS,"DIMCUSTOMER"),E(CM,"DIMCUSTOMER")]),
("Product","ENTITY","Product","A sellable item (bike, component, clothing or accessory) identified by PRODUCTKEY in DIMPRODUCT.",["Item","SKU"],None,[E(IS,"DIMPRODUCT"),E(RS,"DIMPRODUCT"),E(IN,"DIMPRODUCT")]),
("Product Subcategory","DIMENSION","Product","Second level of the product hierarchy (e.g. Mountain Bikes, Helmets) grouping products.",["Subcategory"],None,[E(IS,"DIMPRODUCTSUBCATEGORY"),E(RS,"DIMPRODUCTSUBCATEGORY"),E(IN,"DIMPRODUCTSUBCATEGORY"),E(CM,"DIMPRODUCTSUBCATEGORY")]),
("Product Category","DIMENSION","Product","Top level of the product hierarchy: Bikes, Components, Clothing, Accessories.",["Category"],None,[E(IS,"DIMPRODUCTCATEGORY"),E(RS,"DIMPRODUCTCATEGORY"),E(IN,"DIMPRODUCTCATEGORY"),E(CM,"DIMPRODUCTCATEGORY")]),
("Reseller","ENTITY","Sales","A business (store, warehouse or specialty bike shop) that buys Adventure Works products for resale.",["Dealer","Channel Partner"],None,[E(RS,"DIMRESELLER")]),
("Employee","ENTITY","Sales","An Adventure Works employee; sales representatives own reseller orders and carry sales quotas.",["Sales Rep","Sales Person"],None,[E(RS,"DIMEMPLOYEE")]),
("Sales Territory","DIMENSION","Sales","Geographic sales region (region, country, group such as North America / Europe / Pacific) credited with a sale.",["Territory","Sales Region"],None,[E(IS,"DIMSALESTERRITORY"),E(RS,"DIMSALESTERRITORY")]),
("Geography","DIMENSION","Reference","Location hierarchy of city, state/province, postal code and country for customers and resellers.",["Location","Address Geography"],None,[E(IS,"DIMGEOGRAPHY"),E(RS,"DIMGEOGRAPHY"),E(CM,"DIMGEOGRAPHY")]),
("Promotion","DIMENSION","Sales","A discount or marketing offer applied to a sales order line (e.g. Volume Discount, Seasonal Discount, No Discount).",["Discount","Offer"],None,[E(IS,"DIMPROMOTION"),E(RS,"DIMPROMOTION")]),
("Currency","DIMENSION","Reference","Currency in which a transaction was recorded or a rate is quoted.",["Currency Code"],None,[E(IS,"DIMCURRENCY"),E(RS,"DIMCURRENCY"),E(CR,"DIMCURRENCY")]),
("Date","DIMENSION","Reference","Calendar and fiscal date hierarchy (day, month, quarter, year) used to analyse every fact over time.",["Calendar","Order Date","Fiscal Period"],None,[E(IS,"DIMDATE"),E(RS,"DIMDATE"),E(FI,"DIMDATE"),E(IN,"DIMDATE"),E(CR,"DIMDATE"),E(CM,"DIMDATE")]),
("Internet Sales Order","ENTITY","Sales","A direct-to-customer online order, identified by SALESORDERNUMBER with one or more order lines.",["Online Order","Web Order"],None,[E(IS,"FACTINTERNETSALES")]),
("Reseller Sales Order","ENTITY","Sales","An order placed by a reseller and handled by a sales representative, identified by SALESORDERNUMBER.",["Channel Order","Reseller Order"],None,[E(RS,"FACTRESELLERSALES")]),
("Sales Reason","DIMENSION","Sales","Customer-stated reason for an internet purchase (e.g. Price, Quality, Promotion, Review).",["Purchase Reason"],None,[E(IS,"DIMSALESREASON")]),
("Account","DIMENSION","Finance","General-ledger account in the chart of accounts (assets, liabilities, revenue, expenditures, etc.).",["GL Account","Chart of Accounts"],None,[E(FI,"DIMACCOUNT")]),
("Organization","DIMENSION","Finance","Legal/operating entity in the Adventure Works corporate hierarchy that books finance amounts.",["Business Unit","Entity"],None,[E(FI,"DIMORGANIZATION")]),
("Department Group","DIMENSION","Finance","Grouping of departments (e.g. Sales and Marketing, Manufacturing, Executive General) for finance reporting.",["Department"],None,[E(FI,"DIMDEPARTMENTGROUP")]),
("Scenario","DIMENSION","Finance","Planning scenario for a finance amount: Actual, Budget or Forecast.",["Plan Version"],None,[E(FI,"DIMSCENARIO")]),
("Inventory Snapshot","ENTITY","Supply Chain","Daily record of a product's inventory movement and on-hand balance at unit cost.",["Stock Position"],None,[E(IN,"FACTPRODUCTINVENTORY")]),
("Currency Rate","ENTITY","Reference","Daily average and end-of-day exchange rate of a currency against USD.",["Exchange Rate","FX Rate"],None,[E(CR,"FACTCURRENCYRATE"),E(CR,"NEWFACTCURRENCYRATE")]),
("Call Center Shift","ENTITY","Customer & Marketing","One call-center shift on a date: operators, calls, orders, issues and service grade.",["Call Center Day"],None,[E(CM,"FACTCALLCENTER")]),
("Survey Response","ENTITY","Customer & Marketing","A customer's response to a product-interest survey, tied to a product category/subcategory.",["Customer Survey"],None,[E(CM,"FACTSURVEYRESPONSE")]),
("Prospective Buyer","ENTITY","Customer & Marketing","A marketing prospect (not yet a customer) with demographic attributes used for targeting.",["Prospect","Lead"],None,[E(CM,"PROSPECTIVEBUYER")]),
# metrics
("Sales Amount","METRIC","Sales","Total sales revenue across channels: sum of SALESAMOUNT on order lines (after discounts, before tax and freight).",["Revenue","Net Sales"],"SUM(SALESAMOUNT)",[M(IS,"FACTINTERNETSALES","INTERNET_TOTAL_SALES"),M(RS,"FACTRESELLERSALES","RESELLER_TOTAL_SALES")]),
("Internet Sales Amount","METRIC","Sales","Sales revenue from the internet channel.",["Online Revenue"],"SUM(FACTINTERNETSALES.SALESAMOUNT)",[M(IS,"FACTINTERNETSALES","INTERNET_TOTAL_SALES")]),
("Reseller Sales Amount","METRIC","Sales","Sales revenue from the reseller channel.",["Channel Revenue"],"SUM(FACTRESELLERSALES.SALESAMOUNT)",[M(RS,"FACTRESELLERSALES","RESELLER_TOTAL_SALES")]),
("Total Product Cost","METRIC","Sales","Standard cost of products sold: sum of TOTALPRODUCTCOST on order lines.",["COGS","Cost of Goods Sold"],"SUM(TOTALPRODUCTCOST)",[M(IS,"FACTINTERNETSALES","INTERNET_TOTAL_COST"),M(RS,"FACTRESELLERSALES","RESELLER_TOTAL_COST")]),
("Gross Profit","METRIC","Sales","Sales Amount minus Total Product Cost.",["Gross Margin Amount"],"SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)",[M(IS,"FACTINTERNETSALES","INTERNET_GROSS_PROFIT"),M(RS,"FACTRESELLERSALES","RESELLER_GROSS_PROFIT")]),
("Order Count","METRIC","Sales","Number of distinct sales orders.",["Number of Orders"],"COUNT(DISTINCT SALESORDERNUMBER)",[M(IS,"FACTINTERNETSALES","INTERNET_ORDER_COUNT"),M(RS,"FACTRESELLERSALES","RESELLER_ORDER_COUNT")]),
("Units Sold","METRIC","Sales","Total quantity of product units ordered.",["Order Quantity"],"SUM(ORDERQUANTITY)",[M(IS,"FACTINTERNETSALES","INTERNET_UNITS_SOLD"),M(RS,"FACTRESELLERSALES","RESELLER_UNITS_SOLD")]),
("Tax Amount","METRIC","Sales","Total sales tax charged on orders.",["Tax"],"SUM(TAXAMT)",[M(IS,"FACTINTERNETSALES","INTERNET_TAX"),M(RS,"FACTRESELLERSALES","RESELLER_TAX")]),
("Freight","METRIC","Sales","Total shipping/freight charged on orders.",["Shipping Cost"],"SUM(FREIGHT)",[M(IS,"FACTINTERNETSALES","INTERNET_FREIGHT"),M(RS,"FACTRESELLERSALES","RESELLER_FREIGHT")]),
("Customer Count","METRIC","Sales","Number of distinct customers with internet orders.",["Active Customers"],"COUNT(DISTINCT FACTINTERNETSALES.CUSTOMERKEY)",[M(IS,"FACTINTERNETSALES","INTERNET_CUSTOMER_COUNT")]),
("Reseller Count","METRIC","Sales","Number of distinct resellers with orders.",["Active Resellers"],"COUNT(DISTINCT FACTRESELLERSALES.RESELLERKEY)",[M(RS,"FACTRESELLERSALES","RESELLER_COUNT")]),
("Sales Quota","METRIC","Sales","Sales amount target assigned to a sales representative per quarter.",["Quota","Sales Target"],"SUM(FACTSALESQUOTA.SALESAMOUNTQUOTA)",[M(RS,"FACTSALESQUOTA","TOTAL_SALES_QUOTA")]),
("Finance Amount","METRIC","Finance","General-ledger amount; only meaningful when filtered by Scenario and Account.",["GL Amount"],"SUM(FACTFINANCE.AMOUNT)",[M(FI,"FACTFINANCE","TOTAL_AMOUNT")]),
("Units In","METRIC","Supply Chain","Inventory units received.",["Receipts"],"SUM(FACTPRODUCTINVENTORY.UNITSIN)",[M(IN,"FACTPRODUCTINVENTORY","TOTAL_UNITS_IN")]),
("Units Out","METRIC","Supply Chain","Inventory units shipped/consumed.",["Issues","Shipments"],"SUM(FACTPRODUCTINVENTORY.UNITSOUT)",[M(IN,"FACTPRODUCTINVENTORY","TOTAL_UNITS_OUT")]),
("Units On Hand","METRIC","Supply Chain","Inventory unit balance; semi-additive, valid for a single snapshot date.",["Stock Balance","Units Balance"],"SUM(FACTPRODUCTINVENTORY.UNITSBALANCE)",[M(IN,"FACTPRODUCTINVENTORY","TOTAL_UNITS_BALANCE")]),
("Inventory Value","METRIC","Supply Chain","Units On Hand multiplied by unit cost; valid for a single snapshot date.",["Stock Value"],"SUM(UNITSBALANCE * UNITCOST)",[M(IN,"FACTPRODUCTINVENTORY","INVENTORY_VALUE")]),
("Average Exchange Rate","METRIC","Reference","Mean of daily average exchange rates against USD.",["Avg FX Rate"],"AVG(FACTCURRENCYRATE.AVERAGERATE)",[M(CR,"FACTCURRENCYRATE","AVG_AVERAGE_RATE")]),
("End of Day Exchange Rate","METRIC","Reference","Mean of end-of-day exchange rates against USD.",["Closing Rate"],"AVG(FACTCURRENCYRATE.ENDOFDAYRATE)",[M(CR,"FACTCURRENCYRATE","AVG_END_OF_DAY_RATE")]),
("Total Calls","METRIC","Customer & Marketing","Total inbound calls handled by the call center.",["Call Volume"],"SUM(FACTCALLCENTER.CALLS)",[M(CM,"FACTCALLCENTER","TOTAL_CALLS")]),
("Call Center Orders","METRIC","Customer & Marketing","Orders taken by the call center.",[],"SUM(FACTCALLCENTER.ORDERS)",[M(CM,"FACTCALLCENTER","TOTAL_CALL_CENTER_ORDERS")]),
("Issues Raised","METRIC","Customer & Marketing","Customer issues raised during call-center shifts.",["Complaints"],"SUM(FACTCALLCENTER.ISSUESRAISED)",[M(CM,"FACTCALLCENTER","TOTAL_ISSUES_RAISED")]),
("Service Grade","METRIC","Customer & Marketing","Average call-center service grade (share of calls abandoned/served per SLA).",["Service Level"],"AVG(FACTCALLCENTER.SERVICEGRADE)",[M(CM,"FACTCALLCENTER","AVG_SERVICE_GRADE")]),
("Survey Response Count","METRIC","Customer & Marketing","Number of customer survey responses.",[],"COUNT(FACTSURVEYRESPONSE.SURVEYRESPONSEKEY)",[M(CM,"FACTSURVEYRESPONSE","SURVEY_RESPONSE_COUNT")]),
("Prospect Count","METRIC","Customer & Marketing","Number of prospective buyers.",["Lead Count"],"COUNT(PROSPECTIVEBUYER.PROSPECTIVEBUYERKEY)",[M(CM,"PROSPECTIVEBUYER","PROSPECT_COUNT")]),
]
# source, target, type, evidence
R=[
("Product Category","Product Subcategory","HAS_PART","DIMPRODUCTSUBCATEGORY.PRODUCTCATEGORYKEY join"),
("Product Subcategory","Product","HAS_PART","DIMPRODUCT.PRODUCTSUBCATEGORYKEY join"),
("Internet Sales Order","Product","RELATED_TO","FACTINTERNETSALES.PRODUCTKEY join"),
("Reseller Sales Order","Product","RELATED_TO","FACTRESELLERSALES.PRODUCTKEY join"),
("Internet Sales Order","Customer","RELATED_TO","FACTINTERNETSALES.CUSTOMERKEY join"),
("Reseller Sales Order","Reseller","RELATED_TO","FACTRESELLERSALES.RESELLERKEY join"),
("Reseller Sales Order","Employee","RELATED_TO","FACTRESELLERSALES.EMPLOYEEKEY join"),
("Sales Territory","Internet Sales Order","CLASSIFIES","FACTINTERNETSALES.SALESTERRITORYKEY join"),
("Sales Territory","Reseller Sales Order","CLASSIFIES","FACTRESELLERSALES.SALESTERRITORYKEY join"),
("Promotion","Internet Sales Order","CLASSIFIES","FACTINTERNETSALES.PROMOTIONKEY join"),
("Promotion","Reseller Sales Order","CLASSIFIES","FACTRESELLERSALES.PROMOTIONKEY join"),
("Sales Reason","Internet Sales Order","CLASSIFIES","FACTINTERNETSALESREASON bridge"),
("Geography","Customer","CLASSIFIES","DIMCUSTOMER.GEOGRAPHYKEY join"),
("Geography","Reseller","CLASSIFIES","DIMRESELLER.GEOGRAPHYKEY join"),
("Product Category","Survey Response","CLASSIFIES","FACTSURVEYRESPONSE.PRODUCTCATEGORYKEY join"),
("Survey Response","Customer","RELATED_TO","FACTSURVEYRESPONSE.CUSTOMERKEY join"),
("Account","Finance Amount","SCOPES","FACTFINANCE.ACCOUNTKEY join"),
("Scenario","Finance Amount","SCOPES","FACTFINANCE.SCENARIOKEY join; amount meaningful only per scenario"),
("Organization","Finance Amount","SCOPES","FACTFINANCE.ORGANIZATIONKEY join"),
("Department Group","Finance Amount","SCOPES","FACTFINANCE.DEPARTMENTGROUPKEY join"),
("Inventory Snapshot","Product","RELATED_TO","FACTPRODUCTINVENTORY.PRODUCTKEY join"),
("Currency Rate","Currency","RELATED_TO","FACTCURRENCYRATE.CURRENCYKEY join"),
("Currency","Internet Sales Order","CLASSIFIES","FACTINTERNETSALES.CURRENCYKEY join"),
("Currency","Reseller Sales Order","CLASSIFIES","FACTRESELLERSALES.CURRENCYKEY join"),
("Sales Amount","Internet Sales Amount","HAS_VARIANT","Internet channel variant of Sales Amount"),
("Sales Amount","Reseller Sales Amount","HAS_VARIANT","Reseller channel variant of Sales Amount"),
("Sales Amount","Gross Profit","DERIVES","Gross Profit = SUM(SALESAMOUNT) - SUM(TOTALPRODUCTCOST)"),
("Total Product Cost","Gross Profit","DERIVES","Gross Profit formula"),
("Units On Hand","Inventory Value","DERIVES","INVENTORY_VALUE = SUM(UNITSBALANCE * UNITCOST)"),
("Sales Amount","Internet Sales Order","MEASURES","SALESAMOUNT on FACTINTERNETSALES"),
("Sales Amount","Reseller Sales Order","MEASURES","SALESAMOUNT on FACTRESELLERSALES"),
("Order Count","Internet Sales Order","MEASURES","COUNT DISTINCT SALESORDERNUMBER"),
("Customer Count","Customer","MEASURES","COUNT DISTINCT CUSTOMERKEY"),
("Reseller Count","Reseller","MEASURES","COUNT DISTINCT RESELLERKEY"),
("Sales Quota","Employee","MEASURES","FACTSALESQUOTA.EMPLOYEEKEY join"),
("Units On Hand","Inventory Snapshot","MEASURES","UNITSBALANCE on FACTPRODUCTINVENTORY"),
("Average Exchange Rate","Currency Rate","MEASURES","AVERAGERATE"),
("Total Calls","Call Center Shift","MEASURES","CALLS on FACTCALLCENTER"),
("Service Grade","Call Center Shift","MEASURES","SERVICEGRADE on FACTCALLCENTER"),
("Survey Response Count","Survey Response","MEASURES","COUNT of responses"),
("Prospect Count","Prospective Buyer","MEASURES","COUNT of prospects"),
("Prospective Buyer","Customer","RELATED_TO","Prospects are the marketing pipeline of future customers (no physical key)"),
]
names={c[0] for c in C}
for s,t,_,_ in R: assert s in names and t in names,(s,t)
q=lambda s:s.replace("'","''")
L=[f"-- Build script: Business Ontology {D}","-- Generated from ontology/build_ontology.py. Run as a role with CREATE ONTOLOGY DOMAIN on the account.",
"-- Prereq (as ACCOUNTADMIN):  GRANT CREATE ONTOLOGY DOMAIN ON ACCOUNT TO ROLE OPENFLOW_ADMIN;","USE ROLE OPENFLOW_ADMIN;","USE WAREHOUSE COMPUTE_WH;","",
"-- 1. Domain",f"SELECT SYSTEM$CREATE_ONTOLOGY_DOMAIN('{D}', 'Governed business concepts for the AdventureWorks DW, implemented by 6 semantic views in ADVENTUREWORKSDW2022.DBO.');","",
"-- 2. Nodes (draft, then approve)"]
for n,k,a,d,syn,f,_ in C:
    p={"name":n,"domainName":D,"itemKind":k,"description":f"[{a}] {d}","synonyms":syn,"sourceType":"SV_DEFINITION"}
    if f: p["formula"]=f; p["formulaSource"]=DB+C[[c[0] for c in C].index(n)][6][0][0]
    L.append(f"SELECT SYSTEM$DRAFT_ONTOLOGY_TERM('{q(json.dumps(p))}');")
L.append(""); L+= [f"SELECT SYSTEM$APPROVE_ONTOLOGY_TERM('{q(c[0])}');" for c in C]
L+=["","-- 3. Relationships (source -> target)"]
L+= [f"SELECT SYSTEM$CREATE_ONTOLOGY_RELATIONSHIP('{D}.{q(s)}', '{D}.{q(t)}', '{ty}', '', 'SV_DEFINITION');  -- {ev}" for s,t,ty,ev in R]
L+=["","-- 4. Representations (node -> semantic view object)"]
nrep=0
for n,k,a,d,syn,f,reps in C:
    for sv,st,ent,sub in reps:
        ref={"refType":"SEMANTIC_VIEW","fqn":DB+sv}
        if st=="METRIC": ref.update({"subObjectType":"METRIC","entityQualifier":ent,"subObjectName":sub})
        else: ref.update({"subObjectType":"ENTITY","subObjectName":sub})
        L.append(f"SELECT SYSTEM$CREATE_ONTOLOGY_ASSOCIATION('{q(n)}', '{json.dumps(ref)}', 'RELATED_SEMANTIC_VIEW', 'SV_DEFINITION');"); nrep+=1
L+=["","-- 5. Verify",f"SELECT SYSTEM$GET_ONTOLOGY_SUMMARY();",f"SELECT SYSTEM$GET_ONTOLOGY_GRAPH('{{\"domainName\":\"{D}\",\"includeAssociations\":true}}');"]
open("/workspace/ontology/Adventure_Works_DWH_Business_Ontology_build.sql","w").write("\n".join(L)+"\n")
json.dump({"concepts":C,"relationships":R},open("/workspace/ontology/model.json","w"))
print(len(C),"nodes",len(R),"rels",nrep,"reps")
