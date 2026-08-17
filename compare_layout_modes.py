"""
So sánh 2 cách chọn layout từ cùng 1 kịch bản:
  1) code  — detect_scene_layout() (regex/heuristic)
  2) gemini — Gemini Layout Director gợi ý layout + text hiển thị

Dùng chung TTS + audio + timing → chỉ khác bố cục slide.
"""
import argparse
import asyncio
import copy
import json
import os
import sys
from datetime import datetime

from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

DEFAULT_SCRIPT = os.path.join("data", "current_script.json")
DEFAULT_BG = os.path.join("assets", "backgrounds", "gradient", "gradient_orange_pink.png")
DEFAULT_MUSIC = os.path.join("assets", "music", "track_daily_beetle.mp3")
OUTPUT_ROOT = os.path.join("output", "compare_layout")


def load_script(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def script_to_candidate(script_data: dict) -> dict:
    return {
        "id": script_data.get("candidate_id", "compare_test"),
        "title": script_data.get("source_title", ""),
        "summary": script_data.get("source_summary", ""),
        "source": script_data.get("source_name", ""),
        "url": script_data.get("source_url", ""),
        "published_at": script_data.get("published_at", ""),
    }


def base_script_for_compare(script_data: dict) -> dict:
    """Giữ lời nói + cấu trúc scene, bỏ layout cũ."""
    from layout_director import strip_layout_hints

    base = strip_layout_hints(script_data)
    # Chỉ giữ metadata cần render
    keep = {
        "candidate_id", "source_title", "source_summary", "source_url", "source_name",
        "published_at", "hook", "body", "ending", "full_script", "scenes",
        "word_count", "estimated_duration_sec",
    }
    return {k: base[k] for k in keep if k in base}


async def prepare_shared_audio(script_data: dict, work_dir: str) -> tuple[str, str, list, float]:
    from quick_test import generate_tts, generate_segments, mix_audio, get_duration

    os.makedirs(work_dir, exist_ok=True)
    voice_path = os.path.join(work_dir, "voice.mp3")
    audio_path = os.path.join(work_dir, "audio_mixed.m4a")

    tts_text = f"{script_data['hook']} ... {script_data['body']} {script_data['ending']}"
    clean_text = f"{script_data['hook']} {script_data['body']} {script_data['ending']}"

    print("\n🎙️ Tạo TTS dùng chung cho cả 2 video...")
    await generate_tts(tts_text, "vi-VN-NamMinhNeural", "+18%", "-5Hz", voice_path)

    music = DEFAULT_MUSIC if os.path.exists(DEFAULT_MUSIC) else voice_path
    mix_audio(voice_path, music, audio_path, music_volume=0.10 if os.path.exists(DEFAULT_MUSIC) else 0.0)

    segments = generate_segments(voice_path, original_script=clean_text, model_size="base")
    duration = get_duration(audio_path)
    print(f"   ⏱️ Thời lượng audio: {duration:.1f}s | {len(segments)} segment phụ đề")
    return audio_path, clean_text, segments, duration


def build_storyboard(script_data: dict, segments: list, duration: float, candidate: dict):
    from asset_manager import resolve_storyboard_assets
    from visual_composer import (
        CHANNEL_DISPLAY_NAME,
        CHANNEL_HANDLE,
        build_composed_ass,
        generate_visual_storyboard,
        render_storyboard_video,
        format_article_stamp,
    )

    storyboard = generate_visual_storyboard(
        script_data=script_data,
        word_segments=segments,
        duration=duration,
        channel_handle=CHANNEL_HANDLE,
        category_title=CHANNEL_DISPLAY_NAME,
    )
    resolve_storyboard_assets(storyboard, candidate)
    return storyboard, build_composed_ass, render_storyboard_video, format_article_stamp


async def render_variant(
    label: str,
    script_data: dict,
    segments: list,
    duration: float,
    audio_path: str,
    candidate: dict,
    out_dir: str,
):
    from layout_director import scenes_layout_summary
    from visual_composer import CHANNEL_DISPLAY_NAME, CHANNEL_HANDLE

    os.makedirs(out_dir, exist_ok=True)
    ass_path = os.path.join(out_dir, "subtitle.ass")
    video_path = os.path.join(out_dir, "video.mp4")
    script_path = os.path.join(out_dir, "script.json")
    storyboard_path = os.path.join(out_dir, "visual_storyboard.json")

    storyboard, build_composed_ass, render_storyboard_video, format_article_stamp = build_storyboard(
        script_data, segments, duration, candidate
    )

    build_composed_ass(storyboard, segments, script_data, ass_path)

    stamp = format_article_stamp(script_data.get("published_at", ""), script_data.get("source_name", ""))
    bg = DEFAULT_BG if os.path.exists(DEFAULT_BG) else None

    print(f"\n🎥 Render [{label}] → {video_path}")
    render_storyboard_video(
        audio_path,
        ass_path,
        bg or "",
        video_path,
        storyboard=storyboard,
        timeout_sec=240,
        category_title=CHANNEL_DISPLAY_NAME,
        channel_handle=CHANNEL_HANDLE,
        article_stamp=stamp,
    )

    script_out = copy.deepcopy(script_data)
    script_out["visual_storyboard"] = storyboard.to_dict()
    script_out["scenes"] = storyboard.to_dict().get("scenes", [])

    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(script_out, f, ensure_ascii=False, indent=2)
    with open(storyboard_path, "w", encoding="utf-8") as f:
        json.dump(storyboard.to_dict(), f, ensure_ascii=False, indent=2)

    summary = scenes_layout_summary(storyboard)
    total_imgs = sum(r["image_count"] for r in summary)
    print(f"   📐 Layout [{label}]: {' → '.join(r['layout_type'] for r in summary)} | 🖼️ {total_imgs} ảnh")
    for row in summary:
        ct = f' | card="{row["card_text"]}"' if row["card_text"] else ""
        imgs = f" | {row['image_count']} ảnh" if row["image_count"] else ""
        print(f"      S{row['scene']} {row['layout_type']}{ct}{imgs}")

    return video_path, summary


async def main():
    parser = argparse.ArgumentParser(description="So sánh layout Code vs Gemini Director")
    parser.add_argument("--script", default=DEFAULT_SCRIPT, help="Đường dẫn script JSON")
    parser.add_argument("--skip-gemini", action="store_true", help="Chỉ render code path (offline)")
    args = parser.parse_args()

    if not os.path.exists(args.script):
        print(f"❌ Không tìm thấy script: {args.script}")
        sys.exit(1)

    raw = load_script(args.script)
    base = base_script_for_compare(raw)
    candidate = script_to_candidate(raw)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_dir = os.path.join(OUTPUT_ROOT, ts)
    os.makedirs(work_dir, exist_ok=True)

    print(f"📄 Kịch bản: {base.get('source_title', '')[:60]}...")
    print(f"   Scenes: {len(base.get('scenes', []))} | {base.get('word_count', '?')} từ")

    audio_path, _, segments, duration = await prepare_shared_audio(base, work_dir)

    results = {}

    # --- Cách 1: Code routing ---
    script_code = copy.deepcopy(base)
    script_code["layout_source"] = "code_detect"
    video_code, summary_code = await render_variant(
        "CODE", script_code, segments, duration, audio_path, candidate,
        os.path.join(work_dir, "code_layout"),
    )
    results["code"] = {"video": video_code, "layouts": summary_code}

    # --- Cách 2: Gemini Director ---
    if not args.skip_gemini:
        api_key = os.getenv("GEMINI_API_KEY")
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if not api_key:
            print("❌ Thiếu GEMINI_API_KEY — bỏ qua nhánh Gemini")
        else:
            from layout_director import apply_layout_direction, direct_layout_with_gemini

            direction = direct_layout_with_gemini(base, model, api_key)
            dir_path = os.path.join(work_dir, "gemini_direction.json")
            with open(dir_path, "w", encoding="utf-8") as f:
                json.dump(direction, f, ensure_ascii=False, indent=2)

            script_gemini = apply_layout_direction(base, direction)
            video_gemini, summary_gemini = await render_variant(
                "GEMINI", script_gemini, segments, duration, audio_path, candidate,
                os.path.join(work_dir, "gemini_layout"),
            )
            results["gemini"] = {"video": video_gemini, "layouts": summary_gemini, "direction": dir_path}

    manifest = {
        "created_at": datetime.now().isoformat(),
        "source_script": args.script,
        "title": base.get("source_title"),
        "shared_audio": audio_path,
        "results": results,
    }
    manifest_path = os.path.join(work_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print("✅ HOÀN TẤT SO SÁNH LAYOUT")
    print(f"📁 Thư mục: {work_dir}")
    if "code" in results:
        print(f"   🔧 Code routing : {results['code']['video']}")
    if "gemini" in results:
        print(f"   🎬 Gemini director: {results['gemini']['video']}")
    print(f"   📋 Manifest: {manifest_path}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
