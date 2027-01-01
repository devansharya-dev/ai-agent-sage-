
import httpx
import pytest

from unittest.mock import Mock, patch

from sage.core.state import AgentState
from sage.llm.ollama_client import OllamaClient


def create_client(max_attempts=3):
    client = OllamaClient(
        max_attempts=max_attempts,
        base_delay=1,
        max_delay=4,
    )
    client.client = Mock()
    return client


def test_successful_request_needs_no_retry():
    client = create_client()
    state = AgentState()

    client.client.generate.return_value = {
        "response": "Hello from SAGE"
    }

    result = client.generate("Hello", state=state)

    assert result == "Hello from SAGE"
    assert client.client.generate.call_count == 1
    assert state.retry_count == 0


@patch("sage.llm.ollama_client.time.sleep")
def test_recovers_after_temporary_failure(mock_sleep):
    client = create_client()
    state = AgentState()

    client.client.generate.side_effect = [
        httpx.ConnectError("Temporary connection failure"),
        {"response": "Recovered successfully"},
    ]

    result = client.generate("Hello", state=state)

    assert result == "Recovered successfully"
    assert client.client.generate.call_count == 2
    assert state.retry_count == 2
    assert state.failed_retries == 1
    assert state.successful_retries == 1
    mock_sleep.assert_called_once_with(1)


@patch("sage.llm.ollama_client.time.sleep")
def test_stops_after_maximum_attempts(mock_sleep):
    client = create_client(max_attempts=3)
    state = AgentState()

    client.client.generate.side_effect = (
        httpx.ConnectError("Ollama unavailable")
    )

    with pytest.raises(httpx.ConnectError):
        client.generate("Hello", state=state)

    assert client.client.generate.call_count == 3
    assert state.retry_count == 3
    assert state.failed_retries == 3
    assert state.successful_retries == 0
    assert state.last_retry_error == "Ollama unavailable"
    assert mock_sleep.call_count == 2


@patch("sage.llm.ollama_client.time.sleep")
def test_exponential_backoff(mock_sleep):
    client = create_client(max_attempts=4)

    client.client.generate.side_effect = [
        httpx.ConnectError("Failure 1"),
        httpx.ConnectError("Failure 2"),
        httpx.ConnectError("Failure 3"),
        {"response": "Success"},
    ]

    result = client.generate("Hello")

    assert result == "Success"
    assert mock_sleep.call_args_list[0].args == (1,)
    assert mock_sleep.call_args_list[1].args == (2,)
    assert mock_sleep.call_args_list[2].args == (4,)


def test_invalid_max_attempts_is_rejected():
    with pytest.raises(ValueError):
        OllamaClient(max_attempts=0)
