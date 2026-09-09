# VISTA Implementation Plan & Checklist

## Phase 1 — Foundation & Project Setup
- [x] **Step 1:** Initialize the Flutter mobile application (`vista`).
- [x] **Step 2:** Initialize the Python FastAPI backend project.
- [x] **Step 3:** Setup backend environment (`.env` for API keys, `requirements.txt`).
- [x] **Step 4:** Implement basic Camera preview in Flutter (`camera` package).
- [x] **Step 5:** Add a simple capture button in the Flutter UI.
- [x] **Step 6:** Implement a dummy `POST /api/analyze` endpoint in FastAPI.
- [x] **Step 7:** Connect Flutter to the FastAPI backend to successfully upload an image frame.

## Phase 2 — AI Vision & Scene Understanding
- [ ] **Step 1:** Integrate OpenAI API (or another vision model) in the backend.
- [ ] **Step 2:** Write the prompt for Scene Understanding to output structured JSON.
- [ ] **Step 3:** Implement the **Priority Engine** algorithm (`Priority = Safety*0.4 + Relevance*0.3 + Proximity*0.15 + Confidence*0.15`).
- [ ] **Step 4:** Generate a short, prioritized text description from the Priority Engine.
- [ ] **Step 5:** Update the `POST /api/analyze` endpoint to return the prioritized text description.

## Phase 3 — Audio Output (Text-to-Speech)
- [ ] **Step 1:** Integrate a Text-to-Speech (TTS) service in the backend (e.g., OpenAI TTS) or directly on the device using `flutter_tts`.
- [ ] **Step 2:** Create the `POST /api/text-to-speech` endpoint (if handled by backend).
- [ ] **Step 3:** Implement audio playback in the Flutter app using `just_audio`.
- [ ] **Step 4:** Achieve the first end-to-end milestone: **Point Camera → Capture → AI Analyzes → Phone Speaks Result**.

## Phase 4 — Voice Commands & Conversational Q&A
- [ ] **Step 1:** Integrate microphone recording in Flutter using the `record` package.
- [ ] **Step 2:** Implement Speech-to-Text (STT) parsing in the backend (`POST /api/speech-to-text`).
- [ ] **Step 3:** Create the `POST /api/ask` endpoint for visual Q&A.
- [ ] **Step 4:** Update the AI prompt to handle answering questions based on the provided image and user query.
- [ ] **Step 5:** Connect the Flutter app to send a voice question + image and play back the answer.

## Phase 5 — OCR & Spatial Intelligence
- [ ] **Step 1:** Add OCR capabilities to extract text from images (`POST /api/ocr`).
- [ ] **Step 2:** Implement spatial intelligence parsing (e.g., extract bounding boxes from the vision model).
- [ ] **Step 3:** Map bounding box coordinates to human-friendly directions (`left`, `center`, `right`).
- [ ] **Step 4:** Update the Scene Description to include these directional cues.

## Phase 6 — Polish, Accessibility, & UX
- [ ] **Step 1:** Implement haptic feedback for important actions (capturing, listening, error).
- [ ] **Step 2:** Simplify the UI to be voice-first with massive touch targets.
- [ ] **Step 3:** Add Semantic labels to UI elements for TalkBack (Android) and VoiceOver (iOS) compatibility.
- [ ] **Step 4:** Add adjustable speech speed controls in the app settings.
- [ ] **Step 5:** Add adjustable verbosity settings (Minimal, Balanced, Detailed).
- [ ] **Step 6:** Add error handling, network failure cues, and loading states.
