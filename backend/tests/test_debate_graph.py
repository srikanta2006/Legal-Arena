import pytest
from unittest.mock import patch, MagicMock
from app.graph.state import DebateState
from app.graph.debate_graph import create_debate_graph

@patch("app.graph.debate_graph.prosecution_node")
@patch("app.graph.debate_graph.defence_node")
@patch("app.graph.debate_graph.judge_node")
@patch("app.graph.debate_graph.final_verdict_node")
def test_create_debate_graph(mock_final, mock_judge, mock_defence, mock_prosecution):
    # Mock node behaviors to just return some state updates
    def mock_pros(state):
        return {"prosecution_argument": "Pros Arg"}
    def mock_def(state):
        return {"defence_argument": "Def Arg"}
    def mock_jud(state):
        return {
            "judge_observations": "Jud Obs",
            "judge_questions": [],
            "required_clarifications": []
        }
    def mock_final_func(state):
        return {"final_verdict_details": "Mock Final"}
        
    mock_prosecution.side_effect = mock_pros
    mock_defence.side_effect = mock_def
    mock_judge.side_effect = mock_jud
    mock_final.side_effect = mock_final_func

    graph = create_debate_graph()
    
    initial_state = {
        "case_facts": "Fact",
        "legal_question": "Question",
        "round_number": 1,
        "max_rounds": 1
    }
    
    # Since max_rounds is 1, it should run once and then route to final_verdict
    result = graph.invoke(initial_state)
    
    assert result["prosecution_argument"] == "Pros Arg"
    assert result["defence_argument"] == "Def Arg"
    assert result["judge_observations"] == "Jud Obs"
    assert result["final_verdict_details"] == "Mock Final"
    assert result["round_number"] == 1
    
    # Test multiple rounds
    initial_state_2 = {
        "case_facts": "Fact",
        "legal_question": "Question",
        "round_number": 1,
        "max_rounds": 2
    }
    
    result_2 = graph.invoke(initial_state_2)
    assert result_2["round_number"] == 2
