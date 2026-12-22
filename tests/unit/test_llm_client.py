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