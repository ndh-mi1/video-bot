import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from layout_director import (
    apply_layout_direction,
    enforce_image_policy,
    strip_layout_hints,
    validate_layout_direction,
    build_layout_director_prompt,
)


class TestLayoutDirector(unittest.TestCase):
    def setUp(self):
        self.script = {
            "source_title": "Tin test",
            "source_summary": "625 đầu mối giảm, 3100 nhân sự sắp xếp.",
            "scenes": [
                {"scene": 1, "purpose": "hook", "text": "Hook câu mở."},
                {"scene": 2, "purpose": "explain", "text": "Giảm 625 đầu mối trường công."},
                {"scene": 3, "purpose": "cta", "text": "Bạn nghĩ sao?"},
            ],
        }

    def test_strip_layout_hints(self):
        raw = {
            "scenes": [
                {
                    "scene": 1,
                    "text": "A",
                    "layout_type": "B",
                    "card_text": "x",
                    "stat_data": {"value": "1"},
                }
            ]
        }
        out = strip_layout_hints(raw)
        sc = out["scenes"][0]
        self.assertNotIn("layout_type", sc)
        self.assertEqual(sc["stat_data"], {})

    def test_validate_layout_direction_ok(self):
        direction = {
            "scenes": [
                {"scene": 1, "layout_type": "HOOK", "card_text": "Tin nóng", "enable_image": True},
                {"scene": 2, "layout_type": "B", "stat_data": {"value": "625", "label": "ĐẦU MỐI"}, "enable_image": True},
                {"scene": 3, "layout_type": "CTA", "card_text": "Ý kiến?", "enable_image": False},
            ]
        }
        ok, msg = validate_layout_direction(self.script, direction)
        self.assertTrue(ok, msg)

    def test_validate_layout_direction_rejects_too_few_images(self):
        direction = {
            "scenes": [
                {"scene": 1, "layout_type": "HOOK", "enable_image": True},
                {"scene": 2, "layout_type": "B", "stat_data": {"value": "625", "label": "X"}, "enable_image": False},
                {"scene": 3, "layout_type": "CTA", "enable_image": False},
            ]
        }
        ok, msg = validate_layout_direction(self.script, direction)
        self.assertFalse(ok)
        self.assertIn("enable_image", msg)

    def test_enforce_image_policy(self):
        script = {
            "source_title": "TP HCM công bố phương án",
            "scenes": [
                {"scene": 1, "layout_type": "HOOK", "enable_image": False, "entities": []},
                {"scene": 2, "layout_type": "B", "enable_image": False},
                {"scene": 3, "layout_type": "CTA", "enable_image": True},
            ],
        }
        out = enforce_image_policy(script)
        self.assertTrue(out["scenes"][0]["enable_image"])
        self.assertTrue(out["scenes"][1]["enable_image"])
        self.assertFalse(out["scenes"][2]["enable_image"])

    def test_apply_layout_direction(self):
        direction = {
            "scenes": [
                {"scene": 1, "layout_type": "HOOK", "card_text": "Tin HCM", "enable_image": True},
                {"scene": 2, "layout_type": "A", "card_text": "625 đầu mối", "enable_image": True},
                {"scene": 3, "layout_type": "CTA", "card_text": "Bình luận", "enable_image": False},
            ],
            "notes": "Test",
        }
        out = apply_layout_direction(self.script, direction)
        self.assertEqual(out["scenes"][1]["layout_type"], "A")
        self.assertTrue(out["scenes"][1]["enable_image"])
        self.assertEqual(out["scenes"][0]["text"], "Hook câu mở.")

    def test_build_prompt_contains_catalog(self):
        prompt = build_layout_director_prompt(self.script)
        self.assertIn("HOOK", prompt)
        self.assertIn("KHÔNG sửa lời nói", prompt)
        self.assertIn("steps_data", prompt)
        self.assertIn("list_data", prompt)
        self.assertIn("rank_data", prompt)
        self.assertIn("place_data", prompt)

    def test_validate_h_i_j_slots(self):
        base = [
            {"scene": 1, "layout_type": "HOOK", "enable_image": True},
            {"scene": 3, "layout_type": "CTA", "enable_image": False},
        ]
        bad_h = {"scenes": [base[0], {"scene": 2, "layout_type": "H", "rank_data": {}, "enable_image": False}, base[1]]}
        ok, msg = validate_layout_direction(self.script, bad_h)
        self.assertFalse(ok)
        self.assertIn("rank_data", msg)

        good_h = {"scenes": [
            base[0],
            {"scene": 2, "layout_type": "H", "rank_data": {"value": "TOP 8", "label": "XẾP HẠNG"}, "enable_image": True},
            base[1],
        ]}
        ok, msg = validate_layout_direction(self.script, good_h)
        self.assertTrue(ok, msg)

    def test_enforce_image_policy_h_i_j(self):
        script = {
            "source_title": "Tin test",
            "scenes": [
                {"scene": 1, "layout_type": "HOOK", "enable_image": False, "entities": ["Hà Nội"]},
                {"scene": 2, "layout_type": "H", "enable_image": True},
                {"scene": 3, "layout_type": "I", "enable_image": True},
                {"scene": 4, "layout_type": "J", "enable_image": False, "entities": ["Hà Nội"]},
                {"scene": 5, "layout_type": "CTA", "enable_image": True},
            ],
        }
        out = enforce_image_policy(script)
        self.assertFalse(out["scenes"][1]["enable_image"])
        self.assertFalse(out["scenes"][2]["enable_image"])
        self.assertTrue(out["scenes"][3]["enable_image"])
        self.assertFalse(out["scenes"][4]["enable_image"])


if __name__ == "__main__":
    unittest.main()
