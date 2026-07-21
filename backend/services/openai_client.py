import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal, Protocol, TypeVar
from urllib.parse import urlparse

from openai import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, OpenAI

from core.config import Settings, get_settings
from schemas.provider_health import AiProviderHealth


class OpenAIModelsClient(Protocol):
    class Models(Protocol):
        def list(self) -> object: ...

    models: Models


OpenAIClientFactory = Callable[..., OpenAIModelsClient]
ValidatedCompletion = TypeVar("ValidatedCompletion")


@dataclass(frozen=True)
class OpenAIConfiguration:
    api_key: str = field(repr=False)
    base_url: str
    model: str


class OpenAIClient:
    """Provides safe connectivity checks for the configured OpenAI-compatible endpoint."""

    _max_attempts = 3

    def __init__(
        self,
        settings: Settings | None = None,
        client_factory: OpenAIClientFactory = OpenAI,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._settings = settings or get_settings()
        self._client_factory = client_factory
        self._sleep = sleep

    def check_connection(self) -> AiProviderHealth:
        configuration = self._configuration()
        if configuration is None:
            return self._result(
                connected=False,
                configuration_valid=False,
                retry_count=0,
                error_type="configuration",
            )

        client = self._client_factory(
            api_key=configuration.api_key,
            base_url=configuration.base_url,
            timeout=10.0,
            max_retries=0,
        )
        started_at = time.perf_counter()
        for attempt in range(self._max_attempts):
            try:
                client.models.list()
                latency_ms = int((time.perf_counter() - started_at) * 1000)
                return self._result(
                    connected=True,
                    configuration_valid=True,
                    retry_count=attempt,
                    latency_ms=latency_ms,
                )
            except AuthenticationError:
                return self._result(
                    connected=False,
                    configuration_valid=True,
                    retry_count=attempt,
                    error_type="authentication",
                )
            except APIStatusError as error:
                if error.status_code < 500:
                    return self._result(
                        connected=False,
                        configuration_valid=True,
                        retry_count=attempt,
                        error_type="provider",
                    )
            except (APIConnectionError, APITimeoutError, TimeoutError):
                pass
            except Exception:
                return self._result(
                    connected=False,
                    configuration_valid=True,
                    retry_count=attempt,
                    error_type="provider",
                )

            if attempt < self._max_attempts - 1:
                self._sleep(0.2 * (attempt + 1))

        return self._result(
            connected=False,
            configuration_valid=True,
            retry_count=2,
            error_type="timeout",
        )

    def create_json_completion(
        self,
        system_prompt: str,
        context_json: str,
        validator: Callable[[str], ValidatedCompletion] | None = None,
    ) -> str | ValidatedCompletion:
        configuration = self._configuration()
        if configuration is None:
            raise OpenAIUnavailableError()
        client = self._client_factory(
            api_key=configuration.api_key,
            base_url=configuration.base_url,
            timeout=30.0,
            max_retries=0,
        )
        for attempt in range(self._max_attempts):
            try:
                response = client.chat.completions.create(
                    model=configuration.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": context_json},
                    ],
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content
                if not isinstance(content, str) or not content.strip():
                    raise OpenAIResponseError()
                return validator(content) if validator else content
            except AuthenticationError as error:
                raise OpenAIUnavailableError() from error
            except APIStatusError as error:
                if error.status_code < 500:
                    raise OpenAIResponseError() from error
            except (
                APIConnectionError,
                APITimeoutError,
                TimeoutError,
                ValueError,
                OpenAIResponseError,
            ):
                pass
            except Exception as error:
                raise OpenAIResponseError() from error

            if attempt < self._max_attempts - 1:
                self._sleep(0.2 * (attempt + 1))

        raise OpenAIResponseError()

    def _configuration(self) -> OpenAIConfiguration | None:
        api_key = self._settings.openai_api_key
        base_url = self._settings.openai_base_url
        model = self._settings.openai_model
        if api_key is None or not base_url or not model:
            return None
        parsed_url = urlparse(base_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc or not model.strip():
            return None
        return OpenAIConfiguration(
            api_key=api_key.get_secret_value(),
            base_url=base_url,
            model=model,
        )

    @staticmethod
    def _result(
        *,
        connected: bool,
        configuration_valid: bool,
        retry_count: int,
        latency_ms: int | None = None,
        error_type: Literal["authentication", "configuration", "provider", "timeout"] | None = None,
    ) -> AiProviderHealth:
        return AiProviderHealth(
            connected=connected,
            latency_ms=latency_ms,
            configuration_valid=configuration_valid,
            retry_count=retry_count,
            current_mode="online" if connected else "offline",
            internet="online" if connected else "unknown" if not configuration_valid else "offline",
            api_reachable=connected,
            error_type=error_type,
        )


def get_openai_client() -> OpenAIClient:
    return OpenAIClient()


class OpenAIUnavailableError(Exception):
    pass


class OpenAIResponseError(Exception):
    pass
