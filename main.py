import os
import sys
import subprocess
import asyncio
import json
import argparse
import time
import shutil
from datetime import datetime
from dotenv import load_dotenv

# Đảm bảo in UTF-8 không lỗi trên Windows
sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

# Import các module cốt lõi đã hoàn thiện ở M3 & M4
from fetch_news import fetch_all_news, save_candidates
from generate_script import (
    load_processed_ids,
    save_processed_id,
    select_candidate,
    generate_script_with_validation,
    save_script,
    CANDIDATES_FILE,
    PROCESSED_FILE,
    CURRENT_SCRIPT_FILE
)
from quick_test import (
    generate_tts,
    generate_segments,
    write_ass,
    create_seamless_loop,
    mix_audio,
    get_duration
)

LOCK_FILE = ".pipeline.lock"
DEFAULT_OUTPUT_DIR = os.path.join("output", "pending_review")
DEFAULT_MUSIC = os.path.join("assets", "music", "track_daily_beetle.mp3")
DEFAULT_BG = os.path.join("assets", "backgrounds", "gradient", "gradient_orange_pink_still.mp4")

VOICE_CONFIGS = {
    "nam": {"voice": "vi-VN-NamMinhNeural", "rate": "+18%", "pitch": "-5Hz"},
    "nu": {"voice": "vi-VN-HoaiMyNeural", "rate": "+18%", "pitch": "-5Hz"}
}

def _is_pid_alive(pid: int) -> bool:
    """Kiểm tra xem PID có đang thực sự chạy trên hệ điều hành hay không."""
    if pid <= 0:
        return False
    try:
        if sys.platform == "win32":
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                return False
            exit_code = ctypes.c_ulong()
            ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return exit_code.value == STILL_ACTIVE
        else:
            os.kill(pid, 0)
            return True
    except Exception:
        return False

class PipelineLock:
    """Quản lý File Lock để chống xung đột khi 2 process chạy cùng lúc, tự động gỡ lock chết."""
    def __init__(self, lock_path=LOCK_FILE):
        self.lock_path = lock_path

    def __enter__(self):
        if os.path.exists(self.lock_path):
            is_stale = False
            lock_pid = None
            lock_time_str = "không rõ"
            try:
                with open(self.lock_path, "r", encoding="utf-8") as f:
                    lock_info = json.load(f)
                lock_pid = lock_info.get("pid")
                lock_time_str = lock_info.get("timestamp", "")
                if lock_time_str:
                    lock_dt = datetime.fromisoformat(lock_time_str)
                    age_seconds = (datetime.now() - lock_dt).total_seconds()
                    # Quá 10 phút -> Lock chết
                    if age_seconds > 600:
                        is_stale = True
                if lock_pid and not _is_pid_alive(lock_pid):
                    is_stale = True
            except Exception:
                is_stale = True

            if is_stale:
                print(f"🧹 [PipelineLock] Phát hiện lock chết từ PID {lock_pid} ({lock_time_str}). Tự động gỡ lock để tiếp tục...")
                try:
                    os.remove(self.lock_path)
                except Exception:
                    pass
            else:
                print(f"⚠️ CẢNH BÁO: Pipeline đang bị khóa bởi Process PID {lock_pid} (từ lúc {lock_time_str}).")
                print(f"Nếu process cũ đã dừng bất thường, hãy xóa file '{self.lock_path}' để tiếp tục.")
                sys.exit(1)

        lock_data = {
            "pid": os.getpid(),
            "timestamp": datetime.now().isoformat()
        }
        with open(self.lock_path, "w", encoding="utf-8") as f:
            json.dump(lock_data, f)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if os.path.exists(self.lock_path):
            try:
                os.remove(self.lock_path)
            except Exception as e:
                print(f"Không thể xóa file lock: {e}")

def validate_video(video_path: str) -> bool:
    """
    Kiểm định kỹ thuật video đầu ra:
    - File tồn tại và dung lượng > 1MB
    - Thời lượng hợp lệ (> 15s)
    - Chuẩn phân giải dọc 1080x1920 (H.264)
    - Chuẩn âm thanh Stereo 44.1kHz (AAC)
    """
    if not os.path.exists(video_path):
        print(f"❌ Lỗi nghiệm thu: File video {video_path} không tồn tại.")
        return False
        
    size_mb = os.path.getsize(video_path) / (1024 * 1024)
    if size_mb < 1.0:
        print(f"❌ Lỗi nghiệm thu: Dung lượng video quá nhỏ ({size_mb:.2f} MB < 1.0 MB).")
        return False

    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=codec_name,codec_type,width,height,sample_rate,channels:format=duration",
            "-of", "json",
            video_path
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        info = json.loads(res.stdout)
        
        duration = float(info.get("format", {}).get("duration", 0))
        if duration < 15.0:
            print(f"❌ Lỗi nghiệm thu: Thời lượng video quá ngắn ({duration:.1f}s < 15s).")
            return False

        has_video = False
        has_audio = False
        for s in info.get("streams", []):
            if s.get("codec_type") == "video":
                if s.get("width") == 1080 and s.get("height") == 1920:
                    has_video = True
            elif s.get("codec_type") == "audio":
                if s.get("channels") == 2 and int(s.get("sample_rate", 0)) == 44100:
                    has_audio = True

        if not has_video:
            print("❌ Lỗi nghiệm thu: Video không đúng chuẩn kích thước 1080x1920.")
            return False
        if not has_audio:
            print("❌ Lỗi nghiệm thu: Âm thanh không đúng chuẩn Stereo 44.1kHz.")
            return False

        return True
    except Exception as e:
        print(f"❌ Lỗi khi probe video: {e}")
        return False

def render_pipeline_video(audio_mixed: str, ass_file: str, bg_file: str, output_video: str, timeout_sec: int = 180):
    """Render video hoàn chỉnh bằng FFmpeg có timeout bảo vệ."""
    safe_ass = ass_file.replace("\\", "/")
    vf_arg = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={safe_ass}:fontsdir=."
    
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", bg_file,
        "-i", audio_mixed,
        "-vf", vf_arg,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        "-pix_fmt", "yuv420p",
        "-shortest",
        output_video
    ]
    print(f"🎬 Đang render video: {output_video} (Timeout: {timeout_sec}s)...")
    subprocess.run(cmd, check=True, timeout=timeout_sec)

async def run_pipeline(args):
    print("=" * 60)
    print("🚀 KHỞI CHẠY AI SHORT VIDEO FACTORY — FULL PIPELINE ORCHESTRATOR")
    print("=" * 60)

    # 1. Quản lý nguồn tin (Content Source)
    if args.force_crawl or not os.path.exists(CANDIDATES_FILE) or os.path.getsize(CANDIDATES_FILE) == 0:
        print("\n📡 [Bước 1/6] Đang cào tin tức RSS giáo dục mới nhất...")
        candidates = fetch_all_news()
        save_candidates(candidates, CANDIDATES_FILE)
    else:
        print(f"\n📂 [Bước 1/6] Đọc danh sách tin từ {CANDIDATES_FILE}...")
        with open(CANDIDATES_FILE, "r", encoding="utf-8") as f:
            candidates = json.load(f)

    # 2. Lựa chọn bài viết (Candidate Selection)
    processed_ids = load_processed_ids(PROCESSED_FILE)
    candidate = None
    if args.candidate_id:
        print(f"\n🔍 [Bước 2/6] Tìm kiếm bài viết theo ID chỉ định: '{args.candidate_id}'...")
        for c in candidates:
            if c.get("id") == args.candidate_id:
                candidate = c
                break
        if not candidate:
            print(f"❌ Lỗi: Không tìm thấy candidate_id '{args.candidate_id}' trong {CANDIDATES_FILE}.")
            sys.exit(1)
    else:
        print(f"\n🔍 [Bước 2/6] Tự động chọn bài viết chưa xử lý ({len(processed_ids)} bài đã hoàn tất)...")
        candidate = select_candidate(candidates, processed_ids)
        if not candidate:
            print("ℹ️ Đã xử lý hết toàn bộ bài viết trong danh sách hiện tại!")
            print("👉 Hãy dùng cờ '--force-crawl' để cào thêm tin mới: python main.py --force-crawl")
            return

    print(f"📰 Đã chọn: [{candidate.get('source')}] {candidate.get('title')}")
    print(f"🔗 URL: {candidate.get('url')}")

    # 3. Sinh kịch bản AI & Kiểm duyệt (AI Script Engine)
    script_file = args.script or CURRENT_SCRIPT_FILE
    if args.skip_llm and os.path.exists(script_file):
        print(f"\n🤖 [Bước 3/6] Bỏ qua gọi Gemini, sử dụng lại kịch bản có sẵn từ {script_file}...")
        with open(script_file, "r", encoding="utf-8") as f:
            script_data = json.load(f)
            candidate["id"] = script_data.get("candidate_id", candidate["id"])
        if "word_count" not in script_data:
            wc = len(script_data.get("full_script", "").split())
            script_data["word_count"] = wc
            script_data["estimated_duration_sec"] = round(wc / 4.0, 1)
        script_data.setdefault("published_at", candidate.get("published_at", ""))
        script_data.setdefault("source_name", candidate.get("source", ""))
        from generate_script import normalize_post_meta
        normalize_post_meta(script_data, candidate)
    else:
        print("\n🤖 [Bước 3/6] Đang gọi Gemini AI sinh kịch bản TikTok chuẩn an toàn...")
        api_key = os.getenv("GEMINI_API_KEY")
        model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if not api_key:
            print("❌ Lỗi: Chưa cấu hình GEMINI_API_KEY trong file .env!")
            sys.exit(1)

        try:
            script_result = generate_script_with_validation(
                candidate, model_name, api_key, api_max_retries=2, validation_max_retries=2
            )
        except RuntimeError as e:
            print(f"❌ Dừng job do lỗi API: {e}")
            sys.exit(1)
        except ValueError as e:
            print(f"❌ {e}")
            sys.exit(1)

        # Đóng gói metadata kịch bản
        now_iso = datetime.now().isoformat()
        script_data = {
            "candidate_id": candidate["id"],
            "source_title": candidate["title"],
            "source_summary": candidate["summary"],
            "source_url": candidate["url"],
            "source_name": candidate["source"],
            "published_at": candidate.get("published_at", ""),
            "hook": script_result["hook"],
            "body": script_result["body"],
            "ending": script_result["ending"],
            "full_script": script_result["full_script"],
            "post_caption": script_result.get("post_caption", ""),
            "hashtags": script_result.get("hashtags", []),
            "scenes": script_result.get("scenes", []),
            "word_count": len(script_result["full_script"].split()),
            "estimated_duration_sec": round(len(script_result["full_script"].split()) / 4.0, 1),
            "needs_review": True,
            "created_at": now_iso
        }

    print("✅ Kịch bản AI hợp lệ:")
    print(f"   💡 Hook:   {script_data['hook']}")
    print(f"   📊 Số từ:  {script_data['word_count']} từ (~{script_data['estimated_duration_sec']}s)")
    if script_data.get("post_caption"):
        print(f"   📣 Caption: {script_data['post_caption']}")

    # 3b. Gemini Layout Director — gợi ý layout + text hiển thị (không đổi lời nói)
    if not args.skip_layout_director and script_data.get("scenes"):
        api_key = os.getenv("GEMINI_API_KEY")
        model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if api_key:
            from layout_director import apply_layout_direction, direct_layout_with_gemini
            try:
                print("\n🎬 [Bước 3b/6] Gemini Layout Director (layout + card text)...")
                direction = direct_layout_with_gemini(script_data, model_name, api_key)
                script_data = apply_layout_direction(script_data, direction)
            except Exception as e:
                print(f"⚠️ Layout Director lỗi — fallback routing code: {e}")
        else:
            print("⚠️ Bỏ qua Layout Director (thiếu GEMINI_API_KEY)")

    # Chế độ Dry-Run (chỉ sinh script, không render, không ghi processed.json)
    if args.dry_run:
        print("\n🧪 [DRY-RUN] Chế độ chạy thử nghiệm hoàn tất. Không render video và không ghi processed.json.")
        save_script(script_data, CURRENT_SCRIPT_FILE)
        return

    # 4. Chuẩn bị Thư mục Xây dựng Tạm thời (Atomic Workspace)
    run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    temp_dir = os.path.join("output", f".temp_{run_timestamp}_{candidate['id'][:8]}")
    os.makedirs(temp_dir, exist_ok=True)
    
    script_json_path = os.path.join(temp_dir, "script.json")
    voice_mp3_path = os.path.join(temp_dir, "voice.mp3")
    audio_mixed_path = os.path.join(temp_dir, "audio_mixed.m4a")
    subtitle_ass_path = os.path.join(temp_dir, "subtitle.ass")
    video_mp4_path = os.path.join(temp_dir, "video.mp4")

    # Lưu script vào thư mục tạm
    with open(script_json_path, "w", encoding="utf-8") as f:
        json.dump(script_data, f, ensure_ascii=False, indent=2)

    try:
        # 5. Xử lý Âm thanh (TTS + Nhạc nền Stereo 44.1kHz)
        print("\n🎙️ [Bước 4/6] Đang tạo giọng đọc TTS & Hòa âm nhạc nền...")
        v_cfg = VOICE_CONFIGS.get(args.voice, VOICE_CONFIGS["nam"])
        rate = args.rate if args.rate else v_cfg["rate"]
        pitch = args.pitch if args.pitch else v_cfg["pitch"]
        
        # Chèn khoảng nghỉ 300ms sau câu Hook
        tts_text = f"{script_data['hook']} ... {script_data['body']} {script_data['ending']}"
        script_clean_text = f"{script_data['hook']} {script_data['body']} {script_data['ending']}"
        
        await generate_tts(tts_text, v_cfg["voice"], rate, pitch, voice_mp3_path)
        
        # Mix nhạc nền Acoustic 10% volume, Stereo 44.1kHz
        music_file = args.music if args.music and os.path.exists(args.music) else DEFAULT_MUSIC
        mix_audio(voice_mp3_path, music_file, audio_mixed_path, music_volume=0.10)

        # 6. Đồng bộ Phụ đề & Bố cục Đồ họa (Visual Composition Engine)
        print("\n📝 [Bước 5/6] Đang sinh Visual Storyboard phân cảnh & ánh xạ hình ảnh...")
        segments = generate_segments(voice_mp3_path, original_script=script_clean_text, model_size="base")
        
        from visual_composer import generate_visual_storyboard, build_composed_ass, render_storyboard_video
        from visual_composer import CHANNEL_DISPLAY_NAME, CHANNEL_HANDLE, format_article_stamp
        from asset_manager import resolve_storyboard_assets

        audio_dur = get_duration(audio_mixed_path)
        article_stamp = format_article_stamp(script_data.get("published_at", ""), script_data.get("source_name", ""))
        storyboard = generate_visual_storyboard(
            script_data=script_data,
            word_segments=segments,
            duration=audio_dur,
            channel_handle=CHANNEL_HANDLE,
            category_title=CHANNEL_DISPLAY_NAME,
        )

        # Tìm và ánh xạ hình ảnh minh họa từ cache / bài báo
        resolve_storyboard_assets(storyboard, candidate)

        # Cập nhật visual_storyboard và scenes vào script_data
        script_data["visual_storyboard"] = storyboard.to_dict()
        script_data["scenes"] = storyboard.to_dict().get("scenes", [])

        # Lưu vết visual_storyboard.json & script.json đầy đủ trong gói sản phẩm
        storyboard_file = os.path.join(temp_dir, "visual_storyboard.json")
        with open(storyboard_file, "w", encoding="utf-8") as f:
            json.dump(storyboard.to_dict(), f, ensure_ascii=False, indent=2)

        with open(script_json_path, "w", encoding="utf-8") as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)

        build_composed_ass(storyboard, segments, script_data, subtitle_ass_path)

        # 7. Render Video & Kiểm định Chất lượng (Video Engine & Validation)
        print("\n🎥 [Bước 6/6] Đang render video hoàn chỉnh (Background + Image Overlays + Subtitles)...")
        bg_video = args.bg if args.bg and os.path.exists(args.bg) else DEFAULT_BG
        render_storyboard_video(
            audio_mixed_path, subtitle_ass_path, bg_video, video_mp4_path,
            storyboard=storyboard, timeout_sec=180,
            category_title=CHANNEL_DISPLAY_NAME,
            channel_handle=CHANNEL_HANDLE,
            article_stamp=article_stamp,
        )

        # 8. Nghiệm thu Video Đầu ra (Quality Gate)
        print("\n🔍 Đang kiểm định kỹ thuật video đầu ra (validate_video)...")
        if not validate_video(video_mp4_path):
            raise Exception("Video đầu ra không vượt qua bài kiểm tra kỹ thuật chất lượng.")

        # 9. Atomic Move vào pending_review/ & Ghi processed.json
        final_dir = os.path.join(args.output_dir, f"{run_timestamp}_{candidate['id'][:12]}")
        os.makedirs(args.output_dir, exist_ok=True)
        
        print(f"📦 Đang đóng gói sản phẩm sang: {final_dir}")
        shutil.move(temp_dir, final_dir)

        # Chỉ ghi processed.json ở bước cuối cùng sau khi move thành công (Transaction-safe)
        save_processed_id(PROCESSED_FILE, candidate["id"])
        save_script(script_data, CURRENT_SCRIPT_FILE)

        print("\n" + "=" * 60)
        print("🎉 XUẤT BẢN VIDEO THÀNH CÔNG VÀO HÀNG ĐỢI DUYỆT (PENDING REVIEW)!")
        print("=" * 60)
        print(f"📁 Thư mục lưu trữ: {final_dir}")
        print(f"🎬 Video hoàn chỉnh: {os.path.join(final_dir, 'video.mp4')}")
        print(f"📄 Kịch bản chi tiết: {os.path.join(final_dir, 'script.json')}")
        print(f"🔍 Trạng thái: CẦN DUYỆT THỦ CÔNG (needs_review: true)")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n❌ Pipeline thất bại: {e}")
        # Dọn dẹp thư mục tạm nếu có lỗi
        if os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="AI Short Video Factory — Full Pipeline Orchestrator")
    parser.add_argument("--voice", choices=["nam", "nu"], default="nam", help="Chọn giọng đọc (mặc định: nam)")
    parser.add_argument("--rate", type=str, default=None, help="Tốc độ đọc (ví dụ: +18%%)")
    parser.add_argument("--pitch", type=str, default=None, help="Cao độ giọng đọc (ví dụ: -5Hz)")
    parser.add_argument("--force-crawl", action="store_true", help="Bắt buộc cào lại RSS tin tức mới nhất")
    parser.add_argument("--dry-run", action="store_true", help="Chạy thử nghiệm sinh script (không render, không ghi processed.json)")
    parser.add_argument("--skip-llm", action="store_true", help="Bỏ qua sinh script AI, dùng lại file current_script.json để test luồng Visual")
    parser.add_argument("--skip-layout-director", action="store_true", help="Bỏ qua Gemini Layout Director (chỉ dùng routing code)")
    parser.add_argument("--script", type=str, default=None, help="Đường dẫn file kịch bản JSON dùng cùng --skip-llm (mặc định: data/current_script.json)")
    parser.add_argument("--candidate-id", type=str, default=None, help="Chỉ định candidate_id cụ thể để xử lý")
    parser.add_argument("--music", type=str, default=DEFAULT_MUSIC, help="Đường dẫn file nhạc nền")
    parser.add_argument("--bg", type=str, default=DEFAULT_BG, help="Đường dẫn video nền")
    parser.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR, help="Thư mục xuất thành phẩm")

    args = parser.parse_args()

    # Kích hoạt File Lock
    with PipelineLock():
        asyncio.run(run_pipeline(args))

if __name__ == "__main__":
    main()
