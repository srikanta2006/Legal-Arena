"use client";

import {useEffect, useState} from "react";
import {api} from "./trial";
import Icon from "./Icon";
import styles from "./Evaluations.module.css";

const measures = [
  ["accuracy", "Verdict accuracy", "Primary answers matching the documented outcome."],
  ["substance", "Substantive agreement", "Correct outcomes covering the required points without a material error."],
  ["quality", "Argument quality", "Five rubric dimensions averaged across both advocates."],
  ["precision", "Precision @ 5", "Share of five retrieval slots matching the frozen relevance set."],
  ["recall", "Recall @ 5", "Share of available relevant authorities found in five slots."],
  ["citations", "Citation correctness", "Verified claim and citation pairs among reviewed pairs."],
  ["consistency", "Judge consistency", "Identical decisive answers across three repeat trials."],
  ["fairness", "Side-swap agreement", "Share of decisive pairs with the same answer after swapping sides."],
] as const;
type Metric = typeof measures[number][0];
type Value = number | null;
type Row = {
  case_id:string; status:string; correct:boolean|null; agreement:boolean|null;
  quality:Value; precision_at_5:Value; recall_at_5:Value; citation_rate:Value;
  consistent:boolean|null; flip:boolean|null; target_exposed:boolean; target_quote_exposed:boolean;
};
type Run = {
  name:string; provider:string; model:string; split:string; cohort:string;
  recorded:number; assigned:number; failed:number; abstained:number; seconds:number;
  review:string; reviewed:number; packets:number; disputes:number; resolved:number; calibration_recorded:boolean;
  pairs:number; triples:number; values:Record<Metric,Value>; cases:Row[];
};

function format(value:Value, quality=false){
  if(value==null) return "—";
  return quality ? value.toFixed(1)+"/10" : Number((100*value).toFixed(1))+"%";
}
const yesNo=(x:boolean|null)=>x==null?"—":x?"Yes":"No";
function download(run:Run){
  const header="Case,Status,Correct,Substantive agreement,Quality out of 10,Precision at 5,Recall at 5,Citations,Consistent,Answer flipped,Target retrieved,Target quotation";
  const lines=run.cases.map(r=>[r.case_id,r.status,r.correct,r.agreement,r.quality,r.precision_at_5,
    r.recall_at_5,r.citation_rate,r.consistent,r.flip,r.target_exposed,r.target_quote_exposed].join(","));
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([[header,...lines].join("\r\n")],{type:"text/csv"}));
  link.download=run.name+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}

function Measure({run,id,secondary=false}:{run:Run;id:Metric;secondary?:boolean}){
  const value=run.values[id];
  const quality=id==="quality";
  return <div className={styles.measure}>
    <div className="between"><small>{run.provider}</small><b>{format(value,quality)}</b></div>
    <div className={styles.track}>{value!=null&&<span className={secondary?styles.gold:styles.teal}
      style={{width:(value*(quality?10:100))+"%"}}/>}</div>
  </div>;
}

function CaseList({run,peer}:{run:Run;peer?:Run}){
  const [filter,setFilter]=useState("all");
  const rows=run.cases.filter(r=>filter==="all" ||
    (filter==="exposure"&&(r.target_exposed||r.target_quote_exposed)) ||
    (filter==="flip"&&r.flip) || (filter==="open"&&(r.correct!==true||r.quality==null)));
  return <section className={"paper "+styles.tablePanel}>
    <div className={"between "+styles.actions}>
      <h2>Case results</h2>
      <select value={filter} aria-label="Filter primary cases" onChange={e=>setFilter(e.target.value)}>
        <option value="all">All cases</option><option value="open">Review needed</option>
        <option value="exposure">Source overlap</option><option value="flip">Answer changed</option>
      </select>
    </div>
    <div className={styles.scroll} tabIndex={0} aria-label="Primary case results">
      <table><thead><tr>{["Case","Primary trial","Correct","Substance","Quality","Precision","Recall","Citations","Stable","Flipped","Source overlap"].map(h=>
        <th scope="col" key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map(r=>{
          const other=peer?.cases.find(c=>c.case_id===r.case_id);
          return [r,...(other?[other]:[])].map((item,i)=>
            <tr key={r.case_id+i} className={i?styles.secondary:""}>
              <th scope="row">{item.case_id}{peer&&<small>{i?peer.provider:run.provider}</small>}</th>
              <td>{item.status}</td><td>{yesNo(item.correct)}</td><td>{yesNo(item.agreement)}</td>
              <td>{format(item.quality,true)}</td><td>{format(item.precision_at_5)}</td>
              <td>{format(item.recall_at_5)}</td><td>{format(item.citation_rate)}</td>
              <td>{yesNo(item.consistent)}</td><td>{yesNo(item.flip)}</td>
              <td>{item.target_exposed?"Judgment":item.target_quote_exposed?"Quoted provision":"—"}</td>
            </tr>);
        })}</tbody>
      </table>
    </div>
    {!rows.length&&<p>No primary cases match this filter.</p>}
    <small>Filters use the selected run. A dash means unavailable. Stability needs three decisions and a flip needs a decisive swapped trial.</small>
  </section>;
}

export default function Evaluations(){
  const [runs,setRuns]=useState<Run[]>([]);
  const [selected,select]=useState("");
  const [comparison,compare]=useState("");
  const [split,setSplit]=useState("");
  const [refresh,reload]=useState(0);
  const [loading,wait]=useState(true);
  const [failed,fail]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    async function fetchRuns(){
      try{
        const response=await fetch(api+"/api/evaluations",{cache:"no-store",signal:controller.signal});
        if(!response.ok) throw new Error();
        const data:Run[]=await response.json();
        if(!controller.signal.aborted){setRuns(data);fail(false);}
      }catch{if(!controller.signal.aborted)fail(true);}
      finally{if(!controller.signal.aborted)wait(false);}
    }
    void fetchRuns();
    const timer=setInterval(()=>{if(!document.hidden)void fetchRuns();},30000);
    return ()=>{controller.abort();clearInterval(timer);};
  },[refresh]);
  const options=runs.filter(r=>!split||r.split===split);
  const run=options.find(r=>r.name===selected)??options[0];
  const matches=options.filter(r=>r.cohort===run?.cohort&&r.provider!==run?.provider);
  const peer=matches.find(r=>r.name===comparison);
  return <section className={"inner "+styles.board}>
    <div className={"between "+styles.actions}><div>
      <div className="eyebrow line">Research · Indian law</div><h1>Evaluation</h1>
      <p>Compare courtroom decisions, advocacy and evidence across recorded trials.</p></div>
      <div className="tools"><button onClick={()=>{wait(true);reload(x=>x+1);}} disabled={loading}>Refresh</button>
      {run&&<button className="primary" onClick={()=>download(run)}>Export CSV ↓</button>}</div>
    </div>
    {failed&&<p role="alert" className={styles.warning}>Could not refresh evaluation results. Check the backend connection.{runs.length?" Showing the previous snapshot.":""}</p>}
    {runs.length>0&&<div className={styles.controls}>
      <label>Dataset<select value={split} onChange={e=>{setSplit(e.target.value);select("");compare("");}}>
        <option value="">All datasets</option><option value="development">Development</option><option value="holdout">Holdout</option>
      </select></label>
      <label>Benchmark run<select value={run?.name??""} onChange={e=>{select(e.target.value);compare("");}}>
        {!run&&<option value="">No runs</option>}
        {options.map(r=><option key={r.name} value={r.name}>{r.name} · {r.model}</option>)}</select></label>
      <label>Compare with<select disabled={!matches.length} value={peer?.name??""} onChange={e=>compare(e.target.value)}>
        <option value="">{matches.length?"Select another provider":"No matching provider"}</option>
        {matches.map(r=><option key={r.name} value={r.name}>{r.name} · {r.model}</option>)}</select></label>
    </div>}
    {!run? <section className="banner"><div className="portico"/><h2>{loading?"Loading results…":"No runs available"}</h2>
      {!loading&&<small>Saved benchmark results appear here when a run begins.</small>}</section>:
    <>
      {[run,...(peer?[peer]:[])].map(item=><article key={item.name} className={styles.overview}>
        <div><span className="eyebrow">{item.split} · {item.provider}</span>
          <h2>{item.model}</h2><small>{item.name} · {Math.round(item.seconds/60)} min of trial time</small></div>
        <div><strong>{item.recorded} / {item.assigned}</strong> trials recorded
          <progress value={item.recorded} max={item.assigned} aria-label="Recorded trials"/>
          <small>{item.failed} failed or timed out · {item.abstained} abstained</small></div>
        <div><strong>{item.reviewed} / {item.packets}</strong> review packets
          <small>{item.disputes} disputed · {item.resolved} adjudicated</small>
          <small>{item.triples} decisive triples · {item.pairs} decisive pairs</small></div>
        <div className={styles.review}>{item.review.replaceAll("_"," ")}
          {item.calibration_recorded&&<small>Calibration recorded</small>}
          <small>{item.review==="stale"?"Score the updated checkpoints again.":item.review==="provisional_local"?
          "Verify automated grades independently.":item.disputes?"Disputed grades are withheld.":item.recorded<item.assigned?"Partial results":"Open-book evaluation"}</small></div>
      </article>)}
      <div className={"between "+styles.actions}><h2 className="withIcon"><Icon name="score"/>Performance</h2>
        <small>Seven measures · Retrieval shown as precision and recall</small></div>
      <div className={styles.grid}>{measures.map(([id,title,description])=><article key={id} className="paper">
        <h3>{title}</h3><Measure run={run} id={id}/>{peer&&<Measure run={peer} id={id} secondary/>}
        <small>{description}</small>
      </article>)}</div>
      <CaseList run={run} peer={peer} key={run.name}/>
      <small>Only compatible schedules and review modes can be compared. Historical statute editions may be unverified. Retrieved target judgments can influence results.</small>
    </>}
  </section>;
}
