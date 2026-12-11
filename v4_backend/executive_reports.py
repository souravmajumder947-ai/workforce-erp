"""V11.4 aggregate reporting, no database writes."""
import io
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter
from fastapi.responses import StreamingResponse
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape

NOTES=["Payroll per recorded ton = approved gross payroll / recorded production; not full manufacturing cost.","Payroll requires a full calendar month and Approved or Locked status.","Machine targets assume daily targets; target period is undefined.","Manpower entries are machine-day totals, not unique employees.","Attendance site uses current employee master; historical transfers are not tracked."]
def sections(d):
    plants=defaultdict(lambda:[0,0])
    for m in d["machines"]:
        plants[m["site"]][0]+=m["tons"];plants[m["site"]][1]+=m["people"]
    return [
      ("Executive Dashboard",["Metric","Value"],[[k,d[k]] for k in ("tons","headcount","gross","net","payroll_status","production_days")]),
      ("Production Analysis",["Plant","Tons","Manpower entries","Tons per entry"],[[k,round(v[0],2),v[1],round(v[0]/v[1],2) if v[1] else None] for k,v in plants.items()]),
      ("Machine Performance",["Date","Plant","Machine","Actual T","Target reference","Indicative achievement %","People","Standard"],[[m["day"],m["site"],m["machine"],m["tons"],m["target"],round(m["tons"]/m["target"]*100,2) if m["target"] else None,m["people"],m["standard_people"]] for m in d["machines"]]),
      ("Workforce Analytics",["Metric","Value"],[[k,d[k]] for k in ("headcount","manpower_entries","tons_per_entry","paid_days","ot_days")]),
      ("Payroll Summary",["Component","INR"],[[k,d[k]] for k in ("earned","ot","fixed","gross","deductions","net")]),
      ("Cost Intelligence",["Metric","Value"],[["Payroll per recorded ton (INR)",d["payroll_per_recorded_ton"]],["Recorded tons",d["tons"]]]),
      ("Management Alerts",["Alert"],[[x] for x in d["alerts"]] or [["No automated exceptions identified"]]),
      ("Calculation Notes",["Note"],[[x] for x in NOTES])]
def label(x):
    return {"tons":"Production (T)","headcount":"Current active workforce","gross":"Approved gross payroll (INR)","net":"Net payroll (INR)","ot":"Overtime (INR)","earned":"Earned salary (INR)","fixed":"Fixed allowances (INR)","deductions":"Deductions (INR)"}.get(x,x.replace("_"," ").title()) if isinstance(x,str) else x
def xlsx(d):
    w=Workbook();w.remove(w.active)
    for title,headers,data in sections(d):
        s=w.create_sheet(title);s.append(["RELIABLE PACKAGING INDUSTRIES LIMITED"]);s.append([f'FICTIONAL TEST | {d["start"]} to {d["end"]} | {d["site"]}']);s.append(headers)
        for row in data:
            s.append([label(v) if i==0 and len(headers)==2 and headers[0] in ("Metric","Component") else "Unavailable" if v is None else v for i,v in enumerate(row)])
            for cell in s[s.max_row]:
                if isinstance(cell.value,str):cell.data_type="s"
                elif isinstance(cell.value,(int,float)):cell.number_format='#,##0.00'
        s["A1"].font=Font(size=16,bold=True,color="153B59")
        for cell in s[3]:cell.fill=PatternFill("solid",fgColor="153B59");cell.font=Font(color="FFFFFF",bold=True)
        for row in s.iter_rows(min_row=4):
            for cell in row:
                cell.alignment=Alignment(vertical="top",wrap_text=True)
                if cell.row%2==0:cell.fill=PatternFill("solid",fgColor="EDF4F8")
        for i,h in enumerate(headers,1):s.column_dimensions[get_column_letter(i)].width=95 if len(headers)==1 else 38 if i==1 else 24
        if len(headers)==1:
            for i in range(4,s.max_row+1):s.row_dimensions[i].height=32
        s.freeze_panes="A4";s.auto_filter.ref=f"A3:{get_column_letter(len(headers))}{s.max_row}"
        s.sheet_view.showGridLines=False;s.print_options.horizontalCentered=True
        if title=="Production Analysis" and data:
            chart=BarChart();chart.title="Recorded plant production (T)";chart.add_data(Reference(s,min_col=2,min_row=3,max_row=s.max_row),titles_from_data=True);chart.set_categories(Reference(s,min_col=1,min_row=4,max_row=s.max_row));s.add_chart(chart,"F4")
    b=io.BytesIO();w.save(b);b.seek(0);return StreamingResponse(b,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
def pdf(d):
    b=io.BytesIO();styles=getSampleStyleSheet();story=[Paragraph("RELIABLE PACKAGING INDUSTRIES LIMITED",styles["Title"]),Paragraph("Executive report | FICTIONAL TEST",styles["Heading2"]),Paragraph(escape(f'{d["start"]} to {d["end"]} | {d["site"]}'),styles["Normal"]),Spacer(1,12)]
    def table(headers,data,widths):
        cells=[[Paragraph(escape(str(v)),styles["Normal"]) for v in headers]]
        for row in data:cells.append([Paragraph(escape("Unavailable" if v is None else f"{v:,.2f}" if isinstance(v,float) else str(v)),styles["Normal"]) for v in row])
        t=Table(cells,colWidths=widths,repeatRows=1);t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#C8DDE9")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.whitesmoke,colors.white]),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7)]));return t
    for title,headers,data in sections(d):
        story.append(Paragraph(title,styles["Heading2"]))
        if title=="Machine Performance":
            headers=["Date","Plant","Machine","Actual T","Target ref.","Indicative %","People","Standard"]
            widths=[61,67,76,51,51,53,46,46]
        else:widths=[460/len(headers)]*len(headers)
        if len(headers)==2 and headers[0] in ("Metric","Component"):data=[[label(r[0]),r[1]] for r in data]
        story.append(table(headers,data,widths));story.append(Spacer(1,10))
        if title=="Production Analysis" and data:
            from reportlab.graphics.shapes import Drawing,Rect,String
            drawing=Drawing(460,24*len(data)+12);maximum=max([r[1] for r in data]+[1])
            for i,r in enumerate(data):
                y=24*(len(data)-i-1)+5;drawing.add(String(0,y+4,str(r[0])[:30],fontSize=9));drawing.add(Rect(145,y,250*r[1]/maximum,12,fillColor=colors.HexColor("#2795AB"),strokeColor=None));drawing.add(String(400,y+3,str(r[1]),fontSize=9))
            story.append(drawing)
    def footer(c,doc):
        c.setFont("Helvetica",8);c.drawString(45,30,"Reliable | Fictional test | Internal management");c.drawRightString(550,30,str(doc.page))
    SimpleDocTemplate(b,pagesize=A4,leftMargin=45,rightMargin=45).build(story,onFirstPage=footer,onLaterPages=footer);b.seek(0);return StreamingResponse(b,media_type="application/pdf")
