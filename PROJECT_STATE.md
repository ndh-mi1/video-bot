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
│   └── music/                      # Kho nhạc nền studio miễn phí
│       ├── track_airport_lounge.mp3
│       ├── track_beauty_flow_lofi.mp3
│       ├── track_carefree_acoustic.mp3
│       └── track_daily_beetle.mp3  # Nhạc nền mặc định mới
├── data/
│   ├── candidates.json             # 30 bài báo giáo dục đã crawl & làm sạch HTML
│   ├── current_script.json         # Kịch bản AI mới nhất sinh từ Candidate
│   └── processed.json              # Lưu vết các candidate_id đã xử lý (chống trùng)
├── logs/
│   └── daily_runner.log            # Nhật ký tự động chạy hàng ngày (M7)
├── output/
│   ├── pending_review/             # Video chờ duyệt (M5/M6)
│   ├── approved/                   # Video đã duyệt, sẵn sàng xuất bản (M6)
│   └── rejected/                   # Video bị từ chối do nội dung không đạt (M6)
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   ├── test_script.py              # 7 unit tests cho Milestone 4 (LLM, Fact-checking, Anti-plagiarism)
│   ├── test_pipeline.py            # 6 unit tests cho Milestone 5 (Orchestrator, Lock, Validation, Dry-run)
│   ├── test_review.py              # 5 unit tests cho Milestone 6 (Review Studio, Approve, Reject, Streaming)
│   └── test_scheduler.py           # 6 unit tests cho Milestone 7 (Daily Automation, Task Scheduler)
├── web/
│   ├── index.html                  # Giao diện Web Review Studio (Dark Mode 3 cột)
│   ├── style.css                   # Phong cách giao diện hiện đại, responsive
│   └── app.js                      # Logic client-side, video player, toast, modals
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock, logs và media
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> M7
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini an toàn (M4)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Music Mix & Render
├── requirements.txt                # Danh sách thư viện Python
├── review_server.py                # Web Server & REST API Review Studio (M6)
├── scheduler.py                    # Trình quản lý Windows Task Scheduler (M7)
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

### 1. Daily Automation & Scheduler (`scheduler.py` + `run_daily.bat`)
- **Tự Động Hóa 07:00 Sáng:** Tích hợp với Windows Task Scheduler qua `schtasks.exe` để tự động đánh thức hệ thống cào tin và render video mỗi ngày.
- **Catch-up Auto Run:** Tự động kích hoạt ngay khi người dùng bật máy tính nếu bỏ lỡ khung giờ 07:00 sáng.
- **CLI & 1-Click Utilities:** Lệnh `python scheduler.py status / setup / remove / run-now` kèm các file `.bat` 1 chạm.
- **Audit Logging:** Ghi nhận toàn bộ tiến trình vào `logs/daily_runner.log`.

### 2. Web Review Studio (`review_server.py` + `web/`)
- **Giao diện Localhost:** Chạy tại `http://localhost:5000`, thiết kế 3 cột trực quan (Danh sách ➔ Player TikTok 9:16 ➔ Bảng Fact-Checking đối chiếu song song bài báo gốc vs kịch bản AI).
- **HTTP 206 Partial Content:** Cho phép tua/phát video mượt mà trên mọi trình duyệt.
- **Workflow Duyệt 1 chạm:** Chuyển đổi trạng thái nguyên tử giữa `pending_review/`, `approved/`, `rejected/`, cập nhật metadata vào `script.json`.
- **Live Trigger:** Nút ⚡ "Tạo video mới" gọi trực tiếp `main.py` từ web kèm theo dõi trạng thái.

### 3. Full Pipeline Orchestration (`main.py`)
- **Single Entrypoint:** Lệnh duy nhất `python main.py` chạy toàn bộ chuỗi từ cào tin ➔ chọn tin ➔ sinh script ➔ TTS ➔ Subtitle highlight ➔ Music mix ➔ Render video.
- **Atomic Build & Quality Gate:** Quá trình build diễn ra trong `.temp_<id>/`, kiểm định kỹ thuật `validate_video()` trước khi move sang `output/pending_review/`.
- **Transaction-Safe Record:** `processed.json` chỉ được ghi khi video đã đóng gói an toàn.
- **Concurrency Lock:** File lock `.pipeline.lock` chống xung đột.

### 4. Automated Test Suite
- Toàn bộ **28/28 tests** trong `tests/` pass 100%.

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
