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
            "source_article_url": "https://vnexpress.net/sinh-doi-do-y-hanoi",
            "position_in_article": 1
        }
        cand_irrelevant = {
            "id": "cand_02",
            "type": "article_image",
            "alt": "Món ăn ẩm thực miền Tây",
            "caption": "Hình ảnh minh họa nấu ăn",
            "extracted_text": "Món ăn ngon miền Tây cá kho",
            "source_article_url": "https://vnexpress.net/sinh-doi-do-y-hanoi",
            "position_in_article": 5
        }

        score_good, bd_good = asset_manager.score_candidate_relevance(
            cand=cand_good,
            scene_text="Cặp sinh đôi Bảo Minh và Anh Minh đỗ Đại học Y Hà Nội",
            entities=["Đại học Y Hà Nội", "Bảo Minh"],
            visual_intent="identify_entity",
            asset_query="Đại học Y Hà Nội",
            source_article_url="https://vnexpress.net/sinh-doi-do-y-hanoi"
        )
        self.assertGreaterEqual(score_good, 0.70)
        self.assertIn("Đại học Y Hà Nội", bd_good["entity_match"])

        score_bad, _ = asset_manager.score_candidate_relevance(
            cand=cand_irrelevant,
            scene_text="Cặp sinh đôi Bảo Minh và Anh Minh đỗ Đại học Y Hà Nội",
            entities=["Đại học Y Hà Nội", "Bảo Minh"],
            visual_intent="identify_entity",
            asset_query="Đại học Y Hà Nội",
            source_article_url="https://vnexpress.net/sinh-doi-do-y-hanoi"
        )
        self.assertLess(score_bad, 0.40)

    def test_asset_usage_tracker_max_reuse(self):
        tracker = asset_manager.AssetUsageTracker(max_reuse=2)
        img = "data/image_cache/test_photo.jpg"
        url = "https://cdn.example.com/photo.jpg"
        tracker.mark_used(img, url)
        self.assertTrue(tracker.can_use(img))
        self.assertTrue(tracker.can_use(url))
        tracker.mark_used(url)
        self.assertFalse(tracker.can_use(img))
        self.assertFalse(tracker.can_use(url))
        self.assertEqual(tracker.usage_count(img), 2)

    def test_cross_article_isolation(self):
        """Đảm bảo ảnh của Article A bị từ chối 100% khi xét duyệt cho Article B."""
        cand_art_a = {
            "id": "cand_a_01",
            "type": "article_image",
            "alt": "Trường THPT Chuyên Tuyên Quang",
            "caption": "Kỳ thi thử tốt nghiệp THPT",
            "extracted_text": "Chuyên Tuyên Quang đề thi đáp án",
            "source_article_url": "https://vnexpress.net/chuyen-tuyen-quang",
            "position_in_article": 1
        }

        score, bd = asset_manager.score_candidate_relevance(
            cand=cand_art_a,
            scene_text="Kỳ thi thử tốt nghiệp THPT tại Chuyên Tuyên Quang",
            entities=["Chuyên Tuyên Quang"],
            visual_intent="identify_entity",
            asset_query="Chuyên Tuyên Quang",
            source_article_url="https://tuoitre.vn/bai-viet-khac-hoan-toan"
        )
        self.assertEqual(score, 0.0)
        self.assertEqual(bd.get("reason"), "cross_article_rejection")

    def test_no_irrelevant_curated_local_match(self):
        """Đảm bảo câu hỏi chung chung về thi cử KHÔNG bị gán nhầm ảnh Đại học Y Hà Nội."""
        # Tạo file index giả lập có ảnh Đại học Y Hà Nội
        dummy_img = os.path.join(self.test_dir, "images", "daihoc_y_hanoi.jpg").replace("\\", "/")
        os.makedirs(os.path.dirname(dummy_img), exist_ok=True)
        with open(dummy_img, "w") as f:
            f.write("dummy")

        index_data = {
            "assets": [
                {
                    "id": "img_01",
                    "file": dummy_img,
                    "tags": ["dai hoc y ha noi", "daihoc y hanoi", "truong dai hoc y ha noi"],
                    "entity_name": "Đại học Y Hà Nội"
                }
            ]
        }
        asset_manager.save_asset_index(index_data)

        # Query từ bài viết khác (không nói về Y Hà Nội)
        match_unrelated = asset_manager.find_matching_local_asset(
            query="Kỳ thi thử tốt nghiệp THPT tại trường Chuyên Tuyên Quang",
            entities=["Chuyên Tuyên Quang", "kỳ thi"]
        )
        self.assertIsNone(match_unrelated)

        # Query đúng thực thể Đại học Y Hà Nội
        match_correct = asset_manager.find_matching_local_asset(
            query="Xét tuyển vào Trường Đại học Y Hà Nội",
            entities=["Đại học Y Hà Nội"]
        )
        self.assertEqual(match_correct, dummy_img)

    def test_clean_fallback_when_no_visual(self):
        """Khi không có ảnh trong bài báo và không có thực thể cụ thể, fallback về None (no_visual_needed)."""
        path, v_type, score, prov = asset_manager.select_best_visual_for_scene(
            scene_text="Các thí sinh chuẩn bị bước vào phòng thi với tâm thế tự tin.",
            entities=["thí sinh", "phòng thi"],
            visual_intent="identify_entity",
            asset_query="thí sinh phòng thi",
            article_candidates=[],
            article_meta={"url": "https://vnexpress.net/ky-thi", "source": "VNExpress", "title": "Kỳ thi"}
        )
        self.assertIsNone(path)
        self.assertEqual(v_type, "no_visual_needed")
        self.assertEqual(score, 0.0)
        self.assertIsNone(prov)

    def test_select_best_visual_screenshot_fallback(self):
        """Kiểm tra fallback sang Targeted Screenshot khi cần bằng chứng hoặc thiếu ảnh."""
        article_meta = {
            "source_url": "https://vnexpress.net/sinh-doi-do-y-hanoi",
            "source_name": "VNExpress",
            "source_title": "Bí quyết đạt 28,63 điểm vào Y Hà Nội",
            "url": "https://vnexpress.net/sinh-doi-do-y-hanoi"
        }

        path, v_type, score, prov = asset_manager.select_best_visual_for_scene(
            scene_text="Điểm chuẩn ngành Răng Hàm Mặt là 28,63 điểm theo công bố mới nhất.",
            entities=["28,63 điểm"],
            visual_intent="show_document",
            asset_query="Bảng điểm xét tuyển",
            article_candidates=[],
            article_meta=article_meta
        )

        self.assertIsNotNone(path)
        self.assertEqual(v_type, "article_screenshot")
        self.assertGreaterEqual(score, 0.80)
        self.assertEqual(prov["source_type"], "article_screenshot")
        self.assertIn("VNExpress", prov["source_name"])

    def test_mandatory_two_images_guarantee(self):
        """Bảo đảm mỗi storyboard luôn được resolve ít nhất 2 visuals: 1 screenshot bài báo + 1 ảnh minh họa."""
        storyboard = VisualStoryboard(duration=15.0)
        storyboard.scenes = [
            Scene(scene=1, start=0.0, end=3.0, purpose="hook", text="Khám phá ngay bí quyết này!", visuals=[]),
            Scene(scene=2, start=3.0, end=8.0, purpose="explain", text="Học sinh trường Chuyên Tuyên Quang vừa hoàn thành kỳ thi.", visuals=[]),
            Scene(scene=3, start=8.0, end=12.0, purpose="evidence", text="Tất cả các môn thi đều được bảo mật tuyệt đối.", visuals=[]),
            Scene(scene=4, start=12.0, end=15.0, purpose="cta", text="Hãy follow kênh ngay nhé!", visuals=[])
        ]

        candidate = {
            "title": "Đáp án môn thi chuyên Tuyên Quang",
            "url": "https://vnexpress.net/chuyen-tuyen-quang-test",
            "source": "VNExpress"
        }

        asset_manager.resolve_storyboard_assets(storyboard, candidate)

        # Kiểm tra có ít nhất 1 screenshot bài báo
        has_screenshot = any(v.type == "article_screenshot" and v.asset_path for s in storyboard.scenes for v in s.visuals)
        self.assertTrue(has_screenshot, "❌ Storyboard thiếu ảnh chụp bài báo (article_screenshot)!")

        # Kiểm tra có ít nhất 1 ảnh minh họa (web_image hoặc article_image hoặc curated_local)
        has_photo = any(v.type in ("web_image", "article_image", "curated_local") and v.asset_path for s in storyboard.scenes for v in s.visuals)
        self.assertTrue(has_photo, "❌ Storyboard thiếu ảnh minh họa từ bài báo hoặc web!")

        # Tổng số visual hợp lệ >= 2
        total_visuals = sum(1 for s in storyboard.scenes for v in s.visuals if v.asset_path)
        self.assertGreaterEqual(total_visuals, 2, "❌ Tổng số visuals trong video nhỏ hơn 2!")

    def test_primary_search_entity_prefers_named_event(self):
        """Không lấy 4 từ đầu tiêu đề chung chung khi có Olympic / chuyên / đại học."""
        title = "Học sinh Việt vào top 8 Olympic Tin học quốc tế"
        entity = asset_manager.get_primary_search_entity(
            candidate={"title": title},
            scene_text="Đội tuyển vừa có thành tích mới.",
            entities=["học sinh", "thí sinh"],
        )
        self.assertIn("Olympic", entity)
        self.assertFalse(entity.lower().startswith("học sinh"))

    def test_title_relevance_and_query_expand(self):
        self.assertGreater(
            asset_manager.title_relevance("Đại học Y Hà Nội", "Trường Đại học Y Hà Nội"),
            0.8,
        )
        self.assertEqual(
            asset_manager.title_relevance("Đại học Y Hà Nội", "Món ăn miền Tây"),
            0.0,
        )
        queries = asset_manager.expand_image_search_queries("chuyên Tuyên Quang")
        self.assertTrue(any("THPT" in q for q in queries))

    def test_skip_unusable_wiki_files(self):
        self.assertFalse(asset_manager.is_usable_wiki_image_url("https://upload.wikimedia.org/foo.svg"))
        self.assertFalse(asset_manager.is_usable_wiki_image_url("https://example.com/commons-logo.png"))
        self.assertTrue(asset_manager.is_usable_wiki_image_url("https://upload.wikimedia.org/wiki/thumb/a.jpg", width=800))
        self.assertFalse(asset_manager.is_usable_wiki_image_url("https://upload.wikimedia.org/wiki/tiny.jpg", width=64))

    def test_query_web_image_skips_generic_terms(self):
        path, url = asset_manager.query_web_image("học sinh")
        self.assertIsNone(path)
        self.assertIsNone(url)

if __name__ == "__main__":
    unittest.main()
