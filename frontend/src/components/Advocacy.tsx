import {useState} from "react";
import type {Moot,Session} from "./moot";

type Passage={citation:string;case_name:string;relevant_text:string;metadata:{chunk_id:string}};

// Reading prompts only. Legal propositions come from the server's verified sources.
function readingPrompt(s:Session){
  const topics=new Set(s.authorities.map(rule=>rule.issue));
  if(topics.has("disclosure"))return "What did the police know when the report arrived? Separate the information they received from whether it was true.";
  if(topics.has("taking"))return "Who had the property? Look for permission at the time it changed hands and distinguish that from what happened later.";
  if(topics.has("judicial scrutiny"))return "Separate the accusation from the reasons given for arrest. What information reached the judge?";
  if(topics.has("complete chain"))return "List the clues in order. Which link is missing, and are there other ways to explain the events?";
  if(topics.has("police confession"))return "Separate what was said from what was actually found. Which parts of the story can be checked?";
  if(topics.has("duration"))return "When did the danger start and stop? Put the events in order before judging the response.";
  if(topics.has("witness protection"))return "Which risks are supported by the record? Think about what could reduce each risk.";
  if(topics.has("protected activity"))return "What was someone trying to do? Identify who restricted them and the reason given.";
  return "Who did what? Separate agreed events from disputed claims before answering the question.";
}

export function BriefEditor({moot}:{moot:Moot}){
  const [hits,setHits]=useState<Passage[]>([]);
  const [attached,setAttached]=useState<Passage[]>([]);
  const [query,setQuery]=useState("");
  const [message,setMessage]=useState("");
  async function lookup(){
    try{
      const results:Passage[]=await moot.request("library",{query});
      setHits(results);
      setMessage(results.length?"Select the passages you rely on.":"No match. Check the citation or case name.");
    }catch(e){setMessage((e as Error).message);}
  }
  return <>
    <fieldset><legend>Record references · select up to eight</legend>
      {moot.ticket!.session.facts.map((fact,i)=><label key={i} className="reference">
        <input type="checkbox" name="premises" value={i+1}/>{fact}</label>)}
    </fieldset>
    <label>Written submission<textarea name="submission" required minLength={20} maxLength={3500} rows={9}
      placeholder="Write your submission here. Attach citations separately."/></label>
    <p>Use separate sentences for your rule, application and final conclusion. Up to 3,500 characters.</p>
    <label>Manual citation lookup<input value={query} placeholder="Case name, citation or statute and section"
      onKeyDown={e=>{if(e.key==="Enter"){e.preventDefault();if(query.trim().length>=2)void lookup();}}}
      onChange={e=>setQuery(e.target.value)}/></label>
    <button type="button" onClick={lookup} disabled={query.trim().length<2}>Search library</button>
    <p role="status">{message}</p>
    {hits.map(x=><details key={x.metadata.chunk_id}><summary>{x.case_name} · {x.citation}</summary>
      <p>{x.relevant_text}</p><button type="button" disabled={attached.length>=5||attached.some(a=>a.metadata.chunk_id===x.metadata.chunk_id)}
        onClick={()=>setAttached([...attached,x])}>Attach passage</button></details>)}
    {attached.map(x=><div key={x.metadata.chunk_id}><input type="hidden" name="citations" value={x.metadata.chunk_id}/>
      {x.citation} <button type="button" onClick={()=>setAttached(attached.filter(a=>a!==x))}>Remove</button></div>)}
  </>;
}

export function argument(form:HTMLFormElement,s:Session,choice:string){
  const data=new FormData(form);
  const fields=Object.fromEntries(data);
  return s.level==="expert"?{...fields,premises:data.getAll("premises").map(Number),citations:data.getAll("citations")}:
    {...fields,premise:Number(fields.premise),authority:Number(choice)||null};
}

export function Counsel({moot,choice,choose}:{moot:Moot;choice:string;choose:(value:string)=>void}){
  const s=moot.ticket!.session;
  const [question,setQuestion]=useState("");
  const [note,setNote]=useState("");
  const [index,setIndex]=useState<number>();
  const match=index?s.authorities[index-1]:undefined;
  const guided=s.level==="guided";
  const [step,setStep]=useState(0);
  const stages=[
    ["Understand the case",readingPrompt(s),
      s.side==="prosecution"?"Show why the facts meet the rule.":"Test whether the other side has established each required fact."],
    ["Choose evidence","Which statement in the case helps answer the question?",
      "Pick a fact below. Distinguish what someone claims from what both sides accept."],
    ["Connect a rule",choice?s.authorities[Number(choice)-1].rule:"Find a rule below and read the original passage.",
      "What must be true for the rule to apply? Try “The record says ___, which matters because ___.”"],
    ["Answer and conclude",s.history.at(-1)?.evaluation.questions[0]??"What could someone on the other side disagree with?",
      "Answer that point directly. If the judge asks for evidence, identify the exact fact or acknowledge a gap. State only what follows."]
  ];
  async function ask(action:string,form:HTMLFormElement){
    if(action==="review"&&!form.reportValidity())return;
    // Disabled fieldsets are omitted from FormData while help is pending.
    const fact=action==="review"?s.facts[Number(new FormData(form).get("premise"))-1]:undefined;
    const draft=action==="review"?argument(form,s,choice):undefined;
    setNote("");setIndex(undefined);
    try{
      const result=await moot.request("help",{action,revision:s.revision,question:action==="research"?question:"",draft});
      setNote(fact?"Check your draft against this fact — "+fact+"\n"+result.message:result.message);setIndex(result.authority);
    }catch(e){setNote((e as Error).message);}
  }
  return <section className="coach">
    <h3>{guided?"Legal coach":"Research assistant"}</h3>
    {guided&&<details open={!s.history.length}><summary>How to build your argument</summary>
      <p aria-live="polite"><b>{step+1} / 4 · {stages[step][0]}</b></p>
      <p>{stages[step][1]}</p><p>{stages[step][2]}</p>
      {step===0&&<ol>{s.facts.map((fact,i)=><li key={i}>{i+1}. {fact}</li>)}</ol>}
      <footer>{step>0&&<button type="button" onClick={()=>setStep(step-1)}>Back</button>}
        {step<3&&<button type="button" onClick={()=>setStep(step+1)}>Next step →</button>}</footer>
    </details>}
    <details><summary>Legal vocabulary</summary>
      <p><b>Authority</b> · A legal source, such as a statute or a judgment.</p>
      <p><b>Premise</b> · The fact or assumption your argument depends on.</p>
      <p><b>Precedent</b> · An earlier decision that helps explain how a rule applies.</p>
      <p><b>Rebuttal</b> · A direct reply to the other side’s point.</p>
      <p><b>Qualify</b> · Accept only part of a claim or specify its limits.</p>
    </details>
    <label>Research topic<input value={question} maxLength={300} placeholder="Enter a legal issue or leave blank for the case question"
      onChange={e=>setQuestion(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"){e.preventDefault();void ask("research",e.currentTarget.form!);}}}/></label>
    <footer><button type="button" onClick={e=>ask("research",e.currentTarget.form!)}>Find a rule</button>
      {guided&&<><button type="button" onClick={e=>ask("hint",e.currentTarget.form!)}>Get a hint</button>
      <button type="button" onClick={e=>ask("review",e.currentTarget.form!)}>Review draft</button></>}</footer>
    <p role="status">{moot.busy?"Working…":note}</p>
    {match&&<><p>{match.issue} · {match.rule}</p>
      {match.sources.map((x,i)=><details key={i}><summary>{x.case_name} · {x.citation}</summary>
        <p>{x.relevant_text}</p></details>)}
      <button type="button" onClick={()=>choose(String(index))}>Use this authority</button></>}
    <small>{guided?"Review sends your draft to the model. ":""}Only usage counts are saved. Assistance does not change the score.</small>
  </section>;
}

export function Learning({session:s}:{session:Session}){
  const sources=new Set(s.history.flatMap(r=>r[s.side==="prosecution"?"prosecution_sources":"defence_sources"].map(x=>x.citation)));
  const skills=["legal_validity","logical_coherence","precedent_support"] as const;
  const totals=skills.map(k=>s.history.reduce((sum,r)=>sum+r.evaluation.scores[s.side][k],0));
  const focus=totals.indexOf(Math.min(...totals));
  const replies=s.history.filter(r=>r.issue_record?.submissions[s.side]?.responds_to);
  const answered=replies.filter(r=>r.issue_record?.submissions[s.side]?.response!=="unanswered");
  return <section className="coach">
    <h3>Learning report · {s.level}</h3>
    <p>{sources.size} distinct citations · {s.usage.research??0} research requests · {s.usage.hint??0} hints · {s.usage.review??0} draft reviews</p>
    {replies.length>0&&<p>{answered.length} of {replies.length} linked counterpoints have a recorded response.</p>}
    <p>Validity {totals[0]}/30 · Coherence {totals[1]}/30 · Precedent {totals[2]}/30</p>
    <p>Practice focus · {["Check each condition of the law against a specific fact.","Explain how your premise leads to your conclusion.","Connect each legal claim to the precise passage that supports it."][focus]}</p>
    <small>Based on your lowest combined criterion ({totals[focus]}/30). Assistance carries no penalty.</small>
  </section>;
}
