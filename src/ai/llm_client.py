import requests


class LLMError(Exception):
    """Base exception for LLM-related errors."""


class LLMConnectionError(LLMError):
    """Raised when GRIP cannot connect to Ollama."""


class LLMTimeoutError(LLMError):
    """Raised when the LLM request exceeds its timeout."""


class LLMResponseError(LLMError):
    """Raised when Ollama returns an invalid response."""


class LLMRequestError(LLMError):
    """Raised when an unexpected HTTP request error occurs."""


class LLMClient:
    """Client for communicating with a locally hosted Ollama model."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5:7b",
        timeout: int = 60,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate text using the configured Ollama model."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        if system_prompt:
            payload["system"] = system_prompt

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.timeout,
            )

            response.raise_for_status()

        except requests.exceptions.Timeout as exc:
            raise LLMTimeoutError(
                "Ollama request timed out."
            ) from exc

        except requests.exceptions.ConnectionError as exc:
            raise LLMConnectionError(
                "Could not connect to Ollama."
            ) from exc

        except requests.exceptions.HTTPError as exc:
            raise LLMResponseError(
                f"Ollama returned an HTTP error: {exc}"
            ) from exc

        except requests.exceptions.RequestException as exc:
            raise LLMRequestError(
                "An unexpected error occurred during the Ollama request."
            ) from exc

        try:
            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Response must be a JSON object.")

            generated_text = data["response"]

            if not isinstance(generated_text, str):
                raise ValueError("Response must be a string.")

            return generated_text

        except (ValueError, KeyError, TypeError) as exc:
            raise LLMResponseError(
                "Ollama returned an invalid response."
            ) from exc
