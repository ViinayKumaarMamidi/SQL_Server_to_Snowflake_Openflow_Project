import subprocess, json, re
stmts=[l for l in open("Adventure_Works_DWH_Business_Ontology_build.sql").read().splitlines() if l.startswith("SELECT SYSTEM$")]
stmts=[s for s in stmts if "GET_ONTOLOGY" not in s]
log=[]; errs=[]
for s in stmts:
    q=re.sub(r";\s*--.*$",";",s)
    r=subprocess.run(["snow","sql","-q",q,"--format","json"],capture_output=True,text=True)
    try:
        v=list(json.loads(r.stdout)[0].values())[0]; j=json.loads(v)
        ok=not j.get("error")
    except Exception as e:
        j={"raw":(r.stdout+r.stderr)[-300:]}; ok=False
    log.append({"sql":q[:160],"ok":ok,"resp":j})
    if not ok: errs.append((q[:140],json.dumps(j)[:300]))
json.dump(log,open("build_log.json","w"),indent=1)
kinds={}
for l in log:
    k=re.search(r"SYSTEM\$(\w+)",l["sql"]).group(1); a=kinds.setdefault(k,[0,0]); a[0 if l["ok"] else 1]+=1
print(kinds); print(len(errs),"errors")
for e in errs[:15]: print(e)
