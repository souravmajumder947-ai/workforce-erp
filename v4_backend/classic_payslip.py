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

def slip_bytes(r,detail,status,wage_days,snapshot=None):
    b=io.BytesIO()
    normal=ParagraphStyle("slip",fontName="Helvetica",fontSize=8,leading=11)
    center=ParagraphStyle("center",parent=normal,alignment=1)
    title=ParagraphStyle("title",parent=center,fontName="Helvetica-Oblique",fontSize=21,leading=25)
    def p(v,style=normal):return Paragraph(escape(str(v)),style)
    def amt(v):return "Not saved" if v is None else f"{v:,.2f}"
    # Optional shaped Hindi; preserve PDF availability on unsupported hosts.
    font=None
    try:
        from PIL import Image,ImageDraw,ImageFont,features
        from reportlab.platypus import Image as PDFImage
        fonts=os.path.join(os.environ.get("WINDIR","C:/Windows"),"Fonts")
        candidates=[os.environ.get("PAYSLIP_HINDI_FONT",""),os.path.join(fonts,"Nirmala.ttc"),os.path.join(fonts,"Nirmala.ttf"),os.path.join(fonts,"mangal.ttf"),"/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"]
        path=next((f for f in candidates if f and os.path.isfile(f)),None)
        if path and features.check("raqm"):
            font=ImageFont.truetype(path,32,layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        font=None
    def windows_text(text):
        import subprocess, base64
        encoded=base64.b64encode(text.encode("utf-8")).decode("ascii")
        script=r"""
Add-Type -AssemblyName System.Drawing
$text=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($args[0]))
$f=New-Object System.Drawing.Font('Nirmala UI',32,[System.Drawing.FontStyle]::Regular,[System.Drawing.GraphicsUnit]::Pixel)
$b=New-Object System.Drawing.Bitmap(1,1)
$g=[System.Drawing.Graphics]::FromImage($b)
$size=$g.MeasureString($text,$f)
$g.Dispose();$b.Dispose()
$b=New-Object System.Drawing.Bitmap(([int][Math]::Ceiling($size.Width)+8),([int][Math]::Ceiling($size.Height)+8))
$g=[System.Drawing.Graphics]::FromImage($b)
$g.Clear([System.Drawing.Color]::White)
$g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.DrawString($text,$f,[System.Drawing.Brushes]::Black,[single]4,[single]4)
$m=New-Object System.IO.MemoryStream
$b.Save($m,[System.Drawing.Imaging.ImageFormat]::Png)
[Console]::Write([Convert]::ToBase64String($m.ToArray()))
$g.Dispose();$b.Dispose();$f.Dispose();$m.Dispose()
"""
        # Pass only base64 text as data, not executable input.
        command=script.replace("$args[0]","'"+encoded+"'")
        output=subprocess.check_output(["powershell.exe","-NoProfile","-NonInteractive","-EncodedCommand",base64.b64encode(command.encode("utf-16-le")).decode("ascii")],timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return Image.open(io.BytesIO(base64.b64decode(output.strip()))).copy()
    from functools import lru_cache
    windows_text=lru_cache(maxsize=64)(windows_text)
    hindi_failed=False
    def bilingual(hindi,english,width=140,align="LEFT",height=12):
        nonlocal hindi_failed
        fallback=" / ".join(x for x in (hindi,english) if x and x.isascii())
        try:
            text=" / ".join(x for x in (hindi,english) if x)
            if font is None:
                if os.name!="nt":raise ValueError("Hindi shaping unavailable")
                im=windows_text(text)
            else:
                left,top,right,bottom=font.getbbox(text)
                im=Image.new("RGB",(max(1,right-left+8),max(1,bottom-top+8)),"white")
                ImageDraw.Draw(im).text((4-left,4-top),text,font=font,fill="black")
            buf=io.BytesIO();im.save(buf,format="PNG");buf.seek(0)
            scale=min(width/im.width,height/im.height)
            result=PDFImage(buf,width=im.width*scale,height=im.height*scale)
            result.hAlign=align
            return result
        except Exception:
            hindi_failed=True
            return p(fallback,center if align=="CENTER" else normal)
    story=[p("Reliable Packaging Industries Limited",title),p("Reg. Office Address: D-2 Sec-63, Noida UP 201301",center),p("Plant Address: Plot no-39-40, Ecotech-1, Ext-1, Greater Noida UP 201310",center),bilingual("SALARY SLIP","वेतन पर्ची",220,"CENTER",15),p("FICTIONAL TEST | "+status,center),Spacer(1,5)]
    month=datetime.strptime(r["month"],"%Y-%m").strftime("%b-%y").upper()
    info=[["Employee ID:",r["id"],"E.S.I. Ins. No:","Not saved"],["Employee Name:",r["name"],"UAN No:","Not saved"],["Father's/Husband's Name:","Not saved","PAN No:","Not saved"],["Department:","Not saved","Mode Of Payment:","Not saved"],["Designation:","Not saved","Account Number:","Not saved"],["D.O.J.:","Not saved","IFSC Code:","Not saved"],["MONTH:",month,"Wage Days (TPD):",f'{r["paid_days"]:g}/{wage_days}']]
    t=Table([[p(x) for x in row] for row in info],colWidths=[145,215,145,215]);t.setStyle(TableStyle([("BOX",(0,0),(-1,-1),.8,colors.black),("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]));story.append(t)
    heads=[bilingual("वेतन शीर्ष","Salary Heads",135,"CENTER"),p("Rate",center),p("Earning",center),bilingual("कटौतियाँ","Deductions",100,"CENTER"),p("Amount",center),p("Arrear Deduction",center),p("Net Pay",center)]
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
        data.append([bilingual(hi,en),p((amt(r["salary"]/wage_days)+" / day") if en=="Overtime" else amt(rate),center),p(amt(earned),center),bilingual({"E.S.I.":"ई.एस.आई.","P.F.":"पी.एफ.","T.D.S.":"टी.डी.एस.","Advance":"अग्रिम","Other deductions":"अन्य कटौतियाँ"}.get(ded,""),ded,110) if ded else p(""),p(amt(val) if ded else "",center),p("Not saved" if i==0 else "",center),p(amt(r["net"]) if i==0 else "",center)])
    data.append([p("Sub Total",center),p(amt(r["salary"]+r["fixed"]),center),p(amt(r["gross"]),center),p("Total deductions"),p(amt(r["deductions"]),center),p(""),p(amt(r["net"]),center)])
    t=Table(data,colWidths=[150,65,100,125,65,100,115],repeatRows=1);t.setStyle(TableStyle([("BOX",(0,0),(-1,-1),.7,colors.black),("LINEBELOW",(0,0),(-1,0),.5,colors.black),("LINEABOVE",(0,-1),(-1,-1),.5,colors.black),("LINEAFTER",(0,0),(5,-1),.5,colors.black),("SPAN",(6,1),(6,len(data)-2)),("SPAN",(5,1),(5,len(data)-2)),("VALIGN",(5,1),(6,len(data)-2),"TOP"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]));story.append(t)
    story.extend([Spacer(1,6),p("This is computer generated statement, does not require any signature.",center),p("Please verify bank account, ESIC, UAN and PF numbers; contact HR for corrections.",center),bilingual("कृपया बैंक खाता, ईएसआईसी, यूएएन और पीएफ नंबर की जाँच करें। त्रुटि होने पर मानव संसाधन विभाग से संपर्क करें।","",690,"CENTER",12),p("Rate subtotal includes monthly salary and fixed allowance; OT daily rate excluded. Demo only; missing fields are not inferred.",center)])
    if hindi_failed:story.append(p("Hindi rendering unavailable on this computer; English labels shown.",center))
    def border(c,doc):
        c.setStrokeColor(colors.black);c.setLineWidth(.7)
        c.rect(24,24,landscape(A4)[0]-48,landscape(A4)[1]-48)
        c.rect(27,27,landscape(A4)[0]-54,landscape(A4)[1]-54)
    SimpleDocTemplate(b,pagesize=landscape(A4),leftMargin=34,rightMargin=34,topMargin=34,bottomMargin=34).build(story,onFirstPage=border,onLaterPages=border);b.seek(0)
    return b.getvalue()

def render_slip(r,detail,status,wage_days,snapshot=None):
    return StreamingResponse(io.BytesIO(slip_bytes(r,detail,status,wage_days,snapshot)),media_type="application/pdf")
