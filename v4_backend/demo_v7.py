"""V7 additive demo features. Existing V6 records are retained."""
import io
from datetime import date
from fastapi import Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from demo_v6 import db, rows, days, calculate, Pay, SITES, audit

class Run(BaseModel):
    month:str
    fixed:int=Field(0,ge=0,le=1000000)
    pf:int=Field(0,ge=0,le=1000000)
    esic:int=Field(0,ge=0,le=1000000)
    other:int=Field(0,ge=0,le=1000000)

def register(c,month):
    return rows(c,"SELECT * FROM payroll_v7 WHERE month=? ORDER BY id",(month,))

def workbook(data,title):
    w=Workbook();s=w.active;s.title="Demo report"
    keys=list(data[0]) if data else ["No records"]
    s.append(["RELIABLE PACKAGING INDUSTRIES LIMITED — FICTIONAL TEST"])
    s.append([title]);s.append(keys)
    for r in data:
        s.append([r[k] for k in keys])
        for cell in s[s.max_row]:
            if isinstance(cell.value,str):cell.data_type="s"
            elif isinstance(cell.value,(int,float)):cell.number_format="#,##0.00"
    for cell in s[3]:
        cell.fill=PatternFill("solid",fgColor="153B59");cell.font=Font(color="FFFFFF",bold=True)
    s["A1"].font=Font(bold=True,color="153B59",size=14)
    s.freeze_panes="A4";s.auto_filter.ref=f"A3:{get_column_letter(len(keys))}{s.max_row}"
    for i,k in enumerate(keys,1):s.column_dimensions[get_column_letter(i)].width=max(18,min(38,len(k)+8))
    if len(keys)>1:s.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(keys))
    b=io.BytesIO();w.save(b);b.seek(0)
    return StreamingResponse(b,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":'attachment; filename="demo-report.xlsx"'})

def install_v7(app,permit):
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS payroll_v7(month TEXT,id TEXT,name TEXT,site TEXT,salary INTEGER,paid_days REAL,ot_days REAL,earned REAL,ot REAL,fixed INTEGER,pf INTEGER,esic INTEGER,other INTEGER,gross REAL,deductions REAL,net REAL,PRIMARY KEY(month,id))""")
    hr=permit("admin","hr");md=permit("admin","md")
    @app.get("/v7/payroll")
    def get_payroll(month:str,user=Depends(hr)):
        days(month)
        with db() as c:return register(c,month)
    @app.post("/v7/payroll")
    def run(p:Run,user=Depends(hr)):
        days(p.month)
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='payroll_control'").fetchone() and c.execute("SELECT 1 FROM payroll_control WHERE month=? AND status!='Draft'",(p.month,)).fetchone():raise HTTPException(409,"Payroll is not editable")
            raise HTTPException(409,"Use V8 payroll generation")
            employees=rows(c,"SELECT e.*,a.paid_days,a.ot_days FROM employee e LEFT JOIN attendance a ON e.id=a.id AND a.month=? WHERE e.active=1 ORDER BY e.id",(p.month,))
            missing=[e["id"] for e in employees if e["paid_days"] is None]
            if missing:raise HTTPException(422,"Missing approved attendance: "+", ".join(missing))
            c.execute("DELETE FROM payroll_v7 WHERE month=?",(p.month,))
            for e in employees:
                result=calculate(Pay(salary=e["salary"],month=p.month,paid_days=e["paid_days"],ot_days=e["ot_days"],fixed=p.fixed,pf=p.pf,esic=p.esic,other=p.other))
                c.execute("INSERT INTO payroll_v7 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(p.month,e["id"],e["name"],e["site"],e["salary"],e["paid_days"],e["ot_days"],result["earned"],result["ot"],p.fixed,p.pf,p.esic,p.other,result["gross"],result["deductions"],result["net"]))
            result=register(c,p.month)
        audit(user[1],"Generated demo payroll "+p.month)
        return result
    @app.get("/v7/profile/{ident}")
    def profile(ident:str,user=Depends(hr)):
        with db() as c:
            e=rows(c,"SELECT * FROM employee WHERE id=?",(ident,))
            if not e:raise HTTPException(404,"Employee not found")
            return {"employee":e[0],"attendance":rows(c,"SELECT * FROM attendance WHERE id=? ORDER BY month DESC",(ident,)),"payroll":rows(c,"SELECT p.*, COALESCE(s.status,'Draft') AS status FROM payroll_v7 p LEFT JOIN payroll_control s ON p.month=s.month WHERE p.id=? ORDER BY p.month DESC",(ident,))}
    @app.get("/v7/report")
    def report(kind:str,month:str="2026-11",ident:str="",user=Depends(permit("admin","hr","md"))):
        allowed={"admin":["employee","attendance","production","payroll"],"hr":["employee","attendance","payroll"],"md":["production"]}
        if kind not in allowed[user[1]]:raise HTTPException(403,"Role not permitted")
        with db() as c:
            if kind=="payroll":
                days(month);data=register(c,month)
                if ident:data=[r for r in data if r["id"]==ident]
            else:data=rows(c,"SELECT * FROM "+kind)
        return workbook(data,("Payslip "+ident if ident else kind.title()+" register")+" · "+month if kind=="payroll" else kind.title()+" · all records")
    @app.get("/v7/insight")
    def insight(question:str,user=Depends(md)):
        with db() as c:
            if question=="production":
                data=rows(c,"SELECT site,ROUND(SUM(tons),2) AS tons FROM production GROUP BY site")
                answer="All saved test production: "+", ".join(f"{r['site']}: {r['tons']} T" for r in data)
            elif question=="workforce":
                answer=f"Current active demo workforce: {c.execute('SELECT COUNT(*) FROM employee WHERE active=1').fetchone()[0]}"
            else:raise HTTPException(422,"Unsupported question")
        return {"answer":answer}
