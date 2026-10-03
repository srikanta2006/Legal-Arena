from app.graph.state import DebateState
from app.models.schemas import Source, JudgeScores, AgentScores

def test_debate_state_creation():
    state: DebateState = {
        "case_facts": "The defendant was found at the scene.",
        "legal_question": "Is the defendant guilty?",
        "round_number": 1,
        "prosecution_argument": "The defendant is guilty because he was at the scene.",
        "prosecution_sources": [
            Source(
                document_id="doc1",
                case_name="State vs. Test",
                citation="2026 Test 123",
                relevant_text="Presence at scene implies guilt."
            )
        ],
        "prosecution_memory": ["Argued presence implies guilt."],
        "defence_argument": "Mere presence does not imply guilt.",
        "defence_sources": [],
        "defence_memory": [],
        "judge_observations": "The prosecution has made a circumstantial case.",
        "judge_scores": JudgeScores(
            prosecution=AgentScores(legal_validity=7, logical_coherence=8, precedent_support=5),
            defence=AgentScores(legal_validity=8, logical_coherence=9, precedent_support=0)
        ),
        "debate_history": ["Round 1 completed."],
        "final_verdict": None,
        "decisive_factor": None
    }
    
    assert state["round_number"] == 1
    assert len(state["prosecution_sources"]) == 1
    assert state["judge_scores"] is not None
    assert state["judge_scores"].prosecution.legal_validity == 7
