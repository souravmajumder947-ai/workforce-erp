"""Additive local-only V8 payroll controls."""
import io, sqlite3, re, json
from salary_structure import effective, component_snapshot, KEYS
from datetime import datetime, timezone
from fastapi import Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from demo_v6 import db, rows, days, calculate, Pay, audit, DB
from demo_v7 import register, workbook
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape

class Adjustment(BaseModel):
    month:str
    id:str
    fixed:int=Field(0,ge=0,le=1000000)
    pf:int=Field(0,ge=0,le=1000000)
    esic:int=Field(0,ge=0,le=1000000)
    tds:int=Field(0,ge=0,le=1000000)
    advance:int=Field(0,ge=0,le=1000000)
    penalty:int=Field(0,ge=0,le=1000000)
    fooding:int=Field(0,ge=0,le=1000000)
    other:int=Field(0,ge=0,le=1000000)
    ot_eligible:bool=True
class Month(BaseModel):
    month:str
class Transition(Month):
    action:str
def state(c,month):
    r=c.execute("SELECT status FROM payroll_control WHERE month=?",(month,)).fetchone()
    return r[0] if r else "Draft"
def require_draft(c,month):
    if state(c,month)!="Draft":raise HTTPException(409,"Payroll is not editable")
def install_v8(app,permit):
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS payroll_control(month TEXT PRIMARY KEY,status TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS adjustment_v8(month TEXT,id TEXT,fixed INTEGER,pf INTEGER,esic INTEGER,tds INTEGER,advance INTEGER,penalty INTEGER,fooding INTEGER,other INTEGER,ot_eligible INTEGER,PRIMARY KEY(month,id))")
        c.execute("CREATE TABLE IF NOT EXISTS payroll_detail_v8(month TEXT,id TEXT,tds INTEGER,advance INTEGER,penalty INTEGER,fooding INTEGER,other INTEGER,PRIMARY KEY(month,id))")
    hr=permit("admin","hr");admin=permit("admin");md=permit("admin","md")
    @app.get("/v8/payroll")
    def get(month:str,user=Depends(hr)):
        days(month)
        with db() as c:return {"status":state(c,month),"rows":register(c,month),"adjustments":rows(c,"SELECT * FROM adjustment_v8 WHERE month=?",(month,))}
    @app.post("/v8/adjustment")
    def adjustment(p:Adjustment,user=Depends(hr)):
        days(p.month)
        with db() as c:
            c.execute("BEGIN IMMEDIATE");require_draft(c,p.month)
            if not c.execute("SELECT 1 FROM employee WHERE id=? AND active=1",(p.id,)).fetchone():raise HTTPException(422,"Unknown active employee")
            c.execute("INSERT OR REPLACE INTO adjustment_v8 VALUES(?,?,?,?,?,?,?,?,?,?,?)",(p.month,p.id,p.fixed,p.pf,p.esic,p.tds,p.advance,p.penalty,p.fooding,p.other,int(p.ot_eligible)))
            c.execute("DELETE FROM payroll_v7 WHERE month=?",(p.month,))
            c.execute("DELETE FROM payroll_detail_v8 WHERE month=?",(p.month,))
            c.execute("DELETE FROM payroll_components_v1144 WHERE month=?",(p.month,))
        audit(user[1],"Updated adjustment; invalidated draft "+p.month+" "+p.id)
        return {"ok":True}
    @app.post("/v8/run")
    def run(p:Month,user=Depends(hr)):
        days(p.month)
        with db() as c:
            c.execute("BEGIN IMMEDIATE");require_draft(c,p.month)
            employees=rows(c,"SELECT e.*,a.paid_days,a.ot_days FROM employee e LEFT JOIN attendance a ON e.id=a.id AND a.month=? WHERE e.active=1",(p.month,))
            if not employees:raise HTTPException(422,"No active employees")
            adjustments={r["id"]:r for r in rows(c,"SELECT * FROM adjustment_v8 WHERE month=?",(p.month,))}
            missing=[e["id"] for e in employees if e["paid_days"] is None or e["id"] not in adjustments]
            if missing:raise HTTPException(422,"Missing attendance or adjustments: "+", ".join(missing))
            c.execute("DELETE FROM payroll_v7 WHERE month=?",(p.month,))
            c.execute("DELETE FROM payroll_detail_v8 WHERE month=?",(p.month,))
            c.execute("DELETE FROM payroll_components_v1144 WHERE month=?",(p.month,))
            for e in employees:
                a=adjustments[e["id"]];ot=e["ot_days"] if a["ot_eligible"] else 0
                other=sum(a[k] for k in ("tds","advance","penalty","fooding","other"))
                structure=effective(c,e["id"],p.month)
                if structure and sum(structure[k] for k in KEYS)!=e["salary"]:raise HTTPException(422,"Salary structure mismatch: "+e["id"])
                if structure and a["fixed"] not in (0,structure["fixed_variable"]):raise HTTPException(422,"Conflicting fixed allowance: "+e["id"])
                fixed=structure["fixed_variable"] if structure else a["fixed"]
                result=calculate(Pay(salary=e["salary"],month=p.month,paid_days=e["paid_days"],ot_days=ot,fixed=fixed,pf=a["pf"],esic=a["esic"],other=other))
                if result["net"]<0:raise HTTPException(422,"Negative net: "+e["id"])
                c.execute("INSERT INTO payroll_v7 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(p.month,e["id"],e["name"],e["site"],e["salary"],e["paid_days"],ot,result["earned"],result["ot"],fixed,a["pf"],a["esic"],other,result["gross"],result["deductions"],result["net"]))
                if structure:
                    snap=component_snapshot(structure,result["earned"],e["paid_days"],days(p.month))
                    c.execute("INSERT INTO payroll_components_v1144 VALUES(?,?,?)",(p.month,e["id"],json.dumps(snap)))
                c.execute("INSERT INTO payroll_detail_v8 VALUES(?,?,?,?,?,?,?)",(p.month,e["id"],a["tds"],a["advance"],a["penalty"],a["fooding"],a["other"]))
        audit(user[1],"Generated V8 draft "+p.month)
        return {"ok":True}
    @app.post("/v8/transition")
    def transition(p:Transition,user=Depends(hr)):
        days(p.month)
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            old=state(c,p.month)
            rules={"submit":("Draft","HR Review","hr"),"approve":("HR Review","Approved","admin"),"lock":("Approved","Locked","admin"),"return":("HR Review","Draft","admin")}
            rule=rules.get(p.action)
            if not rule or old!=rule[0] or user[1]!=rule[2]:raise HTTPException(403,"Transition not permitted")
            if not register(c,p.month):raise HTTPException(422,"Generate payroll first")
            c.execute("INSERT OR REPLACE INTO payroll_control VALUES(?,?)",(p.month,rule[1]))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],p.month+" "+old+" -> "+rule[1]))
        return {"status":rule[1]}
    @app.get("/v8/payslip")
    def payslip(month:str,ident:str,user=Depends(hr)):
        from calendar import monthrange
        from classic_payslip import render_slip
        days(month)
        with db() as c:
            data=[r for r in register(c,month) if r["id"]==ident];status=state(c,month)
            detail=rows(c,"SELECT * FROM payroll_detail_v8 WHERE month=? AND id=?",(month,ident))
            snap=c.execute("SELECT payload FROM payroll_components_v1144 WHERE month=? AND id=?",(month,ident)).fetchone()
        if not data:raise HTTPException(404,"No payroll record")
        if status not in ("Approved","Locked"):raise HTTPException(409,"Payslip requires approved or locked payroll")
        year,m=map(int,month.split("-"))
        return render_slip(dict(data[0],month=month),detail[0] if detail else {},status,monthrange(year,m)[1],json.loads(snap[0]) if snap else None)
    @app.get("/v8/payslips")
    def bulk_payslips(month:str,user=Depends(hr)):
        from calendar import monthrange
        from classic_payslip import slip_bytes
        from zipfile import ZipFile, ZIP_DEFLATED
        days(month)
        year,m=map(int,month.split("-"))
        with db() as c:
            c.execute("BEGIN")
            status=state(c,month)
            if status not in ("Approved","Locked"):raise HTTPException(409,"Payslips require approved or locked payroll")
            data=register(c,month)
            if not data:raise HTTPException(404,"No payroll records")
            details={r["id"]:r for r in rows(c,"SELECT * FROM payroll_detail_v8 WHERE month=?",(month,))}
            snaps={r["id"]:json.loads(r["payload"]) for r in rows(c,"SELECT * FROM payroll_components_v1144 WHERE month=?",(month,))}
        b=io.BytesIO()
        with ZipFile(b,"w",ZIP_DEFLATED) as z:
            for i,r in enumerate(data,1):
                ident=r["id"]
                safe=re.sub(r"[^a-zA-Z0-9_-]","_",ident)
                z.writestr(f"{i:04d}-{safe}-{month}.pdf",slip_bytes(dict(r,month=month),details.get(ident,{}),status,monthrange(year,m)[1],snaps.get(ident)))
        b.seek(0)
        return StreamingResponse(b,media_type="application/zip")
    @app.get("/v8/backup")
    def backup(user=Depends(admin)):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            target=folder+"/backup.sqlite3"
            with db() as c:
                dest=sqlite3.connect(target)
                try:c.backup(dest)
                finally:dest.close()
            with open(target,"rb") as f:data=f.read()
        audit(user[1],"Downloaded local demo backup")
        return StreamingResponse(io.BytesIO(data),media_type="application/octet-stream")
    @app.get("/v8/ask")
    def ask(q:str,user=Depends(md)):
        q=q.lower()[:300]
        with db() as c:
            if re.search(r"salary|payroll|employee name|deduction",q):raise HTTPException(403,"Question outside management insight scope")
            if re.search(r"production|tons|tonnage|output",q):
                data=rows(c,"SELECT site,ROUND(SUM(tons),2) tons FROM production GROUP BY site")
                answer="All saved dates: "+", ".join(f"{r['site']}: {r['tons']} T" for r in data)
            elif re.search(r"workforce|headcount|employees|staff",q):
                answer="Current active workforce: "+str(c.execute("SELECT COUNT(*) FROM employee WHERE active=1").fetchone()[0])
            else:answer="Supported questions: total production by plant or current active workforce."
        return {"answer":answer}
