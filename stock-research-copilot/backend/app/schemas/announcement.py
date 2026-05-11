from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

AnnouncementType = Literal["财报", "业绩", "减持", "回购", "分红", "监管", "诉讼", "其他"]


class RawAnnouncementSchema(BaseModel):
    """Provider announcement metadata before local classification."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    published_at: datetime
    url: HttpUrl
    summary: str = Field(min_length=1)
    source: str = Field(min_length=1)


class AnnouncementSchema(RawAnnouncementSchema):
    """Classified announcement metadata returned by the API."""

    type: AnnouncementType
    is_important: bool
