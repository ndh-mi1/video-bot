import os
import sys
import json
import unittest
import tempfile
import shutil

# Thêm thư mục gốc vào path để import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asset_manager

class TestAssetManager(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.orig_index_file = asset_manager.ASSET_INDEX_FILE
        self.orig_cache_dir = asset_manager.CACHE_IMAGE_DIR
        self.orig_asset_dir = asset_manager.ASSETS_IMAGE_DIR

        asset_manager.ASSET_INDEX_FILE = os.path.join(self.test_dir, "asset_index.json")
        asset_manager.CACHE_IMAGE_DIR = os.path.join(self.test_dir, "image_cache")
        asset_manager.ASSETS_IMAGE_DIR = os.path.join(self.test_dir, "images")
        asset_manager.init_asset_store()

    def tearDown(self):
        asset_manager.ASSET_INDEX_FILE = self.orig_index_file
        asset_manager.CACHE_IMAGE_DIR = self.orig_cache_dir
        asset_manager.ASSETS_IMAGE_DIR = self.orig_asset_dir
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_init_asset_store(self):
        """Kiểm tra khởi tạo thư mục và asset_index.json."""
        self.assertTrue(os.path.exists(asset_manager.ASSETS_IMAGE_DIR))
        self.assertTrue(os.path.exists(asset_manager.CACHE_IMAGE_DIR))
        self.assertTrue(os.path.exists(asset_manager.ASSET_INDEX_FILE))

        data = asset_manager.load_asset_index()
        self.assertIn("assets", data)
        self.assertIsInstance(data["assets"], list)

    def test_register_and_find_asset(self):
        """Kiểm tra đăng ký asset và tìm kiếm bằng query tag."""
        # Tạo file ảnh giả
        mock_img = os.path.join(asset_manager.ASSETS_IMAGE_DIR, "test_hust.jpg")
        with open(mock_img, "wb") as f:
            f.write(b"fake image data")

        record = asset_manager.register_asset(
            file_path=mock_img,
            tags=["bachkhoa", "hanoi", "daihoc"],
            source_name="Test"
        )
        self.assertEqual(record["id"], "img_0001")
        self.assertIn("bachkhoa", record["tags"])

        # Tìm kiếm đúng tag
        matched = asset_manager.find_matching_asset("Đại học Bách Khoa Hà Nội")
        self.assertIsNotNone(matched)
        self.assertTrue(matched.endswith("test_hust.jpg"))

        # Tìm kiếm query hoàn toàn không liên quan -> trả về None (Zero forced images)
        unmatched = asset_manager.find_matching_asset("Nấu ăn gia đình miền Tây")
        self.assertIsNone(unmatched)

    def test_resolve_storyboard_assets(self):
        """Kiểm tra gán asset cho Visual Storyboard."""
        from visual_composer import VisualStoryboard, Scene, VisualElement, Position

        mock_img = os.path.join(asset_manager.ASSETS_IMAGE_DIR, "test_y_hanoi.jpg")
        with open(mock_img, "wb") as f:
            f.write(b"fake image data")

        asset_manager.register_asset(
            file_path=mock_img,
            tags=["y_hanoi", "bac_si", "y_khoa"]
        )

        storyboard = VisualStoryboard(duration=10.0)
        storyboard.scenes = [
            Scene(
                scene=1,
                start=0.0,
                end=5.0,
                purpose="explain",
                text="Cặp sinh đôi đỗ Y Hà Nội",
                visuals=[
                    VisualElement(
                        id="v1",
                        type="image",
                        asset_query="Đại học Y Hà Nội",
                        start=1.0,
                        end=4.0
                    )
                ]
            ),
            Scene(
                scene=2,
                start=5.0,
                end=10.0,
                purpose="cta",
                text="Hãy chia sẻ",
                visuals=[
                    VisualElement(
                        id="v2",
                        type="image",
                        asset_query="Chủ đề không tồn tại trong kho",
                        start=6.0,
                        end=9.0
                    )
                ]
            )
        ]

        asset_manager.resolve_storyboard_assets(storyboard)

        # Scene 1 phải gán đúng asset_path
        self.assertIsNotNone(storyboard.scenes[0].visuals[0].asset_path)
        # Scene 2 không có ảnh phù hợp -> asset_path = None (clean fallback)
        self.assertIsNone(storyboard.scenes[1].visuals[0].asset_path)

if __name__ == "__main__":
    unittest.main()
