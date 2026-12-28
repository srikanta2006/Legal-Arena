export interface CaseCreate {
  title: string;
  facts: string;
  legal_question: string;
  jurisdiction: string;
  applicable_laws: string[];
}

export interface Case extends CaseCreate {
  case_id: string;
  created_at: string;
}

interface Score {
  legal_validity: number;
  logical_coherence: number;
  precedent_support: number;
}

export type Scores = { prosecution: Score; defence: Score };
export type PublicPoint = {
  issue:string; rule:string; application:string|null; conclusion:string;
  premise:number; responds_to:string|null; response:string;
};
export type PublicIssues = {submissions:Partial<Record<"prosecution"|"defence",PublicPoint>>};
export type Authority = { case_name: string; citation: string; relevant_text?: string; metadata?: {source?: string; page_start?: number; chunk_id?:string;document_type?:string} };

export interface Verdict {
  strongest_prosecution?: string;
  strongest_defence?: string;
  decisive_issue?: string;
  verdict: string;
  legal_reasoning: string;
  what_turned_the_case: string;
  decisive_round: number;
  round_impacts: { round_number: number; impact: string }[];
  key_authorities: string[];
}

export type StreamEvent =
  | { event: 'case_started'; case_id: string }
  | { event: 'round_started'; round_number: number }
  | { event: 'prosecution_completed'; data: { prosecution_argument: string; prosecution_sources: Authority[] } }
  | { event: 'defence_completed'; data: { defence_argument: string; defence_sources: Authority[] } }
  | { event: 'judge_completed'; data: { judge_observations: string; judge_scores: Scores; judge_questions: string[]; required_clarifications: string[];issue_record?:PublicIssues } }
  | { event: 'final_verdict_completed'; data: { final_verdict_details: Verdict } }
  | { event: 'debate_completed' }
  | { event: 'error'; message: string };
