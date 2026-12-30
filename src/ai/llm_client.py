import math
from urllib.parse import urlsplit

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
        timeout: int | float = 60,
    ):
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("Base URL must be a non-empty string.")

        if any(character.isspace() for character in base_url):
            raise ValueError("Base URL cannot contain whitespace.")

        try:
            parsed_url = urlsplit(base_url)

            if (
                parsed_url.scheme not in {"http", "https"}
                or not parsed_url.hostname
                or parsed_url.username is not None
                or parsed_url.password is not None
                or parsed_url.query
                or parsed_url.fragment
            ):
                raise ValueError

            port = parsed_url.port

            if port == 0:
                raise ValueError

        except ValueError as exc:
            raise ValueError(
                "Base URL must be a valid HTTP or HTTPS URL "
                "without credentials, query parameters, or fragments, "
                "and must use a valid port."
            ) from exc

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model name must be a non-empty string.")

        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise ValueError("Timeout must be a positive finite number.")

        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self.timeout = timeout

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate text using the configured Ollama model."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string.")

        if system_prompt is not None:
            if not isinstance(system_prompt, str) or not system_prompt.strip():
                raise ValueError(
                    "System prompt must be None or a non-empty string."
                )

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        if system_prompt is not None:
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

            if not isinstance(generated_text, str) or not generated_text.strip():
                raise ValueError("Response must be a non-empty string.")

            return generated_text

        except (ValueError, KeyError, TypeError) as exc:
            raise LLMResponseError(
                "Ollama returned an invalid response."
            ) from exc
