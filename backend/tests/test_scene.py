import json
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from pydantic import ValidationError

from app import vision
from app.config import settings
from app.prompts import SCENE_UNDERSTANDING_PROMPT
from app.schemas import DetectedObject, SceneAnalysis


def test_prompt_covers_required_guidance():
    prompt_lower = SCENE_UNDERSTANDING_PROMPT.lower()
    for term in [
        "safety",
        "relevance",
        "proximity",
        "confidence",
        "left",
        "center",
        "right",
        "is_hazard",
        "scene_uncertainty",
        "text_detected",
        "conservative",
    ]:
        assert term in prompt_lower


def test_detected_object_validates_bounds_and_position():
    obj = DetectedObject(
        label="step down",
        position="center",
        safety=0.9,
        relevance=0.95,
        proximity=0.8,
        confidence=0.7,
        is_hazard=True,
        note="appears to be a curb ahead",
    )
    assert obj.label == "step down"
    assert obj.position == "center"
    assert obj.is_hazard is True

    with pytest.raises(ValidationError):
        DetectedObject(
            label="chair",
            position="behind",  # invalid literal
            safety=0.3,
            relevance=0.5,
            proximity=0.4,
            confidence=0.8,
            is_hazard=False,
        )

    with pytest.raises(ValidationError):
        DetectedObject(
            label="chair",
            position="left",
            safety=1.5,  # > 1.0
            relevance=0.5,
            proximity=0.4,
            confidence=0.8,
            is_hazard=False,
        )

    with pytest.raises(ValidationError):
        DetectedObject(
            label="chair",
            position="left",
            safety=0.2,
            relevance=-0.1,  # < 0.0
            proximity=0.4,
            confidence=0.8,
            is_hazard=False,
        )


def test_scene_analysis_allows_empty_objects():
    scene = SceneAnalysis(
        summary="The frame appears solid red with no visible objects.",
        objects=[],
        text_detected=[],
        scene_uncertainty=True,
    )
    assert scene.objects == []
    assert scene.scene_uncertainty is True


def test_analyze_scene_requests_structured_json(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    payload = {
        "summary": "A wooden chair sits on the left side of a hallway.",
        "objects": [
            {
                "label": "wooden chair",
                "position": "left",
                "safety": 0.4,
                "relevance": 0.7,
                "proximity": 0.6,
                "confidence": 0.9,
                "is_hazard": True,
                "note": "Partially blocks the left side of the path.",
            }
        ],
        "text_detected": ["EXIT"],
        "scene_uncertainty": False,
    }
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text=json.dumps(payload)
    )

    result = vision.analyze_scene(
        b"\x89PNG\r\n\x1a\n",
        content_type="image/png",
        client=mock_client,
    )

    assert isinstance(result, SceneAnalysis)
    assert result.summary == payload["summary"]
    assert len(result.objects) == 1
    assert result.objects[0].position == "left"
    assert result.text_detected == ["EXIT"]
    assert result.scene_uncertainty is False

    _, kwargs = mock_client.models.generate_content.call_args
    assert kwargs["model"] == "gemini-3.5-flash-lite"
    assert kwargs["contents"][1] == SCENE_UNDERSTANDING_PROMPT
    assert kwargs["config"].response_mime_type == "application/json"
    assert kwargs["config"].response_schema is SceneAnalysis


def test_analyze_scene_raises_on_empty_output():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text="  ")

    with pytest.raises(RuntimeError, match="empty response"):
        vision.analyze_scene(b"abc", client=mock_client)


def test_analyze_scene_raises_on_invalid_json():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text="not valid json"
    )

    with pytest.raises(RuntimeError, match="invalid SceneAnalysis JSON"):
        vision.analyze_scene(b"abc", client=mock_client)


def test_analyze_scene_raises_on_schema_mismatch():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text=json.dumps({"summary": "Missing uncertainty field"})
    )

    with pytest.raises(RuntimeError, match="invalid SceneAnalysis JSON"):
        vision.analyze_scene(b"abc", client=mock_client)
