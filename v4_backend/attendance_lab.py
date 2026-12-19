"""V16 isolated attendance→payroll laboratory. Never writes existing ERP DB."""
import base64, binascii, io, json, sqlite3, uuid, zipfile
from calendar import monthrange
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal
from decimal import Decimal, ROUND_HALF_UP
from fastapi import Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from openpyxl import Workbook, load_workbook
from employee_intelligence import sample_data
from executive_demo import ALL, PLANTS, sample_snapshot

LAB_DB=Path(__file__).resolve().parent/"demo_data"/"v16_lab.sqlite3"
MONTHS=("2026-10","2026-11","2026-12")
HEADERS=("employee_id","date","status","time_in","time_out","ot_day")
STATES=("Draft","Imported","HR Review","Attendance Approved","Payroll Draft","Payroll Approved","Lab Locked")
def fail(message,status=422): raise HTTPException(status,message)
def money(n): return float(Decimal(str(n)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))
def range_month(month):
    if month not in MONTHS: fail("Choose October, November or December 2026.")
    a=date.fromisoformat(month+"-01"); return a,a.replace(day=monthrange(a.year,a.month)[1])
@contextmanager
def lab_db():
    LAB_DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(LAB_DB,timeout=15);c.row_factory=sqlite3.Row
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,month TEXT,state TEXT,created TEXT,attendance TEXT NOT NULL,payroll TEXT NOT NULL,log TEXT NOT NULL)")
            yield c
    finally:c.close()
def now():return datetime.now(timezone.utc).isoformat()
def get(c,ident):
    row=c.execute("SELECT * FROM runs WHERE id=?",(ident,)).fetchone()
    if row is None: fail("Lab run not found",404)
    return dict(row)
def fixture(month):
    a,b=range_month(month); employees,daily,*_=sample_data(a,b,ALL)
    return employees,daily
def minutes(value):
    if not isinstance(value,str) or len(value)!=5 or value[2]!=":" or not (value[:2].isdigit() and value[3:].isdigit()):fail("Use 24-hour HH:MM times.")
    h,m=map(int,value.split(":"))
    if h>23 or m>59:fail("Invalid clock time.")
    return h*60+m
def generated(month):
    _,daily=fixture(month)
    return [dict(employee_id=r["id"],date=r["day"],status=r["status"],time_in=("09:15" if (i%17==0) else "08:55") if r["status"]=="Present" else "",time_out=("20:00" if r["ot"] else "18:00") if r["status"]=="Present" else "",ot_day=int(r["ot"])) for i,r in enumerate(daily)]
def validate(month,records):
    employees,daily=fixture(month)
    expected={(r["id"],r["day"]) for r in daily}
    seen=set();out=[]
    for r in records:
        k=r["employee_id"],r["date"]
        if k not in expected:fail("Unknown synthetic employee or unscheduled date. Only exact SIM IDs and selected fictional month allowed.")
        if k in seen:fail("Duplicate employee/date record: "+k[0]+" "+k[1])
        seen.add(k)
        status=r["status"];tin=r["time_in"];tout=r["time_out"];ot=r["ot_day"]
        if status not in ("Present","Absent") or type(ot) is not int or ot not in (0,1):fail("Status must be Present or Absent, OT day must be 0 or 1.")
        if status=="Absent":
            if tin or tout or ot:fail("Absent records cannot contain punches or OT.")
        else:
            if minutes(tout)<=minutes(tin):fail("Invalid punch order; overnight punches are not supported in this lab.")
            if ot and minutes(tout)<1200:fail("Fictional OT day requires out-time at or after 20:00.")
        out.append(dict(employee_id=k[0],date=k[1],status=status,time_in=tin,time_out=tout,ot_day=ot))
    if seen!=expected:fail("Incomplete batch: "+str(len(expected-seen))+" expected employee-day records missing.")
    return sorted(out,key=lambda r:(r["employee_id"],r["date"]))
def parse_upload(encoded):
    try:
        raw=base64.b64decode(encoded,validate=True)
        if not raw or len(raw)>1_500_000:fail("Maximum workbook size 1.5 MB.")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>8_000_000:fail("Workbook expanded size too large.")
        wb=load_workbook(io.BytesIO(raw),read_only=True,data_only=False)
        try:
            if wb.sheetnames!=["Attendance"]:fail("Use the generated Attendance workbook only.")
            ws=wb["Attendance"]; it=ws.iter_rows(values_only=True)
            if tuple(next(it,()))!=HEADERS:fail("Workbook headers must match the template exactly.")
            result=[]
            for row in it:
                if len(result)>=2500:fail("Too many attendance rows.")
                if len(row)!=len(HEADERS):fail("Unexpected workbook columns.")
                if any(isinstance(x,str) and x.startswith("=") for x in row):fail("Formulas are not accepted.")
                d=dict(zip(HEADERS,row))
                for key in ("employee_id","date","status","time_in","time_out"):d[key]=d[key] if d[key] is not None else ""
                result.append(d)
            return result
        finally:wb.close()
    except HTTPException:raise
    except Exception:fail("Invalid XLSX workbook.")
def workbook_response(rows,headers,sheet,filename):
    w=Workbook();s=w.active;s.title=sheet;s.append(list(headers))
    for r in rows:s.append([r.get(k) for k in headers])
    s.freeze_panes="A2";s.auto_filter.ref=s.dimensions
    for col in s.columns:s.column_dimensions[col[0].column_letter].width=20
    b=io.BytesIO();w.save(b);b.seek(0)
    return StreamingResponse(b,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":f'attachment; filename="{filename}"'})
def employee_rows(month,attendance,payroll=False):
    roster,_=fixture(month);groups=defaultdict(list)
    for r in attendance:groups[r["employee_id"]].append(r)
    result=[]
    for p in roster:
        days=groups[p["id"]];present=sum(r["status"]=="Present" for r in days);absent=sum(r["status"]=="Absent" for r in days);ot=sum(r["ot_day"] for r in days)
        late=sum(r["status"]=="Present" and minutes(r["time_in"])>550 for r in days)
        item=dict(employee_id=p["id"],name=p["name"],site=p["site"],records=len(days),present=present,absent=absent,late=late,ot_days=ot)
        if payroll:
            gross=present*780+1800+ot*390;deductions=money(gross*Decimal("0.075"))
            item.update(earned=present*780,fixed=1800,ot_pay=ot*390,gross=gross,deductions=deductions,net=money(gross-deductions))
        result.append(item)
    return result
def totals(rows):
    keys=("records","present","absent","late","ot_days","earned","fixed","ot_pay","gross","deductions","net")
    return {k:money(sum(r.get(k,0) for r in rows)) for k in keys}
def public(row,site=ALL,include_rows=True):
    attendance=json.loads(row["attendance"]);payroll=json.loads(row["payroll"])
    em=employee_rows(row["month"],attendance) if attendance else []
    if site!=ALL:em=[r for r in em if r["site"]==site];payroll=[r for r in payroll if r["site"]==site]
    a,b=range_month(row["month"]);ref=sample_snapshot(a,b,site)
    at=totals(em);pt=totals(payroll) if payroll else None
    data=dict(id=row["id"],month=row["month"],state=row["state"],created=row["created"],site=site,attendance=at,employees=len(em),payroll=pt,reference=dict(present=ref["present_person_days"],absent=ref["absent_person_days"],ot_days=ref["ot_days"],gross=ref["gross"],net=ref["net"]),log=json.loads(row["log"]))
    if include_rows:data.update(employee_rows=em,payroll_rows=payroll)
    return data
class Create(BaseModel):
    month:Literal["2026-10","2026-11","2026-12"]
class Import(BaseModel):
    data:str=Field("",max_length=2_000_000)
    generated:bool=False
    confirm:bool=False
class Transition(BaseModel):
    action:Literal["submit","approve_attendance","calculate","approve_payroll","lock"]
def install_lab(app,identity):
    def allowed(*roles):
        def check(user=Depends(identity)):
            if user[1] not in roles:fail("Lab role not permitted",403)
            return user
        return check
    hr=allowed("admin","hr");admin=allowed("admin");md=allowed("admin","md")
    @app.get("/v16/runs")
    def list_runs(user=Depends(hr)):
        with lab_db() as c:return [dict(r) for r in c.execute("SELECT id,month,state,created FROM runs ORDER BY created DESC LIMIT 30")]
    @app.post("/v16/runs")
    def create(p:Create,user=Depends(hr)):
        ident=uuid.uuid4().hex;stamp=now()
        with lab_db() as c:
            c.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?)",(ident,p.month,"Draft",stamp,"[]","[]",json.dumps([dict(at=stamp,actor=user[1],action="Created isolated lab run")])))
            return public(get(c,ident))
    @app.get("/v16/runs/{ident}")
    def detail(ident:str,user=Depends(hr)):
        with lab_db() as c:return public(get(c,ident))
    @app.get("/v16/template/{month}")
    def template(month:str,user=Depends(hr)):
        return workbook_response(generated(month),HEADERS,"Attendance","V16-fictional-attendance-"+month+".xlsx")
    @app.post("/v16/runs/{ident}/import")
    def upload(ident:str,p:Import,user=Depends(hr)):
        with lab_db() as c:
            c.execute("BEGIN IMMEDIATE");row=get(c,ident)
            if row["state"] not in ("Draft","Imported"):fail("Attendance is frozen after HR submission.",409)
            if p.generated==bool(p.data):fail("Choose generated records or one workbook.")
            batch=validate(row["month"],generated(row["month"]) if p.generated else parse_upload(p.data))
            summary=totals(employee_rows(row["month"],batch))
            if not p.confirm:return dict(valid=True,summary=summary,employees=len(fixture(row["month"])[0]),message="Validation only; no records saved.")
            log=json.loads(row["log"]);log.append(dict(at=now(),actor=user[1],action="Imported complete validated attendance batch"))
            c.execute("UPDATE runs SET state='Imported',attendance=?,log=? WHERE id=?",(json.dumps(batch),json.dumps(log),ident))
            return public(get(c,ident))
    @app.post("/v16/runs/{ident}/transition")
    def transition(ident:str,p:Transition,user=Depends(hr)):
        transitions={"submit":("Imported","HR Review"),"approve_attendance":("HR Review","Attendance Approved"),"calculate":("Attendance Approved","Payroll Draft"),"approve_payroll":("Payroll Draft","Payroll Approved"),"lock":("Payroll Approved","Lab Locked")}
        if p.action in ("approve_attendance","approve_payroll","lock") and user[1]!="admin":fail("Admin approval required",403)
        with lab_db() as c:
            c.execute("BEGIN IMMEDIATE");row=get(c,ident);before,after=transitions[p.action]
            if row["state"]!=before:fail("Invalid transition for current lab state.",409)
            payroll=row["payroll"]
            if p.action=="calculate":payroll=json.dumps(employee_rows(row["month"],json.loads(row["attendance"]),True))
            log=json.loads(row["log"]);log.append(dict(at=now(),actor=user[1],action=after))
            c.execute("UPDATE runs SET state=?,payroll=?,log=? WHERE id=?",(after,payroll,json.dumps(log),ident))
            return public(get(c,ident))
    @app.get("/v16/runs/{ident}/export")
    def export(ident:str,user=Depends(hr)):
        with lab_db() as c:
            row=get(c,ident);d=public(row)
            if not d["employee_rows"]:fail("Import attendance first.",409)
            data=d["payroll_rows"] if row["state"] in ("Payroll Approved","Lab Locked") else d["employee_rows"]
            return workbook_response(data,tuple(data[0]),"Fictional lab","V16-lab-"+row["month"]+"-"+row["state"].replace(" ","-")+".xlsx")
    @app.get("/v16/summary")
    def summary(month:str,site:str=ALL,user=Depends(md)):
        range_month(month)
        if site not in (ALL,*PLANTS,"Demo Office"):fail("Invalid site")
        with lab_db() as c:
            row=c.execute("SELECT * FROM runs WHERE month=? AND state IN ('Payroll Approved','Lab Locked') ORDER BY created DESC LIMIT 1",(month,)).fetchone()
            if row is None:return {"available":False}
            result=public(dict(row),site,False)
            result.pop("log",None);result.pop("id",None)
            return {"available":True,**result}
