from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.generic import get_llm
from app.models.schemas import AgentOutput
from app.graph.state import DebateState
from app.rag.retriever import retrieve

def defence_node(state: DebateState) -> Dict[str, Any]:
    """
    Defence Agent Node for LangGraph.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(AgentOutput)
    
    # Independent retrieval for defence strategy
    query = f"Defence arguments and exceptions for: {state['legal_question']} given facts: {state['case_facts']}"
    retrieved_docs = retrieve(query, top_k=3)
    
    # Format retrieved sources to inject into the prompt
    sources_text = "\n\n".join(
        f"Source: {doc.metadata.get('case_name', 'Unknown')}\nCitation: {doc.metadata.get('citation', 'Unknown')}\nText: {doc.page_content}"
        for doc in retrieved_docs
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the Defence Agent in a legal debate.
Your responsibilities:
1. Construct a strong defence argument based on the case facts and legal question.
2. Cite the provided retrieved authorities appropriately.
3. Identify and attack weaknesses in the prosecution's previous arguments.
4. Maintain a strategy memory to avoid repetition in future rounds.
5. Answer any questions and address any clarifications requested by the Judge from the previous round.

You MUST NEVER fabricate citations. Only use the provided retrieved authorities.
"""),
        ("user", """Case Facts: {case_facts}
Legal Question: {legal_question}
Round Number: {round_number}

Previous Defence Memory: {memory}

Previous Prosecution Argument: {prosecution_argument}

Judge's Questions: {judge_questions}
Judge's Required Clarifications: {required_clarifications}

Retrieved Legal Authorities:
{authorities}
""")
    ])
    
    chain = prompt | structured_llm
    
    memory_obj = state.get("defence_memory")
    memory_str = memory_obj.model_dump_json(indent=2) if memory_obj else "None (First Round)"

    # Execute chain
    output: AgentOutput = chain.invoke({
        "case_facts": state["case_facts"],
        "legal_question": state["legal_question"],
        "round_number": state.get("round_number", 1),
        "memory": memory_str,
        "prosecution_argument": state.get("prosecution_argument", "None (First Round)"),
        "judge_questions": "\n".join(state.get("judge_questions", [])) or "None",
        "required_clarifications": "\n".join(state.get("required_clarifications", [])) or "None",
        "authorities": sources_text if sources_text else "No specific authorities retrieved."
    })
    
    return {
        "defence_argument": output.argument,
        "defence_sources": output.sources,
        "defence_memory": output.memory
    }
