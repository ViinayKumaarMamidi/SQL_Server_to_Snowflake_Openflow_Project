import json, subprocess, sys
DB, SC, WH = "ADVENTUREWORKSDW2022", "DBO", "COMPUTE_WH"
P = ["DIMPRODUCT","DIMPRODUCTSUBCATEGORY","DIMPRODUCTCATEGORY"]
views = {
 "SV_INTERNET_SALES": (["FACTINTERNETSALES","FACTINTERNETSALESREASON","DIMCUSTOMER",*P,"DIMDATE","DIMPROMOTION","DIMCURRENCY","DIMSALESTERRITORY","DIMGEOGRAPHY","DIMSALESREASON","FACTADDITIONALINTERNATIONALPRODUCTDESCRIPTION"], "Internet (direct-to-customer) sales: revenue, cost, margin, orders, customers, products, promotions, territories and sales reasons."),
 "SV_RESELLER_SALES": (["FACTRESELLERSALES","FACTSALESQUOTA","DIMRESELLER","DIMEMPLOYEE",*P,"DIMDATE","DIMPROMOTION","DIMCURRENCY","DIMSALESTERRITORY","DIMGEOGRAPHY","FACTADDITIONALINTERNATIONALPRODUCTDESCRIPTION"], "Reseller (channel) sales and sales-rep quotas by reseller, employee, product, territory and date."),
 "SV_FINANCE": (["FACTFINANCE","DIMACCOUNT","DIMORGANIZATION","DIMDEPARTMENTGROUP","DIMSCENARIO","DIMDATE"], "General-ledger finance amounts by account, organization, department group, scenario (actual/budget/forecast) and date."),
 "SV_INVENTORY": (["FACTPRODUCTINVENTORY",*P,"DIMDATE"], "Daily product inventory snapshots: units in/out, balance and unit cost by product and date."),
 "SV_CURRENCY_RATES": (["FACTCURRENCYRATE","NEWFACTCURRENCYRATE","DIMCURRENCY","DIMDATE"], "Daily average and end-of-day currency exchange rates against USD."),
 "SV_CUSTOMER_MARKETING": (["FACTCALLCENTER","FACTSURVEYRESPONSE","PROSPECTIVEBUYER","DIMCUSTOMER","DIMGEOGRAPHY","DIMDATE","DIMPRODUCTCATEGORY","DIMPRODUCTSUBCATEGORY"], "Call-center operations, customer survey responses and prospective buyer demographics."),
}
def sql(q):
    r = subprocess.run(["snow","sql","-q",q,"--format","json"],capture_output=True,text=True)
    return json.loads(r.stdout)
only = sys.argv[1:] or list(views)
for name in only:
    tabs, desc = views[name]
    tables=[]
    for t in tabs:
        cols=[c["COLUMN_NAME"] for c in sql(f"select column_name from {DB}.information_schema.columns where table_schema='{SC}' and table_name='{t}' and data_type not in ('BINARY') order by ordinal_position")]
        tables.append({"database":DB,"schema":SC,"table":t,"columnNames":cols})
    proto={"json_proto":{"name":name,"database":DB,"schema":SC,"tables":tables,"semanticDescription":desc,"metadata":{"warehouse":WH}}}
    json.dump(proto,open(f"/workspace/sv_build/{name}_proto.json","w"))
    r=subprocess.run(["cortex","agent-studio","sv-generate","--file-path",f"/workspace/sv_build/{name}_proto.json","--out-path",f"/workspace/sv_build/{name}_resp.json"],capture_output=True,text=True)
    try:
        y=json.load(open(f"/workspace/sv_build/{name}_resp.json"))["json_proto"]["semanticYaml"]
        open(f"/workspace/sv_build/{name}.sv.yaml","w").write(y); print(name,"OK",len(y))
    except Exception as e: print(name,"FAIL",e,r.stdout[-500:],r.stderr[-500:])
