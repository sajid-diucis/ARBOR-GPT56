from typing import Literal

from pydantic import BaseModel, Field


class AiProviderHealth(BaseModel):
    provider: Literal["openai"] = "openai"
    connected: bool
    latency_ms: int | None = Field(default=None, ge=0)
    configuration_valid: bool
    retry_count: int = Field(ge=0, le=2)
    current_mode: Literal["online", "offline"]
    internet: Literal["online", "offline", "unknown"]
    api_reachable: bool
    error_type: Literal["authentication", "configuration", "provider", "timeout"] | None = None


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    database: Literal["connected"] = "connected"
    ai: AiProviderHealth
