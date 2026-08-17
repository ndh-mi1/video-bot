import unittest
import os
import json
import tempfile
import shutil
from unittest.mock import patch
from review_server import ReviewManager, extract_pipeline_error

class TestReviewManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.pending_dir = os.path.join(self.test_dir, "pending_review")
        self.approved_dir = os.path.join(self.test_dir, "approved")
        self.rejected_dir = os.path.join(self.test_dir, "rejected")

        for d in [self.pending_dir, self.approved_dir, self.rejected_dir]:
            os.makedirs(d, exist_ok=True)

        # Patch paths trong ReviewManager
        self.patcher_pending = patch("review_server.PENDING_DIR", self.pending_dir)
        self.patcher_approved = patch("review_server.APPROVED_DIR", self.approved_dir)
        self.patcher_rejected = patch("review_server.REJECTED_DIR", self.rejected_dir)

        self.patcher_pending.start()
        self.patcher_approved.start()
        self.patcher_rejected.start()

        # Tạo 1 video mẫu trong pending_review
        self.sample_id = "20260814_230000_abcdef123456"
        self.sample_folder = os.path.join(self.pending_dir, self.sample_id)
        os.makedirs(self.sample_folder, exist_ok=True)

        self.sample_script = {
            "candidate_id": "abcdef123456",
            "source_title": "Thí sinh đạt điểm tuyệt đối",
            "source_name": "VNExpress",
            "source_url": "https://vnexpress.net/test",
            "source_summary": "Tóm tắt bài báo mẫu.",
            "hook": "Bí quyết học tập đỉnh cao!",
            "body": "Thí sinh này đã đạt điểm tuyệt đối môn Toán.",
            "ending": "Bạn thấy thế nào? Hãy chia sẻ nhé!",
            "word_count": 95,
            "estimated_duration_sec": 31.7,
            "needs_review": True
        }

        with open(os.path.join(self.sample_folder, "script.json"), "w", encoding="utf-8") as f:
            json.dump(self.sample_script, f)
            
        with open(os.path.join(self.sample_folder, "video.mp4"), "wb") as f:
            f.write(b"mock_video_content")

    def tearDown(self):
        self.patcher_pending.stop()
        self.patcher_approved.stop()
        self.patcher_rejected.stop()
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_get_all_items(self):
        """Kiểm tra quét thư mục và đếm chính xác số lượng item."""
        data = ReviewManager.get_all_items()
        self.assertEqual(data["counts"]["pending"], 1)
        self.assertEqual(data["counts"]["approved"], 0)
        self.assertEqual(data["counts"]["rejected"], 0)

        items = data["items"]
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["id"], self.sample_id)
        self.assertEqual(item["title"], "Thí sinh đạt điểm tuyệt đối")
        self.assertEqual(item["source"], "VNExpress")
        self.assertTrue(item["has_video"])

    def test_find_item_folder_fuzzy(self):
        """Kiểm tra tìm kiếm folder theo ID rút gọn."""
        found = ReviewManager.find_item_folder("abcdef123456", self.pending_dir)
        self.assertIsNotNone(found)
        self.assertEqual(os.path.basename(found), self.sample_id)

    def test_approve_item(self):
        """Kiểm tra phê duyệt item: chuyển sang approved/ và cập nhật script.json."""
        success, msg = ReviewManager.approve_item(self.sample_id, note="Đã kiểm tra chuẩn")
        self.assertTrue(success)

        # Kiểm tra folder đã biến mất ở pending và xuất hiện ở approved
        self.assertFalse(os.path.exists(os.path.join(self.pending_dir, self.sample_id)))
        approved_path = os.path.join(self.approved_dir, self.sample_id)
        self.assertTrue(os.path.exists(approved_path))

        # Kiểm tra metadata trong script.json
        with open(os.path.join(approved_path, "script.json"), "r", encoding="utf-8") as f:
            updated_script = json.load(f)

        self.assertEqual(updated_script.get("review_status"), "approved")
        self.assertFalse(updated_script.get("needs_review"))
        self.assertEqual(updated_script.get("reviewer_note"), "Đã kiểm tra chuẩn")
        self.assertIsNotNone(updated_script.get("reviewed_at"))

    def test_reject_item(self):
        """Kiểm tra từ chối item: chuyển sang rejected/ và cập nhật script.json."""
        success, msg = ReviewManager.reject_item(self.sample_id, reason="Nội dung chưa hot")
        self.assertTrue(success)

        # Kiểm tra folder đã biến mất ở pending và xuất hiện ở rejected
        self.assertFalse(os.path.exists(os.path.join(self.pending_dir, self.sample_id)))
        rejected_path = os.path.join(self.rejected_dir, self.sample_id)
        self.assertTrue(os.path.exists(rejected_path))

        # Kiểm tra metadata trong script.json
        with open(os.path.join(rejected_path, "script.json"), "r", encoding="utf-8") as f:
            updated_script = json.load(f)

        self.assertEqual(updated_script.get("review_status"), "rejected")
        self.assertFalse(updated_script.get("needs_review"))
        self.assertEqual(updated_script.get("rejection_reason"), "Nội dung chưa hot")
        self.assertIsNotNone(updated_script.get("reviewed_at"))

    def test_approve_nonexistent_item(self):
        """Kiểm tra duyệt item không tồn tại trả về False."""
        success, msg = ReviewManager.approve_item("non_existent_id")
        self.assertFalse(success)

    def test_extract_pipeline_error_ignores_afc_warning(self):
        stderr = (
            "Direct use of automatic function calling (AFC) in Models.generate_content is not recommended. "
            "Instead, we recommend to use AFC in Chat.send_message.\n"
        )
        stdout = "❌ Dừng job do lỗi API: quota exceeded\n"
        self.assertIn("quota exceeded", extract_pipeline_error(stdout, stderr))

if __name__ == "__main__":
    unittest.main()
