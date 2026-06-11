"""
app/schemas/collection.py
--------------------------
Pydantic schemas for milk collection endpoints.
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional


class CollectionUpsertSchema(BaseModel):
    collector_uid: str = Field(..., description="UID of the collector")
    collection_date: str = Field(..., description="Date in YYYY-MM-DD format")
    session: Literal["morning", "evening"] = Field(default="morning")
    litres: float = Field(..., ge=0, description="Litres collected")
    customers_served: int = Field(default=0, ge=0)


class CollectionHistoryQuery(BaseModel):
    days: int = Field(default=7, ge=1, le=90)


class CollectionReportSchema(BaseModel):
    from_date: str
    to_date: str
