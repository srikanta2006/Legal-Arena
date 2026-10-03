from langgraph.graph import StateGraph, END
from app.graph.state import DebateState
from app.agents.prosecution import prosecution_node
from app.agents.defence import defence_node
from app.agents.judge import judge_node, final_verdict_node

def increment_round(state: DebateState):
    return {"round_number": state.get("round_number", 1) + 1}

def create_debate_graph():
    workflow = StateGraph(DebateState)
    
    # Add nodes
    workflow.add_node("prosecution", prosecution_node)
    workflow.add_node("defence", defence_node)
    workflow.add_node("judge", judge_node)
    workflow.add_node("final_verdict", final_verdict_node)
    workflow.add_node("increment_round", increment_round)
    
    # Add edges
    workflow.set_entry_point("prosecution")
    workflow.add_edge("prosecution", "defence")
    workflow.add_edge("defence", "judge")
    
    # Conditional edge from judge
    workflow.add_conditional_edges(
        "judge",
        lambda state: "increment_round" if state.get("round_number", 1) < state.get("max_rounds", 3) else "final_verdict",
        {
            "increment_round": "increment_round",
            "final_verdict": "final_verdict"
        }
    )
    
    workflow.add_edge("increment_round", "prosecution")
    workflow.add_edge("final_verdict", END)
    
    return workflow.compile()
