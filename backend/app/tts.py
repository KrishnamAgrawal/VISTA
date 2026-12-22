import base64
import binascii
from google import genai

from app.config import settings


def get_tts_client() -> genai.Client:
    """Create a Gemini client targeting v1beta for Interactions API TTS."""
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


def synthesize_speech(
    text: str,
    voice: str | None = None,
    style: str | None = None,
    client: genai.Client | None = None,
    model: str | None = None,
) -> tuple[bytes, str]:
    """Synthesize speech from text using Gemini TTS and return (audio_bytes, mime_type)."""
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        raise ValueError("Text must not be empty.")

    active_client = client if client is not None else get_tts_client()
    active_model = (model or settings.GEMINI_TTS_MODEL).strip()
    active_voice = (voice or settings.GEMINI_TTS_VOICE).strip()

    content_item: dict[str, object] = {"type": "text", "text": cleaned_text}
    if style and style.strip():
        content_item["annotations"] = [
            {"type": "speech_metadata", "style": style.strip()}
        ]

    interaction = active_client.interactions.create(
        model=active_model,
        input=[{"type": "user_input", "content": [content_item]}],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": active_voice}]},
    )

    output_audio = getattr(interaction, "output_audio", None)
    encoded_audio = getattr(output_audio, "data", None) if output_audio is not None else None
    if not encoded_audio:
        raise RuntimeError("Gemini TTS returned no audio.")

    if isinstance(encoded_audio, bytes):
        audio_bytes = encoded_audio
    else:
        try:
            audio_bytes = base64.b64decode(encoded_audio, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise RuntimeError(f"Gemini TTS returned invalid base64 audio: {exc}") from exc

    if not audio_bytes:
        raise RuntimeError("Gemini TTS returned empty audio bytes.")

    mime_type = getattr(output_audio, "mime_type", None) or "audio/wav"
    return audio_bytes, str(mime_type)
