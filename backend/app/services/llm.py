from langchain_openai import ChatOpenAI
from openai import RateLimitError
import time
from urllib.parse import urlsplit
from app.config import settings


class ProviderLimitError(Exception):
    """The model provider could not accept this request within the retry window."""


def invoke_with_backoff(chain, payload):
    """Retry only a short provider throttle, never a long quota exhaustion."""
    try:
        return chain.invoke(payload)
    except RateLimitError as exc:
        delay = exc.response.headers.get("retry-after", "30")
        try:
            seconds = float(delay)
        except ValueError:
            raise ProviderLimitError() from None
        if not 0 <= seconds <= 60:
            raise ProviderLimitError() from None
    time.sleep(seconds + 1)
    try:
        return chain.invoke(payload)
    except RateLimitError:
        raise ProviderLimitError() from None


class OllamaChat(ChatOpenAI):
    """Use Ollama's JSON schema support, including for models without tool calling."""

    def with_structured_output(self, schema, **kwargs):
        return super().with_structured_output(schema, method="json_schema", **kwargs)


def get_llm():
    if settings.LLM_PROVIDER.lower() == "ollama":
        url = (settings.LLM_BASE_URL or "http://127.0.0.1:11434/v1").rstrip("/")
        parsed = urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
                or parsed.username or parsed.query or parsed.fragment or parsed.path not in {"", "/v1"}):
            raise ValueError("Ollama requires a local HTTP endpoint")
        model = settings.LLM_MODEL if settings.LLM_MODEL != "gpt-4o" else "llama3:latest"
        return OllamaChat(
            model=model, api_key="ollama", base_url=url if parsed.path else url + "/v1",
            temperature=0, timeout=180, max_retries=0,
        )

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
