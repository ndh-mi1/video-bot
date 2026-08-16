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
- [ ] Milestone 8: Multi-Source Expansion (GitHub Trending & Weird Facts)
