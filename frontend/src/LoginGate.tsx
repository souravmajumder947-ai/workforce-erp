import {useState,useEffect} from 'react'
import './aurora.css'
import type {FormEvent,ReactNode} from 'react'
const base='http://127.0.0.1:8000'
export default function LoginGate({render}:{render:(token:string,role:string,logout:()=>void)=>ReactNode}){
 const [session,setSession]=useState<{token:string;role:string;expires:number}|null>(null)
 const [user,setUser]=useState('admin'),[password,setPassword]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const [welcome,setWelcome]=useState(false)
 useEffect(()=>{if(!welcome)return;const t=setTimeout(()=>setWelcome(false),850);return()=>clearTimeout(t)},[welcome])
 const token=session?.token
 useEffect(()=>{if(!session)return;const id=setTimeout(()=>setSession(null),Math.max(0,session.expires-Date.now()));const check=setInterval(async()=>{try{const r=await fetch(base+'/me',{headers:{Authorization:'Bearer '+session.token}});if(r.status===401)setSession(old=>old?.token===session.token?null:old)}catch{/* local server may be restarting */}},15000);return()=>{clearTimeout(id);clearInterval(check)}},[session])
 function logout(){setSession(null);if(token)void fetch(base+'/logout',{method:'POST',headers:{Authorization:'Bearer '+token}}).catch(()=>{})}
 async function login(e:FormEvent){e.preventDefault();setBusy(true);setError('');try{const r=await fetch(base+'/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password})});if(!r.ok)throw Error(r.status===401?'Invalid demo credentials':r.status===429?'Too many attempts. Wait one minute.':'Login failed');const data=await r.json();setSession({token:data.token,role:data.role,expires:Date.now()+data.expires_in*1000});setPassword('');if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches&&document.documentElement.dataset.auroraMotion!=='off')setWelcome(true)}catch(e){setError(String(e))}finally{setBusy(false)}}
 if(session&&welcome)return <div className="aurora-welcome" role="status"><p>RELIABLE · AURORA</p><h1>Welcome, {session.role}</h1><p>Opening your secure workspace</p></div>
 if(session)return <>{render(session.token,session.role,logout)}</>
 return <main className="v5-login aurora-login"><div className="aurora-scene" aria-hidden="true"><div className="aurora-ribbon"/><div className="aurora-ribbon second"/><div className="aurora-mountains"/><div className="aurora-lake"/></div><section className="glass v5-hero"><div className="brand-logo">R</div><p className="eyebrow">RELIABLE PACKAGING INDUSTRIES LIMITED</p><h1>Workforce intelligence.<br/>One secure workspace.</h1><p>V10 AURORA PREMIUM · Local fictional demonstration</p></section><form className="glass v5-form" onSubmit={login}><h2>Sign in to Reliable ERP</h2><p>Demo accounts only. No production connection.</p><label>Role<select value={user} onChange={e=>setUser(e.target.value)}><option value="admin">Admin</option><option value="hr">HR</option><option value="md">Management</option></select></label><label>Password<input type="password" autoComplete="current-password" minLength={12} required value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="primary-button" disabled={busy}>{busy?'Signing in…':'Sign in'}</button>{error&&<p role="alert">{error}</p>}</form></main>
}
