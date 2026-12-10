import {useState,useEffect} from 'react'
type Row=Record<string,string|number>
type MD={production:number;previous_production:number;workforce:number;cost_per_ton:number;target:number;machines:Row[]}
const base='http://127.0.0.1:8000'
export default function SecureWorkspace({token,page,logout}:{token:string;page:string;logout:()=>void}){
 const [rows,setRows]=useState<Row[]>([]),[md,setMd]=useState<MD|null>(null),[error,setError]=useState(''),[employee,setEmployee]=useState('')
 const path=page==='MD Dashboard'?'/md':page==='Employee 360°'?'/employees':page==='Payroll'?'/payroll':'/activity'
 useEffect(()=>{const controller=new AbortController();fetch(base+path,{headers:{Authorization:'Bearer '+token},signal:controller.signal}).then(async r=>{if(r.status===401){logout();return}if(!r.ok)throw Error('API request failed ('+r.status+')');const data=await r.json();if(path==='/md')setMd(data);else setRows(data)}).catch(e=>{if(!controller.signal.aborted)setError(String(e))});return()=>controller.abort()},[path,token,logout])
 const chosen=rows.find(r=>r.id===employee)||rows[0]
 return <div className="glass panel module-view"><h2>{page==='Security Center'?'Session activity log':page+' · API records'}</h2><p>Authenticated fictional records · independent of demo date filters.</p>
 {md&&<><div className="kpi-grid">{[['Production (T)',md.production],['Previous month (T)',md.previous_production],['Growth (%)',((md.production/md.previous_production-1)*100).toFixed(2)],['Tonnage/person',(md.production/md.workforce).toFixed(2)],['Cost/ton (₹)',md.cost_per_ton],['Target (%)',(md.production/md.target*100).toFixed(2)]].map(([k,v])=><div className="glass panel" key={k}><p>{k}</p><h2>{v}</h2></div>)}</div><RecordTable rows={md.machines}/></>}
 {path==='/employees'&&chosen&&<><select aria-label="Employee" value={String(chosen.id)} onChange={e=>setEmployee(e.target.value)}>{rows.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select><div className="glass panel profile-v3"><div><h2>{chosen.name}</h2><p>{chosen.designation} · Joined {chosen.joining}</p><div className="profile-facts">{Object.entries(chosen).filter(([k])=>!['name','designation','joining'].includes(k)).map(([k,v])=><span key={k}>{k.replaceAll('_',' ')}: {v}</span>)}</div></div></div></>}
 {rows.length>0&&<RecordTable rows={rows}/>} {error&&<p role="alert">{error}</p>}</div>
}
function RecordTable({rows}:{rows:Row[]}){const keys=Object.keys(rows[0]||{});return <div className="table-scroll"><table className="machine-table"><thead><tr>{keys.map(k=><th key={k}>{k.replaceAll('_',' ')}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{keys.map(k=><td key={k}>{k==='time'?new Date(String(r[k])).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST':r[k]}</td>)}</tr>)}</tbody></table></div>}
