# Task Status & Milestone Tracking

## Current State
- **Current Milestone**: Milestone 5 — Full Pipeline Orchestrator (COMPLETED — TECHNICAL & INTEGRATION VALIDATION PASSED)
- **Next Milestone**: Milestone 6 — Review Queue (NOT STARTED)

## Milestone Breakdown
- [x] **Milestone 1 — Hello Video**: Edge-TTS + dynamic video background with seamless loop (`xfade`) + FFmpeg (1080x1920, H.264, AAC).
- [x] **Milestone 2 — Subtitle MVP**: OpenAI Whisper `base` + Forced Alignment (`difflib.SequenceMatcher`) + ASS styling (VT323 Pixel, Cyan, outline 8px) burned into video.
- [x] **Milestone 3 — Content Source**: RSS News Crawler (`fetch_news.py`) for VNExpress, Tuổi Trẻ, Dân Trí (Giáo dục) + BeautifulSoup HTML cleaning -> `data/candidates.json` + Unit tests (`tests/test_news.py`).
- [x] **Milestone 4 — AI Script Generation**: Gemini API (`gemini-3.5-flash-lite`) integration (`generate_script.py`) + fact-checking prompt constraints + anti-plagiarism (>10 words) + `needs_review: true` + deduplication (`data/processed.json`) + Unit tests (`tests/test_script.py`).
- [x] **Phase B — Audio & Visual Optimization**: Studio background music mix (Stereo 44.1kHz), Voice tuning (+18%, -5Hz, 300ms pause), Hook 3s intro animation (125px Pop-in Zoom), Smart word-by-word active highlight ASS subtitles with sentence-boundary chunking.
- [x] **Milestone 5 — Full Pipeline Orchestrator**: Unify all modules into a single entrypoint command (`main.py`) + atomic build & move + video validation + file lock + unit test suite (`tests/test_pipeline.py`).
- [ ] **Milestone 6 — Review Queue**: Manual human review & approval workflow.
- [ ] **Milestone 7 — Daily Automation**: Windows Task Scheduler for daily job.
- [ ] **Milestone 8 — Multi-Source**: Expand to GitHub, Weird facts.
- [ ] **Milestone 9 — Analytics**: Track video performance manually.

## Explicitly Not Started
- Review Queue CLI / GUI (`approve`/`reject` CLI) (Milestone 6)
- Windows Task Scheduler automation script (Milestone 7)
- Full modular architecture refactor (`app/sources/`, `app/content/`, etc.)
- Database / Docker / Redis / Celery
- Auto upload / Publishing APIs


