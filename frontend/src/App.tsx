import SalaryStructure from './SalaryStructure'

import { useState, useEffect } from 'react'
import { motion, useMotionValue, useSpring, useReducedMotion } from 'framer-motion'
import {
  LayoutDashboard, Users, UserRound, CalendarDays,
  Wallet, Factory, HardHat, Package, Truck,
  ClipboardCheck, FileBarChart, Sparkles, ShieldCheck,
  Settings, Menu, Bell, TrendingUp, Activity,
  ChevronDown, X
} from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer
} from 'recharts'
import './App.css'
import SecureWorkspace from './SecureWorkspace'
import LoginGate from './LoginGate'
import {CinemaSettings} from './Cinema'
import V6 from './V6'
import V7 from './V7'
import CommandCentre from './CommandCentre'
import AttendanceLab,{LabSummary} from './AttendanceLab'
import PayrollLab,{PayrollLabSummary} from './PayrollLab'
import ExecutiveJarvis from './ExecutiveJarvis'
import type {Dataset} from './executiveIntelligence'
import Operations from './Operations'

const modules = [
  { name: 'MD Dashboard', icon: LayoutDashboard },
  { name: 'Employee 360°', icon: UserRound },
  { name: 'HR Management', icon: Users },
  { name: 'Attendance', icon: CalendarDays },
  { name: 'Payroll', icon: Wallet },
  { name: 'Production', icon: Factory },
  { name: 'Contractors', icon: HardHat },
  { name: 'Reel & RM Stock', icon: Package },
  { name: 'Store & Dispatch', icon: Truck },
  { name: 'Internal Audit', icon: ClipboardCheck },
  { name: 'Reports Center', icon: FileBarChart },
  { name: 'JARVIS AI', icon: Sparkles },
  { name: 'Security Center', icon: ShieldCheck },
  { name: 'Settings', icon: Settings },
]

const production = [
  { day: 'Mon', output: 78 },
  { day: 'Tue', output: 92 },
  { day: 'Wed', output: 85 },
  { day: 'Thu', output: 104 },
  { day: 'Fri', output: 98 },
  { day: 'Sat', output: 110 },
  { day: 'Sun', output: 89 },
]

const metrics = [
  { label: 'Total Production', value: '2,480 T',
    icon: Factory, color: '#22d3ee' },
  { label: 'Total Workforce', value: '240',
    icon: Users, color: '#a78bfa' },
  { label: 'Attendance', value: '96%',
    icon: Activity, color: '#34d399' },
  { label: 'Cost Per Ton', value: '₹1,380',
    icon: Wallet, color: '#60a5fa' },
]

function Counter({ value }: { value: string }) {
  const reduced = useReducedMotion()
  const [shown, setShown] = useState(value)
  useEffect(() => {
    const target = Number(value.replace(/[^0-9.]/g, ''))
    const start = performance.now()
    let id = 0
    const tick = (now: number) => {
      const t = reduced ? 1 : Math.min(1, (now-start)/850)
      const n = target * (1-Math.pow(1-t,3))
      setShown(t===1 ? value : value.replace(/[0-9][0-9,.]*/, n.toLocaleString('en-IN',{maximumFractionDigits:value.includes('.')?2:0})))
      if(t<1) id=requestAnimationFrame(tick)
    }
    id=requestAnimationFrame(tick)
    return ()=>cancelAnimationFrame(id)
  },[value,reduced])
  return <>{shown}</>
}

function TiltCard({item,index}: {item: typeof metrics[number],index:number}) {
  const x=useMotionValue(0), y=useMotionValue(0)
  const rx=useSpring(x), ry=useSpring(y)
  const reduced=useReducedMotion()
  return <motion.div className="glass kpi-card v2-tilt"
    style={{rotateX:rx,rotateY:ry,transformPerspective:900}}
    initial={{opacity:0}} animate={{opacity:1}} transition={{delay:reduced?0:index*.06}}
    onPointerMove={e=>{if(reduced||e.pointerType==='touch')return;const b=e.currentTarget.getBoundingClientRect();x.set((.5-(e.clientY-b.top)/b.height)*12);y.set(((e.clientX-b.left)/b.width-.5)*12)}}
    onPointerLeave={()=>{x.set(0);y.set(0)}}>
    <div className="kpi-icon" style={{color:item.color}}><item.icon size={25}/></div>
    <p>{item.label}</p><h2><Counter value={item.value}/></h2>
    <span className="trend"><TrendingUp size={15}/>Fictional sample KPI</span>
  </motion.div>
}


type DemoRow = { name:string; site:string; date:string; status:string; value:number }
const sites=['Demo Plant A','Demo Plant B','Demo Office']
const catalog: Record<string,{label:string;names:string[];unit:string}> = {
 'Employee 360°':{label:'Monthly salary',names:['Demo Employee A','Demo Employee B','Demo Employee C'],unit:'₹'},
 'HR Management':{label:'Headcount',names:['Operations','Maintenance','Administration'],unit:'people'},
 'Attendance':{label:'Paid days',names:['Demo Employee A','Demo Employee B','Demo Employee C'],unit:'days'},
 'Payroll':{label:'Illustrative net pay',names:['Demo Employee A','Demo Employee B','Demo Employee C'],unit:'₹'},
 'Production':{label:'Output',names:['Corrugator','Printing','Finishing'],unit:'T'},
 'Contractors':{label:'Workers',names:['Vendor A','Vendor B','Vendor C'],unit:'people'},
 'Reel & RM Stock':{label:'Stock',names:['Paper A','Paper B','Paper C'],unit:'T'},
 'Store & Dispatch':{label:'Orders',names:['Dispatch A','Dispatch B','Dispatch C'],unit:'orders'},
 'Internal Audit':{label:'Score',names:['Store','Production','Dispatch'],unit:'%'},
 'Reports Center':{label:'Sample records',names:['Attendance','Payroll','Production'],unit:'rows'},
 'JARVIS AI':{label:'Sample insights',names:['Production','Workforce','Audit'],unit:'items'},
 'Security Center':{label:'Sample sessions',names:['Admin','HR','Management'],unit:'sessions'},
 'Settings':{label:'Sample options',names:['Appearance','Notifications','Access'],unit:'items'}
}
function exportRows(rows:DemoRow[],name:string,label:string,unit:string,format:'csv'|'xls'){
 const data=[['Name','Site','Date','Status',label+' ('+unit+')'],...rows.map(r=>[r.name,r.site,r.date,r.status,String(r.value)])]
 const esc=(v:string)=>v.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]||c))
 const body=format==='csv'?'\uFEFF'+data.map(row=>row.map(v=>'"'+v.replace(/"/g,'""')+'"').join(',')).join('\r\n'):'<html><meta charset="utf-8"><table>'+data.map(row=>'<tr>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</table></html>'
 const url=URL.createObjectURL(new Blob([body],{type:format==='csv'?'text/csv;charset=utf-8':'application/vnd.ms-excel'}))
 const link=document.createElement('a');link.href=url;link.download='fictional-'+name.replace(/[^a-z0-9]+/gi,'-')+'.'+format;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
}
function ModuleView({page,plant,from,to}:{page:string;plant:string;from:string;to:string}){
 const config=catalog[page]
 const [search,setSearch]=useState('')
 const [selected,setSelected]=useState('')
 const [question,setQuestion]=useState('Production summary')
 const [notice,setNotice]=useState(true)
 const [compact,setCompact]=useState(false)
 const [report,setReport]=useState('Production')
 const source=page==='Reports Center'?catalog[report]:config
 const rows=source.names.flatMap((name,i)=>[0,1,2].map(j=>({name,site:sites[i],date:'2026-11-'+String(10+j*7).padStart(2,'0'),status:j===2?'Review':'Ready',value:source.unit==='₹'?30000+i*5000+j*1000:source.unit==='%'?80+i*5+j:12+i*8+j*3}))).filter(r=>(plant==='All Demo Plants'||r.site===plant)&&r.date>=from&&r.date<=to&&r.name.toLowerCase().includes(search.toLowerCase()))
 const chosen=rows.find(r=>r.name===selected)||rows[0]
 return <div className={compact?'module-view compact':'module-view'}>
 <div className="kpi-grid">{[{label:'Sample records',value:rows.length},{label:'Ready',value:rows.filter(r=>r.status==='Ready').length},{label:'Review',value:rows.filter(r=>r.status==='Review').length}].map(m=><div className="glass panel" key={m.label}><p>{m.label}</p><h2><Counter value={String(m.value)}/></h2></div>)}</div>
 {page==='Employee 360°'&&chosen&&<div className="glass panel profile-v3"><div className="profile-avatar"><UserRound size={44}/></div><div><h2>{chosen.name}</h2><p>{chosen.site} · Fictional employee profile</p><div className="profile-facts"><span>Salary: ₹{chosen.value.toLocaleString('en-IN')}</span><span>Attendance: 96% (sample)</span><span>Warning letters: 0 (sample)</span><span>Performance: 88% (sample)</span></div></div></div>}
 {page==='JARVIS AI'&&<div className="glass panel jarvis-command"><Sparkles size={38}/><h2>JARVIS Command Centre</h2><p>Offline scripted demo — no external AI or company data.</p><select value={question} onChange={e=>setQuestion(e.target.value)}>{['Production summary','Attendance summary','Audit summary'].map(q=><option key={q}>{q}</option>)}</select><p role="status">{question==='Production summary'?'Sample monthly production: 2,480 T.':question==='Attendance summary'?'Sample company-wide attendance: 96%.':'Sample audit score: 86%. These are fixed illustrative responses.'}</p></div>}
 {page==='Settings'&&<div className="glass panel"><h3>Session preferences</h3><label><input type="checkbox" checked={notice} onChange={e=>setNotice(e.target.checked)}/> Show demo notices</label><label><input type="checkbox" checked={compact} onChange={e=>setCompact(e.target.checked)}/> Compact table</label>{notice&&<p>Preferences affect this demo module only.</p>}</div>}
 <div className="glass panel"><div className="module-toolbar"><h3>{page==='Reports Center'?'Report preview':page+' records'}</h3>{page==='Reports Center'&&<select value={report} onChange={e=>setReport(e.target.value)}>{['Production','Attendance','Payroll','Internal Audit'].map(v=><option key={v}>{v}</option>)}</select>}<input aria-label="Search sample records" placeholder="Search records" value={search} onChange={e=>setSearch(e.target.value)}/><button className="primary-button" onClick={()=>exportRows(rows,page,source.label,source.unit,'csv')}>CSV</button><button className="primary-button" onClick={()=>exportRows(rows,page,source.label,source.unit,'xls')}>Excel-compatible</button></div>
 <div className="table-scroll"><table className="machine-table"><thead><tr><th>Name</th><th>Site</th><th>Date</th><th>{source.label} ({source.unit})</th><th>Status</th></tr></thead><tbody>{rows.map((r,i)=><tr key={i}><td>{page==='Employee 360°'?<button className="record-link" onClick={()=>setSelected(r.name)}>{r.name}</button>:r.name}</td><td>{r.site}</td><td>{r.date}</td><td>{r.value.toLocaleString('en-IN')}</td><td>{r.status}</td></tr>)}</tbody></table>{!rows.length&&<p>No fictional records in this selection.</p>}</div></div>
 <div className="glass panel"><h3>{source.label} — sample records</h3><ResponsiveContainer width="100%" height={220}><AreaChart data={rows.map((r,i)=>({day:String(i+1),output:r.value}))}><XAxis dataKey="day" stroke="#94a3b8"/><YAxis stroke="#94a3b8"/><Tooltip contentStyle={{background:'#14263d'}}/><Area dataKey="output" stroke="#22d3ee" fill="#22d3ee44"/></AreaChart></ResponsiveContainer></div></div>
}

function AuroraSettings(){const [theme,setTheme]=useState(()=>localStorage.getItem('erp-aurora-theme')||'aurora');const [motionEnabled,setMotionEnabled]=useState(()=>localStorage.getItem('erp-aurora-motion')!=='off');useEffect(()=>{document.documentElement.dataset.auroraTheme=theme;document.documentElement.dataset.auroraMotion=motionEnabled?'on':'off';localStorage.setItem('erp-aurora-theme',theme);localStorage.setItem('erp-aurora-motion',motionEnabled?'on':'off')},[theme,motionEnabled]);return <div className="glass panel aurora-settings"><h2>Appearance & motion</h2><label>Theme <select value={theme} onChange={e=>setTheme(e.target.value)}><option value="aurora">Aurora emerald</option><option value="ocean">Ocean blue</option><option value="violet">Midnight violet</option></select></label><label><input type="checkbox" checked={motionEnabled} onChange={e=>setMotionEnabled(e.target.checked)}/> Enable decorative CSS animations</label><p>Preferences are stored on this browser only. System reduced-motion preferences also apply to scenery.</p></div>}
function Dashboard({token,role,logout}:{token:string;role:string;logout:()=>void}) {
  const allowed=modules.filter(m=>!['Reel & RM Stock','Store & Dispatch','Internal Audit'].includes(m.name)).filter(m=>role==='Admin'||(role==='HR'?['Employee 360°','HR Management','Attendance','Payroll','Settings'].includes(m.name):['MD Dashboard','Production','JARVIS AI','Settings'].includes(m.name)))
  const [from,setFrom]=useState('2026-11-01')
  const [to,setTo]=useState('2026-11-30')
  const [clock,setClock]=useState(new Date())
  const [fullError,setFullError]=useState('')
  useEffect(()=>{const id=setInterval(()=>setClock(new Date()),1000);return ()=>clearInterval(id)},[])
  const [showLegacy,setShowLegacy]=useState(false)
  const [dataset,setDataset]=useState<Dataset>('complete')
  const [active, setActive] = useState(role==='HR'?'Employee 360°':'MD Dashboard')
  const [collapsed, setCollapsed] = useState(false)
  const [plant, setPlant] = useState('All Demo Plants')
  const [jarvis, setJarvis] = useState(false)
  const [notifications, setNotifications] = useState(false)

  const factor = plant === 'Demo Plant A' ? 0.6
    : plant === 'Demo Plant B' ? 0.4 : plant === 'Demo Office' ? 0 : 1

  const chartData = production.map((item,i) => ({...item,day:'2026-11-'+String(10+i).padStart(2,'0'),output:Math.round(item.output*factor)})).filter(item=>item.day>=from&&item.day<=to)

  return (
    <div className="erp-shell">
      <motion.aside
        className="sidebar glass"
        animate={{ width: collapsed ? 76 : 245 }}
      >
        <div className="brand">
          <div className="brand-logo">R</div>
          {!collapsed && (
            <div>
              <strong>RELIABLE</strong>
              <small>WORKFORCE ERP V17.0</small>
            </div>
          )}
        </div>

        <nav>
          {allowed.map(({ name, icon: Icon }) => (
            <button
              key={name}
              title={name}
              className={`nav-item ${active === name ? 'active' : ''}`}
              onClick={() => {
                setActive(name)
                if (name === 'JARVIS AI') setJarvis(false)
              }}
            >
              <Icon size={20} />
              {!collapsed && <span>{name}</span>}
            </button>
          ))}
        </nav>
      </motion.aside>

      <main className="workspace">
        <header className="topbar glass">
          <button className="icon-button"
            onClick={() => setCollapsed(!collapsed)}
            aria-label="Toggle sidebar">
            <Menu size={22} />
          </button>

          <div className="header-title">
            Enterprise Intelligence
          </div>

          <span className="ist-clock">{clock.toLocaleTimeString('en-GB',{timeZone:'Asia/Kolkata'})} IST</span>
          <button className="icon-button" title="Toggle fullscreen" onClick={async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();setFullError('')}catch{setFullError('Fullscreen unavailable in this browser')}}}>⛶</button>
          <span className="demo-status">
            ● DEMO MODE
          </span>

          <button className="icon-button"
            onClick={() => setNotifications(!notifications)}
            aria-label="Notifications">
            <Bell size={21} />
          </button>

          <button className="primary-button" onClick={logout}>Sign out · {role}</button>
        </header>

        {fullError && <p role="status">{fullError}</p>}
        {notifications && (
          <div className="glass panel">
            No live notifications. Demo mode is active.
          </div>
        )}

        <motion.section
          key={active}
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
        >
          <div className="welcome">
            <div>
              <p className="eyebrow">
                RELIABLE PACKAGING INDUSTRIES LIMITED
              </p>
              <h1>{active}</h1>
              <p>Workforce & Manufacturing Intelligence</p>
            </div>

            <div className="plant-select">
              <select value={plant}
                onChange={e => setPlant(e.target.value)}>
                <option>All Demo Plants</option>
                <option>Demo Plant A</option>
                <option>Demo Plant B</option>
                <option>Demo Office</option>
              </select>
              <ChevronDown size={16} />
            </div>
          </div>

          <div className="glass filter-v3"><label>From <input type="date" value={from} onChange={e=>setFrom(e.target.value)}/></label><label>To <input type="date" value={to} onChange={e=>setTo(e.target.value)}/></label><small>MD production uses selected dates and plant; workforce is current</small></div>
          {active === 'Settings' && <><AuroraSettings/><CinemaSettings token={token} role={role}/></>}
          {active === 'Security Center' && <Operations kind="activity" token={token}/>}
          {active === 'Security Center' && <SecureWorkspace key={active} token={token} page={active} logout={logout}/>}
          {role==='Admin'&&active==='Production'&&<Operations kind="machines" token={token}/>}
          {role==='Admin'&&active==='Employee 360°'&&<Operations kind="profiles" token={token}/>}
          {role==='Admin'&&['Contractors','Reel & RM Stock','Store & Dispatch','Internal Audit'].includes(active)&&<Operations key={active} kind={({ 'Contractors':'contractors','Reel & RM Stock':'reels','Store & Dispatch':'dispatch','Internal Audit':'audit'} as Record<string,string>)[active]} token={token}/>}
          {['Payroll','HR Management'].includes(active)&&['Admin','HR'].includes(role)&&<PayrollLab token={token} role={role}/>}
          {['HR Management','Attendance','Payroll'].includes(active)&&['Admin','HR'].includes(role)&&<AttendanceLab token={token} role={role}/>}
          {active==='HR Management'&&['Admin','HR'].includes(role)&&<SalaryStructure token={token}/>}
          {['HR Management','Attendance','Production'].includes(active) && <V6 key={active} page={active} token={token} role={role} from={from} to={to} plant={plant}/>}
          {active==='MD Dashboard'&&<><CommandCentre token={token} from={from} to={to} plant={plant} dataset={dataset} setDataset={setDataset}/><PayrollLabSummary token={token} from={from} to={to} plant={plant}/><LabSummary token={token} from={from} to={to} plant={plant}/></>}
          {['Employee 360°','Payroll','Reports Center','Security Center'].includes(active) && <V7 key={active} page={active} token={token} role={role} from={from} to={to} plant={plant}/>}
          {active==='JARVIS AI'&&<ExecutiveJarvis token={token} role={role} from={from} to={to} plant={plant} dataset={dataset} setDataset={setDataset}/>}
          {active === 'MD Dashboard' && <details><summary>Previous dashboard (optional)</summary><V7 key={active} page={active} token={token} role={role} from={from} to={to} plant={plant}/></details>}
          {active === 'MD Dashboard' && <button className="primary-button" onClick={()=>setShowLegacy(v=>!v)}>{showLegacy?"Hide":"Show"} legacy fictional visual sample</button>}
          {active === 'MD Dashboard' && showLegacy ? (
            <>
              <div className="kpi-grid">
                {[...metrics.map((m,i)=>({...m,value:i===0?Math.round(2480*factor).toLocaleString('en-IN')+' T':i===1?String(Math.round(240*factor)):m.value})),{label:'Tonnage per person',value:factor===0?'0 T':'10.33 T',icon:TrendingUp,color:'#34d399'}].map((item,index)=><TiltCard key={item.label} item={item} index={index}/>)} 
              </div>

              <div className="ring-grid">
                {[{name:'Attendance',v:96,c:'#34d399'},{name:'Efficiency',v:92,c:'#22d3ee'},{name:'Target achievement',v:92,c:'#a78bfa'}].map(r=><div className="glass ring-card" key={r.name}><svg viewBox="0 0 100 100" role="img" aria-label={r.name+' '+r.v+' percent'}><circle cx="50" cy="50" r="39" fill="none" stroke="#ffffff18" strokeWidth="8"/><motion.circle cx="50" cy="50" r="39" fill="none" stroke={r.c} strokeWidth="8" strokeLinecap="round" transform="rotate(-90 50 50)" initial={{pathLength:0}} animate={{pathLength:r.v/100}} transition={{duration:1}}/><text x="50" y="56" textAnchor="middle" fill="#fff" fontSize="20">{r.v}%</text></svg><div><h3>{r.name}</h3><small>Company-wide sample</small></div></div>)}
              </div>
              <div className="dashboard-grid">
                <div className="glass panel">
                  <h3>Production Performance</h3>
                  <p>Daily output · {plant} · selected dates</p><button className="primary-button" onClick={()=>exportRows(chartData.map(r=>({name:'Daily output',site:plant,date:r.day,status:'Sample',value:r.output})),'MD-production','Output','T','csv')}>Export daily CSV</button>

                  <ResponsiveContainer width="100%" height={290}>
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="productionGlow"
                          x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%"
                            stopColor="#22d3ee" stopOpacity={0.6} />
                          <stop offset="100%"
                            stopColor="#22d3ee" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke="#ffffff12"
                        vertical={false} />
                      <XAxis dataKey="day" stroke="#94a3b8" />
                      <YAxis stroke="#94a3b8" />
                      <Tooltip contentStyle={{
                        background: '#14263d',
                        border: '1px solid #38566f',
                        borderRadius: 12
                      }} />
                      <Area type="monotone" dataKey="output"
                        stroke="#22d3ee" strokeWidth={3}
                        fill="url(#productionGlow)" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>

                <div className="glass panel">
                  <h3>Plant Performance</h3>
                  <p>Illustrative efficiency</p>

                  {[
                    { name: 'Demo Plant A', value: 94 },
                    { name: 'Demo Plant B', value: 87 },
                    { name: 'Demo Office', value: 96 }
                  ].map(item => (
                    <div className="plant-row" key={item.name}>
                      <div className="plant-label">
                        <span>{item.name}</span>
                        <strong>{item.value}%</strong>
                      </div>
                      <div className="progress-track">
                        <motion.div
                          className="progress-fill"
                          initial={{ width: 0 }}
                          animate={{ width: `${item.value}%` }}
                          transition={{ duration: 1 }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="glass panel"><h3>Machine-wise production</h3><p>Fictional company-wide monthly output</p><div className="table-scroll"><table className="machine-table"><thead><tr><th>Machine</th><th>Output (T)</th><th>Manpower</th></tr></thead><tbody>{[{name:'Corrugator A',output:1100,people:100},{name:'Corrugator B',output:880,people:85},{name:'Printing',output:500,people:55}].map(m=><tr key={m.name}><td>{m.name}</td><td>{m.output}</td><td>{m.people}</td></tr>)}</tbody></table></div></div>
              <div className="glass panel">
                <h3>Quick Access</h3>
                <div className="quick-grid">
                  {allowed.filter(m=>m.name!=='MD Dashboard').slice(0,8).map(
                    ({ name, icon: Icon }) => (
                      <button className="quick-card"
                        key={name}
                        onClick={() => setActive(name)}>
                        <Icon size={25} />
                        <span>{name}</span>
                      </button>
                    )
                  )}
                </div>
              </div>
            </>
          ) : (
            !["Security Center","Employee 360°","Payroll","HR Management","Attendance","Production","MD Dashboard","Reports Center","JARVIS AI","Contractors","Reel & RM Stock","Store & Dispatch","Internal Audit","Settings"].includes(active) && <ModuleView key={active} page={active} plant={plant} from={from} to={to}/>
          )}
        </motion.section>

        <footer>
          Reliable ERP V17.0 · Executive Intelligence ·
          Created by Sourav Majumder
        </footer>
      </main>

      {jarvis && role!=='HR' && (
        <motion.div className="jarvis-panel glass"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}>
          <div className="jarvis-header">
            <h3>✦ JARVIS AI</h3>
            <button className="icon-button"
              onClick={() => setJarvis(false)}
              aria-label="Close JARVIS">
              <X size={20} />
            </button>
          </div>
          <ExecutiveJarvis token={token} role={role} from={from} to={to} plant={plant} dataset={dataset} setDataset={setDataset}/>
        </motion.div>
      )}

      {role!=='HR'&&<motion.button
        className="jarvis-button"
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => setJarvis(!jarvis)}
        aria-label="Open JARVIS">
        <Sparkles size={27} />
      </motion.button>}
    </div>
  )
}

export default function App(){useEffect(()=>{document.documentElement.dataset.auroraTheme=localStorage.getItem('erp-aurora-theme')||'aurora';document.documentElement.dataset.auroraMotion=localStorage.getItem('erp-aurora-motion')||'on'},[]);return <LoginGate render={(token,role,logout)=><Dashboard token={token} role={role} logout={logout}/>}/>}
