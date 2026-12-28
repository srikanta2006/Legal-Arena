from unittest.mock import Mock

import pytest

from app.graph.nodes import private_call, PrivacyError
from app.rag.citations import CitationError, submission_rules
from app.rag.claims import UnsupportedClaim, ReviewUnavailable


def test_revisions_use_clean_inputs_and_reset_guidance():
    original = submission_rules()
    prompts = []

    def agent(data):
        assert not data["notes"]
        data["notes"].append("discarded")
        prompts.append(submission_rules())
        if len(prompts) == 1:
            raise CitationError()
        if len(prompts) == 2:
            raise UnsupportedClaim()
        return "verified"

    assert private_call(agent, {"notes": []}) == "verified"
    assert len(set(prompts)) == 3
    assert submission_rules() == original


@pytest.mark.parametrize("error,count", [
    (CitationError, 3), (UnsupportedClaim, 3),
    (ReviewUnavailable, 1), (PrivacyError, 1),
])
def test_failure_never_publishes_unverified_output(error, count):
    agent = Mock(side_effect=error)
    with pytest.raises(error):
        private_call(agent, {})
    assert agent.call_count == count


@pytest.mark.parametrize("delay", ["2", "120"])
def test_provider_backoff_is_bounded(monkeypatch, delay):
    import httpx
    from app.services import llm

    response = httpx.Response(429, headers={"retry-after": delay},
                              request=httpx.Request("POST", "https://example.org"))
    error = llm.RateLimitError("throttled", response=response, body=None)
    chain = Mock()
    chain.invoke.side_effect = [error, "ok"]
    sleep = Mock()
    monkeypatch.setattr(llm.time, "sleep", sleep)
    if delay == "2":
        assert llm.invoke_with_backoff(chain, {}) == "ok"
        sleep.assert_called_once_with(3)
    else:
        with pytest.raises(llm.ProviderLimitError):
            llm.invoke_with_backoff(chain, {})
        sleep.assert_not_called()


def test_provider_outage_hides_request_details():
    import httpx
    from openai import APIConnectionError
    from app.services.llm import ProviderUnavailable, invoke_with_backoff
    chain = Mock()
    chain.invoke.side_effect = APIConnectionError(request=httpx.Request("POST", "https://example.org/private"))
    with pytest.raises(ProviderUnavailable) as error:
        invoke_with_backoff(chain, {})
    assert "private" not in str(error.value)
