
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

function App() {
  const [clock,setClock]=useState(new Date())
  const [fullError,setFullError]=useState('')
  useEffect(()=>{const id=setInterval(()=>setClock(new Date()),1000);return ()=>clearInterval(id)},[])
  const [active, setActive] = useState('MD Dashboard')
  const [collapsed, setCollapsed] = useState(false)
  const [plant, setPlant] = useState('All Demo Plants')
  const [jarvis, setJarvis] = useState(false)
  const [notifications, setNotifications] = useState(false)

  const factor = plant === 'Demo Plant A' ? 0.6
    : plant === 'Demo Plant B' ? 0.4 : 1

  const chartData = production.map(item => ({
    ...item,
    output: Math.round(item.output * factor)
  }))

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
              <small>WORKFORCE ERP 2.0</small>
            </div>
          )}
        </div>

        <nav>
          {modules.map(({ name, icon: Icon }) => (
            <button
              key={name}
              title={name}
              className={`nav-item ${active === name ? 'active' : ''}`}
              onClick={() => {
                setActive(name)
                if (name === 'JARVIS AI') setJarvis(true)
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

          <div className="avatar">SM</div>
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
              </select>
              <ChevronDown size={16} />
            </div>
          </div>

          {active === 'MD Dashboard' ? (
            <>
              <div className="kpi-grid">
                {[...metrics.map((m,i)=>({...m,value:i===0?Math.round(2480*factor).toLocaleString('en-IN')+' T':i===1?String(Math.round(240*factor)):m.value})),{label:'Tonnage per person',value:'10.33 T',icon:TrendingUp,color:'#34d399'}].map((item,index)=><TiltCard key={item.label} item={item} index={index}/>)} 
              </div>

              <div className="ring-grid">
                {[{name:'Attendance',v:96,c:'#34d399'},{name:'Efficiency',v:92,c:'#22d3ee'},{name:'Target achievement',v:92,c:'#a78bfa'}].map(r=><div className="glass ring-card" key={r.name}><svg viewBox="0 0 100 100" role="img" aria-label={r.name+' '+r.v+' percent'}><circle cx="50" cy="50" r="39" fill="none" stroke="#ffffff18" strokeWidth="8"/><motion.circle cx="50" cy="50" r="39" fill="none" stroke={r.c} strokeWidth="8" strokeLinecap="round" transform="rotate(-90 50 50)" initial={{pathLength:0}} animate={{pathLength:r.v/100}} transition={{duration:1}}/><text x="50" y="56" textAnchor="middle" fill="#fff" fontSize="20">{r.v}%</text></svg><div><h3>{r.name}</h3><small>Company-wide sample</small></div></div>)}
              </div>
              <div className="dashboard-grid">
                <div className="glass panel">
                  <h3>Production Performance</h3>
                  <p>Daily output · {plant}</p>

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
                  {modules.slice(1, 9).map(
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
            <div className="glass panel">
              <h2>{active}</h2>
              <p>Module interface under development.</p>
              <p>No production database is connected.</p>
              <button className="primary-button"
                onClick={() => setActive('MD Dashboard')}>
                Return to MD Dashboard
              </button>
            </div>
          )}
        </motion.section>

        <footer>
          Reliable ERP 2.0 · Design Preview ·
          Created by Sourav Majumder
        </footer>
      </main>

      {jarvis && (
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
          <p>Welcome, Sourav.</p>
          <p>This is your AI assistant design preview.
            Live AI integration is not enabled yet.</p>
        </motion.div>
      )}

      <motion.button
        className="jarvis-button"
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => setJarvis(!jarvis)}
        aria-label="Open JARVIS">
        <Sparkles size={27} />
      </motion.button>
    </div>
  )
}

export default App