# AI Short Video Factory

Local content factory tự động sản xuất video ngắn dọc (TikTok / YouTube Shorts / Reels) từ tin giáo dục: cào bài → viết kịch bản → đọc TTS → ghép hình + phụ đề karaoke → chờ người duyệt trên Web Studio.

Pipeline **READY**. Phạm vi: **chỉ tin giáo dục**. Không GitHub / chuyện lạ, không TikTok API, không auto-đăng.

---

## Tính năng

- **Cào tin giáo dục:** VNExpress, Tuổi Trẻ, Dân Trí, Thanh Niên, Vietnamnet, Tiền Phong, Người Lao Động, Giáo dục Việt Nam.
- **Kịch bản Gemini:** 140–220 từ (~45–60 giây nói), 5–7 cảnh; validate 130–240; retry tự động nếu quá ngắn/dài.
- **Layout Director (Gemini):** Gợi ý layout + card text sau kịch bản; code render cố định; fallback routing code nếu lỗi.
- **Hình bắt buộc ≥ 2:** 1 ảnh chụp đoạn bài báo + 1 ảnh minh họa (bài / Wikipedia / kho nội bộ).
- **Giới hạn lặp ảnh:** Cùng một ảnh tối đa **2 lần** / video.
- **Chụp bằng chứng bài báo:** Playwright (ưu tiên Chromium đóng gói, rồi Edge, rồi Chrome); nếu không chụp được thì thẻ editorial tối, không còn ô trắng.
- **Layout kinetic (Dark Glassmorphism):** HOOK, A (ảnh lớn, fit không crop), B (số đếm), C (card chữ), D (trích dẫn), E (so sánh), F (timeline), G (danh sách), H (xếp hạng), I (lưu ý), J (địa danh), CTA. Font **Be Vietnam Pro**, gradient Cam→Hồng `#FF6B4A → #EC4899`.
- **Web Studio:** `http://localhost:5000` — xem 9:16, đối chiếu bài gốc, sửa scene, đổi layout/ảnh, **render lại 0 token Gemini**.
- **Lịch hàng ngày:** Windows Task Scheduler — render **3 lần/ngày** lúc **10:00, 15:00, 20:00**. Duyệt trên Studio, đăng TikTok bằng tay.

---

## Cài đặt

Cần **Python 3.10+**, **FFmpeg** trong PATH, và (khuyến nghị) **Microsoft Edge** hoặc `playwright install chromium` để chụp bài báo thật.

```bash
git clone https://github.com/ndh-mi1/video-bot.git
cd video-bot

python -m venv .venv
.\.venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium

copy .env.example .env
# Điền GEMINI_API_KEY vào .env
```

Trên Windows, nếu Chromium Playwright chưa cài, engine vẫn thử **Edge** rồi **Chrome** có sẵn trên máy.

---

## Chạy

### Web Studio (nên dùng)

```bash
python review_server.py
```

Mở [http://localhost:5000](http://localhost:5000): xem video, duyệt / từ chối, sửa scene, tạo video mới.

### Pipeline CLI

Luôn dùng Python trong `.venv` (cần Pillow, Whisper, Playwright).

```bash
# Bài mới, giọng nam, xuất vào output/pending_review/
python main.py

python main.py --voice nu
python main.py --dry-run
python main.py --force-crawl
python main.py --candidate-id <id>

# Render lại kịch bản có sẵn, không gọi Gemini sinh kịch bản
python main.py --skip-llm

# Bỏ qua Layout Director (chỉ routing code)
python main.py --skip-layout-director

# Kịch bản JSON tùy chọn (không ghi đè data/current_script.json)
python main.py --skip-llm --script data/demo_all_layouts.json --candidate-id b1187032247c6ffced88eb68ec56d97e
```

`data/demo_all_layouts.json` là kịch bản demo đủ layout: HOOK → A → H → B → E → G → F → I → J → D → C → CTA.

```bash
python preview_all_layouts.py
```

Frame PNG nằm trong `output/layout_preview/`.

### So sánh layout (dev)

```bash
python compare_layout_modes.py --script data/current_script.json
```

Render 2 video (Code routing vs Gemini Director) vào `output/compare_layout/` — cùng TTS, khác bố cục slide.

### Lịch tự động (Milestone 7)

```bash
python scheduler.py setup
python scheduler.py setup --time 10:00,15:00,20:00
python scheduler.py status
python scheduler.py run-now
python scheduler.py remove
```

Hoặc `setup_scheduler.bat` / `remove_scheduler.bat`. Log: `logs/daily_runner.log`.

### Test

```bash
python -m unittest discover tests
```

---

## Cấu trúc

```text
video-bot/
├── assets/
│   ├── fonts/                 # BeVietnamPro Black / Bold / SemiBold
│   ├── backgrounds/gradient/  # Nền Cam→Hồng
│   └── music/                 # Nhạc nền (mặc định: track_daily_beetle)
├── data/
│   ├── candidates.json        # Tin đã crawl
│   ├── current_script.json    # Kịch bản mới nhất (local, không commit)
│   ├── demo_all_layouts.json  # Kịch bản demo đủ layout
│   ├── image_cache/           # Cache ảnh bài / snippet / Wikipedia
│   └── processed.json         # ID bài đã xử lý
├── output/
│   ├── pending_review/        # Chờ duyệt
│   ├── approved/
│   └── rejected/
├── tests/
├── web/                       # Giao diện Studio
├── main.py                    # Pipeline
├── review_server.py           # Web Studio
├── visual_composer.py         # Layout + FFmpeg
├── screenshot_engine.py       # Chụp / thẻ bằng chứng bài báo
├── asset_manager.py           # Gán ảnh theo scene
├── asset_extractor.py         # Lấy ảnh từ DOM bài
├── fetch_news.py
├── generate_script.py
├── layout_director.py         # Gemini Layout Director (Phase C.8)
├── compare_layout_modes.py    # Dev: so sánh Code vs Gemini layout
├── preview_all_layouts.py     # Dev: xuất frame PNG từng layout
├── scheduler.py
└── check_design_compliance.py
```

Video thành phẩm nằm trong `output/pending_review/<timestamp>_<id>/video.mp4`.

---

## Giấy phép

Dự án phục vụ học tập và tự động hóa nội dung giáo dục. Tôn trọng bản quyền bài báo nguồn khi đăng tải.
