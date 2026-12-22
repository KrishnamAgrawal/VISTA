from typing import Literal
from pydantic import BaseModel, Field


class DetectedObject(BaseModel):
    """A single relevant object or potential hazard identified in a scene."""

    label: str = Field(..., description="Short name of the object or hazard.")
    position: Literal["left", "center", "right"] = Field(
        ...,
        description="Horizontal position relative to the camera frame.",
    )
    safety: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Safety urgency from 0.0 (safe/background) to 1.0 (immediate hazard).",
    )
    relevance: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Usefulness to a blind or low-vision user from 0.0 to 1.0.",
    )
    proximity: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Estimated closeness from 0.0 (far) to 1.0 (very close).",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence in this detection from 0.0 to 1.0 (conservative when unclear).",
    )
    is_hazard: bool = Field(
        ...,
        description="True if this item could pose a physical obstacle or safety risk.",
    )
    note: str = Field(
        default="",
        description="Optional short cautious detail (e.g., 'appears to be a step down').",
    )


class SceneAnalysis(BaseModel):
    """Structured scene understanding output produced by the vision model."""

    summary: str = Field(
        ...,
        description="Concise one-sentence overview using cautious wording if uncertain.",
    )
    objects: list[DetectedObject] = Field(
        default_factory=list,
        description="Most relevant objects/hazards (up to 6); empty if none are clearly visible.",
    )
    text_detected: list[str] = Field(
        default_factory=list,
        description="Clearly readable signs or short text visible in the frame.",
    )
    scene_uncertainty: bool = Field(
        ...,
        description="True if the image is blurry, dark, obstructed, blank, or ambiguous.",
    )
