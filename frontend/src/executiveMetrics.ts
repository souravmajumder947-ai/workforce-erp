export type Machine={day:string;site:string;machine:string;tons:number;people:number;target:number|null;standard_people:number|null}
export function calendarDays(from:string,to:string):number {
 const a=Date.parse(from+'T00:00:00Z'),b=Date.parse(to+'T00:00:00Z')
 return Number.isFinite(a)&&Number.isFinite(b)&&b>=a?Math.floor((b-a)/86400000)+1:0
}
export function groupProduction(rows:Machine[],key:'day'|'site') {
 const totals=new Map<string,number>()
 for(const m of rows)totals.set(m[key],(totals.get(m[key])??0)+m.tons)
 return [...totals].map(([name,tons])=>({name,tons:Math.round(tons*100)/100})).sort((a,b)=>key==='day'?a.name.localeCompare(b.name):b.tons-a.tons||a.name.localeCompare(b.name))
}
export function machineSummary(rows:Machine[]) {
 const groups=new Map<string,Machine[]>()
 for(const m of rows){const key=JSON.stringify([m.site,m.machine]);groups.set(key,[...(groups.get(key)??[]),m])}
 return [...groups.values()].map(rs=>{
  const tons=rs.reduce((n,m)=>n+m.tons,0),people=rs.reduce((n,m)=>n+m.people,0)
  const target=rs.every(m=>m.target!==null&&m.target>0)?rs.reduce((n,m)=>n+(m.target??0),0):null
  return {site:rs[0].site,machine:rs[0].machine,tons,people,days:new Set(rs.map(m=>m.day)).size,tonsPerEntry:people>0?tons/people:null,target,ratio:target!==null&&target>0?tons/target*100:null}
 }).sort((a,b)=>b.tons-a.tons||a.site.localeCompare(b.site)||a.machine.localeCompare(b.machine))
}
