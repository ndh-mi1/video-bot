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

Next Milestone: Milestone 8 — Multi-Source Expansion (GitHub Trending & Weird Facts)
Status: READY TO START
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
│   ├── image_cache/                # Cache ảnh cào từ bài báo gốc RSS / OG Image / Screenshots / User edits
│   └── processed.json              # Lưu vết các candidate_id đã xử lý (chống trùng)
├── logs/
│   └── daily_runner.log            # Nhật ký tự động chạy hàng ngày (M7)
├── output/
│   ├── pending_review/             # Video chờ duyệt (M5/M6/Phase C)
│   ├── approved/                   # Video đã duyệt, sẵn sàng xuất bản (M6)
│   └── rejected/                   # Video bị từ chối do nội dung không đạt (M6)
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   ├── test_script.py              # 7 unit tests cho Milestone 4 (LLM, Fact-checking, Anti-plagiarism)
│   ├── test_pipeline.py            # 6 unit tests cho Milestone 5 (Orchestrator, Lock, Validation, Dry-run)
│   ├── test_review.py              # 5 unit tests cho Milestone 6 (Review Studio, Approve, Reject, Streaming)
│   ├── test_scheduler.py           # 6 unit tests cho Milestone 7 (Daily Automation, Task Scheduler)
│   ├── test_visual_composer.py     # 12 unit tests cho Phase C/C.3 (Storyboard, Scenes, Overlay, Layout B/C/Peak)
│   ├── test_asset_manager.py       # 5 unit tests cho Phase C/C.4 (Scoring, Provenance, Fallback, Mandatory >=2 Visuals)
│   ├── test_asset_extractor.py     # 2 unit tests cho Phase C (Article DOM Crawling & Candidates)
│   └── test_screenshot_engine.py   # 2 unit tests cho Phase C (Editorial Evidence Snippet Card & Cache)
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
├── screenshot_engine.py            # Sinh thẻ ảnh chụp bằng chứng bài báo Targeted Evidence (Phase C)
├── visual_composer.py              # Editorial Visual Composition, Layout B/C/Peak & FFmpeg Overlay Engine (Phase C.3/C.4)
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
- **Targeted Evidence Screenshot (`screenshot_engine.py`):** Tự động sinh thẻ bằng chứng trích dẫn văn bản/số liệu chính xác từ bài báo khi cần chứng minh luận điểm.
- **Custom Image Preservation:** Khi người dùng dán link ảnh tùy chỉnh (URL hoặc local path), hệ thống bảo toàn 100% và ưu tiên tuyệt đối trong quá trình render video.
- **Smart Date/Metric Filtering:** Loại bỏ ngày tháng (ngày 15/8, năm 2026), số thứ tự (lần 2, đợt 1), lớp học (lớp 12), số thông tư khỏi bộ bóc tách số liệu phóng to. Chuyển đổi số viết bằng chữ tiếng Việt ('ba trăm hai mươi sáu' -> '326') để tự động kích hoạt Layout B.

### 2. Kinetic Typography & Dark Glassmorphism Engine (`visual_composer.py`)
- **Design System Thống Nhất:** Font Be Vietnam Pro, bảng màu Cam->Hồng gradient, thẻ Dark Glassmorphism viền bo cong phát sáng, thanh tiến trình 1 bar liền mạch đáy video.
- **Layout Đa Dạng (A, B, C, HOOK, CTA):** Split-view Layout A, Animated Stat Counter Layout B với Glow Peak Moment, Kinetic Text Cards Layout C, Ken Burns zoompan mượt mà trên tất cả hình ảnh.

### 3. Web Studio & Interactive 0-Token Re-Renderer (`review_server.py` + `web/`)
- **Giao diện Localhost 3 Cột:** Chạy tại `http://localhost:5000`, player TikTok 9:16, bảng Fact-Checking, thanh điều khiển Re-Render.
- **Scene & Element Editor:** Cho phép người dùng chỉnh sửa trực tiếp lời thoại từng scene, đổi layout linh hoạt (HOOK/A/B/C/CTA), sửa số liệu phóng to, sửa nhãn, dán URL ảnh mạng hoặc đường dẫn local với live image preview.
- **0-Token Re-Render:** Bấm nút Re-Render chạy trực tiếp qua TTS + Whisper Alignment + Visual Composer + FFmpeg mà không tốn token Gemini.

### 4. Automated Test Suite
- Toàn bộ **52/52 tests** trong `tests/` pass 100%.

### 5. Critical Bug Fixes (Phase C.4 Polish)
- **Re-render Resilience:** Đã sửa lỗi ngầm (silent fail) khi import sai tên hàm `get_ranked_candidates_for_scene` khiến toàn bộ luồng tạo video bị sập.
- **Image Overrides & Candidate Selection:** Fix logic fallback để ưu tiên dùng ảnh do người dùng chọn (`assetPath` từ HTML snippet) hoặc dán link thay vì bị ghi đè bởi luồng cào tự động cũ. Sửa lỗi "Ảnh lỗi" trên Web UI do parse HTML sai.
- **Hook Variables:** Đã vá lỗi biến `cat_text` không được define trong luồng sinh video.

---

## E. Explicitly NOT IMPLEMENTED
- Multi-source crawlers (GitHub trending, Weird facts) (thuộc **Milestone 8**).
- Bảng phân tích thủ công Analytics (thuộc **Milestone 9**).
- Auto upload / Publishing APIs (Giai đoạn 16).
- Database, Docker, Redis, Celery (không dùng).
