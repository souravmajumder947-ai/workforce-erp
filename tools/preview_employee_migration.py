"""Offline migration preview. No database connection or employee data writes."""
import argparse
from collections import Counter
from datetime import datetime,date
from openpyxl import load_workbook

def code(v):
    return str(int(v)) if isinstance(v,float) and v.is_integer() else str(v or "").strip()

def inspect(master,attendance):
    w=load_workbook(master,read_only=True,data_only=True)
    try:
        it=w.active.values
        header=[str(v or "").strip().lower() for v in next(it)]
        fields=["employee id","employee name","division","department","designation","shift","employment status","joining date","last working date"]
        idx=[header.index(k) for k in fields]
        employees={}
        for row in it:
            if not any(v is not None for v in row):continue
            vals=[row[i] for i in idx]
            ident=code(vals[0])
            if not ident or ident in employees:raise ValueError("Missing or duplicate employee ID")
            employees[ident]=vals
    finally:w.close()
    w=load_workbook(attendance,read_only=True,data_only=True)
    try:
        it=w.active.values
        header=[str(v or "").strip().lower() for v in next(it)]
        ci=header.index("employee code");di=header.index("date in")
        counts=Counter();seen=set()
        for row in it:
            if row[ci] is None and row[di] is None:continue
            ident=code(row[ci]);day=row[di]
            if not ident or not isinstance(day,date):raise ValueError("Invalid attendance row")
            key=(ident,day.date() if isinstance(day,datetime) else day)
            if key in seen:raise ValueError("Duplicate attendance employee/date")
            seen.add(key);counts[ident]+=1
    finally:w.close()
    matched=set(counts)&set(employees)
    return {"employees":len(employees),"status":dict(Counter(str(v[6]) for v in employees.values())),"divisions":dict(Counter(str(v[2]) for v in employees.values())),"attendance_records":sum(counts.values()),"matched_employees":len(matched),"matched_records":sum(counts[k] for k in matched),"unmatched_employees":len(set(counts)-matched),"unmatched_records":sum(v for k,v in counts.items() if k not in matched)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("master");p.add_argument("attendance")
    args=p.parse_args()
    import json
    print(json.dumps(inspect(args.master,args.attendance),indent=2))
    print("Preview only. No database writes. Salary data not supplied.")
