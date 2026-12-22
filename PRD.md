# Product Requirements Document (PRD): VISTA

## 1. Product Overview
**Name:** VISTA (Visual Intelligence & Spatial Translation Assistant)
**Tagline:** See the world through sound.
**Vision:** To provide visually impaired and low-vision users with an intelligent, voice-first accessibility assistant that translates their physical surroundings into concise, spatial, and highly relevant audio feedback.

VISTA answers the crucial question: *"What do I need to know about what is in front of me right now?"* by moving beyond basic image captioning to deliver prioritized, spatial, and contextual insights.

## 2. Target Audience & Personas
**Primary Users:**
- Individuals with total blindness.
- Individuals with low vision or visual impairments.
- Elderly users with age-related vision degradation.

**Key User Needs:**
- Understanding immediate surroundings and spatial layout.
- Avoiding obstacles and hazards.
- Reading text in the physical world (signs, documents, menus).
- Interacting conversationally to inquire about specific details in a scene.
- Having a simple, accessible, voice-first interface without complex visual navigation.

## 3. Core Features & Functional Requirements

### 3.1. AI Scene Description
- **Description:** Point the camera at a scene to receive a concise, prioritized description.
- **Requirement:** System must filter out low-priority background objects and focus on immediate context (e.g., doors, chairs, people).

### 3.2. Spatial Awareness
- **Description:** Understand and communicate the relative position of objects.
- **Requirement:** Provide directional cues (e.g., "on your left", "directly ahead"). Map coordinates (bounding boxes) to human-friendly spatial terms.

### 3.3. OCR & Document Reading
- **Description:** Extract and read text from the environment.
- **Requirement:** Support reading signs, books, menus, and handwriting. Ability to summarize long documents rather than strictly reading verbatim.

### 3.4. "Ask VISTA" (Conversational Q&A)
- **Description:** Users can ask natural-language questions about the scene.
- **Requirement:** Process microphone input (Speech-to-Text), analyze the current frame, and return an accurate response via Text-to-Speech (TTS).

### 3.5. Intelligent Priority Engine
- **Description:** An algorithm to determine what information is spoken first.
- **Requirement:** Prioritize based on a formula: `Safety (0.40) + User Relevance (0.30) + Proximity (0.15) + Confidence (0.15)`.

### 3.6. Change Detection
- **Description:** Detect and notify users of meaningful changes over time.
- **Requirement:** Compare consecutive frames and only narrate significant delta changes (e.g., a person moving from front to left).

## 4. User Experience & Accessibility Requirements
- **Voice-First Interaction:** Primary input via voice commands ("Describe this", "Read this").
- **Minimal UI:** Large touch targets, high contrast, avoiding complex hierarchies.
- **Screen-Reader Compatibility:** Fully compatible with TalkBack (Android) and VoiceOver (iOS).
- **Haptic Feedback:** Physical confirmation for important actions (e.g., capturing a frame).
- **Adjustable Verbosity:** Allow users to switch between Minimal, Balanced, and Detailed modes.
- **Adjustable Speech Speed:** Users can control the TTS output speed.

## 5. System Architecture & Tech Stack

### 5.1. Frontend (Mobile App)
- **Framework:** Flutter (iOS & Android).
- **Core Packages:** `camera`, `permission_handler`, `record`, `just_audio`, `flutter_tts`, `http`.

### 5.2. Backend API
- **Framework:** Python + FastAPI.
- **Key Modules:** Pydantic, Uvicorn, OpenCV (for optional image prep).
- **Endpoints:**
  - `POST /api/analyze` - Scene and spatial analysis.
  - `POST /api/ask` - Visual Q&A.
  - `POST /api/ocr` - Text extraction.
  - `POST /api/speech-to-text` - Voice command processing.
  - `POST /api/text-to-speech` - Audio generation.
  - `POST /api/describe` - Unified smart description.

### 5.3. AI Stack
- **Vision/Multimodal:** Gemini API (`google-genai` SDK, default `gemini-3.5-flash-lite`) for Scene Understanding.
- **Speech-to-Text:** Whisper or on-device STT.
- **Text-to-Speech:** OpenAI `/v1/audio/speech` or native device TTS.

## 6. Privacy & Safety
- **No Image Retention:** Camera frames must not be stored on the server permanently.
- **Edge Security:** API keys must remain on the backend and never be shipped in the Flutter app.
- **Data Minimization:** Only send required data per request.
- **Conservative Confidence:** The AI must never present uncertain hazards as facts (e.g., "There appears to be a step" vs. "There is a step").
- **Disclaimer:** System is an assistive tool, not a replacement for mobility aids (e.g., white canes, guide dogs).

## 7. Milestones & Release Plan

### MVP (Hackathon Focus)
- Camera capture & backend image upload.
- Multimodal AI scene analysis.
- Basic Priority Engine (JSON parsing).
- Text-to-Speech output.
- Simple voice interaction & OCR.

### Phase 2: V2 — Conversational Assistant
- Context memory (remembering past frames).
- Fluid back-and-forth conversational capabilities.

### Phase 3: V3 — Spatial Assistant
- Advanced object detection and depth estimation.
- Real-time continuous audio processing.

### Phase 4: V4 — Navigation Assistant
- Integration with Google Maps / Places API.
- Routing and location-aware accessibility data.

## 8. Success Metrics & Evaluation
- **End-to-End Latency:** Time from camera capture to audio playback (Target: < 5 seconds for MVP).
- **Accuracy & Relevance:** Frequency of AI prioritizing safety/immediate context correctly.
- **Spatial Accuracy:** Correct translation of bounding boxes to left/center/right descriptions.
- **User Satisfaction:** Qualitative feedback from visually impaired users on usability and cognitive load.
