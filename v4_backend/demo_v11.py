"""V11 aggregate-only local demo intelligence; no schema or payroll mutations."""
from datetime import date
from typing import Literal
from executive_demo import sample_snapshot
from calendar import monthrange
from fastapi import Depends, HTTPException
from demo_v6 import db, rows, SITES
from demo_v8 import state
from demo_v7 import workbook

def snapshot(start,end,site):
    if start>end or site not in (*SITES,"All Demo Plants"):
        raise HTTPException(422,"Invalid filters")
    a,b=str(start),str(end)
    month=a[:7]
    full=start.day==1 and start.year==end.year and start.month==end.month and end.day==monthrange(end.year,end.month)[1]
    with db() as c:
        c.execute("BEGIN")
        prod=rows(c,"SELECT * FROM production WHERE day BETWEEN ? AND ? AND (?='All Demo Plants' OR site=?) ORDER BY day,site,machine",(a,b,site,site))
        head=c.execute("SELECT COUNT(*) FROM employee WHERE active=1 AND (?='All Demo Plants' OR site=?)",(site,site)).fetchone()[0]
        machines=[]
        for p in prod:
            target=c.execute("SELECT n,m FROM operations_v9 WHERE kind='machines' AND site=? AND a=? AND day<=? ORDER BY day DESC,id DESC LIMIT 1",(p["site"],p["machine"],p["day"])).fetchone()
            machines.append(dict(p,target=target[0] if target else None,standard_people=int(target[1]) if target else None))
        status=state(c,month) if full else "Full calendar month required"
        pay=c.execute("SELECT COUNT(*),SUM(gross),SUM(ot),SUM(earned),SUM(fixed),SUM(deductions),SUM(net) FROM payroll_v7 WHERE month=? AND (?='All Demo Plants' OR site=?)",(month,site,site)).fetchone() if full else None
        attendance=c.execute("SELECT COUNT(*),SUM(a.paid_days),SUM(a.ot_days) FROM attendance a JOIN employee e ON e.id=a.id WHERE a.month=? AND (?='All Demo Plants' OR e.site=?)",(month,site,site)).fetchone() if full else None
    tons=round(sum(p["tons"] for p in prod),2)
    people=sum(p["people"] for p in prod)
    gross=round(pay[1],2) if pay and pay[0] and status in ("Approved","Locked") else None
    alerts=[]
    if not prod:alerts.append("No production records for selection.")
    if len({p["day"] for p in prod})<(end-start).days+1:alerts.append("Some calendar dates have no production records; working-day schedule is unavailable.")
    if gross is None:alerts.append("Approved or locked monthly payroll unavailable for this selection.")
    if any(p["target"] is None for p in machines):alerts.append("Machine target missing for some recorded machine-days.")
    return dict(start=a,end=b,site=site,tons=tons,headcount=head,manpower_entries=people,tons_per_entry=round(tons/people,2) if people else None,production_days=len({p["day"] for p in prod}),payroll_status=status,gross=gross,earned=round(pay[3],2) if gross is not None else None,fixed=round(pay[4],2) if gross is not None else None,deductions=round(pay[5],2) if gross is not None else None,net=round(pay[6],2) if gross is not None else None,ot=round(pay[2],2) if gross is not None else None,payroll_per_recorded_ton=round(gross/tons,2) if gross is not None and tons else None,paid_days=attendance[1] if attendance else None,ot_days=attendance[2] if attendance else None,machines=machines,alerts=alerts)

def selected_snapshot(start,end,site,dataset):
    if start>end or site not in (*SITES,"All Demo Plants"):
        raise HTTPException(422,"Invalid filters")
    if dataset=="complete":
        return sample_snapshot(start,end,site)
    return dict(snapshot(start,end,site),dataset="recorded",dataset_label="Existing demo records")

def install_v11(app,permit):
    md=permit("admin","md")
    @app.get("/v11/executive")
    def executive(start:date,end:date,site:str="All Demo Plants",dataset:Literal["recorded","complete"]="recorded",user=Depends(md)):
        return selected_snapshot(start,end,site,dataset)
    @app.get("/v11/executive/export")
    def export(start:date,end:date,site:str="All Demo Plants",dataset:Literal["recorded","complete"]="recorded",user=Depends(md)):
        from executive_reports import xlsx
        return xlsx(selected_snapshot(start,end,site,dataset))
    @app.get("/v11/executive/pdf")
    def pdf(start:date,end:date,site:str="All Demo Plants",dataset:Literal["recorded","complete"]="recorded",user=Depends(md)):
        from executive_reports import pdf as render_pdf
        return render_pdf(selected_snapshot(start,end,site,dataset))
