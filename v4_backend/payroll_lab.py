"""V17 fictional payroll workflow. Own SQLite file; no original ERP writes."""
import io,json,sqlite3,uuid
from contextlib import contextmanager
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
from typing import Literal
from fastapi import Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from attendance_lab import fail,now,generated,validate,employee_rows,range_month,workbook_response

DB=Path(__file__).resolve().parent/"demo_data"/"v17_payroll_lab.sqlite3"
COMPONENTS=("basic","hra","conveyance","additional","other")
DAILY=(400,180,70,80,50)
STATES=("Draft","HR Review","Inputs Approved","Payroll Draft","Payroll Approved","Lab Locked")
def cents(value):return int(Decimal(str(value)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)*100)
def rupee(value):return value/100
def dump(obj):return json.dumps(obj,ensure_ascii=True)
@contextmanager
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS payroll_runs(id TEXT PRIMARY KEY,month TEXT NOT NULL,state TEXT NOT NULL,created TEXT NOT NULL,inputs TEXT NOT NULL,results TEXT NOT NULL,log TEXT NOT NULL)")
            yield c
    finally:c.close()
def get(c,ident):
    row=c.execute("SELECT * FROM payroll_runs WHERE id=?",(ident,)).fetchone()
    if row is None:fail("Payroll lab run not found",404)
    return dict(row)
def seed(month):
    range_month(month)
    records=validate(month,generated(month))
    result=[]
    for e in employee_rows(month,records):
        n=e["records"]
        result.append(dict(**e,paid_days=e["present"],approved_ot=e["ot_days"],structure={**{k:v*n for k,v in zip(COMPONENTS,DAILY)},"fixed_variable":1800,"ot_rate":390},reason=""))
    return result
def calculate(inputs):
    output=[]
    for e in inputs:
        s=e["structure"]; n=e["records"]
        # Round each prorated component to paise, then distribute the residual
        # to keep the earned subtotal exactly equal to the rounded total.
        raw={k:Decimal(s[k])*Decimal(str(e["paid_days"]))*100/n for k in COMPONENTS}
        parts={k:int(v) for k,v in raw.items()}
        earned=int(sum(raw.values()).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        remaining=earned-sum(parts.values())
        for k in sorted(COMPONENTS,key=lambda k:raw[k]-parts[k],reverse=True)[:remaining]:parts[k]+=1
        fixed=cents(s["fixed_variable"]);ot=cents(Decimal(s["ot_rate"])*Decimal(str(e["approved_ot"])))
        gross=earned+fixed+ot
        deduction=int((Decimal(gross)*Decimal("0.075")).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        baseline_gross=cents(e["present"]*780+1800+e["ot_days"]*390)
        baseline_deduction=int((Decimal(baseline_gross)*Decimal("0.075")).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        output.append(dict(**e,earned_components={k:rupee(v) for k,v in parts.items()},earned=rupee(earned),fixed=rupee(fixed),ot_pay=rupee(ot),gross=rupee(gross),deductions=rupee(deduction),net=rupee(gross-deduction),baseline_gross=rupee(baseline_gross),baseline_net=rupee(baseline_gross-baseline_deduction),variance=rupee(gross-baseline_gross)))
    return output
def aggregate(inputs,results):
    d={k:sum(e[k] for e in inputs) for k in ("records","present","absent","ot_days","paid_days","approved_ot")}
    d["employees"]=len(inputs)
    d["adjusted_employees"]=sum(bool(e["reason"]) for e in inputs)
    if results:
        d.update({k:rupee(sum(cents(r[k]) for r in results)) for k in ("earned","fixed","ot_pay","gross","deductions","net","baseline_gross","baseline_net","variance")})
    return d
def public(row):
    inputs=json.loads(row["inputs"]);results=json.loads(row["results"])
    return dict(id=row["id"],month=row["month"],created=row["created"],state=row["state"],inputs=inputs,results=results,summary=aggregate(inputs,results),log=json.loads(row["log"]))
class Create(BaseModel):
    month:Literal["2026-10","2026-11","2026-12"]
class Structure(BaseModel):
    basic:int=Field(ge=0,le=200000)
    hra:int=Field(ge=0,le=200000)
    conveyance:int=Field(ge=0,le=200000)
    additional:int=Field(ge=0,le=200000)
    other:int=Field(ge=0,le=200000)
    fixed_variable:int=Field(ge=0,le=200000)
    ot_rate:int=Field(ge=0,le=10000)
class Edit(BaseModel):
    paid_days:float=Field(ge=0,le=31,allow_inf_nan=False)
    approved_ot:float=Field(ge=0,le=31,allow_inf_nan=False)
    structure:Structure
    reason:Literal["Fictional paid-day correction","Fictional OT correction","Fictional salary revision","Fictional combined correction"]
class Transition(BaseModel):
    action:Literal["submit","approve_inputs","calculate","approve_payroll","lock"]
def audit(row,user,action,**details):
    log=json.loads(row["log"]);log.append(dict(at=now(),actor=user[1],action=action,**details));return dump(log)
def approved(row):
    if row["state"] not in ("Payroll Approved","Lab Locked"):fail("Approve fictional payroll before salary-slip or payroll export.",409)
    return json.loads(row["results"])
def pdf_response(rows,month,filename,state):
    b=io.BytesIO();p=canvas.Canvas(b,pagesize=A4);w,h=A4
    for e in rows:
        p.setFillColor(colors.HexColor("#10283b"));p.rect(0,h-110,w,110,fill=1,stroke=0)
        p.setFillColor(colors.white);p.setFont("Helvetica-Bold",17);p.drawString(38,h-38,"RELIABLE | FICTIONAL PAYROLL LAB")
        p.setFont("Helvetica",11);p.drawString(38,h-58,f"V17.0 Salary slip | {month} | {state}")
        p.drawString(38,h-79,"DEMO ONLY - NOT A REAL SALARY SLIP")
        p.setFillColor(colors.HexColor("#10283b"));p.setFont("Helvetica-Bold",13);p.drawString(38,h-141,e["name"]+"  |  "+e["employee_id"])
        p.setFont("Helvetica",10);p.drawString(38,h-161,e["site"]+f"  |  Scheduled days: {e['records']}  |  Paid days: {e['paid_days']:g}  |  OT days: {e['approved_ot']:g}")
        y=h-200
        p.setFont("Helvetica-Bold",11);p.drawString(38,y,"Earnings component");p.drawRightString(390,y,"Monthly rate (INR)");p.drawRightString(w-38,y,"Earned (INR)");y-=23
        for k in COMPONENTS:
            p.setFont("Helvetica",10);p.drawString(38,y,k.replace("_"," ").title());p.drawRightString(390,y,f"{e['structure'][k]:,.2f}");p.drawRightString(w-38,y,f"{e['earned_components'][k]:,.2f}");y-=24
        for name,amount in [("Prorated earned subtotal",e["earned"]),("Fixed Variable Allowance (not prorated)",e["fixed"]),("Overtime",e["ot_pay"]),("Gross earnings",e["gross"]),("Fictional deduction (7.5%)",e["deductions"]),("Net payable",e["net"])]:
            p.setStrokeColor(colors.HexColor("#dbe4e9"));p.line(38,y+15,w-38,y+15);p.setFont("Helvetica-Bold" if name in ("Gross earnings","Net payable") else "Helvetica",11);p.drawString(38,y,name);p.drawRightString(w-38,y,f"{amount:,.2f}");y-=27
        p.setFont("Helvetica",9);p.drawString(38,y-15,"Test calculation only; not statutory deductions or actual company policy.")
        p.drawString(38,y-31,"Created by Sourav Majumder | Reliable Workforce ERP")
        p.showPage()
    p.save();b.seek(0)
    return StreamingResponse(b,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="{filename}"'})
def install_payroll_lab(app,identity):
    def access(*roles):
        def check(user=Depends(identity)):
            if user[1] not in roles:fail("Payroll lab role not permitted",403)
            return user
        return check
    hr=access("admin","hr");md=access("admin","md")
    @app.get("/v17/runs")
    def list_runs(user=Depends(hr)):
        with connect() as c:return [dict(r) for r in c.execute("SELECT id,month,state,created FROM payroll_runs ORDER BY created DESC LIMIT 30")]
    @app.post("/v17/runs")
    def create(body:Create,user=Depends(hr)):
        ident=uuid.uuid4().hex;stamp=now();inputs=seed(body.month)
        with connect() as c:
            c.execute("INSERT INTO payroll_runs VALUES(?,?,?,?,?,?,?)",(ident,body.month,"Draft",stamp,dump(inputs),"[]",dump([dict(at=stamp,actor=user[1],action="Created isolated payroll scenario from validated fictional attendance")])))
            return public(get(c,ident))
    @app.get("/v17/runs/{ident}")
    def detail(ident:str,user=Depends(hr)):
        with connect() as c:return public(get(c,ident))
    @app.put("/v17/runs/{ident}/employee/{eid}")
    def edit(ident:str,eid:str,body:Edit,user=Depends(hr)):
        with connect() as c:
            c.execute("BEGIN IMMEDIATE");row=get(c,ident)
            if row["state"]!="Draft":fail("Inputs frozen after HR submission.",409)
            inputs=json.loads(row["inputs"]);e=next((x for x in inputs if x["employee_id"]==eid),None)
            if e is None:fail("Synthetic employee not found",404)
            if body.paid_days>e["records"] or body.approved_ot>body.paid_days:fail("Paid days cannot exceed scheduled days; OT cannot exceed paid days.")
            if body.paid_days*2%1 or body.approved_ot*2%1:fail("Use whole or half days.")
            before={k:e[k] for k in ("paid_days","approved_ot","structure","reason")}
            e.update(body.model_dump())
            c.execute("UPDATE payroll_runs SET inputs=?,log=? WHERE id=?",(dump(inputs),audit(row,user,"HR input adjusted",employee_id=eid,before=before,after=body.model_dump()),ident))
            return public(get(c,ident))
    @app.post("/v17/runs/{ident}/transition")
    def transition(ident:str,body:Transition,user=Depends(hr)):
        transitions={"submit":("Draft","HR Review"),"approve_inputs":("HR Review","Inputs Approved"),"calculate":("Inputs Approved","Payroll Draft"),"approve_payroll":("Payroll Draft","Payroll Approved"),"lock":("Payroll Approved","Lab Locked")}
        if body.action in ("approve_inputs","approve_payroll","lock") and user[1]!="admin":fail("Admin approval required",403)
        with connect() as c:
            c.execute("BEGIN IMMEDIATE");row=get(c,ident);before,after=transitions[body.action]
            if row["state"]!=before:fail("Invalid payroll lab transition",409)
            results=dump(calculate(json.loads(row["inputs"]))) if body.action=="calculate" else row["results"]
            c.execute("UPDATE payroll_runs SET state=?,results=?,log=? WHERE id=?",(after,results,audit(row,user,after),ident))
            return public(get(c,ident))
    @app.get("/v17/runs/{ident}/slips")
    def slips(ident:str,employee_id:str|None=None,user=Depends(hr)):
        with connect() as c:
            row=get(c,ident);results=approved(row)
            if employee_id:
                results=[e for e in results if e["employee_id"]==employee_id]
                if not results:fail("Synthetic employee not found",404)
            return pdf_response(results,row["month"],"V17-DEMO-"+row["month"]+"-"+(employee_id or "all")+".pdf",row["state"])
    @app.get("/v17/runs/{ident}/export")
    def export(ident:str,user=Depends(hr)):
        with connect() as c:
            row=get(c,ident);results=approved(row);items=[]
            for e in results:
                base={k:e[k] for k in ("employee_id","name","site","records","present","paid_days","ot_days","approved_ot","reason")}
                base.update({k+"_monthly":e["structure"][k] for k in COMPONENTS})
                base.update({k+"_earned":e["earned_components"][k] for k in COMPONENTS})
                base.update({k:e[k] for k in ("earned","fixed","ot_pay","gross","deductions","net","baseline_gross","variance")})
                items.append(base)
            return workbook_response(items,tuple(items[0]),"V17 fictional payroll","V17-DEMO-payroll-"+row["month"]+".xlsx")
    @app.get("/v17/summary")
    def summary(month:str,site:str="All Demo Plants",user=Depends(md)):
        range_month(month)
        if site not in ("All Demo Plants","Demo Plant A","Demo Plant B","Demo Office"):fail("Invalid site")
        with connect() as c:
            r=c.execute("SELECT * FROM payroll_runs WHERE month=? AND state IN ('Payroll Approved','Lab Locked') ORDER BY created DESC LIMIT 1",(month,)).fetchone()
            if not r:return {"available":False}
            d=public(dict(r));inputs=d["inputs"];results=d["results"]
            if site!="All Demo Plants":inputs=[e for e in inputs if e["site"]==site];results=[e for e in results if e["site"]==site]
            return dict(available=True,month=month,state=d["state"],summary=aggregate(inputs,results))
