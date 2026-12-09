import {useState} from 'react'
import type {FormEvent} from 'react'
type Row=Record<string,string|number>
type MD={production:number;previous_production:number;workforce:number;cost_per_ton:number;target:number;machines:Row[]}
const base='http://127.0.0.1:8000'
export default function SecureWorkspace(){
 const [username,setUsername]=useState('admin'),[password,setPassword]=useState('')
 const [token,setToken]=useState(''),[role,setRole]=useState(''),[error,setError]=useState('')
 const [rows,setRows]=useState<Row[]>([]),[md,setMd]=useState<MD|null>(null),[section,setSection]=useState(''),[busy,setBusy]=useState(false)
 const [employee,setEmployee]=useState('')
 async function request(path:string,method='GET',body?:object,auth=token){
  const r=await fetch(base+path,{method,headers:{'Content-Type':'application/json',...(auth?{Authorization:'Bearer '+auth}:{})},...(body?{body:JSON.stringify(body)}:{})})
  if(!r.ok)throw Error('API request failed ('+r.status+')')
  return r.json()
 }
 async function signIn(e:FormEvent){e.preventDefault();setBusy(true);setError('');try{const r=await request('/login','POST',{username,password},'');setToken(r.token);setRole(r.role);setPassword('')}catch(e){setError(String(e))}finally{setBusy(false)}}
 async function load(path:string){setBusy(true);setError('');setRows([]);setMd(null);setSection(path);setEmployee('');try{const data=await request(path);if(path==='/md')setMd(data);else setRows(data)}catch(e){setError(String(e))}finally{setBusy(false)}}
 async function logout(){try{await request('/logout','POST')}catch{ /* local session cleared regardless */ }finally{setToken('');setRole('');setRows([]);setMd(null);setSection('');setError('')}}
 const chosen=rows.find(r=>r.id===employee)||rows[0]
 return <div className="glass panel module-view"><h2>V4 Secure API Workspace</h2><p>Local fictional data only. Existing V3 demo remains public and separate.</p>{!token?<form onSubmit={signIn} className="module-toolbar"><label>Role <select value={username} onChange={e=>setUsername(e.target.value)}><option value="admin">Admin</option><option value="hr">HR</option><option value="md">Management</option></select></label><label>Password <input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="primary-button" disabled={busy}>Sign in</button></form>:<><div className="module-toolbar"><strong>{role}</strong>{(role==='Admin'||role==='HR')&&<><button className="primary-button" disabled={busy} onClick={()=>load('/employees')}>Employee 360°</button><button className="primary-button" disabled={busy} onClick={()=>load('/payroll')}>Payroll</button></>}{(role==='Admin'||role==='Management')&&<button className="primary-button" disabled={busy} onClick={()=>load('/md')}>MD Intelligence</button>}<button className="primary-button" onClick={logout}>Sign out</button></div>
 {md&&<><div className="kpi-grid">{[['Production (T)',md.production],['Previous month (T)',md.previous_production],['Growth (%)',((md.production/md.previous_production-1)*100).toFixed(2)],['Tonnage/person',(md.production/md.workforce).toFixed(2)],['Cost/ton (₹)',md.cost_per_ton],['Target (%)',(md.production/md.target*100).toFixed(2)]].map(([k,v])=><div className="glass panel" key={k}><p>{k}</p><h2>{v}</h2></div>)}</div><RecordTable rows={md.machines}/></>}
 {section==='/employees'&&chosen&&<><select aria-label="Employee" value={String(chosen.id)} onChange={e=>setEmployee(e.target.value)}>{rows.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select><div className="glass panel profile-v3"><div><h2>{chosen.name}</h2><p>{chosen.designation} · Joined {chosen.joining}</p><div className="profile-facts">{Object.entries(chosen).filter(([k])=>!['name','designation','joining'].includes(k)).map(([k,v])=><span key={k}>{k.replaceAll('_',' ')}: {v}</span>)}</div></div></div></>}
 {rows.length>0&&<RecordTable rows={rows}/>}</>}{error&&<p role="alert">{error}</p>}</div>
}
function RecordTable({rows}:{rows:Row[]}){const keys=Object.keys(rows[0]||{});return <div className="table-scroll"><table className="machine-table"><thead><tr>{keys.map(k=><th key={k}>{k.replaceAll('_',' ')}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{keys.map(k=><td key={k}>{r[k]}</td>)}</tr>)}</tbody></table></div>}
