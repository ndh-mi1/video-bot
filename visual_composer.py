import os
import sys
import re
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any

# Đảm bảo UTF-8
sys.stdout.reconfigure(encoding='utf-8')

@dataclass
class Position:
    x: int = 540
    y: int = 960
    align: str = "center"

@dataclass
class VisualElement:
    id: str
    type: str # "category_badge", "hook_card", "progress_bar", "watermark", "stat_box"
    text: str = ""
    start: float = 0.0
    end: float = 0.0
    position: Position = field(default_factory=Position)
    style: Dict[str, Any] = field(default_factory=dict)
    animation: Dict[str, Any] = field(default_factory=dict)
    layer: int = 1

@dataclass
class VisualPlan:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    duration: float = 0.0
    elements: List[VisualElement] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "duration": self.duration,
            "elements": [asdict(e) for e in self.elements]
        }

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

    # Regex nhận diện các mẫu số liệu quan trọng: điểm số (28,63), số lượng (320 thí sinh), tỷ lệ %, v.v.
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

    # Tìm timecode trong word_segments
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

def generate_visual_plan(
    script_data: dict,
    word_segments: list[dict],
    duration: float,
    channel_handle: str = "@GiaoDuc24h",
    category_title: str = "🔴 BẢN TIN GIÁO DỤC"
) -> VisualPlan:
    """Tạo bản kế hoạch bố cục đa tầng (Visual Plan) cho video."""
    plan = VisualPlan(duration=duration)

    # 1. Xác định thời điểm kết thúc Hook
    hook_text = script_data.get("hook", "").strip()
    hook_word_count = len(hook_text.split()) if hook_text else 0
    hook_end_time = 3.5
    if word_segments and hook_word_count > 0:
        # Ước lượng thời gian kết thúc hook
        accum_words = 0
        for seg in word_segments:
            words_in_seg = len(seg.get("text", "").split())
            accum_words += words_in_seg
            if accum_words >= hook_word_count:
                hook_end_time = max(hook_end_time, seg["end"])
                break

    # 2. Layer 4: Category Header Badge (Đỉnh màn hình Y=150)
    plan.elements.append(VisualElement(
        id="cat_badge",
        type="category_badge",
        text=category_title,
        start=0.0,
        end=duration,
        position=Position(x=540, y=150, align="top_center"),
        style={"font_size": 55, "color": "&H00FFFFFF&", "outline_color": "&H00451A1A&", "outline": 8},
        layer=4
    ))

    # 3. Layer 3: Hook Headline Card (Xuất hiện ở 3.5s đầu tại Y=650)
    plan.elements.append(VisualElement(
        id="hook_card",
        type="hook_card",
        text="⚡ TIN NÓNG HỌC ĐƯỜNG ⚡",
        start=0.0,
        end=hook_end_time,
        position=Position(x=540, y=650, align="center"),
        style={"font_size": 65, "color": "&H0000FFFF&", "outline_color": "&H00000000&", "outline": 8},
        animation={"in": "pop_zoom", "out": "fade"},
        layer=3
    ))

    # 4. Layer 4: Bottom Progress Bar (Đáy màn hình Y=1880, dày 14px)
    plan.elements.append(VisualElement(
        id="progress_bar",
        type="progress_bar",
        text="",
        start=0.0,
        end=duration,
        position=Position(x=0, y=1880, align="bottom_left"),
        style={"height": 14, "color": "&H0000D2FF&", "bg_color": "&H001E293B&"},
        layer=4
    ))

    # 5. Layer 6: Channel Watermark (Góc dưới Y=1820)
    plan.elements.append(VisualElement(
        id="watermark",
        type="watermark",
        text=channel_handle,
        start=0.0,
        end=duration,
        position=Position(x=540, y=1820, align="bottom_center"),
        style={"font_size": 38, "color": "&H60FFFFFF&", "outline_color": "&H60000000&", "outline": 4},
        layer=6
    ))

    # 6. Layer 3: Dynamic Stat Callout Box (Nếu có số liệu nổi bật trong body)
    stats = extract_stat_highlights(script_data, word_segments, hook_end_time=hook_end_time)
    for i, st in enumerate(stats):
        plan.elements.append(VisualElement(
            id=f"stat_box_{i+1}",
            type="stat_box",
            text=f"🎯 {st['value']} 🎯",
            start=st["start"],
            end=st["end"],
            position=Position(x=540, y=900, align="center"),
            style={"font_size": 95, "color": "&H0000FFFF&", "outline_color": "&H00000000&", "outline": 10},
            animation={"in": "pop_zoom", "out": "fade", "duration": 0.3},
            layer=3
        ))

    return plan

def build_composed_ass(
    visual_plan: VisualPlan,
    subtitle_events: list[dict],
    script_data: dict,
    output_ass_path: str
):
    """
    Biên dịch toàn bộ Visual Plan (Header, Hook Card, Progress Bar, Stat Box, Watermark)
    cùng danh sách subtitle_events chuẩn vào file .ass duy nhất.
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

        if elem.type == "category_badge":
            # Header Badge trên đỉnh Y=150
            events.append(f"Dialogue: 4,{start_str},{end_str},CatBadge,,0,0,0,,{elem.text}\n")

        elif elem.type == "hook_card":
            # Hook Headline Card ở 3s đầu tại Y=650
            anim = "{\\pos(540,650)\\fad(150,150)\\t(0,180,\\fscx120\\fscy120)\\t(180,350,\\fscx100\\fscy100)}"
            events.append(f"Dialogue: 3,{start_str},{end_str},HookCard,,0,0,0,,{anim}{elem.text}\n")

        elif elem.type == "watermark":
            # Watermark góc dưới
            events.append(f"Dialogue: 6,{start_str},{end_str},WatermarkStyle,,0,0,0,,{elem.text}\n")

        elif elem.type == "progress_bar":
            # Track nền tối ở đáy (Y: 1870 -> 1884)
            events.append(f"Dialogue: 4,{start_str},{end_str},ProgressTrack,,0,0,0,,{{\\pos(0,1884)\\p1}}m 0 0 l 1080 0 l 1080 14 l 0 14{{\\p0}}\n")
            # Thanh tiến trình màu Cyan Neon động từ X=0 -> X=1080
            dur_ms = int(duration * 1000)
            events.append(f"Dialogue: 5,{start_str},{end_str},ProgressBar,,0,0,0,,{{\\pos(0,1884)\\t(0,{dur_ms},\\clip(0,1870,1080,1884))\\clip(0,1870,0,1884)\\p1}}m 0 0 l 1080 0 l 1080 14 l 0 14{{\\p0}}\n")

        elif elem.type == "stat_box":
            # Card số liệu nổi bật ở giữa màn hình Y=900
            anim = "{\\pos(540,900)\\fad(150,150)\\t(0,180,\\fscx125\\fscy125)\\t(180,350,\\fscx100\\fscy100)}"
            events.append(f"Dialogue: 3,{start_str},{end_str},StatCard,,0,0,0,,{anim}{elem.text}\n")

    # 2. Render Subtitle Events (Trực tiếp từ generate_segments, KHÔNG re-chunk!)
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

        # Đếm từ để xác định Hook vs Body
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
