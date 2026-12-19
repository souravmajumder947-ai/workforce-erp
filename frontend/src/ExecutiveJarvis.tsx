import {useEffect,useState} from 'react'
import {answerQuestion,datasetName} from './executiveIntelligence'
import type {Dataset,Scope,Snapshot} from './executiveIntelligence'
import './command.css'
export default function ExecutiveJarvis({token,role,from,to,plant,dataset,setDataset}:{token:string;role:string;from:string;to:string;plant:string;dataset:Dataset;setDataset:(d:Dataset)=>void}){
 const scope:Scope={from,to,plant,dataset}
 const query=new URLSearchParams({start:from,end:to,site:plant,dataset}).toString()
 const [question,setQuestion]=useState(''),[result,setResult]=useState<{query:string;text:string}|null>(null),[busy,setBusy]=useState(false)
 const [request,setRequest]=useState<{q:string;id:number;query:string}|null>(null)
 useEffect(()=>{setRequest(null);setResult(null);setBusy(false)},[query,token])
 useEffect(()=>{if(!request||request.query!==query)return
  const c=new AbortController();setBusy(true);setResult(null)
  fetch('http://127.0.0.1:8000/v11/executive?'+query,{headers:{Authorization:'Bearer '+token},signal:c.signal}).then(r=>{if(!r.ok)throw Error('Executive API '+r.status);return r.json() as Promise<Snapshot>}).then(d=>{if(!c.signal.aborted)setResult({query,text:answerQuestion(request.q,d,scope,role)})}).catch(e=>{if(!c.signal.aborted)setResult({query,text:'Unable to load selected data: '+String(e)})}).finally(()=>{if(!c.signal.aborted)setBusy(false)})
  return()=>c.abort()
 },[request,query,token,role])
 const ask=(q:string)=>{if(q.trim())setRequest({q:q.trim(),id:Date.now(),query})}
 return <section className="glass panel executive-jarvis"><h2>JARVIS · Executive Intelligence V14.2</h2><p className="executive-jarvis-scope">{from} — {to} · {plant} · {datasetName(dataset)}</p><label className="executive-source">JARVIS data source <select value={dataset} onChange={e=>setDataset(e.target.value as Dataset)}><option value="complete">Complete fictional sample</option><option value="recorded">Existing demo records</option></select></label><p>Answers follow the current ERP filters. Rule-based demo intelligence; no external AI service or individual salary access.</p><div className="module-toolbar executive-jarvis-queries">{['Production summary','Active workforce','Attendance','Machine performance','Period comparison','Recommendations',...(role==='Admin'?['Payroll summary']:[])].map(q=><button key={q} className="primary-button" disabled={busy} onClick={()=>ask(q)}>{q}</button>)}</div><form className="module-toolbar executive-jarvis-form" onSubmit={e=>{e.preventDefault();ask(question)}}><input aria-label="Ask JARVIS about selected data" placeholder="Ask about selected production or workforce" value={question} onChange={e=>setQuestion(e.target.value)}/><button className="primary-button" disabled={busy||!question.trim()} type="submit">Ask JARVIS</button></form><div className="executive-jarvis-answer" role="status" aria-live="polite">{busy?'Checking selected records…':result?.query===query?result.text:'Choose a query to analyze this selection.'}</div></section>
}
