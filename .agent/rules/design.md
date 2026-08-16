# Design Guide — Video Ngắn Giáo Dục 24h (Kinetic Slide & Glassmorphism)

Tài liệu này là chuẩn thẩm mỹ DUY NHẤT cho mọi video sinh ra từ pipeline. Các Agent cần bám sát đúng chuẩn này khi lập trình UI/UX.

---

## 0. Nguyên tắc tối thượng

**Hướng thiết kế: Kinetic Slide / Motion Graphics Explainer.**
Video trông như 1 bộ slide thuyết trình được "thổi hồn" chuyển động — mỗi ý trong nội dung là 1 "slide" riêng, có card/khung chứa nội dung, label nổi bật, ảnh minh họa, hiệu ứng chữ nảy vào/nổi chìm.

**0.1. NGUYÊN TẮC BẮT BUỘC HÌNH ẢNH (MANDATORY $\ge 2$ VISUALS):**
Mọi video sản xuất ra BẮT BUỘC phải chứa **ít nhất 2 hình ảnh thực tế**, không được để video trống trơn chỉ có text:
1. **Ảnh 1 — Bằng chứng bài báo (Article Screenshot Snippet Card):** Chụp tiêu đề bài báo, logo nguồn tin (VNExpress, Dân Trí...) và câu trích dẫn nội dung/số liệu từ bài báo gốc $\rightarrow$ Định tuyến vào Scene Dẫn chứng (Scene 3 hoặc Evidence).
2. **Ảnh 2 — Ảnh minh họa từ bài báo hoặc ảnh mạng (Article Photo / Web Image):** Ưu tiên lấy ảnh trực tiếp từ DOM bài báo; nếu bài báo không có ảnh $\rightarrow$ tự động tìm ảnh thực thể trên Wikipedia / Wikimedia theo đúng tên trường/địa danh/nhân vật (VD: *Trường THPT Chuyên Tuyên Quang*, *Đại học Y Hà Nội*) $\rightarrow$ Định tuyến vào Scene Bối cảnh (Scene 2 hoặc Hook).

**0.2. NGUYÊN TẮC NHẬN DIỆN SỐ LIỆU NỔI BẬT (LAYOUT B):**
- **Loại trừ ngày tháng/năm:** Ngày tháng năm (`ngày 15`, `tháng 8`, `năm 2026`), lần thi (`lần 2`), khối/lớp (`lớp 12`) TUYỆT ĐỐI không bị ép phóng to thành số nổi bật vô nghĩa.
- **Bắt buộc số lượng & điểm số:** Số lượng thí sinh (`326 thí sinh`, hoặc viết bằng chữ `ba trăm hai mươi sáu thí sinh`), điểm số (`28,63 điểm`), phần trăm (`100%`), tiền tệ (`50 triệu`) BẮT BUỘC chuyển sang **Layout B** hiển thị số đếm động khổng lồ.

**0.3. NGUYÊN TẮC WEB STUDIO 0-TOKEN RE-RENDER:**
- Web Studio phải cung cấp bộ công cụ Scene Editor cho phép người dùng tùy ý sửa text, chọn Layout (HOOK/A/B/C/CTA), thay số liệu, thêm/đổi ảnh và thêm/xóa phân cảnh.
- Nút "RENDER LẠI VIDEO (0 TOKEN GEMINI)" phải thực hiện render lại video ngay lập tức bằng FFmpeg mà không gọi lại API Gemini gây tốn token.

---

## 1. Lưới bố cục & Vùng an toàn (Layout Grid & Safe Zone)

Video 1080×1920. Chia thành 5 vùng ngang cố định — MỌI slide dù bố cục khác nhau đều phải tôn trọng 5 vùng này:

```
Y = 0    ─────────────────────────────
         VÙNG CHẾT TRÊN (status bar)
Y = 100  ─────────────────────────────
         VÙNG LABEL/BADGE (category tag, tiêu đề mini)
Y = 260  ─────────────────────────────
         VÙNG NỘI DUNG CHÍNH (content card: ảnh + text + stat)
         Đây là vùng LỚN NHẤT, linh hoạt nhất — chi tiết bố cục bên
         trong vùng này thay đổi theo từng loại slide (xem mục 2)
Y = 1480 ─────────────────────────────
         VÙNG SUBTITLE (phụ đề karaoke, chạy xuyên suốt bên ngoài card)
Y = 1650 ─────────────────────────────
         VÙNG WATERMARK + PROGRESS BAR
Y = 1780 ─────────────────────────────
         VÙNG CHẾT DƯỚI (nút tương tác TikTok/IG)
Y = 1920 ─────────────────────────────
```

---

## 2. Cấu trúc theo "Slide" — chia nội dung thành từng khối trình chiếu

### SLIDE 0 — HOOK (slide mở đầu)
- **Mục tiêu:** Giữ chân người xem trong 1 giây đầu.
- **Y=260-320:** Label nhỏ, dạng chip bo tròn (ví dụ "🔴 BẢN TIN GIÁO DỤC").
- **Y=400-750:** Card chứa CÂU HOOK — chữ cực to, có background card riêng (màu tối bán trong suốt) để chữ nổi bật.
- **Subtitle:** Tắt subtitle karaoke trong slide này (chỉ giữ Hook Text).

### SLIDE 1..N — BODY (mỗi slide = 1 ý chính trong script)
Luân phiên qua 3 kiểu bố cục slide khác nhau:

**Kiểu A — Slide "Ảnh lớn + Caption"** (dùng khi có hình ảnh minh chứng)
- **Y=300-1100:** Ảnh bo góc 32px, có shadow glow nổi khối trên nền.
- **Y=1150-1400:** Caption box dạng card chứa tóm tắt ngắn gọn.

**Kiểu B — Slide "Số liệu nổi bật" (Stat Slide)**
- **Y=400-750:** SỐ LIỆU khổng lồ, dạng con số đếm động.
- **Y=780-950:** Label mô tả con số.

**Kiểu C — Slide "Text-only nhấn mạnh"** (câu nhận định, khái quát)
- **Y=600-1200:** Text chính giữa card, chia nhiều dòng ngắn, mỗi dòng rise-in tuần tự theo nhịp điệu.

**Kiểu D — Slide "Trích dẫn nổi bật" (Quote Highlight)**
- Dùng khi câu trong script là một nhận định, phát biểu từ chuyên gia, bộ ngành hoặc văn bản chính thức.
- **Dấu ngoặc kép lớn `“`** ở góc trên card, màu gradient Cam-Hồng (`#FF6B4A → #EC4899`).
- **Text trích dẫn** canh giữa trang trọng, các dòng rise-in nối tiếp nhau.
- **Chip tác giả/nguồn (Author badge)** dạng chip tối viền mảnh đặt ngay dưới chân card.

**Kiểu E — Slide "So sánh / Trước-Sau" (Comparison / Before-After)**
- Dùng khi câu chứa số liệu so sánh, thay đổi chính sách ("từ X xuống Y", "so với X...", "thay vì X nay Y").
- **2 Box đối xứng:** Vế trái (Trước/Mốc so sánh) nền tối mờ; Vế phải (Hiện nay/Kết quả) nền gradient Cam-Hồng nhấn mạnh.
- **Mũi tên vector chuyển hướng `➔`** gradient ở chính giữa nối liền 2 box.
- **Font số tự động co giãn:** Tự động điều chỉnh kích cỡ font (76px → 34px) theo độ dài chuỗi để đảm bảo luôn căn giữa và không tràn viền.

### SLIDE CUỐI — ENDING (slide kết)
- **Y=550-950:** Câu hỏi/CTA, chữ to vừa, hiệu ứng nhấp nháy nhẹ (pulse) để thu hút tương tác.

---

## 3. Hệ thống Card & Phong cách Dark Glassmorphism

MỌI thành phần tĩnh và text quan trọng đều được đặt trong **Card** mang phong cách Dark Glassmorphism:

- **Nền card:** Màu đen tối trầm bán trong suốt `rgba(15, 15, 25, 0.15)`.
- **Viền sáng:** Dày 1 - 1.5px, màu trắng bán trong suốt `rgba(255, 255, 255, 0.30)`.
- **Bo góc (Border Radius):** 24px - 32px.
- **Đổ bóng (Soft Glow):** Lan tỏa cực mềm mại — offset `(0, 16px)`, blur `40-50px`, opacity `15-20%` (không dùng bóng đổ cứng).
- **Chip/Label (Nhãn):** Bo tròn hoàn toàn (pill shape), tô màu nền Gradient 2 tông, text màu trắng.

---

## 4. Typography & Bảng màu (Color Palette)

**Typography:** Sử dụng Font **Be Vietnam Pro** (hoặc Inter) hỗ trợ tiếng Việt đầy đủ với nhiều weight để phân cấp thông tin rõ ràng. 100% Text trên màn hình sử dụng màu **Trắng Sáng (#FFFFFF)** để đảm bảo độ tương phản cao nhất.

| Cấp độ | Dùng cho | Size (khung 1080px) | Weight |
|---|---|---|---|
| Cấp 1 | Hook text | 85-100px | Black/ExtraBold |
| Cấp 2 | Số liệu nổi bật | 200-250px | Black |
| Cấp 3 | Text chính trong card | 60-70px | Bold |
| Cấp 4 | Caption ảnh, label | 45-55px | SemiBold |
| Cấp 5 | Subtitle chạy chữ | 50-60px | Bold |

**Bảng Màu Chữ & Nhấn (Accent Color):**
- **Màu nhấn chủ đạo (Accent):** Cam → Hồng `#FF6B4A → #EC4899` (dùng cho Progress bar, nền Chip, Glow của Stat).
- **Background Video:** Nền tối `#12121C` kết hợp 2-3 khối loang (blob) Gradient Cam-Hồng làm mờ nhẹ, chuyển động chậm qua hiệu ứng Ken Burns (Zoompan).

---

## 5. Hiệu ứng chuyển động (Motion & Transitions)

- **Rise-in / Sink-out:** Element trồi lên vị trí đích (+ offset Y) kèm fade-in trong 0.3s. Khi kết thúc thì chìm xuống và mờ đi (0.2s).
- **Text liên hoàn (Kinetic):** Các dòng chữ xuất hiện lần lượt cách nhau 0.15s, tạo nhịp đọc.
- **Slide Transition:** Chuyển cảnh dứt khoát — Slide cũ sink-out → màn hình trống (chỉ còn background) trong 0.1s → Slide mới rise-in. Tuyệt đối không dùng Crossfade dài hay Slide trượt ngang.
- **Thanh Progress Bar:** Chia thành N đoạn ngắt quãng tương ứng N slide, căn giữa hoàn hảo dưới đáy màn hình. Dải Gradient lấp đầy dần theo thời lượng của từng cảnh.