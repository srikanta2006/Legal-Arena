"use client";

import {useEffect,useState} from "react";
import {api} from "./trial";
import {caseHeaders} from "./secureTrial";
import type {Entry} from "./Workspace";
import s from "./Monitor.module.css";

type Timing={samples:number;mean:number|null;p50:number|null;p95:number|null};
type Stats={failed_checks:Record<string,number>;inputs:number|null;outputs:number|null;calls:number;reported:number;tokens:number|null;model_latency:Timing;failed_calls:number;
  retrievals:number;empty:number;authorities:number;chunks:number;retrieval_latency:Timing;retrieval_failures:number;
  retries:number;rejections:number;corrections:number;verifications:number;errors:Record<string,number>};
type Trial={id:string;mode:string;started:string;provider:string;status:string;level?:string;
  models:string[];rounds:number;latency_ms:number|null};
type Report={active:number|null;total:number;truncated:boolean;dropped:number|null;trials:Trial[];models:string[];campaigns:string[];
  request_errors:Record<string,number>;metrics:Stats&{latency:Timing;activity:Record<string,number>;outcomes:Record<string,number>;
  agents:Record<string,Stats&{latency:Timing;failures:number}>;providers:Record<string,Stats>}};
type Point={event:string;timestamp:string;agent?:string;round?:number;model?:string;latency_ms?:number;
  error_code?:string;total_tokens?:number;operation_id:string;parent_operation_id?:string;
  status:string;purpose?:string;retrieval_count?:number;chunks?:number;attempt?:number};
type Trace={events:Point[];total:number;truncated:boolean};

const time=(n?:number|null)=>n==null?"—":n<1000?Math.round(n)+" ms":n<60000?(n/1000).toFixed(1)+" s":(n/60000).toFixed(1)+" min";
const number=(n?:number|null)=>n==null?"—":n.toLocaleString();
const label=(name:string)=>name.replaceAll("_"," ");
const tabs=["Overview","Execution timeline","Agents","Models & retrieval","Reliability"];
const initial={days:"7",mode:"",level:"",provider:"",model:"",status:"",campaign:""};
const url=api+"/api/observability/";

async function query(path:string,headers:HeadersInit,signal:AbortSignal){
  const response=await fetch(url+path,{headers,signal,redirect:"error",cache:"no-store"});
  if(!response.ok){
    const body=await response.json().catch(()=>null);
    throw new Error(body?.error?.message??"Could not read operational records.");
  }
  return response.json();
}

function Numbers({items}:{items:[string,string|number,string][]}){
  return <div className={s.stats}>{items.map(([key,value,note])=><div key={key}>
    <span>{key}</span><strong>{value}</strong><small>{note}</small></div>)}</div>;
}

function Bars({values,units=false}:{values:Record<string,number>;units?:boolean}){
  const max=Math.max(1,...Object.values(values));
  return <div className={s.bars}>{Object.entries(values).map(([name,value])=>
    <div key={name}><span>{label(name)}</span><div><i style={{width:100*value/max+"%"}}/></div>
      <b>{units?time(value):number(value)}</b></div>)}
    {!Object.keys(values).length&&<p>No recorded events.</p>}</div>;
}

function Timeline({trace,trial}:{trace:Trace;trial:Trial}){
  const steps=trace.events.filter(e=>["agent","verdict","assistance"].includes(e.event));
  const max=Math.max(1,...steps.map(e=>e.latency_ms??0));
  return <section className="paper">
    <div className="between"><h2>Trial {trial.id.slice(0,8)}</h2><span>{label(trial.status)}</span></div>
    <p>{trial.provider} · {trial.rounds} rounds · {time(trial.latency_ms)} overall</p>
    {trace.truncated&&<p role="alert">Some operations are unavailable.</p>}
    <div className={s.bars}>{steps.map(e=><div key={e.operation_id}>
      <span>{e.event==="verdict"?"Final verdict":"R"+e.round+" · "+e.agent}</span>
      <div><i style={{width:100*(e.latency_ms??0)/max+"%"}}/></div><b>{time(e.latency_ms)}</b>
    </div>)}</div>
    <h3>Operations · {trace.total}</h3>
    <p>Ordered by event time. Turn durations include their model calls and evidence checks.</p>
    {trace.events.map(e=><div key={e.operation_id} className={s.event}>
      <small>{new Date(e.timestamp).toLocaleTimeString()}</small>
      <span>{label(e.event)}{e.round?" · R"+e.round:""} {e.agent}</span>
      <small>{e.error_code??e.model??e.purpose??e.status}
        {e.attempt?" · attempt "+e.attempt:""}
        {e.total_tokens!=null?" · "+number(e.total_tokens)+" tokens":""}
        {e.retrieval_count!=null?" · "+e.retrieval_count+" authorities / "+e.chunks+" chunks":""}</small>
      <b>{time(e.latency_ms)}</b></div>)}
  </section>;
}

export default function Monitor({entries}:{entries:Entry[]}){
  const [source,choose]=useState(entries[0]?.info.case_id??"operator");
  const [secret,unlock]=useState("");
  const [filters,set]=useState(initial);
  const [page,jump]=useState(0),[tab,show]=useState(0),[refresh,reload]=useState(0);
  const [report,save]=useState<Report>(),[error,fail]=useState("");
  const [id,inspect]=useState(""),[trace,record]=useState<Trace>();
  const operator=source==="operator";
  const session=entries.find(e=>e.info.case_id===source)?.token;
  const ready=operator?!!secret:!!source;
  useEffect(()=>{
    if(!ready)return;
    const controller=new AbortController();
    const {signal}=controller;
    const headers:HeadersInit=operator?{Authorization:"Bearer "+secret}:session?{"X-Moot-Session":session}:
      {"X-Case-ID":source,...caseHeaders(source)};
    async function load(){
      const params=new URLSearchParams({offset:String(page*15)});
      for(const [k,v] of Object.entries(filters))if(v)params.set(k,v);
      try{
        const data:Report=await query("overview?"+params,headers,signal);
        if(signal.aborted)return;
        save(data);fail("");
        if(tab===1&&id&&data.trials.some(t=>t.id===id)){
          const path="trials/"+id;
          const detail:Trace=await query(path,headers,signal);
          while(detail.events.length<detail.total){
            const next:Trace=await query(path+"?offset="+detail.events.length,headers,signal);
            if(!next.events.length)break;
            detail.events.push(...next.events);
          }
          if(!signal.aborted)record(detail);
        }
      }catch(e){
        if(!signal.aborted){save(undefined);fail(e instanceof Error?e.message:"Connection lost.");}
      }
    }
    void load();
    const timer=setInterval(()=>{if(!document.hidden)void load();},30000);
    return ()=>{controller.abort();clearInterval(timer);};
  },[source,session,operator,secret,filters,page,refresh,id,tab,ready]);

  function reset(){
    save(undefined);inspect("");record(undefined);jump(0);fail("");
  }
  const m=report?.metrics;
  const trial=report?.trials.find(t=>t.id===id);
  const options={days:["1","7","30"],mode:["simulation","moot","evaluation"],level:["guided","assisted","expert"],
    provider:["ollama","groq","openai"],model:report?.models??[],status:["completed","abstained","unfinished","failed","timed_out","cancelled"],campaign:report?.campaigns??[]};
  return <section className={"inner "+s.monitor}>
    <div className={"between "+s.heading}><div><div className="eyebrow">LegalArena · Operations</div>
      <h1>System monitor</h1><p>Follow courtroom activity, performance and verification.</p></div>
      <label>Access<select value={source} onChange={e=>{reset();choose(e.target.value);unlock("");set(initial);}}>
        {entries.map((e,i)=><option key={e.info.case_id} value={e.info.case_id}>My trial {i+1} · {e.mode}</option>)}
        <option value="operator">Operator · All trials</option>
      </select></label></div>
    {operator&&report?.active!=null&&<div className="eyebrow">Active inference slots in use / {report.active}</div>}
    {operator&&!secret?<form className={"paper "+s.unlock} onSubmit={e=>{
      e.preventDefault();const form=e.currentTarget;unlock(String(new FormData(form).get("key")).trim());form.reset();
    }}><h2>Operator access</h2>
      <p>Enter the operator credential for system-wide metrics. It stays in memory until you leave this page or lock the monitor.</p>
      <label>Operator credential<input name="key" type="password" autoComplete="off" required/></label>
      <button className="primary">Unlock monitor</button>
      <p>To inspect your own trial, start a case or select one saved in this tab.</p></form>:<>
      <div className={s.filters}>
        {(Object.keys(filters) as (keyof typeof initial)[]).map(k=><label key={k}>{k==="days"?"Period":k}
          <select value={filters[k]} onChange={e=>{reset();set({...filters,[k]:e.target.value});}}>
            {k!=="days"&&<option value="">All</option>}
            {Array.from(new Set([...options[k],filters[k]])).filter(Boolean).map(v=>
              <option key={v} value={v}>{k==="days"?v+" days":k==="campaign"?v.slice(0,10):label(v)}</option>)}
          </select></label>)}
        <button onClick={()=>reload(refresh+1)}>Refresh</button>
        {operator&&<button onClick={()=>{reset();unlock("");}}>Lock</button>}
      </div>
      {error?<p role="alert">{error}</p>:!report||!m?<p role="status">Loading operational records…</p>:<>
        <div className={s.tabs}>{tabs.map((name,i)=><button key={name} aria-pressed={tab===i} onClick={()=>show(i)}>{name}</button>)}</div>
        {(report.truncated||!!report.dropped)&&<p role="alert">Incomplete telemetry. {report.truncated?"Showing the latest 25,000 events. ":""}{report.dropped?report.dropped+" events dropped in this process.":""}</p>}
        <Numbers items={[["Trials",report.total,(m.outcomes.completed??0)+" completed · "+(m.outcomes.abstained??0)+" abstained"],
          ["Median duration",time(m.latency.p50),"P95 "+time(m.latency.p95)+" · n="+m.latency.samples],
          ["Model calls",m.calls,m.retries+" transport retries"],["Reported tokens",number(m.tokens),m.reported+" of "+m.calls+" calls reporting"]]}/>
        {report.total===0&&<p>No trials match this selection. Check the filters or refresh after the next write.</p>}
        {tab===0&&report.total>0&&<article className="paper">
          <h2>Trial activity</h2><p>Starts per active day in UTC</p>
          <div className={s.activity}>{Object.entries(m.activity).sort(([a],[b])=>a.localeCompare(b)).map(([date,count])=>
            <div key={date} title={date+" / "+count+" trials"}><b>{count}</b>
              <i style={{height:72*count/Math.max(1,...Object.values(m.activity))+"px"}}/>
              <small>{date.slice(5)}</small></div>)}</div></article>}
        {tab===0&&<div className={s.grid}><article className="paper"><h2>Trial outcomes</h2>
          <Bars values={m.outcomes}/><p>Unfinished includes paused sessions and runs without a terminal event.</p></article>
          <article className="paper"><h2>Mean turn duration</h2>
            <Bars units values={Object.fromEntries(Object.entries(m.agents).map(([k,a])=>[k,a.latency.mean??0]))}/>
            <p>Judge time includes final verdicts. Human turns measure processing only.</p></article></div>}
        {(tab===0||tab===1)&&<><article className="paper"><h2>Trial history</h2><p>Select an execution to inspect its timeline.</p>
          {report.trials.map(t=><button key={t.id} className={s.row} aria-pressed={t.id===id}
            onClick={()=>{if(id!==t.id)record(undefined);inspect(t.id);show(1);}}>
            <b>{t.id.slice(0,8)}</b><span>{new Date(t.started).toLocaleString()}</span><span>{t.mode} {t.level}</span>
            <span>{t.models.join(", ")||t.provider}</span><span>{label(t.status)}</span><b>{time(t.latency_ms)} →</b></button>)}
          {report.total>15&&<div className="between">{[-1,1].map(n=><button key={n} disabled={n<0?!page:(page+1)*15>=report.total}
            onClick={()=>{jump(page+n);inspect("");record(undefined);}}>{n<0?"Previous":"Next"}</button>)}</div>}
        </article>{tab===1&&trial&&(trace?<Timeline trace={trace} trial={trial}/>:<p>Loading timeline…</p>)}</>}
        {tab===2&&Object.entries(m.agents).map(([name,a])=><article className="paper" key={name}><h2>{name}</h2>
          <Numbers items={[["Mean turn",time(a.latency.mean),a.latency.samples+" turns · "+a.failures+" failed"],
            ["Model calls",a.calls,number(a.tokens)+" reported tokens"],["Retrievals",a.retrievals,a.authorities+" authorities"],
            ["Corrections",a.corrections,a.rejections+" rejected drafts"]]}/></article>)}
        {tab===3&&<><article className="paper"><h2>Legal retrieval</h2><Numbers items={[
          ["Searches",m.retrievals,m.empty+" empty · "+m.retrieval_failures+" failed"],
          ["Mean search",time(m.retrieval_latency.mean),"P95 "+time(m.retrieval_latency.p95)],
          ["Authorities",m.authorities,"Unique within each search"],["Evidence chunks",m.chunks,"Includes expanded passages"]]}/></article>
          {Object.entries(m.providers).map(([name,p])=><article key={name} className="paper"><h2>{name}</h2>
            <p>Reported input tokens {number(p.inputs)} / output tokens {number(p.outputs)}</p><Numbers items={[
            ["Calls",p.calls,p.failed_calls+" failed"],["Mean call",time(p.model_latency.mean),"P95 "+time(p.model_latency.p95)],
            ["Reported tokens",number(p.tokens),p.reported+" calls reporting"],["Retries",p.retries,"Transport only"]]}/></article>)}</>}
        {tab===4&&<><Numbers items={[["Evidence checks",m.verifications,"Verification operations"],["Rejections",m.rejections,"Draft interventions"],
          ["Corrections",m.corrections,"Regeneration attempts"],["Call failures",m.failed_calls,"Includes retried calls"]]}/>
          <div className={s.grid}><article className="paper"><h2>Failed evidence checks</h2><Bars values={m.failed_checks}/></article><article className="paper"><h2>Trial error events</h2><Bars values={m.errors}/>
          <p>One incident may affect several operations.</p></article>{operator&&<article className="paper"><h2>API errors</h2>
            <Bars values={report.request_errors}/><p>System-wide for the selected period.</p></article>}</div></>}
        <small>Refreshes every 30 seconds · Missing values appear as — · Durations exclude unmeasured sessions.</small>
      </>}
    </>}
  </section>;
}
