import type {StreamEvent} from "@/types";
import {api} from "./trial";

export const credential = (id:string)=>"legalArena.case."+id;

export function caseHeaders(id:string){
  return {"X-Case-Token":sessionStorage.getItem(credential(id))??""};
}

export async function publicMessage(response:Response){
  const data=await response.json().catch(()=>null);
  const wait=response.headers.get("Retry-After");
  return (data?.error?.message || "Could not complete the request.")+
    (wait?" Retry in "+wait+" seconds.":"");
}

export async function streamTrial(id:string, signal:AbortSignal, publish:(event:StreamEvent)=>void,rerun=false){
  const response=await fetch(api+"/api/debate/stream/"+encodeURIComponent(id)+"?max_rounds=3"+(rerun?"&rerun=true":""),{
    headers:caseHeaders(id),signal,cache:"no-store",redirect:"error"
  });
  if(!response.ok || !response.body){
    publish({event:"error",message:await publicMessage(response)});
    return;
  }
  const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending="";
  try{
    while(!signal.aborted){
      const {value,done}=await reader.read();
      if(done)break;
      pending+=value;
      const frames=pending.split(/\r?\n\r?\n/);
      pending=frames.pop()??"";
      for(const frame of frames){
        if(!frame.startsWith("data:"))continue;
        const event:StreamEvent=JSON.parse(frame.slice(5));
        publish(event);
        if(event.event==="error"||event.event==="debate_completed")return;
      }
    }
    if(!signal.aborted)throw new Error("Incomplete stream");
  }finally{await reader.cancel();}
}

export async function erase(id:string,token?:string){
  const key=credential(id);
  if(sessionStorage.getItem(key)){
    const r=await fetch(api+"/api/cases/"+encodeURIComponent(id),{
      method:"DELETE",headers:caseHeaders(id),redirect:"error"
    });
    if(!r.ok && ![404,410].includes(r.status))throw new Error();
  }
  if(token){
    const r=await fetch(api+"/api/moot",{method:"DELETE",headers:{"X-Moot-Session":token},redirect:"error"});
    if(!r.ok && ![404,410].includes(r.status))throw new Error();
  }
  sessionStorage.removeItem(key);
}
