import {useEffect,useState} from "react";
import type {CaseCreate} from "@/types";
import type {Trial,Turn} from "./trial";
import type {Moot} from "./moot";
import type {Go,Screen} from "./Workspace";
import MootEditor from "./MootEditor";
import MessageBubble from "./MessageBubble";
import Icon from "./Icon";
import {Analysis,Outcome} from "./Review";

const measures=["legal_validity","logical_coherence","precedent_support"] as const;
function Scores({turn}:{turn?:Turn}){
  return <>{measures.map((m,i)=><div className="metric" key={m}><h4>{["Legal validity","Coherence","Precedent"][i]}</h4>
    {(["prosecution","defence"] as const).map(side=><div key={side} className={side}>
      <span aria-label={side} title={side}><i style={{width:10*(turn?.scores?.[side][m]??0)+"%"}}/></span>
      <small>{turn?.scores?.[side][m]??"–"}/10</small></div>)}</div>)}</>;
}
export default function DebateView({page,go,info,trial,moot,demo,archived}:{
  page:Screen;go:Go;info:CaseCreate;trial:Trial;moot:Moot;demo:boolean;archived:boolean
}){
  const [left,showLeft]=useState(true),[right,showRight]=useState(true);
  const [selected,select]=useState(0),[step,play]=useState(6),[playing,toggle]=useState(false);
  const [chosen,choose]=useState<Turn>();
  const {turns,verdict}=trial;
  const current=demo?Math.ceil(step/3):Math.min(3,trial.round);
  const round=selected||current;
  const visible=demo?turns.slice(0,selected?selected*3:step):turns;
  const recent=visible.filter(t=>t.round<=round);
  const judge=recent.findLast(t=>t.role==="Judge");
  const ticket=moot.ticket;
  const problem=trial.error||moot.error;
  const status=ticket?.session.next_turn??(turns.length===9?"verdict":["prosecution","defence","judge"][turns.length%3]);
  const active=moot.human&&!!ticket;
  useEffect(()=>{
    if(!playing||!demo||page!=="court")return;
    const timer=setTimeout(()=>{if(step>=9){toggle(false);go("verdict");}else play(step+1);},3500);
    return ()=>clearTimeout(timer);
  },[playing,step,demo,page,go]);
  if(page==="editor"&&active)return <section className="inner">
    <button className="bare" onClick={()=>go("court")}>← Courtroom</button>
    <div className="tools"><h1>Your submission</h1><span className={"tag "+ticket.session.side}>You · {ticket.session.side}</span></div>
    <p>{info.title} · Moot Court · {ticket.session.level}</p>
    <MootEditor moot={moot} close={()=>go("court")}/></section>;
  if(page==="verdict"&&verdict)return <Outcome go={go} title={info.title} trial={trial} session={ticket?.session}/>;
  if(page==="map"||page==="evidence")return <Analysis key={page} map={page==="map"} info={info} trial={trial} go={go} round={round} select={select}/>;
  if(page==="transcript")return <section className="inner prose"><button className="bare" onClick={()=>go("court")}>← Courtroom</button>
    <h1>Trial transcript</h1><p>{info.title}</p>{!turns.length&&<p>Waiting for the first verified submission.</p>}
    {turns.map((t,i)=><MessageBubble key={i} turn={t}/>)}{verdict&&<button className="primary" onClick={()=>go("verdict")}>Read verdict →</button>}</section>;
  return <section className="court">
    <div className="between courtTitle"><div className="tools"><h2>{info.title}</h2>
      <span className="eyebrow green">● {demo?"Sample trial":verdict?"Complete":problem||archived?"Paused":active?"Your turn":"Live trial"}</span></div>
      <div className="switch">{[1,2,3].map(n=><button key={n} disabled={!demo&&n>current} aria-pressed={round===n}
        onClick={()=>{toggle(false);if(demo)play(n*3);select(n===current||demo?0:n);}}>Round {n}</button>)}
        <button disabled={!verdict} onClick={()=>go("verdict")}>Verdict</button></div>
    </div>
    <div className="stage" style={{gridTemplateColumns:(left?"minmax(0,1fr) ":"")+"minmax(0,2.85fr)"+(right?" minmax(0,1fr)":"")}}>
      {left&&<aside className="paper rail"><button className="railTitle bare" aria-label="Collapse case file" onClick={()=>showLeft(false)}><Icon name="file"/>Case file <span>⌃</span></button>
        <div className="eyebrow">Facts</div><p>{info.facts}</p>
        <div className="eyebrow">Legal question</div><p>{info.legal_question}</p>
        <div className="eyebrow">Applicable law</div>{info.applicable_laws.map((x,i)=><p key={i} className="withIcon"><Icon name="scales"/>{x}</p>)}
        <small>{info.jurisdiction}</small></aside>}
      <div className="bench">
        <div className="scene" role="img" aria-label="Judge and two advocates in a sunlit Indian courtroom"/>
        <div className="arguments">{(["Prosecution","Defence"] as const).map(role=>{
          const t=recent.findLast(t=>t.role===role);
          return <button className={"paper "+role} key={role} disabled={!t} onClick={()=>{toggle(false);choose(t);}}>
            <span className="eyebrow"><Icon name="scales"/>{role}{t&&t.round!==round?" · R"+t.round:""}</span>
            <span key={t?.round} className="excerpt">{t?<><strong>{t.text.match(/Conclusion — (.+)/)?.[1]??t.text.split(". ")[0]}</strong>
              <span>{t.text.match(/Application — (.+)/)?.[1]??t.text.split(". ").slice(1).join(". ")}</span></>:"Awaiting submission…"}</span>
          </button>;
        })}</div>
      </div>
      {right&&<aside className="paper rail"><button className="railTitle bare" aria-label="Collapse scores" onClick={()=>showRight(false)}><Icon name="score"/>{judge?"Round "+judge.round+" scores":"Scores"} <span>⌃</span></button>
        <Scores turn={judge}/><div className="eyebrow">Judge’s note</div>
        <button className="bare note" disabled={!judge} onClick={()=>choose(judge)}>{judge?.questions?.[0]??judge?.text??"Awaiting evaluation."}</button></aside>}
    </div>
    {problem&&<p role="alert">{problem} {ticket&&!active&&<button disabled={moot.busy} onClick={()=>void moot.submit()}>Retry</button>}</p>}
    <div className="dock">
      {!left&&<button onClick={()=>showLeft(true)}>Show case file</button>}{!right&&<button onClick={()=>showRight(true)}>Show scores</button>}
      <button onClick={()=>go("transcript")}><Icon name="transcript"/>Transcript</button>
      <button onClick={()=>go("evidence")}><Icon name="layers"/>Evidence</button>
      <button onClick={()=>go("map")}><Icon name="file"/>Argument map</button>
      {demo?<button className="primary" onClick={()=>{select(0);if(step>=9)play(1);toggle(!playing);}}>{playing?"Pause":"Play demo"}</button>:
        verdict?<button className="primary" onClick={()=>go("verdict")}>Read verdict →</button>:
        active?<button className="primary" onClick={()=>{select(0);go("editor");}}>Argue · {ticket.session.side} →</button>:
        !problem&&!archived&&<span role="status">Preparing {status}…</span>}
      {selected>0&&<button onClick={()=>select(0)}>Latest round</button>}
    </div>
    {chosen&&<dialog ref={node=>{if(node&&!node.open)node.showModal();}} onCancel={()=>choose(undefined)}>
      <button className="bare" onClick={()=>choose(undefined)}>Close ×</button><MessageBubble turn={chosen}/></dialog>}
  </section>;
}
