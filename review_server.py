import os
import sys
import json
import shutil
import hashlib
import threading
import subprocess
import webbrowser
import argparse
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime

# Đảm bảo UTF-8 cho Windows console
sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
PENDING_DIR = os.path.join(OUTPUT_DIR, "pending_review")
APPROVED_DIR = os.path.join(OUTPUT_DIR, "approved")
REJECTED_DIR = os.path.join(OUTPUT_DIR, "rejected")

for d in [PENDING_DIR, APPROVED_DIR, REJECTED_DIR]:
    os.makedirs(d, exist_ok=True)

# State theo dõi tiến trình tạo video ngầm
gen_state = {
    "is_running": False,
    "started_at": None,
    "last_result": None,
    "last_error": None
}
gen_lock = threading.Lock()

_AFC_NOISE = "Direct use of automatic function calling"


def extract_pipeline_error(stdout: str = "", stderr: str = "") -> str:
    """Lấy dòng lỗi thật, bỏ cảnh báo AFC của SDK Gemini trên stderr."""
    combined = "\n".join(part for part in (stdout or "", stderr or "") if part)
    lines = [ln.strip() for ln in combined.splitlines() if ln.strip() and _AFC_NOISE not in ln]
    for line in reversed(lines):
        if line.startswith("❌") or "RuntimeError" in line or "Error" in line or "Lỗi" in line:
            return line[:800]
    if lines:
        return "\n".join(lines[-8:])[:800]
    leftover = combined.replace(_AFC_NOISE, "").strip()
    return leftover[:800] if leftover else "Không rõ lỗi pipeline"

class ReviewManager:
    """Quản lý các thao tác duyệt và chuyển đổi trạng thái thư mục video."""
    
    @staticmethod
    def _scan_dir(dir_path: str, status_label: str) -> list[dict]:
        items = []
        if not os.path.exists(dir_path):
            return items

        with os.scandir(dir_path) as entries:
            for entry in entries:
                if entry.is_dir():
                    folder_name = entry.name
                    script_path = os.path.join(entry.path, "script.json")
                    video_path = os.path.join(entry.path, "video.mp4")

                    item_info = {
                        "id": folder_name,
                        "status": status_label,
                        "folder_path": entry.path,
                        "has_video": os.path.exists(video_path),
                        "created_at": None,
                        "title": folder_name,
                        "source": "Tin tức",
                        "url": None,
                        "hook": "",
                        "body": "",
                        "ending": "",
                        "post_caption": "",
                        "hashtags": [],
                        "source_summary": "",
                        "word_count": 0,
                        "estimated_duration_sec": 0,
                        "review_status": status_label,
                        "needs_review": (status_label == "pending")
                    }

                    if os.path.exists(script_path):
                        try:
                            with open(script_path, "r", encoding="utf-8") as f:
                                sdata = json.load(f)
                            item_info.update({
                                "title": sdata.get("source_title", folder_name),
                                "source": sdata.get("source_name", "Tin tức"),
                                "url": sdata.get("source_url"),
                                "hook": sdata.get("hook", ""),
                                "body": sdata.get("body", ""),
                                "ending": sdata.get("ending", ""),
                                "post_caption": sdata.get("post_caption", ""),
                                "hashtags": sdata.get("hashtags") or [],
                                "source_summary": sdata.get("source_summary", ""),
                                "word_count": sdata.get("word_count", 0),
                                "estimated_duration_sec": sdata.get("estimated_duration_sec", 0),
                                "created_at": sdata.get("created_at"),
                                "review_status": sdata.get("review_status", status_label),
                                "reviewed_at": sdata.get("reviewed_at"),
                                "reviewer_note": sdata.get("reviewer_note"),
                                "rejection_reason": sdata.get("rejection_reason"),
                                "visual_storyboard": sdata.get("visual_storyboard"),
                                "scenes": sdata.get("scenes")
                            })
                            if not item_info.get("post_caption"):
                                from generate_script import normalize_post_meta
                                normalize_post_meta(item_info, {
                                    "source": item_info.get("source"),
                                    "title": item_info.get("title"),
                                })
                                item_info["post_caption"] = item_info.get("post_caption", "")
                                item_info["hashtags"] = item_info.get("hashtags") or []
                        except Exception as e:
                            print(f"Lỗi đọc {script_path}: {e}")

                    # Ưu tiên load visual_storyboard.json trực tiếp nếu có
                    storyboard_json_path = os.path.join(entry.path, "visual_storyboard.json")
                    if os.path.exists(storyboard_json_path):
                        try:
                            with open(storyboard_json_path, "r", encoding="utf-8") as f_sb:
                                sb_data = json.load(f_sb)
                                item_info["visual_storyboard"] = sb_data
                                if "scenes" in sb_data:
                                    item_info["scenes"] = sb_data["scenes"]
                        except Exception:
                            pass

                    items.append(item_info)

        # Sắp xếp mới nhất lên đầu theo tên folder timestamp
        items.sort(key=lambda x: x["id"], reverse=True)
        return items

    @classmethod
    def get_all_items(cls) -> dict:
        pending = cls._scan_dir(PENDING_DIR, "pending")
        approved = cls._scan_dir(APPROVED_DIR, "approved")
        rejected = cls._scan_dir(REJECTED_DIR, "rejected")

        return {
            "counts": {
                "pending": len(pending),
                "approved": len(approved),
                "rejected": len(rejected)
            },
            "items": pending + approved + rejected
        }

    @classmethod
    def find_item_folder(cls, item_id: str, search_dir: str = PENDING_DIR) -> str | None:
        """Tìm folder trong search_dir theo ID chính xác hoặc khớp tiền tố/hậu tố."""
        if not os.path.exists(search_dir):
            return None

        # Khớp chính xác
        exact = os.path.join(search_dir, item_id)
        if os.path.exists(exact) and os.path.isdir(exact):
            return exact

        # Khớp mờ (fuzzy)
        with os.scandir(search_dir) as entries:
            for entry in entries:
                if entry.is_dir() and item_id in entry.name:
                    return entry.path

        return None

    @classmethod
    def approve_item(cls, item_id: str, note: str = "") -> tuple[bool, str]:
        src_folder = cls.find_item_folder(item_id, PENDING_DIR)
        if not src_folder:
            return False, f"Không tìm thấy video '{item_id}' trong hàng chờ duyệt."

        folder_name = os.path.basename(src_folder)
        dst_folder = os.path.join(APPROVED_DIR, folder_name)

        # Cập nhật script.json
        script_path = os.path.join(src_folder, "script.json")
        if os.path.exists(script_path):
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                sdata["review_status"] = "approved"
                sdata["needs_review"] = False
                sdata["reviewed_at"] = datetime.now().isoformat()
                if note:
                    sdata["reviewer_note"] = note
                with open(script_path, "w", encoding="utf-8") as f:
                    json.dump(sdata, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Lỗi cập nhật metadata: {e}")

        try:
            if os.path.exists(dst_folder):
                shutil.rmtree(dst_folder)
            shutil.move(src_folder, dst_folder)
            print(f"✅ Đã phê duyệt: {folder_name} -> {dst_folder}")
            return True, "Duyệt thành công."
        except Exception as e:
            return False, f"Lỗi di chuyển file: {e}"

    @classmethod
    def reject_item(cls, item_id: str, reason: str = "") -> tuple[bool, str]:
        src_folder = cls.find_item_folder(item_id, PENDING_DIR)
        if not src_folder:
            return False, f"Không tìm thấy video '{item_id}' trong hàng chờ duyệt."

        folder_name = os.path.basename(src_folder)
        dst_folder = os.path.join(REJECTED_DIR, folder_name)

        # Cập nhật script.json
        script_path = os.path.join(src_folder, "script.json")
        if os.path.exists(script_path):
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                sdata["review_status"] = "rejected"
                sdata["needs_review"] = False
                sdata["reviewed_at"] = datetime.now().isoformat()
                if reason:
                    sdata["rejection_reason"] = reason
                with open(script_path, "w", encoding="utf-8") as f:
                    json.dump(sdata, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Lỗi cập nhật metadata: {e}")

        try:
            if os.path.exists(dst_folder):
                shutil.rmtree(dst_folder)
            shutil.move(src_folder, dst_folder)
            print(f"🔴 Đã từ chối: {folder_name} -> {dst_folder}")
            return True, "Từ chối thành công."
        except Exception as e:
            return False, f"Lỗi di chuyển file: {e}"

    @classmethod
    def rerender_item(cls, item_id: str, payload: dict) -> tuple[bool, str, dict]:
        """
        Render lại video theo toàn bộ các scene/layout/hình ảnh/số liệu do người dùng chỉnh sửa.
        HOÀN TOÀN 0-TOKEN: Không gọi API Gemini.
        """
        src_folder = cls.find_item_folder(item_id, PENDING_DIR) or cls.find_item_folder(item_id, APPROVED_DIR)
        if not src_folder:
            return False, f"Không tìm thấy video '{item_id}'.", {}

        script_path = os.path.join(src_folder, "script.json")
        if not os.path.exists(script_path):
            return False, "Không tìm thấy script.json trong gói video.", {}

        with open(script_path, "r", encoding="utf-8") as f:
            script_data = json.load(f)

        edited_scenes = payload.get("scenes", [])
        if not edited_scenes:
            return False, "Danh sách scenes trống.", {}

        import asyncio
        from quick_test import generate_tts, mix_audio, generate_segments, get_duration
        from visual_composer import (
            VisualStoryboard, Scene, VisualElement, Position,
            build_composed_ass, render_storyboard_video, extract_real_metric_or_stat, align_scenes_with_words,
            CHANNEL_DISPLAY_NAME, CHANNEL_HANDLE, format_article_stamp,
        )
        from asset_manager import download_and_cache_image

        try:
            # 1. Cập nhật nội dung các scene
            updated_scenes_data = []
            full_text_list = []

            for idx, sc_in in enumerate(edited_scenes, 1):
                sc_text = sc_in.get("text", "").strip()
                full_text_list.append(sc_text)
                layout_type = sc_in.get("layout_type", "C")
                stat_value = sc_in.get("stat_value", "").strip()
                stat_label = sc_in.get("stat_label", "").strip()
                image_url = sc_in.get("image_url", "").strip()
                image_path = sc_in.get("image_path", "").strip()

                visuals_list = []

                # Nếu layout B hoặc có stat_value -> tạo visual stat
                if layout_type == "B" or stat_value:
                    val_display = stat_value
                    lbl_display = stat_label or "SỐ LIỆU NỔI BẬT"
                    if not val_display:
                        parsed = extract_real_metric_or_stat(sc_text)
                        if parsed:
                            val_display, lbl_display = parsed
                        else:
                            val_display = "100%"
                    visuals_list.append({
                        "id": f"scene_{idx}_stat_custom",
                        "type": "stat",
                        "value": val_display,
                        "text": lbl_display,
                        "asset_path": None
                    })

                # Nếu có ảnh URL hoặc ảnh Path từ người dùng
                local_img_path = None
                img_src_url = ""
                raw_img = (image_url or image_path or "").strip()
                if raw_img.startswith("http://") or raw_img.startswith("https://"):
                    img_src_url = raw_img
                    local_img_path = download_and_cache_image(raw_img, prefix_id=f"user_edit_{idx}")
                    # Nếu tải trực tiếp không được (ví dụ do dán link bài báo HTML), tự động trích xuất ảnh bài báo
                    if not local_img_path or not os.path.exists(local_img_path):
                        try:
                            from asset_extractor import extract_article_assets
                            cands = extract_article_assets(raw_img, source_name="User Article")
                            if cands:
                                best_c = cands[0]
                                local_img_path = download_and_cache_image(best_c["asset_url"], prefix_id=f"user_art_{idx}")
                                if local_img_path:
                                    img_src_url = best_c["asset_url"]
                        except Exception as e_ext:
                            print(f"⚠️ Không thể trích xuất ảnh từ URL bài viết {raw_img}: {e_ext}")
                elif raw_img:
                    clean_p = raw_img.replace("/", os.sep).lstrip(os.sep)
                    cand_paths = [
                        raw_img,
                        clean_p,
                        os.path.join(BASE_DIR, clean_p),
                        os.path.join(BASE_DIR, "data", clean_p),
                        os.path.join(BASE_DIR, "data", "image_cache", os.path.basename(clean_p))
                    ]
                    for cp in cand_paths:
                        if os.path.exists(cp) and os.path.isfile(cp):
                            local_img_path = cp
                            img_src_url = raw_img
                            break

                if local_img_path and os.path.exists(local_img_path):
                    norm_path = local_img_path.replace("\\", "/")
                    visuals_list.append({
                        "id": f"scene_{idx}_img_custom",
                        "type": "article_image",
                        "asset_path": norm_path,
                        "text": sc_text[:30],
                        "value": "",
                        "is_custom": True,
                        "style": {
                            "provenance": {
                                "source_type": "user_custom",
                                "source_name": "Người dùng tùy chỉnh",
                                "source_url": img_src_url,
                                "original_asset_url": img_src_url,
                                "score": 1.0,
                                "caption": f"Ảnh tùy chỉnh Scene {idx}"
                            }
                        }
                    })

                stat_dict = sc_in.get("stat_data") or {"value": stat_value, "label": stat_label}
                quote_dict = sc_in.get("quote_data") or {"quote": sc_in.get("quote_text", "").strip(), "author": sc_in.get("quote_author", "").strip()}
                comp_dict = sc_in.get("compare_data") or {
                    "left_val": sc_in.get("comp_left_val", "").strip(),
                    "left_lbl": sc_in.get("comp_left_lbl", "").strip(),
                    "right_val": sc_in.get("comp_right_val", "").strip(),
                    "right_lbl": sc_in.get("comp_right_lbl", "").strip(),
                    "title": sc_in.get("comp_title", "").strip()
                }
                steps_dict = sc_in.get("steps_data") or {}
                list_dict = sc_in.get("list_data") or {}
                rank_dict = sc_in.get("rank_data") or {}
                note_dict = sc_in.get("note_data") or {}
                place_dict = sc_in.get("place_data") or {}

                updated_scenes_data.append({
                    "scene": idx,
                    "purpose": sc_in.get("purpose", "hook" if idx == 1 else ("cta" if idx == len(edited_scenes) else "explain")),
                    "text": sc_text,
                    "card_text": sc_in.get("card_text", "").strip(),
                    "stat_data": stat_dict,
                    "quote_data": quote_dict,
                    "compare_data": comp_dict,
                    "steps_data": steps_dict,
                    "list_data": list_dict,
                    "rank_data": rank_dict,
                    "note_data": note_dict,
                    "place_data": place_dict,
                    "layout_type": layout_type,
                    "enable_image": sc_in.get("enable_image", True),
                    "visuals": visuals_list,
                    "stat_value": stat_value,
                    "stat_label": stat_label
                })

            # 2. Tạo folder mới trong hàng chờ duyệt (pending_review)
            new_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            hash_part = item_id.split('_')[-1] if '_' in item_id else hashlib.md5(new_timestamp.encode()).hexdigest()[:12]
            new_item_id = f"{new_timestamp}_{hash_part}"
            new_folder = os.path.join(PENDING_DIR, new_item_id)
            os.makedirs(new_folder, exist_ok=True)

            # Copy meta.json nếu có
            src_meta = os.path.join(src_folder, "meta.json")
            if os.path.exists(src_meta):
                try:
                    shutil.copy2(src_meta, os.path.join(new_folder, "meta.json"))
                except Exception:
                    pass

            # Copy các ảnh tĩnh đã tải trong folder cũ sang folder mới
            if os.path.exists(src_folder):
                for f_name in os.listdir(src_folder):
                    if f_name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and not f_name.startswith('s'):
                        try:
                            shutil.copy2(os.path.join(src_folder, f_name), os.path.join(new_folder, f_name))
                        except Exception:
                            pass

            # 3. Xử lý Audio / Voice
            voice_mp3_path = os.path.join(new_folder, "voice.mp3")
            audio_mixed_path = os.path.join(new_folder, "audio_mixed.m4a")
            subtitle_ass_path = os.path.join(new_folder, "subtitle.ass")
            video_mp4_path = os.path.join(new_folder, "video.mp4")
            bg_video = os.path.join(BASE_DIR, "assets", "backgrounds", "gradient", "gradient_orange_pink_animated.mp4")
            if not os.path.exists(bg_video):
                bg_video = os.path.join(BASE_DIR, "assets", "backgrounds", "test_background.mp4")

            src_voice_mp3 = os.path.join(src_folder, "voice.mp3")
            src_audio_mixed = os.path.join(src_folder, "audio_mixed.m4a")

            old_full_script = script_data.get("full_script", "")
            new_full_script = " ".join(full_text_list)
            
            need_new_audio = (new_full_script.strip() != old_full_script.strip()) or (not os.path.exists(src_voice_mp3))

            if need_new_audio:
                print(f"🎙️ [Re-render] Cập nhật giọng đọc TTS cho phiên bản mới {new_item_id}...")
                hook_text = updated_scenes_data[0]["text"] if updated_scenes_data else ""
                body_text = " ".join([s["text"] for s in updated_scenes_data[1:-1]]) if len(updated_scenes_data) > 2 else ""
                ending_text = updated_scenes_data[-1]["text"] if len(updated_scenes_data) > 1 else ""
                tts_text = f"{hook_text} ... {body_text} {ending_text}".strip()
                
                v_cfg = VOICE_CONFIGS.get("nam", {"voice": "vi-VN-NamMinhNeural", "rate": "+18%", "pitch": "-5Hz"})
                asyncio.run(generate_tts(tts_text, v_cfg["voice"], v_cfg["rate"], v_cfg["pitch"], voice_mp3_path))
                
                default_music = os.path.join(BASE_DIR, "assets", "music", "track_daily_beetle.mp3")
                if not os.path.exists(default_music):
                    # Fallback tìm bài bất kỳ trong assets/music
                    music_dir = os.path.join(BASE_DIR, "assets", "music")
                    if os.path.exists(music_dir) and os.listdir(music_dir):
                        default_music = os.path.join(music_dir, os.listdir(music_dir)[0])
                mix_audio(voice_mp3_path, default_music, audio_mixed_path, music_volume=0.10)
            else:
                if os.path.exists(src_voice_mp3):
                    shutil.copy2(src_voice_mp3, voice_mp3_path)
                if os.path.exists(src_audio_mixed):
                    shutil.copy2(src_audio_mixed, audio_mixed_path)
                elif os.path.exists(voice_mp3_path):
                    default_music = os.path.join(BASE_DIR, "assets", "music", "track_daily_beetle.mp3")
                    mix_audio(voice_mp3_path, default_music, audio_mixed_path, music_volume=0.10)

            # 4. Tạo word segments
            segments = generate_segments(voice_mp3_path, original_script=new_full_script, model_size="base")
            audio_dur = get_duration(audio_mixed_path) if os.path.exists(audio_mixed_path) else 18.0

            # 5. Tạo Visual Storyboard
            storyboard = VisualStoryboard(duration=audio_dur)
            aligned_scenes = align_scenes_with_words(updated_scenes_data, segments, audio_dur)
            storyboard.scenes = aligned_scenes

            for i, sc in enumerate(storyboard.scenes):
                if i < len(updated_scenes_data):
                    user_sc = updated_scenes_data[i]
                    sc.layout_type = user_sc["layout_type"]
                    sc.card_text = user_sc.get("card_text", "")
                    sc.stat_data = user_sc.get("stat_data", {})
                    sc.quote_data = user_sc.get("quote_data", {})
                    sc.compare_data = user_sc.get("compare_data", {})
                    sc.steps_data = user_sc.get("steps_data", {})
                    sc.list_data = user_sc.get("list_data", {})
                    sc.rank_data = user_sc.get("rank_data", {})
                    sc.note_data = user_sc.get("note_data", {})
                    sc.place_data = user_sc.get("place_data", {})
                    sc.enable_image = user_sc.get("enable_image", True)
                    vis_objs = []
                    for v_dict in user_sc.get("visuals", []):
                        vis_objs.append(VisualElement(
                            id=v_dict.get("id", f"scene_{sc.scene}_vis"),
                            type=v_dict.get("type", "image"),
                            asset_path=v_dict.get("asset_path"),
                            value=v_dict.get("value", ""),
                            text=v_dict.get("text", ""),
                            style=v_dict.get("style", {})
                        ))
                    # Gán trực tiếp visuals theo đúng can thiệp của user
                    sc.visuals = vis_objs
                    if not sc.enable_image:
                        sc.visuals = [v for v in sc.visuals if v.type == "stat"]

            # 5.5. Cập nhật danh sách candidates để hiển thị trên Web UI (không can thiệp vào visuals của user)
            from asset_manager import get_ranked_candidates_for_scene, extract_article_assets
            candidate_info = {
                "url": script_data.get("source_url") or script_data.get("url"),
                "source": script_data.get("source_name") or script_data.get("source"),
                "title": script_data.get("source_title") or script_data.get("title")
            }
            art_candidates = []
            if candidate_info.get("url"):
                try:
                    art_candidates = extract_article_assets(candidate_info["url"], source_name=candidate_info.get("source", "Báo chí"))
                except Exception:
                    art_candidates = []

            for sc in storyboard.scenes:
                try:
                    sc.candidates = get_ranked_candidates_for_scene(
                        scene_text=sc.text,
                        article_candidates=art_candidates,
                        entities=getattr(sc, "entities", []),
                        visual_intent=getattr(sc, "visual_intent", "identify_entity"),
                        asset_query=sc.text,
                        article_meta=candidate_info
                    )
                except Exception:
                    pass

            # 6. Biên dịch ASS Subtitles
            build_composed_ass(storyboard, segments, script_data, subtitle_ass_path)

            # 7. Render Video qua FFmpeg
            print(f"🎬 [Re-render] Đang render video mới {new_item_id} (0 token Gemini)...")
            stamp = format_article_stamp(script_data.get("published_at", ""), script_data.get("source_name", ""))
            render_storyboard_video(
                audio_mixed_path, subtitle_ass_path, bg_video, video_mp4_path,
                storyboard=storyboard, timeout_sec=180,
                category_title=CHANNEL_DISPLAY_NAME,
                channel_handle=CHANNEL_HANDLE,
                article_stamp=stamp,
            )

            # 8. Lưu script.json và visual_storyboard.json vào folder mới
            script_data["id"] = new_item_id
            script_data["parent_id"] = item_id
            script_data["full_script"] = new_full_script
            script_data["hook"] = updated_scenes_data[0]["text"] if updated_scenes_data else ""
            script_data["body"] = " ".join([s["text"] for s in updated_scenes_data[1:-1]]) if len(updated_scenes_data) > 2 else ""
            script_data["ending"] = updated_scenes_data[-1]["text"] if len(updated_scenes_data) > 1 else ""
            script_data["word_count"] = len(new_full_script.split())
            script_data["estimated_duration_sec"] = round(audio_dur, 1)
            script_data["visual_storyboard"] = storyboard.to_dict()
            script_data["scenes"] = storyboard.to_dict().get("scenes", [])
            script_data["created_at"] = datetime.now().isoformat()
            script_data["updated_at"] = datetime.now().isoformat()

            storyboard_json_path = os.path.join(new_folder, "visual_storyboard.json")
            with open(storyboard_json_path, "w", encoding="utf-8") as f:
                json.dump(storyboard.to_dict(), f, ensure_ascii=False, indent=2)

            new_script_path = os.path.join(new_folder, "script.json")
            with open(new_script_path, "w", encoding="utf-8") as f:
                json.dump(script_data, f, ensure_ascii=False, indent=2)

            print(f"✅ [Re-render] Hoàn tất tạo video mới trong hàng chờ duyệt: {new_item_id}!")
            return True, f"Đã tạo phiên bản video mới: {new_item_id}", {"id": new_item_id, "new_item_id": new_item_id, "parent_id": item_id, "script": script_data}
        except Exception as e:
            print(f"❌ [Re-render] Lỗi trong quá trình render: {e}")
            import traceback
            traceback.print_exc()
            return False, f"Lỗi re-render: {e}", {}

def background_generate_worker():
    """Chạy main.py trong background thread."""
    global gen_state
    with gen_lock:
        gen_state["is_running"] = True
        gen_state["started_at"] = datetime.now().isoformat()
        gen_state["last_result"] = None
        gen_state["last_error"] = None

    try:
        print("\n🚀 [API Generate] Bắt đầu chạy main.py tạo video mới...")
        venv_python = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")
        if not os.path.exists(venv_python):
            venv_python = sys.executable # Fallback
        cmd = [venv_python, "main.py"]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=360, cwd=BASE_DIR)
        
        with gen_lock:
            gen_state["is_running"] = False
            if res.returncode == 0:
                gen_state["last_result"] = "success"
                print("🎉 [API Generate] Tạo video mới thành công!")
            else:
                gen_state["last_result"] = "error"
                gen_state["last_error"] = extract_pipeline_error(res.stdout, res.stderr)
                print(f"❌ [API Generate] Lỗi khi tạo video: {gen_state['last_error']}")
    except Exception as e:
        with gen_lock:
            gen_state["is_running"] = False
            gen_state["last_result"] = "error"
            gen_state["last_error"] = str(e)
            print(f"❌ [API Generate] Ngoại lệ: {e}")

class ReviewRequestHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler phục vụ Web App và Streaming Media."""

    def log_message(self, format, *args):
        # Giảm bớt log rác polling trên console
        if args and isinstance(args[0], str):
            if "/api/generate/status" in args[0] or "/api/items" in args[0]:
                return
        super().log_message(format, *args)

    def _send_json(self, data: dict, status_code: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1. API: Lấy danh sách items
        if path == "/api/items":
            data = ReviewManager.get_all_items()
            self._send_json(data)
            return

        # 2. API: Lấy trạng thái generate
        if path == "/api/generate/status":
            with gen_lock:
                self._send_json(gen_state)
            return

        # 2.5. API: Bóc tách ảnh từ URL bài báo hoặc URL ảnh: /api/resolve_image?url=...
        if path == "/api/resolve_image":
            query = parse_qs(parsed.query)
            target_url = query.get("url", [""])[0].strip()
            if not target_url:
                self._send_json({"error": "Thiếu tham số url"}, 400)
                return
            
            from asset_manager import download_and_cache_image
            from asset_extractor import extract_article_assets
            
            # Nếu là link bài báo
            if target_url.endswith(".html") or any(dom in target_url for dom in ["vnexpress.net", "dantri.com.vn", "tuoitre.vn", "vietnamnet.vn", "thanhnien.vn"]):
                candidates = extract_article_assets(target_url)
                if candidates:
                    real_img_url = candidates[0].get("asset_url", "")
                    cached_path = download_and_cache_image(real_img_url, prefix_id="user_resolve")
                    self._send_json({
                        "success": True,
                        "is_article": True,
                        "resolved_url": real_img_url,
                        "local_path": cached_path,
                        "candidates": candidates
                    })
                    return
            
            # Thử download trực tiếp như một ảnh
            cached_path = download_and_cache_image(target_url, prefix_id="user_resolve")
            if cached_path:
                self._send_json({
                    "success": True,
                    "is_article": False,
                    "resolved_url": target_url,
                    "local_path": cached_path
                })
            else:
                self._send_json({
                    "success": False,
                    "error": "Không thể tải hoặc trích xuất ảnh từ URL này."
                }, 400)
            return

        # 3. Media Streaming: /media/<status>/<id>/<filename>
        if path.startswith("/media/"):
            self._serve_media(path[len("/media/"):])
            return

        # 4. Static Files
        if path == "/" or path == "/index.html":
            self._serve_static_file(os.path.join(WEB_DIR, "index.html"), "text/html; charset=utf-8")
            return
        elif path == "/style.css":
            self._serve_static_file(os.path.join(WEB_DIR, "style.css"), "text/css; charset=utf-8")
            return
        elif path == "/app.js":
            self._serve_static_file(os.path.join(WEB_DIR, "app.js"), "application/javascript; charset=utf-8")
            return

        # 5. Phục vụ ảnh và asset tĩnh: /data/*, /assets/*, /output/*
        for prefix, base_folder in [("/data/", "data"), ("/assets/", "assets"), ("/output/", "output")]:
            if path.startswith(prefix):
                rel_path = path[len(prefix):].replace("/", os.sep)
                abs_file = os.path.join(BASE_DIR, base_folder, rel_path)
                if os.path.exists(abs_file) and os.path.isfile(abs_file):
                    mime, _ = mimetypes.guess_type(abs_file)
                    self._serve_static_file(abs_file, mime or "application/octet-stream")
                    return

        if path.startswith("/api/"):
            self._send_json({"error": f"API endpoint '{path}' không tồn tại"}, 404)
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # Đọc request body JSON
        content_length = int(self.headers.get("Content-Length", 0))
        body_data = {}
        if content_length > 0:
            raw_body = self.rfile.read(content_length).decode("utf-8")
            try:
                body_data = json.loads(raw_body)
            except Exception:
                pass

        # API: Approve
        if path.startswith("/api/items/") and path.endswith("/approve"):
            parts = path.split("/")
            item_id = parts[3]
            note = body_data.get("note", "")
            success, msg = ReviewManager.approve_item(item_id, note)
            if success:
                self._send_json({"success": True, "message": msg})
            else:
                self._send_json({"error": msg}, 400)
            return

        # API: Reject
        if path.startswith("/api/items/") and path.endswith("/reject"):
            parts = path.split("/")
            item_id = parts[3]
            reason = body_data.get("reason", "")
            success, msg = ReviewManager.reject_item(item_id, reason)
            if success:
                self._send_json({"success": True, "message": msg})
            else:
                self._send_json({"error": msg}, 400)
            return

        # API: Re-render (0-Token)
        if path.startswith("/api/items/") and path.endswith("/rerender"):
            parts = path.split("/")
            item_id = parts[3]
            success, msg, updated_item = ReviewManager.rerender_item(item_id, body_data)
            if success:
                self._send_json({"success": True, "message": msg, "item": updated_item})
            else:
                self._send_json({"error": msg}, 400)
            return

        # API: Kích hoạt tạo video mới
        if path == "/api/generate":
            with gen_lock:
                if gen_state["is_running"]:
                    self._send_json({"error": "Tiến trình tạo video đang chạy. Vui lòng chờ."}, 409)
                    return
            t = threading.Thread(target=background_generate_worker, daemon=True)
            t.start()
            self._send_json({"success": True, "message": "Đã khởi động tiến trình tạo video mới."})
            return

        if path.startswith("/api/"):
            self._send_json({"error": f"API endpoint '{path}' không tồn tại hoặc sai phương thức"}, 404)
            return

        self.send_error(404, "Not Found")

    def _serve_static_file(self, file_path: str, content_type: str):
        if not os.path.exists(file_path):
            self.send_error(404, "Static file not found")
            return
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Error reading file: {e}")

    def _serve_media(self, relative_path: str):
        """Phục vụ file media với hỗ trợ HTTP Range 206 để tua video mượt mà."""
        rel_path_unquoted = unquote(relative_path)
        parts = rel_path_unquoted.split("/", 2)
        if len(parts) < 3:
            self.send_error(400, "Bad media path format")
            return

        status_type, item_id, file_name = parts
        dir_map = {
            "pending": PENDING_DIR,
            "approved": APPROVED_DIR,
            "rejected": REJECTED_DIR
        }
        base_target_dir = dir_map.get(status_type, PENDING_DIR)
        
        target_folder = ReviewManager.find_item_folder(item_id, base_target_dir)
        if not target_folder:
            self.send_error(404, "Item folder not found")
            return

        target_file = os.path.join(target_folder, file_name)
        if not os.path.exists(target_file):
            self.send_error(404, f"File '{file_name}' not found")
            return

        file_size = os.path.getsize(target_file)
        content_type = "application/octet-stream"
        if file_name.endswith(".mp4"):
            content_type = "video/mp4"
        elif file_name.endswith(".mp3"):
            content_type = "audio/mpeg"
        elif file_name.endswith(".m4a"):
            content_type = "audio/mp4"
        elif file_name.endswith(".json"):
            content_type = "application/json; charset=utf-8"
        elif file_name.endswith(".ass") or file_name.endswith(".txt"):
            content_type = "text/plain; charset=utf-8"

        range_header = self.headers.get("Range")
        if range_header:
            # Parse Range: bytes=start-end
            try:
                bytes_range = range_header.strip().replace("bytes=", "").split("-")
                start = int(bytes_range[0]) if bytes_range[0] else 0
                end = int(bytes_range[1]) if len(bytes_range) > 1 and bytes_range[1] else file_size - 1
                end = min(end, file_size - 1)
                chunk_len = end - start + 1

                self.send_response(206)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(chunk_len))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()

                with open(target_file, "rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(chunk_len))
            except Exception as e:
                self.send_error(500, f"Range streaming error: {e}")
        else:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(file_size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with open(target_file, "rb") as f:
                shutil.copyfileobj(f, self.wfile)

def start_server(port: int = 5000, open_browser: bool = True):
    server_address = ("", port)
    httpd = HTTPServer(server_address, ReviewRequestHandler)
    url = f"http://localhost:{port}"
    
    print("=" * 60)
    print(f"🎬 AI SHORT VIDEO FACTORY — REVIEW STUDIO ĐANG CHẠY!")
    print(f"🌐 Địa chỉ truy cập: {url}")
    print("=" * 60)
    print("💡 Nhấn Ctrl + C trong terminal để dừng máy chủ.")
    
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Đang dừng Review Studio...")
        httpd.server_close()

def main():
    parser = argparse.ArgumentParser(description="AI Short Video Factory — Review Studio Web Server")
    parser.add_argument("--port", type=int, default=5000, help="Cổng máy chủ (mặc định: 5000)")
    parser.add_argument("--no-open", action="store_true", help="Không tự động mở trình duyệt")
    args = parser.parse_args()

    start_server(port=args.port, open_browser=not args.no_open)

if __name__ == "__main__":
    main()
