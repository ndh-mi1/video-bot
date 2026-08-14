import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from asset_extractor import (
    extract_candidates_from_html,
    is_valid_image_url
)

class TestAssetExtractor(unittest.TestCase):

    def setUp(self):
        self.mock_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Cặp sinh đôi đỗ Y Hà Nội</title>
            <meta property="og:image" content="https://vnecdn.net/hero_cover.jpg">
            <meta name="twitter:image" content="https://vnecdn.net/twitter_thumb.jpg">
        </head>
        <body>
            <header>
                <img src="https://vnecdn.net/logo_default.png" alt="VNExpress Logo">
                <img src="https://vnecdn.net/pixel.gif" alt="tracking">
            </header>
            <article class="fck_detail">
                <h1>Bí quyết đạt gần 29 điểm của cặp sinh đôi</h1>
                <p>Hai anh em Bảo Minh và Anh Minh vừa đỗ ngành Răng Hàm Mặt.</p>
                <figure>
                    <img data-src="https://vnecdn.net/photo_brothers.jpg" alt="Hai anh em Bảo Minh và Anh Minh">
                    <figcaption>Cặp sinh đôi Bảo Minh và Anh Minh tại cổng trường Đại học Y Hà Nội.</figcaption>
                </figure>
                <p>Khuôn viên trường Đại học Y Hà Nội rất khang trang.</p>
                <figure>
                    <img src="https://vnecdn.net/campus_y_hanoi.jpg" alt="Toàn cảnh Đại học Y Hà Nội">
                    <figcaption>Khuôn viên đào tạo Y khoa Đại học Y Hà Nội.</figcaption>
                </figure>
                <p>
                    <img src="https://vnecdn.net/score_table.png" alt="Bảng điểm xét tuyển khối B00">
                </p>
            </article>
        </body>
        </html>
        """

    def test_is_valid_image_url(self):
        """Kiểm tra bộ lọc loại bỏ ảnh rác, favicon, tracking pixel."""
        self.assertTrue(is_valid_image_url("https://vnecdn.net/photo_brothers.jpg"))
        self.assertTrue(is_valid_image_url("https://vnecdn.net/campus.png"))
        self.assertFalse(is_valid_image_url("https://vnecdn.net/pixel.gif"))
        self.assertFalse(is_valid_image_url("https://vnecdn.net/logo_default.png"))
        self.assertFalse(is_valid_image_url("https://vnecdn.net/favicon.ico"))
        self.assertFalse(is_valid_image_url(""))

    def test_extract_candidates_from_html(self):
        """Kiểm tra trích xuất đầy đủ các loại ứng viên ảnh kèm caption và alt."""
        candidates = extract_candidates_from_html(
            self.mock_html,
            source_url="https://vnexpress.net/sinh-doi-do-y-hanoi.html",
            source_name="VNExpress"
        )

        self.assertGreaterEqual(len(candidates), 4)

        # 1. Kiểm tra og:image
        og_cand = next(c for c in candidates if c["type"] == "og_image")
        self.assertEqual(og_cand["asset_url"], "https://vnecdn.net/hero_cover.jpg")

        # 2. Kiểm tra figure photo_brothers.jpg
        brother_cand = next(c for c in candidates if "photo_brothers.jpg" in c["asset_url"])
        self.assertEqual(brother_cand["alt"], "Hai anh em Bảo Minh và Anh Minh")
        self.assertIn("cổng trường Đại học Y Hà Nội", brother_cand["caption"])
        self.assertIn("Bảo Minh", brother_cand["extracted_text"])
        self.assertEqual(brother_cand["position_in_article"], 1)

        # 3. Kiểm tra figure campus_y_hanoi.jpg
        campus_cand = next(c for c in candidates if "campus_y_hanoi.jpg" in c["asset_url"])
        self.assertIn("Đại học Y Hà Nội", campus_cand["caption"])
        self.assertEqual(campus_cand["position_in_article"], 2)

        # 4. Kiểm tra ảnh rác (logo_default, pixel.gif) không nằm trong danh sách
        urls = [c["asset_url"] for c in candidates]
        self.assertNotIn("https://vnecdn.net/logo_default.png", urls)
        self.assertNotIn("https://vnecdn.net/pixel.gif", urls)

if __name__ == "__main__":
    unittest.main()
