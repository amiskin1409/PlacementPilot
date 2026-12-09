import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

type Fields = Record<string,string[]>
type Profile = {raw:string,sections:Fields}
type Workspace = {email:string,profile:Partial<Profile>,items:{id:string,title:string}[],role:string,sample:string}
type Row = {skill:string,points:number,excerpt:string,source:string,why:string,decision:{kind?:string,detail?:string}}
type Analysis = {id:string,title:string,kind:string,revision:number,target:Fields,notice:string,approved:string[],report:{required:Row[],preferred:Row[],required_score:number|null,preferred_score:number|null},proposals:{key:string,label:string,before:string,after:string}[]}

async function api(path:string, method='GET', body?:unknown){
  const multipart=body instanceof FormData
  const res=await fetch('/api/'+path,{method,headers:body&&!multipart?{'Content-Type':'application/json'}:{},body:multipart?body:body?JSON.stringify(body):undefined})
  if(!res.ok){
    const msg=await res.json().catch(()=>({}))
    throw new Error(typeof msg.detail==='string'?msg.detail:'Check the form fields and try again.')
  }
  return res.json()
}
function Editor({fields,onChange}:{fields:Fields,onChange:(v:Fields)=>void}){
  return <div className="fields">{Object.entries(fields).map(([key,lines])=><label key={key}>{key}<textarea value={lines.join('\n')} onChange={e=>onChange({...fields,[key]:e.target.value.split('\n')})}/></label>)}</div>
}
function Skill({row,onSave}:{row:Row,onSave:(kind:string,detail:string)=>void}){
  const [kind,setKind]=useState(row.decision.kind||'unresolved')
  const [detail,setDetail]=useState(row.decision.detail||'')
  return <article className="skill"><div className="row"><strong>{row.skill}</strong><span className={'tag p'+Math.floor(row.points*2)}>{row.points===1?'Demonstrated':row.points?'Claimed':'Missing'} · {row.points}/1</span></div>
    {row.excerpt&&<blockquote>{row.excerpt}<cite>{row.source}</cite></blockquote>}<p>{row.why}</p>
    {(row.points<1||row.decision.kind)&&<details><summary>{row.decision.kind==='learning'?'Learning need saved':row.decision.kind==='confirmed'?'Review confirmation':row.decision.kind==='unresolved'?'Left unresolved':'Review evidence'}</summary>
    <label>Where have you used {row.skill} to deliver something?<select value={kind} onChange={e=>setKind(e.target.value)}><option value="unresolved">Leave unresolved</option><option value="confirmed">Confirm experience</option><option value="learning">Mark as a learning need</option></select></label>
    {kind==='confirmed'&&<label>Describe what you did using {row.skill}<textarea value={detail} onChange={e=>setDetail(e.target.value)}/></label>}<button onClick={()=>onSave(kind,detail)}>Save decision</button></details>}
  </article>
}
function App(){
  const [w,W]=useState<Workspace|null>(null),[page,P]=useState('Home'),[a,A]=useState<Analysis|null>(null)
  const [loading,L]=useState(true),[busy,B]=useState(false),[error,E]=useState(''),[note,N]=useState('')
  const [register,R]=useState(false),[email,M]=useState(''),[password,Q]=useState('')
  const [raw,U]=useState(''),[sections,S]=useState<Fields|null>(null)
  const [notice,J]=useState(''),[target,T]=useState<Fields|null>(null),[title,H]=useState(''),[kind,K]=useState('Placement notice')
  function init(ws:Workspace){W(ws);U(ws.profile.raw||'');S(ws.profile.sections||null)}
  useEffect(()=>{fetch('/api/workspace').then(async res=>{if(res.ok)init(await res.json());else if(res.status!==401)E('Workspace unavailable. Check the API and database.')}).catch(()=>E('Cannot reach the API.')).finally(()=>L(false))},[])
  async function run(fn:()=>Promise<void>){if(busy)return;B(true);E('');N('');try{await fn()}catch(e){E(e instanceof Error?e.message:'Request failed.')}finally{B(false)}}
  function go(p:string){P(p);E('');N('')}
  async function open(id:string){A(await api('analyses/'+id));go('Evidence')}
  async function change(data:Record<string,unknown>){if(a)A(await api('analyses/'+a.id,'PATCH',{...data,revision:a.revision}))}
  const logo=<div className="brand"><span aria-hidden="true">↗</span> PlacementPilot</div>
  if(loading)return <main>Opening workspace…</main>
  if(!w)return <div className="auth"><section className="intro">{logo}<div><p className="eyebrow">STUDENT WORKSPACE</p><h1>Prepare with<br/>evidence.</h1><p>Match your résumé to a placement opportunity and show the work behind each skill.</p></div></section>
    <form onSubmit={e=>{e.preventDefault();run(async()=>{await api('auth/'+(register?'register':'login'),'POST',{email,password});init(await api('workspace'));Q('');go('Home')})}}>
    <h2>{register?'Create your workspace':'Welcome back'}</h2><label>Email<input type="email" autoComplete="email" required value={email} onChange={e=>M(e.target.value)}/></label><label>Password<input type="password" minLength={10} maxLength={128} required autoComplete={register?'new-password':'current-password'} value={password} onChange={e=>Q(e.target.value)}/></label>
    {register&&<small>Use at least 10 characters.</small>}{error&&<p role="alert">{error}</p>}<button disabled={busy}>{busy?'Please wait…':register?'Create account':'Sign in'}</button><button type="button" className="quiet" onClick={()=>{R(!register);E('')}}>{register?'Use existing account':'Create an account'}</button></form></div>
  const nav=['Home','Master résumé','New target',...(a?['Evidence']:[])]
  return <><header>{logo}<div>{w.email} <button className="quiet" disabled={busy} onClick={()=>run(async()=>{await api('logout','POST');W(null);A(null);S(null);U('');J('');T(null);H('');K('Placement notice');P('Home')})}>Sign out</button></div></header>
    <main><nav>{nav.map(p=><button disabled={busy} className={page===p?'active':'quiet'} onClick={()=>go(p)} key={p}>{p}</button>)}</nav>
    {error&&<p role="alert">{error}</p>}{(note||busy)&&<p role="status">{busy?'Working…':note}</p>}
    <fieldset disabled={busy}><legend className="sr">Student workspace</legend>
    {page==='Home'&&<><p className="eyebrow">MY WORKSPACE</p><h1>Placement preparation</h1><div className="cards"><section><h2>Master résumé</h2><p>{w.profile.raw?'Your reviewed profile is saved.':'Add your education, projects and experience to begin.'}</p><button onClick={()=>go('Master résumé')}>{w.profile.raw?'Review profile':'Add résumé'}</button></section><section><h2>Prepare for a target</h2><p>Compare your evidence with a placement notice or the Java backend role template.</p><button onClick={()=>go('New target')}>Choose target</button></section></div><h2>Saved analyses</h2>{!w.items.length&&<p>Your analyses will appear here once you review a target.</p>}{w.items.map(i=><button className="item" key={i.id} onClick={()=>run(()=>open(i.id))}>{i.title}<span>Open →</span></button>)}</>}
    {page==='Master résumé'&&<><h1>Master résumé</h1><label>Upload a text-based PDF or DOCX<input type="file" accept=".pdf,.docx" onChange={e=>{const f=e.target.files?.[0];if(f)run(async()=>{const data=new FormData();data.append('file',f);const result=await api('upload','POST',data);U(result.raw);S(result.sections)})}}/></label><label>Original résumé text<textarea rows={9} value={raw} onChange={e=>{U(e.target.value);S(null)}}/></label><button disabled={!raw.trim()} onClick={()=>run(async()=>S(await api('parse/resume','POST',{raw})))}>Extract sections</button>
    {sections&&<section><h2>Review extracted sections</h2><p>Correct any misplaced lines before saving. Keep one excerpt per line.</p><Editor fields={sections} onChange={S}/><button onClick={()=>run(async()=>{await api('profile','PUT',{raw,sections});W(await api('workspace'));N('Master résumé saved.')})}>Save master résumé</button></section>}</>}
    {page==='New target'&&<><h1>Choose your target</h1><label>Target type<select value={kind} onChange={e=>{const v=e.target.value;K(v);J(v==='Role template'?w.role:'');H(v==='Role template'?'Java backend preparation':'');T(null)}}><option>Placement notice</option><option>Role template</option></select></label>
    {kind==='Placement notice'&&<button className="quiet" onClick={()=>{J(w.sample);H('Java Backend Internship · Demo');T(null)}}>Use demo internship</button>}
    <label>Target name<input value={title} onChange={e=>H(e.target.value)}/></label><label>{kind} text<textarea rows={7} value={notice} onChange={e=>{J(e.target.value);T(null)}}/></label>
    <button disabled={!notice.trim()} onClick={()=>run(async()=>T(await api('parse/target','POST',{raw:notice})))}>Extract requirements</button>
    {target&&<section><h2>Review requirements</h2><p>Edit one skill or condition per line. Add any requirements the parser missed.</p><Editor fields={target} onChange={T}/>{!target.required.some(x=>x.trim())&&<p>No required skills found. Review the notice. The required score will be unavailable.</p>}
    <button disabled={!title.trim()} onClick={()=>run(async()=>{const result=await api('analyses','POST',{raw:notice,title,kind,target});A(result);W(await api('workspace'));go('Evidence')})}>Save and compare</button></section>}</>}
    {page==='Evidence'&&a&&<><p className="eyebrow">{a.kind}</p><h1>{a.title}</h1><div className="cards metrics">{(['required','preferred'] as const).map(g=><section key={g}><small>{g} skill coverage</small><strong>{a.report[g+'_score' as 'required_score']??'—'}{a.report[g+'_score' as 'required_score']!==null?'%':''}</strong></section>)}</div>
    <p>Each demonstrated skill earns 1 point. A claim earns ½ point. Coverage is the points earned divided by distinct skills.</p>
    <details><summary>Target details and eligibility</summary>{(['responsibilities','eligibility','deadlines'] as const).map(k=><div key={k}><h3>{k}</h3>{a.target[k].filter(Boolean).length?a.target[k].filter(Boolean).map((s,i)=><p key={i}>{s}{k==='eligibility'?' · Eligibility unknown':''}</p>):<p>Unknown</p>}</div>)}<pre>{a.notice}</pre></details>
    {(['required','preferred'] as const).map(g=><section key={g}><h2>{g==='required'?'Required':'Preferred'} skills</h2>{!a.report[g].length&&<p>No {g} skills identified. Review the notice in New target to create a corrected version.</p>}{a.report[g].map(row=><Skill key={a.id+row.skill+JSON.stringify(row.decision)} row={row} onSave={(kind,detail)=>run(()=>change({action:'decision',key:row.skill,kind,detail}))}/>)}</section>)}
    <section><h2>Tailored résumé</h2><p>Approve the changes you want in this target’s PDF. Your master profile stays available for future targets.</p>{!a.proposals.length&&<p>No edits suggested from the current evidence.</p>}{a.proposals.map(p=><article className="skill" key={p.key}><strong>{p.label}</strong><div className="compare"><div><small>Original</small><pre>{p.before||'No supporting statement'}</pre></div><div><small>Proposed</small><pre>{p.after}</pre></div></div><label className="check"><input type="checkbox" checked={a.approved.includes(p.key)} onChange={e=>run(()=>change({action:'approval',key:p.key,enabled:e.target.checked}))}/>Include this edit</label></article>)}<a className="button" href={'/api/analyses/'+a.id+'/pdf'}>Download résumé PDF</a></section></>}
    </fieldset></main></>
}
createRoot(document.getElementById('root')!).render(<App/>)
