import pytest

from app.priority import (
    CONFIDENCE_WEIGHT,
    PROXIMITY_WEIGHT,
    RELEVANCE_WEIGHT,
    SAFETY_WEIGHT,
    calculate_priority,
    prioritize_objects,
    prioritize_scene,
    top_priority_score,
)
from app.schemas import DetectedObject, SceneAnalysis


def _make_obj(
    label: str = "object",
    position: str = "center",
    safety: float = 0.5,
    relevance: float = 0.5,
    proximity: float = 0.5,
    confidence: float = 0.5,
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


def test_weights_sum_to_one():
    total = SAFETY_WEIGHT + RELEVANCE_WEIGHT + PROXIMITY_WEIGHT + CONFIDENCE_WEIGHT
    assert total == pytest.approx(1.0)


def test_calculate_priority_exact_formula():
    obj = _make_obj(safety=0.8, relevance=0.6, proximity=0.4, confidence=1.0)
    # 0.8*0.4 + 0.6*0.3 + 0.4*0.15 + 1.0*0.15 = 0.32 + 0.18 + 0.06 + 0.15 = 0.71
    assert calculate_priority(obj) == 0.71


def test_calculate_priority_boundaries():
    assert calculate_priority(_make_obj(safety=0.0, relevance=0.0, proximity=0.0, confidence=0.0)) == 0.0
    assert calculate_priority(_make_obj(safety=1.0, relevance=1.0, proximity=1.0, confidence=1.0)) == 1.0


def test_prioritize_objects_ranks_highest_first():
    wall_art = _make_obj(label="painting", safety=0.0, relevance=0.1, proximity=0.2, confidence=0.9)
    chair = _make_obj(label="chair", safety=0.5, relevance=0.7, proximity=0.6, confidence=0.8, is_hazard=True)
    curb = _make_obj(label="step down", safety=0.95, relevance=0.9, proximity=0.85, confidence=0.75, is_hazard=True)

    ranked = prioritize_objects([wall_art, chair, curb])

    assert [item.object.label for item in ranked] == ["step down", "chair", "painting"]
    assert ranked[0].priority > ranked[1].priority > ranked[2].priority


def test_prioritize_objects_breaks_ties_safely_and_deterministically():
    benign = _make_obj(label="apple", safety=0.5, relevance=0.5, proximity=0.5, confidence=0.5, is_hazard=False)
    hazard_far = _make_obj(label="wire", safety=0.5, relevance=0.5, proximity=0.5, confidence=0.5, is_hazard=True)
    # Same priority (0.50), both hazards, higher safety wins
    # safety=0.6*0.4=0.24, relevance=0.4*0.3=0.12, proximity=0.4*0.15=0.06, confidence=0.5333...
    # Simpler exact tie: 0.65*0.4 + 0.30*0.3 + 0.50*0.15 + 0.50*0.15 = 0.26 + 0.09 + 0.075 + 0.075 = 0.5
    hazard_safer = _make_obj(label="glass", safety=0.65, relevance=0.30, proximity=0.50, confidence=0.50, is_hazard=True)

    ranked = prioritize_objects([benign, hazard_far, hazard_safer])

    assert [item.object.label for item in ranked] == ["glass", "wire", "apple"]
    assert all(item.priority == 0.5 for item in ranked)


def test_prioritize_scene_and_empty_list():
    empty_scene = SceneAnalysis(
        summary="Blank frame.",
        objects=[],
        text_detected=[],
        scene_uncertainty=True,
    )
    assert prioritize_scene(empty_scene) == []
    assert top_priority_score([]) == 0.0

    scene = SceneAnalysis(
        summary="A doorway ahead with a chair on the left.",
        objects=[
            _make_obj(label="door", position="center", safety=0.1, relevance=0.8, proximity=0.5, confidence=0.9),
            _make_obj(label="chair", position="left", safety=0.7, relevance=0.7, proximity=0.7, confidence=0.8, is_hazard=True),
        ],
        text_detected=[],
        scene_uncertainty=False,
    )
    ranked = prioritize_scene(scene)
    assert ranked[0].object.label == "chair"
    assert top_priority_score(scene.objects) == ranked[0].priority
