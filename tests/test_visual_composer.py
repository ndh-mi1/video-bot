import unittest
import os
import tempfile
import json
from visual_composer import (
    VisualElement,
    VisualStoryboard,
    VisualPlan,
    Scene,
    Position,
    extract_stat_highlights,
    generate_visual_storyboard,
    generate_visual_plan,
    build_composed_ass,
    align_scenes_with_words
)

class TestVisualComposer(unittest.TestCase):

    def setUp(self):
        self.sample_script = {
            "hook": "Bí quyết đạt 28,63 điểm vào Y Hà Nội của cặp sinh đôi!",
            "body": "Cặp sinh đôi này đã xuất sắc đạt 28,63 điểm. Có hơn 320 thí sinh cùng tham gia kỳ thi đợt này và 100% đều nỗ lực hết mình.",
            "ending": "Hãy chia sẻ video này cho bạn bè nhé!",
            "scenes": [
                {
                    "scene": 1,
                    "text": "Bí quyết đạt 28,63 điểm vào Y Hà Nội của cặp sinh đôi!",
                    "purpose": "hook",
                    "visuals": []
                },
                {
                    "scene": 2,
                    "text": "Cặp sinh đôi này đã xuất sắc đạt 28,63 điểm.",
                    "purpose": "explain",
                    "visuals": [
                        {
                            "type": "image",
                            "asset_query": "Đại học Y Hà Nội",
                            "position": "center_right",
                            "scale": 0.70
                        }
                    ]
                },
                {
                    "scene": 3,
                    "text": "Có hơn 320 thí sinh cùng tham gia kỳ thi đợt này và 100% đều nỗ lực hết mình.",
                    "purpose": "emphasize_stat",
                    "visuals": [
                        {
                            "type": "stat",
                            "value": "320 thí sinh"
                        }
                    ]
                },
                {
                    "scene": 4,
                    "text": "Hãy chia sẻ video này cho bạn bè nhé!",
                    "purpose": "cta",
                    "visuals": []
                }
            ]
        }

        # Mock Whisper word segments
        self.sample_words = [
            # Hook words (0s -> 3.2s)
            {"word": "Bí", "text": "Bí", "start": 0.1, "end": 0.4},
            {"word": "quyết", "text": "quyết", "start": 0.4, "end": 0.8},
            {"word": "đạt", "text": "đạt", "start": 0.8, "end": 1.1},
            {"word": "28,63", "text": "28,63", "start": 1.1, "end": 1.8},
            {"word": "điểm", "text": "điểm", "start": 1.8, "end": 2.2},
            {"word": "vào", "text": "vào", "start": 2.2, "end": 2.5},
            {"word": "Y", "text": "Y", "start": 2.5, "end": 2.7},
            {"word": "Hà", "text": "Hà", "start": 2.7, "end": 2.9},
            {"word": "Nội!", "text": "Nội!", "start": 2.9, "end": 3.2},
            # Body words (3.5s -> 9.0s)
            {"word": "Cặp", "text": "Cặp", "start": 3.6, "end": 3.9},
            {"word": "sinh", "text": "sinh", "start": 3.9, "end": 4.2},
            {"word": "đôi", "text": "đôi", "start": 4.2, "end": 4.5},
            {"word": "này", "text": "này", "start": 4.5, "end": 4.7},
            {"word": "đã", "text": "đã", "start": 4.7, "end": 5.0},
            {"word": "xuất", "text": "xuất", "start": 5.0, "end": 5.3},
            {"word": "sắc", "text": "sắc", "start": 5.3, "end": 5.5},
            {"word": "đạt", "text": "đạt", "start": 5.5, "end": 5.8},
            {"word": "28,63", "text": "28,63", "start": 5.8, "end": 6.2},
            {"word": "điểm.", "text": "điểm.", "start": 6.2, "end": 6.5},
            {"word": "Có", "text": "Có", "start": 6.6, "end": 6.8},
            {"word": "hơn", "text": "hơn", "start": 6.8, "end": 7.0},
            {"word": "320", "text": "320", "start": 7.0, "end": 7.5},
            {"word": "thí", "text": "thí", "start": 7.5, "end": 7.8},
            {"word": "sinh", "text": "sinh", "start": 7.8, "end": 8.0},
            {"word": "cùng", "text": "cùng", "start": 8.0, "end": 8.3},
            {"word": "tham", "text": "tham", "start": 8.3, "end": 8.6},
            {"word": "gia.", "text": "gia.", "start": 8.6, "end": 9.0},
            # Ending words (9.5s -> 11.0s)
            {"word": "Hãy", "text": "Hãy", "start": 9.5, "end": 9.8},
            {"word": "chia", "text": "chia", "start": 9.8, "end": 10.0},
            {"word": "sẻ", "text": "sẻ", "start": 10.0, "end": 10.3},
            {"word": "nhé!", "text": "nhé!", "start": 10.3, "end": 11.0}
        ]

    def test_align_scenes_with_words(self):
        """Kiểm tra ánh xạ phân cảnh Scene với Whisper word timestamps."""
        scenes = align_scenes_with_words(self.sample_script["scenes"], self.sample_words, total_duration=11.0)
        self.assertEqual(len(scenes), 4)

        # Scene 1 (Hook)
        self.assertEqual(scenes[0].scene, 1)
        self.assertEqual(scenes[0].purpose, "hook")
        self.assertEqual(scenes[0].start, 0.1)

        # Scene 2 (Explain with image)
        self.assertEqual(scenes[1].scene, 2)
        self.assertEqual(scenes[1].purpose, "explain")
        self.assertEqual(len(scenes[1].visuals), 1)
        self.assertEqual(scenes[1].visuals[0].type, "image")
        self.assertEqual(scenes[1].visuals[0].asset_query, "Đại học Y Hà Nội")
        self.assertEqual(scenes[1].visuals[0].scale, 0.70)
        self.assertGreater(scenes[1].visuals[0].start, scenes[1].start)

    def test_extract_stat_highlights(self):
        """Kiểm tra trích xuất số liệu quan trọng từ Body và mapping timecode Whisper."""
        stats = extract_stat_highlights(self.sample_script, self.sample_words, hook_end_time=3.3)
        self.assertGreater(len(stats), 0)
        
        stat1 = stats[0]
        self.assertIn("28,63", stat1["value"])
        self.assertGreaterEqual(stat1["start"], 3.3) # Không đè lên Hook
        self.assertGreater(stat1["end"], stat1["start"])

    def test_generate_visual_storyboard(self):
        """Kiểm tra sinh Visual Storyboard với đầy đủ Scene và Global Layers."""
        storyboard = generate_visual_storyboard(
            self.sample_script,
            self.sample_words,
            duration=11.0,
            channel_handle="@GiaoDuc24h",
            category_title="🔴 BẢN TIN GIÁO DỤC"
        )

        self.assertEqual(storyboard.width, 1080)
        self.assertEqual(storyboard.height, 1920)
        self.assertEqual(storyboard.duration, 11.0)
        self.assertEqual(len(storyboard.scenes), 4)
        
        element_types = [e.type for e in storyboard.elements]
        self.assertIn("badge", element_types)
        self.assertIn("progress_bar", element_types)
        self.assertIn("watermark", element_types)
        self.assertIn("hook_card", element_types)
        self.assertIn("image", element_types)

        # Kiểm tra Category Badge
        cat_badge = next(e for e in storyboard.elements if e.type == "badge")
        self.assertEqual(cat_badge.text, "🔴 BẢN TIN GIÁO DỤC")
        self.assertEqual(cat_badge.layer, 4)

        # Kiểm tra Watermark
        watermark = next(e for e in storyboard.elements if e.type == "watermark")
        self.assertEqual(watermark.text, "@GiaoDuc24h")
        self.assertEqual(watermark.layer, 6)

    def test_build_composed_ass(self):
        """Kiểm tra biên dịch Visual Storyboard ra file ASS hợp lệ."""
        storyboard = generate_visual_storyboard(
            self.sample_script,
            self.sample_words,
            duration=11.0
        )

        with tempfile.NamedTemporaryFile(suffix=".ass", delete=False) as tf:
            temp_ass = tf.name

        mock_events = [
            {"start": 0.1, "end": 3.2, "text": "{\\c&H0000FFFF&}Bí {\\c&H00FFFFFF&}quyết {\\c&H00FFFFFF&}đạt"},
            {"start": 3.6, "end": 6.5, "text": "{\\c&H0000FFFF&}Cặp {\\c&H00FFFFFF&}sinh {\\c&H00FFFFFF&}đôi"}
        ]

        try:
            build_composed_ass(storyboard, mock_events, self.sample_script, temp_ass)
            self.assertTrue(os.path.exists(temp_ass))
            self.assertGreater(os.path.getsize(temp_ass), 100)

            with open(temp_ass, "r", encoding="utf-8") as f:
                content = f.read()

            self.assertIn("Style: CatBadge", content)
            self.assertIn("Style: ProgressBar", content)
            self.assertIn("Style: WatermarkStyle", content)
            self.assertIn("Style: StatCard", content)
            self.assertIn("Style: HookStyle", content)
            self.assertIn("Style: Default", content)

            self.assertIn("🔴 BẢN TIN GIÁO DỤC", content)
            self.assertIn("@GiaoDuc24h", content)
            self.assertIn("ProgressBar", content)
        finally:
            if os.path.exists(temp_ass):
                os.remove(temp_ass)

    def test_storyboard_serialization(self):
        """Kiểm tra chuyển đổi VisualStoryboard sang Dict và JSON."""
        storyboard = generate_visual_storyboard(
            self.sample_script,
            self.sample_words,
            duration=11.0
        )
        data = storyboard.to_dict()
        self.assertIn("scenes", data)
        self.assertIn("elements", data)
        self.assertEqual(len(data["scenes"]), 4)

        json_str = json.dumps(data, ensure_ascii=False)
        self.assertIn("Đại học Y Hà Nội", json_str)
        self.assertIn("🔴 BẢN TIN GIÁO DỤC", json_str)

if __name__ == "__main__":
    unittest.main()
