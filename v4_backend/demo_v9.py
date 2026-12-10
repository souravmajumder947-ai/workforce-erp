"""V9 local fictional operations. Additive tables only."""
from datetime import date,datetime,timezone
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from demo_v6 import db,rows,SITES
from demo_v7 import workbook
from decimal import Decimal,ROUND_HALF_UP

SCHEMAS={
 "contractors":("contractor","job","quantity","rate"),
 "reels":("reel","movement","quantity","reference"),
 "dispatch":("item","movement","quantity","reference"),
 "audit":("department","finding","score","status"),
 "machines":("machine","department","target","standard_people"),
 "profiles":("employee_id","designation","joining","department"),
}
class Entry(BaseModel):
    day:date
    site:str
    values:dict[str,str|float|int]
def install_v9(app,permit):
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS operations_v9(id INTEGER PRIMARY KEY,kind TEXT,day TEXT,site TEXT,a TEXT,b TEXT,n REAL,m TEXT)")
    admin=permit("admin")
    @app.get("/v9/operations/{kind}")
    def get(kind:str,user=Depends(admin)):
        if kind not in SCHEMAS:raise HTTPException(404,"Unknown module")
        with db() as c:return records(c,kind)
    @app.post("/v9/operations/{kind}")
    def save(kind:str,p:Entry,user=Depends(admin)):
        if kind not in SCHEMAS or p.site not in SITES:raise HTTPException(422,"Invalid module or site")
        keys=SCHEMAS[kind]
        if set(p.values)!=set(keys):raise HTTPException(422,"Invalid fields")
        a,b,n,m=[p.values[k] for k in keys]
        a,b,m=str(a).strip(),str(b).strip(),str(m).strip()
        if not all(0<len(x)<=160 for x in (a,b,m)):raise HTTPException(422,"Invalid text")
        try:
            if kind=="profiles":date.fromisoformat(str(n)); n=str(n)
            else:
                n=float(n)
                if not 0<=n<=10000000:raise ValueError()
            if kind in ("reels","dispatch") and (b not in ("Receipt","Issue","Return") or n<=0):raise ValueError()
            if kind=="contractors" and not 0<=float(m)<=1000000:raise ValueError()
            if kind=="audit" and (n>100 or m not in ("Open","Closed")):raise ValueError()
            if kind=="machines" and (not 0<=int(m)<=10000):raise ValueError()
        except (ValueError,TypeError,OverflowError):raise HTTPException(422,"Invalid numeric value, date or movement")
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            if kind=="profiles" and not c.execute("SELECT 1 FROM employee WHERE id=?",(a,)).fetchone():raise HTTPException(422,"Unknown demo employee")
            if kind in ("reels","dispatch") and b=="Issue":
                balance=c.execute("SELECT COALESCE(SUM(CASE WHEN b='Issue' THEN -n ELSE n END),0) FROM operations_v9 WHERE kind=? AND site=? AND a=?",(kind,p.site,a)).fetchone()[0]
                if n>balance:raise HTTPException(409,"Insufficient stock")
            c.execute("INSERT INTO operations_v9(kind,day,site,a,b,n,m) VALUES(?,?,?,?,?,?,?)",(kind,str(p.day),p.site,a,b,n,m))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Saved V9 "+kind))
            return records(c,kind)
    @app.get("/v9/export/{kind}")
    def export(kind:str,user=Depends(admin)):
        if kind not in SCHEMAS:raise HTTPException(404,"Unknown module")
        with db() as c:return workbook(records(c,kind),"V9 "+kind+" - all saved records")
    @app.get("/v9/activity")
    def activity(q:str="",user=Depends(admin)):
        with db() as c:return rows(c,"SELECT * FROM audit WHERE action LIKE ? OR user LIKE ? ORDER BY rowid DESC LIMIT 500",("%"+q[:100]+"%","%"+q[:100]+"%"))
def records(c,kind):
    keys=SCHEMAS[kind];out=[]
    for r in rows(c,"SELECT * FROM operations_v9 WHERE kind=? ORDER BY id DESC",(kind,)):
        item={"id":r["id"],"day":r["day"],"site":r["site"],**dict(zip(keys,[r["a"],r["b"],r["n"],r["m"]]))}
        if kind=="contractors":item["amount"]=float((Decimal(str(r["n"]))*Decimal(r["m"])).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))
        out.append(item)
    return out
