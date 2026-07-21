from dataclasses import dataclass


@dataclass(frozen=True)
class ApiError:
    code: str
    message: str
    correlation_id: str
