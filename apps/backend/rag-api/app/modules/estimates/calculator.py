"""Deterministic estimate from references: weighted median and interquartile range
of the real minutes of similar finished work items. No LLM: fast, cheap, explainable
and reproducible."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

ROUND_TO_MINUTES = 30


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True, slots=True)
class Reference:
    task_id: uuid.UUID
    key: str
    title: str
    project_id: uuid.UUID
    project_name: str
    type: str
    estimate_minutes: int | None
    actual_minutes: int
    similarity: float
    weight: float


@dataclass(frozen=True, slots=True)
class Estimate:
    suggested_minutes: int
    min_minutes: int
    max_minutes: int
    confidence: Confidence


def weighted_quantile(values: Sequence[float], weights: Sequence[float], quantile: float) -> float:
    """The smallest value whose cumulative weight reaches ``quantile`` of the total."""
    pairs = sorted(zip(values, weights, strict=True))
    total = sum(weight for _, weight in pairs)
    threshold = quantile * total
    cumulative = 0.0
    for value, weight in pairs:
        cumulative += weight
        # Small tolerance for float sums (e.g. a median exactly between two values)
        if cumulative >= threshold - 1e-9:
            return value
    return pairs[-1][0]


def round_minutes(minutes: float) -> int:
    return max(ROUND_TO_MINUTES, round(minutes / ROUND_TO_MINUTES) * ROUND_TO_MINUTES)


def confidence_of(references: Sequence[Reference]) -> Confidence:
    mean_similarity = sum(reference.similarity for reference in references) / len(references)
    if len(references) >= 5 and mean_similarity >= 0.8:
        return Confidence.HIGH
    if len(references) >= 3 and mean_similarity >= 0.7:
        return Confidence.MEDIUM
    return Confidence.LOW


def estimate(references: Sequence[Reference]) -> Estimate:
    values = [reference.actual_minutes for reference in references]
    weights = [reference.weight for reference in references]
    return Estimate(
        suggested_minutes=round_minutes(weighted_quantile(values, weights, 0.5)),
        min_minutes=round_minutes(weighted_quantile(values, weights, 0.25)),
        max_minutes=round_minutes(weighted_quantile(values, weights, 0.75)),
        confidence=confidence_of(references),
    )
