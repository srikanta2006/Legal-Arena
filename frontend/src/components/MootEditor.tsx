import {useState} from "react";
import type {Moot,Session} from "./moot";
import {argument,BriefEditor,Counsel,Learning} from "./Advocacy";

export function Report({session:s}:{session:Session}){
  const marks=s.history.map(r=>r.evaluation.scores[s.side]);
  return <section className="performance">
    <h2>Your performance</h2><span className="tag">{s.side}</span>
    <h1>{marks.reduce((sum,m)=>sum+m.legal_validity+m.logical_coherence+m.precedent_support,0)} / 90</h1>
    {marks.map((m,i)=><p key={i}>Round {i+1} · {Object.values(m).reduce((a,b)=>a+b,0)}/30<progress max={30} value={Object.values(m).reduce((a,b)=>a+b,0)}/></p>)}
    <Learning session={s}/>
    {marks.map((m,i)=><details key={i}><summary>Round {i+1} · Validity {m.legal_validity} · Coherence {m.logical_coherence} · Precedent {m.precedent_support}</summary>
      <p>{s.history[i].evaluation.observations}</p></details>)}
    <details><summary>Strongest point</summary><p>{s.side==="prosecution"?s.verdict?.strongest_prosecution:s.verdict?.strongest_defence}</p></details>
  </section>;
}

export default function MootEditor({moot,close}:{moot:Moot;close:()=>void}){
  const s=moot.ticket!.session;
  const [search,setSearch]=useState("");
  const [choice,choose]=useState("");
  const [words,setWords]=useState(0);
  const rule=s.authorities[Number(choice)-1];
  const previous=s.history.at(-1);
  const opponent=s.side==="defence"?s.current[0]?.argument:previous?.defence_argument;
  async function send(e:React.FormEvent<HTMLFormElement>){
    e.preventDefault();
    if(await moot.submit(argument(e.currentTarget,s,choice)))close();
  }
  return <form className="registration moot" onSubmit={send} onInput={e=>{
    if(s.level==="expert")return;
    const data=new FormData(e.currentTarget);
    setWords([data.get("application"),data.get("conclusion")].join(" ").trim().split(/\s+/).filter(Boolean).length);
  }}>
    <aside><h3 className="eyebrow">Round {s.history.length+1} · Legal question</h3>
    <p>{s.case.legal_question}</p>
    {opponent&&<details open><summary className={s.side==="defence"?"Prosecution":"Defence"}>{s.side==="defence"?"Prosecution":"Defence"} · Opposing argument</summary><p>{opponent}</p></details>}
    {previous?.evaluation.questions[0]&&<section className="notice"><span className="eyebrow">Judge’s question</span><h3>{previous.evaluation.questions[0]}</h3></section>}
    {previous&&<details><summary>Judge’s feedback</summary><p>{[previous.evaluation.observations,...previous.evaluation.questions,...previous.evaluation.clarifications].join("\n")}</p></details>}
    {s.level!=="expert"&&<fieldset disabled={moot.busy}><Counsel moot={moot} choice={choice} choose={choose}/></fieldset>}</aside>
    <fieldset className="paper" disabled={moot.busy}>
      {s.level==="expert"?<BriefEditor moot={moot}/>:<>
      <label>Fact from the record<select required name="premise" defaultValue=""><option value="" disabled>Select a fact</option>
        {s.facts.map((f,i)=><option value={i+1} key={i}>{i+1}. {f}</option>)}</select></label>
      {s.authorities.length?<label>Find a retrieved rule<input type="search" placeholder="Search issue, citation or passage" value={search} onChange={e=>setSearch(e.target.value)}/></label>:<p>No verified rule matched this case. Only factual submissions are available.</p>}
      <label>Authority<select value={choice} onChange={e=>choose(e.target.value)}>
        <option value="">Facts only · no legal assertion</option>
        {s.authorities.map((a,i)=>(String(i+1)===choice||[a.issue,a.rule,...a.sources.flatMap(x=>[x.citation,x.case_name,x.relevant_text])].join(" ").toLowerCase().includes(search.trim().toLowerCase()))&&
          <option value={i+1} key={i}>{a.issue} · {a.sources[0].citation}</option>)}</select></label>
      {rule&&<><p>{rule.rule}</p>{rule.sources.map((x,i)=><details key={i}><summary>{x.case_name} · {x.citation}</summary><p>{x.relevant_text}</p></details>)}</>}
      <p>Use one sentence per field. Citations are attached automatically.</p>
      <label>Application<textarea name="application" required minLength={6} maxLength={600} rows={3} placeholder="Apply your rule to the selected fact and answer any opposing challenge."/></label>
      <label>Conclusion<input name="conclusion" required minLength={3} maxLength={300}/></label>
      <p>{words} / 54 words {words>54&&" · Shorten your submission before sending."}</p>
      </>}
      {opponent&&<fieldset className={"response "+s.side}><legend>Response</legend>
        {["challenge","qualify","concede"].map(x=><label key={x}><input type="radio" name="response" defaultChecked={x==="challenge"} value={x}/>{x}</label>)}
      </fieldset>}
      {s.level==="expert"&&!(s.side==="defence"&&s.history.length===2)&&<label>Question for opposing counsel (optional)<input name="question" maxLength={240}/></label>}
      {s.level!=="expert"&&opponent&&!(s.side==="defence"&&s.history.length===2)&&<label>Challenge for opposing counsel<select name="challenge">
        {["threshold","scope","evidence","conflict","consequence"].map(x=><option key={x}>{x}</option>)}</select></label>}
      <footer><button className="primary" disabled={words>54}>{moot.busy?"Checking evidence…":"Submit to court"}</button></footer>
      {moot.error&&<p role="alert">{moot.error}</p>}
    </fieldset>
  </form>;
}
