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

Next Milestone: Milestone 6 — Review Queue (Giao diện / CLI duyệt video trước khi đăng)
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
│       ├── track_carefree_acoustic.mp3  # Nhạc nền mặc định (Acoustic Ukulele)
│       └── track_daily_beetle.mp3
├── data/
│   ├── candidates.json             # 30 bài báo giáo dục đã crawl & làm sạch HTML
│   ├── current_script.json         # Kịch bản AI mới nhất sinh từ Candidate
│   └── processed.json              # Lưu vết các candidate_id đã xử lý (chống trùng)
├── output/
│   └── pending_review/             # Kho chứa các gói video thành phẩm chờ duyệt thủ công (M5/M6)
│       └── <timestamp>_<id>/       # Mỗi gói gồm: video.mp4, script.json, subtitle.ass, voice.mp3, audio_mixed.m4a
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   ├── test_script.py              # 7 unit tests cho Milestone 4 (LLM, Fact-checking, Anti-plagiarism)
│   └── test_pipeline.py            # 6 unit tests cho Milestone 5 (Orchestrator, Lock, Validation, Dry-run)
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình local
├── .gitignore                      # Bỏ qua venv, cache, output/, lock và media
├── decisions.md                    # Nhật ký toàn bộ quyết định kỹ thuật từ M1 -> M5
├── fetch_news.py                   # Module cào tin tức giáo dục RSS (M3)
├── generate_script.py              # Module sinh kịch bản Gemini an toàn (M4)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── main.py                         # Nhạc trưởng Full Pipeline Orchestrator 1 chạm (M5)
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án
├── quick_test.py                   # Engine TTS, Subtitle Highlight, Music Mix & Render
├── requirements.txt                # Danh sách thư viện Python
├── task.md                         # Bảng theo dõi tiến độ từng Milestone
├── VT323-Regular.ttf               # Font Pixel chính thức cho Subtitle
├── test_background.mp4             # Video nền gốc
└── seamless_test_background.mp4    # Video nền đã xử lý loop vô tận mượt mà
```

---

## D. What Has Been Built & Validated

### 1. Full Pipeline Orchestration (`main.py`)
- **Single Entrypoint:** Lệnh duy nhất `python main.py` chạy toàn bộ chuỗi từ cào tin ➔ chọn tin ➔ sinh script ➔ TTS ➔ Subtitle highlight ➔ Music mix ➔ Render video.
- **Atomic Build & Quality Gate:** Quá trình build diễn ra trong `.temp_<id>/`, kiểm định kỹ thuật `validate_video()` (size > 1MB, duration > 15s, 1080x1920, Stereo 44.1kHz) trước khi move sang `output/pending_review/<timestamp>_<id>/`.
- **Transaction-Safe Record:** `processed.json` chỉ được ghi khi video đã đóng gói an toàn vào `pending_review/`.
- **Concurrency Lock:** File lock `.pipeline.lock` chống race condition khi chạy nhiều process.
- **Safety Flags:** Hỗ trợ `--voice nam|nu`, `--rate`, `--pitch`, `--force-crawl`, `--dry-run`, `--candidate-id`, `--music`, `--bg`.

### 2. Content Pipeline (M3 + M4)
- **Crawler (`fetch_news.py`)**: Cào RSS giáo dục từ VNExpress, Tuổi Trẻ, Dân Trí. Bóc sạch thẻ HTML qua BeautifulSoup, tạo hash ID duy nhất theo URL.
- **AI Generator (`generate_script.py`)**: Kết nối Gemini API (`gemini-3.5-flash-lite`). Prompt ép chặt chỉ dùng số liệu trong bài, nghiêm cấm suy diễn, cấm sao chép >10 từ liên tiếp, kiểm soát [80, 130] từ, gắn cờ `needs_review: true`.

### 3. Video & Audio Engine (`quick_test.py`)
- **Video:** Render dọc TikTok 1080x1920, H.264, xfade 1.0s crossfade lặp nền mượt mà.
- **Audio Mixing (B1):** Giọng đọc 100%, Nhạc nền Acoustic 10%, Fade in/out 1s, chuẩn âm thanh Stereo 44.1kHz (AAC 192kbps).
- **Voice Tuning (B3):** Giọng đọc Edge-TTS tốc độ `+18%`, pitch `-5Hz` (trầm ấm), chèn khoảng nghỉ `~300ms` sau câu Hook.
- **Hook Intro (B4):** 3 giây đầu hiển thị chữ to 125px màu Vàng rực rỡ với hiệu ứng pop-in zoom.
- **Subtitle Smart Chunking & Highlight (B5):** Phân tách theo ranh giới câu, highlight từ đang phát âm màu Vàng rực rỡ.

### 4. Automated Test Suite
- Toàn bộ **17/17 tests** trong `tests/test_news.py`, `tests/test_script.py`, `tests/test_pipeline.py` pass 100%.

---

## E. Explicitly NOT IMPLEMENTED
- Giao diện / CLI Review Queue (`approve`/`reject`) (thuộc **Milestone 6**).
- Windows Task Scheduler tự động hóa hàng ngày (thuộc **Milestone 7**).
- Multi-source và Auto upload API (thuộc **Milestone 8** & **Giai đoạn 16**).
- Database, Docker, Redis, Celery (không dùng).

---

## F. Next Step
**Milestone 6 — Review Queue:**
Xây dựng workflow duyệt kịch bản và video (CLI hoặc Web UI nhẹ) để người dùng xem trước, bấm Duyệt (Chuyển sang `approved/`) hoặc Hủy (Chuyển sang `rejected/`).
