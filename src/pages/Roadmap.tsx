import { useEffect, useState } from 'react'
import type { Plan, Role, RoadmapStep } from '../api'
import { api } from '../api'
import { Panel, Loading, ErrorNote } from '../components'

export default function RoadmapPage({analysisId,roleId,go,practice}:{
  analysisId:string|null; roles:Role[]; roleId:string; go:(path:string)=>void; practice:(topic:string)=>void
}){
  const [history,setHistory]=useState<Plan[]>([])
  const [index,setIndex]=useState(0)
  const [days,setDays]=useState(14)
  const [hours,setHours]=useState(10)
  const [period,setPeriod]=useState('week')
  const [deadline,setDeadline]=useState('')
  const [optional,setOptional]=useState(true)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const plan=history[index]
  const today=new Date().toLocaleDateString('en-CA')
  useEffect(()=>{
    let live=true
    setHistory([]);setIndex(0)
    if(!analysisId)return
    setBusy(true)
    api<Plan[]>('roadmaps?analysis='+analysisId).then(plans=>{
      if(!live)return
      setHistory(plans)
      const p=plans[0]
      setDays(p?.preferences?.days??14);setHours(p?.preferences?.hours??10)
      setPeriod(p?.preferences?.period??'week');setDeadline(p?.target_date??'');setOptional(p?.preferences?.include_optional??true)
    }).catch(e=>live&&setError(e.message)).finally(()=>live&&setBusy(false))
    return ()=>{live=false}
  },[analysisId])
  async function run(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  async function generate(){
    const next=await api<Plan>('analyses/'+analysisId+'/roadmap','POST',{role:roleId,strategy:plan?.strategy||'Mandatory first',
      preferences:{...plan?.preferences,days,hours,period,deadline:deadline||null,include_optional:optional,utc_offset:-new Date().getTimezoneOffset()}})
    setHistory([next,...history]);setIndex(0)
  }
  function update(s:RoadmapStep,change:object){void run(async()=>{
    const next=await api<Plan>('roadmaps/'+plan.id,'PATCH',{step_id:s.id,status:s.status,revision:plan.revision,...change})
    setHistory([next,...history.slice(1)])
  })}
  if(!analysisId)return <Panel title="Choose a target first"><button onClick={()=>go('Prepare')}>Open Prepare</button></Panel>
  const active=plan?.steps.filter(s=>!['done','skipped'].includes(s.status))||[]
  const todayTasks=plan?.timeline?.filter(t=>t.date===today && active.some(s=>s.id===t.activity))||[]
  return <div className="stack preparation-plan"><header className="page-head"><div><h1>{plan?.role_name||'Learning roadmap'}</h1>
    <p>Study schedule for this saved target</p></div><button className="quiet" onClick={()=>go('Analysis')}>Back to analysis</button></header>
    <ErrorNote error={error}/>{busy&&<Loading label="Updating roadmap…"/>}
    <Panel title="Schedule settings"><form onSubmit={e=>{e.preventDefault();void run(generate)}}><fieldset disabled={busy||index!==0}><div className="form-grid">
      <label>Study days<input list="durations" type="number" required min="0" max="730" value={days} onChange={e=>setDays(Number(e.target.value))}/><datalist id="durations">{[7,14,30,60].map(n=><option key={n}>{n}</option>)}</datalist></label>
      <label>Study hours<input type="number" min="0" step="any" max={period==='day'?24:168} required value={hours} onChange={e=>setHours(Number(e.target.value))}/></label>
      <label>Per<select value={period} onChange={e=>setPeriod(e.target.value)}><option value="week">Week</option><option value="day">Day</option></select></label>
      <label>Placement deadline<input type="date" value={deadline} onChange={e=>setDeadline(e.target.value)}/></label></div>
      <label><input type="checkbox" checked={optional} onChange={e=>setOptional(e.target.checked)}/>Include optional goals</label>
      <button>{plan?'Recalculate future activities':'Generate roadmap'}</button></fieldset></form></Panel>
    {history.length>1&&<label>Roadmap history<select value={index} onChange={e=>setIndex(Number(e.target.value))}>{history.map((p,i)=><option key={p.id} value={i}>{i===0?'Latest':'Earlier'} · {new Date(p.created*1000).toLocaleString()} · {p.steps.length} activities</option>)}</select></label>}
    {plan&&<><Panel title="Today’s activities">{todayTasks.length?todayTasks.map(t=><p key={t.activity}>{t.skill} · {Math.round(t.hours*60)} minutes</p>):<p>No pending activities scheduled today.</p>}
      <p>{plan.progress.done} of {plan.progress.total} activities completed (self-reported) · {active.reduce((a,s)=>a+s.estimated_hours,0)} h remaining · {plan.steps.reduce((a,s)=>a+(s.spent||0),0)} h logged</p>
      <p>Actual readiness {plan.actual??'—'}% · Bundle projection {plan.projected??'—'}% · Deadline {plan.target_date||'Open'}</p>
      <details><summary>Timeline and deferred goals</summary>{plan.timeline?.map(t=><p key={t.date+t.activity}>{t.date} · {t.skill} · {Math.round(t.hours*60)} min</p>)}<p>Deferred · {plan.deferred?.join(', ')||'None'}</p></details>
      {plan.advice.map(a=><p key={a}>{a}</p>)}</Panel>
      <Panel title="Learning activities">{plan.steps.map(s=><details key={s.id}><summary>{s.skill} · {s.category} · {s.status}</summary>
        <p>{s.priority} · {s.state} · {s.estimated_hours} h · {s.reason}</p><p>Prerequisites · {s.dependencies?.join(', ')||'None'}</p>
        <strong>{s.project.title}</strong><p>{s.project.brief}</p><p>{s.project.delivery} {s.checkpoint}</p>
        {s.resources.map(r=><p key={r.title}>{r.url?<a href={r.url} target="_blank" rel="noreferrer">{r.title}</a>:r.title} · {r.url?'External access unverified':'Offline'}</p>)}
        {s.topics?.length?<button onClick={()=>practice(s.topics![0])}>Practice {s.topics[0]}</button>:<p>Self-check the deliverable. Automated grading is unavailable for this activity.</p>}
        <p>Verified practice answers · {Object.entries(s.verified_answers||{}).map(([k,v])=>k+' ('+v+')').join(', ')||'None recorded at generation'}</p>
        <fieldset disabled={busy||index!==0}><label>Status for {s.skill}<select value={s.status} onChange={e=>update(s,{status:e.target.value})}>
        <option value="todo">Not started</option><option value="doing">In progress</option><option value="done">Completed (self-reported)</option><option value="skipped">Skipped</option></select></label>
        <label>Difficulty<select value={s.difficulty||'normal'} onChange={e=>update(s,{difficulty:e.target.value})}><option value="normal">Normal</option><option value="hard">Revisit this topic</option></select></label>
        <label>Hours spent<input type="number" min="0" max="10000" step="any" defaultValue={s.spent||0} onBlur={e=>{if(e.target.validity.valid && +e.target.value!==(s.spent||0))update(s,{spent:+e.target.value})}}/></label></fieldset>
      </details>)}</Panel><button onClick={()=>go('Practice')}>Open practice</button></>}
  </div>
}
