import base64
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest

from app import tts
from app.config import settings


def test_get_tts_client_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        tts.get_tts_client()


def test_get_tts_client_whitespace_key_fails(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "   ")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        tts.get_tts_client()


def test_get_tts_client_uses_v1beta_and_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-key")
    with patch("app.tts.genai.Client") as mock_client_cls:
        client = tts.get_tts_client()
        mock_client_cls.assert_called_once_with(
            api_key="test-gemini-key",
            http_options={"api_version": "v1beta"},
        )
        assert client is mock_client_cls.return_value


def test_synthesize_speech_rejects_empty_text():
    with pytest.raises(ValueError, match="empty"):
        tts.synthesize_speech("   ")


def test_synthesize_speech_calls_interactions_api(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
    monkeypatch.setattr(settings, "GEMINI_TTS_VOICE", "Kore")

    raw_wav = b"RIFF\x24\x00\x00\x00WAVEfmt "
    encoded = base64.b64encode(raw_wav).decode("utf-8")

    mock_client = MagicMock()
    mock_client.interactions.create.return_value = SimpleNamespace(
        output_audio=SimpleNamespace(data=encoded, mime_type="audio/wav")
    )

    audio_bytes, mime_type = tts.synthesize_speech(
        "  Caution: chair on your left.  ",
        client=mock_client,
    )

    assert audio_bytes == raw_wav
    assert mime_type == "audio/wav"
    mock_client.interactions.create.assert_called_once_with(
        model="gemini-3.8-flash-tts",
        input=[
            {
                "type": "user_input",
                "content": [{"type": "text", "text": "Caution: chair on your left."}],
            }
        ],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": "Kore"}]},
    )


def test_synthesize_speech_supports_style_voice_and_model_overrides():
    raw_wav = b"RIFFfakewav"
    encoded = base64.b64encode(raw_wav).decode("utf-8")

    mock_client = MagicMock()
    mock_client.interactions.create.return_value = SimpleNamespace(
        output_audio=SimpleNamespace(data=encoded, mime_type="audio/wav")
    )

    tts.synthesize_speech(
        "Step down ahead.",
        voice="Fenrir",
        style="calm and urgent",
        model="gemini-3.8-flash-tts",
        client=mock_client,
    )

    _, kwargs = mock_client.interactions.create.call_args
    assert kwargs["model"] == "gemini-3.8-flash-tts"
    assert kwargs["generation_config"] == {"speech_config": [{"voice": "Fenrir"}]}
    assert kwargs["input"][0]["content"][0]["annotations"] == [
        {"type": "speech_metadata", "style": "calm and urgent"}
    ]


def test_synthesize_speech_raises_when_audio_missing():
    mock_client = MagicMock()
    mock_client.interactions.create.return_value = SimpleNamespace(output_audio=None)

    with pytest.raises(RuntimeError, match="no audio"):
        tts.synthesize_speech("Hello", client=mock_client)


def test_synthesize_speech_raises_on_invalid_base64():
    mock_client = MagicMock()
    mock_client.interactions.create.return_value = SimpleNamespace(
        output_audio=SimpleNamespace(data="!!!not-base64!!!", mime_type="audio/wav")
    )

    with pytest.raises(RuntimeError, match="invalid base64"):
        tts.synthesize_speech("Hello", client=mock_client)
