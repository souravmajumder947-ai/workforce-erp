"""Additive demo employment records. Events are informational, not payroll mutations."""
from datetime import date,datetime,timezone
from typing import Literal
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from demo_v6 import db,rows
class Event(BaseModel):
    kind:Literal["Joining","Promotion","Transfer","Increment","Separation","Profile update"]
    effective:date
    department:str=Field("",max_length=100)
    designation:str=Field("",max_length=100)
    site:str=Field("",max_length=100)
    old_salary:int|None=Field(None,ge=0,le=1000000)
    new_salary:int|None=Field(None,ge=0,le=1000000)
    note:str=Field("",max_length=500)
class Warning(BaseModel):
    issued:date
    subject:str=Field(min_length=1,max_length=150)
    detail:str=Field(min_length=1,max_length=4000)
def install_lifecycle(app,permit):
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS lifecycle_v1152(seq INTEGER PRIMARY KEY,id TEXT REFERENCES employee(id),kind TEXT,effective TEXT,department TEXT,designation TEXT,site TEXT,old_salary INTEGER,new_salary INTEGER,note TEXT,created TEXT)")
    hr=permit("admin","hr")
    @app.get("/v1152/history/{ident}")
    def history(ident:str,user=Depends(hr)):
        with db() as c:
            if not c.execute("SELECT 1 FROM employee WHERE id=?",(ident,)).fetchone():raise HTTPException(404,"Employee not found")
            return rows(c,"SELECT * FROM lifecycle_v1152 WHERE id=? ORDER BY effective DESC,seq DESC",(ident,))
    @app.post("/v1152/history/{ident}")
    def add(ident:str,p:Event,user=Depends(hr)):
        if p.kind=="Increment" and (p.old_salary is None or p.new_salary is None or p.old_salary<=0 or p.new_salary<=p.old_salary):raise HTTPException(422,"Enter valid previous and increased salary")
        with db() as c:
            if not c.execute("SELECT 1 FROM employee WHERE id=?",(ident,)).fetchone():raise HTTPException(404,"Employee not found")
            now=datetime.now(timezone.utc).isoformat()
            c.execute("INSERT INTO lifecycle_v1152(id,kind,effective,department,designation,site,old_salary,new_salary,note,created) VALUES(?,?,?,?,?,?,?,?,?,?)",(ident,p.kind,str(p.effective),p.department,p.designation,p.site,p.old_salary,p.new_salary,p.note,now))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(now,user[1],"Recorded employment event "+ident+" "+p.kind))
        return {"ok":True}

    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS warnings_v1153(seq INTEGER PRIMARY KEY,id TEXT REFERENCES employee(id),issued TEXT,subject TEXT,detail TEXT,created TEXT)")
    @app.get("/v1153/warnings/{ident}")
    def warnings(ident:str,user=Depends(hr)):
        with db() as c:return rows(c,"SELECT * FROM warnings_v1153 WHERE id=? ORDER BY issued DESC,seq DESC",(ident,))
    @app.post("/v1153/warnings/{ident}")
    def warning(ident:str,p:Warning,user=Depends(hr)):
        with db() as c:
            if not c.execute("SELECT 1 FROM employee WHERE id=?",(ident,)).fetchone():raise HTTPException(404,"Employee not found")
            now=datetime.now(timezone.utc).isoformat()
            c.execute("INSERT INTO warnings_v1153(id,issued,subject,detail,created) VALUES(?,?,?,?,?)",(ident,str(p.issued),p.subject,p.detail,now))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(now,user[1],"Recorded warning "+ident))
        return {"ok":True}
