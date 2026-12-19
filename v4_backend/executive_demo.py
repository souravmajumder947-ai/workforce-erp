"""Read-only fictional executive scenario; never opens the ERP database."""
from calendar import monthrange
from datetime import date, timedelta

START, END = date(2026,10,1), date(2026,12,31)
PLANTS = {"Demo Plant A": ("Corrugator A", 58, 16, 42),
          "Demo Plant B": ("Corrugator B", 47, 13, 34)}
ALL = "All Demo Plants"

def ratio(n,d):
    return round(n/d*100,2) if d else None

def working_dates(start,end):
    return [start+timedelta(days=i) for i in range((end-start).days+1)
            if (start+timedelta(days=i)).weekday()!=6]

def records(start,end,site):
    result=[]
    for d in working_dates(max(start,START), min(end,END)):
        for i,(plant,(machine,target,standard,head)) in enumerate(PLANTS.items()):
            if site not in (ALL,plant): continue
            factor=86+(d.day*7+i*11)%17+(d.month-10)*4
            result.append(dict(day=str(d),site=plant,machine=machine,
                tons=round(target*factor/100,2),people=standard-(d.day+i)%3,
                target=target,standard_people=standard))
    return result

def sample_snapshot(start,end,site):
    if start>end or site not in (ALL,*PLANTS,"Demo Office"): raise ValueError("Invalid filters")
    covered=START<=start<=end<=END and site!="Demo Office"
    rows=records(start,end,site) if covered else []
    selected=[p for p in PLANTS if site in (ALL,p)]
    head=sum(PLANTS[p][3] for p in selected)
    days=working_dates(start,end) if covered else []
    scheduled=len(days)*head
    absent=sum(1+(d.day+i*2)%3 for d in days for i,p in enumerate(PLANTS) if p in selected)
    present=scheduled-absent
    ot_days=sum((d.day+i)%4 for d in days for i,p in enumerate(PLANTS) if p in selected)
    tons=round(sum(r["tons"] for r in rows),2)
    people=sum(r["people"] for r in rows)
    standard=sum(r["standard_people"] for r in rows)
    targets=sum(r["target"] for r in rows)
    full=start.day==1 and start.year==end.year and start.month==end.month and end.day==monthrange(end.year,end.month)[1]
    prev_end=start-timedelta(days=1) if start>date.min else None
    prev_start=(prev_end.replace(day=1) if full else prev_end-timedelta(days=(end-start).days)) if prev_end and (full or (prev_end-date.min).days>=(end-start).days) else None
    prior=records(prev_start,prev_end,site) if covered and prev_start and START<=prev_start<=prev_end<=END else []
    prev_tons=round(sum(r["tons"] for r in prior),2) if prior else None
    earned=present*780 if covered and full else None
    fixed=head*1800 if earned is not None else None
    ot=ot_days*390 if earned is not None else None
    gross=earned+fixed+ot if earned is not None else None
    deductions=round(gross*.075,2) if gross is not None else None
    net=round(gross-deductions,2) if gross is not None else None
    alerts=[]
    if site=="Demo Office": alerts.append("No manufacturing fixture is defined for Demo Office. Select a demo plant or existing demo records.")
    elif not covered: alerts.append("Complete fictional sample covers October–December 2026 only. Choose dates within that period.")
    if covered:
        if targets and tons<targets: alerts.append("Output is below total scheduled machine targets; review machine-day performance.")
        if absent: alerts.append(f"{absent} fictional absent person-days; review scheduled workforce coverage.")
        if prior: alerts.append("Production comparison includes different scheduled day counts; compare daily averages as well as totals.")
        if not full: alerts.append("Fictional monthly payroll is available only for a full calendar month.")
    return dict(dataset="complete",dataset_label="Complete fictional sample",start=str(start),end=str(end),site=site,
        tons=tons,headcount=head if covered else 0,manpower_entries=people,tons_per_entry=round(tons/people,2) if people else None,
        production_days=len(days),payroll_status="Approved" if gross is not None else "Unavailable",
        gross=gross,earned=earned,fixed=fixed,deductions=deductions,net=net,ot=ot,
        payroll_per_recorded_ton=round(gross/tons,2) if gross is not None and tons else None,
        paid_days=present if covered else None,ot_days=ot_days if covered else None,machines=rows,alerts=alerts,
        scheduled_days=len(days) if covered else None,scheduled_person_days=scheduled if covered else None,
        present_person_days=present if covered else None,absent_person_days=absent if covered else None,
        absenteeism=ratio(absent,scheduled),attendance_rate=ratio(present,scheduled),
        manpower_coverage=ratio(people,standard),target_achievement=ratio(tons,targets),
        previous_start=str(prev_start) if prior else None,previous_end=str(prev_end) if prior else None,
        previous_tons=prev_tons,previous_days=len({r["day"] for r in prior}) if prior else None,
        production_change=ratio(tons-prev_tons,prev_tons) if prev_tons else None,
        daily_average=round(tons/len(days),2) if days else None,
        previous_daily_average=round(prev_tons/len({r["day"] for r in prior}),2) if prior else None)
