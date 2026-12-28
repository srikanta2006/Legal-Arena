import type { CaseCreate, StreamEvent, Scores, Authority, Verdict,PublicPoint,PublicIssues } from "@/types";

export const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const sample: CaseCreate = {
  title: "State v. Mehra", facts: "The State alleges that Mehra took a watch without consent. The defence says it was on loan.",
  legal_question: "Does taking the watch amount to theft if the owner's consent is disputed?",
  jurisdiction: "India", applicable_laws: ["IPC Section 378"]
};
export type Role = "Prosecution" | "Defence" | "Judge";
export type Turn = { role: Role; round: number; text: string; sources?: Authority[]; scores?: Scores; questions?: string[];point?:PublicPoint };
export function attachPoints(turns:Turn[],round:number,record?:PublicIssues):Turn[]{
  if(!record)return turns;
  return turns.map(t=>{
    if(t.round!==round||t.role==="Judge")return t;
    const point=record.submissions[t.role==="Prosecution"?"prosecution":"defence"];
    if(!point)return t;
    const {issue,rule,application,conclusion,premise,responds_to,response}=point;
    return {...t,point:{issue,rule,application,conclusion,premise,responds_to,response}};
  });
}
export type Trial = {round: number; turns: Turn[]; verdict?: Verdict; error?: string; connected?: boolean};
export const initial: Trial = {round:1,turns:[]};
export function receive(state: Trial, event: StreamEvent): Trial {
  const round = state.round;
  function append(turn: Omit<Turn, "round">) {
    return {...state, turns:[...state.turns, {...turn, round}]};
  }
  switch (event.event) {
    case "case_started": return {...state,connected:true};
    case "round_started": return {...state,round:event.round_number};
    case "prosecution_completed": return append({role:"Prosecution",text:event.data.prosecution_argument,sources:event.data.prosecution_sources});
    case "defence_completed": return append({role:"Defence",text:event.data.defence_argument,sources:event.data.defence_sources});
    case "judge_completed": {
      const next=append({role:"Judge",text:event.data.judge_observations,scores:event.data.judge_scores,questions:[...event.data.judge_questions,...event.data.required_clarifications]});
      return {...next,turns:attachPoints(next.turns,round,event.data.issue_record)};
    }
    case "final_verdict_completed": return {...state,verdict:event.data.final_verdict_details};
    case "error": return {...state,error:event.message};
    default: return state;
  }
}

const score = (legal_validity:number, logical_coherence:number, precedent_support:number) =>
  ({legal_validity, logical_coherence, precedent_support});
export const exampleTurns: Turn[] = [
  {role:"Prosecution", round:1,text:"The watch was found with Mehra. The owner says it was taken without permission."},
  {role:"Defence", round:1,text:"The owner signed the loan note before the watch was taken."},
  {role:"Judge", round:1,text:"Clarify when permission was given.",questions:["Was the note signed before the handover?"],scores:{prosecution:score(7,8,7), defence:score(8,7,8)}},
  {role:"Prosecution", round:2,text:"The receipt proves possession. It does not establish permission to take the watch."},
  {role:"Defence", round:2,text:"The loan note identifies the watch by its serial number and predates the handover."},
  {role:"Judge", round:2,text:"The note directly addresses consent. Is its authenticity disputed?",questions:["Does the State contest the signature?"],scores:{prosecution:score(7,7,7),defence:score(9,8,8)}},
  {role:"Prosecution", round:3,text:"The signature is uncontested, but the watch was kept beyond the agreed return date."},
  {role:"Defence", round:3,text:"A late return does not resolve the original question of consent. The signed note does."},
  {role:"Judge", round:3,text:"The parties agree on the signature. The timing of permission is decisive.",scores:{prosecution:score(7,7,6),defence:score(9,9,8)}},
];
export const exampleVerdict: Verdict = {
  verdict:"Allegation not established", decisive_round:2,
  legal_reasoning:"The loan note identified the watch and was signed before the handover. The later dispute over its return did not undermine that evidence.",
  what_turned_the_case:"The serial number linked the signed loan note to this watch. The State did not dispute the signature.",
  round_impacts: ["Possession was established, but consent was disputed.","The note linked permission to the watch before the handover.","The signature remained uncontested."].map((impact,i)=>({round_number:i+1,impact})),
  key_authorities:[]
};
