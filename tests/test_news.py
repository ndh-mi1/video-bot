import os
import sys
import json
import re
import unittest

# Thêm thư mục gốc vào sys.path để import fetch_news
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fetch_news import clean_html, generate_id, RSS_SOURCES, OUTPUT_FILE

class TestNewsCrawler(unittest.TestCase):

    def test_clean_html(self):
        """Kiểm tra hàm clean_html loại bỏ triệt để các thẻ HTML rác"""
        sample_html = '<p>Chào mừng bạn! <a href="https://example.com">Xem thêm</a><img src="pic.jpg" /></p>'
        cleaned = clean_html(sample_html)
        self.assertNotIn("<p>", cleaned)
        self.assertNotIn("</a>", cleaned)
        self.assertNotIn("<img", cleaned)
        self.assertIn("Chào mừng bạn!", cleaned)
        self.assertIn("Xem thêm", cleaned)

    def test_generate_id(self):
        """Kiểm tra hàm tạo MD5 ID duy nhất từ URL"""
        url1 = "https://vnexpress.net/bai-viet-1"
        url2 = "https://vnexpress.net/bai-viet-2"
        id1 = generate_id(url1)
        id2 = generate_id(url2)
        
        self.assertEqual(len(id1), 32)
        self.assertNotEqual(id1, id2)
        self.assertEqual(id1, generate_id(url1))

    def test_candidates_file_exists(self):
        """Kiểm tra file data/candidates.json có tồn tại và đọc được JSON không"""
        self.assertTrue(os.path.exists(OUTPUT_FILE), f"File {OUTPUT_FILE} không tồn tại!")
        
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0, "Danh sách candidates rỗng!")

    def test_candidates_schema_and_cleanliness(self):
        """Kiểm tra cấu trúc và độ sạch của từng bài viết trong candidates.json"""
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            candidates = json.load(f)
            
        required_fields = ["id", "title", "summary", "url", "source", "published_at"]
        seen_ids = set()
        
        for item in candidates:
            for field in required_fields:
                self.assertIn(field, item, f"Thiếu trường '{field}' trong bài viết: {item.get('title')}")
                self.assertTrue(item[field], f"Trường '{field}' rỗng trong bài viết: {item.get('title')}")
                
            # Đảm bảo summary không chứa các thẻ HTML phổ biến
            self.assertFalse(bool(re.search(r"<[^>]+>", item["summary"])), f"Phát hiện thẻ HTML trong summary: {item['summary']}")
            
            # Đảm bảo ID đúng format MD5 của URL
            self.assertEqual(item["id"], generate_id(item["url"]))
            
            seen_ids.add(item["id"])

        print(f"\n[PASSED] Đã kiểm tra {len(candidates)} bài viết. Tất cả đều đạt chuẩn schema và 100% sạch thẻ HTML.")

    def test_rss_sources_education_expanded(self):
        """Nhiều RSS giáo dục; không lẫn nguồn ngoài giáo dục."""
        names = [s["name"] for s in RSS_SOURCES]
        self.assertGreaterEqual(len(RSS_SOURCES), 6)
        self.assertIn("VNExpress", names)
        self.assertIn("Thanh Niên", names)
        self.assertIn("Vietnamnet", names)
        joined = " ".join(u["url"].lower() for u in RSS_SOURCES)
        self.assertNotIn("github", joined)
        self.assertTrue(any("giao-duc" in u["url"].lower() or "giaoduc" in u["url"].lower() for u in RSS_SOURCES))

if __name__ == "__main__":
    unittest.main()
