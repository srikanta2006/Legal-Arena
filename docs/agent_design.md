# Agent Design Specification - LegalArena

LegalArena uses a LangGraph-orchestrated debate system simulating a legal courtroom.

## Agents
1. **Prosecution Agent**: Analyzes case facts, retrieves supporting authorities, constructs offensive arguments, and responds to defence counter-arguments.
2. **Defence Agent**: Formulates defensive legal arguments, finds exculpatory precedents, and identifies weaknesses in the prosecution's case.
3. **Judge Agent**: Evaluates the adversarial debate, scores arguments for legal validity and logical coherence, intervenes for clarifications, and delivers a final reasoned verdict.

## Debate privacy boundaries

Every invocation compiles a fresh LangGraph with separate Prosecution and Defence
memory closures. Only the five DebateInput fields enter the graph. No checkpointer
or database holds strategy memory. Restarting a debate starts both sides fresh.
The graph factory exposes invoke, ainvoke, stream, astream and astream_events.

| Recipient | Allowed inputs |
| --- | --- |
| Advocate | Case facts, legal question, laws, round, latest opposing public submission, judicial questions and clarifications, own structured memory and own retrieved evidence |
| Round Judge | Facts, question, round and limit, prior public rounds, both current submissions and their cited sources |
| Verdict Judge | All completed public rounds, facts and legal question |
| Browser | Public completed turns, cited sources, scores, questions, verdict, status and sanitized errors |

Adapters copy and validate inputs and allowlist updates. Retrieval queries and
uncited results live inside each turn. A shared, read-only corpus can independently
return the same authority to both sides. Private calls use a fresh context with
LangSmith tracing disabled. The application does not request or persist hidden
reasoning. Suspected echoes of internal fields, full queries and longer verbatim
strategy notes fail the turn. These checks can reject ordinary repeated language
and cannot detect every paraphrase or encoded disclosure.

This is application-level isolation for trusted backend code. It is not a process
sandbox or a guarantee of confidentiality from the configured model or embedding
provider. Each model sees its own prompt. Do not configure shared provider-side
conversation history. Public case text and opposing submissions are untrusted.

Run python -m pytest tests/test_isolation.py -q from backend. Tests exercise
three-round concurrent runs, failure recovery, requests through FastAPI, graph
events, prompt isolation, mutation and injected fields using provider doubles.


## Judicial history

After each successful evaluation, the judge appends one PublicRound snapshot.
It includes both arguments, the sources each side cited, scores, observations,
questions and requested clarifications. The transcript exists for the lifetime
of a debate. It is excluded from advocate inputs and cannot be seeded by callers.

Both judicial prompts use the chronological record. Each cited passage is checked
against the corpus and sent once, with side and round associations retained.
The verdict requires a finding for every round in order, a valid decisive round,
and a nonempty explanation of what turned the case. The courtroom displays the
findings in an expandable list. Validation enforces coverage and citation origin.
It cannot establish that a model's interpretation is substantively correct.
Long trials must fit the configured provider's context window. No earlier turns
are silently dropped. Run python -m pytest tests/test_history.py tests/test_isolation.py
from backend to exercise these boundaries.
