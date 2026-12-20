

import requests
import pytest
from unittest.mock import Mock, patch

from app.services.llm_provider import (
    OllamaProvider,
    LLMProviderError,
    CircuitBreaker,
    CircuitBreakerOpenError,
)


# ---------------------------------------------------------
# TEST 1: Retry after a temporary connection failure
# ---------------------------------------------------------
def test_ollama_retries_after_connection_error():
    """
    Verify that OllamaProvider retries when the first
    connection attempt fails but the next attempt succeeds.
    """

    provider = OllamaProvider()

    # Simulate a successful Ollama response.
    successful_response = Mock()
    successful_response.json.return_value = {
        "message": {"content": "Test response"},
        "total_duration": 1_000_000_000,
        "eval_count": 10,
    }

    # First request fails; second request succeeds.
    with patch(
        "app.services.llm_provider.requests.post",
        side_effect=[
            requests.exceptions.ConnectionError("Connection failed"),
            successful_response,
        ],
    ) as mock_post:

        result = provider.generate("Test prompt")

    # Confirm the response is returned successfully.
    assert result == "Test response"

    # Confirm that one retry occurred.
    assert mock_post.call_count == 2


# ---------------------------------------------------------
# TEST 2: Fail after all retry attempts are exhausted
# ---------------------------------------------------------
def test_ollama_fails_after_max_retries():
    """
    Verify that the provider raises LLMProviderError
    after all configured connection retries fail.
    """

    provider = OllamaProvider()

    with patch(
        "app.services.llm_provider.requests.post",
        side_effect=requests.exceptions.ConnectionError(
            "Connection failed"
        ),
    ) as mock_post:

        # The provider should raise an error after retries.
        with pytest.raises(LLMProviderError):
            provider.generate("Test prompt")

    # max_retries=2 means 1 initial attempt + 2 retries.
    assert mock_post.call_count == 3


# ---------------------------------------------------------
# TEST 3: Circuit breaker opens after failure threshold
# ---------------------------------------------------------
def test_circuit_breaker_opens_after_failure_threshold():
    """
    Verify that the circuit breaker changes from CLOSED
    to OPEN after reaching its failure threshold.

    CLOSED = Requests are allowed.
    OPEN   = Requests are blocked temporarily.
    """

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=30,
    )

    # Simulate three consecutive failed operations.
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()

    # The breaker should now be OPEN.
    assert breaker.state == "OPEN"

    # New requests should be rejected while OPEN.
    with pytest.raises(CircuitBreakerOpenError):
        breaker.before_call()


# ---------------------------------------------------------
# TEST 4: Circuit breaker recovers after cooldown
# ---------------------------------------------------------
def test_circuit_breaker_recovers_after_cooldown(monkeypatch):
    """
    Verify that after the recovery timeout:
    1. OPEN changes to HALF_OPEN.
    2. One test request is allowed.
    3. Other requests are blocked during that test.
    4. Success changes the state to CLOSED.
    """

    # Use a controlled clock so the test does not wait 30 seconds.
    fake_time = [100.0]

    monkeypatch.setattr(
        "app.services.llm_provider.time.monotonic",
        lambda: fake_time[0],
    )

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=30,
    )

    # Open the circuit breaker.
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()

    assert breaker.state == "OPEN"

    # Simulate 31 seconds passing.
    fake_time[0] += 31

    # First request after cooldown is allowed as a probe.
    breaker.before_call()

    assert breaker.state == "HALF_OPEN"

    # Only one probe should be allowed at a time.
    with pytest.raises(CircuitBreakerOpenError):
        breaker.before_call()

    # Simulate successful recovery probe.
    breaker.record_success()

    # Breaker should return to normal operation.
    assert breaker.state == "CLOSED"


# ---------------------------------------------------------
# TEST 5: Circuit breaker reopens if recovery probe fails
# ---------------------------------------------------------
def test_circuit_breaker_reopens_after_failed_recovery(monkeypatch):
    """
    Verify that if the recovery probe fails:
    HALF_OPEN changes back to OPEN, and requests are blocked.
    """

    fake_time = [100.0]

    monkeypatch.setattr(
        "app.services.llm_provider.time.monotonic",
        lambda: fake_time[0],
    )

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=30,
    )

    # Trigger the failure threshold and open the breaker.
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()

    assert breaker.state == "OPEN"

    # Move beyond the recovery timeout.
    fake_time[0] += 31

    # Allow one recovery probe.
    breaker.before_call()

    assert breaker.state == "HALF_OPEN"

    # Simulate the recovery probe failing.
    breaker.record_failure()

    # The breaker should reopen.
    assert breaker.state == "OPEN"

    # Requests should be blocked again.
    with pytest.raises(CircuitBreakerOpenError):
        breaker.before_call()
