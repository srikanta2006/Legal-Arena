from app.rag.citations import RULES, NO_SUPPORT, evidence, describe, select, check_prose
from app.rag.retriever import retrieve
from app.services.llm import get_llm
from app.rag.claims import verify_claims
from langchain_core.prompts import ChatPromptTemplate
from app.models.schemas import Case, LegalAnalysis, AnalysisDraft

def analyze_case(case: Case) -> LegalAnalysis:
    """
    Phase 4: Generic Legal Agent
    Analyzes a case and returns a structured LegalAnalysis.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(AnalysisDraft)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert generic Legal Agent.
Your responsibilities:
1. Understand case facts.
2. Identify relevant legal issues.
3. Evaluate only the supplied authorities.
4. Construct a legal argument.
5. Cite authorities.
6. Identify weaknesses in the argument.

IMPORTANT RULES:
- Do not fabricate legal citations. If you cannot find supporting legal authority, you must say so.
- Never invent case names, citations, sections, judgments, or legal provisions.
- Output MUST be structured according to the provided schema.
""" + RULES),
        ("user", """Please analyze the following case:
Title: {title}
Jurisdiction: {jurisdiction}
Applicable Laws: {applicable_laws}

Facts:
{facts}

Legal Question:
{legal_question}
Evidence: {evidence}
""")
    ])
    
    chain = prompt | structured_llm
    
    allowed = evidence(retrieve(f"{case.legal_question} {case.facts}",
                                applicable_laws=case.applicable_laws))
    analysis = chain.invoke({
        "evidence": describe(allowed),
        "title": case.title,
        "jurisdiction": case.jurisdiction,
        "applicable_laws": ", ".join(case.applicable_laws),
        "facts": case.facts,
        "legal_question": case.legal_question
    })
    
    sources = select(analysis.authorities, allowed)
    fields = analysis.model_dump(exclude={"authorities"})
    check_prose(*fields.values())
    verify_claims([analysis.argument, *analysis.legal_issues, *analysis.assumptions, *analysis.weaknesses], sources)
    if not sources:
        fields["argument"] += "\n\n" + NO_SUPPORT
    return LegalAnalysis(**fields, authorities=sources, statutory_provisions=[
        s.citation for s in sources if s.metadata["document_type"] == "Statute"
    ])
