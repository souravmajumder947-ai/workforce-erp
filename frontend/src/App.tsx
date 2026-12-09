
import { useState } from 'react'
import { motion } from 'framer-motion'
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

function App() {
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
                {metrics.map((item, index) => (
                  <motion.div
                    key={item.label}
                    className="glass kpi-card"
                    whileHover={{ y: -6, scale: 1.02 }}
                    initial={{ opacity: 0, y: 15 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.08 }}
                  >
                    <div className="kpi-icon"
                      style={{ color: item.color }}>
                      <item.icon size={25} />
                    </div>
                    <p>{item.label}</p>
                    <h2>{item.value}</h2>
                    <span className="trend">
                      <TrendingUp size={15} />
                      Fictional sample KPI
                    </span>
                  </motion.div>
                ))}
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