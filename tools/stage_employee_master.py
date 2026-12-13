"""Offline employee master staging. Never connects to ERP or production databases."""
import argparse,sqlite3
from pathlib import Path
from openpyxl import load_workbook
from datetime import date,datetime
FIELDS=("employee id","employee name","division","department","designation","shift","employment status","joining date","last working date")
def parse(path):
    w=load_workbook(path,read_only=True,data_only=True)
    try:
        it=w.active.values
        header=tuple(str(v or "").strip().lower() for v in next(it))
        if header!=FIELDS:raise ValueError("Unexpected employee master headers")
        result=[];seen=set()
        for row in it:
            if not any(v is not None for v in row):continue
            vals=[v.isoformat() if isinstance(v,date) else str(v or "").strip() for v in row]
            if not vals[0] or not vals[1] or vals[0] in seen:raise ValueError("Missing or duplicate employee identity")
            seen.add(vals[0]);result.append(vals)
        return result
    finally:w.close()
def stage(source,target):
    target=Path(target)
    if target.name!="employee_migration_stage.sqlite3":raise ValueError("Only dedicated staging filename allowed")
    records=parse(source)
    with target.open("xb"):pass
    try:
        with sqlite3.connect(target) as c:
            c.execute("CREATE TABLE staged_employee(id TEXT PRIMARY KEY,name TEXT,division TEXT,department TEXT,designation TEXT,shift TEXT,status TEXT,joining TEXT,last_working TEXT,payroll_ready INTEGER NOT NULL DEFAULT 0 CHECK(payroll_ready=0))")
            c.executemany("INSERT INTO staged_employee(id,name,division,department,designation,shift,status,joining,last_working) VALUES(?,?,?,?,?,?,?,?,?)",records)
            assert c.execute("SELECT COUNT(*) FROM staged_employee").fetchone()[0]==len(records)
    except Exception:
        target.unlink(missing_ok=True);raise
    return len(records)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("master");p.add_argument("destination");p.add_argument("--confirm",action="store_true");a=p.parse_args()
    if not a.confirm:print("Preview:",len(parse(a.master)),"employees; no writes")
    else:print("Staged",stage(a.master,a.destination),"employees; payroll disabled; keep staging file confidential")
