from app.priority import PrioritizedObject, prioritize_scene
from app.schemas import SceneAnalysis

LOW_CONFIDENCE_THRESHOLD = 0.6

POSITION_PHRASES = {
    "left": "on your left",
    "center": "directly ahead",
    "right": "on your right",
}


def _ensure_sentence(text: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        return ""
    if cleaned[-1] not in ".!?":
        cleaned += "."
    return cleaned[0].upper() + cleaned[1:]


def format_object_phrase(item: PrioritizedObject) -> str:
    """Format a single prioritized object into a short, speakable cue."""
    obj = item.object
    position_phrase = POSITION_PHRASES.get(obj.position, obj.position)
    label = obj.label.strip()

    if obj.confidence < LOW_CONFIDENCE_THRESHOLD:
        core = f"possible {label} {position_phrase}"
    else:
        core = f"{label} {position_phrase}"

    if obj.is_hazard:
        return f"Caution: {core}."
    return _ensure_sentence(core)


def generate_prioritized_description(scene: SceneAnalysis, max_items: int = 3) -> str:
    """Generate a short, prioritized text description from a SceneAnalysis."""
    if max_items < 1:
        raise ValueError("max_items must be at least 1.")

    ranked = prioritize_scene(scene)
    parts: list[str] = []

    if scene.scene_uncertainty:
        parts.append("The view is unclear.")

    if not ranked:
        summary = _ensure_sentence(scene.summary)
        if summary:
            parts.append(summary)
        elif not scene.scene_uncertainty:
            parts.append("No notable objects detected.")
    else:
        for item in ranked[:max_items]:
            parts.append(format_object_phrase(item))

    visible_text = [t.strip() for t in scene.text_detected if t.strip()][:2]
    if visible_text:
        parts.append(f"Text: {', '.join(visible_text)}.")

    return " ".join(parts)
