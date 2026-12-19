"""V11.4 aggregate reporting, no database writes."""
import io
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, Reference, DoughnutChart
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.utils import get_column_letter
from fastapi.responses import StreamingResponse
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape

NOTES=["Payroll per recorded ton = approved gross payroll / recorded production; not full manufacturing cost.","Payroll requires a full calendar month and Approved or Locked status.","Machine targets assume daily targets; target period is undefined.","Manpower entries are machine-day totals, not unique employees.","Attendance site uses current employee master; historical transfers are not tracked."]
def sections(d):
    plants=defaultdict(lambda:[0,0])
    for m in d["machines"]:
        plants[m["site"]][0]+=m["tons"];plants[m["site"]][1]+=m["people"]
    notes=NOTES.copy()
    if d.get("dataset")=="complete":
        notes[2]="Fictional daily machine targets; Sunday is not a scheduled day."
        notes[4]="Fictional attendance is based on scheduled person-days; no actual employees or payroll approvals."
    return [
      ("Executive Dashboard",["Metric","Value"],[[k,d[k]] for k in ("tons","headcount","gross","net","payroll_status","production_days")]),
      ("Period Comparison",["Metric","Value"],[[k,d.get(k)] for k in ("previous_start","previous_end","previous_tons","previous_days","production_change","daily_average","previous_daily_average")]),
      ("Production Analysis",["Plant","Tons","Manpower entries","Tons per entry"],[[k,round(v[0],2),v[1],round(v[0]/v[1],2) if v[1] else None] for k,v in plants.items()]),
      ("Machine Performance",["Date","Plant","Machine","Actual T","Target reference","Indicative achievement %","People","Standard"],[[m["day"],m["site"],m["machine"],m["tons"],m["target"],round(m["tons"]/m["target"]*100,2) if m["target"] else None,m["people"],m["standard_people"]] for m in d["machines"]]),
      ("Workforce Analytics",["Metric","Value"],[[k,d.get(k)] for k in ("headcount","manpower_entries","tons_per_entry","paid_days","ot_days","scheduled_person_days","present_person_days","absent_person_days","attendance_rate","absenteeism","manpower_coverage","target_achievement")]),
      ("Payroll Summary",["Component","INR"],[[k,d[k]] for k in ("earned","ot","fixed","gross","deductions","net")]),
      ("Cost Intelligence",["Metric","Value"],[["Payroll per recorded ton (INR)",d["payroll_per_recorded_ton"]],["Recorded tons",d["tons"]]]),
      ("Management Alerts",["Alert"],[[x] for x in d["alerts"]] or [["No automated exceptions identified"]]),
      ("Calculation Notes",["Note"],[[x] for x in notes])]
def label(x):
    return {"production_change":"Output change (%)","attendance_rate":"Attendance rate (%)","absenteeism":"Absenteeism (%)","manpower_coverage":"Manpower coverage (%)","target_achievement":"Target achievement (%)","tons":"Production (T)","headcount":"Current active workforce","gross":"Approved gross payroll (INR)","net":"Net payroll (INR)","ot":"Overtime (INR)","earned":"Earned salary (INR)","fixed":"Fixed allowances (INR)","deductions":"Deductions (INR)"}.get(x,x.replace("_"," ").title()) if isinstance(x,str) else x
def indian(v):
    if v is None:return "Unavailable"
    sign="-" if v<0 else ""
    whole,decimal=f"{abs(v):.2f}".split(".")
    tail=whole[-3:];head=whole[:-3]
    while head:
        tail=head[-2:]+","+tail;head=head[:-2]
    return sign+tail+"."+decimal

def xlsx(d):
    w=Workbook();w.remove(w.active)
    for title,headers,data in sections(d):
        s=w.create_sheet(title);s.append(["RELIABLE PACKAGING INDUSTRIES LIMITED"]);s.append([f'FICTIONAL TEST | {d.get("dataset_label","Existing demo records")} | {d["start"]} to {d["end"]} | {d["site"]}']);s.append(headers)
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
        s.sheet_properties.pageSetUpPr=PageSetupProperties(fitToPage=True)
        s.page_setup.orientation="landscape" if title=="Machine Performance" else "portrait"
        s.page_setup.paperSize=s.PAPERSIZE_A4;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=0
        s.print_title_rows="1:3";s.print_area=f"A1:{get_column_letter(len(headers))}{s.max_row}"
        s.oddFooter.center.text="Reliable | Fictional test";s.oddFooter.right.text="Page &P"
        s.row_dimensions[3].height=30
        if title=="Machine Performance" and data:
            s.conditional_formatting.add(f"F4:F{s.max_row}",ColorScaleRule(start_type="num",start_value=0,start_color="F8D7DA",mid_type="num",mid_value=80,mid_color="FFF0C2",end_type="num",end_value=100,end_color="BCE4D3"))
        if title in ("Payroll Summary","Executive Dashboard","Cost Intelligence"):
            for row in s.iter_rows(min_row=4):
                if isinstance(row[1].value,(int,float)) and ("INR" in str(row[0].value).upper() or title=="Payroll Summary"):
                    row[1].number_format='"INR " #,##0.00'
        if title=="Executive Dashboard":
            for i in range(4,s.max_row+1):
                s.row_dimensions[i].height=30;s.cell(i,2).font=Font(size=15,bold=True,color="153B59")
        if title=="Payroll Summary" and all(d[k] is not None and d[k]>=0 for k in ("earned","ot","fixed")) and d["gross"]>0:
            chart=DoughnutChart();chart.title="Gross payroll composition";chart.add_data(Reference(s,min_col=2,min_row=4,max_row=6));chart.set_categories(Reference(s,min_col=1,min_row=4,max_row=6));s.add_chart(chart,"D4");s.print_area="A1:K20"
        if title=="Production Analysis" and data:
            chart=BarChart();chart.title="Recorded plant production (T)";chart.add_data(Reference(s,min_col=2,min_row=3,max_row=s.max_row),titles_from_data=True);chart.set_categories(Reference(s,min_col=1,min_row=4,max_row=s.max_row));s.add_chart(chart,"F4");s.print_area=f"A1:M{max(s.max_row,20)}"
    b=io.BytesIO();w.save(b);b.seek(0);return StreamingResponse(b,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
def pdf(d):
    b=io.BytesIO();styles=getSampleStyleSheet()
    styles["Normal"].fontSize=9;styles["Normal"].leading=11
    styles["Heading2"].fontSize=12;styles["Heading2"].leading=15;styles["Heading2"].spaceBefore=8;styles["Heading2"].spaceAfter=5
    story=[Paragraph("RELIABLE PACKAGING INDUSTRIES LIMITED",styles["Title"]),Paragraph("Executive report | FICTIONAL TEST",styles["Heading2"]),Paragraph(escape(f'{d.get("dataset_label","Existing demo records")} | {d["start"]} to {d["end"]} | {d["site"]}'),styles["Normal"]),Spacer(1,12)]
    kpis=[("Production (T)",indian(d["tons"])),("Active workforce",str(d["headcount"])),("Gross payroll (INR)",indian(d["gross"])),("Net payroll (INR)",indian(d["net"]))]
    cards=Table([[Paragraph(escape(k),styles["Normal"]) for k,v in kpis],[Paragraph("<b>"+escape(v)+"</b>",styles["Heading2"]) for k,v in kpis]],colWidths=[115]*4)
    cards.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#E5F1F5")),("BOX",(0,0),(-1,-1),.5,colors.HexColor("#9DBBCB")),("VALIGN",(0,0),(-1,-1),"TOP")]))
    story.extend([cards,Spacer(1,8)])
    def table(headers,data,widths):
        cells=[[Paragraph(escape(str(v)),styles["Normal"]) for v in headers]]
        for row in data:cells.append([Paragraph(escape("Unavailable" if v is None else f"{v:,.2f}" if isinstance(v,float) else str(v)),styles["Normal"]) for v in row])
        t=Table(cells,colWidths=widths,repeatRows=1);t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#C8DDE9")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.whitesmoke,colors.white]),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),4)]));return t
    for title,headers,data in sections(d):
        if title=="Workforce Analytics":story.append(PageBreak())
        heading=Paragraph(title,styles["Heading2"])
        if title=="Machine Performance":
            headers=["Date","Plant","Machine","Actual T","Target T","Ach. %*","People","Std."] 
            widths=[70,65,78,48,48,50,48,53]
        else:widths=[460/len(headers)]*len(headers)
        if len(headers)==2 and headers[0] in ("Metric","Component"):data=[[label(r[0]),r[1]] for r in data]
        if title=="Payroll Summary":data=[[k,indian(v)] for k,v in data]
        elif title in ("Executive Dashboard","Cost Intelligence"):data=[[k,indian(v) if "INR" in str(k).upper() else v] for k,v in data]
        t=table(headers,data,widths)
        if len(data)<=10:story.append(KeepTogether([heading,t]))
        else:story.extend([heading,t])
        story.append(Spacer(1,5))
        if title=="Payroll Summary" and d["gross"] and all(d[k] is not None and d[k]>=0 for k in ("earned","ot","fixed")):
            from reportlab.graphics.shapes import Drawing,Rect,String
            drawing=Drawing(460,46);x=0
            for i,k in enumerate(("earned","ot","fixed")):
                width=460*d[k]/d["gross"];drawing.add(Rect(x,24,width,15,fillColor=colors.HexColor(("#153B59","#2795AB","#9DBBCB")[i]),strokeColor=None));x+=width
            drawing.add(String(0,7,"Gross composition: earned salary / overtime / fixed allowances",fontSize=8))
            story.append(drawing)
        if title=="Production Analysis" and data:
            from reportlab.graphics.shapes import Drawing,Rect,String
            drawing=Drawing(460,24*len(data)+12);maximum=max([r[1] for r in data]+[1])
            for i,r in enumerate(data):
                y=24*(len(data)-i-1)+5;drawing.add(String(0,y+4,str(r[0])[:30],fontSize=9));drawing.add(Rect(145,y,250*r[1]/maximum,12,fillColor=colors.HexColor("#2795AB"),strokeColor=None));drawing.add(String(400,y+3,str(r[1]),fontSize=9))
            story.append(drawing)
    def footer(c,doc):
        c.setFont("Helvetica",8);c.drawString(45,30,"Reliable | Fictional test | Internal management");c.drawRightString(550,30,str(doc.page))
    SimpleDocTemplate(b,pagesize=A4,leftMargin=45,rightMargin=45,topMargin=38,bottomMargin=45).build(story,onFirstPage=footer,onLaterPages=footer);b.seek(0);return StreamingResponse(b,media_type="application/pdf")
