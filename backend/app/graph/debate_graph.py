from copy import deepcopy

from langgraph.graph import StateGraph, END
from app.graph.state import DebateInput, DebateState
from app.graph.nodes import advocate, judicial
from app.agents.prosecution import prosecution_node
from app.agents.defence import defence_node
from app.agents.judge import judge_node, final_verdict_node

def increment_round(state: DebateState):
    return {"round_number": state.get("round_number", 1) + 1}

def _new_run(*, prosecution_agent=None, defence_agent=None):
    workflow = StateGraph(DebateState, input_schema=DebateInput)
    
    # Add nodes
    workflow.add_node("prosecution", advocate("prosecution", prosecution_agent or prosecution_node))
    workflow.add_node("defence", advocate("defence", defence_agent or defence_node))
    workflow.add_node("judge", judicial(judge_node))
    workflow.add_node("final_verdict", judicial(final_verdict_node, final=True))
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


def _initial(data):
    # Filter before graph callbacks see the root input, including on direct SDK calls.
    return {key: deepcopy(data[key]) for key in DebateInput.__annotations__ if key in data}


class DebateGraph:
    """Never reuse a compiled closure with another invocation, even concurrently."""

    def invoke(self, input, *args, **kwargs):
        return _new_run().invoke(_initial(input), *args, **kwargs)

    async def ainvoke(self, input, *args, **kwargs):
        return await _new_run().ainvoke(_initial(input), *args, **kwargs)

    def stream(self, input, *args, **kwargs):
        return _new_run().stream(_initial(input), *args, **kwargs)

    def astream(self, input, *args, **kwargs):
        return _new_run().astream(_initial(input), *args, **kwargs)

    def astream_events(self, input, *args, **kwargs):
        return _new_run().astream_events(_initial(input), *args, **kwargs)


def create_debate_graph():
    return DebateGraph()
