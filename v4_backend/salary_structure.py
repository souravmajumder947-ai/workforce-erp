"""Separate prospective salary and statutory master; never updates historical payroll."""
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from demo_v6 import db,rows
import json
from demo_v6 import days
from decimal import Decimal
KEYS=('basic','hra','conveyance','additional','other')
def component_snapshot(structure,earned,paid,n):
    rates={k:structure[k] for k in KEYS}
    cents=int(Decimal(str(earned))*100)
    raw={k:Decimal(v)*Decimal(str(paid))*100/n for k,v in rates.items()}
    parts={k:int(v) for k,v in raw.items()}
    remaining=cents-sum(parts.values())
    for k in sorted(KEYS,key=lambda k:raw[k]-parts[k],reverse=True)[:remaining]:parts[k]+=1
    if sum(parts.values())!=cents:raise ValueError('Component rounding mismatch')
    return {'rates':rates,'earned':{k:v/100 for k,v in parts.items()},'fixed_variable':structure['fixed_variable'],'identity':{k:structure.get(k,'') for k in ('father','department','designation','joining','esic','uan','pan','payment','account','ifsc')}}
def effective(c,ident,month):
    r=c.execute('SELECT payload FROM salary_structure_history WHERE id=? AND effective_month<=? ORDER BY effective_month DESC LIMIT 1',(ident,month)).fetchone()
    return json.loads(r[0]) if r else None

class Structure(BaseModel):
    effective_month:str='2026-12'
    basic:int=Field(0,ge=0,le=10000000)
    hra:int=Field(0,ge=0,le=10000000)
    conveyance:int=Field(0,ge=0,le=10000000)
    additional:int=Field(0,ge=0,le=10000000)
    other:int=Field(0,ge=0,le=10000000)
    fixed_variable:int=Field(0,ge=0,le=10000000)
    father:str=Field("",max_length=120)
    department:str=Field("",max_length=120)
    designation:str=Field("",max_length=120)
    joining:str=Field("",max_length=20)
    esic:str=Field("",max_length=40)
    uan:str=Field("",max_length=40)
    pan:str=Field("",max_length=20)
    payment:str=Field("",max_length=40)
    account:str=Field("",max_length=40)
    ifsc:str=Field("",max_length=20)
def install_structure(app,permit):
    with db() as c:c.execute("CREATE TABLE IF NOT EXISTS salary_structure_v1143(id TEXT PRIMARY KEY REFERENCES employee(id), payload TEXT NOT NULL)")
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS salary_structure_history(id TEXT,effective_month TEXT,payload TEXT NOT NULL,PRIMARY KEY(id,effective_month))")
        c.execute("CREATE TABLE IF NOT EXISTS payroll_components_v1144(month TEXT,id TEXT,payload TEXT NOT NULL,PRIMARY KEY(month,id))")
        c.execute("INSERT OR IGNORE INTO salary_structure_history SELECT id,'2026-12',payload FROM salary_structure_v1143")
    hr=permit("admin","hr")
    @app.get("/v1143/structure/{ident}")
    def get(ident:str,month:str='2026-12',user=Depends(hr)):
        days(month)
        with db() as c:
            e=c.execute("SELECT salary FROM employee WHERE id=?",(ident,)).fetchone()
            if not e:raise HTTPException(404,"Employee not found")
            r=effective(c,ident,month)
        return {"salary":e[0],"structure":dict(r,effective_month=month) if r else None}
    @app.put("/v1143/structure/{ident}")
    def save(ident:str,p:Structure,user=Depends(hr)):
        days(p.effective_month)
        if p.effective_month<'2026-12':raise HTTPException(422,'Effective month must be December 2026 or later')
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            e=c.execute("SELECT salary FROM employee WHERE id=?",(ident,)).fetchone()
            if not e:raise HTTPException(404,"Employee not found")
            if sum(getattr(p,k) for k in ("basic","hra","conveyance","additional","other"))!=e[0]:raise HTTPException(422,"Prorated components must equal monthly salary master; fixed variable is separate")
            if c.execute("SELECT 1 FROM payroll_control WHERE month>=? AND status<>'Draft'",(p.effective_month,)).fetchone():raise HTTPException(409,"Effective month overlaps protected payroll")
            if c.execute("SELECT 1 FROM payroll_v7 WHERE month>=? AND id=?",(p.effective_month,ident)).fetchone():raise HTTPException(409,"Existing payroll overlaps effective month")
            c.execute("INSERT OR REPLACE INTO salary_structure_history VALUES(?,?,?)",(ident,p.effective_month,p.model_dump_json()))
        return {"ok":True}
