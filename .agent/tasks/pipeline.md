Task: Main Pipeline Orchestrator
Goal: Connect all modules into a single execution flow.

Requirements:
- `main.py` should only contain pipeline logic, no business logic.
- Flow: Source -> Normalize -> Script -> TTS -> Subtitle -> Background -> Render -> Quality Check.
- Move final video to `output/pending_review/`.
- Manage state (FOUND -> SCRIPTED -> AUDIO_DONE -> VIDEO_DONE -> REVIEW).
- Log state and token usage.
