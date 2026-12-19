import type {Machine} from './executiveMetrics'
export type Dataset='complete'|'recorded'
export type Snapshot={dataset?:string;dataset_label?:string;scheduled_days?:number|null;scheduled_person_days?:number|null;present_person_days?:number|null;absent_person_days?:number|null;absenteeism?:number|null;attendance_rate?:number|null;manpower_coverage?:number|null;target_achievement?:number|null;previous_start?:string|null;previous_end?:string|null;previous_tons?:number|null;previous_days?:number|null;production_change?:number|null;daily_average?:number|null;previous_daily_average?:number|null;tons:number;headcount:number;manpower_entries:number;tons_per_entry:number|null;production_days:number;payroll_status:string;gross:number|null;earned:number|null;fixed:number|null;deductions:number|null;net:number|null;ot:number|null;payroll_per_recorded_ton:number|null;paid_days:number|null;ot_days:number|null;machines:Machine[];alerts:string[]}
export const datasetName=(dataset:Dataset)=>dataset==='complete'?'Complete fictional sample':'Existing demo records'
export const fmt=(v:number|null|undefined)=>v==null?'Unavailable':v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})
const pct=(v:number|null|undefined)=>v==null?'Unavailable':fmt(v)+'%'
export type Scope={from:string;to:string;plant:string;dataset:Dataset}
export function recommendations(d:Snapshot):string[]{
 const notes:string[]=[]
 if(!d.machines.length) return ['No production records in this selection. Check date coverage and plant before analyzing results.']
 const missed=d.machines.filter(m=>m.target!=null&&m.target>0&&m.tons<m.target)
 const missing=d.machines.filter(m=>m.target==null||m.target<=0)
 if(missed.length) notes.push('Review '+missed.length+' machine-day records below target; check downtime and material availability before assigning causes.')
 if(missing.length) notes.push('Complete target references for '+missing.length+' machine-day records before reporting achievement.')
 if(d.absent_person_days!=null&&d.absent_person_days>0) notes.push('Review '+fmt(d.absent_person_days)+' absent person-days and verify attendance exceptions with HR.')
 if(d.manpower_coverage!=null&&d.manpower_coverage<100) notes.push('Compare actual and standard machine manpower entries; review staffing gaps before changing allocations.')
 if(d.gross==null) notes.push('Use a full approved or locked payroll month before evaluating payroll cost per tonne.')
 if(d.previous_tons!=null) notes.push('Compare daily averages as well as total tonnes because scheduled day counts can differ.')
 return notes.length?notes:['No exception identified by these checks; continue reviewing source records.']
}
export function answerQuestion(question:string,d:Snapshot,scope:Scope,role:string):string {
 const q=question.trim().toLowerCase()
 if(!q) return 'Choose a suggested query or enter a question.'
 const prefix=datasetName(scope.dataset)+' | '+scope.plant+' | '+scope.from+' — '+scope.to+'\n'
 const reply=(s:string)=>prefix+s
 const namedPlant=['demo plant a','demo plant b','demo office'].find(p=>q.includes(p))
 if(namedPlant&&scope.plant.toLowerCase()!==namedPlant) return reply('Select the requested plant in the ERP filter first. I answer only for the current selection.')
 const months=['january','february','march','april','may','june','july','august','september','october','november','december']
 const month=months.findIndex(m=>new RegExp('\\b'+m+'\\b').test(q))
 const year=q.match(/\b20\d{2}\b/)?.[0]
 if((month>=0&&(scope.from.slice(5,7)!==String(month+1).padStart(2,'0')||scope.to.slice(5,7)!==String(month+1).padStart(2,'0')))||(year&&(scope.from.slice(0,4)!==year||scope.to.slice(0,4)!==year))) return reply('Change the date range to the requested period first. I answer only for the selected dates.')
 if(/\b(salary|payroll|wage|cost|overtime|net pay|gross pay)\b/.test(q)){
  if(role!=='Admin')return reply('Payroll queries are restricted to Admin in JARVIS.')
  if(d.gross==null)return reply('Approved or locked full-month payroll is unavailable. Draft amounts are not shown.')
  return reply('Gross payroll ₹'+fmt(d.gross)+'; overtime ₹'+fmt(d.ot)+'; net payable ₹'+fmt(d.net)+'; payroll per recorded tonne ₹'+fmt(d.payroll_per_recorded_ton)+'. This is payroll cost only, not full manufacturing cost.')
 }
 if(/\b(recommend|recommendation|recommendations|action|actions|alert|alerts|insight|insights|improve|risk|risks)\b/.test(q)) return reply(recommendations(d).join('\n'))
 if(/\b(compare|comparison|previous|growth|change|trend)\b/.test(q)) return reply(d.previous_tons==null?'Comparable prior-period output is unavailable.':'Selected '+fmt(d.tons)+' T vs '+fmt(d.previous_tons)+' T ('+d.previous_start+' — '+d.previous_end+'); change '+pct(d.production_change)+'. Daily averages: '+fmt(d.daily_average)+' T vs '+fmt(d.previous_daily_average)+' T.')
 if(/\b(attendance|absenteeism|absence|absent|present)\b/.test(q))return reply(d.attendance_rate==null?'Scheduled attendance information is unavailable for this source and selection.':'Attendance '+pct(d.attendance_rate)+'; absenteeism '+pct(d.absenteeism)+'; '+fmt(d.present_person_days)+' present / '+fmt(d.scheduled_person_days)+' scheduled person-days; '+fmt(d.absent_person_days)+' absent.')
 if(/\b(machine|machines|target|achievement|coverage|utilization|utilisation)\b/.test(q))return reply(!d.machines.length?'No machine-day records.':'Target achievement '+pct(d.target_achievement)+'; machine manpower coverage '+pct(d.manpower_coverage)+'. Target coverage and machine details are available in the dashboard; missing targets are not zero.')
 if(/\b(workforce|employees|employee|headcount|manpower|people)\b/.test(q))return reply('Active workforce: '+d.headcount+(scope.dataset==='recorded'?' current employees (not historical headcount)':' fictional employees')+'; '+d.manpower_entries+' machine-day manpower entries (not unique employees); '+fmt(d.tons_per_entry)+' T per entry.')
 if(/\b(production|output|tonnage|tons|tonnes)\b/.test(q))return reply(!d.machines.length?'No production records for this selection.':'Total recorded production: '+fmt(d.tons)+' T across '+d.production_days+' recorded dates.')
 return reply('This rule-based assistant supports production, workforce, attendance, machine performance, comparisons, recommendations and Admin aggregate payroll. It cannot answer unrelated questions or retrieve individual records.')
}
