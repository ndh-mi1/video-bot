import os
import sys
import subprocess
import asyncio
import edge_tts
import whisper
import difflib
import json

sys.stdout.reconfigure(encoding='utf-8')

SCRIPT_FILE = os.path.join("data", "current_script.json")

DEFAULT_TEXT = "Chào các bạn! Hôm nay chúng ta có tin tức giáo dục mới nhất. Bộ Giáo dục vừa công bố cấu trúc đề thi tốt nghiệp THPT năm nay với nhiều thay đổi. Các môn tự nhiên sẽ tập trung vào vận dụng thực tiễn thay vì học thuộc lòng."
BACKGROUND_VIDEO = "test_background.mp4"
DEFAULT_MUSIC = os.path.join("assets", "music", "track_daily_beetle.mp3")

VOICES = [
    {"name": "nam", "voice": "vi-VN-NamMinhNeural", "rate": "+18%", "pitch": "-5Hz"},
    {"name": "nu", "voice": "vi-VN-HoaiMyNeural", "rate": "+18%", "pitch": "-5Hz"}
]

async def generate_tts(text, voice_id, rate, pitch, output_file):
    print(f"Generating TTS for {voice_id} (rate={rate}, pitch={pitch})...")
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice_id, rate=rate, pitch=pitch)
            await communicate.save(output_file)
            print(f"Saved audio to {output_file}")
            await asyncio.sleep(1)
            return
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
            await asyncio.sleep(2)
    raise Exception(f"Failed to generate TTS for {voice_id}")

def align_script_with_whisper(original_script: str, whisper_words: list[dict]) -> list[dict]:
    original_words = original_script.split()
    whisper_texts = [w["word"].strip() for w in whisper_words]

    matcher = difflib.SequenceMatcher(None, whisper_texts, original_words)
    
    aligned = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        orig_slice = original_words[j1:j2]
        whisper_slice = whisper_words[i1:i2]

        if tag == "equal" or (tag == "replace" and len(orig_slice) == len(whisper_slice)):
            for orig_word, w_word in zip(orig_slice, whisper_slice):
                aligned.append({
                    "text": orig_word,
                    "start": w_word["start"],
                    "end": w_word["end"],
                })
        else:
            if whisper_slice and orig_slice:
                seg_start = whisper_slice[0]["start"]
                seg_end = whisper_slice[-1]["end"]
                duration = seg_end - seg_start
                step = duration / len(orig_slice)
                for idx, orig_word in enumerate(orig_slice):
                    aligned.append({
                        "text": orig_word,
                        "start": seg_start + idx * step,
                        "end": seg_start + (idx + 1) * step,
                    })

    return aligned

def split_words_into_smart_chunks(aligned_words: list[dict], max_words_per_chunk: int = 4) -> list[list[dict]]:
    """
    Chia cụm từ (chunking) thông minh:
    1. Gom các từ theo từng câu riêng biệt (ngắt theo dấu ., !, ?, ;, :).
    2. Tuyệt đối không để câu mới dính vào đuôi câu cũ.
    3. Chia đều các câu dài thành các cụm 3-4 từ cân đối, không để sót cụm 1 từ đơn lẻ.
    """
    sentence_endings = ('.', '!', '?', ';', ':', '...')
    
    # Gom từ theo từng câu
    sentences = []
    curr_sentence = []
    for w in aligned_words:
        curr_sentence.append(w)
        text = w["text"].strip()
        if any(text.endswith(p) for p in sentence_endings):
            sentences.append(curr_sentence)
            curr_sentence = []
    if curr_sentence:
        sentences.append(curr_sentence)
        
    # Chia nhỏ từng câu thành các cụm 3-4 từ cân xứng
    final_chunks = []
    for s in sentences:
        s_len = len(s)
        if s_len <= 4:
            final_chunks.append(s)
        else:
            i = 0
            while i < s_len:
                remaining = s_len - i
                if remaining <= 4:
                    final_chunks.append(s[i:])
                    break
                elif remaining == 5: # 3 + 2
                    final_chunks.append(s[i:i+3])
                    final_chunks.append(s[i+3:])
                    break
                elif remaining == 6: # 3 + 3
                    final_chunks.append(s[i:i+3])
                    final_chunks.append(s[i+3:])
                    break
                elif remaining == 7: # 4 + 3
                    final_chunks.append(s[i:i+4])
                    final_chunks.append(s[i+4:])
                    break
                else: # >= 8
                    final_chunks.append(s[i:i+4])
                    i += 4
                    
    return final_chunks

def generate_segments(audio_path: str, original_script: str, model_size: str = "base", max_words_per_chunk: int = 4) -> list[dict]:
    print(f"Loading Whisper model '{model_size}' for word-by-word alignment...")
    model = whisper.load_model(model_size)
    print(f"Transcribing {audio_path}...")
    result = model.transcribe(audio_path, language="vi", word_timestamps=True)
    
    whisper_words = []
    for seg in result["segments"]:
        for w in seg.get("words", []):
            whisper_words.append(w)
            
    aligned_words = align_script_with_whisper(original_script, whisper_words)
    
    # Chia cụm từ thông minh theo ranh giới câu
    chunks = split_words_into_smart_chunks(aligned_words, max_words_per_chunk=max_words_per_chunk)
        
    events = []
    for chunk in chunks:
        chunk_len = len(chunk)
        for i in range(chunk_len):
            w_curr = chunk[i]
            t_start = w_curr["start"]
            
            # Kéo dài mượt đến từ tiếp theo nếu khoảng cách ngắn
            if i < chunk_len - 1:
                t_end = chunk[i+1]["start"]
            else:
                t_end = w_curr["end"]
                
            # Tạo chuỗi text với từ đang đọc (thứ i) sáng rực (Vàng), các từ còn lại màu Trắng
            parts = []
            for j in range(chunk_len):
                w_text = chunk[j]["text"]
                if j == i:
                    parts.append(f"{{\\c&H0000FFFF&}}{w_text}") # Highlight Vàng nổi bật
                else:
                    parts.append(f"{{\\c&H00FFFFFF&}}{w_text}") # Trắng tinh khiết
            
            line_text = " ".join(parts)
            events.append({
                "start": t_start,
                "end": t_end,
                "text": line_text
            })
            
    return events

def format_time_ass(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass(segments: list[dict], output_path: str, hook_end_time: float = 3.0):
    print(f"Writing ASS subtitles to {output_path} (Hook animation active until {hook_end_time:.2f}s)...")
    ass_header = """[Script Info]
Title: MVP Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,VT323,100,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,8,0,2,20,20,250,1
Style: HookStyle,VT323,125,&H0000FFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,10,0,2,20,20,320,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        for seg in segments:
            start_str = format_time_ass(seg["start"])
            end_str = format_time_ass(seg["end"])
            text = seg["text"].replace("\n", " ")
            if seg["start"] < hook_end_time:
                f.write(f"Dialogue: 0,{start_str},{end_str},HookStyle,,0,0,0,,{text}\n")
            else:
                f.write(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{text}\n")

def get_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    out = subprocess.check_output(cmd).decode("utf-8").strip()
    return float(out)

def create_seamless_loop(input_file, output_file, fade_duration=1.0):
    print(f"Creating seamless loop from {input_file} to {output_file}...")
    duration = get_duration(input_file)
    mid = duration / 2.0
    offset = mid - fade_duration
    
    vf = (
        f"[0:v]trim=start={mid}:end={duration},setpts=PTS-STARTPTS[v1]; "
        f"[0:v]trim=start=0:end={mid},setpts=PTS-STARTPTS[v2]; "
        f"[v1][v2]xfade=transition=fade:duration={fade_duration}:offset={offset}[vout]"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-filter_complex", vf,
        "-map", "[vout]",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        output_file
    ]
    subprocess.run(cmd, check=True)

DEFAULT_MUSIC = os.path.join("assets", "music", "track_carefree_acoustic.mp3")

def mix_audio(voice_path, music_path, output_path, music_volume=0.10):
    """
    Trộn giọng đọc (100%) và nhạc nền (8-15%), kèm fade in 1s đầu và fade out 1s cuối.
    Nâng chất lượng âm thanh lên Stereo 44.1kHz.
    """
    duration = get_duration(voice_path)
    fade_out_start = max(0.0, duration - 1.0)
    
    filter_complex = (
        f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{duration},"
        f"volume={music_volume},"
        f"afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start}:d=1.0[music];"
        f"[0:a]volume=1.0[voice];"
        f"[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", voice_path,
        "-i", music_path,
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        output_path
    ]
    print(f"Mixing audio: Voice (100%) + Music ({int(music_volume*100)}%) -> {output_path}...")
    subprocess.run(cmd, check=True)

def render_video(audio_input, video_output, ass_file, bg_file, music_file=DEFAULT_MUSIC):
    print(f"Rendering video {video_output}...")
    safe_ass_file = ass_file.replace("\\", "/")
    
    final_audio = audio_input
    if music_file and os.path.exists(music_file):
        base_name = os.path.splitext(os.path.basename(audio_input))[0]
        mixed_audio = f"mixed_{base_name}.m4a"
        mix_audio(audio_input, music_file, mixed_audio, music_volume=0.10)
        final_audio = mixed_audio
    
    vf_arg = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={safe_ass_file}:fontsdir=."
    
    is_image = bg_file.lower().endswith((".png", ".jpg", ".jpeg"))
    input_args = ["-loop", "1", "-i", bg_file] if is_image else ["-stream_loop", "-1", "-i", bg_file]
    
    cmd = [
        "ffmpeg", "-y",
        *input_args,
        "-i", final_audio,
        "-vf", vf_arg,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        "-pix_fmt", "yuv420p",
        "-shortest",
        video_output
    ]
    
    print("FFmpeg command:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"Saved final video to {video_output}")

async def main():
    if not os.path.exists(BACKGROUND_VIDEO):
        print(f"Error: Lỗi! Cần cung cấp file video nền '{BACKGROUND_VIDEO}' để chạy.")
        return
        
    final_bg = BACKGROUND_VIDEO
    if BACKGROUND_VIDEO.lower().endswith(".mp4"):
        seamless_bg = "seamless_" + BACKGROUND_VIDEO
        if not os.path.exists(seamless_bg):
            create_seamless_loop(BACKGROUND_VIDEO, seamless_bg)
        final_bg = seamless_bg
        
    # Đọc script từ current_script.json nếu có
    hook_text = ""
    body_text = ""
    ending_text = ""
    script_text = DEFAULT_TEXT
    tts_text = DEFAULT_TEXT
    
    if os.path.exists(SCRIPT_FILE):
        try:
            with open(SCRIPT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                hook_text = data.get("hook", "").strip()
                body_text = data.get("body", "").strip()
                ending_text = data.get("ending", "").strip()
                if hook_text and body_text:
                    # Chèn 300ms nghỉ giữa Hook và Body
                    tts_text = f"{hook_text} ... {body_text} {ending_text}"
                    script_text = f"{hook_text} {body_text} {ending_text}"
                else:
                    script_text = data.get("full_script", DEFAULT_TEXT)
                    tts_text = script_text
                print(f"\n📖 Đã tải kịch bản AI từ {SCRIPT_FILE}:")
                print(f"   Hook: \"{hook_text}\"")
        except Exception as e:
            print(f"Không thể đọc {SCRIPT_FILE}: {e}")

    for v in VOICES:
        audio_file = f"test_voice_{v['name']}.mp3"
        ass_file = f"subtitle_{v['name']}.ass"
        video_file = f"output_test_{v['name']}_sub.mp4"
        
        # Luôn tạo audio mới theo kịch bản hiện tại (+18%, -5Hz, 300ms pause)
        await generate_tts(tts_text, v['voice'], v['rate'], v['pitch'], audio_file)
            
        segments = generate_segments(audio_file, original_script=script_text, model_size="base")
        
        # Xác định thời điểm kết thúc Hook để áp dụng animation
        hook_word_count = len(hook_text.split()) if hook_text else 0
        hook_end_time = 3.0
        word_counter = 0
        for seg in segments:
            words_in_seg = len(seg["text"].split())
            word_counter += words_in_seg
            if word_counter <= hook_word_count:
                hook_end_time = max(hook_end_time, seg["end"])
            elif hook_word_count > 0 and word_counter - words_in_seg < hook_word_count:
                hook_end_time = max(hook_end_time, seg["end"])
                break
        
        write_ass(segments, ass_file, hook_end_time=hook_end_time)
        render_video(audio_file, video_file, ass_file, final_bg, music_file=DEFAULT_MUSIC)

if __name__ == "__main__":
    asyncio.run(main())
