from google import genai
from google.genai import types
from pydantic import ValidationError
from app.config import settings
from app.prompts import SCENE_UNDERSTANDING_PROMPT
from app.schemas import SceneAnalysis

DEFAULT_VISION_PROMPT = "Briefly describe what is in this image."


def get_gemini_client() -> genai.Client:
    """Create and return a Gemini client using configured backend settings."""
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")
    return genai.Client(api_key=api_key)


def build_image_part(image_bytes: bytes, content_type: str = "image/jpeg") -> types.Part:
    """Build a Gemini multimodal Part from raw image bytes."""
    if not image_bytes:
        raise ValueError("Image data must not be empty.")
    mime_type = (content_type or "image/jpeg").strip()
    return types.Part.from_bytes(data=image_bytes, mime_type=mime_type)


def analyze_image(
    image_bytes: bytes,
    content_type: str = "image/jpeg",
    prompt: str = DEFAULT_VISION_PROMPT,
    client: genai.Client | None = None,
    model: str | None = None,
) -> str:
    """Send an image to the Gemini API and return the text output."""
    image_part = build_image_part(image_bytes, content_type=content_type)
    active_client = client if client is not None else get_gemini_client()
    active_model = (model or settings.GEMINI_MODEL).strip()

    response = active_client.models.generate_content(
        model=active_model,
        contents=[image_part, prompt],
    )

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise RuntimeError("Gemini API returned an empty response.")
    return text


def analyze_scene(
    image_bytes: bytes,
    content_type: str = "image/jpeg",
    prompt: str = SCENE_UNDERSTANDING_PROMPT,
    client: genai.Client | None = None,
    model: str | None = None,
) -> SceneAnalysis:
    """Analyze an image with Gemini and return a validated structured SceneAnalysis."""
    image_part = build_image_part(image_bytes, content_type=content_type)
    active_client = client if client is not None else get_gemini_client()
    active_model = (model or settings.GEMINI_MODEL).strip()

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=SceneAnalysis,
    )

    response = active_client.models.generate_content(
        model=active_model,
        contents=[image_part, prompt],
        config=config,
    )

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise RuntimeError("Gemini API returned an empty response.")

    try:
        return SceneAnalysis.model_validate_json(text)
    except ValidationError as exc:
        raise RuntimeError(f"Gemini API returned invalid SceneAnalysis JSON: {exc}") from exc
