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

## 2026-08-15 — Phase C (Smart Visual Sourcing & Article Evidence Engine)

- **Article Asset Extraction (`asset_extractor.py`):** Cào toàn diện HTML của bài báo nguồn, trích xuất tất cả ứng viên ảnh (`og:image`, `twitter:image`, hero image, `<figure>` kèm `<figcaption>`, `<img>` kèm `alt`/`caption`, thứ tự vị trí `position_in_article`).
- **Targeted Screenshot Snippet Engine (`screenshot_engine.py`):** Tự động sinh thẻ bằng chứng báo chí (Editorial Snippet Evidence Card) sắc nét bằng Pillow, đóng khung trích dẫn số liệu/văn bản chính thức kèm Header thương hiệu báo chí (`📰 NGUỒN: BÁO VNEXPRESS`).
- **Multi-Signal Semantic Scoring (`asset_manager.py`):**
  - Chấm điểm từng ứng viên ảnh dựa trên 6 tiêu chí: Semantic Keyword Overlap (35%), Entity Match (30%), Visual Intent Fit (10%), Evidence Value (10%), Position (5%), Visual Quality (10%).
  - Lọc bỏ stopword và từ ngữ rác trong caption (`hình ảnh`, `minh họa`, `tư liệu`).
  - Ngưỡng tuyển chọn $\ge 0.65$: Chỉ chèn ảnh khi thực sự liên quan đến nội dung đang nói.
- **Scene Visual Intent Taxonomy:** Phân loại 9 intent thị giác (`identify_entity`, `show_person`, `show_document`, `show_number`, `show_chart`, `show_event`, `show_source`, `emphasize_claim`, `no_visual_needed`).
- **Review Studio Provenance Transparency:** Web Studio hiển thị chi tiết nguồn gốc ảnh, lý do chọn, độ khớp (%), và link gốc trong tab Fact-Checking.
- **Unit Test Suite:** Mở rộng lên **40 unit tests pass 100%** (`tests/test_asset_extractor.py`, `tests/test_screenshot_engine.py`, `tests/test_asset_manager.py`, `tests/test_visual_composer.py`).















 # #   2 0 2 6 - 0 8 - 1 5   -   P h a s e   C . 2   ( V i s u a l   E l e m e n t s   &   R e t r o   P i x e l   R e f i n e m e n t ) 
 
 -   * * R e t r o   P i x e l   A e s t h e t i c : * *   L �a   c h �n   p h o n g   c � c h   8 - b i t   v u � n g   v �c   l � m   c h �  �o .   D � n g   f o n t   V T 3 2 3   c h o   m �i   T i t l e / S u b t i t l e .   M � u   n h �n   d u y   n h �t   l �   C y a n   ( # 0 0 F 0 F F ) . 
 -   * * L o �i   b �  E m o j i   &   B o   g � c : * *   C �m   d � n g   e m o j i   U n i c o d e   v �   b o r d e r - r a d i u s   �  t r � n h   l � m   v �  c o n c e p t   8 - b i t . 
 -   * * L a y o u t   S a f e   Z o n e s : * *   Q u y   h o �c h   c h �t   c h �  t �a   �  Y   �  c � c   c o m p o n e n t   ( B a d g e ,   H o o k   T i t l e ,   I m a g e ,   S u b t i t l e )   k h � n g   b a o   g i �  c h �m / �   l � n   n h a u   d �   t e x t   c �   d � i   i   n �a . 
 -   * * A n i m a t i o n s : * *   C h �t   d � n g   H a r d   C u t s   ( c h u y �n   c �n h   k h � n g   h i �u   �n g )   v �   F a s t   S c a l e   ( 0 . 9   - >   1 . 0   t r o n g   0 . 2 s )   �  t �o   �  n �y   d �t   k h o � t .   L o �i   b �  c � c   c h u y �n   �n g   t r � i / t h �  c h �m   c h �p .  
 -   * * V i s u a l   E n g i n e   M i g r a t i o n * * :   R e p l a c e d   t h e   8 - b i t   R e t r o   s t y l e   w i t h   D a r k   G l a s s m o r p h i s m   +   K i n e t i c   T y p o g r a p h y .    i s u a l _ c o m p o s e r . p y   n o w   l e v e r a g e s   P i l l o w   f o r   d y n a m i c   C a r d   r e n d e r i n g   a n d   a d v a n c e d   F F m p e g    i l t e r _ c o m p l e x   f o r   a n i m a t i o n s .   m a i n . p y   i n c o r p o r a t e s   t h i s   n e w   v i s u a l   e n g i n e .  
 
- **Part A Fixes (Visual Sync):** Re-wrote screenshot_engine.py using Dark Glassmorphism, Cam->Hồng gradient border, Be Vietnam Pro font, and Text-only headers. Re-aligned isual_composer.py to use Be Vietnam Pro for ASS subtitles.

- **Part B Enhancements:** Added Ken Burns zoompan to all images (1.0 -> 1.05), added split-view layout for Scene A with multiple images, added decorative gradient accent line to Glassmorphism cards, enhanced pacing variety with regex keywords for Layout B, and implemented Glow Peak Moment for the most important data point (Scene B default).

- **Visual Overhaul (Final Polishing):** Deepened background to dark purple-black (8, 5, 18) with brightness 0.6 to contrast against dark glassmorphism cards. Replaced segmented progress bar with 1 continuous 900px gradient bar at y=1860 below subtitles. Enhanced hook typography with gradient text.

- **Per-Article Visual Context & Strict Isolation:** Refactored sset_manager.py to isolate image candidate pool per article URL. Prevented dynamic article downloads from polluting global sset_index.json. Restricted ind_matching_local_asset to strict multi-token Named Entity matching. Enforced clean fallback (
o_visual_needed) over incorrect entity images.

- **Smart Date/Time vs Metric Filtering:** Implemented clean_text_from_dates_and_ordinals() and extract_real_metric_or_stat() to prevent dates (ngày 15/8, năm 2026), ordinals (lần 2, đợt 1), class grades (lớp 12), and document numbers (thông tư 15) from being falsely parsed as prominent statistics/Layout B counters.

- **Mandatory 2-Image Guarantee:** Enforced in esolve_storyboard_assets() that every output video must contain at least 2 distinct visual assets: 1 Targeted Article Screenshot (Editorial Snippet Evidence Card) + 1 Article/Web Image. Implemented 2-pass resolution to guarantee both assets are always assigned and rendered.

- **Vietnamese Number-Words & Visual Scanner:** Implemented convert_vietnamese_number_words() and updated extract_real_metric_or_stat() to parse number phrases written as words (e.g. 'ba trăm hai mươi sáu' -> '326') and scan is.value in storyboard scenes, accurately routing scenes with candidate counts or test scores into Layout B.
- **Interactive Scene & Element Editor with 0-Token Re-Renderer:** Built full web studio editor in web/index.html, web/app.js, web/style.css, and eview_server.py allowing manual tweaking of scene text, layout switching (HOOK/A/B/C/CTA), stat values/labels, and image URL override, with a 0-token Re-Render button via POST /api/items/<id>/rerender.

- **Custom Image Override & Stat Element Isolation:** Enforced that user-specified image URLs/paths are marked with `source_type: user_custom` and never overwritten by auto-selection algorithms. Prohibited `resolve_storyboard_assets` from attaching image paths to `stat` elements in Layout B. Added article URL image extraction fallback in Web Studio re-render.

- **Phase C.4 Polish & Resilience:** Fixed critical import bug (get_ranked_candidates_for_scene) causing re-render failure. Added fallback logic in Web UI candidate parsing to prioritize direct image paths and user overrides. Added cat_text handling for hook generation in Re-render pipeline.
