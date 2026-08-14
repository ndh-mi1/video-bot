# Project Decisions

## 2026-08-14 — Milestone 1

- Milestone 1 started with static PNG, then upgraded to dynamic video background (`test_background.mp4`).
- Implemented seamless loop pre-processing algorithm (`xfade` 1s crossfade) to prevent stuttering/jumping during video loop.
- Tested Vietnamese voices: `vi-VN-NamMinhNeural` and `vi-VN-HoaiMyNeural` at rate `+12%`.
- Video output standard: 1080x1920, H.264, AAC.

## 2026-08-14 — Milestone 2 (Subtitle MVP)

- Subtitle Engine: OpenAI Whisper `base` model combined with **Forced Alignment** (`difflib.SequenceMatcher`).
- Original script is the single source of truth for text; Whisper provides word-level timestamps.
- Eliminates 100% Vietnamese speech recognition hallucination/misspelling errors while keeping compute lightweight.
- Subtitle format: ASS format burned-in via FFmpeg `subtitles` filter.
- Subtitle Styling: Font **VT323 (Pixel)**, Size 100, Primary Color **Light Cyan** (`&H00FFFFE0`), Outline Black 8px, Alignment Bottom-Center (MarginV 250).
- Font loaded locally via `fontsdir=.` from `VT323-Regular.ttf`.

## 2026-08-14 — Milestone 3 (Content Source)

- Focused exclusively on **Educational News** (Tin tức giáo dục THPT / Đại học) from 3 major Vietnamese RSS sources: VNExpress, Tuổi Trẻ, Dân Trí.
- HTML cleaning implemented using `BeautifulSoup` to strip tags, images, CDATA.
- Data normalized and stored in `data/candidates.json`.
- Unit test suite implemented at `tests/test_news.py` (4 test cases).

## 2026-08-14 — Milestone 4 (AI Script Generation)

- LLM Provider: **Google Gemini API** (`gemini-3.5-flash-lite`) via `google-genai` SDK and `python-dotenv`.
- Fact-Checking Constraint: System prompt strictly prohibits adding facts/dates/numbers not in `source_summary`.
- Anti-Plagiarism: Algorithm checks and blocks any consecutive overlap >10 words with `source_summary`.
- Output format: JSON with `hook`, `body`, `ending`, `full_script`, word count (80-130 words ~ 25-45s), `source_summary`, and mandatory `needs_review: true`.
- Deduplication: `data/processed.json` tracks processed candidate IDs.
- Error handling: Try/except with retry up to 2 times, graceful exit when candidates run out.
- Unit test suite implemented at `tests/test_script.py` (7 test cases).
- **Backlog Finding**: Phát hiện 2/3 candidate crawl được từ RSS bị trùng chủ đề (khác URL/tiêu đề nhưng cùng nói về sự kiện thi lại tại Tuyên Quang). Quyết định: Đưa vào backlog cần xây dựng thêm module kiểm tra trùng lặp chủ đề (Topic Clustering / Semantic Deduplication) ở Milestone 6/7.

## 2026-08-14 — Optimization Phase B1 (Audio & Music Mixing)

- Kho nhạc nền: Đã tạo `assets/music/` chứa 3 track miễn phí (lo-fi, acoustic, ambient).
- Track mặc định: `track_lofi_beat.mp3` (lo-fi chill, tempo vừa, phù hợp video tin tức).
- Cơ chế trộn âm thanh: Voice 100% volume, Background Music 10% volume (`amix` filter).
- Hiệu ứng âm thanh: Fade in 1.0s ở đầu video và Fade out 1.0s ở cuối video cho nhạc nền.
- Nâng cấp chất lượng: Chuyển đổi toàn bộ output audio sang chuẩn **Stereo 44.1kHz** (AAC 192kbps).



