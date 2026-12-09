"""Isolated local demo storage; never reads production configuration."""
import sqlite3, io, base64, binascii
from pathlib import Path
from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from calendar import monthrange
from fastapi import HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from openpyxl import Workbook, load_workbook
DB=Path(__file__).resolve().parent/"demo_data"/"v6.sqlite3"
@contextmanager
def db():
    DB.parent.mkdir(exist_ok=True)
    c=sqlite3.connect(DB,timeout=15)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        with c: yield c
    finally: c.close()
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS employee(id TEXT PRIMARY KEY,name TEXT NOT NULL,site TEXT NOT NULL,salary INTEGER NOT NULL,active INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS attendance(id TEXT REFERENCES employee(id),month TEXT,paid_days REAL,ot_days REAL,PRIMARY KEY(id,month));
        CREATE TABLE IF NOT EXISTS production(day TEXT,site TEXT,machine TEXT,tons REAL,people INTEGER,PRIMARY KEY(day,site,machine));
        CREATE TABLE IF NOT EXISTS audit(time TEXT,user TEXT,action TEXT);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);
        """)
        if not c.execute("SELECT 1 FROM meta WHERE key='seed'").fetchone():
            c.executemany("INSERT INTO employee VALUES(?,?,?,?,?)",[("DEMO-001","Demo Employee A","Demo Plant A",30000,1),("DEMO-002","Demo Employee B","Demo Plant B",35000,1)])
            c.executemany("INSERT INTO attendance VALUES(?,?,?,?)",[("DEMO-001","2026-11",26,1),("DEMO-002","2026-11",25,0)])
            c.executemany("INSERT INTO production VALUES(?,?,?,?,?)",[("2026-11-10","Demo Plant A","Corrugator A",78,15),("2026-11-10","Demo Plant B","Corrugator B",52,12)])
            c.execute("INSERT INTO meta VALUES('seed')")
def audit(user,action):
    with db() as c:c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user,action))
def rows(c,sql,args=()):
    return [dict(r) for r in c.execute(sql,args)]
class Employee(BaseModel):
    id:str=Field(pattern=r"^DEMO-[0-9]{3,8}$")
    name:str=Field(pattern=r"^Demo .{1,70}$")
    site:str
    salary:int=Field(ge=0,le=1000000)
    active:bool=True
class Production(BaseModel):
    day:date
    site:str
    machine:str=Field(min_length=1,max_length=60)
    tons:float=Field(ge=0,le=10000,allow_inf_nan=False)
    people:int=Field(ge=0,le=10000)
class Upload(BaseModel):
    data:str=Field(max_length=2800000)
class Pay(BaseModel):
    salary:int=Field(ge=0,le=1000000)
    month:str
    paid_days:float=Field(ge=0,le=31,allow_inf_nan=False)
    ot_days:float=Field(ge=0,le=31,allow_inf_nan=False)
    fixed:int=Field(ge=0,le=1000000)
    pf:int=Field(ge=0,le=1000000)
    esic:int=Field(ge=0,le=1000000)
    other:int=Field(ge=0,le=1000000)
SITES=("Demo Plant A","Demo Plant B","Demo Office")
def days(month):
    try:
        d=date.fromisoformat(month+"-01")
        return monthrange(d.year,d.month)[1]
    except ValueError:raise HTTPException(422,"Invalid month")
def calculate(p):
    n=days(p.month)
    if p.paid_days>n or p.ot_days>n:raise HTTPException(422,"Days exceed calendar month")
    rate=Decimal(p.salary)/n
    money=lambda x: float(x.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))
    earned=money(rate*Decimal(str(p.paid_days)))
    ot=money(rate*Decimal(str(p.ot_days)))
    gross=money(Decimal(str(earned))+Decimal(str(ot))+p.fixed)
    return {"earned":earned,"ot":ot,"fixed":p.fixed,"gross":gross,"deductions":p.pf+p.esic+p.other,"net":money(Decimal(str(gross))-p.pf-p.esic-p.other)}
def install(app,permit):
    init()
    hr=permit("admin","hr"); md=permit("admin","md"); admin=permit("admin")
    @app.get("/v6/employees")
    def employees(user=Depends(hr)):
        with db() as c:return rows(c,"SELECT * FROM employee ORDER BY id")
    @app.post("/v6/employees")
    def save_employee(p:Employee,user=Depends(hr)):
        if p.site not in SITES:raise HTTPException(422,"Invalid demo site")
        with db() as c:c.execute("INSERT INTO employee VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,site=excluded.site,salary=excluded.salary,active=excluded.active",(p.id,p.name,p.site,p.salary,int(p.active)))
        audit(user[1],"Saved demo employee "+p.id)
        return {"ok":True}
    @app.get("/v6/attendance")
    def attendance(user=Depends(hr)):
        with db() as c:return rows(c,"SELECT * FROM attendance ORDER BY month,id")
    @app.post("/v6/attendance")
    def upload(p:Upload,user=Depends(hr)):
        try:
            raw=base64.b64decode(p.data,validate=True)
            import zipfile
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist())>20000000:raise ValueError("Workbook too large")
            w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
            try:
                it=w.active.values
                if tuple(next(it))!=("id","month","paid_days","ot_days"):raise ValueError("Wrong headers")
                batch=[]
                for i,r in enumerate(it):
                    if i>=5000:raise ValueError("Too many rows")
                    if all(v is None for v in r):continue
                    ident,month,paid,ot=r
                    n=days(str(month))
                    paid,ot=float(paid),float(ot)
                    if not (0<=paid<=n and 0<=ot<=n):raise ValueError("Invalid days")
                    batch.append((ident,str(month),paid,ot))
                if not batch:raise ValueError("Empty workbook")
            finally:w.close()
            with db() as c:
                for r in batch:
                    if not c.execute("SELECT 1 FROM employee WHERE id=? AND active=1",(r[0],)).fetchone():raise ValueError("Unknown or inactive demo employee")
                c.executemany("INSERT INTO attendance VALUES(?,?,?,?) ON CONFLICT(id,month) DO UPDATE SET paid_days=excluded.paid_days,ot_days=excluded.ot_days",batch)
        except HTTPException:raise
        except Exception:raise HTTPException(422,"Invalid demo workbook; check headers, IDs and days")
        audit(user[1],"Imported demo attendance")
        return {"count":len(batch)}
    @app.post("/v6/payroll")
    def payroll(p:Pay,user=Depends(hr)):
        return calculate(p)
    @app.get("/v6/production")
    def production(user=Depends(md)):
        with db() as c:return rows(c,"SELECT * FROM production ORDER BY day,site,machine")
    @app.post("/v6/production")
    def save_production(p:Production,user=Depends(admin)):
        if p.site not in SITES:raise HTTPException(422,"Invalid demo site")
        with db() as c:c.execute("INSERT INTO production VALUES(?,?,?,?,?) ON CONFLICT(day,site,machine) DO UPDATE SET tons=excluded.tons,people=excluded.people",(str(p.day),p.site,p.machine,p.tons,p.people))
        audit(user[1],"Saved demo production")
        return {"ok":True}
    @app.get("/v6/md")
    def dashboard(start:date,end:date,site:str="All Demo Plants",user=Depends(md)):
        if start>end or site not in (*SITES,"All Demo Plants"):raise HTTPException(422,"Invalid filters")
        with db() as c:
            p=rows(c,"SELECT * FROM production WHERE day BETWEEN ? AND ? AND (?='All Demo Plants' OR site=?) ORDER BY day",(str(start),str(end),site,site))
            count=c.execute("SELECT COUNT(*) FROM employee WHERE active=1 AND (?='All Demo Plants' OR site=?)",(site,site)).fetchone()[0]
        return {"tons":round(sum(r["tons"] for r in p),2),"employees":count,"rows":p}
    @app.get("/v6/export/{kind}")
    def export(kind:str,user=Depends(permit("admin","hr","md"))):
        allowed={"admin":["employee","attendance","production","template"],"hr":["employee","attendance","template"],"md":["production"]}
        if kind not in allowed[user[1]]:raise HTTPException(403,"Role not permitted")
        w=Workbook(); sheet=w.active
        if kind=="template":sheet.append(["id","month","paid_days","ot_days"]);sheet.append(["DEMO-001","2026-11",26,1])
        else:
            with db() as c:
                cur=c.execute("SELECT * FROM "+kind)
                sheet.append([x[0] for x in cur.description])
                for r in cur:
                    sheet.append(list(r))
                    for cell in sheet[sheet.max_row]:
                        if isinstance(cell.value,str):cell.data_type="s"
        buf=io.BytesIO();w.save(buf);buf.seek(0)
        return StreamingResponse(buf,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":f'attachment; filename="demo-{kind}.xlsx"'})
