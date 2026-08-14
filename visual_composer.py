import os
import sys
import re
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any

# Đảm bảo UTF-8 cho Windows console
sys.stdout.reconfigure(encoding='utf-8')

@dataclass
class Position:
    x: int = 540
    y: int = 800
    align: str = "center" # "center", "center_right", "center_left", "top_center", "bottom_center"

@dataclass
class VisualElement:
    id: str
    type: str # "image", "screenshot", "logo", "illustration", "icon", "stat", "badge", "hook_card", "progress_bar", "watermark"
    asset_query: str = ""
    asset_path: Optional[str] = None
    text: str = ""
    value: str = ""
    start: float = 0.0
    end: float = 0.0
    position: Position = field(default_factory=Position)
    scale: float = 0.70
    animation_in: str = "pop_zoom" # "fade_in", "slide_in_right", "slide_in_left", "slide_up", "pop_zoom", "scale_in"
    animation_out: str = "fade" # "fade_out", "slide_out"
    layer: int = 3
    style: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Scene:
    scene: int
    start: float = 0.0
    end: float = 0.0
    purpose: str = "explain" # "hook", "explain", "emphasize_stat", "context", "cta"
    visual_intent: str = "identify_entity" # "identify_entity", "show_person", "show_document", "show_number", "show_chart", "show_event", "show_source", "emphasize_claim", "no_visual_needed"
    entities: List[str] = field(default_factory=list)
    text: str = ""
    visuals: List[VisualElement] = field(default_factory=list)

@dataclass
class VisualStoryboard:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    duration: float = 0.0
    scenes: List[Scene] = field(default_factory=list)
    elements: List[VisualElement] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "duration": self.duration,
            "scenes": [
                {
                    "scene": s.scene,
                    "start": s.start,
                    "end": s.end,
                    "purpose": s.purpose,
                    "visual_intent": s.visual_intent,
                    "entities": s.entities,
                    "text": s.text,
                    "visuals": [asdict(v) for v in s.visuals]
                }
                for s in self.scenes
            ],
            "elements": [asdict(e) for e in self.elements]
        }

# Alias cho backward compatibility
VisualPlan = VisualStoryboard

def format_time_ass(seconds: float) -> str:
    """Định dạng giây sang chuẩn timecode ASS: H:MM:SS.CC"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def extract_stat_highlights(script_data: dict, word_segments: list[dict], hook_end_time: float = 3.5) -> list[dict]:
    """
    Trích xuất các con số/thống kê quan trọng trong body kịch bản và ánh xạ với timecode của Whisper.
    Đảm bảo không đè lên Hook ở đầu video.
    """
    body_text = script_data.get("body", "")
    if not body_text:
        return []

    stat_patterns = [
        r'(\d+[\.,]\d+\s*(?:điểm)?)',
        r'(\d+\s*(?:thí sinh|học sinh|người|trường|môn|tiếng|phút|giờ))',
        r'(\d+%)'
    ]

    found_matches = []
    for pat in stat_patterns:
        for m in re.finditer(pat, body_text, re.IGNORECASE):
            raw_val = m.group(1).strip()
            if len(raw_val) >= 2:
                found_matches.append({
                    "raw": raw_val,
                    "clean": raw_val.upper()
                })

    if not found_matches:
        return []

    stat_elements = []
    for match in found_matches:
        first_token = match["clean"].lower().split()[0].strip(".,!?\"'")
        for w in word_segments:
            w_text = w.get("text", "").lower()
            if first_token in w_text:
                t_start = w["start"]
                t_end = min(t_start + 3.0, word_segments[-1]["end"] if word_segments else t_start + 3.0)
                if t_start >= hook_end_time:
                    stat_elements.append({
                        "value": match["clean"],
                        "start": round(t_start, 2),
                        "end": round(t_end, 2)
                    })
                    break

    return stat_elements[:2]

def align_scenes_with_words(scenes_data: list[dict], word_segments: list[dict], total_duration: float) -> list[Scene]:
    """
    Ánh xạ các phân cảnh kịch bản với Whisper word timestamps để xác định thời điểm bắt đầu/kết thúc chính xác của từng Scene.
    """
    if not scenes_data or not word_segments:
        return []

    aligned_scenes = []
    word_idx = 0
    total_words = len(word_segments)

    for i, s_raw in enumerate(scenes_data):
        s_text = s_raw.get("text", "")
        purpose = s_raw.get("purpose", "explain")
        s_words = [w for w in s_text.split() if w]
        s_len = len(s_words)

        if s_len == 0:
            continue

        start_time = word_segments[min(word_idx, total_words - 1)]["start"]
        end_idx = min(word_idx + s_len - 1, total_words - 1)
        end_time = word_segments[end_idx]["end"]

        # Nếu là scene cuối cùng, kéo dài đến hết audio duration
        if i == len(scenes_data) - 1:
            end_time = max(end_time, total_duration)

        word_idx = end_idx + 1

        # Chuyển đổi các visual element của scene
        visual_elements = []
        for j, v_raw in enumerate(s_raw.get("visuals", [])):
            v_type = v_raw.get("type", "image")
            asset_query = v_raw.get("asset_query", "")
            val = v_raw.get("value", "")
            
            # Thời gian xuất hiện của visual element trong scene (mặc định chiếm ~80% thời lượng scene)
            v_start = round(start_time + 0.3, 2)
            v_end = round(max(v_start + 1.5, end_time - 0.2), 2)

            pos_str = v_raw.get("position", "center")
            pos_x = 540
            pos_y = 800
            if pos_str == "center_right":
                pos_x = 650
            elif pos_str == "center_left":
                pos_x = 430

            visual_elements.append(VisualElement(
                id=f"scene_{i+1}_vis_{j+1}",
                type=v_type,
                asset_query=asset_query,
                asset_path=v_raw.get("asset_path"),
                text=v_raw.get("text", ""),
                value=val,
                start=v_start,
                end=v_end,
                position=Position(x=pos_x, y=pos_y, align=pos_str),
                scale=v_raw.get("scale", 0.70),
                animation_in=v_raw.get("animation_in", "slide_in_right" if pos_str == "center_right" else "pop_zoom"),
                animation_out=v_raw.get("animation_out", "fade"),
                layer=v_raw.get("layer", 3)
            ))

        visual_intent = s_raw.get("visual_intent", "identify_entity")
        entities = s_raw.get("entities", [])

        aligned_scenes.append(Scene(
            scene=i + 1,
            start=round(start_time, 2),
            end=round(end_time, 2),
            purpose=purpose,
            visual_intent=visual_intent,
            entities=entities,
            text=s_text,
            visuals=visual_elements
        ))

    return aligned_scenes

def generate_visual_storyboard(
    script_data: dict,
    word_segments: list[dict],
    duration: float,
    channel_handle: str = "@GiaoDuc24h",
    category_title: str = "🔴 BẢN TIN GIÁO DỤC"
) -> VisualStoryboard:
    """
    Tạo bản kế hoạch phân cảnh Visual Storyboard toàn diện (Scene-by-Scene + Global Branding/Navigation).
    """
    storyboard = VisualStoryboard(duration=duration)

    # 1. Tính toán hook_end_time
    hook_text = script_data.get("hook", "").strip()
    hook_word_count = len(hook_text.split()) if hook_text else 0
    hook_end_time = 3.5
    if word_segments and hook_word_count > 0:
        accum_words = 0
        for seg in word_segments:
            words_in_seg = len(seg.get("text", "").split())
            accum_words += words_in_seg
            if accum_words >= hook_word_count:
                hook_end_time = max(hook_end_time, seg["end"])
                break

    # 2. Xử lý các Scene từ kịch bản
    scenes_raw = script_data.get("scenes", [])
    if scenes_raw:
        storyboard.scenes = align_scenes_with_words(scenes_raw, word_segments, duration)
    else:
        # Tự động dựng scenes cơ bản nếu script chưa có phân cảnh sẵn
        hook_scene = Scene(
            scene=1,
            start=0.0,
            end=hook_end_time,
            purpose="hook",
            text=hook_text,
            visuals=[]
        )
        body_stats = extract_stat_highlights(script_data, word_segments, hook_end_time=hook_end_time)
        body_visuals = []
        for i, st in enumerate(body_stats):
            body_visuals.append(VisualElement(
                id=f"stat_box_{i+1}",
                type="stat",
                value=st["value"],
                text=f"🎯 {st['value']} 🎯",
                start=st["start"],
                end=st["end"],
                position=Position(x=540, y=880, align="center"),
                scale=0.85,
                animation_in="pop_zoom",
                animation_out="fade",
                layer=3
            ))

        body_scene = Scene(
            scene=2,
            start=hook_end_time,
            end=max(hook_end_time + 1.0, duration - 4.0),
            purpose="explain",
            text=script_data.get("body", ""),
            visuals=body_visuals
        )
        cta_scene = Scene(
            scene=3,
            start=max(hook_end_time + 1.0, duration - 4.0),
            end=duration,
            purpose="cta",
            text=script_data.get("ending", ""),
            visuals=[]
        )
        storyboard.scenes = [hook_scene, body_scene, cta_scene]

    # 3. Gom tất cả Scene Visual Elements vào danh sách elements phẳng
    for sc in storyboard.scenes:
        for v in sc.visuals:
            storyboard.elements.append(v)

    # 4. Thêm các Global Branding / Navigation Elements
    # Layer 4: Top Category Header Badge (Đỉnh Y=150)
    storyboard.elements.append(VisualElement(
        id="cat_badge",
        type="badge",
        text=category_title,
        start=0.0,
        end=duration,
        position=Position(x=540, y=150, align="top_center"),
        style={"font_size": 55, "color": "&H00FFFFFF&", "outline_color": "&H00451A1A&", "outline": 8},
        layer=4
    ))

    # Layer 3: Hook Headline Card (3.5s đầu tại Y=650)
    storyboard.elements.append(VisualElement(
        id="hook_card",
        type="hook_card",
        text="⚡ TIN NÓNG HỌC ĐƯỜNG ⚡",
        start=0.0,
        end=hook_end_time,
        position=Position(x=540, y=650, align="center"),
        style={"font_size": 65, "color": "&H0000FFFF&", "outline_color": "&H00000000&", "outline": 8},
        animation_in="pop_zoom",
        layer=3
    ))

    # Layer 4: Bottom Progress Bar (Đáy Y=1880)
    storyboard.elements.append(VisualElement(
        id="progress_bar",
        type="progress_bar",
        text="",
        start=0.0,
        end=duration,
        position=Position(x=0, y=1880, align="bottom_left"),
        style={"height": 14, "color": "&H0000D2FF&", "bg_color": "&H001E293B&"},
        layer=4
    ))

    # Layer 6: Channel Watermark (Góc dưới Y=1820)
    storyboard.elements.append(VisualElement(
        id="watermark",
        type="watermark",
        text=channel_handle,
        start=0.0,
        end=duration,
        position=Position(x=540, y=1820, align="bottom_center"),
        style={"font_size": 38, "color": "&H60FFFFFF&", "outline_color": "&H60000000&", "outline": 4},
        layer=6
    ))

    return storyboard

# Backward compatibility function
def generate_visual_plan(
    script_data: dict,
    word_segments: list[dict],
    duration: float,
    channel_handle: str = "@GiaoDuc24h",
    category_title: str = "🔴 BẢN TIN GIÁO DỤC"
) -> VisualStoryboard:
    return generate_visual_storyboard(script_data, word_segments, duration, channel_handle, category_title)

def build_composed_ass(
    visual_plan: VisualStoryboard,
    subtitle_events: list[dict],
    script_data: dict,
    output_ass_path: str
):
    """
    Biên dịch toàn bộ Visual Plan / Storyboard cùng danh sách subtitle_events chuẩn vào file .ass duy nhất.
    """
    ass_header = """[Script Info]
Title: AI Short Video Factory - Composed Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,VT323,100,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,8,0,2,20,20,240,1
Style: HookStyle,VT323,125,&H0000FFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,10,0,2,20,20,300,1
Style: CatBadge,VT323,55,&H00FFFFFF,&H000000FF,&H00451A1A,&H00000000,1,0,0,0,100,100,2,0,1,8,0,8,20,20,150,1
Style: HookCard,VT323,70,&H0000FFFF,&H000000FF,&H001A1A45,&H00000000,1,0,0,0,100,100,2,0,1,10,0,5,20,20,0,1
Style: WatermarkStyle,VT323,40,&H60FFFFFF,&H000000FF,&H60000000,&H00000000,0,0,0,0,100,100,1,0,1,4,0,2,20,20,80,1
Style: StatCard,VT323,100,&H0000FFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,10,0,5,20,20,0,1
Style: ProgressTrack,VT323,10,&H001E293B,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,1,0,0,0,1
Style: ProgressBar,VT323,10,&H0000D2FF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,1,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    duration = visual_plan.duration
    events = []

    # 1. Render Visual Elements
    for elem in visual_plan.elements:
        start_str = format_time_ass(elem.start)
        end_str = format_time_ass(elem.end)

        if elem.type in ("badge", "category_badge"):
            events.append(f"Dialogue: 4,{start_str},{end_str},CatBadge,,0,0,0,,{elem.text}\n")

        elif elem.type == "hook_card":
            anim = "{\\pos(540,650)\\fad(150,150)\\t(0,180,\\fscx120\\fscy120)\\t(180,350,\\fscx100\\fscy100)}"
            events.append(f"Dialogue: 3,{start_str},{end_str},HookCard,,0,0,0,,{anim}{elem.text}\n")

        elif elem.type == "watermark":
            events.append(f"Dialogue: 6,{start_str},{end_str},WatermarkStyle,,0,0,0,,{elem.text}\n")

        elif elem.type == "progress_bar":
            events.append(f"Dialogue: 4,{start_str},{end_str},ProgressTrack,,0,0,0,,{{\\pos(0,1884)\\p1}}m 0 0 l 1080 0 l 1080 14 l 0 14{{\\p0}}\n")
            dur_ms = int(duration * 1000)
            events.append(f"Dialogue: 5,{start_str},{end_str},ProgressBar,,0,0,0,,{{\\pos(0,1884)\\t(0,{dur_ms},\\clip(0,1870,1080,1884))\\clip(0,1870,0,1884)\\p1}}m 0 0 l 1080 0 l 1080 14 l 0 14{{\\p0}}\n")

        elif elem.type in ("stat", "stat_box"):
            display_text = elem.text if elem.text else f"🎯 {elem.value} 🎯"
            anim = "{\\pos(540,900)\\fad(150,150)\\t(0,180,\\fscx125\\fscy125)\\t(180,350,\\fscx100\\fscy100)}"
            events.append(f"Dialogue: 3,{start_str},{end_str},StatCard,,0,0,0,,{anim}{display_text}\n")

    # 2. Render Subtitle Events (Trực tiếp từ generate_segments)
    hook_text = script_data.get("hook", "").strip()
    hook_word_count = len(hook_text.split()) if hook_text else 0
    hook_end_time = 3.5

    accum_words = 0
    for seg in subtitle_events:
        t_start = seg["start"]
        t_end = seg["end"]
        start_str = format_time_ass(t_start)
        end_str = format_time_ass(t_end)
        text_clean = seg["text"].strip()

        words_in_seg = len(text_clean.split())
        accum_words += words_in_seg

        if t_start < hook_end_time:
            events.append(f"Dialogue: 1,{start_str},{end_str},HookStyle,,0,0,0,,{text_clean}\n")
        else:
            events.append(f"Dialogue: 1,{start_str},{end_str},Default,,0,0,0,,{text_clean}\n")

    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        for ev in events:
            f.write(ev)

    print(f"✨ [Visual Composer] Đã biên dịch Visual Plan & Subtitles chuẩn xác vào {output_ass_path}")

def render_storyboard_video(
    audio_path: str,
    subtitle_ass_path: str,
    bg_file: str,
    output_video_path: str,
    storyboard: Optional[VisualStoryboard] = None,
    timeout_sec: int = 180
):
    """
    Render video hoàn chỉnh kết hợp Background Loop + Image/B-roll Overlays + Composed Subtitles (ASS).
    Nếu không có Image element nào, chạy chế độ render tốc độ tối đa.
    """
    import subprocess

    safe_ass_file = subtitle_ass_path.replace("\\", "/")
    
    # Lọc danh sách image elements hợp lệ có file tồn tại
    image_elements = []
    if storyboard:
        for sc in storyboard.scenes:
            for v in sc.visuals:
                if v.type in ("image", "screenshot", "logo", "illustration") and v.asset_path and os.path.exists(v.asset_path):
                    image_elements.append(v)

    is_bg_image = bg_file.lower().endswith((".png", ".jpg", ".jpeg"))
    bg_input_args = ["-loop", "1", "-i", bg_file] if is_bg_image else ["-stream_loop", "-1", "-i", bg_file]

    # Trường hợp 1: Không có hình ảnh minh họa (Zero Image) -> Render siêu tốc độ chuẩn
    if not image_elements:
        vf_arg = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={safe_ass_file}:fontsdir=."
        cmd = [
            "ffmpeg", "-y",
            *bg_input_args,
            "-i", audio_path,
            "-vf", vf_arg,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "44100",
            "-ac", "2",
            "-pix_fmt", "yuv420p",
            "-shortest",
            output_video_path
        ]
    else:
        # Trường hợp 2: Có hình ảnh minh họa (Image/B-roll overlays)
        input_args = [*bg_input_args, "-i", audio_path]
        filter_parts = ["[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[v_base]"]
        
        last_stream = "v_base"
        for k, img_elem in enumerate(image_elements):
            input_args.extend(["-loop", "1", "-i", img_elem.asset_path])
            img_input_idx = k + 2 # input 0: bg, 1: audio, 2..: images

            card_w = int(1080 * img_elem.scale)
            if card_w < 600:
                card_w = 800
            t_start = max(0.0, img_elem.start)
            t_end = max(t_start + 1.0, img_elem.end)

            pos_x = f"(1080-w)/2"
            if img_elem.position.align == "center_right":
                pos_x = f"(1080-w)/2 + 80"
            elif img_elem.position.align == "center_left":
                pos_x = f"(1080-w)/2 - 80"

            pos_y = 520

            # Filter: scale, pad viền trắng bo góc dày dặn, fade in 0.25s, fade out 0.25s
            filter_parts.append(
                f"[{img_input_idx}:v]scale={card_w}:-2,pad=w={card_w+24}:h=ih+24:x=12:y=12:color=white@1.0,format=yuva420p,"
                f"fade=t=in:st={t_start}:d=0.25:alpha=1,fade=t=out:st={t_end-0.25}:d=0.25:alpha=1[card_{k}]"
            )
            filter_parts.append(
                f"[{last_stream}][card_{k}]overlay=x={pos_x}:y={pos_y}:enable='between(t,{t_start},{t_end})'[v_stage_{k}]"
            )
            last_stream = f"v_stage_{k}"

        filter_parts.append(f"[{last_stream}]subtitles={safe_ass_file}:fontsdir=.[vout]")
        filter_complex = "; ".join(filter_parts)

        cmd = [
            "ffmpeg", "-y",
            *input_args,
            "-filter_complex", filter_complex,
            "-map", "[vout]",
            "-map", "1:a",
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "44100",
            "-ac", "2",
            "-pix_fmt", "yuv420p",
            "-shortest",
            output_video_path
        ]

    print(f"🎬 Đang render video qua FFmpeg: {output_video_path} (Timeout: {timeout_sec}s)...")
    subprocess.run(cmd, check=True, timeout=timeout_sec)

