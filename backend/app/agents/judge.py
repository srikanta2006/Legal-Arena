from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.generic import get_llm
from app.models.schemas import JudgeOutput
from app.graph.state import DebateState

def judge_node(state: DebateState) -> Dict[str, Any]:
    """
    Judge Agent Node for LangGraph.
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
5. If this is the final round (round_number >= max_rounds), provide a final verdict and a decisive factor.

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
        "required_clarifications": output.clarifications,
        "final_verdict": output.final_verdict,
        "decisive_factor": output.decisive_factor
    }
