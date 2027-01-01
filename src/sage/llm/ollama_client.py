
import logging
import time

import httpx
import ollama

from sage.core.state import AgentState


logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(
        self,
        model: str = "qwen2.5-coder:7b",
        host: str = "http://localhost:11434",
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 8.0,
    ):
        if not isinstance(max_attempts, int) or isinstance(max_attempts, bool):
            raise ValueError("max_attempts must be an integer.")

        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")

        if base_delay < 0 or max_delay < 0:
            raise ValueError("Retry delays cannot be negative.")

        self.model = model
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

        self.client = ollama.Client(host=host)

    def generate(
        self,
        prompt: str,
        state: AgentState | None = None,
    ) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        for attempt in range(1, self.max_attempts + 1):
            try:
                response = self.client.generate(
                    model=self.model,
                    prompt=prompt,
                )

                result = response["response"]

                if not isinstance(result, str):
                    raise ValueError(
                        "Ollama returned an invalid response."
                    )

                if state is not None and attempt > 1:
                    state.record_retry_success()

                return result

            except (httpx.HTTPError, ollama.ResponseError) as error:
                if state is not None:
                    state.record_retry_failure(error)

                if attempt == self.max_attempts:
                    logger.error(
                        "Ollama failed after %s attempts: %s",
                        attempt,
                        error,
                    )
                    raise

                delay = min(
                    self.base_delay * (2 ** (attempt - 1)),
                    self.max_delay,
                )

                logger.warning(
                    "Ollama attempt %s/%s failed. "
                    "Retrying in %.2f seconds.",
                    attempt,
                    self.max_attempts,
                    delay,
                )

                time.sleep(delay)

        raise RuntimeError("Ollama retry loop exited unexpectedly.")
