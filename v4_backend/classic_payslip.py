"""Read-only classic company payslip renderer."""
import io
from base64 import b64decode
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from fastapi.responses import StreamingResponse
from payslip_labels import LABELS

def slip_bytes(r,detail,status,wage_days,snapshot=None):
    b=io.BytesIO(); w,h=landscape(A4); c=canvas.Canvas(b,pagesize=(w,h))
    def txt(x,y,v,size=8,align='left',font='Helvetica'):
        c.setFont(font,size); s=str(v)
        if align=='center':c.drawCentredString(x,y,s)
        else:c.drawString(x,y,s)
    def amt(v):return 'Not saved' if v is None else f'{v:,.2f}'
    def bi(x,y,hi,en,width=145,center=False,reverse=False):
        im=ImageReader(io.BytesIO(b64decode(LABELS[hi]))); iw,ih=im.getSize()
        scale=min(.36,(width-stringWidth(en,'Helvetica',8)-5)/iw) if en else min(.36,width/iw)
        scale=max(.08,scale); a=iw*scale; z=ih*scale
        ew=stringWidth(en,'Helvetica',8); gap=5 if en else 0
        if center:x-=(a+ew+gap)/2
        if reverse:
            txt(x,y,en);txt(x+ew,y,'/');c.drawImage(im,x+ew+gap,y-2,a,z)
        else:
            c.drawImage(im,x,y-2,a,z)
            if en:txt(x+a+1,y,'/ '+en)
    txt(w/2,h-35,'Reliable Packaging Industries Limited',23,'center','Helvetica-Oblique')
    txt(w/2,h-51,'Reg. Office Address: D-2 Sec-63, Noida UP 201301',11,'center')
    txt(w/2,h-64,'Plant Address: Plot no-39-40, Ecotech-1, Ext-1, Greater Noida UP 201310',11,'center')
    bi(w/2,h-80,'वेतन पर्ची','SALARY SLIP',200,True,True)
    txt(w/2,h-92,'FICTIONAL TEST | '+status,7,'center')
    x=30; top=h-100; right=w-30; bottom=top-390
    c.setLineWidth(.6);c.rect(x-3,bottom-3,right-x+6,top-bottom+6);c.rect(x,bottom,right-x,top-bottom)
    identity=snapshot.get('identity',{}) if snapshot else {}
    def ident(k):
        v=identity.get(k,'');return ('****'+v[-4:] if k in ('esic','uan','pan','account') and v else v) or 'Not saved'
    left=[('Employee ID:',r['id']),('Employee Name:',r['name']), ("Father's/Husband's Name:",ident('father')),('Department:',ident('department')),('Designation:',ident('designation')),('D.O.J.:',ident('joining')),('MONTH:',datetime.strptime(r['month'],'%Y-%m').strftime('%b-%y').upper())]
    rr=[('E.S.I. Ins. No:',ident('esic')),('UAN No:',ident('uan')),('Pan No:',ident('pan')),('Mode Of Payment',ident('payment')),('Account Number:',ident('account')),('IFSC Code:',ident('ifsc')),('Wage Days (TPD)',f'{r["paid_days"]:g}/{wage_days}')]
    for i,((k,v),(k2,v2)) in enumerate(zip(left,rr)):
        y=top-12-i*14;txt(x+7,y,k);txt(x+195,y,v);txt(x+330,y,k2);txt(x+535,y,v2)
    cols=[x,x+160,x+205,x+335,x+390,x+515,x+570,x+670,right]
    y=top-106; head=y-28; end=head-168; sub=end-23
    for q in cols:c.line(q,y,q,sub)
    for q in (y,head,end,sub):c.line(x,q,right,q)
    def mid(i):return (cols[i]+cols[i+1])/2
    bi(cols[0]+6,y-17,'वेतन शीर्ष','Salary Heads',148)
    for i,label in [(1,'Rate'),(2,'Earning'),(4,'Deductions'),(5,'Amount'),(6,'Arrear Deduction'),(7,'Net Pay')]:txt(mid(i),y-17,label,8,'center')
    keys=[('मूल वेतन','Basic Pay','basic'),('मकान किराया भत्ता','H.R.A.','hra'),('यात्रा भत्ता','Conveyance All.','conveyance'),('भत्ता','Fixed Additional All.','additional'),('अन्य भत्ते','Other Allowances','other')]
    if snapshot: earnings=[(hi,en,snapshot['rates'][k],snapshot['earned'][k]) for hi,en,k in keys]+[('स्थिर भत्ता','Fixed Variable Allowance',r['fixed'],r['fixed'])]
    else: earnings=[(hi,en,None,None) for hi,en,k in keys];earnings[3]=('भत्ता','Fixed Additional All.',r['fixed'],r['fixed']);earnings.append(('अर्जित वेतन','Saved earned salary',r['salary'],r['earned']))
    earnings.append(('अतिरिक्त समय','Overtime',r['salary']/wage_days,r['ot']))
    deductions=[('ई.एस.आई.','E.S.I.',r['esic']),('पी.एफ.','P.F.',r['pf']),('टी.डी.एस.','T.D.S.',detail.get('tds')),('अग्रिम','Advance',detail.get('advance')),('अन्य कटौतियाँ','Other Ded.',r['other']-detail.get('tds',0)-detail.get('advance',0) if detail else r['other'])]
    for i,(hi,en,rate,earned) in enumerate(earnings):
        yy=head-15-i*23;bi(x+6,yy,hi,en,148);txt(mid(1),yy,amt(rate)+('/day' if en=='Overtime' else ''),7,'center');txt(mid(2),yy,amt(earned),8,'center')
        if i<len(deductions):
            hi2,en2,val=deductions[i];bi(cols[4]+5,yy,hi2,en2,115);txt(mid(5),yy,amt(val),8,'center')
    txt(mid(6),head-15,'Not saved',8,'center');txt(mid(7),head-15,amt(r['net']),8,'center')
    for i,v in [(0,'Sub Total'),(1,amt(r['salary']+r['fixed'])),(2,amt(r['gross'])),(4,'Total deductions'),(5,amt(r['deductions'])),(7,amt(r['net']))]:txt(mid(i),end-15,v,8,'center')
    txt(w/2,sub-13,'This is computer generated statement, does not require any signature.',8,'center')
    bi(w/2,sub-29,'कृपया बैंक खाता, ईएसआईसी, यूएएन और पीएफ नंबर की जाँच करें। त्रुटि होने पर मानव संसाधन विभाग से संपर्क करें।','',690,True)
    txt(w/2,bottom+5,'Demo only. Rate subtotal excludes OT daily rate; missing fields are not inferred.',7,'center')
    c.showPage();c.save();return b.getvalue()

def render_slip(r,detail,status,wage_days,snapshot=None):
    return StreamingResponse(io.BytesIO(slip_bytes(r,detail,status,wage_days,snapshot)),media_type='application/pdf')
