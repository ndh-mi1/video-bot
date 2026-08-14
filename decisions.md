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

- Kho nhạc nền: Đã tạo `assets/music/` chứa 4 track studio miễn phí (Acoustic Carefree, Lofi Beauty Flow, Daily Beetle, Jazz Lounge).
- Track mặc định: `track_carefree_acoustic.mp3` (acoustic ukulele/guitar tươi sáng, trong trẻo, phù hợp video tin tức/học đường).
- Cơ chế trộn âm thanh: Voice 100% volume, Background Music 10% volume (`amix` filter).
- Hiệu ứng âm thanh: Fade in 1.0s ở đầu video và Fade out 1.0s ở cuối video cho nhạc nền.
- Nâng cấp chất lượng: Chuyển đổi toàn bộ output audio sang chuẩn **Stereo 44.1kHz** (AAC 192kbps).

## 2026-08-14 — Optimization Phase B2 (Vietnamese Font Rendering Test)

- Script thử nghiệm: Chứa đầy đủ các dấu thanh và nguyên âm ghép tiếng Việt phức tạp (ư, ơ, ă, đ, ệ, ấ, ể, ũ, ự, ặ, ã, ỷ...).
- Font hiện tại: `VT323` (Pixel Font), Size 100, Light Cyan, Outline đen 8px.
- Phương án dự phòng: Đã tải sẵn `assets/fonts/NotoSans-Bold.ttf` (chỉ kích hoạt nếu user xác nhận font pixel bị lỗi hiển thị dấu trên di động).
- Trạng thái B2: Đang chờ user mở xem trực tiếp trên thiết bị di động để đánh giá mắt thường.

## 2026-08-14 — Optimization Phase B3 (Voice Tuning & Variations)

- Cấu hình đã chốt:
  - Tốc độ đọc: **+18%** (nhanh, dồn dập, phong cách short video hiện đại).
  - Cao độ: **-5Hz** (giọng trầm, dày, ấm và uy tín).
  - Ngắt nghỉ: Chèn **~300ms** khoảng nghỉ sau câu Hook để tạo điểm nhấn kịch tính trước khi sang phần thân bài.

## 2026-08-14 — Optimization Phase B4 (Hook Intro Animation)

- Thiết kế hiệu ứng Hook 3s đầu:
  - Tách biệt Style: `HookStyle` kích thước **125px**, màu **Vàng nổi bật** (`&H0000FFFF`), viền đen dày 10px.
  - Animation ASS: Pop-in zoom nảy mượt mà (`\fad(100,100)\t(0,180,\fscx125\fscy125)\t(180,350,\fscx100\fscy100)`).
  - Thời lượng: Tự động căn chỉnh theo đúng thời lượng phát âm thực tế của câu Hook (~3.0 - 3.7s).

## 2026-08-14 — Optimization Phase B5 (Word-by-word Active Highlight Subtitles)

- Phương pháp triển khai: **Discrete Word-by-Word Active Highlight** (Chuẩn CapCut / TikTok hiện đại).
- Cơ chế: Mỗi dòng hiển thị cụm 3-4 từ để người xem dễ nắm ngữ cảnh. Từ đang được phát âm sẽ đổi sang màu **Vàng rực rỡ** (`\c&H0000FFFF&`), các từ còn lại trong cụm giữ màu **Trắng** (`\c&H00FFFFFF&`).
- Đồng bộ: Dựa trên word-level timestamps của Whisper + Forced Alignment chính xác đến từng mili-giây.

## 2026-08-14 — Milestone 5 (Full Pipeline Orchestrator — `main.py`)

- **Single CLI Entrypoint:** Tập trung toàn bộ quy trình Crawl ➔ Candidate ➔ AI Script ➔ TTS ➔ Subtitle ➔ Audio Mix ➔ Video Render vào `main.py`.
- **Concurrency Control:** Sử dụng `PipelineLock` (`.pipeline.lock`) ghi PID và timestamp để ngăn ngừa xung đột 2 process cùng chạy.
- **Atomic Build & Move:** Toàn bộ quá trình build diễn ra trong thư mục tạm `output/.temp_<id>/`. Chỉ khi vượt qua `validate_video()` (size > 1MB, duration > 15s, 1080x1920, audio stereo 44.1kHz), thư mục mới được di chuyển nguyên tử sang `output/pending_review/<timestamp>_<id>/`.
- **Transaction-Safe Record:** `data/processed.json` chỉ được ghi ở bước cuối cùng sau khi hoàn tất đóng gói. Nếu có lỗi, `processed.json` hoàn toàn không bị ảnh hưởng.
- **Safety Flags:** Chế độ `--dry-run` không render và không ghi `processed.json`. Chế độ `--candidate-id` vẫn đi qua kiểm định chất lượng `validate_script()`.
- **Timeout Protection:** FFmpeg render timeout 180s, Whisper timeout 120s.
- **Unit Test Suite:** Triển khai bộ test tự động tại `tests/test_pipeline.py` (6 test cases).

## 2026-08-14 — Asset & Audio Refinement

- **Background Video:** Cập nhật video nền mới, loại bỏ hoàn toàn track âm thanh gốc (`-an`), tái tạo `seamless_test_background.mp4` với crossfade loop 1.0s (độ dài 9.0s).
- **Default Music Track:** Chuyển đổi nhạc nền mặc định trong cả `main.py` và `quick_test.py` sang `assets/music/track_daily_beetle.mp3` (giai điệu vui tươi, năng động, phong cách giải thích kiến thức).

## 2026-08-14 — Milestone 6 (Review Queue & Web Review Studio)

- **Web GUI Studio:** Xây dựng giao diện web Localhost hiện đại (`review_server.py` + `web/`) tại `http://localhost:5000` thay vì giao diện terminal thô sơ.
- **Fact-Checking Side-by-Side:** Đặt cạnh nhau bài báo gốc (kèm URL) và kịch bản AI (Hook, Body, Ending, word count, estimated duration) để solo-dev kiểm tra tính chính xác của số liệu trước khi duyệt.
- **Action Flow:**
  - `Approve`: Chuyển folder từ `output/pending_review/` sang `output/approved/` + cập nhật `script.json` (`review_status: approved`, `needs_review: false`, `reviewer_note`).
  - `Reject`: Chuyển folder từ `output/pending_review/` sang `output/rejected/` + cập nhật `script.json` (`review_status: rejected`, `needs_review: false`, `rejection_reason`).
- **HTTP 206 Streaming:** Hỗ trợ Range request header để phát và tua video dọc 9:16 mượt mà trên Chrome/Edge.
- **One-Click Live Generation:** Tích hợp endpoint `POST /api/generate` để kích hoạt `main.py` chạy ngầm trực tiếp từ nút bấm trên web kèm popup theo dõi tiến trình.
- **Unit Test Suite:** Triển khai 5 unit tests tại `tests/test_review.py` (nâng tổng số test cases của dự án lên 22 tests pass 100%).

## 2026-08-14 — Milestone 7 (Daily Automation — Windows Task Scheduler)

- **Daily Schedule:** Mặc định tự động kích hoạt vào **07:00 AM** mỗi ngày.
- **Execution Mechanism:** Sử dụng `schtasks.exe` của Windows gọi file runner `run_daily.bat` (hoặc `run_daily.ps1`). Runner tự kích hoạt `.venv` và gọi `python main.py --force-crawl`.
- **Catch-up Safety:** Nếu máy tính tắt lúc 07:00 AM, Windows sẽ chạy ngay khi người dùng bật máy.
- **Rotated Daily Logging:** Ghi toàn bộ nhật ký phiên chạy (timestamp, số bài cào được, video render thành công/thất bại) vào `logs/daily_runner.log`.
- **CLI & 1-Click Utilities:**
  - `python scheduler.py status / setup / remove / run-now`
  - `setup_scheduler.bat` & `remove_scheduler.bat` tiện lợi cho người dùng Windows không chuyên terminal.
- **Unit Test Suite:** Triển khai 6 unit tests tại `tests/test_scheduler.py` (nâng tổng số test cases của dự án lên 28 tests pass 100%).

## 2026-08-15 — Phase C (Editorial Visual Composition Engine — Image/B-roll Core Capability)

- **Image / B-roll là Primary Capability:** Nâng cấp vị thế của Image/B-roll lên hàng thành phần cốt lõi ngang hàng với Hook/Title và Stat Emphasis. Video không chỉ đơn thuần là Background + Subtitle mà chuyển hóa thành Visual Storytelling.
- **Visual Storyboard Schema (`visual_composer.py`):**
  - Hỗ trợ phân cảnh `Scene` (`start`, `end`, `purpose`: `hook`, `explain`, `emphasize_stat`, `context`, `cta`).
  - Hỗ trợ `VisualElement` phong phú (`image`, `screenshot`, `logo`, `illustration`, `stat`, `badge`, `hook_card`, `progress_bar`, `watermark`).
- **Image Asset Management & 3-Tier Cache (`asset_manager.py`):**
  - Tầng 1: Curated Local Assets (`assets/images/`).
  - Tầng 2: Cache thông minh không tải lại (`data/image_cache/` + `data/asset_index.json`).
  - Tầng 3: Tự động trích xuất ảnh minh họa từ bài báo gốc RSS / OG Image.
  - Zero Forced Images: Nếu không tìm thấy ảnh có giá trị biên tập, trả về `None` (chạy layout sạch Background + Subtitle).
- **FFmpeg Image Compositor (`render_storyboard_video`):**
  - Tự động scale card hình ảnh (rộng ~760px, viền trắng nổi bật bo góc, hiệu ứng fade in/out 0.25s).
  - Định vị trong Safe Zone (`Y: 300 ➔ 1350`), bảo đảm 100% không che lấp Hook (3s đầu) và Subtitle (đáy màn hình).
- **Zero-Token Testing Utility (`render_sample.py`):** Hỗ trợ render kiểm thử kịch bản mẫu chứa đầy đủ Image/B-roll và Stat Cards mà không tiêu tốn API token.
- **Unit Test Suite:** Bổ sung `tests/test_asset_manager.py` (nâng tổng số test cases của toàn bộ dự án lên **36 unit tests pass 100%**).













