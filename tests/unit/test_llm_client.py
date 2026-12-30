import pytest
import requests
from unittest.mock import Mock, patch

from src.ai.llm_client import (
    LLMClient,
    LLMConnectionError,
    LLMTimeoutError,
    LLMResponseError,
    LLMRequestError,
)


def test_generate_success():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = {
        "response": "GRIP AI working"
    }

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ) as mock_post:
        result = client.generate("Hello")

    assert result == "GRIP AI working"
    mock_post.assert_called_once()


def test_generate_with_system_prompt():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = {
        "response": "Ready"
    }

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ) as mock_post:
        client.generate("Hello", system_prompt="You are GRIP")

    payload = mock_post.call_args.kwargs["json"]

    assert payload["system"] == "You are GRIP"


def test_generate_empty_prompt():
    client = LLMClient()

    with pytest.raises(ValueError):
        client.generate("")

    with pytest.raises(ValueError):
        client.generate("   ")


def test_connection_error():
    client = LLMClient()

    with patch(
        "src.ai.llm_client.requests.post",
        side_effect=requests.exceptions.ConnectionError,
    ):
        with pytest.raises(LLMConnectionError):
            client.generate("Hello")


def test_timeout_error():
    client = LLMClient()

    with patch(
        "src.ai.llm_client.requests.post",
        side_effect=requests.exceptions.Timeout,
    ):
        with pytest.raises(LLMTimeoutError):
            client.generate("Hello")


def test_http_error():
    client = LLMClient()

    mock_response = Mock()
    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("500 Server Error")
    )

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")


def test_invalid_response():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = {}

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")

def test_unexpected_request_error():
    client = LLMClient()

    with patch(
        "src.ai.llm_client.requests.post",
        side_effect=requests.exceptions.RequestException,
    ):
        with pytest.raises(LLMRequestError):
            client.generate("Hello")


def test_non_object_response():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = ["invalid", "structure"]

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")

@pytest.mark.parametrize(
    "base_url",
    [
        "",
        "   ",
        "localhost:11434",
        "ftp://localhost:11434",
        "http://",
        "http://localhost:11434/path?query=value",
        "http://localhost:11434#fragment",
    ],
)
def test_invalid_base_url(base_url):
    with pytest.raises(ValueError):
        LLMClient(base_url=base_url)


@pytest.mark.parametrize("model", ["", "   ", None, 123])
def test_invalid_model_name(model):
    with pytest.raises(ValueError):
        LLMClient(model=model)


@pytest.mark.parametrize("timeout", [0, -1, -10, True, False, None, "60"])
def test_invalid_timeout(timeout):
    with pytest.raises(ValueError):
        LLMClient(timeout=timeout)


def test_response_with_non_string_generated_text():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = {
        "response": 123
    }

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")


@pytest.mark.parametrize("generated_text", ["", "   ", "\n\t"])
def test_empty_generated_response_is_rejected(generated_text):
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.return_value = {
        "response": generated_text
    }

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")


def test_malformed_json_response():
    client = LLMClient()

    mock_response = Mock()
    mock_response.json.side_effect = ValueError("Invalid JSON")

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ):
        with pytest.raises(LLMResponseError):
            client.generate("Hello")


def test_generate_uses_configured_model_and_timeout():
    client = LLMClient(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:14b",
        timeout=120,
    )

    mock_response = Mock()
    mock_response.json.return_value = {
        "response": "Ready"
    }

    with patch(
        "src.ai.llm_client.requests.post",
        return_value=mock_response,
    ) as mock_post:
        client.generate("Hello")

    assert mock_post.call_args.kwargs["json"]["model"] == "qwen2.5:14b"
    assert mock_post.call_args.kwargs["timeout"] == 120


def test_invalid_base_url_port_zero():
    with pytest.raises(ValueError):
        LLMClient(base_url="http://localhost:0")


@pytest.mark.parametrize("system_prompt", ["", "   ", 123, None])
def test_system_prompt_validation(system_prompt):
    client = LLMClient()

    if system_prompt is None:
        return

    with pytest.raises(ValueError):
        client.generate("Test instruction", system_prompt=system_prompt)
