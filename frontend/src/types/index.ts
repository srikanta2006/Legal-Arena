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

export interface StreamEvent {
  event: string;
  node?: string;
  round_number?: number;
  case_id?: string;
  data?: any;
  message?: string;
}

export interface DebateMessage {
  id: string;
  role: 'prosecution' | 'defence' | 'judge' | 'system';
  content: string;
  timestamp: Date;
  details?: any; // Scores, sources, etc.
  is_streaming?: boolean;
  raw_buffer?: string;
}
