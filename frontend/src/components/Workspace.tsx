import {useState} from "react";
import type {Case} from "@/types";
import type {Trial} from "./trial";
import Icon from "./Icon";

export type Entry={info:Case; saved:number; mode:string; round:number; status:"In progress"|"Complete"|"Interrupted"; token?:string; snapshot?:Trial};
export type Screen="home"|"workspace"|"library"|"register"|"simulate"|"moot"|"court"|"editor"|"map"|"evidence"|"transcript"|"verdict"|"about"|"evaluations"|"monitor";
export type Go=(screen:Screen)=>void;

export function Header({page,go}:{page:Screen;go:Go}){
  const area=page==="monitor"?"monitor":page==="evaluations"?"evaluations":page==="library"?"library":["workspace","register","simulate","moot"].includes(page)?"workspace":"court";
  return <header className="top"><div className="wrap">
    <button className="logo bare" onClick={()=>go("home")}><Icon name="scales"/>LegalArena</button>
    {page==="home"?<>
      <nav><a href="#how">How it works</a><button onClick={()=>go("moot")}>Moot Court</button><button onClick={()=>go("about")}>About</button></nav>
      <button className="primary" onClick={()=>go("workspace")}>Open workspace ↗</button></>:<>
      <nav className="workspaceNav">{(["workspace","court","library","evaluations","monitor"] as const).map((x,i)=><button aria-current={x===area?"page":undefined} key={x} onClick={()=>go(x)}>{["Workspace","Courtroom","Case library","Evaluation","Monitor"][i]}</button>)}</nav>
      <div className="tools"><button className="help" aria-label="Help and privacy" onClick={()=>go("about")}>?</button><span className="avatar" title="Local workspace">LA</span></div>
    </>}
  </div></header>;
}

export function Landing({go}:{go:Go}){
  return <div className="landing"><section className="hero">
    <div className="courtArt" aria-hidden="true"/>
      <div className="intro"><div className="eyebrow line">{process.env.NEXT_PUBLIC_DEMO_ONLY==="true"?"Indian law · Sample preview":"Indian law · Interactive learning"}</div>
      <h1>Experience law<br/>in <em>argument.</em></h1>
      <p>Watch two AI advocates debate a case, or take the floor yourself.</p>
      {process.env.NEXT_PUBLIC_DEMO_ONLY==="true"?
        <div className="tools"><button className="primary" onClick={()=>go("court")}>Explore sample trial →</button>
        <button onClick={()=>go("verdict")}>Read sample verdict</button></div>:
        <div className="tools"><button className="primary" onClick={()=>go("simulate")}>Simulate a trial →</button>
        <button onClick={()=>go("moot")}>Enter Moot Court</button></div>}
    </div>
  </section>
  <section id="how">{(["note","scales","book"] as const).map((icon,i)=>
    <button key={icon} onClick={()=>go((["register","court","verdict"] as const)[i])}>
      <Icon name={icon}/><span><small className="eyebrow">{["01 · Prepare","02 · Observe","03 · Review"][i]}</small>
      <strong>{["Build a case","Follow the arguments","Read the verdict"][i]}</strong>
      {["Frame the facts, issues and key arguments.","See how each side responds in court.","Explore the decision and what turned the case."][i]}</span>
    </button>)}</section></div>;
}

export function Workspace({entries,open,go,library,remove}:{entries:Entry[];open:(e:Entry)=>void;go:Go;library:boolean;remove:(e:Entry)=>void}){
  const [query,search]=useState(""),[mode,filter]=useState(""),[status,setStatus]=useState("");
  const featured=entries.find(e=>e.status==="In progress")??entries[0];
  const rows=library?entries.filter(e=>[e.info.title,e.info.legal_question,...e.info.applicable_laws].join(" ").toLowerCase().includes(query.trim().toLowerCase())&&e.mode.includes(mode)&&e.status.includes(status)):entries.slice(0,4);
  return <section className="inner">
    <div className="between heading"><div><div className="eyebrow">{library?"Case history":"Workspace"}</div>
      <h1>{library?"Case library":entries.length?"Welcome back":"Welcome to LegalArena"}</h1>
      <p>{library?"Trials from this browser tab. Closing the tab clears these links.":"Pick up where you left off or start a new trial."}</p></div>
      {library&&<div className="shelf"/>}
      <button className="primary" onClick={()=>go("register")}><Icon name="plus"/>New case</button>
    </div>
    {library?<div className="filters"><input type="search" aria-label="Search cases" placeholder="Search cases by title, issue or law" value={query} onChange={e=>search(e.target.value)}/>
      <select aria-label="Mode" value={mode} onChange={e=>filter(e.target.value)}><option value="">All modes</option><option>AI simulation</option><option>Moot Court</option></select>
      <select aria-label="Status" value={status} onChange={e=>setStatus(e.target.value)}><option value="">All statuses</option><option>In progress</option><option>Complete</option><option>Interrupted</option></select></div>:<>
      <section className="banner"><div className="portico"/><div className="eyebrow green">● {featured?.status??"Sample trial"}</div>
        <h2>{featured?.info.title??"State v. Mehra"}</h2>
        <p>{featured?featured.mode+" · Round "+featured.round+" of 3":"A borrowed watch, two accounts and a question of consent."}</p>
        <button className="primary" onClick={()=>featured?open(featured):go("court")}>{!featured?"Explore sample":featured.status==="In progress"?"Resume trial":"Review trial"} →</button>
      </section>
      <div className="between"><h2>Recent cases</h2><button className="bare eyebrow" onClick={()=>go("library")}>View library →</button></div></>}
    <div className="paper list">
      <div className="row eyebrow"><span>Case</span><span>Mode</span><span>Progress</span><span>Status</span><span>Last opened</span></div>
      {rows.map(e=><div key={e.info.case_id} className="row"><button className="bare caseTitle" onClick={()=>open(e)}><Icon name="note"/><span><strong>{e.info.title}</strong><small>{e.info.legal_question}</small></span></button>
        <span>{e.mode}</span><span>Round {e.round} of 3<progress value={e.round} max={3}/></span><span className="tag">● {e.status}</span>
        <span>{new Date(e.saved).toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric"})}</span>
        {library?<button className="bare" aria-label={"Remove "+e.info.title+" from this tab"} onClick={()=>remove(e)}>×</button>:<button aria-label="Open trial" className="bare" onClick={()=>open(e)}>→</button>}</div>)}
      {!rows.length&&<p className="empty">{entries.length?"No cases match these filters.":"Your trials will appear here. Try a sample or register a new case."}</p>}
    </div>
  </section>;
}
