from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class EconomicEvent(BaseModel):
    id: Optional[str] = Field(default=None, alias="ID")
    time: Optional[str] = Field(default=None, alias="Time")
    currency: Optional[str] = Field(default=None, alias="Currency")
    event: Optional[str] = Field(default=None, alias="Event")
    forecast: Optional[str] = Field(default=None, alias="Forecast")
    actual: Optional[str] = Field(default=None, alias="Actual")
    previous: Optional[str] = Field(default=None, alias="Previous")
    impact: Optional[str] = Field(default=None, alias="Impact")
    source: Optional[str] = Field(default=None, alias="Source")
    scheduled_at: Optional[datetime] = Field(default=None, alias="ScheduledAt")
    fetched_at: Optional[datetime] = Field(default=None, alias="FetchedAt")
    timezone: Optional[str] = Field(default=None, alias="Timezone")
    status: Optional[str] = Field(default=None, alias="Status")

    model_config = {
        "populate_by_name": True,
    }
