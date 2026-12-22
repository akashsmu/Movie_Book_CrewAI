"""Typed output schema for the editor task."""

from typing import List, Optional
from pydantic import BaseModel, Field


class Recommendation(BaseModel):
    title: str
    type: str = Field(description="movie | book | tv")
    year: str = "N/A"
    genre: str = "Unknown"
    rating: Optional[float] = None
    description: str = ""
    why_recommended: str = ""
    is_compromise: bool = False
    compromise_explanation: Optional[str] = None
    similar_titles: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None
    trailer_url: Optional[str] = None
    preview_url: Optional[str] = None
    seasons: Optional[str] = None
    episodes: Optional[str] = None


class RecommendationList(BaseModel):
    recommendations: List[Recommendation]
