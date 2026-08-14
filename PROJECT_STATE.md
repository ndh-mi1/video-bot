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

Next Milestone: Milestone 5 — Full Pipeline Orchestrator (Single Entrypoint main.py)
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
│   ├── current_script.json         # Kịch bản AI mới nhất sinh ra từ Candidate
│   └── processed.json              # Lưu vết các candidate_id đã xử lý (chống trùng 100%)
├── tests/
│   ├── test_news.py                # 4 unit tests cho Milestone 3 (Crawler & Schema)
│   └── test_script.py              # 7 unit tests cho Milestone 4 (LLM, Fact-checking, Anti-plagiarism)
├── .env.example                    # Mẫu cấu hình biến môi trường
├── .env                            # Chứa GEMINI_API_KEY & cấu hình môi trường local
├── .gitignore                      # Loại bỏ venv, cache, media files và logs
├── decisions.md                    # Nhật ký toàn bộ các quyết định kỹ thuật từ M1 -> M4 (B1-B5)
├── fetch_news.py                   # Module cào tin RSS & làm sạch HTML (M3)
├── generate_script.py              # Module sinh kịch bản AI Gemini có kiểm duyệt & an toàn dữ liệu (M4)
├── implementation_plan.md          # Lộ trình dài hạn của dự án
├── PROJECT_STATE.md                # Bản chụp trạng thái và kiến trúc dự án hiện tại
├── quick_test.py                   # Engine xử lý TTS, Subtitle Word-Highlight, Music Mix & Render Video
├── requirements.txt                # Danh sách thư viện Python cần thiết
├── task.md                         # Bảng theo dõi tiến độ từng Milestone
├── VT323-Regular.ttf               # Font Pixel chính thức cho Subtitle
├── test_background.mp4             # Video nền gốc
├── seamless_test_background.mp4    # Video nền đã xử lý Seamless Loop chống khựng hình (M1)
├── output_test_nam_sub.mp4         # Video thành phẩm mới nhất (Giọng Nam + Nhạc + Sub Highlight)
└── output_test_nu_sub.mp4          # Video thành phẩm mới nhất (Giọng Nữ + Nhạc + Sub Highlight)
```

---

## D. What Has Been Built & Validated

### 1. Content Pipeline (M3 + M4)
- **Crawler (`fetch_news.py`)**: Cào RSS giáo dục từ VNExpress, Tuổi Trẻ, Dân Trí. Bóc sạch thẻ HTML qua BeautifulSoup, tạo hash ID duy nhất theo URL.
- **AI Generator (`generate_script.py`)**: Kết nối Gemini API (`gemini-3.5-flash-lite`). Prompt ép chặt chỉ dùng số liệu trong bài, nghiêm cấm suy diễn dù là chi tiết nhỏ, đa dạng câu kêu gọi ở ending, cấm sao chép >10 từ liên tiếp, kiểm soát [80, 130] từ, gắn cờ `needs_review: true`, chống trùng lặp qua `data/processed.json`.

### 2. Video & Audio Engine (`quick_test.py`)
- **Video:** Render dọc TikTok 1080x1920, H.264, xfade 1.0s crossfade lặp nền mượt mà.
- **Audio Mixing (B1):** Giọng đọc 100%, Nhạc nền Acoustic 10%, Fade in/out 1s, chuẩn âm thanh Stereo 44.1kHz (AAC 192kbps).
- **Voice Tuning (B3):** Giọng đọc Edge-TTS tốc độ `+18%`, pitch `-5Hz` (trầm ấm, uy tín), chèn khoảng nghỉ `~300ms` sau câu Hook.
- **Hook Intro (B4):** 3 giây đầu hiển thị chữ to 125px màu Vàng rực rỡ với hiệu ứng pop-in zoom.
- **Subtitle Smart Chunking & Highlight (B5):** 
  - Phân tách theo ranh giới câu (`.`, `!`, `?`, `;`, `:`), tuyệt đối không để câu mới dính vào đuôi câu cũ.
  - Chia cụm 3-4 từ cân đối, từ đang phát âm đổi màu Vàng rực rỡ (`&H0000FFFF`), các từ còn lại màu Trắng (`&H00FFFFFF`).

### 3. Automated Test Suite
- Toàn bộ **11/11 tests** trong `tests/test_news.py` và `tests/test_script.py` pass 100%.

---

## E. Explicitly NOT IMPLEMENTED
- File `main.py` đóng vai trò nhạc trưởng Full Pipeline (thuộc **Milestone 5**).
- Tái cấu trúc thư mục dạng module hóa `app/` (tuân thủ nguyên tắc MVP trước, kiến trúc sau).
- Giao diện Review Queue (Milestone 6).
- Windows Task Scheduler hàng ngày (Milestone 7).
- Multi-source và Auto upload API (Milestone 8 & Giai đoạn 16).

---

## F. Next Step
**Milestone 5 — Full Pipeline Orchestrator:**
Xây dựng file `main.py` gom toàn bộ pipeline vào một lệnh duy nhất:
`Crawl -> Chọn tin -> Sinh script AI -> TTS -> Align Subtitle -> Render Video -> Xuất video chờ duyệt`.
