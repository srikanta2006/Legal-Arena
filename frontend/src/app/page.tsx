"use client";

import { useState } from "react";
import DebateView from "@/components/DebateView";
import { Case } from "@/types";

export default function Home() {
  const [trial, setTrial] = useState<Case | null>(null);
  return <DebateView key={trial?.case_id ?? "sample"} trial={trial} changeCase={setTrial} />;
}
