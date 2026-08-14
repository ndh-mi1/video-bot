import unittest
import os
import tempfile
import json
from visual_composer import (
    VisualElement,
    VisualPlan,
    extract_stat_highlights,
    generate_visual_plan,
    build_composed_ass
)

class TestVisualComposer(unittest.TestCase):

    def setUp(self):
        self.sample_script = {
            "hook": "Bí quyết đạt 28,63 điểm vào Y Hà Nội của cặp sinh đôi!",
            "body": "Cặp sinh đôi này đã xuất sắc đạt 28,63 điểm. Có hơn 320 thí sinh cùng tham gia kỳ thi đợt này và 100% đều nỗ lực hết mình.",
            "ending": "Hãy chia sẻ video này cho bạn bè nhé!"
        }

        # Mock Whisper word segments
        self.sample_words = [
            # Hook words (0s -> 3.0s)
            {"word": "Bí", "text": "Bí", "start": 0.1, "end": 0.4},
            {"word": "quyết", "text": "quyết", "start": 0.4, "end": 0.8},
            {"word": "đạt", "text": "đạt", "start": 0.8, "end": 1.1},
            {"word": "28,63", "text": "28,63", "start": 1.1, "end": 1.8},
            {"word": "điểm", "text": "điểm", "start": 1.8, "end": 2.2},
            {"word": "vào", "text": "vào", "start": 2.2, "end": 2.5},
            {"word": "Y", "text": "Y", "start": 2.5, "end": 2.7},
            {"word": "Hà", "text": "Hà", "start": 2.7, "end": 2.9},
            {"word": "Nội!", "text": "Nội!", "start": 2.9, "end": 3.2},
            # Body words (3.5s -> 15.0s)
            {"word": "Cặp", "text": "Cặp", "start": 3.6, "end": 3.9},
            {"word": "sinh", "text": "sinh", "start": 3.9, "end": 4.2},
            {"word": "đôi", "text": "đôi", "start": 4.2, "end": 4.5},
            {"word": "này", "text": "này", "start": 4.5, "end": 4.7},
            {"word": "đạt", "text": "đạt", "start": 4.7, "end": 5.0},
            {"word": "28,63", "text": "28,63", "start": 5.0, "end": 5.8},
            {"word": "điểm.", "text": "điểm.", "start": 5.8, "end": 6.2},
            {"word": "Có", "text": "Có", "start": 6.5, "end": 6.7},
            {"word": "hơn", "text": "hơn", "start": 6.7, "end": 7.0},
            {"word": "320", "text": "320", "start": 7.0, "end": 7.6},
            {"word": "thí", "text": "thí", "start": 7.6, "end": 7.8},
            {"word": "sinh", "text": "sinh", "start": 7.8, "end": 8.1},
            {"word": "cùng", "text": "cùng", "start": 8.1, "end": 8.4},
            {"word": "tham", "text": "tham", "start": 8.4, "end": 8.7},
            {"word": "gia.", "text": "gia.", "start": 8.7, "end": 9.0},
            # Ending words
            {"word": "Hãy", "text": "Hãy", "start": 9.5, "end": 9.8},
            {"word": "chia", "text": "chia", "start": 9.8, "end": 10.0},
            {"word": "sẻ", "text": "sẻ", "start": 10.0, "end": 10.3},
            {"word": "nhé!", "text": "nhé!", "start": 10.3, "end": 10.8}
        ]

    def test_extract_stat_highlights(self):
        """Kiểm tra trích xuất số liệu quan trọng từ Body và mapping timecode Whisper."""
        stats = extract_stat_highlights(self.sample_script, self.sample_words, hook_end_time=3.3)
        self.assertGreater(len(stats), 0)
        
        # Kiểm tra số liệu đầu tiên (28,63 điểm)
        stat1 = stats[0]
        self.assertIn("28,63", stat1["value"])
        self.assertGreaterEqual(stat1["start"], 3.3) # Đảm bảo không đè lên Hook
        self.assertGreater(stat1["end"], stat1["start"])

    def test_generate_visual_plan(self):
        """Kiểm tra sinh Visual Plan với đầy đủ các Layer Elements."""
        plan = generate_visual_plan(
            self.sample_script,
            self.sample_words,
            duration=11.0,
            channel_handle="@GiaoDuc24h",
            category_title="🔴 BẢN TIN GIÁO DỤC"
        )

        self.assertEqual(plan.width, 1080)
        self.assertEqual(plan.height, 1920)
        self.assertEqual(plan.duration, 11.0)
        
        element_types = [e.type for e in plan.elements]
        self.assertIn("category_badge", element_types)
        self.assertIn("progress_bar", element_types)
        self.assertIn("watermark", element_types)
        self.assertIn("stat_box", element_types)

        # Kiểm tra Category Badge
        cat_badge = next(e for e in plan.elements if e.type == "category_badge")
        self.assertEqual(cat_badge.text, "🔴 BẢN TIN GIÁO DỤC")
        self.assertEqual(cat_badge.layer, 4)

        # Kiểm tra Watermark
        watermark = next(e for e in plan.elements if e.type == "watermark")
        self.assertEqual(watermark.text, "@GiaoDuc24h")
        self.assertEqual(watermark.layer, 6)

    def test_build_composed_ass(self):
        """Kiểm tra biên dịch Visual Plan ra file ASS hợp lệ."""
        plan = generate_visual_plan(
            self.sample_script,
            self.sample_words,
            duration=11.0
        )

        with tempfile.NamedTemporaryFile(suffix=".ass", delete=False) as tf:
            temp_ass = tf.name

        mock_events = [
            {"start": 0.1, "end": 3.2, "text": "{\\c&H0000FFFF&}Bí {\\c&H00FFFFFF&}quyết {\\c&H00FFFFFF&}đạt"},
            {"start": 3.6, "end": 6.2, "text": "{\\c&H0000FFFF&}Cặp {\\c&H00FFFFFF&}sinh {\\c&H00FFFFFF&}đôi"}
        ]

        try:
            build_composed_ass(plan, mock_events, self.sample_script, temp_ass)
            self.assertTrue(os.path.exists(temp_ass))
            self.assertGreater(os.path.getsize(temp_ass), 100)

            with open(temp_ass, "r", encoding="utf-8") as f:
                content = f.read()

            # Kiểm tra chứa đầy đủ các Styles
            self.assertIn("Style: CatBadge", content)
            self.assertIn("Style: ProgressBar", content)
            self.assertIn("Style: WatermarkStyle", content)
            self.assertIn("Style: StatCard", content)
            self.assertIn("Style: HookStyle", content)
            self.assertIn("Style: Default", content)

            # Kiểm tra chứa Dialogue Events
            self.assertIn("🔴 BẢN TIN GIÁO DỤC", content)
            self.assertIn("@GiaoDuc24h", content)
            self.assertIn("ProgressBar", content)
        finally:
            if os.path.exists(temp_ass):
                os.remove(temp_ass)

    def test_visual_plan_serialization(self):
        """Kiểm tra chuyển đổi VisualPlan sang Dict và JSON."""
        plan = generate_visual_plan(
            self.sample_script,
            self.sample_words,
            duration=11.0
        )
        plan_dict = plan.to_dict()
        self.assertIn("elements", plan_dict)
        self.assertIn("duration", plan_dict)
        
        json_str = json.dumps(plan_dict, ensure_ascii=False)
        self.assertTrue(len(json_str) > 0)

if __name__ == "__main__":
    unittest.main()
