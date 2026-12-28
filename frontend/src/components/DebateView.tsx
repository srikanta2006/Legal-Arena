import { useEffect, useRef, useState } from "react";
import type { Case, StreamEvent } from "@/types";
import { api, initial, receive, sample, exampleTurns, exampleVerdict, type Role, type Turn } from "./trial";
import MessageBubble, { Judgment } from "./MessageBubble";
import CaseForm from "./CaseForm";
import {transcript,type Moot} from "./moot";
import MootEditor,{Report} from "./MootEditor";
import Icon from "./Icon";

const roles:Role[]=["Prosecution","Judge","Defence"];
const criteria = [["legal_validity","Validity"],["logical_coherence","Coherence"],["precedent_support","Precedent"]] as const;
type Panel="Case file"|"Judicial scores"|"Transcript"|"New case"|"Judicial intervention"|"Final verdict"|"Submission"|"Your argument";

function Scores({review}:{review?:Turn}) {
  return <>
    {criteria.map(([key,name])=><section className="metric" key={key}>
      <h3>{name}</h3>
      {(["prosecution","defence"] as const).map(side=>{
        const score = review?.scores?.[side][key];
        return <div key={side} className={"meter "+side}><span>{side}</span><i><b style={{width:(score??0)*10+"%"}}/></i>{score??"–"}</div>;
      })}
    </section>)}
  </>;
}

function Modal({title,close,children}:{title:string;close:()=>void;children:React.ReactNode}) {
  const ref=useRef<HTMLDialogElement>(null);
  useEffect(()=>{
    const dialog=ref.current!;
    dialog.showModal();
    return ()=>dialog.close();
  },[]);
  return <dialog ref={ref} aria-labelledby="popup-title" onCancel={close} onClick={e=>{if(e.target===ref.current)close();}}>
    <div className="popup"><header><h2 id="popup-title">{title}</h2><button aria-label="Close" onClick={close}><Icon name="close"/></button></header>{children}</div>
  </dialog>;
}

export default function DebateView({trial,changeCase,moot}:{trial:Case|null;changeCase:(trial:Case|null)=>void;moot:Moot}) {
  const info=trial??sample;
  const [streamed,setLive]=useState(initial);
  const session=moot.ticket?.session;
  const live=session?transcript(session):streamed;
  const [step,setStep]=useState(4);
  const [playing,setPlaying]=useState(false);
  const [left,setLeft]=useState(true);
  const [right,setRight]=useState(true);
  const [modal,setModal]=useState<Panel|null>(null);
  const [chosen,setChosen]=useState<Turn>();
  const [dismissed,setDismissed]=useState(0);
  const [seen,setSeen]=useState(false);
  const turns=trial?live.turns:exampleTurns.slice(0,step);
  const latest=turns.at(-1);
  const review=turns.findLast(t=>t.role==="Judge");
  const round=trial?live.round:latest?.round??1;
  const verdict=trial?live.verdict:step>exampleTurns.length?exampleVerdict:undefined;
  const error=trial?live.error:undefined;
  const active=error?undefined:verdict?"Judge":latest?.role;
  const immersive=!left&&!right;
  const intervention=review && review.round>dismissed && review.round<3 && review.questions?.length && latest===review;
  const overlay=modal??(!error && verdict&&!seen?"Final verdict":!error && intervention?"Judicial intervention":null);

  useEffect(()=>{
    if(!trial||session)return;
    let stream:EventSource|undefined;
    // Delay connection until mount is committed, including in React Strict Mode.
    const timer=setTimeout(()=>{
      stream=new EventSource(api+"/api/debate/stream/"+encodeURIComponent(trial.case_id)+"?max_rounds=3");
      function dispatch(update:StreamEvent){
        setLive(previous=>receive(previous,update));
        if(update.event==="error"||update.event==="debate_completed")stream?.close();
      }
      stream.onmessage=e=>{
        try { dispatch(JSON.parse(e.data)); }
        catch { dispatch({event:"error",message:"Unable to read the courtroom stream."}); }
      };
      stream.onerror=()=>dispatch({event:"error",message:"Connection lost. The trial was interrupted."});
    },0);
    return ()=>{clearTimeout(timer);stream?.close();};
  },[trial,session]);

  useEffect(()=>{
    if(!playing||overlay||trial||verdict)return;
    const timer=setTimeout(()=>setStep(step+1),4000);
    return ()=>clearTimeout(timer);
  },[playing,overlay,trial,verdict,step]);

  function close(){
    if(overlay==="Final verdict")setSeen(true);
    if(overlay==="Judicial intervention"&&review)setDismissed(review.round);
    setModal(null);
  }
  function seek(to:number){
    setPlaying(false);setStep(to);setSeen(false);setDismissed(Math.floor((to-1)/3));setModal(null);
  }
  const caseContent=<>
    <section><h3><Icon name="note"/>Facts</h3><p>{info.facts}</p></section>
    <section><h3><Icon name="scales"/>Legal question</h3><p>{info.legal_question}</p></section>
    <section><h3><Icon name="layers"/>{trial?"Case details":"Case materials"}</h3>
      {trial?<p>{info.jurisdiction}</p>:<ul><li>Receipt</li><li>Signed loan note</li></ul>}
      {info.applicable_laws.map((law,i)=><span className="law" key={i}><Icon name="book"/>{law}</span>)}
    </section>
  </>;
  const scoresContent=<><Scores review={review}/>
    <button className="judgeNote" disabled={!review} onClick={()=>{setChosen(review);setModal("Submission");}}>
      <strong><Icon name="note"/>Judge’s note</strong><em>{review?.text??"Awaiting the first evaluation."}</em>
    </button></>;
  const scoreTitle=review?"Round "+review.round+" Scores":"Scores";
  const pending= !live.connected?"Connecting": !latest || latest.role==="Judge" && latest.round<3?"Prosecution preparing":
    latest.role==="Prosecution"?"Defence preparing":latest.role==="Defence"?"Judge evaluating":"Preparing verdict";

  return <main className={"court "+(left?"left ":"")+(right?"right ":"")+(active??"")} >
    <header className="mast">
      <div className="brand"><Icon name="scales"/>LegalArena</div>
      <h1 title={info.title}>{info.title}</h1>
      <div className="controls">
        <span className="mode">{session?session.level+" · "+session.side:trial?"Educational simulation":"Sample trial"}</span>
        <span className="round">{verdict?"Verdict":"Round "+round+" of 3"}</span>
        <button className="desktop" aria-label={immersive?"Show analytical mode":"Enter immersive mode"} title={immersive?"Analytical mode":"Immersive mode"} onClick={()=>{setLeft(immersive);setRight(immersive);}}><Icon name={immersive?"shrink":"expand"}/></button>
      </div>
    </header>
    <div className="workspace">
      <aside className="case" inert={!left}>
        <header><h2><Icon name="file"/>Case File</h2><button aria-label="Collapse case file" onClick={()=>setLeft(false)}><Icon name="left"/></button></header>
        {caseContent}
      </aside>
      <div className="center">
        <div className="scene" role="img" aria-label="Illustrated courtroom with the prosecution, judge and defence"><div className="light"/></div>
        <div className="status" aria-live="polite">
          {roles.map(role=><div key={role} className={role+(active===role?" current":"")}><i/>{role}<span> · {error?"Paused":verdict?"Concluded":role==="Judge"?"Presiding":role===active?(trial?"Submitted":"Speaking"):"Listening"}</span></div>)}
        </div>
        <div className="arguments">
          {(["Prosecution","Defence"] as const).map(role=>{
            const turn=turns.findLast(t=>t.role===role);
            return <button key={role} className={"submission "+role} disabled={!turn} onClick={()=>{setChosen(turn);setModal("Submission");}}>
              <strong><Icon name="scales"/>{role}{turn && turn.round!==round?" · Round "+turn.round:""}{turn?.sources?.length?<small>{turn.sources.length} cited</small>:null}</strong>
              <blockquote key={turn?.round}>{turn?"“"+turn.text+"”":"Awaiting submission…"}</blockquote>
            </button>;
          })}
        </div>
        {(error||(!moot.human&&moot.error))&&<div role="alert">{error||moot.error}</div>}
        <div className="actions">
          <button disabled={moot.busy} onClick={()=>setModal("New case")}><Icon name="plus"/>New case</button>
          <button onClick={()=>setModal("Transcript")}><Icon name="transcript"/>Transcript</button>
          {!trial&&!verdict&&<button onClick={()=>setPlaying(!playing)}><Icon name={playing?"pause":"play"}/>{playing?"Pause":"Play demo"}</button>}
          {session&&moot.human?<button className="primary" onClick={()=>setModal("Your argument")}>Argue · {session.side}</button>:
            moot.error?<button disabled={moot.busy} onClick={()=>void moot.submit()}>Retry</button>:
            trial&&!error&&!verdict&&<small role="status">{pending}…</small>}
          {verdict&&<button className="primary" onClick={()=>setModal("Final verdict")}>View verdict</button>}
        </div>
      </div>
      <aside className="scores" inert={!right}>
        <header><button aria-label="Collapse scores" onClick={()=>setRight(false)}><Icon name="right"/></button><h2><Icon name="score"/>{scoreTitle}</h2></header>
        {scoresContent}
      </aside>
      {!left&&<button className="edge start desktop" aria-label="Expand case file" onClick={()=>setLeft(true)}><Icon name="file"/><Icon name="right"/></button>}
      {!right&&<button className="edge end desktop" aria-label="Expand scores" onClick={()=>setRight(true)}><Icon name="left"/><Icon name="score"/></button>}
      <button className="edge start mobile" aria-label="Case file" onClick={()=>setModal("Case file")}><Icon name="file"/></button>
      <button className="edge end mobile" aria-label="Judicial scores" onClick={()=>setModal("Judicial scores")}><Icon name="score"/></button>
    </div>
    <nav aria-label="Trial progress">
      {["Registration","Round 1","Round 2","Round 3","Verdict"].map((name,i)=>{
        const pos=verdict?4:round;
        return <button key={name} className={i<pos?"past":i===pos?"now":""} aria-current={i===pos?"step":undefined}
          disabled={!!trial&&i>pos}
          onClick={()=>{if(!i)setModal("Case file");else if(!trial)seek(3*i-2);else if(i===4)setModal("Final verdict");else setModal("Transcript");}}>
          <i>{i<pos&&<Icon name="check"/>}</i><span>{name}</span>
        </button>;
      })}
    </nav>
    {overlay&&<Modal key={overlay} title={overlay==="Judicial scores"?scoreTitle:overlay} close={close}>
      {overlay==="Case file"&&caseContent}
      {overlay==="Judicial scores"&&scoresContent}
      {overlay==="New case"&&<CaseForm onSubmit={changeCase} onMoot={moot.open} onSample={trial?()=>changeCase(null):undefined}/>}
      {overlay==="Your argument"&&session&&<MootEditor moot={moot} close={close}/>}
      {overlay==="Submission"&&chosen&&<MessageBubble turn={chosen}/>}
      {overlay==="Judicial intervention"&&review&&<div className="intervention"><Icon name="scales"/><MessageBubble turn={review}/><button className="primary" onClick={close}>Return to court</button></div>}
      {overlay==="Transcript"&&<>{!turns.length&&<p>Awaiting the first verified submission.</p>}{turns.map((t,i)=><MessageBubble key={i} turn={t}/>)}{verdict&&<Judgment verdict={verdict}/>}</>}
      {overlay==="Final verdict"&&verdict&&<>{session&&<Report session={session}/>}<Judgment verdict={verdict}/></>}
    </Modal>}
  </main>;
}
