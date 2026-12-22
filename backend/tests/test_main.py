from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import DetectedObject, SceneAnalysis

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "VISTA Backend API is running."}


def test_analyze_image_returns_prioritized_description():
    mock_scene = SceneAnalysis(
        summary="A hallway with a chair and a step.",
        objects=[
            DetectedObject(
                label="chair",
                position="left",
                safety=0.4,
                relevance=0.6,
                proximity=0.5,
                confidence=0.9,
                is_hazard=False,
            ),
            DetectedObject(
                label="step down",
                position="center",
                safety=0.9,
                relevance=0.9,
                proximity=0.8,
                confidence=0.9,
                is_hazard=True,
            ),
        ],
        text_detected=["EXIT"],
        scene_uncertainty=False,
    )

    with patch("app.main.analyze_scene", return_value=mock_scene) as mock_analyze:
        files = {"file": ("scene.jpg", b"\xff\xd8\xff\xe0test", "image/jpeg")}
        response = client.post("/api/analyze", files=files)

    assert response.status_code == 200
    mock_analyze.assert_called_once_with(b"\xff\xd8\xff\xe0test", content_type="image/jpeg")

    data = response.json()
    assert data["description"] == (
        "Caution: step down directly ahead. Chair on your left. Text: EXIT."
    )
    # 0.9*0.4 + 0.9*0.3 + 0.8*0.15 + 0.9*0.15 = 0.885
    assert data["priority"] == 0.885
    assert [item["object"]["label"] for item in data["objects"]] == ["step down", "chair"]
    assert data["text_detected"] == ["EXIT"]
    assert data["scene_uncertainty"] is False


def test_analyze_image_infers_type_for_octet_stream():
    mock_scene = SceneAnalysis(
        summary="A clear room.",
        objects=[],
        text_detected=[],
        scene_uncertainty=False,
    )
    with patch("app.main.analyze_scene", return_value=mock_scene) as mock_analyze:
        files = {"file": ("frame.png", b"\x89PNGtest", "application/octet-stream")}
        response = client.post("/api/analyze", files=files)

    assert response.status_code == 200
    mock_analyze.assert_called_once_with(b"\x89PNGtest", content_type="image/png")
    data = response.json()
    assert data["description"] == "A clear room."
    assert data["priority"] == 0.0


def test_analyze_image_rejects_empty_and_non_image():
    empty_resp = client.post("/api/analyze", files={"file": ("empty.jpg", b"", "image/jpeg")})
    assert empty_resp.status_code == 400
    assert "empty" in empty_resp.json()["detail"].lower()

    text_resp = client.post("/api/analyze", files={"file": ("note.txt", b"hello", "text/plain")})
    assert text_resp.status_code == 400
    assert "image" in text_resp.json()["detail"].lower()


def test_analyze_image_handles_config_and_upstream_errors():
    with patch("app.main.analyze_scene", side_effect=ValueError("GEMINI_API_KEY is not configured.")):
        resp = client.post("/api/analyze", files={"file": ("img.jpg", b"abc", "image/jpeg")})
    assert resp.status_code == 500
    assert "GEMINI_API_KEY" in resp.json()["detail"]

    with patch("app.main.analyze_scene", side_effect=RuntimeError("empty response")):
        resp = client.post("/api/analyze", files={"file": ("img.jpg", b"abc", "image/jpeg")})
    assert resp.status_code == 502
    assert "Vision analysis failed" in resp.json()["detail"]


def test_text_to_speech_returns_audio_bytes():
    fake_wav = b"RIFF\x24\x00\x00\x00WAVEfmt "
    with patch("app.main.synthesize_speech", return_value=(fake_wav, "audio/wav")) as mock_tts:
        resp = client.post(
            "/api/text-to-speech",
            json={"text": "Chair on your left.", "voice": "Kore", "style": "calm"},
        )

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "audio/wav"
    assert resp.content == fake_wav
    mock_tts.assert_called_once_with("Chair on your left.", voice="Kore", style="calm")


def test_text_to_speech_rejects_empty_text():
    resp = client.post("/api/text-to-speech", json={"text": "   "})
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()


def test_text_to_speech_handles_config_and_upstream_errors():
    with patch("app.main.synthesize_speech", side_effect=ValueError("GEMINI_API_KEY is not configured.")):
        resp = client.post("/api/text-to-speech", json={"text": "Hello."})
    assert resp.status_code == 500
    assert "GEMINI_API_KEY" in resp.json()["detail"]

    with patch("app.main.synthesize_speech", side_effect=RuntimeError("no audio")):
        resp = client.post("/api/text-to-speech", json={"text": "Hello."})
    assert resp.status_code == 502
    assert "Text-to-speech failed" in resp.json()["detail"]
