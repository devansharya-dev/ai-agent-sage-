
from sage.core.state import AgentState


def test_retry_failure_updates_counters():
    state = AgentState()

    state.record_retry_failure(
        ConnectionError("Ollama unavailable")
    )

    assert state.retry_count == 1
    assert state.failed_retries == 1
    assert state.successful_retries == 0
    assert state.last_retry_error == "Ollama unavailable"


def test_retry_success_updates_counters():
    state = AgentState()

    state.record_retry_success()

    assert state.retry_count == 1
    assert state.successful_retries == 1
    assert state.failed_retries == 0


def test_multiple_retry_attempts_are_tracked():
    state = AgentState()

    state.record_retry_failure(
        ConnectionError("First failure")
    )
    state.record_retry_failure(
        ConnectionError("Second failure")
    )
    state.record_retry_success()

    assert state.retry_count == 3
    assert state.failed_retries == 2
    assert state.successful_retries == 1


def test_retry_events_are_added_to_execution_history():
    state = AgentState()

    state.record_retry_failure(
        ConnectionError("Connection lost")
    )
    state.record_retry_success()

    actions = [
        event["action"]
        for event in state.execution_history
    ]

    assert "retry_failed" in actions
    assert "retry_succeeded" in actions
