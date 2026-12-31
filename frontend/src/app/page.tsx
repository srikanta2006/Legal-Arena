"use client";
import {useEffect,useState} from "react";
import {erase,streamTrial} from "@/components/secureTrial";
import {exampleTurns,exampleVerdict,initial,receive,sample,type Trial} from "@/components/trial";
import {resume,transcript,useMoot,type Ticket} from "@/components/moot";
import {Header,Landing,Workspace,type Entry,type Screen} from "@/components/Workspace";
import DebateView from "@/components/DebateView";
import Monitor from "@/components/Monitor";
import Evaluations from "@/components/Evaluations";
import CaseForm from "@/components/CaseForm";
import type {Case} from "@/types";
import sampleAuthority from "@/components/sampleAuthority.json";

const key="legalArena.library.v1";
const preview=process.env.NEXT_PUBLIC_DEMO_ONLY==="true";
const screens:Screen[]=["home","workspace","library","register","simulate","moot","court","editor","map","evidence","transcript","verdict","about","evaluations","monitor"];
function current(){
  return screens.find(x=>"#"+x===location.hash)??"home";
}
function go(screen:Screen){
  location.hash=screen;
  window.scrollTo(0,0);
}
function read():Entry[]{
  try{return JSON.parse(sessionStorage.getItem(key)??"[]");}catch{return [];}
}
const demo:Trial={round:3,turns:exampleTurns.map(t=>t.role==="Judge"?t:{
  ...t,sources:[sampleAuthority],
  text:["Issue — Permission at the time of taking",
    "Rule — Theft requires moving movable property out of another person's possession without consent and with dishonest intent at that taking.",
    "Application — "+t.text,
    "Conclusion — "+(t.role==="Prosecution"?
      ["The owner disputes permission.","Possession alone cannot settle consent.","The return date remains in dispute."]:
      ["The signed note supports permission.","The note links consent to this watch.","Late return does not settle the initial taking."])[t.round-1]].join("\n")
}),verdict:{...exampleVerdict,key_authorities:[sampleAuthority.metadata.chunk_id]}};
export default function Home(){
  const moot=useMoot();
  const [page,setPage]=useState<Screen>("home"),[entries,setEntries]=useState<Entry[]>([]);
  const [stream,setStream]=useState<Case>(),[live,setLive]=useState(initial),[archive,view]=useState<Entry>();
  const [error,fail]=useState(""),[loading,wait]=useState(false);
  const [attempt,retry]=useState(0);
  const s=moot.ticket?.session;
  const running=!!stream&&!live.error&&!live.verdict;
  const locked=loading||moot.busy||running;
  useEffect(()=>{
    function navigate(){
      setPage(current());
      if(location.hash==="#how")requestAnimationFrame(()=>document.getElementById("how")?.scrollIntoView());
      else window.scrollTo(0,0);
    }
    const id=setTimeout(()=>{
      const saved=read().map(e=>e.snapshot&&!e.snapshot.verdict?{...e,status:"Interrupted" as const}:e);
      setEntries(saved);
      const last=saved.find(e=>e.info.case_id===sessionStorage.getItem("legalArena.view"));
      if(last?.snapshot)view(last);
      navigate();
    },0);
    window.addEventListener("hashchange",navigate);
    return ()=>{clearTimeout(id);window.removeEventListener("hashchange",navigate);};
  },[]);
  useEffect(()=>{
    if(!stream)return;
    const controller=new AbortController();
    const timer=setTimeout(()=>{
      void streamTrial(stream.case_id,controller.signal,event=>{
        if(!controller.signal.aborted)setLive(prev=>receive(prev,event));
      },attempt>0).catch(()=>{
        if(!controller.signal.aborted)setLive(prev=>({...prev,error:"Connection lost. Start a new simulation to retry."}));
      });
    },0);
    return ()=>{clearTimeout(timer);controller.abort();};
  },[stream,attempt]);
  useEffect(()=>{
    const info=s?.case??stream;
    if(!info)return;
    const state=s?transcript(s):live;
    const item:Entry={info,round:state.round,mode:s?"Moot Court · "+s.level+" · "+s.side:"AI simulation",
      status:state.verdict?"Complete":state.error?"Interrupted":"In progress",saved:Date.now(),
      ...(s?{token:moot.ticket?.token}:{snapshot:state})};
    const id=setTimeout(()=>{
      const updated=[item,...read().filter(e=>e.info.case_id!==info.case_id)];
      setEntries(updated);
      try{sessionStorage.setItem(key,JSON.stringify(updated));}
      catch{fail("Tab storage is full. Remove a case from the library to save this trial.");}
    },0);
    return ()=>clearTimeout(id);
  },[s,moot.ticket,stream,live]);
  function start(info:Case,t?:Ticket){
    retry(0);fail("");view(undefined);moot.open(t);setLive(initial);setStream(t?undefined:info);
    sessionStorage.setItem("legalArena.view",info.case_id);go("court");
  }
  async function open(entry:Entry){
    if(entry.info.case_id===(s?.case.case_id??stream?.case_id)){go(entry.status==="Complete"?"verdict":"court");return;}
    if(locked){fail("Wait for the current turn or simulation to finish before switching.");return;}
    wait(true);fail("");
    try{
      const token=entry.token;
      if(token)moot.open({token,session:await resume(token)});
      else moot.open();
      setStream(undefined);view(token?undefined:entry);
      sessionStorage.setItem("legalArena.view",entry.info.case_id);
      const updated=[{...entry,saved:Date.now()},...entries.filter(x=>x!==entry)];
      sessionStorage.setItem(key,JSON.stringify(updated));setEntries(updated);
      go(entry.status==="Complete"?"verdict":"court");
    }catch{fail("Unable to reopen this session. Check the backend connection.");}
    finally{wait(false);}
  }
  async function remove(e:Entry){
    if(locked){fail("Wait until the trial is idle before removing a link.");return;}
    if(!confirm("Delete this trial and its linked server checkpoint?"))return;
    wait(true);
    try{await erase(e.info.case_id,e.token);}
    catch{fail("Unable to delete the trial. Check your connection and try again.");return;}
    finally{wait(false);}
    if(e.info.case_id===(s?.case.case_id??stream?.case_id??archive?.info.case_id)){
      moot.open();setStream(undefined);view(undefined);sessionStorage.removeItem("legalArena.view");
    }
    const keep=entries.filter(x=>x!==e);
    setEntries(keep);sessionStorage.setItem(key,JSON.stringify(keep));
  }
  const info=s?.case??stream??archive?.info;
  const trial=s?transcript(s):stream?live:archive?.snapshot??demo;
  return <><Header page={page} go={go}/>
    <main className="wrap">
      {error&&<p role="alert">{error} <button onClick={()=>fail("")}>Dismiss</button></p>}
      {page==="court"&&stream&&live.error&&<button onClick={()=>{
        if(confirm("Restart the trial from round one? This may use more provider credits.")){
          setLive(initial);retry(n=>n+1);
        }
      }}>Restart simulation</button>}
      {moot.error&&!s&&<p role="alert">{moot.error} <button onClick={()=>moot.open()}>Disconnect</button></p>}
      {preview&&["simulate","moot","register","monitor","evaluations","editor"].includes(page)?
        <section className="inner prose"><h1>Explore the sample courtroom</h1>
          <p>This public preview uses a recorded example. Live simulations, Moot Court and server dashboards require a connected backend. No case submission is needed.</p>
          <button className="primary" onClick={()=>go("court")}>Review the sample trial →</button></section>:
      page==="home"?<Landing go={go}/>:page==="monitor"?<Monitor entries={entries}/>:page==="evaluations"?<Evaluations/>:page==="workspace"||page==="library"?<Workspace library={page==="library"} go={go} entries={entries} open={open} remove={remove}/>:
      page==="about"?<section className="inner prose"><h1>About LegalArena</h1><p>Practise Indian legal advocacy in three rounds. Watch AI advocates debate or take a side in Moot Court. The judge scores legal validity, logical coherence and precedent support out of ten each.</p>
        <p>Only use fictional or anonymized records. Your configured provider receives case data. This tab keeps trial history and session links. Moot Court checkpoints remain on the server. Model responses can contain errors. This is an educational simulation, not legal advice.</p><button className="primary" onClick={()=>go("workspace")}>Open workspace →</button></section>:
      ["register","simulate","moot"].includes(page)?locked?<div className="inner"><p>Wait for this trial step to finish.</p><button onClick={()=>go("court")}>Return to court</button></div>:<CaseForm key={page} go={go} initial={page} onStart={start}/>:
      moot.restoring?<p>Restoring courtroom…</p>:<DebateView key={info?.case_id??"demo"} page={page} go={go} info={info??sample} trial={trial} moot={moot} demo={!info} archived={!!archive}/>}
    </main>
    <footer className="wrap legal">Educational simulation only</footer></>;
}
