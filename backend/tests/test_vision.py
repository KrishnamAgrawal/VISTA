from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest

from app import vision
from app.config import settings


def test_get_gemini_client_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        vision.get_gemini_client()


def test_get_gemini_client_whitespace_key_fails(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "   ")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        vision.get_gemini_client()


def test_get_gemini_client_uses_configured_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-key")
    with patch("app.vision.genai.Client") as mock_client_cls:
        client = vision.get_gemini_client()
        mock_client_cls.assert_called_once_with(api_key="test-gemini-key")
        assert client is mock_client_cls.return_value


def test_build_image_part():
    raw = b"fake-png-bytes"
    part = vision.build_image_part(raw, content_type="image/png")
    assert part.inline_data is not None
    assert part.inline_data.data == raw
    assert part.inline_data.mime_type == "image/png"


def test_build_image_part_rejects_empty():
    with pytest.raises(ValueError, match="empty"):
        vision.build_image_part(b"")


def test_analyze_image_calls_gemini_generate_content(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    raw = b"\x89PNG\r\n\x1a\n"

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text="  A small test image.  "
    )

    result = vision.analyze_image(
        raw,
        content_type="image/png",
        prompt="What is in this image?",
        client=mock_client,
    )

    assert result == "A small test image."
    mock_client.models.generate_content.assert_called_once()
    _, kwargs = mock_client.models.generate_content.call_args
    assert kwargs["model"] == "gemini-3.5-flash-lite"
    image_part, prompt_text = kwargs["contents"]
    assert image_part.inline_data.data == raw
    assert image_part.inline_data.mime_type == "image/png"
    assert prompt_text == "What is in this image?"


def test_analyze_image_allows_model_override():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text="ok")

    vision.analyze_image(b"abc", model="gemini-2.5-pro", client=mock_client)

    _, kwargs = mock_client.models.generate_content.call_args
    assert kwargs["model"] == "gemini-2.5-pro"


def test_analyze_image_raises_on_empty_output():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text="   ")

    with pytest.raises(RuntimeError, match="empty response"):
        vision.analyze_image(b"abc", client=mock_client)
