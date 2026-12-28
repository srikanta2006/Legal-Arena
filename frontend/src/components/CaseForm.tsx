import { useState } from "react";
import type { Case, CaseCreate } from "@/types";
import { api, sample } from "./trial";

import type { Ticket } from "./moot";
export default function CaseForm({onSubmit, onSample,onMoot}: {onSubmit:(c:Case)=>void; onSample?:()=>void;onMoot:(t:Ticket)=>void}) {
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [filled,setFilled] = useState(false);
  const [side,setSide] = useState("");
  const values = filled ? sample : undefined;
  async function submit(e:React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const field = (key:string)=>String(form.get(key)??"").trim();
    const data: CaseCreate = {title:field("title"),facts:field("facts"),legal_question:field("question"),
      jurisdiction:field("jurisdiction"),applicable_laws:field("laws").split(",").map(x=>x.trim()).filter(Boolean)};
    if (!data.title || !data.facts || !data.legal_question || !data.jurisdiction || !data.applicable_laws.length) {
      setError("Complete all fields before starting the trial."); return;
    }
    setBusy(true); setError("");
    try {
      const response = await fetch(api+"/api/cases",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
      if (!response.ok) throw new Error();
      const registered=await response.json();
      if(!field("side"))return onSubmit(registered);
      const started=await fetch(api+"/api/moot",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({case_id:registered.case_id,side:field("side"),level:field("level")})});
      if(!started.ok){setError("Could not prepare the moot. Check the backend and legal index.");return;}
      onMoot(await started.json());
    } catch { setError("Could not register this case. Check the backend connection and try again."); }
    finally { setBusy(false); }
  }
  return <form onSubmit={submit} className="registration">
    <p>Educational simulation only. Use fictional or anonymized facts. A live trial sends submissions to your configured model provider and may use API credits.</p>
    <label>Trial mode<select name="side" disabled={busy} value={side} onChange={e=>setSide(e.target.value)}>
      <option value="">AI simulation</option><option value="prosecution">Moot Court · Play prosecution</option>
      <option value="defence">Moot Court · Play defence</option></select></label>
    {side&&<fieldset className="levels" disabled={busy}>
      <legend>Choose assistance for all three rounds</legend>
      {[["guided","Guided","Learn with a coach and request draft feedback."],["assisted","Assisted","Find relevant law and build your own argument."],["expert","Expert","Research manually and write a full brief."]].map(([id,title,detail])=>
        <label key={id}><input type="radio" name="level" value={id} defaultChecked={id==="assisted"}/>
          <strong>{title}</strong><span>{detail}</span></label>)}
    </fieldset>}
    <p>Moot turns are saved on the server. Refresh this tab to resume. Starting another trial replaces your session link.</p>
    <fieldset disabled={busy} key={String(filled)}>
      <label>Case title<input name="title" required defaultValue={values?.title} placeholder="State v. …"/></label>
      <label>Statement of facts<textarea name="facts" required rows={4} defaultValue={values?.facts}/></label>
      <label>Legal question<textarea name="question" required rows={2} defaultValue={values?.legal_question}/></label>
      <label>Jurisdiction<input required name="jurisdiction" defaultValue="India"/></label>
      <label>Applicable laws, comma-separated<input required name="laws" defaultValue={values?.applicable_laws.join(", ")} placeholder="IPC, CrPC"/></label>
    </fieldset>
    {error && <p role="alert">{error}</p>}
    <footer><button type="button" disabled={busy} onClick={()=>setFilled(!filled)}>{filled?"Clear form":"Use sample facts"}</button>
      {onSample && <button type="button" disabled={busy} onClick={onSample}>Return to demo</button>}
      <button className="primary" disabled={busy}>{busy?"Registering…":"Start live trial"}</button></footer>
  </form>;
}
