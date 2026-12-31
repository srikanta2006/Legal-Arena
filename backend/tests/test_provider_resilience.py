"""Exercise provider throttling without sleeping or spending credits."""
from unittest.mock import Mock

import httpx
import pytest

from app.services import llm


def throttle(delay):
    response = httpx.Response(
        429, request=httpx.Request("POST", "https://example.invalid"),
        headers={"retry-after": delay},
    )
    return llm.RateLimitError("private diagnostic", response=response, body=None)


@pytest.mark.parametrize("delay", ["61", "-1", "NaN", "tomorrow"])
def test_quota_fails_without_retry(monkeypatch, delay):
    sleep = Mock()
    monkeypatch.setattr(llm.time, "sleep", sleep)
    chain = Mock()
    chain.invoke.side_effect = throttle(delay)
    with pytest.raises(llm.ProviderLimitError) as error:
        llm.invoke_with_backoff(chain, {})
    assert "private" not in str(error.value)
    chain.invoke.assert_called_once()
    sleep.assert_not_called()


@pytest.mark.parametrize("recover", [True, False])
def test_transient_throttle_only_retries_once(monkeypatch, recover):
    sleep = Mock()
    monkeypatch.setattr(llm.time, "sleep", sleep)
    chain = Mock()
    chain.invoke.side_effect = [throttle("2"), "ok" if recover else throttle("1")]
    if recover:
        assert llm.invoke_with_backoff(chain, {}) == "ok"
    else:
        with pytest.raises(llm.ProviderLimitError):
            llm.invoke_with_backoff(chain, {})
    sleep.assert_called_once_with(3)
    assert chain.invoke.call_count == 2


@pytest.mark.parametrize("status,retry", [(401, False), (500, True), (503, True)])
def test_provider_error_budget(monkeypatch, status, retry):
    from openai import APIStatusError
    sleep = Mock()
    monkeypatch.setattr(llm.time, "sleep", sleep)
    chain = Mock()
    error = APIStatusError("private diagnostic", response=httpx.Response(
        status, request=httpx.Request("POST", "https://example.invalid")), body=None)
    chain.invoke.side_effect = [error, "ok"]
    if retry:
        assert llm.invoke_with_backoff(chain, {}) == "ok"
        sleep.assert_called_once()
    else:
        with pytest.raises(llm.ProviderUnavailable):
            llm.invoke_with_backoff(chain, {})
        sleep.assert_not_called()
