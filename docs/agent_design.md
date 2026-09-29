# Agent Design Specification - LegalArena

LegalArena uses a LangGraph-orchestrated debate system simulating a legal courtroom.

## Agents
1. **Prosecution Agent**: Analyzes case facts, retrieves supporting authorities, constructs offensive arguments, and responds to defence counter-arguments.
2. **Defence Agent**: Formulates defensive legal arguments, finds exculpatory precedents, and identifies weaknesses in the prosecution's case.
3. **Judge Agent**: Evaluates the adversarial debate, scores arguments for legal validity and logical coherence, intervenes for clarifications, and delivers a final reasoned verdict.
