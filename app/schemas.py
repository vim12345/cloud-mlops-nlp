from pydantic import BaseModel, Field, constr
from typing import List, Optional, Dict, Any

class TextRequest(BaseModel):
    text: constr(min_length=1) = Field(..., description="The input text to analyze.")

class SentimentScores(BaseModel):
    positive: float
    neutral: float
    negative: float

class SentimentResult(BaseModel):
    label: str
    scores: SentimentScores

class ModerationFlags(BaseModel):
    toxic: bool | None = None
    severe_toxic: bool | None = None
    obscene: bool | None = None
    threat: bool | None = None
    insult: bool | None = None
    identity_attack: bool | None = None
    sexual_explicit: bool | None = None

class ModerationResult(BaseModel):
    flags: ModerationFlags
    raw: List[Dict[str, Any]]

class Entity(BaseModel):
    text: str
    type: str
    start: int
    end: int
    confidence: float

class AnalyzeResponse(BaseModel):
    sentiment: SentimentResult
    moderation: ModerationResult
    entities: List[Entity]
    meta: Dict[str, Any]
