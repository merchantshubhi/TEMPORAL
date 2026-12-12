"""Data contracts for the temporal knowledge-graph memory service."""
from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator

# relation -> True if the fact can change over time (dynamic), False if static.
# Simplified stand-in for learning static vs dynamic relations from text.
RELATION_DYNAMICS: dict[str, bool] = {
    "works_at": True,
    "lives_in": True,
    "holds_role": True,
    "married_to": True,
    "born_in": False,
    "studied_at": False,
}
ALLOWED_RELATIONS = frozenset(RELATION_DYNAMICS)

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def new_id() -> str:
    return uuid4().hex

def _ensure_utc(value: datetime) -> datetime:
    """Treat naive datetimes as UTC so comparisons never mix aware and naive."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

# --- Core models -----------------------------------------------------------

class Passage(BaseModel):
    """ the evidence layer"""

    id: str = Field(default_factory=new_id)
    text: str
    timestamp: datetime = Field(default_factory=utc_now)
    speaker: str | None = None

    @field_validator("text")
    @classmethod
    def _text_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("text must not be blank")
        return v

    _utc = field_validator("timestamp")(_ensure_utc)

class Fact(BaseModel):
    """One time-bounded (subject, relation, object) triple linked to its evidence."""

    id: str = Field(default_factory=new_id)
    subject: str
    relation: str
    object: str
    valid_from: date | None = None
    valid_to: date | None = None  # None means the fact is still true
    recorded_at: datetime = Field(default_factory=utc_now)
    passage_id: str  # required: no fact without evidence
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)

    @field_validator("subject", "relation", "object")
    @classmethod
    def _normalise(cls, v: str) -> str:
        v = v.strip().lower()
        if not v:
            raise ValueError("must not be blank")
        return v

    @field_validator("relation")
    @classmethod
    def _known_relation(cls, v: str) -> str:
        v = v.replace(" ", "_")
        if v not in ALLOWED_RELATIONS:
            raise ValueError(f"unknown relation '{v}'; allowed: {sorted(ALLOWED_RELATIONS)}")
        return v

    _utc = field_validator("recorded_at")(_ensure_utc)

    @model_validator(mode="after")
    def _valid_interval(self) -> Fact:
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to must not be earlier than valid_from")
        return self

    @property
    def is_dynamic(self) -> bool:
        return RELATION_DYNAMICS[self.relation]

# --- API request / response models -----------------------------------------

class EpisodeIn(BaseModel):
    text: str = Field(min_length=1)
    timestamp: datetime | None = None
    speaker: str | None = None

class EpisodeOut(BaseModel):
    passage_id: str
    facts: list[Fact]

class QueryIn(BaseModel):
    question: str = Field(min_length=1)
    as_of: date | None = None  # None means "now"
    use_passages: bool = True  # switch for the graph-only vs graph+passages comparison

class QueryOut(BaseModel):
    answer: str
    facts: list[Fact]
    passages: list[Passage]

class EntityOut(BaseModel):
    entity: str
    facts: list[Fact]