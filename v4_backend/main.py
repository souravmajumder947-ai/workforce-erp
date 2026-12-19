"""Local-only fictional ERP API. No database connections."""
import os, secrets, time, hmac, hashlib
from demo_v6 import install, audit, db, rows
from demo_v7 import install_v7
from demo_v8 import install_v8
from demo_v9 import install_v9
from datetime import datetime, timezone
from threading import RLock
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app=FastAPI(title="ERP V9 fictional API")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5174","http://localhost:5173","http://127.0.0.1:5174","http://127.0.0.1:5173"],allow_methods=["GET","POST","PUT"],allow_headers=["Authorization","Content-Type"])
roles={"admin":"Admin","hr":"HR","md":"Management"}
passwords={}
for user in roles:
    password=os.environ.get("ERP_DEMO_"+user.upper()+"_PASSWORD","")
    if len(password)>=12:
        salt=secrets.token_bytes(16)
        passwords[user]=(salt,hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1))
sessions={}
lock=RLock()

def log(user, action):
    audit(user,action)
attempts={}
bearer=HTTPBearer(auto_error=False)
class Login(BaseModel):
    username:str=Field(max_length=32)
    password:str=Field(max_length=256)
@app.post("/login")
def login(body:Login,request:Request):
    key=request.client.host if request.client else "local"
    now=time.monotonic()
    recent=[t for t in attempts.get(key,[]) if now-t<60]
    if len(recent)>=8: raise HTTPException(429,"Try again in one minute")
    attempts[key]=recent+[now]
    record=passwords.get(body.username)
    if not record or not hmac.compare_digest(record[1],hashlib.scrypt(body.password.encode(),salt=record[0],n=16384,r=8,p=1)):
        raise HTTPException(401,"Invalid demo credentials")
    token=secrets.token_urlsafe(32)
    for k,v in list(sessions.items()):
        if v[1]<=now: sessions.pop(k,None)
    sessions[token]=(body.username,now+1800)
    log(body.username,"Login")
    return {"token":token,"role":roles[body.username],"expires_in":1800}
def identity(auth:HTTPAuthorizationCredentials|None=Depends(bearer)):
    token=auth.credentials if auth else ""
    session=sessions.get(token)
    if not session or session[1]<=time.monotonic(): raise HTTPException(401,"Sign in required")
    return token,session[0]
def permit(*allowed):
    def check(request:Request, identity_value=Depends(identity)):
        if identity_value[1] not in allowed: raise HTTPException(403,"Role not permitted")
        log(identity_value[1],request.method+" "+request.url.path)
        return identity_value
    return check
@app.post("/logout")
def logout(user=Depends(identity)):
    sessions.pop(user[0],None)
    log(user[1],"Logout")
    return {"ok":True}
@app.get("/health")
def health(): return {"mode":"fictional","database":"local SQLite only","production_database":False}
@app.get("/employees")
def employees(user=Depends(permit("admin","hr"))):
    return [{"id":"DEMO-001","name":"Demo Employee A","designation":"Operator","joining":"2024-04-01","salary":30000,"paid_days":26,"ot_hours":8,"warnings":0,"attendance":96},{"id":"DEMO-002","name":"Demo Employee B","designation":"Supervisor","joining":"2023-06-01","salary":35000,"paid_days":25,"ot_hours":4,"warnings":1,"attendance":92}]
@app.get("/payroll")
def payroll(user=Depends(permit("admin","hr"))):
    return [{"id":"DEMO-001","approved_days":26,"basic":20000,"allowance":8000,"fixed_variable":2000,"ot":1000,"pf":1800,"esic":0,"other":200,"net":29000}]
@app.get("/md")
def md(user=Depends(permit("admin","md"))):
    return {"production":2480,"previous_production":2300,"workforce":240,"cost_per_ton":1380,"target":2700,"machines":[{"name":"Corrugator A","output":1100,"people":100},{"name":"Corrugator B","output":880,"people":85},{"name":"Printing","output":500,"people":55}]}

@app.get("/me")
def me(user=Depends(identity)):
    return {"role":roles[user[1]],"username":user[1]}
@app.get("/activity")
def audit_activity(user=Depends(permit("admin"))):
    with db() as c:return rows(c,'SELECT * FROM audit ORDER BY rowid DESC LIMIT 500')

install(app,permit)

install_v7(app,permit)

install_v8(app,permit)

install_v9(app,permit)

from demo_v11 import install_v11
install_v11(app,permit)

from salary_structure import install_structure
install_structure(app,permit)

from lifecycle import install_lifecycle
install_lifecycle(app,permit)

from employee_intelligence import install_employee_intelligence
install_employee_intelligence(app,permit)

from attendance_lab import install_lab
install_lab(app,identity)

from payroll_lab import install_payroll_lab
install_payroll_lab(app,identity)

from appearance import install_appearance
install_appearance(app,permit)

# Serve the compiled frontend on the same origin in cloud staging.
from pathlib import Path
from fastapi.staticfiles import StaticFiles
frontend_dist=Path(__file__).resolve().parent.parent/"frontend"/"dist"
if (frontend_dist/"index.html").is_file():
    app.mount("/",StaticFiles(directory=str(frontend_dist),html=True),name="frontend")

