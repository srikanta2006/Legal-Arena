import type { Turn } from "./trial";
import type { Verdict } from "@/types";
import Icon from "./Icon";

export default function MessageBubble({turn}: {turn:Turn}) {
  return <article className={"entry "+turn.role}>
    <h3>{turn.role} · Round {turn.round}</h3>
    <p>{turn.text}</p>
    {turn.questions?.map((q,i)=><p key={i}>{q}</p>)}
    {turn.scores && <p className="muted">Validity / Coherence / Precedent
      {(["prosecution","defence"] as const).map(side=>{
        const s=turn.scores![side];
        return <span key={side}><br/>{side} · {s.legal_validity} / {s.logical_coherence} / {s.precedent_support}</span>;
      })}</p>}
    {turn.sources?.map((s,i)=><details key={i}>
      <summary>{s.case_name} · {s.citation}</summary>
      <p>{s.relevant_text}</p>
      {s.metadata?.source?.startsWith("https://") && <a target="_blank" rel="noreferrer" href={s.metadata.source+"#page="+(s.metadata.page_start||1)}>View source ↗</a>}
    </details>)}
  </article>;
}
export function Judgment({verdict:v}: {verdict: Verdict}) {
  return <section className="judgment">
    <Icon name="scales"/><h2>{v.verdict}</h2>
    <p>{v.legal_reasoning}</p>
    <article><h3>What turned the case · Round {v.decisive_round}</h3><p>{v.what_turned_the_case}</p></article>
    {v.decisive_issue && <p><strong>Decisive issue</strong> {v.decisive_issue}</p>}
    {v.round_impacts.map(r=><p key={r.round_number}><strong>Round {r.round_number}</strong> {r.impact}</p>)}
    {v.strongest_prosecution && <p><strong>Strongest prosecution argument</strong> {v.strongest_prosecution}</p>}
    {v.strongest_defence && <p><strong>Strongest defence argument</strong> {v.strongest_defence}</p>}
    {v.key_authorities.length>0 && <><h3>Key authorities</h3>{v.key_authorities.map(k=><p key={k}>{k}</p>)}</>}
    <small>Educational simulation · Not legal advice</small>
  </section>;
}
