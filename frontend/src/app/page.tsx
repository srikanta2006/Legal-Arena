"use client";

import { useState } from "react";
import DebateView from "@/components/DebateView";
import {useMoot} from "@/components/moot";
import { Case } from "@/types";

export default function Home() {
  const [trial, setTrial] = useState<Case | null>(null);
  const moot=useMoot();
  if(moot.restoring)return <p role="status">Opening courtroom…</p>;
  if(moot.error&&!moot.ticket)return <div role="alert">{moot.error} <button onClick={()=>moot.open()}>Forget session</button></div>;
  const active=moot.ticket?.session.case??trial;
  return <DebateView key={active?.case_id ?? "sample"} trial={active} moot={moot}
    changeCase={next=>{moot.open();setTrial(next);}} />;
}
