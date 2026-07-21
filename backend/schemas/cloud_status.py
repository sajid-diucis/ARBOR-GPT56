from typing import Literal

from pydantic import BaseModel, Field


class CloudStatus(BaseModel):
    mode: Literal["CLOUD", "OFFLINE"]
    apiReachable: bool
    latencyMs: int | None = Field(default=None, ge=0)
    retryCount: int = Field(ge=0, le=2)
