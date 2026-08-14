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
  ✅ Phase C — Editorial Visual Composition Engine (Visual Storytelling Pipeline, Image/B-roll Core Primary Capability, Asset Manager 3-Tier Cache, Stat Cards, Top Badge, Progress Bar, Watermark + 36 Unit Tests)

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
│       ├── project.md              # Ràng buộc dự án solo-dev
│       └── security.md             # Bảo mật API key & credential
├── assets/
│   ├── audio_b3_variations/        # 7 biến thể audio kiểm thử giọng đọc B3
│   ├── fonts/
│   │   └── NotoSans-Bold.ttf       # Font chuẩn bị sẵn dự phòng cho VT323
│   ├── images/                     # Kho asset hình ảnh giáo dục tuyển chọn (Phase C)
│   │   └── daihoc_y_hanoi.jpg
│   └── music/                      # Kho nhạc nền studio miễn phí
│       ├── track_airport_lounge.mp3
│       ├── track_beauty_flow_lofi.mp3
│       ├── track_carefree_acoustic.mp3
│       └── track_daily_beetle.mp3  # Nhạc nền mặc định mới
├── data/
│   ├── asset_index.json            # Chỉ mục metadata tài nguyên hình ảnh (Phase C)
│   ├── candidates.json             # 30 bài báo giáo dục đã crawl & làm sạch HTML
│   ├── current_script.json         # Kịch bản AI mới nhất sinh từ Candidate
│   ├── image_cache/                # Cache ảnh cào từ bài báo gốc RSS / OG Image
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
│   ├── test_visual_composer.py     # 5 unit tests cho Phase C (Storyboard, Scenes, Overlay, Collision)
│   └── test_asset_manager.py       # 3 unit tests cho Phase C (Image Cache, Tag Matching, Storyboard Resolution)
├── web/
│   ├── index.html                  # Giao diện Web Review Studio (Dark Mode 3 cột)
│   ├── style.css                   # Phong cách giao diện hiện đại, responsive
│   └── app.js                      # Logic client-side, video player, toast, modals
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock, logs và media
├── asset_manager.py                # Quản lý hình ảnh, tải og:image, 3-tier cache (Phase C)
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> Phase C
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini & Visual Storyboard (M4/Phase C)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5/Phase C)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Visual Elements & Render
├── render_sample.py                # Công cụ render test video có sẵn (0 Token AI)
├── requirements.txt                # Danh sách thư viện Python
├── review_server.py                # Web Server & REST API Review Studio (M6)
├── scheduler.py                    # Trình quản lý Windows Task Scheduler (M7)
├── visual_composer.py              # Editorial Visual Composition & FFmpeg Overlay Engine (Phase C)
├── run_daily.bat                   # Runner hàng ngày (Batch)
├── run_daily.ps1                   # Runner hàng ngày (PowerShell)
├── setup_scheduler.bat             # 1-click cài đặt lịch chạy tự động
├── remove_scheduler.bat            # 1-click hủy lịch chạy tự động
├── task.md                         # Bảng theo dõi tiến độ từng Milestone
├── VT323-Regular.ttf               # Font Pixel chính thức cho Subtitle
├── test_background.mp4             # Video nền gốc (đã tắt tiếng)
└── seamless_test_background.mp4    # Video nền lặp vô tận mượt mà 9.0s
```

---

## D. What Has Been Built & Validated

### 1. Editorial Visual Composition Engine (`visual_composer.py` & `asset_manager.py`)
- **Image/B-roll Core Capability:** Phân cảnh Scene theo mục đích biên tập (`purpose`), chèn ảnh minh họa khớp theo nhịp thoại giọng đọc, scale thẻ ảnh chuẩn Safe-zone (`Y: 300 ➔ 1350`) với viền bo góc và hiệu ứng chuyển động (`fade_in/out`, `pop_zoom`, `slide`).
- **3-Tier Asset Cache:** Quản lý tài nguyên qua `asset_index.json`, tự động tải ảnh gốc `og:image` từ bài báo, tái sử dụng offline, không ép chèn ảnh khi không có giá trị biên tập (`Zero Forced Images`).
- **6-Layer Visual Elements:** Category Badge, Hook Card 3s đầu, Dynamic Stat Callout Box, Bottom Progress Bar, Channel Watermark và Subtitle Karaoke chống lặp từ.

### 2. Daily Automation & Scheduler (`scheduler.py` + `run_daily.bat`)
- **Tự Động Hóa 07:00 Sáng:** Tích hợp với Windows Task Scheduler qua `schtasks.exe` để tự động đánh thức hệ thống cào tin và render video mỗi ngày.
- **Audit Logging:** Ghi nhận toàn bộ tiến trình vào `logs/daily_runner.log`.

### 3. Web Review Studio (`review_server.py` + `web/`)
- **Giao diện Localhost:** Chạy tại `http://localhost:5000`, thiết kế 3 cột trực quan (Danh sách ➔ Player TikTok 9:16 ➔ Bảng Fact-Checking đối chiếu song song bài báo gốc vs kịch bản AI).
- **HTTP 206 Partial Content:** Cho phép tua/phát video mượt mà trên mọi trình duyệt.

### 4. Automated Test Suite
- Toàn bộ **36/36 tests** trong `tests/` pass 100%.

---

## E. Explicitly NOT IMPLEMENTED
- Multi-source crawlers (GitHub trending, Weird facts) (thuộc **Milestone 8**).
- Bảng phân tích thủ công Analytics (thuộc **Milestone 9**).
- Auto upload / Publishing APIs (Giai đoạn 16).
- Database, Docker, Redis, Celery (không dùng).

---

## F. Next Step
**Milestone 8 — Multi-Source Expansion:**
Mở rộng nguồn nội dung sang GitHub Trending / Recent Repositories (`app/sources/github.py`) và Chuyện lạ / Weird Facts (`app/sources/weird.py`).
