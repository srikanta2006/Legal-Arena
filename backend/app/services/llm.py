from langchain_openai import ChatOpenAI
from openai import APIError, RateLimitError
import time
from contextvars import ContextVar
from random import uniform
from openai import APIConnectionError
from app.config import settings, provider_url
from app import observability as obs

deadline = ContextVar("trial_deadline", default=None)


def remaining():
    end = deadline.get()
    if end is None:
        return settings.PROVIDER_TIMEOUT_SECONDS
    left = end - time.monotonic()
    if left <= 0:
        raise TimeoutError()
    return min(left, settings.PROVIDER_TIMEOUT_SECONDS)



class ProviderLimitError(Exception):
    """The model provider could not accept this request within the retry window."""


class ProviderUnavailable(Exception):
    """Safe error for public transports. Never forward SDK exception text."""


def invoke_with_backoff(chain, payload):
    """One retry owner. Only retry transient conditions inside the trial budget."""
    for attempt in range(settings.PROVIDER_RETRIES + 1):
        remaining()
        try:
            with obs.scope(attempt=attempt+1):
                return chain.invoke(payload)
        except RateLimitError as exc:
            delay = exc.response.headers.get("retry-after")
            try:
                seconds = float(delay) if delay else 2 ** attempt
            except ValueError:
                raise ProviderLimitError() from None
            if (exc.code in {"insufficient_quota", "billing_hard_limit_reached"}
                    or not 0 <= seconds <= 60 or attempt >= settings.PROVIDER_RETRIES):
                raise ProviderLimitError() from None
            wait = seconds + 1
        except APIError as exc:
            transient = isinstance(exc, APIConnectionError) or getattr(exc, "status_code", 0) in {
                408, 500, 502, 503, 504}
            if not transient or attempt >= settings.PROVIDER_RETRIES:
                raise ProviderUnavailable() from None
            wait = 2 ** attempt + uniform(0, 0.5)
        if deadline.get() is not None and time.monotonic() + wait >= deadline.get():
            raise TimeoutError()
        with obs.span("retry", attempt=attempt+2):
            time.sleep(wait)


def capture_usage(result, fields):
    # Never export message objects or retain callback inputs.
    try:
        usage = (result.llm_output or {}).get("token_usage") or {}
        if not usage and result.generations:
            usage = result.generations[0].message.usage_metadata or {}
        for key, alias in [("input_tokens","prompt_tokens"), ("output_tokens","completion_tokens"),
                           ("total_tokens","total_tokens")]:
            value = usage.get(key, usage.get(alias))
            if type(value) is int and value >= 0:
                fields[key] = value
    except Exception:
        return


class CourtroomChat(ChatOpenAI):
    """Collect numeric usage once per transport call, before structured parsing."""

    def _generate(self, *args, **kwargs):
        with obs.span("model", provider=settings.LLM_PROVIDER, model=self.model_name) as fields:
            response = super()._generate(*args, **kwargs)
            if settings.TOKEN_USAGE_TRACKING:
                capture_usage(response, fields)
            return response

    def with_structured_output(self, schema, **kwargs):
        return super().with_structured_output(schema, method="function_calling", **kwargs)


class GroqChat(CourtroomChat):
    """GPT-OSS supports native schema output. Retain tools for older Groq models."""
    def with_structured_output(self, schema, **kwargs):
        if self.model_name.startswith("openai/gpt-oss-"):
            return ChatOpenAI.with_structured_output(self, schema, method="json_schema", **kwargs)
        return super().with_structured_output(schema, **kwargs)


class OllamaChat(CourtroomChat):
    """Use Ollama's JSON schema support, including for models without tool calling."""

    def with_structured_output(self, schema, **kwargs):
        return ChatOpenAI.with_structured_output(self, schema, method="json_schema", **kwargs)


def get_llm():
    provider = settings.LLM_PROVIDER
    url = provider_url(provider, settings.LLM_BASE_URL)
    options = dict(base_url=url, timeout=remaining(), max_retries=0)
    if provider == "ollama":
        model = settings.OLLAMA_MODEL or settings.LLM_MODEL
        if not settings.OLLAMA_MODEL and (model == "gpt-4o" or model.startswith("openai/gpt-oss-")):
            model = "llama3:latest"
        return OllamaChat(model=model, api_key="ollama", temperature=0, **options)
    if provider == "groq":
        key = settings.GROQ_API_KEY
        if not key and (settings.OPENAI_API_KEY or "").startswith("gsk_"):
            key = settings.OPENAI_API_KEY
        if not key:
            raise ProviderUnavailable()
        model = settings.GROQ_MODEL or settings.LLM_MODEL
        if not settings.GROQ_MODEL and (":" in model or model in {"gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"}):
            model = "openai/gpt-oss-120b"
        return GroqChat(model=model, api_key=key, temperature=0, **options)
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.startswith("gsk_"):
        raise ProviderUnavailable()
    return CourtroomChat(model=settings.LLM_MODEL, api_key=settings.OPENAI_API_KEY,
                         temperature=0.2, **options)
