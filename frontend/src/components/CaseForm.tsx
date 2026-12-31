import {credential,caseHeaders,publicMessage,erase} from "./secureTrial";
import {useState} from "react";
import type {Case} from "@/types";
import type {Ticket} from "./moot";
import {api,sample} from "./trial";
import Icon from "./Icon";
import type {Go} from "./Workspace";

const blank={title:"",facts:"",legal_question:"",jurisdiction:"India",laws:""};
export default function CaseForm({go,onStart,initial}:{go:Go;onStart:(c:Case,t?:Ticket)=>void;initial:string}){
  const [data,set]=useState(blank),[step,next]=useState(0),[busy,wait]=useState(false),[error,fail]=useState("");
  const [side,role]=useState(initial==="moot"?"prosecution":""),[level,select]=useState("assisted");
  const fields={title:"Case title",facts:"Statement of facts",legal_question:"Legal question",jurisdiction:"Jurisdiction",laws:"Applicable laws"};
  const laws=data.laws.split(",").map(x=>x.trim()).filter(Boolean);
  async function send(e:React.FormEvent){
    e.preventDefault();fail("");
    if(!laws.length||Object.values(data).some(x=>!x.trim())){fail("Complete all fields and enter at least one law.");next(0);return;}
    if(step<2){next(step+1);return;}
    wait(true);
    async function post(path:string,payload:object,id?:string){
      const r=await fetch(api+"/api/"+path,{method:"POST",redirect:"error",headers:{"Content-Type":"application/json",...(id?caseHeaders(id):{})},body:JSON.stringify(payload)});
      if(!r.ok){fail("Could not start the trial. "+await publicMessage(r));return;}
      const record=await r.json();
      if(path==="cases"){
        const token=r.headers.get("X-Case-Token");
        if(!token)throw new Error();
        sessionStorage.setItem(credential(record.case_id),token);
      }
      return record;
    }
    try{
      const c=await post("cases",{title:data.title.trim(),facts:data.facts.trim(),legal_question:data.legal_question.trim(),jurisdiction:data.jurisdiction.trim(),applicable_laws:laws});
      if(!c)return;
      if(!side){onStart(c);return;}
      let ticket:Ticket|undefined;
      try{ticket=await post("moot",{case_id:c.case_id,side,level},c.case_id);}
      finally{if(!ticket)await erase(c.case_id);}
      if(ticket)onStart(c,ticket);
    }catch{fail("Could not start the trial. Check the API connection and legal index, then try again.");}
    finally{wait(false);}
  }
  return <section className="inner">
    <button className="bare" onClick={()=>go("workspace")} disabled={busy}>← Back to workspace</button>
    <h1>New case</h1>
    <div className="steps">{["Case details","Choose mode","Review"].map((label,i)=>
      <button key={label} disabled={i>step||busy} aria-current={step===i?"step":undefined} className="bare eyebrow" onClick={()=>next(i)}><b>{i<step?"✓":i+1}</b>{label}</button>)}</div>
    <div className="split"><form className="paper registration" onSubmit={send}><fieldset disabled={busy}>
      {step===0?(Object.keys(fields) as (keyof typeof fields)[]).map(k=>{
        const props={name:k,required:true,value:data[k],onChange:(e:React.ChangeEvent<HTMLInputElement|HTMLTextAreaElement>)=>set({...data,[k]:e.target.value})};
        return <label className="field" key={k}><span className="eyebrow">{fields[k]}</span>{k==="facts"||k==="legal_question"?<textarea {...props} rows={k==="facts"?5:3}/>:<input {...props} placeholder={k==="laws"?"IPC Section 378, separate laws with commas":"State v. …"}/>}</label>;
      }):step===1?<><h2>Choose your role</h2>
        <div className="choices">{["","prosecution","defence"].map((v,i)=><label key={v}><input type="radio" name="side" value={v} checked={side===v} onChange={()=>role(v)}/>
        <strong>{["AI simulation","Prosecution","Defence"][i]}</strong><small>{["Observe both AI advocates.","Present the case in Moot Court.","Respond in Moot Court."][i]}</small></label>)}</div>
        {side&&<><h3>Choose assistance for all three rounds</h3><div className="choices">{["guided","assisted","expert"].map((v,i)=><label key={v}>
          <input type="radio" name="level" value={v} checked={level===v} onChange={()=>select(v)}/><strong>{v}</strong>
          <small>{["Learn step by step with hints and draft review.","Research the law. Build your own reply.","Find sources manually and write a full brief."][i]}</small></label>)}</div></>}
      </>:<><div className="eyebrow">{side?"Moot Court · "+side+" · "+level:"AI simulation"} · Three rounds</div><h2>{data.title}</h2>
        <p>{data.facts}</p><h3>{data.legal_question}</h3><p>{data.jurisdiction} · {laws.join(", ")}</p>
        <p className="notice">Use fictional or anonymized facts. Submissions go to your configured model provider and may use API credits. This tab saves trial history. Moot Court saves accepted turns on the server. By default, cases expire after 24 hours and Moot Court checkpoints after 7 inactive days. Delete a trial in the library to clear linked records.</p></>}
      {error&&<p role="alert">{error}</p>}
      <footer className="between"><button type="button" onClick={()=>step?next(step-1):go("workspace")}>{step?"Back":"Cancel"}</button>
      <button className="primary">{busy?"Preparing…":step===2?"Start live trial →":"Continue →"}</button></footer>
    </fieldset></form>
    <aside className="paper parchment"><div className="books"/><h2>{["Preparing your case","How it works","Before you start"][step]}</h2>
      {(step===0?["Use only relevant facts.","Frame a specific question.","Identify the applicable laws."]:step===1?["Observe or argue either side.","Choose your level of support.","The judge uses the same rubric."]:["Check the record for accuracy.","Remove personal details.","Review the selected role."]).map((t,i)=><p className="withIcon" key={t}><Icon name={i===0?"note":i===1?"scales":"book"}/>{t}</p>)}
      {!step&&<button type="button" className="bare underline" onClick={()=>{const {applicable_laws,...details}=sample;set({...details,laws:applicable_laws.join(", ")});fail("");}}>Use sample facts</button>}
    </aside></div></section>;
}
