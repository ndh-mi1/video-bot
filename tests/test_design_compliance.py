import json
import os
import tempfile
import unittest

from check_design_compliance import check_storyboard
from visual_composer import generate_visual_storyboard


class TestDesignCompliance(unittest.TestCase):
    def test_flags_invented_layout_e(self):
        result = check_storyboard({
            "width": 1080,
            "height": 1920,
            "scenes": [
                {"scene": 1, "purpose": "explain", "layout_type": "E", "text": "Các em hãy cố gắng học tập.", "visuals": [
                    {"type": "image", "asset_path": "a.jpg"},
                    {"type": "image", "asset_path": "b.jpg"},
                ], "compare_data": {}}
            ]
        })
        codes = [i["code"] for i in result["issues"] if i["level"] == "error"]
        self.assertIn("invent_compare", codes)

    def test_ok_canvas_and_progress(self):
        script = {
            "scenes": [
                {"scene": 1, "purpose": "hook", "text": "Bản tin giáo dục hôm nay", "visuals": [{"type": "image", "asset_path": "x.jpg"}]},
                {"scene": 2, "purpose": "explain", "text": "Có 326 thí sinh đạt điểm cao", "visuals": [{"type": "image", "asset_path": "y.jpg"}]},
            ]
        }
        words = []
        t = 0.0
        for sc in script["scenes"]:
            for w in sc["text"].split():
                words.append({"word": w, "text": w, "start": t, "end": t + 0.2})
                t += 0.2
        sb = generate_visual_storyboard(script, words, duration=5.0)
        result = check_storyboard(sb)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["progress_y"], 1710)


if __name__ == "__main__":
    unittest.main()
