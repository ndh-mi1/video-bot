import os
import sys
import tempfile
import shutil
import unittest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from screenshot_engine import (
    generate_editorial_snippet_card,
    capture_article_snippet,
    extract_search_phrases,
    clip_from_box,
    is_usable_screenshot,
)


class TestScreenshotEngine(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_generate_editorial_snippet_card(self):
        out_file = os.path.join(self.test_dir, "test_card.png").replace("\\", "/")
        result = generate_editorial_snippet_card(
            source_name="VNExpress",
            headline="Hai anh em sinh đôi cùng đạt gần 29 điểm vào Y Hà Nội",
            quote_text="Cả hai bạn cùng đạt 28,63 điểm, thừa điểm đỗ vào ngành Răng Hàm Mặt.",
            output_path=out_file,
            width=800,
            height=480,
        )
        self.assertTrue(os.path.exists(result))
        self.assertEqual(result, out_file)
        with Image.open(result) as img:
            self.assertEqual(img.size, (800, 480))
            rgb = img.convert("RGB")
            px = rgb.load()
            sampled = 0
            whiteish = 0
            for y in range(0, rgb.height, 8):
                for x in range(0, rgb.width, 8):
                    r, g, b = px[x, y]
                    sampled += 1
                    if r > 240 and g > 240 and b > 240:
                        whiteish += 1
            self.assertGreater(sampled, 0)
            self.assertLess(whiteish / sampled, 0.08)

    def test_capture_article_snippet_caching(self):
        res1 = capture_article_snippet(
            source_url="https://vnexpress.net/test",
            source_name="VNExpress",
            headline="Tiêu đề mẫu",
            quote_text="Đoạn trích dẫn mẫu",
        )
        self.assertTrue(os.path.exists(res1))
        res2 = capture_article_snippet(
            source_url="https://vnexpress.net/test",
            source_name="VNExpress",
            headline="Tiêu đề mẫu",
            quote_text="Đoạn trích dẫn mẫu",
        )
        self.assertEqual(res1, res2)

    def test_extract_search_phrases_keeps_numbers(self):
        phrases = extract_search_phrases(
            "Học phí cao nhất hiện được biết tới là 815 triệu đồng mỗi năm."
        )
        self.assertTrue(any("815" in p for p in phrases))
        self.assertGreaterEqual(len(phrases), 2)

    def test_clip_from_box_stays_in_viewport(self):
        clip = clip_from_box({"x": 20, "y": 800, "width": 900, "height": 80}, 1280, 900, 1000, 560)
        self.assertEqual(clip["width"], 1000)
        self.assertEqual(clip["height"], 560)
        self.assertGreaterEqual(clip["x"], 0)
        self.assertLessEqual(clip["x"] + clip["width"], 1280)
        self.assertGreaterEqual(clip["y"], 0)
        self.assertLessEqual(clip["y"] + clip["height"], 900)

    def test_is_usable_screenshot_rejects_blank(self):
        blank = os.path.join(self.test_dir, "blank.png")
        Image.new("RGB", (400, 300), (255, 255, 255)).save(blank)
        self.assertFalse(is_usable_screenshot(blank))
        busy = os.path.join(self.test_dir, "busy.png")
        img = Image.new("RGB", (800, 500), (20, 20, 30))
        draw = ImageDraw.Draw(img)
        draw.rectangle((10, 10, 200, 80), fill=(255, 107, 74))
        draw.rectangle((50, 100, 380, 260), fill=(40, 80, 160))
        draw.text((20, 40), "VNExpress", fill=(255, 255, 255))
        for i in range(0, 400, 17):
            draw.line([(i, 0), (i // 2, 300)], fill=(i % 200, 90, 140))
        img.save(busy)
        self.assertTrue(is_usable_screenshot(busy))


if __name__ == "__main__":
    unittest.main()
