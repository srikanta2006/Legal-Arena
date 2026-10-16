from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.models.schemas import Case, LegalAnalysis

def get_llm():
    # Detect Groq via provider, explicit GROQ_API_KEY, or gsk_ key prefix
    is_groq = (
        settings.LLM_PROVIDER == "groq"
        or bool(settings.GROQ_API_KEY)
        or bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.startswith("gsk_"))
    )
    
    if is_groq:
        api_key = settings.GROQ_API_KEY or settings.OPENAI_API_KEY
        base_url = settings.LLM_BASE_URL or "https://api.groq.com/openai/v1"
        # If user left default OpenAI model name in .env, switch to top Groq model
        model = settings.LLM_MODEL if settings.LLM_MODEL not in ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"] else "openai/gpt-oss-120b"
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=0.2
        )
    elif settings.LLM_PROVIDER == "openai":
        kwargs = {
            "model": settings.LLM_MODEL,
            "api_key": settings.OPENAI_API_KEY,
            "temperature": 0.2
        }
        if settings.LLM_BASE_URL:
            kwargs["base_url"] = settings.LLM_BASE_URL
        return ChatOpenAI(**kwargs)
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
