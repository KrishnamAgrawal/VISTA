import pytest

from app.description import format_object_phrase, generate_prioritized_description
from app.priority import PrioritizedObject
from app.schemas import DetectedObject, SceneAnalysis


def _make_obj(
    label: str,
    position: str = "center",
    safety: float = 0.5,
    relevance: float = 0.5,
    proximity: float = 0.5,
    confidence: float = 0.9,
    is_hazard: bool = False,
) -> DetectedObject:
    return DetectedObject(
        label=label,
        position=position,
        safety=safety,
        relevance=relevance,
        proximity=proximity,
        confidence=confidence,
        is_hazard=is_hazard,
    )


def test_format_object_phrase_hazard_and_positions():
    hazard = PrioritizedObject(
        object=_make_obj("step down", position="center", confidence=0.85, is_hazard=True),
        priority=0.85,
    )
    left_item = PrioritizedObject(
        object=_make_obj("chair", position="left", confidence=0.9, is_hazard=False),
        priority=0.5,
    )
    right_item = PrioritizedObject(
        object=_make_obj("door", position="right", confidence=0.8, is_hazard=False),
        priority=0.4,
    )

    assert format_object_phrase(hazard) == "Caution: step down directly ahead."
    assert format_object_phrase(left_item) == "Chair on your left."
    assert format_object_phrase(right_item) == "Door on your right."


def test_format_object_phrase_uses_cautious_wording_when_low_confidence():
    uncertain_hazard = PrioritizedObject(
        object=_make_obj("curb", position="center", confidence=0.4, is_hazard=True),
        priority=0.7,
    )
    uncertain_obj = PrioritizedObject(
        object=_make_obj("bench", position="left", confidence=0.5, is_hazard=False),
        priority=0.4,
    )

    assert format_object_phrase(uncertain_hazard) == "Caution: possible curb directly ahead."
    assert format_object_phrase(uncertain_obj) == "Possible bench on your left."


def test_generate_prioritized_description_orders_by_priority_and_limits_items():
    scene = SceneAnalysis(
        summary="A busy hallway.",
        objects=[
            _make_obj("painting", position="right", safety=0.0, relevance=0.1, proximity=0.2, confidence=0.9),
            _make_obj("door", position="right", safety=0.1, relevance=0.6, proximity=0.4, confidence=0.8),
            _make_obj("chair", position="left", safety=0.5, relevance=0.7, proximity=0.6, confidence=0.9, is_hazard=True),
            _make_obj("wet floor", position="center", safety=0.95, relevance=0.95, proximity=0.8, confidence=0.9, is_hazard=True),
        ],
        text_detected=["EXIT"],
        scene_uncertainty=False,
    )

    description = generate_prioritized_description(scene, max_items=2)

    assert description == (
        "Caution: wet floor directly ahead. "
        "Caution: chair on your left. "
        "Text: EXIT."
    )


def test_generate_prioritized_description_empty_and_uncertain_scene():
    uncertain = SceneAnalysis(
        summary="The frame appears blurry and dark",
        objects=[],
        text_detected=[],
        scene_uncertainty=True,
    )
    assert (
        generate_prioritized_description(uncertain)
        == "The view is unclear. The frame appears blurry and dark."
    )

    clear_empty = SceneAnalysis(
        summary="An empty open wall.",
        objects=[],
        text_detected=[],
        scene_uncertainty=False,
    )
    assert generate_prioritized_description(clear_empty) == "An empty open wall."


def test_generate_prioritized_description_uncertain_with_objects_and_text_cap():
    scene = SceneAnalysis(
        summary="A dim walkway.",
        objects=[
            _make_obj("bicycle", position="left", safety=0.7, relevance=0.8, proximity=0.7, confidence=0.45, is_hazard=True),
        ],
        text_detected=["EXIT", "OPEN", "PUSH"],
        scene_uncertainty=True,
    )
    assert (
        generate_prioritized_description(scene)
        == "The view is unclear. Caution: possible bicycle on your left. Text: EXIT, OPEN."
    )


def test_generate_prioritized_description_rejects_invalid_max_items():
    scene = SceneAnalysis(summary="Test.", objects=[], text_detected=[], scene_uncertainty=False)
    with pytest.raises(ValueError, match="max_items"):
        generate_prioritized_description(scene, max_items=0)
