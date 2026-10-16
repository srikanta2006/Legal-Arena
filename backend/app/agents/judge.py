from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.generic import get_llm
from app.models.schemas import JudgeOutput, FinalVerdictOutput
from app.graph.state import DebateState

def judge_node(state: DebateState) -> Dict[str, Any]:
    """
    Judge Agent Node for LangGraph.
    Evaluates mid-trial arguments and provides scores and questions.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(JudgeOutput)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the Judge Agent in a legal debate.
Your responsibilities:
1. Evaluate the arguments presented by the Prosecution and Defence.
2. Score both sides on a scale of 0-10 for:
   - Legal validity
   - Logical coherence
   - Precedent support
3. Provide written observations explaining your scoring.
4. If there are unresolved issues or missing links, output questions or required clarifications for the agents to address in the next round.

You must be impartial and base your evaluation strictly on the arguments and cited authorities provided.
"""),
        ("user", """Case Facts: {case_facts}
Legal Question: {legal_question}
Current Round: {round_number}
Max Rounds: {max_rounds}

Prosecution Argument:
{prosecution_argument}

Defence Argument:
{defence_argument}
""")
    ])
    
    chain = prompt | structured_llm
    
    # Execute chain
    output: JudgeOutput = chain.invoke({
        "case_facts": state["case_facts"],
        "legal_question": state["legal_question"],
        "round_number": state.get("round_number", 1),
        "max_rounds": state.get("max_rounds", 3),
        "prosecution_argument": state.get("prosecution_argument", "No argument presented."),
        "defence_argument": state.get("defence_argument", "No argument presented.")
    })
    
    return {
        "judge_observations": output.observations,
        "judge_scores": output.scores,
        "judge_questions": output.questions,
        "required_clarifications": output.clarifications
    }

def final_verdict_node(state: DebateState) -> Dict[str, Any]:
    """
    Final Verdict Node for LangGraph.
    Provides the final reasoned verdict after all debate rounds.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(FinalVerdictOutput)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the Judge Agent delivering the final verdict in a legal debate.
Your responsibilities:
1. Deliver a definitive final verdict.
2. Provide a legal reasoning summary.
3. Identify the strongest prosecution argument and strongest defence argument.
4. List the key authorities relied upon.
5. Identify the decisive legal issue.
6. Provide a concise "what turned the case" summary highlighting the decisive argumentative or legal shift in the debate.

Do not expose any hidden chain-of-thought. Return a concise, evidence-grounded explanation.
"""),
        ("user", """Case Facts: {case_facts}
Legal Question: {legal_question}

Final Prosecution Argument:
{prosecution_argument}

Final Defence Argument:
{defence_argument}

Judge's Final Observations:
{judge_observations}
""")
    ])
    
    chain = prompt | structured_llm
    
    output: FinalVerdictOutput = chain.invoke({
        "case_facts": state["case_facts"],
        "legal_question": state["legal_question"],
        "prosecution_argument": state.get("prosecution_argument", "None"),
        "defence_argument": state.get("defence_argument", "None"),
        "judge_observations": state.get("judge_observations", "None")
    })
    
    return {
        "final_verdict_details": output,
        "final_verdict": output.verdict,
        "decisive_factor": output.what_turned_the_case
    }
