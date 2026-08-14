import os
import sys
import json
import unittest
import tempfile

# Thêm thư mục gốc vào sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from generate_script import (
    has_consecutive_overlap,
    validate_script,
    select_candidate,
    load_processed_ids,
    save_processed_id
)

class TestScriptGeneration(unittest.TestCase):

    def setUp(self):
        # Tạo summary mẫu
        self.sample_summary = (
            "Kỳ thi vào lớp 10 công lập sẽ giảm từ 3 xuống 2, chỉ gồm Toán và Văn, "
            "theo phương án Bộ Giáo dục đang lấy ý kiến."
        )
        
        # Tạo script hợp lệ (khoảng 95 từ)
        self.valid_full_script = (
            "Tin cực nóng cho các bạn học sinh chuẩn bị thi vào lớp mười năm nay! "
            "Bộ Giáo dục vừa chính thức đưa ra lấy ý kiến về phương án giảm số môn thi "
            "tuyển sinh vào lớp mười công lập từ ba môn xuống chỉ còn đúng hai môn là môn Toán "
            "và môn Ngữ văn. Nếu phương án này được thông qua thì các bạn sẽ giảm bớt được rất nhiều "
            "áp lực ôn thi trong năm học tới. Tuy nhiên hiện tại đây mới chỉ là đề xuất đang được khảo sát. "
            "Các bạn học sinh thấy thi hai môn hay ba môn thì hợp lý hơn? Hãy bình luận chia sẻ ngay nhé!"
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
        """Kiểm tra kịch bản < 80 từ bị bắt lỗi"""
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
        """Kiểm tra kịch bản > 140 từ bị bắt lỗi"""
        long_words = ["từ"] * 160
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
            "Mọi người hãy chú ý theo dõi và chuẩn bị tâm lý ôn tập thật tốt nhé, chúc các em đạt kết quả cao!"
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

if __name__ == "__main__":
    unittest.main()
