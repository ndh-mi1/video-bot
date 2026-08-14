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
  ✅ Phase C — Editorial Visual Composition Engine (Visual Storytelling Pipeline, Smart Visual Sourcing, Article Asset Extraction, Targeted Screenshot Snippet Evidence, Multi-Signal Semantic Scoring, 3-Tier Cache, Provenance Metadata + 40 Unit Tests)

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
│   ├── image_cache/                # Cache ảnh cào từ bài báo gốc RSS / OG Image / Screenshots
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
│   ├── test_asset_manager.py       # 3 unit tests cho Phase C (Scoring, Provenance, Fallback)
│   ├── test_asset_extractor.py     # 2 unit tests cho Phase C (Article DOM Crawling & Candidates)
│   └── test_screenshot_engine.py   # 2 unit tests cho Phase C (Editorial Evidence Snippet Card & Cache)
├── web/
│   ├── index.html                  # Giao diện Web Review Studio (Dark Mode 3 cột + Visual Breakdown)
│   ├── style.css                   # Phong cách giao diện hiện đại, responsive
│   └── app.js                      # Logic client-side, video player, toast, modals & provenance
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock, logs và media
├── asset_extractor.py              # Trích xuất toàn diện ảnh & caption từ DOM bài báo (Phase C)
├── asset_manager.py                # Quản lý hình ảnh, Multi-Signal Scoring, 3-tier cache (Phase C)
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> Phase C
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini & Visual Storyboard (M4/Phase C)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5/Phase C)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Visual Elements & Render
├── render_sample.py                # Công cụ render test video có sẵn (0 Token AI)
├── requirements.txt                # Danh sách thư viện Python (Thêm pillow>=10.0.0)
├── review_server.py                # Web Server & REST API Review Studio (M6)
├── scheduler.py                    # Trình quản lý Windows Task Scheduler (M7)
├── screenshot_engine.py            # Sinh thẻ ảnh chụp bằng chứng bài báo Targeted Evidence (Phase C)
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

### 1. Smart Visual Sourcing & Editorial Selection (`asset_extractor.py` & `asset_manager.py`)
- **Toàn diện:** Trích xuất toàn bộ ảnh `<figure>`, `<img>`, `og:image`, `twitter:image`, `caption`, `alt` từ bài báo nguồn.
- **Multi-Signal Semantic Scoring:** Chấm điểm độ tương đồng ngữ nghĩa, thực thể, intent thị giác, giá trị bằng chứng và vị trí bài viết. Ngưỡng chọn lọc $\ge 0.65$.
- **Targeted Evidence Screenshot (`screenshot_engine.py`):** Tự động sinh thẻ bằng chứng trích dẫn văn bản/số liệu chính xác từ bài báo khi cần chứng minh luận điểm.
- **Provenance Transparency:** Lưu vết nguồn gốc rõ ràng, hiển thị trực tiếp trên Web Review Studio.

### 2. Daily Automation & Scheduler (`scheduler.py` + `run_daily.bat`)
- **Tự Động Hóa 07:00 Sáng:** Tích hợp với Windows Task Scheduler qua `schtasks.exe` để tự động đánh thức hệ thống cào tin và render video mỗi ngày.
- **Audit Logging:** Ghi nhận toàn bộ tiến trình vào `logs/daily_runner.log`.

### 3. Web Review Studio (`review_server.py` + `web/`)
- **Giao diện Localhost:** Chạy tại `http://localhost:5000`, thiết kế 3 cột trực quan (Danh sách ➔ Player TikTok 9:16 ➔ Bảng Fact-Checking & Visual Breakdown).
- **HTTP 206 Partial Content:** Cho phép tua/phát video mượt mà trên mọi trình duyệt.

### 4. Automated Test Suite
- Toàn bộ **40/40 tests** trong `tests/` pass 100%.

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
