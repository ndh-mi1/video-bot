# Project State — AI Short Video Factory

## A. Project Identity
- **Project name:** AI Short Video Factory
- **Goal:** Xây dựng local content factory tạo video ngắn (Shorts/TikTok) tự động từ tin tức giáo dục, có người duyệt trước khi đăng.
- **Developer model:** Solo dev
- **Environment:** Windows 10/11
- **Budget target:** Zero / Low-budget (sử dụng hoàn toàn công cụ & API miễn phí)
- **Runtime:** Chạy độc lập qua Python + FFmpeg CLI, không phụ thuộc Antigravity IDE

---

## B. Current Status
```text
Milestones completed: 
  ✅ Milestone 1 — Hello Video (Edge-TTS + Dynamic Video Background + Seamless Crossfade)
  ✅ Milestone 2 — Subtitle MVP (Whisper Base + Forced Alignment + ASS Subtitles)
  ✅ Milestone 3 — Content Source (RSS Education News Crawler + HTML Sanitization + Tests)
  ✅ Milestone 4 — AI Script Generation (Gemini 3.5 Flash Lite + Fact-Checking + Deduplication + Plagiarism Check + Tests)
  ✅ Phase B — Audio/Visual Aesthetics Optimization (Music Mix Stereo 44.1kHz + Voice Tuning + Hook Animation + Smart Word Highlight)
  ✅ Milestone 5 — Full Pipeline Orchestrator (Single Entrypoint main.py + Atomic Build/Move + Lock + Validation + Tests)
  ✅ Milestone 6 — Review Queue & Web Studio (review_server.py + Web GUI 3 cột + HTTP 206 Streaming + 1-Click Approve/Reject/Generate + Tests)
  ✅ Milestone 7 — Daily Automation (Windows Task Scheduler CLI + Batch/PowerShell Runner + Daily Log + Tests)
  ✅ Phase C — Editorial Visual Composition Engine (Visual Storytelling Pipeline, Smart Visual Sourcing, Article Asset Extraction, Targeted Screenshot Snippet Evidence)
  ✅ Phase C.3 — Kinetic Typography & Dark Glassmorphism Engine (Unified Design System: Be Vietnam Pro font, Cam→Hồng gradient, Dark Glass cards, Ken Burns effect, Split-view layout, Continuous progress bar, Deep-dark animated gradient background)
  ✅ Phase C.4 — Layout Diversification & Deep Image Sourcing Controls (Layout D Quote Highlight, Layout E Comparison / Trước-Sau with auto font scaling & vector arrow, Web Studio Candidate Ranking Gallery Top 3-5 with 1-click select, Toggle Bật/Tắt ảnh từng slide, Dropdown tầng nguồn ưu tiên, 0-Token Re-Render)
  ✅ Phase C.5 — Render optimization + design.md Hook/A/B spacing (user-approved 2026-08-16)
  ✅ Phase C.6 — Script dài hơn + ảnh Wikipedia có chấm điểm + sửa gọi Gemini AFC (2026-08-16/17)
  ✅ Phase C.7 — Branding @bantingiaoduc.ai, tem ngày báo, RSS giáo dục mở rộng, ảnh tĩnh, lịch 7h laptop-safe (2026-08-17)
  ✅ Phase C.8 — Gemini Layout Director + retry kịch bản ngắn + giới hạn lặp ảnh ≤2 lần (2026-08-17)
  ✅ Phase C.9 — Caption đăng TikTok trên Studio + Layout F (timeline) / G (danh sách) (2026-08-17)
  ✅ Phase C.10 — Layout H/I/J, Layout A contain (không crop), lịch 10:00/15:00/20:00 (2026-08-18)

Next: vận hành hàng ngày — 3 clip (10h/15h/20h) → Studio duyệt → đăng tay TikTok. Không mở feature mới trừ khi clip thật lỗi.
Status: READY — auto render 3 khung giờ → pending_review. Tự duyệt, tự up. M8/M9/TikTok API skipped.
Milestone 8: SKIPPED. Milestone 9: SKIPPED. Giai đoạn 16 auto-upload: SKIPPED.
```

---

## C. Detailed Project Structure

```text
video-bot/
├── .agent/
│   └── rules/
│       ├── change-management.md    # Quy tắc quản lý context & thứ tự ưu tiên
│       ├── coding.md               # Quy chuẩn lập trình Python
│       ├── design.md               # Persistent Rules: Bắt buộc >=2 visuals, Smart metric parsing, 0-Token Studio Re-Render
│       ├── project.md              # Ràng buộc dự án solo-dev & rule persistence
│       └── security.md             # Bảo mật API key & credential
├── assets/
│   ├── backgrounds/
│   │   ├── gradient/               # Video nền animated gradient mesh (Cam->Hồng, Tím->Xanh)
│   │   └── test_background.mp4     # Video nền dự phòng
│   ├── fonts/
│   │   ├── BeVietnamPro-Black.ttf
│   │   ├── BeVietnamPro-Bold.ttf
│   │   └── BeVietnamPro-SemiBold.ttf
│   └── music/                      # Kho nhạc nền studio miễn phí
│       ├── track_airport_lounge.mp3
│       ├── track_beauty_flow_lofi.mp3
│       ├── track_carefree_acoustic.mp3
│       └── track_daily_beetle.mp3  # Nhạc nền mặc định mới
├── data/
│   ├── asset_index.json            # Chỉ mục metadata tài nguyên hình ảnh (Phase C)
│   ├── candidates.json             # 30 bài báo giáo dục đã crawl & làm sạch HTML
│   ├── current_script.json         # Kịch bản AI mới nhất sinh từ Candidate
│   ├── demo_all_layouts.json       # Kịch bản demo đủ HOOK/A–J/CTA
│   ├── image_cache/                # Cache ảnh cào từ bài báo gốc RSS / OG Image / Screenshots / User edits
│   └── processed.json              # Lưu vết các candidate_id đã xử lý (chống trùng)
├── layout_director.py              # Gemini Layout Director — gợi ý layout + card text (Phase C.8)
├── compare_layout_modes.py         # Dev tool: so sánh Code routing vs Gemini Director
├── preview_all_layouts.py          # Dev: xuất PNG từng layout vào output/layout_preview/
├── check_design_compliance.py      # Kiểm tra lưới 1080×1920, font, gradient, ≥2 ảnh
├── logs/
│   └── daily_runner.log            # Nhật ký tự động chạy hàng ngày (M7)
├── output/
│   ├── pending_review/             # Video chờ duyệt (M5/M6/Phase C)
│   ├── approved/                   # Video đã duyệt, sẵn sàng xuất bản (M6)
│   └── rejected/                   # Video bị từ chối do nội dung không đạt (M6)
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   ├── test_script.py              # Unit tests M4 (prompt dài, validate 130–240 từ, anti-plagiarism)
│   ├── test_pipeline.py            # 6 unit tests cho Milestone 5 (Orchestrator, Lock, Validation, Dry-run)
│   ├── test_review.py              # Unit tests M6 (Review Studio + lọc lỗi AFC trên stderr)
│   ├── test_scheduler.py           # Unit tests M7 (nhiều mốc 10:00/15:00/20:00, XML pin/wake)
│   ├── test_visual_composer.py     # 12 unit tests cho Phase C/C.3 (Storyboard, Scenes, Overlay, Layout B/C/Peak)
│   ├── test_asset_manager.py       # Unit tests Phase C (scoring, Wikipedia query, entity, ≥2 visuals)
│   ├── test_asset_extractor.py     # 2 unit tests cho Phase C (Article DOM Crawling & Candidates)
│   ├── test_screenshot_engine.py   # Unit tests chụp web + thẻ editorial + cache
│   ├── test_design_compliance.py   # Kiểm tra lưới 1080×1920, font, gradient, ≥2 ảnh
│   └── test_layout_director.py     # Layout Director validate + enforce_image_policy
├── web/
│   ├── index.html                  # Giao diện Web Review Studio (3 cột + Interactive Scene Editor)
│   ├── style.css                   # Phong cách giao diện hiện đại, responsive, Scene Editor Card styles
│   └── app.js                      # Logic client-side, video player, toast, modals, Scene Editor & 0-Token Re-Render
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock, logs và media
├── asset_extractor.py              # Trích xuất toàn diện ảnh & caption từ DOM bài báo (Phase C)
├── asset_manager.py                # Quản lý hình ảnh, Multi-Signal Scoring, 2-Pass Resolution, Custom Image Preservation (Phase C.4)
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> Phase C.4
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini & Visual Storyboard (M4/Phase C)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5/Phase C)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Visual Elements & Render
├── requirements.txt                # Danh sách thư viện Python
├── review_server.py                # Web Server, REST API Review Studio & 0-Token Re-Renderer (M6/Phase C.4)
├── scheduler.py                    # Trình quản lý Windows Task Scheduler (M7)
├── screenshot_engine.py            # Chụp đoạn bài (Playwright Chromium/Edge/Chrome) + thẻ editorial fallback
├── visual_composer.py              # Editorial Visual Composition, Layout A–J & FFmpeg Overlay Engine
├── run_daily.bat                   # Runner hàng ngày (Batch)
├── run_daily.ps1                   # Runner hàng ngày (PowerShell)
├── setup_scheduler.bat             # 1-click cài đặt lịch chạy tự động
├── remove_scheduler.bat            # 1-click hủy lịch chạy tự động
└── task.md                         # Bảng theo dõi tiến độ từng Milestone
```

---

## D. What Has Been Built & Validated

### 1. Smart Visual Sourcing & Editorial Selection (`asset_extractor.py` & `asset_manager.py`)
- **Toàn diện:** Trích xuất toàn bộ ảnh `<figure>`, `<img>`, `og:image`, `twitter:image`, `caption`, `alt` từ bài báo nguồn.
- **Multi-Signal Semantic Scoring:** Chấm điểm độ tương đồng ngữ nghĩa, thực thể, intent thị giác, giá trị bằng chứng và vị trí bài viết. Ngưỡng chọn lọc >= 0.65.
- **Mandatory >=2 Visuals Guarantee:** Bắt buộc mỗi video phải có ít nhất 2 visual assets: 1 Targeted Article Screenshot + 1 Article/Web Image.
- **Web image (Wikipedia/Commons):** OpenSearch vi → en → Commons; chấm `title_relevance`; bỏ trang định hướng, icon, SVG, thumbnail < 280px. Thực thể tìm kiếm ưu tiên Olympic / chuyên / đại học, không lấy 4 từ đầu tiêu đề chung. Bỏ `requests`; dùng `urllib` + User-Agent Wikipedia.
- **Targeted Evidence Screenshot (`screenshot_engine.py`):** Chụp đoạn bài thật qua Playwright (Chromium / Edge / Chrome), cắt quanh câu khớp; fallback thẻ editorial nền tối nếu không chụp được.
- **Custom Image Preservation:** Khi người dùng dán link ảnh tùy chỉnh (URL hoặc local path), hệ thống bảo toàn 100% và ưu tiên tuyệt đối trong quá trình render video.
- **Smart Date/Metric Filtering:** Loại bỏ ngày tháng (ngày 15/8, năm 2026), số thứ tự (lần 2, đợt 1), lớp học (lớp 12), số thông tư khỏi bộ bóc tách số liệu phóng to. Chuyển đổi số viết bằng chữ tiếng Việt ('ba trăm hai mươi sáu' -> '326') để tự động kích hoạt Layout B.

### 2. Kinetic Typography & Dark Glassmorphism Engine (`visual_composer.py`)
- **Design System Thống Nhất:** Font Be Vietnam Pro, bảng màu Cam->Hồng gradient, thẻ Dark Glassmorphism viền bo cong phát sáng, thanh tiến trình 1 bar liền mạch đáy video.
- **Layout Đa Dạng (HOOK, A–J, CTA):** Split-view Layout A (fit contain, không crop), Stat Layout B, card C, quote D, so sánh E, timeline F, danh sách G, ranking H, lưu ý I, địa danh J. Ảnh tĩnh (không Ken Burns).

### 3. Web Studio & Interactive 0-Token Re-Renderer (`review_server.py` + `web/`)
- **Giao diện Localhost 3 Cột:** Chạy tại `http://localhost:5000`, player TikTok 9:16, bảng Fact-Checking, thanh điều khiển Re-Render.
- **Scene & Element Editor:** Cho phép người dùng chỉnh sửa trực tiếp lời thoại từng scene, đổi layout linh hoạt (HOOK/A–J/CTA), sửa số liệu phóng to, sửa nhãn, dán URL ảnh mạng hoặc đường dẫn local với live image preview.
- **0-Token Re-Render:** Bấm nút Re-Render chạy trực tiếp qua TTS + Whisper Alignment + Visual Composer + FFmpeg mà không tốn token Gemini.
- **Lỗi pipeline:** Toast không còn hiện cảnh báo AFC của SDK; lấy dòng lỗi thật từ stdout/stderr.

### 4. Automated Test Suite
- Toàn bộ tests trong `tests/` pass (2026-08-17, gồm layout director + asset reuse).

### 5. Phase C.8 — Layout Director & Asset Policy (2026-08-17)
- **`layout_director.py`:** Gemini gợi ý layout + card text; `enforce_image_policy()` bù khi thiếu ảnh.
- **`generate_script_with_validation()`:** Retry khi kịch bản quá ngắn/dài (tối đa 2 lần sửa).
- **`AssetUsageTracker`:** Cùng ảnh tối đa **2 lần**/video; lần 3+ chọn ảnh khác.
- **`main.py` bước 3b:** Layout Director mặc định bật; `--skip-layout-director` để tắt.
- **`compare_layout_modes.py`:** So sánh Code vs Gemini trên cùng TTS (dev).

### 6. Critical Bug Fixes (Phase C.4 Polish)
- **Re-render Resilience:** Đã sửa lỗi ngầm (silent fail) khi import sai tên hàm `get_ranked_candidates_for_scene` khiến toàn bộ luồng tạo video bị sập.
- **Image Overrides & Candidate Selection:** Fix logic fallback để ưu tiên dùng ảnh do người dùng chọn (`assetPath` từ HTML snippet) hoặc dán link thay vì bị ghi đè bởi luồng cào tự động cũ. Sửa lỗi "Ảnh lỗi" trên Web UI do parse HTML sai.
- **Hook Variables:** Đã vá lỗi biến `cat_text` không được define trong luồng sinh video.
- **Gemini AFC:** SDK mới cảnh báo khi `Models.generate_content` có config. Đã chuyển `generate_script.py` sang `Chat.send_message` và tắt AFC.

### 7. Script generation (`generate_script.py`)
- Prompt: 140–220 từ, 5–7 cảnh, tên riêng tra Wikipedia; validate 130–240 từ.

### 8. Lịch 3 khung giờ (2026-08-18)
- Task `AIVideoFactory_Daily`: **10:00, 15:00, 20:00**. Mỗi lần 1 video (`main.py --force-crawl`) vào `pending_review`.
- Người duyệt trên Studio, đăng TikTok bằng tay. Không auto-upload.

---

## E. Explicitly NOT IMPLEMENTED
- Multi-source crawlers (GitHub trending, Weird facts): **SKIPPED** — chỉ kênh giáo dục (2026-08-17).
- Milestone 9 Analytics CSV: **SKIPPED** — user không điền tay; TikTok không cho app nhỏ kéo số.
- Giai đoạn 16 Auto upload / TikTok Developers / Draft API: **SKIPPED** (2026-08-18).
- Database, Docker, Redis, Celery, cloud (Giai đoạn 17 — không dùng).
- Thông báo Windows / gói file sẵn khi clip xong: **chưa làm** — chỉ làm nếu user yêu cầu.

---

## F. Kế hoạch sắp tới (vận hành, không phải milestone code)

1. **Hàng ngày:** để Task Scheduler render 3 clip (10:00, 15:00, 20:00). Máy nên mở/ngủ được đánh thức; nếu job trước còn chạy thì lần sau bị bỏ (`IgnoreNew`) — bù bằng `python scheduler.py run-now`.
2. **Duyệt:** `python review_server.py` → `http://localhost:5000` — đối chiếu bài gốc, sửa scene/ảnh nếu cần, re-render 0 token, Approve.
3. **Đăng:** kéo `output/approved/` (hoặc pending đã duyệt) lên TikTok app; dán `post_caption` + hashtag từ Studio.
4. **Chất lượng:** chỉ mở lại code khi clip thật lỗi (chữ đè, ảnh sai, giọng, RSS trống, lịch không chạy).
5. **Không làm** trừ khi user yêu cầu rõ: M8, M9, auto-upload, Developer app, refactor `app/`, Docker/DB.

