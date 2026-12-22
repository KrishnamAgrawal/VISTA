from collections.abc import Sequence
from pydantic import BaseModel, Field

from app.schemas import DetectedObject, SceneAnalysis

SAFETY_WEIGHT = 0.40
RELEVANCE_WEIGHT = 0.30
PROXIMITY_WEIGHT = 0.15
CONFIDENCE_WEIGHT = 0.15


class PrioritizedObject(BaseModel):
    """A detected object paired with its computed priority score."""

    object: DetectedObject
    priority: float = Field(..., ge=0.0, le=1.0)


def calculate_priority(obj: DetectedObject) -> float:
    """Compute Priority = Safety*0.4 + Relevance*0.3 + Proximity*0.15 + Confidence*0.15."""
    score = (
        obj.safety * SAFETY_WEIGHT
        + obj.relevance * RELEVANCE_WEIGHT
        + obj.proximity * PROXIMITY_WEIGHT
        + obj.confidence * CONFIDENCE_WEIGHT
    )
    return round(score, 4)


def prioritize_objects(objects: Sequence[DetectedObject]) -> list[PrioritizedObject]:
    """Score and rank detected objects from highest to lowest priority."""
    scored = [
        PrioritizedObject(object=obj, priority=calculate_priority(obj))
        for obj in objects
    ]
    scored.sort(
        key=lambda item: (
            -item.priority,
            not item.object.is_hazard,
            -item.object.safety,
            -item.object.proximity,
            item.object.label.lower(),
        )
    )
    return scored


def prioritize_scene(scene: SceneAnalysis) -> list[PrioritizedObject]:
    """Rank all objects in a SceneAnalysis by priority."""
    return prioritize_objects(scene.objects)


def top_priority_score(objects: Sequence[DetectedObject]) -> float:
    """Return the highest priority score among objects, or 0.0 when empty."""
    ranked = prioritize_objects(objects)
    return ranked[0].priority if ranked else 0.0
