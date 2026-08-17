import os
import sys
import json
import unittest
import tempfile
from unittest.mock import patch

# Thêm thư mục gốc vào sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from generate_script import (
    has_consecutive_overlap,
    validate_script,
    select_candidate,
    load_processed_ids,
    save_processed_id,
    build_prompt,
    build_validation_retry_instruction,
    generate_script_with_validation,
    parse_llm_json_text,
    normalize_post_meta,
    normalize_hashtags,
    MIN_SCRIPT_WORDS,
    MAX_SCRIPT_WORDS,
    VALIDATE_MAX_WORDS,
    VALIDATE_MIN_WORDS,
)

class TestScriptGeneration(unittest.TestCase):

    def setUp(self):
        # Tạo summary mẫu
        self.sample_summary = (
            "Kỳ thi vào lớp 10 công lập sẽ giảm từ 3 xuống 2, chỉ gồm Toán và Văn, "
            "theo phương án Bộ Giáo dục đang lấy ý kiến."
        )
        
        # Tạo script hợp lệ (~160 từ, trong khoảng 130–240)
        self.valid_full_script = (
            "Năm nay sĩ tử lớp chín có thể bước vào kỳ thi cấp ba với ít môn hơn trước. "
            "Cơ quan quản lý giáo dục đang xin ý kiến cộng đồng về việc tuyển sinh công lập "
            "chỉ còn Toán cùng Ngữ văn thay vì ba môn như mọi năm. "
            "Nếu được chốt, lịch ôn của các bạn sẽ gọn hơn, tập trung hai môn nền. "
            "Lưu ý: đây vẫn là phương án lấy ý kiến, chưa phải quyết định cuối. "
            "Phụ huynh và học sinh nên theo dõi thông báo chính thức trước khi đổi kế hoạch ôn. "
            "Bạn thấy giữ ba môn hay chuyển hai môn hợp lý hơn với áp lực học hiện nay? "
            "Hãy cân nhắc thời gian ôn và sức khỏe trước khi chốt hướng. "
            "Bình luận góc nhìn của bạn và chia sẻ clip này cho bạn đang ôn lớp mười nhé!"
        )
        
        self.valid_script_obj = {
            "hook": "Tin cực nóng cho các bạn học sinh chuẩn bị thi vào lớp mười năm nay!",
            "body": "Bộ Giáo dục vừa chính thức đưa ra lấy ý kiến về phương án giảm số môn thi...",
            "ending": "Các bạn học sinh thấy thi hai môn hay ba môn thì hợp lý hơn? Hãy bình luận chia sẻ ngay nhé!",
            "full_script": self.valid_full_script
        }

    def test_has_consecutive_overlap(self):
        """Kiểm tra phát hiện trùng lặp chuỗi >= 10 từ"""
        text_source = "Kỳ thi vào lớp mười công lập sẽ giảm từ ba xuống hai chỉ gồm Toán và Văn theo đề xuất"
        text_copied = "Hôm nay tôi đọc được tin Kỳ thi vào lớp mười công lập sẽ giảm từ ba xuống hai chỉ gồm Toán và Văn của Bộ"
        text_paraphrased = "Năm nay kỳ thi tuyển sinh có thể chỉ còn thi hai môn thay vì ba môn như trước"

        self.assertTrue(has_consecutive_overlap(text_copied, text_source, n=10))
        self.assertFalse(has_consecutive_overlap(text_paraphrased, text_source, n=10))

    def test_validate_script_valid(self):
        """Kiểm tra kịch bản chuẩn đạt 100% điều kiện"""
        is_valid, msg = validate_script(self.valid_script_obj, self.sample_summary)
        self.assertTrue(is_valid, f"Kịch bản hợp lệ bị từ chối: {msg}")
        self.assertEqual(msg, "OK")

    def test_validate_script_too_short(self):
        """Kiểm tra kịch bản quá ngắn bị bắt lỗi"""
        short_obj = {
            "hook": "Chào các bạn!",
            "body": "Bộ Giáo dục giảm môn thi vào lớp mười.",
            "ending": "Bình luận nhé!",
            "full_script": "Chào các bạn! Bộ Giáo dục giảm môn thi vào lớp mười. Bình luận nhé!"
        }
        is_valid, msg = validate_script(short_obj, self.sample_summary)
        self.assertFalse(is_valid)
        self.assertIn("quá ngắn", msg)

    def test_validate_script_too_long(self):
        """Kiểm tra kịch bản vượt trần từ bị bắt lỗi"""
        long_words = ["từ"] * (VALIDATE_MAX_WORDS + 20)
        long_obj = {
            "hook": "Hook",
            "body": "Body",
            "ending": "Ending",
            "full_script": " ".join(long_words)
        }
        is_valid, msg = validate_script(long_obj, self.sample_summary)
        self.assertFalse(is_valid)
        self.assertIn("quá dài", msg)

    def test_validate_script_missing_fields(self):
        """Kiểm tra bắt lỗi khi thiếu trường bắt buộc"""
        invalid_obj = {
            "hook": "",
            "body": "Nội dung...",
            "ending": "Ending...",
            "full_script": self.valid_full_script
        }
        is_valid, msg = validate_script(invalid_obj, self.sample_summary)
        self.assertFalse(is_valid)
        self.assertIn("hook", msg)

    def test_validate_script_verbatim_copy(self):
        """Kiểm tra bắt lỗi khi sao chép >10 từ liên tiếp từ summary"""
        copied_script = (
            "Xin chào tất cả mọi người nhé. "
            "Kỳ thi vào lớp 10 công lập sẽ giảm từ 3 xuống 2, chỉ gồm Toán và Văn, theo phương án Bộ Giáo dục đang lấy ý kiến. "
            "Đây là một thông tin cực kỳ quan trọng đối với các em học sinh đang chuẩn bị ôn thi chuyển cấp. "
            "Mọi người hãy chú ý theo dõi và chuẩn bị tâm lý ôn tập thật tốt nhé, chúc các em đạt kết quả cao! "
            "Phụ huynh cũng nên đọc kỹ thông tin để đồng hành cùng con trong giai đoạn nước rút. "
            "Các thầy cô có thể điều chỉnh giáo án ôn tập cho phù hợp với số môn nếu phương án được thông qua. "
            "Hãy chia sẻ bài này để nhiều bạn cùng nắm thông tin và bình luận ý kiến của mình phía dưới."
        )
        copied_obj = {
            "hook": "Xin chào tất cả mọi người nhé.",
            "body": "Kỳ thi vào lớp 10 công lập sẽ giảm...",
            "ending": "Chúc các em đạt kết quả cao!",
            "full_script": copied_script
        }
        is_valid, msg = validate_script(copied_obj, self.sample_summary)
        self.assertFalse(is_valid)
        self.assertIn("sao chép nguyên văn", msg)

    def test_select_candidate_and_deduplication(self):
        """Kiểm tra logic chọn candidate, chống trùng lặp và xử lý khi hết bài"""
        with tempfile.TemporaryDirectory() as temp_dir:
            cand_file = os.path.join(temp_dir, "candidates.json")
            proc_file = os.path.join(temp_dir, "processed.json")

            dummy_candidates = [
                {"id": "item1", "title": "Tin tức 1", "summary": "Tóm tắt 1"},
                {"id": "item2", "title": "Tin tức 2", "summary": "Tóm tắt 2"}
            ]

            with open(cand_file, "w", encoding="utf-8") as f:
                json.dump(dummy_candidates, f)

            # Lần 1: Chưa xử lý gì -> Chọn item1
            selected = select_candidate(cand_file, proc_file)
            self.assertIsNotNone(selected)
            self.assertEqual(selected["id"], "item1")

            # Đánh dấu item1 đã xử lý
            save_processed_id(proc_file, "item1")
            self.assertIn("item1", load_processed_ids(proc_file))

            # Lần 2: Đã xử lý item1 -> Chọn item2
            selected2 = select_candidate(cand_file, proc_file)
            self.assertIsNotNone(selected2)
            self.assertEqual(selected2["id"], "item2")

            # Đánh dấu item2 đã xử lý
            save_processed_id(proc_file, "item2")

            # Lần 3: Đã xử lý cả 2 -> Trả về None không crash
            selected3 = select_candidate(cand_file, proc_file)
            self.assertIsNone(selected3)

    def test_build_prompt_asks_longer_richer_script(self):
        """Prompt Gemini yêu cầu kịch bản dài hơn, 5–7 cảnh, asset_query kiểu Wikipedia."""
        prompt = build_prompt({
            "title": "Olympic Tin học quốc tế",
            "source": "VNExpress",
            "summary": "Đội tuyển Việt Nam vào top 8.",
        })
        self.assertIn(str(MIN_SCRIPT_WORDS), prompt)
        self.assertIn(str(MAX_SCRIPT_WORDS), prompt)
        self.assertIn("5–7", prompt)
        self.assertIn("Wikipedia", prompt)
        self.assertIn("card_text", prompt)
        self.assertIn("post_caption", prompt)
        self.assertIn("hashtags", prompt)
        self.assertNotIn("80 đến 130", prompt)

    def test_parse_llm_json_text_strips_markdown(self):
        payload = parse_llm_json_text('```json\n{"hook": "a", "body": "b"}\n```')
        self.assertEqual(payload["hook"], "a")
        self.assertEqual(payload["body"], "b")

    def test_build_validation_retry_instruction_too_short(self):
        short_obj = {"full_script": " ".join(["từ"] * 113)}
        msg = f"Kịch bản quá ngắn (113 từ < {VALIDATE_MIN_WORDS} từ yêu cầu)"
        hint = build_validation_retry_instruction(msg, short_obj)
        self.assertIn(str(MIN_SCRIPT_WORDS), hint)
        self.assertIn("113", hint)

    def test_generate_script_with_validation_retries_on_short_script(self):
        candidate = {"summary": self.sample_summary}
        short_obj = {
            "hook": "Hook",
            "body": "Body",
            "ending": "Ending",
            "full_script": self.valid_full_script[:200],
        }
        with patch("generate_script.generate_script_llm") as mock_llm:
            mock_llm.side_effect = [short_obj, self.valid_script_obj]
            result = generate_script_with_validation(
                candidate, "test-model", "fake-key", validation_max_retries=2
            )
        self.assertEqual(result, self.valid_script_obj)
        self.assertEqual(mock_llm.call_count, 2)
        second_call = mock_llm.call_args_list[1]
        self.assertIn("extra_instruction", second_call.kwargs)
        self.assertIn(str(MIN_SCRIPT_WORDS), second_call.kwargs["extra_instruction"])

    def test_generate_script_with_validation_raises_after_retries(self):
        candidate = {"summary": self.sample_summary}
        short_obj = {
            "hook": "Hook",
            "body": "Body",
            "ending": "Ending",
            "full_script": "Chào các bạn! Bộ Giáo dục giảm môn thi vào lớp mười. Bình luận nhé!",
        }
        with patch("generate_script.generate_script_llm", return_value=short_obj):
            with self.assertRaises(ValueError) as ctx:
                generate_script_with_validation(
                    candidate, "test-model", "fake-key", validation_max_retries=1
                )
        self.assertIn("quá ngắn", str(ctx.exception))

    def test_normalize_post_meta_fills_caption_and_required_tags(self):
        data = {
            "hook": "Hơn 3000 cán bộ trường học TP.HCM vào đợt sắp xếp.",
            "source_name": "VNExpress",
        }
        out = normalize_post_meta(data, {"source": "VNExpress"})
        self.assertTrue(out["post_caption"])
        self.assertIn("3000", out["post_caption"])
        tags = [t.lower() for t in out["hashtags"]]
        self.assertIn("#bantingiaoduc", tags)
        self.assertIn("#giaoduc", tags)
        extra = normalize_hashtags(["giaoduc", "#bantingiaoduc", "tuyensinh"])
        self.assertTrue(all(t.startswith("#") for t in extra))

if __name__ == "__main__":
    unittest.main()
