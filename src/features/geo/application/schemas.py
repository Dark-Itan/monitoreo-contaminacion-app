"""Schemas para elevación de terreno (RF-02)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ElevationBounds(BaseModel):
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


class ElevationResponse(BaseModel):
    bounds: ElevationBounds
    resolution: int = Field(..., ge=2, le=50)
    # grid[row][col] = elevation meters; row 0 = min_lat (south), last = max_lat (north)
    grid: list[list[float]]
    source: str
