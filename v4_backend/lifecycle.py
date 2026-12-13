"""Additive demo employment records. Events are informational, not payroll mutations."""
import base64, binascii, io
from fastapi.responses import Response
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
class Document(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    kind:Literal["Photo","Document"]
    data:str=Field(max_length=2800000)
    expiry:date|None=None
    category:Literal["General","Photograph","Aadhaar","PAN","Voter ID","Bank passbook","Cancelled cheque","Appointment letter","Education","PF / ESIC","Warning letter","Separation","Other"]="General"
class DailyAttendance(BaseModel):
    day:date
    time_in:str=Field("",pattern=r"^$|^([01][0-9]|2[0-3]):[0-5][0-9]$")
    time_out:str=Field("",pattern=r"^$|^([01][0-9]|2[0-3]):[0-5][0-9]$")
    scheduled_in:str=Field("",pattern=r"^$|^([01][0-9]|2[0-3]):[0-5][0-9]$")
    grace:int=Field(0,ge=0,le=120)
    status:Literal["Present","Absent","LWP","Leave","Weekly off","Holiday","HR Review","Half Day","OD"]
class BiometricUpload(BaseModel):
    data:str=Field(max_length=7000000)
    confirm:bool=False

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

    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS documents_v12(seq INTEGER PRIMARY KEY,id TEXT REFERENCES employee(id),name TEXT,kind TEXT,mime TEXT,data BLOB,expiry TEXT)")
    with db() as c:
        if "category" not in [r[1] for r in c.execute("PRAGMA table_info(documents_v12)")]:
            c.execute("ALTER TABLE documents_v12 ADD COLUMN category TEXT NOT NULL DEFAULT 'General'")
    @app.get("/v12/documents/{ident}")
    def documents(ident:str,user=Depends(hr)):
        with db() as c:return rows(c,"SELECT seq,name,kind,mime,expiry,category FROM documents_v12 WHERE id=? ORDER BY seq DESC",(ident,))
    @app.post("/v12/documents/{ident}")
    def upload(ident:str,p:Document,user=Depends(hr)):
        try:
            raw=base64.b64decode(p.data,validate=True)
            if not raw or len(raw)>2000000:raise ValueError()
            if p.kind=="Photo":
                from PIL import Image
                with Image.open(io.BytesIO(raw)) as im:
                    if im.format not in ("JPEG","PNG") or im.width*im.height>12000000:raise ValueError()
                    out=io.BytesIO();im.convert("RGB").save(out,format="JPEG",quality=85);raw=out.getvalue()
                mime="image/jpeg"
            else:
                if not raw.startswith(b"%PDF-"):raise ValueError()
                mime="application/pdf"
        except Exception:raise HTTPException(422,"Use JPEG/PNG photos or PDF documents up to 2 MB")
        with db() as c:
            if not c.execute("SELECT 1 FROM employee WHERE id=?",(ident,)).fetchone():raise HTTPException(404,"Employee not found")
            c.execute("INSERT INTO documents_v12(id,name,kind,mime,data,expiry,category) VALUES(?,?,?,?,?,?,?)",(ident,p.name,p.kind,mime,raw,str(p.expiry) if p.expiry else None,'Photograph' if p.kind=='Photo' else p.category))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Uploaded employee document "+ident))
        return {"ok":True}
    @app.get("/v12/documents/{ident}/{seq}")
    def download(ident:str,seq:int,user=Depends(hr)):
        with db() as c:
            r=c.execute("SELECT mime,data FROM documents_v12 WHERE id=? AND seq=?",(ident,seq)).fetchone()
            if not r:raise HTTPException(404,"Document not found")
        return Response(r[1],media_type=r[0],headers={"Content-Disposition":"attachment","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

    @app.get("/v12/warning-letter/{ident}/{seq}")
    def warning_letter(ident:str,seq:int,user=Depends(hr)):
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.pagesizes import A4
        from xml.sax.saxutils import escape
        with db() as c:
            e=c.execute("SELECT * FROM employee WHERE id=?",(ident,)).fetchone()
            w=c.execute("SELECT * FROM warnings_v1153 WHERE id=? AND seq=?",(ident,seq)).fetchone()
            if not e or not w:raise HTTPException(404,"Warning not found")
        styles=getSampleStyleSheet()
        story=[]
        def line(value,style="BodyText"):
            story.append(Paragraph(escape(str(value)).replace("\\n","<br/>"),styles[style]))
            story.append(Spacer(1,10))
        line("RELIABLE PACKAGING INDUSTRIES LIMITED","Title")
        line("HUMAN RESOURCES DEPARTMENT","Heading2")
        line("WARNING LETTER - DEMO","Heading1")
        line("Reference: WL-"+str(seq)+" | Date: "+w["issued"])
        line("Employee: "+e["name"]+" | Code: "+ident+" | Plant: "+e["site"])
        line("Subject: "+w["subject"],"Heading2")
        line("Dear "+e["name"]+",")
        line(w["detail"])
        line("You are advised to take corrective measures in accordance with applicable company policies and law.")
        line("For Reliable Packaging Industries Limited")
        line("Authorized HR signatory: __________________")
        line("Employee acknowledgement: __________________   Date: __________")
        line("Acknowledgement confirms receipt, not necessarily agreement.")
        b=io.BytesIO()
        SimpleDocTemplate(b,pagesize=A4).build(story)
        return Response(b.getvalue(),media_type="application/pdf",headers={"Content-Disposition":"attachment","Cache-Control":"no-store"})

    @app.get("/v12/dossier/{ident}")
    def dossier(ident:str,sections:str="profile,employment,attendance,payroll",user=Depends(hr)):
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from xml.sax.saxutils import escape
        selected=set(sections.split(","))
        queries={"employment":"SELECT kind,effective,department,designation,site,old_salary,new_salary,note FROM lifecycle_v1152 WHERE id=? ORDER BY effective DESC","attendance":"SELECT month,paid_days,ot_days FROM attendance WHERE id=? ORDER BY month DESC","payroll":"SELECT month,gross,deductions,net FROM payroll_v7 WHERE id=? ORDER BY month DESC","warnings":"SELECT issued,subject,detail FROM warnings_v1153 WHERE id=? ORDER BY issued DESC","documents":"SELECT name,kind,expiry,category FROM documents_v12 WHERE id=? ORDER BY seq DESC"}
        if not selected or selected-({"profile"}|set(queries)):raise HTTPException(422,"Invalid report sections")
        with db() as c:
            e=c.execute("SELECT * FROM employee WHERE id=?",(ident,)).fetchone()
            if not e:raise HTTPException(404,"Employee not found")
            data={k:rows(c,q,(ident,)) for k,q in queries.items() if k in selected}
            if "profile" in selected:data={"profile":[dict(e)],**data}
            c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Exported employee dossier "+ident))
        styles=getSampleStyleSheet()
        story=[Paragraph("RELIABLE PACKAGING INDUSTRIES LIMITED",styles["Title"]),Paragraph("Confidential HR dossier - fictional demo",styles["Heading2"]),Paragraph(escape(ident+" | "+e["name"]),styles["BodyText"])]
        for k,records in data.items():
            story.append(Paragraph(k.title(),styles["Heading2"]))
            if not records:story.append(Paragraph("No saved records",styles["BodyText"]))
            for record in records:
                for field,value in record.items():
                    story.append(Paragraph(escape(field.replace("_"," ").title()+": "+str(value if value is not None else "")),styles["BodyText"]))
                story.append(Spacer(1,8))
        b=io.BytesIO();SimpleDocTemplate(b).build(story)
        return Response(b.getvalue(),media_type="application/pdf",headers={"Content-Disposition":"attachment","Cache-Control":"no-store"})

    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS daily_attendance_v13(id TEXT REFERENCES employee(id),day TEXT,time_in TEXT,time_out TEXT,scheduled_in TEXT,grace INTEGER,status TEXT,PRIMARY KEY(id,day))")
    @app.get("/v13/attendance/{ident}")
    def daily_history(ident:str,month:str,user=Depends(hr)):
        from demo_v6 import days
        days(month)
        with db() as c:return rows(c,"SELECT * FROM daily_attendance_v13 WHERE id=? AND substr(day,1,7)=? ORDER BY day",(ident,month))
    @app.post("/v13/attendance/{ident}")
    def daily_save(ident:str,p:DailyAttendance,user=Depends(hr)):
        with db() as c:
            if not c.execute("SELECT 1 FROM employee WHERE id=?",(ident,)).fetchone():raise HTTPException(404,"Employee not found")
            c.execute("INSERT INTO daily_attendance_v13(id,day,time_in,time_out,scheduled_in,grace,status) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id,day) DO UPDATE SET time_in=excluded.time_in,time_out=excluded.time_out,scheduled_in=excluded.scheduled_in,grace=excluded.grace,status=excluded.status",(ident,str(p.day),p.time_in,p.time_out,p.scheduled_in,p.grace,p.status))
            c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Saved daily attendance "+ident+" "+str(p.day)))
        return {"ok":True}

    with db() as c:
        for col,typ in [("source_hours","REAL"),("remark","TEXT"),("raw_status","TEXT")]:
            if col not in [r[1] for r in c.execute("PRAGMA table_info(daily_attendance_v13)")]:
                c.execute("ALTER TABLE daily_attendance_v13 ADD COLUMN "+col+" "+typ)
    @app.post("/v131/import")
    def import_biometric(p:BiometricUpload,user=Depends(hr)):
        from openpyxl import load_workbook
        from datetime import time,timedelta
        import zipfile
        try:
            raw=base64.b64decode(p.data,validate=True)
            if len(raw)>5000000:raise ValueError("File too large")
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist())>50000000:raise ValueError("Workbook too large")
            w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
            batch=[];seen=set()
            try:
                it=w.active.values
                header=[str(x or "").strip().lower() for x in next(it)]
                keys=["employee code","date in","time in","time out","working hours","status","remark"]
                idx=[header.index(k) for k in keys]
                for n,row in enumerate(it,2):
                    if n>30000:raise ValueError("Too many rows")
                    code,day,ti,to,hrs,status,remark=[row[i] for i in idx]
                    if code is None and day is None:continue
                    if isinstance(day,datetime):day=day.date()
                    if not isinstance(day,date):raise ValueError("Invalid date at row "+str(n))
                    code=str(code).strip()
                    key=(code,str(day))
                    if key in seen:raise ValueError("Duplicate employee/date at row "+str(n))
                    seen.add(key)
                    raw_status=str(status or "").strip().upper()
                    mapped={"PP":"Present","AA":"Absent","WO":"Weekly off","EL":"Leave"}.get(raw_status,"HR Review")
                    def punch(t):
                        if t is None:return ""
                        if not isinstance(t,time):raise ValueError("Invalid punch at row "+str(n))
                        return t.strftime("%H:%M")
                    ti,to=punch(ti),punch(to)
                    if mapped in ("Absent","Weekly off","Leave"):
                        if ti=="00:00":ti=""
                        if to=="00:00":to=""
                    elif not ti or not to or ti=="00:00" or to=="00:00":mapped="HR Review"
                    h=(hrs.hour*3600+hrs.minute*60+hrs.second)/3600 if isinstance(hrs,time) else hrs.total_seconds()/3600 if isinstance(hrs,timedelta) else None
                    batch.append((code,str(day),ti,to,mapped,h,str(remark or ""),raw_status))
            finally:w.close()
        except Exception as exc:raise HTTPException(422,"Invalid biometric workbook: "+str(exc))
        with db() as c:
            ids={r[0] for r in c.execute("SELECT id FROM employee")}
            matched=[r for r in batch if r[0] in ids]
            unmatched=sorted({r[0] for r in batch if r[0] not in ids})
            if p.confirm:
                c.executemany("INSERT INTO daily_attendance_v13(id,day,time_in,time_out,scheduled_in,grace,status,source_hours,remark,raw_status) VALUES(?,?,?,?,'',0,?,?,?,?) ON CONFLICT(id,day) DO NOTHING",matched)
                c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Imported biometric workbook"))
            return {"records":len(batch),"matched":len(matched),"unmatched_codes":unmatched,"confirmed":p.confirm}

    @app.post("/v132/master-preview")
    def master_preview(p:BiometricUpload,user=Depends(hr)):
        from openpyxl import load_workbook
        import zipfile
        if p.confirm and user[1]!="admin":raise HTTPException(403,"Admin required")
        try:
            raw=base64.b64decode(p.data,validate=True)
            if len(raw)>5000000:raise ValueError("File too large")
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist())>50000000:raise ValueError("Workbook too large")
            w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
            try:
                it=w.active.values
                header=[str(x or "").strip().lower() for x in next(it)]
                idx=[header.index(k) for k in ("employee id","employee name","division","department","designation","shift","employment status","joining date","last working date")]
                seen=set();statuses={};divisions={};staged=[]
                for n,row in enumerate(it,2):
                    if n>30000:raise ValueError("Too many rows")
                    if not any(x is not None for x in row):continue
                    v=[row[i] for i in idx];ident=str(v[0] or "").strip()
                    if not ident or not v[1] or ident in seen:raise ValueError("Missing or duplicate identity at row "+str(n))
                    seen.add(ident)
                    staged.append((ident,*[str(x or "").strip() for x in v[1:]]))
                    status=str(v[6] or "").strip();division=str(v[2] or "").strip()
                    statuses[status]=statuses.get(status,0)+1;divisions[division]=divisions.get(division,0)+1
            finally:w.close()
        except Exception as e:raise HTTPException(422,str(e))
        if p.confirm:
            if any(not x[0].startswith("DEMO-") for x in staged):raise HTTPException(409,"Only anonymized DEMO employee IDs permitted until production security is ready")
            with db() as c:
                c.execute("BEGIN IMMEDIATE")
                existing={r[0] for r in c.execute("SELECT id FROM employee")}
                if existing & seen:raise HTTPException(409,"Existing employee IDs overlap; no records saved")
                for ident,name,division,department,designation,shift,status,joining,last in staged:
                    c.execute("INSERT INTO employee(id,name,site,salary,active) VALUES(?,?,?,?,0)",(ident,name,division,0))
                    c.execute("INSERT INTO lifecycle_v1152(id,kind,effective,department,designation,site,note,created) VALUES(?,?,?,?,?,?,?,?)",(ident,"Profile update",date.today().isoformat(),department,designation,division,"Imported status: "+status+"; shift: "+shift+"; joining: "+joining+"; last working: "+last,datetime.now(timezone.utc).isoformat()))
                c.execute("INSERT INTO audit VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),user[1],"Imported anonymized employee master"))
        return {"employees":len(seen),"statuses":statuses,"divisions":divisions,"payroll_ready":0,"saved":p.confirm}
