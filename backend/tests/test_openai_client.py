import httpx
from openai import AuthenticationError
from pydantic import SecretStr

from core.config import Settings
from services.openai_client import OpenAIClient


class FakeModels:
    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = outcomes
        self.calls = 0

    def list(self) -> object:
        outcome = self._outcomes[self.calls]
        self.calls += 1
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


class FakeClient:
    def __init__(self, outcomes: list[object]) -> None:
        self.models = FakeModels(outcomes)


class FakeCompletions:
    def __init__(self, contents: list[str]) -> None:
        self._contents = contents
        self.calls = 0

    def create(self, **_: object):
        content = self._contents[self.calls]
        self.calls += 1
        choice = type("Choice", (), {"message": type("Message", (), {"content": content})()})()
        return type("Completion", (), {"choices": [choice]})()


class CompletionClient:
    def __init__(self, contents: list[str]) -> None:
        self.models = FakeModels([object()])
        self.chat = type("Chat", (), {"completions": FakeCompletions(contents)})()


def configured_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "openai_api_key": SecretStr("test-key"),
        "openai_base_url": "https://provider.example/compatible-mode/v1",
        "openai_model": "openai-plus",
    }
    values.update(overrides)
    return Settings(**values)


def factory_for(client: FakeClient):
    def factory(**_: object) -> FakeClient:
        return client

    return factory


def test_missing_api_key_returns_safe_offline_status() -> None:
    result = OpenAIClient(
        settings=configured_settings(openai_api_key=None),
        client_factory=factory_for(FakeClient([])),
    ).check_connection()

    assert result.configuration_valid is False
    assert result.connected is False
    assert result.current_mode == "offline"
    assert result.error_type == "configuration"


def test_invalid_url_returns_safe_offline_status() -> None:
    result = OpenAIClient(
        settings=configured_settings(openai_base_url="not-a-url"),
        client_factory=factory_for(FakeClient([])),
    ).check_connection()

    assert result.configuration_valid is False
    assert result.connected is False
    assert result.error_type == "configuration"


def test_invalid_api_key_does_not_retry() -> None:
    response = httpx.Response(
        401,
        request=httpx.Request("GET", "https://provider.example/models"),
    )
    client = FakeClient([AuthenticationError("Unauthorized", response=response, body=None)])

    result = OpenAIClient(
        settings=configured_settings(),
        client_factory=factory_for(client),
    ).check_connection()

    assert result.configuration_valid is True
    assert result.connected is False
    assert result.retry_count == 0
    assert client.models.calls == 1
    assert result.error_type == "authentication"


def test_timeout_retries_up_to_three_attempts() -> None:
    client = FakeClient([TimeoutError(), TimeoutError(), TimeoutError()])

    result = OpenAIClient(
        settings=configured_settings(),
        client_factory=factory_for(client),
        sleep=lambda _: None,
    ).check_connection()

    assert result.connected is False
    assert result.retry_count == 2
    assert client.models.calls == 3
    assert result.error_type == "timeout"


def test_successful_connection_returns_latency() -> None:
    client = FakeClient([object()])

    result = OpenAIClient(
        settings=configured_settings(),
        client_factory=factory_for(client),
    ).check_connection()

    assert result.connected is True
    assert result.configuration_valid is True
    assert result.latency_ms is not None
    assert result.retry_count == 0
    assert result.error_type is None


def test_validated_completion_retries_malformed_first_response() -> None:
    client = CompletionClient(["not-valid", "valid"])

    def validator(content: str) -> str:
        if content != "valid":
            raise ValueError("invalid response")
        return content

    result = OpenAIClient(
        settings=configured_settings(),
        client_factory=factory_for(client),
        sleep=lambda _: None,
    ).create_json_completion("system", "context", validator=validator)

    assert result == "valid"
    assert client.chat.completions.calls == 2
