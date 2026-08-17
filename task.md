# Tasks Status

- [x] Phase C.3: Tích hợp Kinetic Slide + Glassmorphism vào visual_composer.py chính thức
  - [x] Phần A: Sửa lỗi & Đồng bộ style (Dark Glassmorphism, font Be Vietnam Pro, Text-only header, SequenceMatcher karaoke \k)
  - [x] Phần B: 5 điểm nâng cấp độ hấp dẫn (Split view Layout A, Ken Burns zoompan, Decorative accents, Pacing variety Layout B, Glow Peak Moment)
  - [x] Visual Overhaul & Polishing: Tối ưu nền tương phản (8, 5, 18), thanh fill liền mạch y=1860, typography gradient
  - [x] Section 0 Rules & Web Studio Interactive Re-Renderer:
    - [x] Nguyên tắc bắt buộc >= 2 ảnh (1 Screenshot Snippet + 1 Ảnh bài báo/mạng liên quan)
    - [x] Smart Date vs Metric filter & Vietnamese number-words to Layout B
    - [x] Interactive Scene Editor & 0-Token Re-Render (Hỗ trợ custom URL/path, Layout switcher, stat editor)
    - [x] Custom Image Preservation & Stat Isolation (Ngăn ghi đè ảnh tùy chỉnh, ưu tiên user_custom, fallback trích xuất ảnh từ URL bài viết)
- [x] Phase C.4: Đa dạng hóa Layout + Kiểm soát sâu việc gán ảnh theo từng slide
  - [x] Layout D — Trích dẫn nổi bật (Quote Highlight): Dấu ngoặc kép lớn Cam-Hồng, text canh giữa trang trọng, author chip
  - [x] Layout E — So sánh / Trước-Sau (Comparison / Before-After): 2 box đối xứng kết nối bằng mũi tên vector Cam-Hồng, font số tự động co giãn
  - [x] Auto-detection & routing: Tự động nhận diện trích dẫn ("cho biết", "nhận định", ngoặc kép) $\rightarrow$ D, so sánh ("so với", "từ...xuống") $\rightarrow$ E
  - [x] Web Studio Image Controls: Toggle bật/tắt ảnh từng slide (`enable_image`), căn giữa text khi không có ảnh
  - [x] Web Studio Candidate Ranking Gallery: Hiển thị Top 3-5 ứng viên hình ảnh kèm badge điểm % và loại nguồn, click 1-chạm để gán vào video
  - [x] Dropdown chọn tầng nguồn ưu tiên (Auto, Bài báo, Screenshot, Wikipedia, Kho nội bộ)
  - [x] **Critical Fix:** Sửa lỗi import tên hàm `get_ranked_candidates_for_scene`, lỗi thiếu `cat_text` và sửa lỗi Web UI lấy nhầm URL khi chọn ảnh dạng snippet HTML.
- [x] Phase C.5 (code): Tối ưu render — easing cubic, Ken Burns scale+crop, card wrap, routing D/E, filter graph, `check_design_compliance.py`
- [x] Phase C.5 (design.md): Duyệt Hook max_h=420 / Layout A max_h=640 / Layout B Y=360-780 & label 800-950
- [x] Phase C.6: Prompt Gemini dài hơn (140–220 từ, 5–7 cảnh) + ảnh Wikipedia có chấm điểm + Chat.send_message (tắt AFC)
- [x] Phạm vi kênh: chỉ tin giáo dục — **không** làm Milestone 8 (GitHub / chuyện lạ)
- [x] Branding kênh @bantingiaoduc.ai: header/footer, tem ngày báo, RSS giáo dục mở rộng, tắt Ken Burns ảnh
- [x] Lịch 10:00 / 15:00 / 20:00: venv python.exe, XML pin/wake/bù lịch, WorkingDirectory; tự duyệt + đăng tay
- [x] Phase C.8: Gemini Layout Director (layout + card text, không đổi lời nói)
  - [x] `layout_director.py` + tích hợp `main.py` bước 3b (`--skip-layout-director`)
  - [x] `generate_script_with_validation()` retry khi kịch bản quá ngắn/dài
  - [x] `AssetUsageTracker`: cùng ảnh tối đa 2 lần / video
  - [x] `enforce_image_policy()` + validate ≥2 scene enable_image
  - [x] `compare_layout_modes.py` (dev so sánh Code vs Gemini)
  - [x] Tests: `test_layout_director.py`, `test_asset_usage_tracker_max_reuse`
- [x] Caption đăng TikTok (Gemini `post_caption` + `hashtags`) hiện trên Web Studio, nút Copy
- [x] Layout F (Timeline / các bước) + Layout G (Danh sách pill)
- [x] Layout H (Xếp hạng/podium) + I (Lưu ý) + J (Địa danh)
- [x] Layout A: `fit_image_contain` — thu nhỏ giữ tỷ lệ, không crop fill khung
- [x] Milestone 9 Analytics CSV — **SKIPPED** (user không điền tay; TikTok API chưa cho kéo số tự động)
- [x] TikTok Draft API / Developer app — **SKIPPED** (user dừng, form review quá nặng)
- [x] Xóa `docs/terms.html` + `docs/privacy.html` (chỉ phục vụ form TikTok Developers đã bỏ)

## Vận hành (không mở milestone code mới)

- [ ] Mỗi ngày: 3 clip vào `pending_review` (10:00 / 15:00 / 20:00)
- [ ] Web Studio: fact-check, sửa scene nếu cần, re-render 0 token, Approve
- [ ] Đăng tay TikTok: kéo `video.mp4` + dán caption/hashtag
- [ ] Chỉ mở lại code khi clip thật lỗi (ảnh, chữ, giọng, RSS, lịch)
