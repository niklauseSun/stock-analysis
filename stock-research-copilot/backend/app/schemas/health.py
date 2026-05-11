from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: Literal["ok", "error"]
    service: str
    environment: str
    version: str


class ReadinessResponse(HealthResponse):
    dependencies: dict[str, str]
