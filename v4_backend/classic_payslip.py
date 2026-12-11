"""Classic company payslip; saved payroll only, no invented component allocations."""
import io, os
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape
from fastapi.responses import StreamingResponse
from datetime import datetime

def render_slip(r,detail,status,wage_days,snapshot=None):
    b=io.BytesIO()
    normal=ParagraphStyle("slip",fontName="Helvetica",fontSize=8,leading=11)
    center=ParagraphStyle("center",parent=normal,alignment=1)
    title=ParagraphStyle("title",parent=center,fontName="Helvetica-Oblique",fontSize=21,leading=25)
    def p(v,style=normal):return Paragraph(escape(str(v)),style)
    def amt(v):return "Not saved" if v is None else f"{v:,.2f}"
    # Hindi is rendered with a shaping-capable Pillow installation when available.
    def bilingual(hindi,english):
        try:
            from PIL import Image,ImageDraw,ImageFont,features
            from reportlab.platypus import Image as PDFImage
            path=os.path.join(os.environ.get("WINDIR","C:/Windows"),"Fonts","Nirmala.ttf")
            if not features.check("raqm") or not os.path.isfile(path):return p(english)
            font=ImageFont.truetype(path,24,layout_engine=ImageFont.Layout.RAQM)
            im=Image.new("RGB",(520,38),"white");draw=ImageDraw.Draw(im);draw.text((2,1),hindi+" / "+english,font=font,fill="black")
            buf=io.BytesIO();im.save(buf,format="PNG");buf.seek(0)
            return PDFImage(buf,width=130,height=9.5)
        except Exception:return p(english)
    story=[p("Reliable Packaging Industries Limited",title),p("Reg. Office Address: D-2 Sec-63, Noida UP 201301",center),p("Plant Address: Plot no-39-40, Ecotech-1, Ext-1, Greater Noida UP 201310",center),p("SALARY SLIP | FICTIONAL TEST | "+status,center),Spacer(1,5)]
    month=datetime.strptime(r["month"],"%Y-%m").strftime("%b-%y").upper()
    info=[["Employee ID:",r["id"],"E.S.I. Ins. No:","Not saved"],["Employee Name:",r["name"],"UAN No:","Not saved"],["Father's/Husband's Name:","Not saved","PAN No:","Not saved"],["Department:","Not saved","Mode Of Payment:","Not saved"],["Designation:","Not saved","Account Number:","Not saved"],["D.O.J.:","Not saved","IFSC Code:","Not saved"],["MONTH:",month,"Wage Days (TPD):",f'{r["paid_days"]:g}/{wage_days}']]
    t=Table([[p(x) for x in row] for row in info],colWidths=[145,205,145,205]);t.setStyle(TableStyle([("BOX",(0,0),(-1,-1),.8,colors.black),("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]));story.append(t)
    heads=[bilingual("वेतन शीर्ष","Salary Heads"),p("Rate",center),p("Earning",center),p("Deductions",center),p("Amount",center),p("Arrear Deduction",center),p("Net Pay",center)]
    earnings=[("मूल वेतन","Basic Pay",None,None),("मकान किराया भत्ता","H.R.A.",None,None),("यात्रा भत्ता","Conveyance All.",None,None),("भत्ता","Fixed Additional All.",r["fixed"],r["fixed"]),("अन्य भत्ते","Other Allowances",None,None),("अर्जित वेतन","Saved earned salary",r["salary"],r["earned"]),("अतिरिक्त समय","Overtime",None,r["ot"])]
    if snapshot:
        rates=snapshot["rates"]; earned=snapshot["earned"]
        earnings=[(hi,en,rates[k],earned[k]) for hi,en,k in [("मूल वेतन","Basic Pay","basic"),("मकान किराया भत्ता","H.R.A.","hra"),("यात्रा भत्ता","Conveyance All.","conveyance"),("भत्ता","Fixed Additional All.","additional"),("अन्य भत्ते","Other Allowances","other")]]
        earnings.extend([("स्थिर भत्ता","Fixed Variable Allowance",r["fixed"],r["fixed"]),("अतिरिक्त समय","Overtime",None,r["ot"])])
        identity=snapshot["identity"]
        for i,k in [(2,"father"),(3,"department"),(4,"designation"),(5,"joining")]:info[i][1]=identity.get(k) or "Not saved"
        for i,k in enumerate(("esic","uan","pan","payment","account","ifsc")):
            value=identity.get(k,"")
            info[i][3]=("****"+value[-4:] if k in ("pan","account","uan","esic") and value else value) or "Not saved"
        t._cellvalues=[[p(x) for x in row] for row in info]
    deductions=[("E.S.I.",r["esic"]),("P.F.",r["pf"]),("T.D.S.",detail.get("tds")),("Advance",detail.get("advance")),("Other deductions",r["other"]-detail.get("tds",0)-detail.get("advance",0) if detail else r["other"])]
    data=[heads]
    for i,(hi,en,rate,earned) in enumerate(earnings):
        ded,val=deductions[i] if i<len(deductions) else ("",None)
        data.append([bilingual(hi,en),p(amt(rate),center),p(amt(earned),center),p(ded),p(amt(val) if ded else "",center),p("Not saved" if i==0 else "",center),p(amt(r["net"]) if i==0 else "",center)])
    data.append([p("Sub Total",center),p(amt(r["salary"]),center),p(amt(r["gross"]),center),p("Total deductions"),p(amt(r["deductions"]),center),p(""),p(amt(r["net"]),center)])
    t=Table(data,colWidths=[145,70,95,125,75,90,100],repeatRows=1);t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.5,colors.black),("SPAN",(6,1),(6,len(data)-2)),("SPAN",(5,1),(5,len(data)-2)),("VALIGN",(5,1),(6,len(data)-2),"TOP"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]));story.append(t)
    story.extend([Spacer(1,6),p("This is computer generated statement, does not require any signature.",center),p("Please verify bank account, ESIC, UAN and PF numbers; contact HR for corrections.",center),p("Demo only. Salary component split and personal identifiers not saved are not inferred. Fixed allowance is the saved payroll amount.",center)])
    def border(c,doc):
        c.setStrokeColor(colors.black);c.setLineWidth(.7)
        c.rect(24,24,landscape(A4)[0]-48,landscape(A4)[1]-48)
        c.rect(27,27,landscape(A4)[0]-54,landscape(A4)[1]-54)
    SimpleDocTemplate(b,pagesize=landscape(A4),leftMargin=34,rightMargin=34,topMargin=34,bottomMargin=34).build(story,onFirstPage=border,onLaterPages=border);b.seek(0)
    return StreamingResponse(b,media_type="application/pdf")
