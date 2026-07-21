from dataclasses import dataclass
from typing import Generic, TypeVar


PayloadT = TypeVar("PayloadT")


@dataclass(frozen=True)
class EventEnvelope(Generic[PayloadT]):
    id: str
    event_type: str
    occurred_at: str
    payload: PayloadT
