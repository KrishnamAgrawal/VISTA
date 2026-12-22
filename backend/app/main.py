import mimetypes
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from google.genai.errors import APIError
from pydantic import BaseModel, Field

from app.description import generate_prioritized_description
from app.priority import PrioritizedObject, prioritize_scene
from app.tts import synthesize_speech
from app.vision import analyze_scene

app = FastAPI(title="VISTA Backend API")


class AnalyzeResponse(BaseModel):
    description: str
    priority: float = Field(..., ge=0.0, le=1.0)
    objects: list[PrioritizedObject] = Field(default_factory=list)
    text_detected: list[str] = Field(default_factory=list)
    scene_uncertainty: bool


class TextToSpeechRequest(BaseModel):
    text: str
    voice: str | None = None
    style: str | None = None


def _resolve_image_content_type(file: UploadFile) -> str:
    content_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    if content_type.startswith("image/"):
        return content_type
    if content_type and content_type != "application/octet-stream":
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    guessed_type, _ = mimetypes.guess_type(file.filename or "")
    if guessed_type and guessed_type.startswith("image/"):
        return guessed_type
    return "image/jpeg"


@app.get("/")
def read_root():
    return {"status": "ok", "message": "VISTA Backend API is running."}


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_image(file: UploadFile = File(...)):
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    content_type = _resolve_image_content_type(file)

    try:
        scene = await run_in_threadpool(
            analyze_scene,
            image_bytes,
            content_type=content_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except (RuntimeError, APIError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Vision analysis failed: {exc}",
        ) from exc

    ranked = prioritize_scene(scene)
    description = generate_prioritized_description(scene)
    priority = ranked[0].priority if ranked else 0.0

    return AnalyzeResponse(
        description=description,
        priority=priority,
        objects=ranked,
        text_detected=scene.text_detected,
        scene_uncertainty=scene.scene_uncertainty,
    )


@app.post("/api/text-to-speech")
async def text_to_speech(payload: TextToSpeechRequest):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Text must not be empty.")

    try:
        audio_bytes, mime_type = await run_in_threadpool(
            synthesize_speech,
            payload.text,
            voice=payload.voice,
            style=payload.style,
        )
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except (RuntimeError, APIError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Text-to-speech failed: {exc}",
        ) from exc

    return Response(content=audio_bytes, media_type=mime_type)
