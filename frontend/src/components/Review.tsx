import {useState} from "react";
import type {CaseCreate,Authority} from "@/types";
import type {Trial} from "./trial";
import type {Go} from "./Workspace";
import type {Session} from "./moot";
import {Report} from "./MootEditor";
import Icon from "./Icon";

type RecordItem={title:string;body:string;kind:string;source?:Authority};
const roles=["Prosecution","Defence"] as const;
function highlight(text:string,query:string){
  const at=text.toLowerCase().indexOf(query.toLowerCase());
  return at<0||!query?text:<>{text.slice(0,at)}<mark>{text.slice(at,at+query.length)}</mark>{text.slice(at+query.length)}</>;
}

export function Analysis({map,info,trial,round,select,go}:{map:boolean;info:CaseCreate;trial:Trial;round:number;select:(n:number)=>void;go:Go}){
  const [term,search]=useState(""),[kind,filter]=useState("All"),[choice,set]=useState(0);
  const [side,pick]=useState(0),[zoom,scale]=useState(1),[passage,show]=useState(false);
  const turns=trial.turns.filter(t=>t.round===round);
  const args=roles.map(name=>turns.find(t=>t.role===name));
  const review=turns.find(t=>t.role==="Judge");
  const focus=args[side];
  const sources=Array.from(new Map(turns.flatMap(t=>t.sources??[]).map(x=>[x.metadata?.chunk_id??x.relevant_text,x])).values());
  const items:RecordItem[]=[
    ...sources.map(source=>({title:source.citation,body:source.relevant_text??"",kind:source.metadata?.document_type==="Judgment"?"Judgment":"Legislation",source})),
    ...info.facts.split(/(?<=[.!?])\s+/).filter(Boolean).map((body,i)=>({title:"Record fact "+(i+1),body,kind:"Record"}))
  ];
  const matches=items.filter(x=>(kind==="All"||kind===x.kind)&&[x.title,x.body,x.source?.case_name].join(" ").toLowerCase().includes(term.trim().toLowerCase()));
  const chosen=matches[choice]??matches[0];
  const linked=turns.filter(t=>chosen?.source?t.sources?.includes(chosen.source)||t.sources?.some(x=>x.relevant_text===chosen.body):chosen&&t.text.includes(chosen.body));
  return <section className="inner">
    <button className="bare" onClick={()=>go("court")}>← Courtroom</button>
    <div className="between heading"><div><h1>{map?"Argument map":"Evidence & authorities"}</h1><p>{info.title} · Round {round}</p></div>
      <div className="switch">{[1,2,3].map(n=><button key={n} disabled={n>trial.round} aria-pressed={round===n} onClick={()=>{select(n);set(0);show(false);}}>Round {n}</button>)}</div></div>
    {map?<div className="split"><div className="paper graph">
      <div className="graphScroll"><div className="tree" style={{zoom}}>
        <h3>{info.legal_question}</h3>
        <svg viewBox="0 0 400 40" preserveAspectRatio="none" aria-hidden="true"><path d="M200 0 C200 25 100 10 100 40 M200 0 C200 25 300 10 300 40"/></svg>
        <div className="branches">{roles.map((role,i)=><div key={role} className={role}>
          <button aria-pressed={side===i} onClick={()=>{pick(i);show(false);}}><Icon name="scales"/>{role}</button>
          <div>↓</div><button onClick={()=>pick(i)}>{args[i]?.text.match(/Conclusion — (.+)/)?.[1]??args[i]?.text.split("\n")[0]??"Awaiting submission"}</button>
        </div>)}</div>
        <svg viewBox="0 0 400 40" preserveAspectRatio="none" aria-hidden="true"><path d="M100 0 C100 25 200 10 200 40 M300 0 C300 25 200 10 200 40"/></svg>
        <h3>{review?.questions?.[0]??review?.text??"Awaiting judicial review"}</h3>
      </div></div>
      <div className="switch"><button aria-label="Zoom out" onClick={()=>scale(Math.max(.6,zoom-.2))}>−</button><button onClick={()=>scale(1)}>{Math.round(zoom*100)}%</button><button aria-label="Zoom in" onClick={()=>scale(Math.min(2,zoom+.2))}>+</button></div>
    </div><aside className="paper inspector">
      <h2>{roles[side]} submission</h2>
      {["Issue","Rule","Application","Conclusion"].map((name,i)=><section key={name}><div className="eyebrow">{name}</div>
        <p>{focus?.point?.[(["issue","rule","application","conclusion"] as const)[i]]??focus?.text.split("\n").find(l=>l.startsWith(name+" — "))?.slice(name.length+3)??[info.legal_question,"No separate rule recorded.",focus?.point?"No application recorded.":focus?.text??"Pending","No separate conclusion recorded."][i]}</p></section>)}
      {focus?.point&&<p>Record fact {focus.point.premise}{focus.point.responds_to?" · Reply to "+focus.point.responds_to:""}</p>}
      {!!focus?.sources?.length&&<button onClick={()=>show(!passage)}>{passage?"Hide":"View"} passage</button>}
      {passage&&focus?.sources?.map((x,i)=><p key={i}>{x.citation} · {x.relevant_text}</p>)}
    </aside></div>:<div className="split research"><aside className="paper">
      <input type="search" aria-label="Search evidence" value={term} onChange={e=>{search(e.target.value);set(0);}} placeholder="Search legislation or record"/>
      <div className="switch">{["All","Legislation","Judgment","Record"].map(x=><button aria-pressed={x===kind} key={x} onClick={()=>{filter(x);set(0);}}>{x}</button>)}</div>
      {matches.map((x,i)=><button className="source" aria-pressed={x===chosen} key={i} onClick={()=>set(i)}><Icon name="book"/><span>{x.title}<small>{x.kind}</small></span></button>)}
    </aside><div>{chosen?<><article className="paper reader"><div className="eyebrow">{chosen.source?.case_name??info.title}</div><h2>{chosen.title}</h2>
      <p>{highlight(chosen.body,term.trim()||(chosen.body.includes("without that person's consent")?"without that person's consent":""))}</p>
      <small>{info.jurisdiction} · {chosen.kind} {chosen.source?.metadata?.page_start?" · p. "+chosen.source.metadata.page_start:""}</small>
      {chosen.source?.metadata?.source?.startsWith("https://")&&<a href={chosen.source.metadata.source+"#page="+(chosen.source.metadata.page_start??1)} target="_blank" rel="noreferrer"> Open original ↗</a>}</article>
      <article className="paper inspector"><div className="eyebrow">Used in this round</div>
        {linked.map(t=><section key={t.role}><h3 className={t.role}>{t.role}</h3><p>{t.text}</p></section>)}
        {!linked.length&&<p>No direct link recorded for this passage.</p>}</article></>:<p>No matching passages in this round.</p>}</div>
    </div>}
  </section>;
}

function Finding({text}:{text:string}){
  const [lead,...rest]=text.split(/\n\s*\n/);
  return <div><p>{lead}</p>{rest.length>0&&<details><summary>Full analysis</summary><p>{rest.join("\n\n")}</p></details>}</div>;
}

export function Outcome({trial,go,title,session}:{trial:Trial;go:Go;title:string;session?:Session}){
  const v=trial.verdict!;
  const sources=trial.turns.flatMap(t=>t.sources??[]);
  return <section className="inner result">
    <button className="bare" onClick={()=>go("court")}>← Courtroom</button>
    <div className="balance"/>
    <div className="eyebrow line">Simulated judgment</div><h3><em>{title}</em></h3>
    <h1 className={v.verdict.length>90?"long":""}>{v.verdict}</h1><Finding text={v.legal_reasoning}/>
    <div className="split"><div><article className="paper parchment"><h2>What turned the case</h2>
      <div className="eyebrow">Round {v.decisive_round} · {v.decisive_issue??"Decisive point"}</div>
      <Finding text={v.what_turned_the_case}/></article>
      <h2>Round by round</h2>
      {v.round_impacts.map(r=><div className="impact" key={r.round_number}><b>{r.round_number}</b><Finding text={r.impact}/></div>)}
      {!!v.key_authorities.length&&<><h3>Key authorities</h3>{v.key_authorities.map((k,i)=><p key={i}>{sources.find(x=>x.metadata?.chunk_id===k)?.citation??k}</p>)}</>}
    </div>
    <aside className="paper">{session?<Report session={session}/>:<><h2>Advocacy review</h2>
      {roles.map((role,i)=><section className={role} key={role}><h3>{role}</h3>
        {trial.turns.filter(t=>t.scores).map(t=>{
          const value=Object.values(t.scores![i?"defence":"prosecution"]).reduce((a,b)=>a+b,0);
          return <p key={t.round}>Round {t.round} · {value}/30<progress value={value} max="30"/></p>;
        })}{(i?v.strongest_defence:v.strongest_prosecution)&&<details><summary>Strongest point</summary><p>{i?v.strongest_defence:v.strongest_prosecution}</p></details>}</section>)}</>}
      <button className="primary" onClick={()=>go("transcript")}><Icon name="transcript"/>Review transcript</button>
    </aside></div>
  </section>;
}
