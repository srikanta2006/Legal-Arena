from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.models.schemas import Case, LegalAnalysis

def get_llm():
    if settings.LLM_PROVIDER == "openai":
        return ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.2
        )
    else:
        raise ValueError(f"Unsupported LLM Provider: {settings.LLM_PROVIDER}")

def analyze_case(case: Case) -> LegalAnalysis:
    """
    Phase 4: Generic Legal Agent
    Analyzes a case and returns a structured LegalAnalysis.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(LegalAnalysis)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert generic Legal Agent.
Your responsibilities:
1. Understand case facts.
2. Identify relevant legal issues.
3. Retrieve relevant legal authorities (based on your knowledge for now).
4. Construct a legal argument.
5. Cite authorities.
6. Identify weaknesses in the argument.

IMPORTANT RULES:
- Do not fabricate legal citations. If you cannot find supporting legal authority, you must say so.
- Never invent case names, citations, sections, judgments, or legal provisions.
- Output MUST be structured according to the provided schema.
"""),
        ("user", """Please analyze the following case:
Title: {title}
Jurisdiction: {jurisdiction}
Applicable Laws: {applicable_laws}

Facts:
{facts}

Legal Question:
{legal_question}
""")
    ])
    
    chain = prompt | structured_llm
    
    analysis = chain.invoke({
        "title": case.title,
        "jurisdiction": case.jurisdiction,
        "applicable_laws": ", ".join(case.applicable_laws),
        "facts": case.facts,
        "legal_question": case.legal_question
    })
    
    return analysis
