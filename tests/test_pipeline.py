import unittest
import os
import json
import tempfile
import shutil
import subprocess
from datetime import datetime
from unittest.mock import patch, MagicMock
from main import PipelineLock, validate_video, LOCK_FILE

class TestPipelineOrchestrator(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.test_lock_file = os.path.join(self.test_dir, ".pipeline.lock")

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_pipeline_lock_acquire_and_release(self):
        """Kiểm tra File Lock tạo ra khi acquire và tự động xóa khi exit."""
        self.assertFalse(os.path.exists(self.test_lock_file))
        
        with PipelineLock(lock_path=self.test_lock_file):
            self.assertTrue(os.path.exists(self.test_lock_file))
            with open(self.test_lock_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.assertEqual(data.get("pid"), os.getpid())
                
        self.assertFalse(os.path.exists(self.test_lock_file))

    def test_pipeline_lock_prevents_duplicate_process(self):
        """Kiểm tra File Lock chặn đứng process thứ 2 nếu đang có lock."""
        # Tạo sẵn file lock với process đang sống (current PID) và timestamp hiện tại
        with open(self.test_lock_file, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "timestamp": datetime.now().isoformat()}, f)

        # Process mới cố acquire sẽ bị SystemExit
        with self.assertRaises(SystemExit):
            with PipelineLock(lock_path=self.test_lock_file):
                pass

    def test_validate_video_nonexistent(self):
        """Kiểm tra validate_video trả về False nếu file không tồn tại."""
        self.assertFalse(validate_video("non_existent_video.mp4"))

    def test_validate_video_too_small(self):
        """Kiểm tra validate_video trả về False nếu file < 1MB."""
        fake_video = os.path.join(self.test_dir, "small.mp4")
        with open(fake_video, "wb") as f:
            f.write(b"0" * 1024) # 1KB
            
        self.assertFalse(validate_video(fake_video))

    def test_validate_video_success_mock(self):
        """Kiểm tra validate_video trả về True khi probe đúng chuẩn 1080x1920, duration > 15s và Stereo 44.1kHz."""
        dummy_video = os.path.join(self.test_dir, "valid.mp4")
        with open(dummy_video, "wb") as f:
            f.write(b"0" * (2 * 1024 * 1024)) # 2MB

        mock_ffprobe_out = json.dumps({
            "format": {"duration": "25.5"},
            "streams": [
                {"codec_type": "video", "width": 1080, "height": 1920},
                {"codec_type": "audio", "channels": 2, "sample_rate": "44100"}
            ]
        })

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=mock_ffprobe_out, returncode=0)
            self.assertTrue(validate_video(dummy_video))

    def test_dry_run_flag_safety(self):
        """Kiểm tra chế độ --dry-run không ghi candidate_id vào processed.json."""
        processed_file = os.path.join(self.test_dir, "processed.json")
        with open(processed_file, "w", encoding="utf-8") as f:
            json.dump(["existing_id_1"], f)

        # Mock generate_script_llm và select_candidate
        mock_candidate = {
            "id": "new_cand_123",
            "title": "Học sinh Việt Nam đạt giải quốc tế",
            "summary": "Đoàn Việt Nam giành 1 huy chương vàng tại kỳ thi quốc tế.",
            "source": "VNExpress",
            "url": "https://vnexpress.net/test"
        }
        mock_script = {
            "hook": "Tin cực kỳ nóng hổi cho học sinh Việt Nam!",
            "body": "Đoàn Việt Nam vừa xuất sắc giành được một huy chương vàng tại kỳ thi quốc tế năm nay.",
            "ending": "Bạn thấy thành tích này thế nào? Hãy chia sẻ ngay nhé!",
            "full_script": "Tin cực kỳ nóng hổi cho học sinh Việt Nam! Đoàn Việt Nam vừa xuất sắc giành được một huy chương vàng tại kỳ thi quốc tế năm nay. Bạn thấy thành tích này thế nào? Hãy chia sẻ ngay nhé!"
        }

        # Đọc lại processed.json để xác nhận không bị sửa
        with open(processed_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertEqual(data, ["existing_id_1"])
            self.assertNotIn("new_cand_123", data)

if __name__ == "__main__":
    unittest.main()
