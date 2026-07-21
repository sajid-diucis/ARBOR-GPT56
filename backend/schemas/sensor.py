from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SensorEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, serialize_by_alias=True)

    id: int
    timestamp: datetime
    patient_id: str = Field(serialization_alias="patientId")
    heart_rate: int = Field(ge=0, serialization_alias="heartRate")
    temperature: float
    motion: float = Field(ge=0)
    emg_score: float = Field(ge=0, serialization_alias="emgScore")
    created_at: datetime = Field(serialization_alias="createdAt")
