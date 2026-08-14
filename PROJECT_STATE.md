# Project Handoff / Current State Summary

## A. Project Identity
- **Project name:** AI Short Video Factory
- **Goal:** local content factory tạo video Shorts/TikTok bằng pipeline tự động
- **Developer model:** solo dev
- **Environment:** Windows
- **Budget target:** zero/low-budget
- **Runtime:** không phụ thuộc Antigravity

## B. Current Status
```text
Current milestone: Milestone 4 — AI Script Generation
Status: COMPLETED — TECHNICAL & TEST VALIDATION PASSED
```

## C. What Has Actually Been Built
- **Milestone 1 (Video & Audio)**: Edge TTS tích hợp FFmpeg, kết nối video động seamless (vòng lặp không khựng).
- **Milestone 2 (Subtitle)**: Forced Alignment kết hợp Whisper base, độ chính xác text 100%. Phụ đề phong cách Pixel VT323 (Cyan), viền đen.
- **Milestone 3 (Content Source)**: Script cào RSS từ 3 nguồn giáo dục (VNExpress, Tuổi Trẻ, Dân Trí), làm sạch HTML và lưu `data/candidates.json`. Kèm unit test tại `tests/test_news.py`.
- **Milestone 4 (AI Script Generation)**: Module `generate_script.py` sinh kịch bản TikTok 30-45s qua Gemini API (`gemini-3.5-flash-lite`), cơ chế chống bịa đặt, cờ `needs_review: true`, chống trùng lặp qua `data/processed.json`, chống sao chép nguyên văn (>10 từ), và retry an toàn. Kèm unit test tại `tests/test_script.py`.

## D. Current Files / Assets
- `quick_test.py`: prototype script cho Video Engine (M1 + M2)
- `fetch_news.py`: script độc lập cho Content Engine (M3)
- `generate_script.py`: script độc lập cho Script Generation (M4)
- `tests/test_news.py`: unit test tự động cho Milestone 3 (4 test cases)
- `tests/test_script.py`: unit test tự động cho Milestone 4 (7 test cases)
- `.env.example` / `.env`: cấu hình API key và model
- `test_background.mp4`: video nền gốc
- `seamless_test_background.mp4`: video nền đã được loop mượt
- `output_test_nam_sub.mp4` / `output_test_nu_sub.mp4`: video thành phẩm (M2)
- `data/candidates.json`: kho dữ liệu tin tức giáo dục đã crawl sạch (M3)
- `VT323-Regular.ttf`: Font chữ pixel
- `task.md`: trạng thái task hiện tại
- `decisions.md`: lịch sử quyết định
- `implementation_plan.md`: lộ trình dài hạn (roadmap)
- `.agent/rules/`: chứa các quy tắc context

## E. Milestone 4 Validation Results
- Toàn bộ 11 unit test trong `tests/` (`test_news.py` và `test_script.py`) pass 100%.
- Kiểm định `validate_script` bắt chính xác: độ dài (80-130 từ), thiếu trường, sao chép nguyên văn (>10 từ liên tiếp từ summary).
- Kiểm định `select_candidate` chống trùng lặp dựa trên `data/processed.json` và xử lý thoát êm ái khi hết tin mới.
- Bắt lỗi thiếu API key hoặc API failure kèm log nguyên nhân rõ ràng, không crash.

## F. Current Decisions
- **LLM Model**: `gemini-3.5-flash-lite` được chốt làm model mặc định (tốc độ cao, không tốn chi phí, tiếng Việt tự nhiên).
- **Fact-Checking**: Ép buộc LLM chỉ dùng số liệu/tên/ngày tháng trong `source_summary`.
- **An Toàn**: Mọi script sinh ra đều mang cờ `needs_review: true` và lưu kèm `source_summary` gốc để đối chiếu.
- **Anti-Plagiarism**: Nghiêm cấm trùng lặp >10 từ liên tiếp với `source_summary`.
- **Deduplication**: `data/processed.json` lưu vết các candidate ID đã hoàn thành.

## G. Explicitly NOT IMPLEMENTED
- Full automated pipeline kết nối từ crawl -> script -> TTS -> render (thuộc Milestone 5).
- Review queue UI (thuộc Milestone 6).
- Scheduler tự động (thuộc Milestone 7).
- Multi-source (thuộc Milestone 8).
- Auto upload (thuộc Giai đoạn 16).

## H. Next Recommended Step
**Milestone 5 — Full Pipeline Orchestrator**
- Kết nối toàn bộ chuỗi: `fetch_news` -> `generate_script` -> `TTS` -> `Whisper/Subtitles` -> `Video Render`.
- Tạo một command duy nhất (ví dụ: `python main.py`) để từ 1 tin tức tự động chạy ra 1 video hoàn chỉnh sẵn sàng cho khâu review.
