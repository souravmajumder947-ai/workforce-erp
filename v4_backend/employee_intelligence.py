"""Employee 360 V15: read-only demo intelligence. No mutations or production access."""
from collections import defaultdict
from datetime import date
from calendar import monthrange
from typing import Literal
from fastapi import Depends, HTTPException
from demo_v6 import db, rows, SITES
from executive_demo import START, END, ALL, PLANTS, working_dates

def grouped(items):
    out=defaultdict(list)
    for item in items: out[item["id"]].append(item)
    return out

def month_windows(start,end):
    month=start.replace(day=1)
    while month<=end:
        last=month.replace(day=monthrange(month.year,month.month)[1])
        if month>=start and last<=end: yield month,last
        if month.year==9999 and month.month==12: break
        month=date(month.year+(month.month==12),month.month%12+1,1)

def sample_attendance(start,end,plant_index,head):
    """Same schedule and absence/OT totals as executive_demo, distributed to fictitious people."""
    out=[]
    for day in working_dates(start,end):
        absent=1+(day.day+plant_index*2)%3
        absent_ids={(day.day*5+day.month*3+j)%head for j in range(absent)}
        present_ids=[i for i in range(head) if i not in absent_ids]
        ot_count=(day.day+plant_index)%4
        ot_ids={present_ids[(day.day+j)%len(present_ids)] for j in range(ot_count)}
        for i in range(head):
            out.append(dict(id=f"SIM-{plant_index+1}-{i+1:03d}",day=str(day),status="Absent" if i in absent_ids else "Present",ot=i in ot_ids))
    return out

def sample_data(start,end,site):
    if not START<=start<=end<=END or site=="Demo Office":
        return [],[],[],[],[],[]
    employees=[]; daily=[]; history=[]; warnings=[]; documents=[]; payroll=[]
    departments=("Production","Maintenance","Quality","Stores","HR & Administration")
    titles=("Machine operator","Maintenance technician","Quality inspector","Store assistant","HR assistant")
    for index,(plant,(_,_,_,head)) in enumerate(PLANTS.items()):
        if site not in (ALL,plant): continue
        daily.extend(sample_attendance(start,end,index,head))
        for i in range(head):
            ident=f"SIM-{index+1}-{i+1:03d}"
            dept=(0,0,0,0,0,1,1,2,3,4)[i%10]
            joining=f"{2021+i%5}-{i%9+1:02d}-01"
            employees.append(dict(id=ident,name=f"Sample Employee {index+1}-{i+1:03d}",site=plant,active=1,salary=None))
            history.append(dict(id=ident,kind="Joining",effective=joining,department=departments[dept],designation=titles[dept],site=plant,old_salary=None,new_salary=None,note="Fictional joining event"))
            if i%9==0:
                history.append(dict(id=ident,kind="Promotion",effective="2026-10-12",department=departments[dept],designation="Senior "+titles[dept],site=plant,old_salary=None,new_salary=None,note="Fictional promotion"))
            if i%7==0:
                history.append(dict(id=ident,kind="Increment",effective="2026-11-01",department="",designation="",site="",old_salary=22000,new_salary=24000,note="Fictional increment; informational only"))
            if i%13==0: warnings.append(dict(id=ident,issued="2026-11-09",subject="Fictional policy reminder"))
            if i%5!=0: documents.append(dict(id=ident,kind="Document",category="Appointment letter",expiry=None))
            if i%11==0: documents.append(dict(id=ident,kind="Document",category="Education",expiry="2026-11-20"))
        for first,last in month_windows(start,end):
            by_id=grouped(sample_attendance(first,last,index,head))
            for ident,records in by_id.items():
                present=sum(r["status"]=="Present" for r in records); ot=sum(r["ot"] for r in records)
                gross=present*780+1800+ot*390
                payroll.append(dict(id=ident,month=first.strftime("%Y-%m"),gross=gross, net=round(gross-gross*.075,2),status="Approved"))
    return employees,daily,history,warnings,documents,payroll

def saved_data(start,end,site):
    with db() as c:
        c.execute("BEGIN")
        employees=rows(c,"SELECT id,name,site,active,salary FROM employee WHERE (?=? OR site=?) ORDER BY id",(site,ALL,site))
        daily=rows(c,"SELECT a.id,a.day,a.status FROM daily_attendance_v13 a JOIN employee e ON e.id=a.id WHERE a.day BETWEEN ? AND ? AND (?=? OR e.site=?)",(str(start),str(end),site,ALL,site))
        history=rows(c,"SELECT l.id,l.kind,l.effective,l.department,l.designation,l.site,l.old_salary,l.new_salary,l.note FROM lifecycle_v1152 l JOIN employee e ON e.id=l.id WHERE l.effective<=? AND (?=? OR e.site=?) ORDER BY l.effective,l.seq",(str(end),site,ALL,site))
        warnings=rows(c,"SELECT w.id,w.issued,w.subject FROM warnings_v1153 w JOIN employee e ON e.id=w.id WHERE w.issued BETWEEN ? AND ? AND (?=? OR e.site=?)",(str(start),str(end),site,ALL,site))
        documents=rows(c,"SELECT d.id,d.kind,d.category,d.expiry FROM documents_v12 d JOIN employee e ON e.id=d.id WHERE (?=? OR e.site=?)",(site,ALL,site))
        payroll=rows(c,"SELECT p.id,p.month,p.gross,p.net,s.status FROM payroll_v7 p JOIN payroll_control s ON s.month=p.month JOIN employee e ON e.id=p.id WHERE s.status IN ('Approved','Locked') AND (?=? OR e.site=?) AND p.month BETWEEN ? AND ? ORDER BY p.month",(site,ALL,site,start.strftime("%Y-%m"),end.strftime("%Y-%m")))
    months={a.strftime("%Y-%m") for a,b in month_windows(start,end)}
    return employees,daily,history,warnings,documents,[p for p in payroll if p["month"] in months]

def summarize(start,end,site,dataset,source):
    employees,daily,history,warnings,documents,payroll=source
    if dataset=="complete":
        history=[r for r in history if r["effective"]<=str(end)]
        warnings=[r for r in warnings if str(start)<=r["issued"]<=str(end)]
    by_daily,by_history,by_warning,by_doc,by_pay=map(grouped,(daily,history,warnings,documents,payroll))
    result=[]
    for employee in employees:
        ident=employee["id"]; days=by_daily[ident]; events=by_history[ident]; events=sorted(events,key=lambda r:r["effective"])
        latest=lambda k:next((r[k] for r in reversed(events) if r.get(k)),"Not recorded")
        present=sum(r["status"]=="Present" for r in days)
        absent=sum(r["status"]=="Absent" for r in days)
        docs=by_doc[ident]; expired=[d for d in docs if d.get("expiry") and d["expiry"]<str(end)]
        result.append(dict(id=ident,name=employee["name"],site=employee["site"],active=bool(employee["active"]),department=latest("department"),designation=latest("designation"),joining=next((r["effective"] for r in events if r["kind"]=="Joining"),None),present=present,absent=absent,other=len(days)-present-absent,recorded_days=len(days),events=events,warnings=by_warning[ident],documents=docs,expired_count=len(expired),payroll=by_pay[ident]))
    trend={}
    for r in daily:
        key=r["day"][:7]; val=trend.setdefault(key,dict(month=key,present=0,absent=0,other=0))
        val[r["status"].lower() if r["status"] in ("Present","Absent") else "other"]+=1
    return dict(dataset=dataset,start=str(start),end=str(end),site=site,employees=result,trend=[trend[k] for k in sorted(trend)],coverage=not(dataset=="complete" and (not START<=start<=end<=END or site=="Demo Office")))

def install_employee_intelligence(app,permit):
    hr=permit("admin","hr")
    @app.get("/v15/employees")
    def workforce(start:date,end:date,site:str=ALL,dataset:Literal["complete","recorded"]="recorded",user=Depends(hr)):
        if start>end or (end-start).days>366 or site not in (*SITES,ALL):
            raise HTTPException(422,"Select a valid date range of at most 367 days and a demo plant.")
        return summarize(start,end,site,dataset,(sample_data if dataset=="complete" else saved_data)(start,end,site))
