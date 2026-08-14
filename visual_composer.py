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
    align: str = "center" # "top_center", "bottom_center", "center", "top_left", etc.

@dataclass
class VisualElement:
    id: str
    type: str # "category_badge", "progress_bar", "watermark", "hook", "stat_box", "subtitle"
    text: str = ""
    asset: Optional[str] = None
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
    Đảm bảo không đè lên Hook 3s đầu.
    """
    body_text = script_data.get("body", "")
    if not body_text or not word_segments:
        return []

    # Regex nhận diện các mẫu số liệu quan trọng: điểm số (28,63), số lượng (320 thí sinh), tỷ lệ %, v.v.
    stat_patterns = [
        r'(\d+[\.,]\d+\s*(?:điểm)?)',       # 28,63 hoặc 28.63 điểm
        r'(\d+\s*(?:thí sinh|học sinh|người|trường|môn|tiếng|phút))', # 320 thí sinh
        r'(\d+%)'                            # 100%
    ]

    found_matches = []
    for pat in stat_patterns:
        for m in re.finditer(pat, body_text, re.IGNORECASE):
            raw_val = m.group(1).strip()
            # Bỏ qua nếu số quá ngắn vô nghĩa (như số 1, 2 đơn lẻ)
            if len(raw_val) >= 2:
                found_matches.append({
                    "raw": raw_val,
                    "clean": raw_val.upper(),
                    "start_char": m.start(),
                    "end_char": m.end()
                })

    if not found_matches:
        return []

    # Tìm timecode trong word_segments tương ứng với vị trí từ
    stat_elements = []
    words_list = [w["text"].lower().strip(".,!?\"'") for w in word_segments]

    for match in found_matches:
        match_words = match["clean"].lower().split()
        first_word = match_words[0].strip(".,!?\"'")

        # Tìm từ đầu tiên trong word_segments
        for idx, w in enumerate(word_segments):
            w_clean = w["text"].lower().strip(".,!?\"'")
            if w_clean == first_word or first_word in w_clean:
                t_start = w["start"]
                # Kéo dài hiển thị 2.5 - 3.5s để người xem kịp đọc
                t_end = min(t_start + 3.0, word_segments[-1]["end"])
                
                # An toàn: Tránh đè lên Hook ở đầu video
                if t_start >= hook_end_time:
                    stat_elements.append({
                        "value": match["clean"],
                        "start": round(t_start, 2),
                        "end": round(t_end, 2)
                    })
                    break

    # Chỉ lấy tối đa 1-2 highlight ấn tượng nhất để không làm rối mắt video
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

    # Xác định thời điểm kết thúc Hook
    hook_text = script_data.get("hook", "").strip()
    hook_word_count = len(hook_text.split()) if hook_text else 0
    hook_end_time = 3.5
    if word_segments and hook_word_count > 0:
        idx = min(hook_word_count - 1, len(word_segments) - 1)
        hook_end_time = word_segments[idx]["end"]

    # 1. Layer 4: Category Header Badge (Đỉnh màn hình Y=140)
    plan.elements.append(VisualElement(
        id="cat_badge",
        type="category_badge",
        text=category_title,
        start=0.0,
        end=duration,
        position=Position(x=540, y=140, align="top_center"),
        style={"font_size": 42, "color": "&H00FFFFFF&", "outline_color": "&H00451A1A&", "outline": 8},
        layer=4
    ))

    # 2. Layer 4: Bottom Progress Bar (Đáy màn hình Y=1890)
    plan.elements.append(VisualElement(
        id="progress_bar",
        type="progress_bar",
        text="",
        start=0.0,
        end=duration,
        position=Position(x=0, y=1890, align="bottom_left"),
        style={"height": 10, "color": "&H003B82F6&", "bg_color": "&H001E293B&"},
        layer=4
    ))

    # 3. Layer 6: Channel Watermark (Góc dưới Y=1830)
    plan.elements.append(VisualElement(
        id="watermark",
        type="watermark",
        text=channel_handle,
        start=0.0,
        end=duration,
        position=Position(x=540, y=1830, align="bottom_center"),
        style={"font_size": 34, "color": "&H60FFFFFF&", "outline_color": "&H60000000&", "outline": 4},
        layer=6
    ))

    # 4. Layer 3: Dynamic Stat Callout Box (Nếu có số liệu nổi bật trong body)
    stats = extract_stat_highlights(script_data, word_segments, hook_end_time=hook_end_time)
    for i, st in enumerate(stats):
        plan.elements.append(VisualElement(
            id=f"stat_box_{i+1}",
            type="stat_box",
            text=f"⭐ {st['value']} ⭐",
            start=st["start"],
            end=st["end"],
            position=Position(x=540, y=880, align="center"),
            style={"font_size": 85, "color": "&H0000FFFF&", "outline_color": "&H00000000&", "outline": 10},
            animation={"in": "pop_zoom", "out": "fade", "duration": 0.3},
            layer=3
        ))

    return plan

def build_composed_ass(
    visual_plan: VisualPlan,
    word_segments: list[dict],
    script_data: dict,
    output_ass_path: str
):
    """
    Biên dịch toàn bộ Visual Plan (Header, Progress Bar, Stat Box, Watermark, Hook & Subtitle)
    thành một file .ass duy nhất tối ưu hóa cao.
    """
    ass_header = """[Script Info]
Title: AI Short Video Factory - Composed Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,VT323,100,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,8,0,2,20,20,250,1
Style: HookStyle,VT323,125,&H0000FFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,10,0,2,20,20,320,1
Style: CatBadge,VT323,54,&H00FFFFFF,&H000000FF,&H00451A1A,&H00000000,1,0,0,0,100,100,2,0,1,6,0,8,20,20,140,1
Style: WatermarkStyle,VT323,40,&H60FFFFFF,&H000000FF,&H60000000,&H00000000,0,0,0,0,100,100,1,0,1,4,0,2,20,20,80,1
Style: StatCard,VT323,95,&H0000FFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,10,0,5,20,20,0,1
Style: ProgressTrack,VT323,10,&H001E293B,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,1,0,0,0,1
Style: ProgressBar,VT323,10,&H003B82F6,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,1,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    duration = visual_plan.duration
    events = []

    # 1. Render Static Frame Elements (Category Badge, Watermark, Progress Bar)
    for elem in visual_plan.elements:
        start_str = format_time_ass(elem.start)
        end_str = format_time_ass(elem.end)

        if elem.type == "category_badge":
            # Header Badge đỉnh màn hình
            events.append(f"Dialogue: 4,{start_str},{end_str},CatBadge,,0,0,0,,{elem.text}\n")

        elif elem.type == "watermark":
            # Watermark góc dưới
            events.append(f"Dialogue: 6,{start_str},{end_str},WatermarkStyle,,0,0,0,,{elem.text}\n")

        elif elem.type == "progress_bar":
            # Track nền tối ở đáy (Y: 1905 -> 1920)
            events.append(f"Dialogue: 4,{start_str},{end_str},ProgressTrack,,0,0,0,,{{\\pos(0,1920)\\p1}}m 0 0 l 1080 0 l 1080 15 l 0 15{{\\p0}}\n")
            # Thanh chạy màu xanh động từ X=0 -> X=1080 xuyên suốt duration video
            events.append(f"Dialogue: 5,{start_str},{end_str},ProgressBar,,0,0,0,,{{\\pos(0,1920)\\t(0,{int(duration*1000)},\\clip(0,1905,1080,1920))\\clip(0,1905,0,1920)\\p1}}m 0 0 l 1080 0 l 1080 15 l 0 15{{\\p0}}\n")

        elif elem.type == "stat_box":
            # Card số liệu nổi bật ở giữa màn hình Y=960 với hiệu ứng Pop-in Zoom nảy
            anim = "{\\pos(540,960)\\fad(150,150)\\t(0,180,\\fscx120\\fscy120)\\t(180,350,\\fscx100\\fscy100)}"
            events.append(f"Dialogue: 3,{start_str},{end_str},StatCard,,0,0,0,,{anim}{elem.text}\n")

    # 2. Render Subtitle Karaoke Events
    # Nhận diện hook_end_time
    hook_text = script_data.get("hook", "").strip()
    hook_word_count = len(hook_text.split()) if hook_text else 0
    hook_end_time = 3.5
    if word_segments and hook_word_count > 0:
        idx = min(hook_word_count - 1, len(word_segments) - 1)
        hook_end_time = word_segments[idx]["end"]

    # Nhóm cụm từ theo câu (Smart chunks)
    from quick_test import split_words_into_smart_chunks
    chunks = split_words_into_smart_chunks(word_segments)

    for chunk in chunks:
        chunk_len = len(chunk)
        for i in range(chunk_len):
            w = chunk[i]
            t_start = w["start"]
            t_end = w["end"]
            if i == chunk_len - 1:
                t_end = max(t_end, chunk[-1]["end"])

            start_str = format_time_ass(t_start)
            end_str = format_time_ass(t_end)

            parts = []
            for j in range(chunk_len):
                w_text = chunk[j]["text"]
                if j == i:
                    parts.append(f"{{\\c&H0000FFFF&}}{w_text}") # Highlight Vàng rực rỡ
                else:
                    parts.append(f"{{\\c&H00FFFFFF&}}{w_text}") # Trắng tinh khiết

            line_text = " ".join(parts).replace("\n", " ")

            if t_start < hook_end_time:
                # Hook Pop-in Zoom 125px
                events.append(f"Dialogue: 1,{start_str},{end_str},HookStyle,,0,0,0,,{line_text}\n")
            else:
                events.append(f"Dialogue: 1,{start_str},{end_str},Default,,0,0,0,,{line_text}\n")

    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        for ev in events:
            f.write(ev)

    print(f"✨ [Visual Composer] Đã biên dịch Visual Plan & Subtitles vào {output_ass_path}")
