import { useEffect, useState } from "react";
import type { Authority, Case, Scores, Verdict,PublicIssues } from "@/types";
import { api, attachPoints, type Trial, type Turn } from "./trial";

type Side = "prosecution" | "defence";
type Review = { scores: Scores; questions: string[]; clarifications: string[]; observations: string };
type Round = { round_number: number; prosecution_argument: string; defence_argument: string;
  issue_record?: PublicIssues;
  prosecution_sources: Authority[]; defence_sources: Authority[]; evaluation: Review };
export type Session = {
  level:"guided"|"assisted"|"expert"; usage:Record<string,number>;
  case: Case; side: Side; revision: number; next_turn: Side | "judge" | "verdict" | "complete";
  facts: string[]; authorities: { issue: string; rule: string; sources: Authority[] }[];
  history: Round[]; current: {side: Side; argument: string; sources: Authority[]}[];
  verdict: Verdict | null;
};
export type Ticket = { token: string; session: Session };
const endpoint = api + "/api/moot";
const key = "legalarena.moot";
const headers = (token:string)=>({"Content-Type":"application/json","X-Moot-Session":token});

export function transcript(s:Session): Trial {
  const turns: Turn[] = [];
  for(const r of s.history){
    const round = r.round_number, e = r.evaluation;
    turns.push(...attachPoints([{role:"Prosecution", round, text:r.prosecution_argument, sources:r.prosecution_sources},
      {role:"Defence", round, text:r.defence_argument, sources:r.defence_sources},
      {role:"Judge", round, text:e.observations, scores:e.scores, questions:[...e.questions,...e.clarifications]}],round,r.issue_record));
  }
  const round = Math.min(3,s.history.length+1);
  for(const t of s.current) turns.push({role:t.side==="prosecution"?"Prosecution":"Defence",round,text:t.argument,sources:t.sources});
  return {turns,round,connected:true,verdict:s.verdict??undefined};
}

export async function resume(token:string):Promise<Session>{
  const res=await fetch(endpoint,{redirect:"error",headers:headers(token),cache:"no-store"});
  if(!res.ok){
    if([404,410].includes(res.status)&&sessionStorage.getItem(key)===token)sessionStorage.removeItem(key);
    throw new Error("Cannot reopen the trial.");
  }
  return res.json();
}

export function useMoot(){
  const [ticket,setTicket]=useState<Ticket>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [restoring,setRestoring]=useState(true);
  useEffect(()=>{
    let active=true;
    async function restore(){
      try {
        const token=sessionStorage.getItem(key);
        if(token){
          const session=await resume(token);
          if(active)setTicket({token,session});
        }
      }catch{if(active)setError("Could not restore your moot. Refresh to retry.");}
      finally{if(active)setRestoring(false);}
    }
    void restore();
    return ()=>{active=false;};
  },[]);
  function open(next?:Ticket){
    if(next)sessionStorage.setItem(key,next.token);
    else sessionStorage.removeItem(key);
    setError(""); setTicket(next); setBusy(false);
  }
  async function move(current:Ticket,argument?:object){
    const {token,session:{revision}}=current;
    setBusy(true); setError("");
    try{
      const res=await fetch(endpoint+"/advance",{method:"POST",redirect:"error",headers:headers(token),body:JSON.stringify({revision,argument})});
      if(!res.ok && res.status!==409){
        const {detail}=await res.json();
        setError(typeof detail==="string"?detail:"Check all fields and try again.");
        return false;
      }
      const session:Session=res.status===409?await resume(token):await res.json();
      if(session.revision===revision){
        setError("Turn in progress. Wait a moment and retry.");
        return false;
      }
      setTicket(prev=>prev===current?{token,session}:prev);
      return true;
    }catch{setError("Connection lost. Retry to check the saved turn.");return false;}
    finally{setBusy(false);}
  }
  const human=ticket?.session.next_turn===ticket?.session.side;
  useEffect(()=>{
    if(!ticket||human||ticket.session.verdict)return;
    const timer=setTimeout(()=>void move(ticket),50);
    return ()=>clearTimeout(timer);
  },[ticket,human]);
  async function request(path:"library"|"help",body:object){
    if(!ticket)throw new Error("Session unavailable.");
    setBusy(true);
    try{
      const res=await fetch(endpoint+"/"+path,{method:"POST",redirect:"error",headers:headers(ticket.token),body:JSON.stringify(body)});
      const result=await res.json();
      if(!res.ok)throw new Error(typeof result.detail==="string"?result.detail:"Check the request and try again.");
      if(result.session)setTicket(prev=>prev===ticket?{...ticket,session:result.session}:prev);
      return result;
    }finally{setBusy(false);}
  }
  return {ticket,open,error,busy,human,restoring,request,submit:(draft?:object)=>ticket&&move(ticket,draft)};
}
export type Moot = ReturnType<typeof useMoot>;
