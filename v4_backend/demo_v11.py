"""V11 aggregate-only local demo intelligence; no schema or payroll mutations."""
from datetime import date
from calendar import monthrange
from fastapi import Depends, HTTPException
from demo_v6 import db, rows, SITES
from demo_v8 import state
from demo_v7 import workbook

def snapshot(start,end,site):
    if start>end or site not in (*SITES,"All Demo Plants"):
        raise HTTPException(422,"Invalid filters")
    a,b=str(start),str(end)
    month=a[:7]
    full=start.day==1 and start.year==end.year and start.month==end.month and end.day==monthrange(end.year,end.month)[1]
    with db() as c:
        c.execute("BEGIN")
        prod=rows(c,"SELECT * FROM production WHERE day BETWEEN ? AND ? AND (?='All Demo Plants' OR site=?) ORDER BY day,site,machine",(a,b,site,site))
        head=c.execute("SELECT COUNT(*) FROM employee WHERE active=1 AND (?='All Demo Plants' OR site=?)",(site,site)).fetchone()[0]
        machines=[]
        for p in prod:
            target=c.execute("SELECT n,m FROM operations_v9 WHERE kind='machines' AND site=? AND a=? AND day<=? ORDER BY day DESC,id DESC LIMIT 1",(p["site"],p["machine"],p["day"])).fetchone()
            machines.append(dict(p,target=target[0] if target else None,standard_people=int(target[1]) if target else None))
        status=state(c,month) if full else "Full calendar month required"
        pay=c.execute("SELECT COUNT(*),SUM(gross),SUM(ot),SUM(earned),SUM(fixed),SUM(deductions),SUM(net) FROM payroll_v7 WHERE month=? AND (?='All Demo Plants' OR site=?)",(month,site,site)).fetchone() if full else None
        attendance=c.execute("SELECT COUNT(*),SUM(a.paid_days),SUM(a.ot_days) FROM attendance a JOIN employee e ON e.id=a.id WHERE a.month=? AND (?='All Demo Plants' OR e.site=?)",(month,site,site)).fetchone() if full else None
    tons=round(sum(p["tons"] for p in prod),2)
    people=sum(p["people"] for p in prod)
    gross=round(pay[1],2) if pay and pay[0] and status in ("Approved","Locked") else None
    alerts=[]
    if not prod:alerts.append("No production records for selection.")
    if len({p["day"] for p in prod})<(end-start).days+1:alerts.append("Some calendar dates have no production records; working-day schedule is unavailable.")
    if gross is None:alerts.append("Approved or locked monthly payroll unavailable for this selection.")
    if any(p["target"] is None for p in machines):alerts.append("Machine target missing for some recorded machine-days.")
    return dict(start=a,end=b,site=site,tons=tons,headcount=head,manpower_entries=people,tons_per_entry=round(tons/people,2) if people else None,production_days=len({p["day"] for p in prod}),payroll_status=status,gross=gross,earned=round(pay[3],2) if gross is not None else None,fixed=round(pay[4],2) if gross is not None else None,deductions=round(pay[5],2) if gross is not None else None,net=round(pay[6],2) if gross is not None else None,ot=round(pay[2],2) if gross is not None else None,payroll_per_recorded_ton=round(gross/tons,2) if gross is not None and tons else None,paid_days=attendance[1] if attendance else None,ot_days=attendance[2] if attendance else None,machines=machines,alerts=alerts)

def install_v11(app,permit):
    md=permit("admin","md")
    @app.get("/v11/executive")
    def executive(start:date,end:date,site:str="All Demo Plants",user=Depends(md)):
        return snapshot(start,end,site)
    @app.get("/v11/executive/export")
    def export(start:date,end:date,site:str="All Demo Plants",user=Depends(md)):
        d=snapshot(start,end,site)
        data=[{"metric":k,"value":v if v is not None else "Unavailable"} for k,v in d.items() if k not in ("machines","alerts")]
        data.extend({"metric":"Alert","value":v} for v in d["alerts"])
        return workbook(data,"V11 aggregate executive summary; payroll / recorded tons is not full manufacturing cost")

    @app.get("/v11/executive/pdf")
    def pdf(start:date,end:date,site:str="All Demo Plants",user=Depends(md)):
        import io
        from xml.sax.saxutils import escape
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from fastapi.responses import StreamingResponse
        d=snapshot(start,end,site)
        b=io.BytesIO(); styles=getSampleStyleSheet()
        story=[Paragraph("RELIABLE | Executive Intelligence",styles["Title"]),Paragraph("FICTIONAL TEST REPORT - "+escape(str(start)+" to "+str(end)+" | "+site),styles["Normal"]),Spacer(1,12)]
        labels={"tons":"Production (T)","headcount":"Current active workforce","manpower_entries":"Manpower entries","tons_per_entry":"Tons per manpower entry","gross":"Approved gross payroll (INR)","earned":"Earned salary (INR)","ot":"Overtime (INR)","fixed":"Fixed allowances (INR)","deductions":"Deductions (INR)","net":"Net payroll (INR)","payroll_per_recorded_ton":"Payroll per recorded ton (INR)","paid_days":"Approved paid days","ot_days":"Approved OT days","payroll_status":"Payroll status"}
        data=[["Metric","Value"]]+[[label,"Unavailable" if d[k] is None else str(d[k])] for k,label in labels.items()]
        t=Table(data,colWidths=[300,160],repeatRows=1);t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#153B59")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.whitesmoke,colors.white]),("BOTTOMPADDING",(0,0),(-1,-1),7)]));story.extend([t,Spacer(1,12),Paragraph("Management notes",styles["Heading2"])])
        for note in d["alerts"]+["Payroll per recorded ton is not total manufacturing cost.","Machine target period is undefined; daily comparison is indicative."]:
            story.append(Paragraph(escape(note),styles["Normal"]))
        SimpleDocTemplate(b,pagesize=A4).build(story);b.seek(0)
        return StreamingResponse(b,media_type="application/pdf")
