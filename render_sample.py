import os
import sys
import json
import asyncio
import argparse
import subprocess
from datetime import datetime

# Đảm bảo UTF-8 cho Windows console
sys.stdout.reconfigure(encoding='utf-8')

from quick_test import (
    generate_tts,
    generate_segments,
    mix_audio,
    get_duration,
    create_seamless_loop,
    DEFAULT_MUSIC,
    BACKGROUND_VIDEO
)
from visual_composer import (
    generate_visual_storyboard,
    build_composed_ass,
    render_storyboard_video
)
from asset_manager import resolve_storyboard_assets

# Kịch bản mẫu phong phú đầy đủ Hook, phân cảnh Scenes, hình ảnh minh họa Image/B-roll, Stat Card và CTA
SAMPLE_SCRIPTS = {
    "y_hanoi": {
        "candidate_id": "sample_y_hanoi_2863",
        "source_title": "Bí quyết đạt 28,63 điểm vào Y Hà Nội của cặp sinh đôi",
        "source_name": "VNExpress",
        "source_url": "https://vnexpress.net/anh-em-sinh-doi-cung-dat-gan-29-diem-vao-y-ha-noi-5108416.html",
        "source_summary": "Cặp sinh đôi Bảo Minh và Anh Minh cùng đạt 28,63 điểm, thừa điểm đỗ ngành Răng Hàm Mặt, trường Đại học Y Hà Nội.",
        "hook": "Học ít nhưng vẫn đỗ Y Hà Nội với số điểm suýt soát 29 điểm, bí quyết là gì?",
        "body": "Cặp sinh đôi Bảo Minh và Anh Minh vừa xuất sắc đạt 28,63 điểm vào ngành Răng Hàm Mặt. Có hơn 320 thí sinh cùng tham gia xét tuyển đợt này và 100% đều bất ngờ vì hai bạn chỉ tự học một tiếng mỗi tối.",
        "ending": "Bạn thấy phương pháp học này thế nào? Hãy thả tim và chia sẻ ngay cho bạn bè nhé!",
        "category": "🔴 BẢN TIN GIÁO DỤC",
        "scenes": [
            {
                "scene": 1,
                "text": "Học ít nhưng vẫn đỗ Y Hà Nội với số điểm suýt soát 29 điểm, bí quyết là gì?",
                "purpose": "hook",
                "visuals": []
            },
            {
                "scene": 2,
                "text": "Cặp sinh đôi Bảo Minh và Anh Minh vừa xuất sắc đạt 28,63 điểm vào ngành Răng Hàm Mặt.",
                "purpose": "explain",
                "visuals": [
                    {
                        "type": "image",
                        "asset_query": "Đại học Y Hà Nội",
                        "position": "center",
                        "scale": 0.72,
                        "animation_in": "pop_zoom"
                    }
                ]
            },
            {
                "scene": 3,
                "text": "Có hơn 320 thí sinh cùng tham gia xét tuyển đợt này và 100% đều bất ngờ vì hai bạn chỉ tự học một tiếng mỗi tối.",
                "purpose": "emphasize_stat",
                "visuals": [
                    {
                        "type": "screenshot",
                        "asset_query": "Bản tin chính thức xét tuyển Y Hà Nội",
                        "position": "center",
                        "scale": 0.75,
                        "animation_in": "pop_zoom"
                    },
                    {
                        "type": "stat",
                        "value": "28,63 ĐIỂM",
                        "animation_in": "pop_zoom"
                    }
                ]
            },
            {
                "scene": 4,
                "text": "Bạn thấy phương pháp học này thế nào? Hãy thả tim và chia sẻ ngay cho bạn bè nhé!",
                "purpose": "cta",
                "visuals": []
            }
        ]
    },
    "tuyen_quang": {
        "candidate_id": "sample_tuyen_quang_320",
        "source_title": "Hơn 320 thí sinh chuyên Tuyên Quang thi lại môn đầu tiên",
        "source_name": "Tuổi Trẻ",
        "source_url": "https://tuoitre.vn/thi-lai-tot-nghiep-thpt-tuyen-quang.htm",
        "source_summary": "Hơn 320 thí sinh chuyên Tuyên Quang thi lại tốt nghiệp THPT trong sự giám sát nghiêm ngặt sau sự cố gian lận.",
        "hook": "Sự việc chưa từng có tại kỳ thi tốt nghiệp lần hai khiến nhiều học sinh vô cùng áp lực!",
        "body": "Hơn 320 thí sinh chuyên Tuyên Quang đã phải quay lại trường thi môn đầu tiên từ 6 giờ sáng. Khu vực thi được siết chặt với 9 trường đại học cùng cử cán bộ thanh tra đột xuất.",
        "ending": "Bạn nghĩ gì về kỳ thi đặc biệt này? Hãy bấm chia sẻ ngay cho mọi người cùng biết nhé!",
        "category": "🔴 TIN NÓNG HỌC ĐƯỜNG",
        "scenes": [
            {
                "scene": 1,
                "text": "Sự việc chưa từng có tại kỳ thi tốt nghiệp lần hai khiến nhiều học sinh vô cùng áp lực!",
                "purpose": "hook",
                "visuals": []
            },
            {
                "scene": 2,
                "text": "Hơn 320 thí sinh chuyên Tuyên Quang đã phải quay lại trường thi môn đầu tiên từ 6 giờ sáng.",
                "purpose": "explain",
                "visuals": [
                    {
                        "type": "stat",
                        "value": "320 THÍ SINH",
                        "animation_in": "pop_zoom"
                    }
                ]
            },
            {
                "scene": 3,
                "text": "Khu vực thi được siết chặt với 9 trường đại học cùng cử cán bộ thanh tra đột xuất.",
                "purpose": "context",
                "visuals": []
            },
            {
                "scene": 4,
                "text": "Bạn nghĩ gì về kỳ thi đặc biệt này? Hãy bấm chia sẻ ngay cho mọi người cùng biết nhé!",
                "purpose": "cta",
                "visuals": []
            }
        ]
    }
}

async def render_sample(script_key: str = "y_hanoi", voice_type: str = "nam", to_review: bool = False, output_file: str = "test_sample_composed.mp4"):
    script = SAMPLE_SCRIPTS.get(script_key, SAMPLE_SCRIPTS["y_hanoi"])
    print("=" * 60)
    print("🎬 RENDER VIDEO TEST KỊCH BẢN CÓ SẴN (ZERO TOKEN AI)")
    print("=" * 60)
    print(f"📖 Kịch bản: {script['source_title']}")
    print(f"🎙️ Giọng đọc: {voice_type.upper()}")
    print(f"💎 Tiêu thụ API Gemini: 0 TOKEN (Hoàn toàn miễn phí)")
    print("=" * 60)

    # Cấu hình giọng đọc
    voice_id = "vi-VN-NamMinhNeural" if voice_type == "nam" else "vi-VN-HoaiMyNeural"
    rate = "+18%"
    pitch = "-5Hz"

    # Chuẩn bị text TTS (Chèn 300ms nghỉ sau Hook)
    hook_text = script["hook"]
    body_text = script["body"]
    ending_text = script["ending"]
    tts_text = f"{hook_text} ... {body_text} {ending_text}"
    script_clean = f"{hook_text} {body_text} {ending_text}"

    # File tạm
    temp_dir = os.path.join("output", ".temp_sample")
    os.makedirs(temp_dir, exist_ok=True)
    temp_voice = os.path.join(temp_dir, "voice.mp3")
    temp_mixed = os.path.join(temp_dir, "audio_mixed.m4a")
    temp_ass = os.path.join(temp_dir, "subtitle.ass")
    temp_video = os.path.join(temp_dir, "video.mp4")

    # 1. Sinh Voice bằng Edge-TTS
    print("\n1. Đang sinh giọng đọc Edge-TTS...")
    await generate_tts(tts_text, voice_id, rate, pitch, temp_voice)

    # 2. Trộn nhạc nền
    print("\n2. Đang trộn nhạc nền Studio 44.1kHz...")
    mix_audio(temp_voice, DEFAULT_MUSIC, temp_mixed, music_volume=0.10)
    duration = get_duration(temp_mixed)

    # 3. Whisper Alignment
    print("\n3. Đang căn chỉnh phụ đề bằng Whisper Base...")
    segments = generate_segments(temp_voice, original_script=script_clean, model_size="base")

    # 4. Sinh Visual Storyboard & Ánh xạ Asset hình ảnh
    print("\n4. Đang xây dựng Visual Storyboard & Ánh xạ hình ảnh...")
    storyboard = generate_visual_storyboard(
        script_data=script,
        word_segments=segments,
        duration=duration,
        channel_handle="@GiaoDuc24h",
        category_title=script.get("category", "🔴 BẢN TIN GIÁO DỤC")
    )
    resolve_storyboard_assets(storyboard, script)
    build_composed_ass(storyboard, segments, script, temp_ass)

    # 5. Background Loop
    bg_video = BACKGROUND_VIDEO
    seamless_bg = "seamless_" + bg_video
    if not os.path.exists(seamless_bg):
        create_seamless_loop(bg_video, seamless_bg)

    # 6. Render Video FFmpeg (Bao gồm Image/B-roll overlays + Composed ASS)
    print("\n5. Đang render video hoàn chỉnh với FFmpeg...")
    render_storyboard_video(temp_mixed, temp_ass, seamless_bg, temp_video, storyboard=storyboard)

    # Đích đến
    if to_review:
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        target_dir = os.path.join("output", "pending_review", f"{now_str}_sample_{script_key}")
        os.makedirs(target_dir, exist_ok=True)
        import shutil
        shutil.move(temp_video, os.path.join(target_dir, "video.mp4"))
        shutil.copy(temp_ass, os.path.join(target_dir, "subtitle.ass"))
        shutil.copy(temp_voice, os.path.join(target_dir, "voice.mp3"))
        shutil.copy(temp_mixed, os.path.join(target_dir, "audio_mixed.m4a"))
        
        # Tạo script.json kèm visual_storyboard
        meta_script = {
            **script,
            "created_at": datetime.now().isoformat(),
            "review_status": "pending",
            "needs_review": True,
            "word_count": len(script_clean.split()),
            "estimated_duration_sec": round(duration, 1),
            "visual_storyboard": storyboard.to_dict()
        }
        with open(os.path.join(target_dir, "script.json"), "w", encoding="utf-8") as f:
            json.dump(meta_script, f, ensure_ascii=False, indent=2)

        print("\n" + "=" * 60)
        print("🎉 ĐÃ ĐƯA VIDEO TEST VÀO WEB REVIEW STUDIO THÀNH CÔNG!")
        print(f"📁 Thư mục: {target_dir}")
        print(f"🌐 Xem ngay tại: http://localhost:5000")
        print("=" * 60)
    else:
        import shutil
        shutil.copy(temp_video, output_file)
        print("\n" + "=" * 60)
        print(f"🎉 ĐÃ RENDER THÀNH CÔNG: {output_file}")
        print("=" * 60)

def main():
    parser = argparse.ArgumentParser(description="AI Short Video Factory — Test Video Renderer (Zero AI Token)")
    parser.add_argument("--script", choices=["y_hanoi", "tuyen_quang"], default="y_hanoi", help="Chọn kịch bản mẫu (mặc định: y_hanoi)")
    parser.add_argument("--voice", choices=["nam", "nu"], default="nam", help="Giọng đọc (nam/nu, mặc định: nam)")
    parser.add_argument("--to-review", action="store_true", help="Đẩy thẳng video vào hàng chờ duyệt (Web Studio)")
    parser.add_argument("--output", type=str, default="test_sample_composed.mp4", help="Đường dẫn file video đầu ra (nếu không dùng --to-review)")
    args = parser.parse_args()

    asyncio.run(render_sample(
        script_key=args.script,
        voice_type=args.voice,
        to_review=args.to_review,
        output_file=args.output
    ))

if __name__ == "__main__":
    main()
