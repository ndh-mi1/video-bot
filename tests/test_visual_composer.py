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
    align_scenes_with_words,
    clean_text_from_dates_and_ordinals,
    extract_real_metric_or_stat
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
            channel_handle="@bantingiaoduc.ai",
            category_title="BẢN TIN GIÁO DỤC"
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
        self.assertEqual(cat_badge.text, "BẢN TIN GIÁO DỤC")
        self.assertEqual(cat_badge.layer, 4)

        # Kiểm tra Watermark
        watermark = next(e for e in storyboard.elements if e.type == "watermark")
        self.assertEqual(watermark.text, "@bantingiaoduc.ai")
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

            self.assertIn("BẢN TIN GIÁO DỤC", content)
            self.assertIn("@bantingiaoduc.ai", content)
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
        self.assertIn("BẢN TIN GIÁO DỤC", json_str)

    def test_date_filtering_no_false_stat(self):
        """Đảm bảo ngày tháng, năm, lần, đợt, lớp không bị nhận nhầm thành số liệu nổi bật."""
        cases = [
            "Đáp án tất cả môn thi tốt nghiệp lần 2 ở chuyên Tuyên Quang năm 2026",
            "Kỳ thi thử tốt nghiệp THPT diễn ra vào ngày 28/6/2026",
            "Quy định mới áp dụng cho học sinh lớp 12 từ ngày 15 tháng 8",
            "Thông tư số 15 của Bộ Giáo dục ban hành đợt 1 năm 2024",
            "Bản tin tổng hợp lúc 15h30 ngày 20/07 trên kênh 24h"
        ]
        for text in cases:
            res = extract_real_metric_or_stat(text)
            self.assertIsNone(res, f"❌ LỖI: '{text}' bị nhận nhầm thành số liệu: {res}")

    def test_real_metric_extraction(self):
        """Đảm bảo trích xuất chính xác điểm số, phần trăm, tiền tệ, số lượng."""
        # 1. Điểm số
        res1 = extract_real_metric_or_stat("Cặp sinh đôi đạt 28,63 điểm vào Đại học Y Hà Nội")
        self.assertIsNotNone(res1)
        self.assertEqual(res1[0], "28,63")
        self.assertEqual(res1[1], "ĐIỂM XÉT TUYỂN")

        # 2. Phần trăm
        res2 = extract_real_metric_or_stat("Tỷ lệ đỗ tốt nghiệp đạt 100% trong năm 2025")
        self.assertIsNotNone(res2)
        self.assertEqual(res2[0], "100%")
        self.assertEqual(res2[1], "TỶ LỆ NỔI BẬT")

        # 3. Số lượng thí sinh
        res3 = extract_real_metric_or_stat("Có hơn 320 thí sinh cùng tham gia kỳ thi đợt 2")
        self.assertIsNotNone(res3)
        self.assertEqual(res3[0], "320")
        self.assertEqual(res3[1], "SỐ LƯỢNG THÍ SINH")

    def test_auto_routing_ignores_dates(self):
        """Kiểm tra câu chỉ chứa ngày tháng/năm KHÔNG bị route sang Layout B (Số liệu phóng to)."""
        script = {
            "scenes": [
                {
                    "scene": 1,
                    "text": "Đáp án tất cả môn thi tốt nghiệp lần 2 ở chuyên Tuyên Quang năm 2026",
                    "purpose": "explain",
                    "visual_intent": "identify_entity",
                    "visuals": []
                }
            ]
        }
        words = [{"word": w, "text": w, "start": i*0.3, "end": (i+1)*0.3} for i, w in enumerate(script["scenes"][0]["text"].split())]
        sb = generate_visual_storyboard(script, words, duration=5.0)
        
        # Vì không có ảnh và không có số liệu thực sự (chỉ có lần 2, năm 2026), layout phải là 'C' (Kinetic Text), KHÔNG PHẢI 'B'
        self.assertEqual(sb.scenes[0].layout_type, "C")

    def test_number_words_conversion_and_stat_extraction(self):
        """Kiểm tra nhận diện số viết bằng chữ (ba trăm hai mươi sáu thí sinh -> 326)."""
        text = "Sáng ngày 15 tháng 8, toàn bộ ba trăm hai mươi sáu thí sinh ở Tuyên Quang đã hoàn thành xong bài thi hai môn tự chọn."
        res = extract_real_metric_or_stat(text)
        self.assertIsNotNone(res, f"❌ Lỗi: Không nhận diện được số chữ trong '{text}'")
        self.assertEqual(res[0], "326")
        self.assertEqual(res[1], "SỐ LƯỢNG THÍ SINH")

    def test_visual_elements_value_extraction(self):
        """Kiểm tra trích xuất số liệu từ visual element khi text chỉ chứa từ ngữ chung."""
        visuals = [
            {"type": "stat", "value": "326 thí sinh", "text": "SỐ LƯỢNG THÍ SINH"}
        ]
        res = extract_real_metric_or_stat("Toàn bộ các thí sinh đều làm bài nghiêm túc.", visuals=visuals)
        self.assertIsNotNone(res)
        self.assertEqual(res[0], "326")
        self.assertEqual(res[1], "SỐ LƯỢNG THÍ SINH")

    def test_auto_routing_with_number_words(self):
        """Kiểm tra auto routing sang Layout B khi có số chữ 'ba trăm hai mươi sáu thí sinh'."""
        script = {
            "scenes": [
                {
                    "scene": 1,
                    "text": "Sáng ngày 15 tháng 8, toàn bộ ba trăm hai mươi sáu thí sinh ở Tuyên Quang đã hoàn thành xong bài thi hai môn tự chọn.",
                    "purpose": "explain",
                    "visual_intent": "show_number",
                    "visuals": []
                }
            ]
        }
        words = [{"word": w, "text": w, "start": i*0.3, "end": (i+1)*0.3} for i, w in enumerate(script["scenes"][0]["text"].split())]
        sb = generate_visual_storyboard(script, words, duration=5.0)
        self.assertEqual(sb.scenes[0].layout_type, "B")

    def test_quote_extraction_and_layout_d(self):
        """Kiểm tra bóc tách trích dẫn và routing sang Layout D (Quote Highlight)."""
        from visual_composer import extract_quote_and_author, detect_scene_layout
        text = 'Chuyên gia giáo dục cho biết: "Đây là kỳ thi có tính cạnh tranh cao nhất trong 5 năm qua."'
        quote, author = extract_quote_and_author(text)
        self.assertIn("kỳ thi có tính cạnh tranh cao nhất", quote)
        self.assertEqual(author, "CHUYÊN GIA GIÁO DỤC")

        layout = detect_scene_layout(text, purpose="explain", has_image=False, stat_value=None)
        self.assertEqual(layout, "D")

    def test_comparison_extraction_and_layout_e(self):
        """Kiểm tra bóc tách so sánh 2 vế và routing sang Layout E (Comparison / Trước-Sau)."""
        from visual_composer import extract_comparison_data, detect_scene_layout
        text = "Điểm chuẩn năm nay tăng vọt từ 24 lên 28,5 điểm so với năm ngoái."
        comp = extract_comparison_data(text)
        self.assertIsNotNone(comp)
        l_val, l_lbl, r_val, r_lbl, title_t = comp
        self.assertEqual(l_val, "24")
        self.assertIn("28,5", r_val)
        
        layout = detect_scene_layout(text, purpose="explain", has_image=False, stat_value=None)
        self.assertEqual(layout, "E")

    def test_steps_and_list_layout_routing(self):
        from visual_composer import extract_steps_data, extract_list_data, detect_scene_layout
        steps_text = "Trước hết nộp hồ sơ trực tuyến. Tiếp theo thí sinh dự thi. Cuối cùng nhà trường công bố kết quả."
        steps = extract_steps_data(steps_text)
        self.assertIsNotNone(steps)
        self.assertGreaterEqual(len(steps["items"]), 2)
        self.assertEqual(detect_scene_layout(steps_text, "explain", False, ""), "F")

        list_text = "Kỳ thi chỉ gồm Toán, Ngữ văn và Tiếng Anh."
        listed = extract_list_data(list_text)
        self.assertIsNotNone(listed)
        self.assertGreaterEqual(len(listed["items"]), 2)
        self.assertEqual(detect_scene_layout(list_text, "explain", False, ""), "G")

    def test_rank_note_place_layout_routing(self):
        from visual_composer import (
            extract_rank_data, extract_note_data, extract_place_data, detect_scene_layout,
        )
        rank_text = "Trường đứng thứ 8 toàn quốc năm nay."
        rank = extract_rank_data(rank_text)
        self.assertIsNotNone(rank)
        self.assertIn("8", rank["value"])
        self.assertEqual(detect_scene_layout(rank_text, "explain", False, ""), "H")
        self.assertEqual(detect_scene_layout("Em đạt huy chương vàng Olympic Toán.", "explain", False, ""), "H")
        self.assertEqual(detect_scene_layout("Nằm trong TOP 8 trường chuyên cả nước.", "explain", False, ""), "H")

        note_text = "Lưu ý đây chưa phải quyết định cuối cùng của Bộ."
        note = extract_note_data(note_text)
        self.assertIsNotNone(note)
        self.assertEqual(detect_scene_layout(note_text, "explain", False, ""), "I")

        place_text = "TP.HCM công bố phương án tuyển sinh lớp 10."
        place = extract_place_data(place_text)
        self.assertIsNotNone(place)
        self.assertIn("HCM", place["place"].upper().replace(" ", ""))
        self.assertEqual(detect_scene_layout(place_text, "explain", False, ""), "J")

    def test_gen_scene_d_and_e_generation(self):
        """Kiểm tra hàm render thẻ Layout D và E không bị lỗi và sinh file ảnh hợp lệ."""
        from visual_composer import gen_scene_d, gen_scene_e
        with tempfile.TemporaryDirectory() as tmp_dir:
            d_res = gen_scene_d(tmp_dir, 1, ["Đây là nhận định quan trọng", "về giáo dục đại học"], "CHUYÊN GIA")
            self.assertTrue(os.path.exists(d_res["card"]))
            self.assertEqual(len(d_res["lines"]), 2)
            self.assertTrue(os.path.exists(d_res["author"]))
            # Chip tác giả phải nằm trọn trong card, không đè viền dưới
            self.assertLessEqual(d_res["author_top"] + d_res["author_h"], d_res["c_h"])
            last_line_bottom = d_res["text_top"] + d_res["line_stride"] * len(d_res["lines"])
            self.assertLessEqual(last_line_bottom, d_res["author_top"] + d_res["author_h"])

            e_res = gen_scene_e(tmp_dir, 2, "24 ĐIỂM", "NĂM NGOÁI", "28,5 ĐIỂM", "NĂM NAY", "BIẾN ĐỘNG ĐIỂM CHUẨN")
            self.assertTrue(os.path.exists(e_res["card"]))

            from visual_composer import gen_scene_f, gen_scene_g
            f_res = gen_scene_f(tmp_dir, 3, "CÁC BƯỚC", [
                {"n": "1", "text": "Nộp hồ sơ"},
                {"n": "2", "text": "Dự thi"},
                {"n": "3", "text": "Nhận kết quả"},
            ])
            self.assertTrue(os.path.exists(f_res["card"]))
            g_res = gen_scene_g(tmp_dir, 4, "MÔN THI", ["Toán", "Ngữ văn", "Tiếng Anh"])
            self.assertTrue(os.path.exists(g_res["card"]))

    def test_layout_a_split_contains_full_image(self):
        """Layout A 2 ảnh: contain (không crop fill khung), giữ nguyên tỷ lệ."""
        from PIL import Image as PILImage
        from visual_composer import gen_scene_a, LAYOUT_A_IMG_MAX_H
        with tempfile.TemporaryDirectory() as tmp_dir:
            wide = os.path.join(tmp_dir, "wide.png")
            wide2 = os.path.join(tmp_dir, "wide2.png")
            PILImage.new("RGB", (800, 200), (200, 80, 80)).save(wide)
            PILImage.new("RGB", (600, 150), (80, 80, 200)).save(wide2)
            res = gen_scene_a(tmp_dir, 1, [wide, wide2], ["Caption test"])
            self.assertTrue(os.path.exists(res["image"]))
            self.assertLessEqual(res["im_h"], LAYOUT_A_IMG_MAX_H)
            self.assertLessEqual(res["im_w"], 900)
            # Hai ảnh ngang fit slot 430×640 → cao ~107, không bị crop fill thành 640
            self.assertLess(res["im_h"], 250)

            from visual_composer import gen_scene_h, gen_scene_i, gen_scene_j
            h_res = gen_scene_h(tmp_dir, 5, "TOP 8", "XẾP HẠNG", "TOÀN QUỐC")
            self.assertTrue(os.path.exists(h_res["card"]))
            i_res = gen_scene_i(tmp_dir, 6, "LƯU Ý", "Đây chưa phải quyết định cuối cùng.")
            self.assertTrue(os.path.exists(i_res["card"]))
            j_res = gen_scene_j(tmp_dir, 7, "Hà Nội", "Công bố điểm chuẩn đợt 1")
            self.assertTrue(os.path.exists(j_res["card"]))

    def test_wrap_and_easing_helpers(self):
        from PIL import ImageFont
        from visual_composer import wrap_text_to_width, make_y_expr, make_kenburns_filter, FONT_BOLD, detect_scene_layout, overlay_y, stack_below, format_article_stamp
        font = ImageFont.truetype(FONT_BOLD, 60)
        lines = wrap_text_to_width("Một câu rất dài để kiểm tra chia dòng theo bề rộng pixel thật", font, 380)
        self.assertGreater(len(lines), 1)
        expr = make_y_expr(0.0, 2.0, 400)
        self.assertIn("pow(", expr)
        kb = make_kenburns_filter("3", "kb_out", 400, 300, 1.0, 3.0)
        self.assertIn("fade=", kb)
        self.assertNotIn("crop=", kb)
        self.assertNotIn("zoompan", kb)
        stamp = format_article_stamp("Mon, 17 Aug 2026 14:30:00 +0700", "VNExpress")
        self.assertIn("17/08/2026", stamp)
        self.assertIn("VNExpress", stamp)
        self.assertEqual(detect_scene_layout("Hãy chia sẻ video này cho bạn bè nhé!", "cta"), "CTA")
        self.assertNotEqual(detect_scene_layout("Hãy chia sẻ video này cho bạn bè nhé!", "explain"), "D")
        from visual_composer import HOOK_IMG_MAX_H, LAYOUT_A_IMG_MAX_H, LAYOUT_B_STAT_TOP, LAYOUT_B_LABEL_TOP
        self.assertEqual(HOOK_IMG_MAX_H, 420)
        self.assertEqual(LAYOUT_A_IMG_MAX_H, 640)
        self.assertEqual(LAYOUT_B_STAT_TOP, 360)
        self.assertEqual(LAYOUT_B_LABEL_TOP, 800)
        self.assertEqual(overlay_y(400, 40), 360)
        self.assertGreaterEqual(stack_below(800, 200, max_bottom=1400), 800)
        from visual_composer import HEADER_TOP, FOOTER_Y, PROGRESS_Y, CHANNEL_HANDLE
        self.assertGreaterEqual(HEADER_TOP, 100)
        self.assertLess(HEADER_TOP, 260)
        self.assertLess(FOOTER_Y, PROGRESS_Y)
        self.assertEqual(CHANNEL_HANDLE, "@bantingiaoduc.ai")
        from visual_composer import fit_card_text, FONT_BLACK, HOOK_CARD_MAX_H, CARD_MAX_W
        hook = "Chuẩn bị tinh thần nha các bạn, trần học phí đại học sắp có biến động mới đó!"
        h_lines, h_font, h_h = fit_card_text(
            hook, FONT_BLACK, CARD_MAX_W - 100, HOOK_CARD_MAX_H,
            start_size=78, min_size=44, pad_y=40,
        )
        joined = " ".join(h_lines)
        self.assertIn("biến động", joined)
        self.assertIn("đó", joined)
        self.assertLessEqual(h_h, HOOK_CARD_MAX_H)
        self.assertLessEqual(h_font.size, 78)

    def test_storyboard_routes_quote_to_d(self):
        script = {
            "scenes": [{
                "scene": 1,
                "purpose": "explain",
                "text": 'Bộ GDĐT cho biết: "Kỳ thi được tổ chức nghiêm túc."',
                "visuals": []
            }]
        }
        words = [{"word": w, "text": w, "start": i * 0.2, "end": (i + 1) * 0.2} for i, w in enumerate(script["scenes"][0]["text"].split())]
        sb = generate_visual_storyboard(script, words, duration=4.0)
        self.assertEqual(sb.scenes[0].layout_type, "D")


if __name__ == "__main__":
    unittest.main()
