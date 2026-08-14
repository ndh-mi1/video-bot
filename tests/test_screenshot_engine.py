import unittest
import os
import sys
import tempfile
import shutil
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from screenshot_engine import (
    generate_editorial_snippet_card,
    capture_article_snippet
)

class TestScreenshotEngine(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_generate_editorial_snippet_card(self):
        """Kiểm tra sinh thẻ chụp bằng chứng bài báo hợp lệ với kích thước chuẩn."""
        out_file = os.path.join(self.test_dir, "test_card.png").replace("\\", "/")
        result = generate_editorial_snippet_card(
            source_name="VNExpress",
            headline="Hai anh em sinh đôi cùng đạt gần 29 điểm vào Y Hà Nội",
            quote_text="Cả hai bạn cùng đạt 28,63 điểm, thừa điểm đỗ vào ngành Răng Hàm Mặt.",
            output_path=out_file,
            width=800,
            height=480
        )

        self.assertTrue(os.path.exists(result))
        self.assertEqual(result, out_file)
        
        # Kiểm tra kích thước ảnh
        with Image.open(result) as img:
            self.assertEqual(img.size, (800, 480))
            self.assertEqual(img.mode, "RGBA")

    def test_capture_article_snippet_caching(self):
        """Kiểm tra cơ chế cache không tạo lại file nếu đã tồn tại."""
        res1 = capture_article_snippet(
            source_url="https://vnexpress.net/test",
            source_name="VNExpress",
            headline="Tiêu đề mẫu",
            quote_text="Đoạn trích dẫn mẫu"
        )
        self.assertTrue(os.path.exists(res1))

        # Gọi lần 2 phải trả về cùng đường dẫn
        res2 = capture_article_snippet(
            source_url="https://vnexpress.net/test",
            source_name="VNExpress",
            headline="Tiêu đề mẫu",
            quote_text="Đoạn trích dẫn mẫu"
        )
        self.assertEqual(res1, res2)

if __name__ == "__main__":
    unittest.main()
