import os
import sys
import json
import unittest
import tempfile
import shutil

# Thêm thư mục gốc vào path để import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asset_manager
from visual_composer import VisualStoryboard, Scene, VisualElement

class TestAssetManager(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.orig_index_file = asset_manager.ASSET_INDEX_FILE
        self.orig_cache_dir = asset_manager.CACHE_IMAGE_DIR
        self.orig_asset_dir = asset_manager.ASSETS_IMAGE_DIR

        asset_manager.ASSET_INDEX_FILE = os.path.join(self.test_dir, "asset_index.json").replace("\\", "/")
        asset_manager.CACHE_IMAGE_DIR = os.path.join(self.test_dir, "image_cache").replace("\\", "/")
        asset_manager.ASSETS_IMAGE_DIR = os.path.join(self.test_dir, "images").replace("\\", "/")
        asset_manager.init_asset_store()

    def tearDown(self):
        asset_manager.ASSET_INDEX_FILE = self.orig_index_file
        asset_manager.CACHE_IMAGE_DIR = self.orig_cache_dir
        asset_manager.ASSETS_IMAGE_DIR = self.orig_asset_dir
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_score_candidate_relevance(self):
        """Kiểm tra thuật toán Multi-Signal Semantic Scoring chấm điểm chính xác."""
        cand_good = {
            "id": "cand_01",
            "type": "article_image",
            "alt": "Hai anh em sinh đôi Bảo Minh và Anh Minh",
            "caption": "Cặp sinh đôi đỗ ngành Răng Hàm Mặt Đại học Y Hà Nội",
            "extracted_text": "Bảo Minh Anh Minh 28,63 điểm Đại học Y Hà Nội",
            "position_in_article": 1
        }
        cand_irrelevant = {
            "id": "cand_02",
            "type": "article_image",
            "alt": "Món ăn ẩm thực miền Tây",
            "caption": "Hình ảnh minh họa nấu ăn",
            "extracted_text": "Món ăn ngon miền Tây cá kho",
            "position_in_article": 5
        }

        score_good, bd_good = asset_manager.score_candidate_relevance(
            cand=cand_good,
            scene_text="Cặp sinh đôi Bảo Minh và Anh Minh đỗ Đại học Y Hà Nội",
            entities=["Đại học Y Hà Nội", "Bảo Minh"],
            visual_intent="identify_entity",
            asset_query="Đại học Y Hà Nội"
        )
        self.assertGreaterEqual(score_good, 0.70)
        self.assertIn("Đại học Y Hà Nội", bd_good["entity_match"])

        score_bad, _ = asset_manager.score_candidate_relevance(
            cand=cand_irrelevant,
            scene_text="Cặp sinh đôi Bảo Minh và Anh Minh đỗ Đại học Y Hà Nội",
            entities=["Đại học Y Hà Nội", "Bảo Minh"],
            visual_intent="identify_entity",
            asset_query="Đại học Y Hà Nội"
        )
        self.assertLess(score_bad, 0.40)

    def test_select_best_visual_screenshot_fallback(self):
        """Kiểm tra fallback sang Targeted Screenshot khi cần bằng chứng hoặc thiếu ảnh."""
        article_meta = {
            "source_url": "https://vnexpress.net/sinh-doi-do-y-hanoi",
            "source_name": "VNExpress",
            "source_title": "Bí quyết đạt 28,63 điểm vào Y Hà Nội",
            "source_summary": "Cặp sinh đôi đạt điểm cao."
        }

        path, v_type, score, prov = asset_manager.select_best_visual_for_scene(
            scene_text="Điểm chuẩn ngành Răng Hàm Mặt là 28,63 điểm theo công bố mới nhất.",
            entities=["28,63 điểm"],
            visual_intent="show_document",
            asset_query="Bảng điểm xét tuyển",
            article_candidates=[], # Không có ảnh nào
            article_meta=article_meta
        )

        self.assertIsNotNone(path)
        self.assertEqual(v_type, "article_screenshot")
        self.assertGreaterEqual(score, 0.80)
        self.assertEqual(prov["source_type"], "article_screenshot")
        self.assertIn("VNExpress", prov["source_name"])

    def test_resolve_storyboard_provenance(self):
        """Kiểm tra gán visual kèm đầy đủ metadata provenance cho Review Studio."""
        storyboard = VisualStoryboard(duration=10.0)
        storyboard.scenes = [
            Scene(
                scene=1,
                start=0.0,
                end=5.0,
                purpose="explain",
                visual_intent="show_document",
                entities=["28,63 điểm"],
                text="Điểm trúng tuyển được công bố là 28,63 điểm.",
                visuals=[
                    VisualElement(
                        id="v1",
                        type="image",
                        asset_query="Bảng điểm",
                        start=1.0,
                        end=4.0
                    )
                ]
            )
        ]

        article_meta = {
            "source_url": "https://tuoitre.vn/diem-chuan",
            "source_name": "Tuổi Trẻ",
            "source_title": "Điểm chuẩn đại học",
            "url": "https://tuoitre.vn/diem-chuan"
        }

        asset_manager.resolve_storyboard_assets(storyboard, article_meta)

        v_elem = storyboard.scenes[0].visuals[0]
        self.assertIsNotNone(v_elem.asset_path)
        self.assertIn("provenance", v_elem.style)
        self.assertEqual(v_elem.style["provenance"]["source_name"], "Tuổi Trẻ")

if __name__ == "__main__":
    unittest.main()
