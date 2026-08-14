# 🎬 AI Short Video Factory

> **Local Content Factory** tự động hóa quy trình sản xuất video ngắn (TikTok / YouTube Shorts / Reels) từ tin tức giáo dục hàng ngày, tích hợp cơ chế kiểm duyệt con người (Human-in-the-Loop) qua Web Studio trực quan.

---

## 🌟 Tính Năng Nổi Bật

* 📡 **Cào tin tức tự động (Milestone 3):** Tự động cào và làm sạch HTML từ các chuyên mục giáo dục uy tín (VNExpress, Tuổi Trẻ, Dân Trí).
* 🤖 **AI Kịch bản an toàn (Milestone 4):** Gemini 3.5 Flash Lite viết kịch bản TikTok 30-45s theo cấu trúc `Hook ➔ Body ➔ Ending`, ép chặt chỉ dùng số liệu trong bài, chống bịa đặt và chống sao chép nguyên văn.
* 🎙️ **Giọng đọc & Nhạc nền Studio (Gói B1-B3):** Edge-TTS giọng Nam/Nữ chuẩn tốc độ `+18%`, pitch `-5Hz` (trầm ấm, uy tín), nghỉ `300ms` sau Hook; hòa âm nhạc nền Acoustic/Daily Beetle Stereo 44.1kHz.
* 📝 **Phụ đề Karaoke Highlight (Gói B4-B5):** Whisper word alignment, hiệu ứng Hook 125px Pop-in Zoom màu Vàng, phụ đề ngắt câu chuẩn xác và nhảy màu từng từ đang phát âm.
* 🚀 **Full Pipeline 1 chạm (Milestone 5):** Lệnh `python main.py` chạy từ A đến Z với file lock chống xung đột, build nguyên tử (atomic build) và kiểm định video `validate_video()`.
* 🌐 **Web Review Studio Localhost (Milestone 6):** Giao diện web chạy trực tiếp tại `http://localhost:5000` với video player 9:16, đối chiếu song song bài báo gốc vs kịch bản AI, nút Duyệt / Từ chối 1 chạm và nút Tạo video mới.

---

## 🚀 Hướng Dẫn Khởi Chạy Nhanh

### 1. Cài đặt Môi trường
Dự án yêu cầu **Python 3.10+** và **FFmpeg** đã được cài đặt vào hệ thống.

```bash
# 1. Clone repository
git clone https://github.com/ndh-mi1/video-bot.git
cd video-bot

# 2. Tạo và kích hoạt môi trường ảo
python -m venv .venv
.\.venv\Scripts\activate

# 3. Cài đặt các thư viện phụ thuộc
pip install -r requirements.txt

# 4. Cấu hình API Key
cp .env.example .env
# Mở file .env và điền GEMINI_API_KEY của bạn
```

---

### 2. Khởi chạy Web Review Studio (Khuyên Dùng)

Chỉ cần chạy lệnh sau để mở giao diện quản lý và duyệt video trên trình duyệt:

```bash
python review_server.py
```

* 🌐 **Địa chỉ truy cập:** [http://localhost:5000](http://localhost:5000)
* **Các tính năng trên giao diện Web:**
  * 📱 **Xem Video 9:16:** Trình phát video dọc có đầy đủ âm thanh, nhạc nền và phụ đề karaoke.
  * 🔍 **Soi số liệu (Fact-checking):** Đặt cạnh nhau bài báo gốc và kịch bản AI để kiểm tra trước khi duyệt.
  * 🟢 **Nút Duyệt (Approve):** Chuyển video sang thư mục `output/approved/` (sẵn sàng mang đi đăng).
  * 🔴 **Nút Từ chối (Reject):** Chuyển video sang thư mục `output/rejected/` kèm lý do.
  * ⚡ **Nút "Tạo video mới":** Bấm nút trên Header để hệ thống tự crawl tin và render video mới ngay lập tức mà không cần dùng terminal!

---

### 3. Chạy Pipeline Bằng Dòng Lệnh (CLI)

Nếu muốn chạy trực tiếp bằng terminal:

```bash
# 1. Chạy mặc định (Tự chọn bài mới, Giọng Nam, render video vào pending_review/)
python main.py

# 2. Tùy chọn giọng đọc Nữ
python main.py --voice nu

# 3. Chế độ Dry-Run (Chỉ sinh script xem trước, không render video, không tốn tài nguyên)
python main.py --dry-run

# 4. Bắt buộc cào lại RSS tin tức mới nhất
python main.py --force-crawl

# 5. Chỉ định bài báo cụ thể theo ID
python main.py --candidate-id <id>

# 6. Tùy chọn nhạc nền
python main.py --music assets/music/track_daily_beetle.mp3
```

### 4. Tự Động Hóa Hàng Ngày (Windows Task Scheduler — Milestone 7)

Cài đặt để mỗi sáng (ví dụ 07:00 AM) máy tính tự động cào tin mới, viết kịch bản, và render video sẵn vào `output/pending_review/`:

```bash
# 1. Đăng ký lịch chạy tự động lúc 07:00 sáng mỗi ngày
python scheduler.py setup --time 07:00

# Hoặc click đúp chuột vào file: setup_scheduler.bat

# 2. Xem trạng thái lịch chạy Windows Task Scheduler
python scheduler.py status

# 3. Chạy thử nghiệm ngay lập tức (Test Run)
python scheduler.py run-now

# 4. Hủy bỏ lịch chạy tự động
python scheduler.py remove
# Hoặc click đúp chuột vào file: remove_scheduler.bat
```

* 📝 Nhật ký mỗi phiên chạy tự động được lưu trữ chi tiết tại: `logs/daily_runner.log`.

---

### 5. Chạy Kiểm Thử Tự Động (Unit Tests)

Dự án tích hợp bộ test tự động đầy đủ **28 test cases**:

```bash
python -m unittest discover tests
```

---

## 📂 Cấu Trúc Thư Mục

```text
video-bot/
├── assets/
│   ├── fonts/NotoSans-Bold.ttf      # Font dự phòng
│   └── music/                       # Kho nhạc nền studio
│       ├── track_carefree_acoustic.mp3
│       └── track_daily_beetle.mp3   # Nhạc nền mặc định
├── data/
│   ├── candidates.json              # Kho tin tức giáo dục đã crawl sạch
│   ├── current_script.json          # Kịch bản AI mới nhất
│   └── processed.json               # Lưu vết ID các bài đã xử lý (chống trùng)
├── logs/
│   └── daily_runner.log             # Nhật ký chạy tự động hàng ngày (M7)
├── output/
│   ├── pending_review/              # Video vừa tạo, chờ duyệt trên Web
│   ├── approved/                    # Video đã duyệt, sẵn sàng đăng TikTok/Shorts
│   └── rejected/                    # Video đã hủy
├── tests/
│   ├── test_news.py                 # 4 tests cho Crawler & Schema
│   ├── test_script.py               # 7 tests cho Gemini Script & Fact-check
│   ├── test_pipeline.py             # 6 tests cho Orchestrator, Lock, Validation
│   ├── test_review.py               # 5 tests cho Review Studio & State Transitions
│   └── test_scheduler.py            # 6 tests cho Daily Automation & Task Scheduler
├── web/                             # Giao diện Web Review Studio
│   ├── index.html                   # HTML layout 3 cột tối ưu
│   ├── style.css                    # Dark Mode CSS gọn gàng, vừa vặn màn hình
│   └── app.js                       # Logic tương tác, video player, toast
├── fetch_news.py                    # Module cào tin tức RSS (M3)
├── generate_script.py               # Module sinh kịch bản AI Gemini (M4)
├── quick_test.py                    # Engine TTS, Subtitle Highlight & Render
├── main.py                          # Nhạc trưởng Full Pipeline Orchestrator (M5)
├── review_server.py                 # Web Server Localhost Review Studio (M6)
├── scheduler.py                     # Quản lý Windows Task Scheduler CLI (M7)
├── run_daily.bat                    # Script chạy ngầm hàng ngày (Batch)
├── run_daily.ps1                    # Script chạy ngầm hàng ngày (PowerShell)
├── setup_scheduler.bat              # File 1-click cài đặt lịch chạy
├── remove_scheduler.bat             # File 1-click hủy lịch chạy
└── README.md                        # Tài liệu hướng dẫn sử dụng
```

---

## 📜 Giấy Phép & Bản Quyền

Dự án được xây dựng phục vụ mục đích học tập và tự động hóa sản xuất nội dung giáo dục.
