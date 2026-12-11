"""Separate prospective salary and statutory master; never updates historical payroll."""
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from demo_v6 import db,rows
import json
class Structure(BaseModel):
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
    hr=permit("admin","hr")
    @app.get("/v1143/structure/{ident}")
    def get(ident:str,user=Depends(hr)):
        with db() as c:
            e=c.execute("SELECT salary FROM employee WHERE id=?",(ident,)).fetchone()
            if not e:raise HTTPException(404,"Employee not found")
            r=c.execute("SELECT payload FROM salary_structure_v1143 WHERE id=?",(ident,)).fetchone()
        return {"salary":e[0],"structure":json.loads(r[0]) if r else None}
    @app.put("/v1143/structure/{ident}")
    def save(ident:str,p:Structure,user=Depends(hr)):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            e=c.execute("SELECT salary FROM employee WHERE id=?",(ident,)).fetchone()
            if not e:raise HTTPException(404,"Employee not found")
            if sum(getattr(p,k) for k in ("basic","hra","conveyance","additional","other"))!=e[0]:raise HTTPException(422,"Prorated components must equal monthly salary master; fixed variable is separate")
            c.execute("INSERT OR REPLACE INTO salary_structure_v1143 VALUES(?,?)",(ident,p.model_dump_json()))
        return {"ok":True}
