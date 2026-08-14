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

Next Milestone: Milestone 7 — Daily Automation (Windows Task Scheduler tự động hóa hàng ngày)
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
├── output/
│   ├── pending_review/             # Video chờ duyệt (M5/M6)
│   ├── approved/                   # Video đã duyệt, sẵn sàng xuất bản (M6)
│   └── rejected/                   # Video bị từ chối do nội dung không đạt (M6)
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   ├── test_script.py              # 7 unit tests cho Milestone 4 (LLM, Fact-checking, Anti-plagiarism)
│   ├── test_pipeline.py            # 6 unit tests cho Milestone 5 (Orchestrator, Lock, Validation, Dry-run)
│   └── test_review.py              # 5 unit tests cho Milestone 6 (Review Studio, Approve, Reject, Streaming)
├── web/
│   ├── index.html                  # Giao diện Web Review Studio (Dark Mode 3 cột)
│   ├── style.css                   # Phong cách giao diện hiện đại, responsive
│   └── app.js                      # Logic client-side, video player, toast, modals
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock và media
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> M6
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini an toàn (M4)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Music Mix & Render
├── requirements.txt                # Danh sách thư viện Python
├── review_server.py                # Web Server & REST API Review Studio (M6)
├── task.md                         # Bảng theo dõi tiến độ từng Milestone
├── VT323-Regular.ttf               # Font Pixel chính thức cho Subtitle
├── test_background.mp4             # Video nền gốc (đã tắt tiếng)
└── seamless_test_background.mp4    # Video nền lặp vô tận mượt mà 9.0s
```

---

## D. What Has Been Built & Validated

### 1. Web Review Studio (`review_server.py` + `web/`)
- **Giao diện Localhost:** Chạy tại `http://localhost:5000`, thiết kế 3 cột trực quan (Danh sách ➔ Player TikTok 9:16 ➔ Bảng Fact-Checking đối chiếu song song bài báo gốc vs kịch bản AI).
- **HTTP 206 Partial Content:** Cho phép tua/phát video mượt mà trên mọi trình duyệt.
- **Workflow Duyệt 1 chạm:** Chuyển đổi trạng thái nguyên tử giữa `pending_review/`, `approved/`, `rejected/`, cập nhật metadata vào `script.json`.
- **Live Trigger:** Nút ⚡ "Tạo video mới" gọi trực tiếp `main.py` từ web kèm theo dõi trạng thái.

### 2. Full Pipeline Orchestration (`main.py`)
- **Single Entrypoint:** Lệnh duy nhất `python main.py` chạy toàn bộ chuỗi từ cào tin ➔ chọn tin ➔ sinh script ➔ TTS ➔ Subtitle highlight ➔ Music mix ➔ Render video.
- **Atomic Build & Quality Gate:** Quá trình build diễn ra trong `.temp_<id>/`, kiểm định kỹ thuật `validate_video()` trước khi move sang `output/pending_review/`.
- **Transaction-Safe Record:** `processed.json` chỉ được ghi khi video đã đóng gói an toàn.
- **Concurrency Lock:** File lock `.pipeline.lock` chống xung đột.

### 3. Automated Test Suite
- Toàn bộ **22/22 tests** trong `tests/` pass 100%.

---

## E. Explicitly NOT IMPLEMENTED
- Windows Task Scheduler tự động hóa hàng ngày (thuộc **Milestone 7**).
- Multi-source và Auto upload API (thuộc **Milestone 8** & **Giai đoạn 16**).
- Database, Docker, Redis, Celery (không dùng).

---

## F. Next Step
**Milestone 7 — Daily Automation:**
Thiết lập script tự động chạy hàng ngày vào khung giờ cố định (ví dụ 07:00 sáng) qua Windows Task Scheduler để tự động sinh video vào `output/pending_review/` sẵn sàng chờ người dùng duyệt trên Web Studio.
