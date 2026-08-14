# Task Status & Milestone Tracking

## Current State
- **Current Milestone**: Phase C — Editorial Visual Composition Engine (COMPLETED — TECHNICAL & INTEGRATION VALIDATION PASSED)
- **Next Milestone**: Milestone 8 — Multi-Source (GitHub Trending & Weird Facts) (NOT STARTED)

## Milestone Breakdown
- [x] **Milestone 1 — Hello Video**: Edge-TTS + dynamic video background with seamless loop (`xfade`) + FFmpeg (1080x1920, H.264, AAC).
- [x] **Milestone 2 — Subtitle MVP**: OpenAI Whisper `base` + Forced Alignment (`difflib.SequenceMatcher`) + ASS styling (VT323 Pixel, Cyan, outline 8px) burned into video.
- [x] **Milestone 3 — Content Source**: RSS News Crawler (`fetch_news.py`) for VNExpress, Tuổi Trẻ, Dân Trí (Giáo dục) + BeautifulSoup HTML cleaning -> `data/candidates.json` + Unit tests (`tests/test_news.py`).
- [x] **Milestone 4 — AI Script Generation**: Gemini API (`gemini-3.5-flash-lite`) integration (`generate_script.py`) + fact-checking prompt constraints + anti-plagiarism (>10 words) + `needs_review: true` + deduplication (`data/processed.json`) + Unit tests (`tests/test_script.py`).
- [x] **Phase B — Audio & Visual Optimization**: Studio background music mix (Stereo 44.1kHz), Voice tuning (+18%, -5Hz, 300ms pause), Hook 3s intro animation (125px Pop-in Zoom), Smart word-by-word active highlight ASS subtitles with sentence-boundary chunking.
- [x] **Milestone 5 — Full Pipeline Orchestrator**: Unify all modules into a single entrypoint command (`main.py`) + atomic build & move + video validation + file lock + unit test suite (`tests/test_pipeline.py`).
- [x] **Milestone 6 — Review Queue (Web Studio)**: Localhost Web Review Studio (`review_server.py` + `web/`) with vertical TikTok player, side-by-side fact-checking, 1-click Approve/Reject, live trigger generation, HTTP 206 streaming + unit test suite (`tests/test_review.py`).
- [x] **Milestone 7 — Daily Automation**: Windows Task Scheduler manager (`scheduler.py`) + batch & PowerShell daily runner (`run_daily.bat`, `run_daily.ps1`) + daily logging (`logs/daily_runner.log`) + 1-click setup & remove + unit test suite (`tests/test_scheduler.py`).
- [x] **Phase C — Editorial Visual Composition Engine**: Visual Storytelling Pipeline (Scene breakdown, `visual_composer.py`), **Smart Visual Sourcing & Article Evidence** (`asset_extractor.py`, `screenshot_engine.py`, `asset_manager.py` with multi-signal semantic scoring, targeted screenshot snippet cards, safe-zone compositor, provenance metadata & Web Studio breakdown) + **40 unit tests pass 100%** (`tests/test_visual_composer.py`, `tests/test_asset_manager.py`, `tests/test_asset_extractor.py`, `tests/test_screenshot_engine.py`).
- [ ] **Milestone 8 — Multi-Source**: Expand to GitHub, Weird facts.
- [ ] **Milestone 9 — Analytics**: Track video performance manually.

## Explicitly Not Started
- Multi-source crawlers (GitHub trending, Weird facts) (Milestone 8)
- Manual analytics spreadsheet & metrics tracking (Milestone 9)
- Auto upload / Publishing APIs (Giai đoạn 16)
- Database / Docker / Redis / Celery (Không dùng)



