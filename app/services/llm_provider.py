# BaseLLMProvider: defines the common contract.

# OllamaProvider: implements that contract using Ollama.

# generate(): accepts a prompt and returns the generated text.

# Later, another provider can implement the same generate() method.
# This is an example of abstraction and polymorphism in Python.

# num_predict: 512 -	Limits generated output to 512 tokens
# num_ctx: 4096	- Sets the model context window
# timeout=(10, 240)	- 10-second connection timeout, 240-second read timeout
# prompt_eval_count	- Measures prompt processing
# eval_count	- Measures generated tokens
# total_duration	- Measures total Ollama processing time

# Common LLM provider interface.

import logging
import time
import threading
from abc import ABC, abstractmethod

import requests
from requests.exceptions import ConnectionError, Timeout, RequestException

logger = logging.getLogger("eaiirp")


class LLMProviderError(Exception):
    """Raised when an LLM provider cannot generate a response."""


class CircuitBreakerOpenError(LLMProviderError):
    """Raised when the circuit breaker prevents an LLM request."""


class CircuitBreaker:
    """
    Protects the application from repeatedly calling an unavailable LLM.
    States: CLOSED -> OPEN -> HALF_OPEN -> CLOSED.
    """

    def __init__(self, failure_threshold=3, recovery_timeout=30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.failure_count = 0
        self.state = "CLOSED"
        self.opened_at = None
        self.probe_in_progress = False

        # Protect state when multiple requests execute concurrently.
        self.lock = threading.Lock()

    def before_call(self):
        """Decide whether an LLM request is allowed."""

        with self.lock:

            if self.state == "OPEN":

                elapsed = time.monotonic() - self.opened_at

                if elapsed < self.recovery_timeout:
                    raise CircuitBreakerOpenError(
                        "LLM circuit is OPEN. Retry after cooldown."
                    )

                # Allow only one recovery request.
                self.state = "HALF_OPEN"
                self.probe_in_progress = True

            elif self.state == "HALF_OPEN":

                if self.probe_in_progress:
                    raise CircuitBreakerOpenError(
                        "LLM circuit is HALF_OPEN. Recovery test in progress."
                    )

                self.probe_in_progress = True

    def record_success(self):
        """Close the circuit after a successful generation."""

        with self.lock:
            self.failure_count = 0
            self.state = "CLOSED"
            self.opened_at = None
            self.probe_in_progress = False

            logger.info("LLM circuit breaker CLOSED")

    def record_failure(self):
        """Record one failed generation."""

        with self.lock:

            self.probe_in_progress = False

            if self.state == "HALF_OPEN":
                self.state = "OPEN"
                self.opened_at = time.monotonic()

            elif self.state == "CLOSED":
                self.failure_count += 1

                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                    self.opened_at = time.monotonic()

            if self.state == "OPEN":
                logger.warning("LLM circuit breaker OPEN")


class BaseLLMProvider(ABC):
    """Common contract for all LLM providers."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        response_format: dict | None = None
    ) -> str:
        pass


class OllamaProvider(BaseLLMProvider):

    def __init__(
        self,
        model: str = "qwen2.5:3b",
        base_url: str = "http://localhost:11434",
        max_retries: int = 2,
        timeout: tuple[int, int] = (10, 240),
    ):
        self.model = model
        self.api_url = f"{base_url}/api/chat"
        self.max_retries = max_retries
        self.timeout = timeout

        self.circuit_breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=30
        )

    def generate(
        self,
        prompt: str,
        response_format: dict | None = None
    ) -> str:

        # Check circuit state before attempting generation.
        self.circuit_breaker.before_call()

        try:
            result = self._generate_with_retries(
                prompt,
                response_format
            )

            self.circuit_breaker.record_success()
            return result

        except LLMProviderError:
            # Count exhausted retries as one provider failure.
            self.circuit_breaker.record_failure()
            raise

        except Exception as exc:
            # Prevent unexpected errors from leaving HALF_OPEN stuck.
            self.circuit_breaker.record_failure()

            logger.exception("Unexpected LLM provider failure")

            raise LLMProviderError(
                "Unexpected error during LLM generation."
            ) from exc

    def _generate_with_retries(
        self,
        prompt: str,
        response_format: dict | None = None
    ) -> str:

        request_data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0,
                "num_predict": 512,
                "num_ctx": 4096
            }
        }

        if response_format is not None:
            request_data["format"] = response_format

        for attempt in range(self.max_retries + 1):
            start_time = time.perf_counter()

            try:
                response = requests.post(
                    self.api_url,
                    json=request_data,
                    timeout=self.timeout
                )

                response.raise_for_status()

                result = response.json()
                generated_text = result["message"]["content"]

                duration = round(
                    time.perf_counter() - start_time, 2
                )

                logger.info(
                    "LLM generation completed",
                    extra={
                        "model": self.model,
                        "duration_seconds": duration,
                        "total_duration_seconds": round(
                            result.get("total_duration", 0) / 1_000_000_000,
                            2
                        ),
                        "prompt_tokens": result.get("prompt_eval_count", 0),
                        "output_tokens": result.get("eval_count", 0),
                        "attempt": attempt + 1,
                        "max_attempts": self.max_retries + 1,
                    }
                )

                return generated_text

            except (ConnectionError, Timeout) as exc:

                logger.warning(
                    "LLM connection or timeout failure",
                    extra={
                        "model": self.model,
                        "attempt": attempt + 1,
                        "max_attempts": self.max_retries + 1,
                    }
                )

                if attempt >= self.max_retries:
                    raise LLMProviderError(
                        "Ollama is unavailable or timed out."
                    ) from exc

            except RequestException as exc:
                logger.exception("LLM HTTP request failed")
                raise LLMProviderError(
                    "Ollama returned an HTTP error."
                ) from exc

            except (ValueError, KeyError) as exc:
                logger.exception("Invalid Ollama response")
                raise LLMProviderError(
                    "Ollama returned an invalid response."
                ) from exc

            time.sleep(2 ** attempt)

        raise LLMProviderError("LLM generation failed.")


# Shared provider instance across all investigation graphs.
_shared_provider = None
_provider_lock = threading.Lock()


def get_shared_ollama_provider() -> OllamaProvider:
    """Return one provider instance for the application process."""

    global _shared_provider

    with _provider_lock:
        if _shared_provider is None:
            _shared_provider = OllamaProvider()

        return _shared_provider

