"""Standalone fictional ERP design preview. No database or production imports."""
import streamlit as st
import pandas as pd
import html

st.set_page_config(page_title="Reliable ERP 2.0 | Demo", layout="wide", page_icon="🏭")
st.markdown("""
<style>
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 90% 0%,#184b60,transparent 55%),radial-gradient(ellipse at 0% 100%,#29274d,transparent 55%),#081322;color:#eaf6ff}
[data-testid="stSidebar"]{background:linear-gradient(155deg,#18354c,#091522);border-right:1px solid #7bc9ef44}
.glass{background:linear-gradient(145deg,#345b7680,#10243ac9);border:1px solid #9cdef044;border-radius:20px;padding:22px;box-shadow:inset 0 1px 0 #ffffff25,0 14px 32px #0005;backdrop-filter:blur(14px);transition:transform .22s,box-shadow .22s;animation:appear .45s ease-out}
.glass:hover{transform:translateY(-4px);box-shadow:0 18px 36px #0006,0 0 20px #57d9f133}
.glass small{color:#b5d5e7}.glass strong{display:block;font-size:clamp(20px,3vw,36px);color:#f3fbff;margin:8px 0;font-variant-numeric:tabular-nums}
.hero{padding:24px;border-radius:22px;background:linear-gradient(110deg,#183d59aa,#24345688);border:1px solid #8ed9ff44;margin-bottom:18px}
.hero h1{margin:0;color:#f4fbff}.hero p{color:#b9d9ed;margin:8px 0}
@keyframes appear{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){.glass{animation:none;transition:none}.glass:hover{transform:none}}
</style>
""",unsafe_allow_html=True)
modules={
"MD Dashboard":("Production, workforce and cost overview",["Production (T)","Employees","Attendance","Cost / ton (₹)"],["2,480","240","96%","1,380"],"Daily production (T)",[78,92,85,104,98,110,89],["Corrugator A","Corrugator B","Printing"]),
"Employee 360°":("Fictional employee profiles",["Employees","Active","Training due","Reviews due"],["240","232","18","12"],"Training completions",[3,5,4,8,6,9,7],["Demo Employee A","Demo Employee B","Demo Employee C"]),
"HR & Attendance":("Attendance and manpower review",["Present","Absent","Leave","Review"],["230","5","5","8"],"Daily attendance (%)",[94,95,96,93,97,96,95],["Present","Absent","Leave"]),
"Payroll":("Illustrative payroll only",["Gross (₹)","Deductions (₹)","Net (₹)","Approved days"],["48,00,000","4,00,000","44,00,000","26"],"Illustrative payroll (₹ thousands)",[130,142,138,150,146,155,149],["Basic","Allowance","Overtime"]),
"Production":("Machine output and efficiency",["Output (T)","Target (T)","Efficiency","Machines"],["2,480","2,700","92%","14"],"Daily output (T)",[78,92,85,104,98,110,89],["Corrugator A","Corrugator B","Printing"]),
"Contractors":("Contract manpower and billing",["Contractors","Workers","Bills","Pending"],["3","42","8","2"],"Daily workers",[38,40,42,39,41,42,40],["Vendor A","Vendor B","Vendor C"]),
"Reel & RM Stock":("Material movement",["Opening (T)","Issue (T)","Return (T)","Consumption (T)"],["420","180","20","160"],"Daily consumption (T)",[18,24,22,26,20,28,22],["Paper A","Paper B","Paper C"]),
"Store & Dispatch":("Inventory and shipments",["Orders","Dispatched","Pending","Vehicles"],["120","108","12","16"],"Daily dispatches",[12,15,14,18,16,20,13],["Order A","Order B","Order C"]),
"Internal Audit":("Compliance and corrective actions",["Audits","Open issues","Closed issues","Score"],["12","8","24","86%"],"Issues closed",[2,3,4,2,5,4,4],["Store","Production","Dispatch"]),
"Reports Center":("Download fictional reports",["Reports","Departments","Ready","Pending"],["12","8","10","2"],"Reports generated",[1,2,1,3,2,1,2],["Attendance","Production","Payroll"]),
"JARVIS AI":("Offline sample insights — not a live AI service",["Insights","Alerts","Reports","Modules"],["8","3","12","13"],"Sample insights",[1,2,1,3,2,4,2],["Production","Attendance","Audit"]),
"Security Center":("Illustrative access monitoring",["Users","Roles","Alerts","Sessions"],["24","4","2","12"],"Sample login counts",[12,15,13,18,16,14,12],["Admin","HR","Management"]),
"Settings":("Preview preferences only",["Theme","Mode","Plants","Access"],["Dark","Demo","3","Preview"],"Sample activity",[1,2,3,2,1,3,2],["Appearance","Notifications","Permissions"])
}
st.sidebar.title("RELIABLE")
st.sidebar.caption("ERP 2.0 • DESIGN PREVIEW")
page=st.sidebar.radio("Navigation",list(modules))
plant=st.sidebar.selectbox("Sample site",["All demo sites","Demo Plant A","Demo Plant B","Demo Office"])
st.sidebar.caption("No database • No live records • No credentials")
desc,labels,values,chart,series,rows=modules[page]
st.markdown(f'<div class="hero"><small>RELIABLE / EXECUTIVE WORKSPACE</small><h1>{html.escape(page)}</h1><p>{html.escape(desc)}</p></div>',unsafe_allow_html=True)
st.info("FICTIONAL DEMO — all figures are invented. No production connection.")
st.caption("Selected site: "+plant+" • KPI cards show company-wide sample totals; site selection filters the illustrative chart.")
for col,label,value in zip(st.columns(4),labels,values):
    with col:
        st.markdown(f'<div class="glass"><small>{html.escape(label)}</small><strong>{html.escape(value)}</strong><small>Illustrative KPI</small></div>',unsafe_allow_html=True)
factor={"All demo sites":1,"Demo Plant A":.55,"Demo Plant B":.35,"Demo Office":.10}[plant]
# Percentage series are rates, not additive totals.
points=[round(x if "%" in chart else x*factor,1) for x in series]
frame=pd.DataFrame({"Day":["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],chart:points}).set_index("Day")
left,right=st.columns([2,1])
with left:
    with st.container(border=True):
        st.subheader(chart)
        st.bar_chart(frame,color="#49d5eb")
with right:
    with st.container(border=True):
        st.subheader("Sample review")
        for name in rows:
            st.write(name)
            st.caption("Illustrative record")
if page=="Employee 360°":
    person=st.selectbox("Select fictional employee",rows)
    st.write({"Employee":person,"ID":"DEMO-"+str(rows.index(person)+1),"Department":"Sample Operations","Status":"Active"})
elif page=="JARVIS AI":
    question=st.selectbox("Choose a sample question",["Production summary","Attendance summary","Audit summary"])
    st.write({"Production summary":"Illustrative output is 2,480 T against a 2,700 T target.","Attendance summary":"Illustrative attendance is 96%.","Audit summary":"Eight fictional issues remain open."}[question])
elif page=="Settings":
    st.toggle("Preview notifications",value=True)
st.download_button("Download sample chart CSV",frame.to_csv().encode("utf-8"),"demo_report.csv","text/csv")
st.caption("Reliable Packaging Industries Limited • Design preview • Created by Sourav Majumder")
