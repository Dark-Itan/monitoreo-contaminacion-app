"""Schemas compartidos entre features."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = Field(..., examples=["ok"])
    db: Literal["ok", "error"] = Field(..., examples=["ok"])
    version: str = Field(..., examples=["1.0.0"])


class ImportRowError(BaseModel):
    row: int
    reason: str


class ImportResult(BaseModel):
    inserted: int
    errors: list[ImportRowError]
