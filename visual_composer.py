from __future__ import annotations

import os
import sys
import re
import glob
import json
import math
import subprocess
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.stdout.reconfigure(encoding='utf-8')

WIDTH, HEIGHT = 1080, 1920
FONT_BOLD = "assets/fonts/BeVietnamPro-Bold.ttf"
FONT_BLACK = "assets/fonts/BeVietnamPro-Black.ttf"
FONT_SEMIBOLD = "assets/fonts/BeVietnamPro-SemiBold.ttf"
FONT_REGULAR = FONT_SEMIBOLD
GRAD_C1 = (255, 107, 74)   # Cam
GRAD_C2 = (236, 72, 153)   # Hồng
CONTENT_TOP = 260
CONTENT_BOTTOM = 1480
SAFE_MARGIN_X = 70
CARD_MAX_W = 940
STACK_GAP = 56
HOOK_LABEL_TOP = 260
HOOK_CARD_TOP = 400
HOOK_CARD_MAX_H = 350
HOOK_IMG_MAX_H = 420
HOOK_IMG_BOTTOM_MAX = 1400
LAYOUT_A_IMG_TOP = 300
LAYOUT_A_IMG_MAX_H = 640
LAYOUT_A_CAPTION_TOP = 1150
LAYOUT_B_STAT_TOP = 360
LAYOUT_B_STAT_BOTTOM = 780
LAYOUT_B_LABEL_TOP = 800
LAYOUT_B_LABEL_BOTTOM = 950
LAYOUT_C_CARD_TOP = 300
LAYOUT_C_CARD_MAX_H = 560
LAYOUT_C_IMG_MAX_H = 380
LAYOUT_C_IMG_BOTTOM = 1400
SUBTITLE_MARGIN_V = 360  # đáy chữ ~1560, giữa vùng 1480–1650, cách progress 1710
PROGRESS_Y = 1710
HEADER_TOP = 118          # vùng label 100–260, không đụng content 260+
FOOTER_Y = 1662           # trên progress 1710, dưới subtitle ~1560
CHANNEL_DISPLAY_NAME = "BẢN TIN GIÁO DỤC"
CHANNEL_HANDLE = "@bantingiaoduc.ai"
RISE_DUR = 0.30
SINK_DUR = 0.20
LINE_STAGGER = 0.15

@dataclass
class Position:
    x: int = 540
    y: int = 800
    align: str = "center" 

@dataclass
class VisualElement:
    id: str
    type: str 
    asset_query: str = ""
    asset_path: Optional[str] = None
    text: str = ""
    value: str = ""
    start: float = 0.0
    end: float = 0.0
    position: Position = field(default_factory=Position)
    scale: float = 0.70
    animation_in: str = "pop_zoom" 
    animation_out: str = "fade" 
    layer: int = 3
    style: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Scene:
    scene: int
    start: float = 0.0
    end: float = 0.0
    purpose: str = "explain" 
    visual_intent: str = "identify_entity" 
    entities: List[str] = field(default_factory=list)
    text: str = "" # Lời thoại TTS (Voiceover script)
    card_text: str = "" # Văn bản hiển thị trên thẻ đồ họa (On-screen card display text)
    stat_data: dict = field(default_factory=dict) # {"value": "...", "label": "..."} cho Layout B
    quote_data: dict = field(default_factory=dict) # {"quote": "...", "author": "..."} cho Layout D
    compare_data: dict = field(default_factory=dict) # {"left_val": "...", "left_lbl": "...", "right_val": "...", "right_lbl": "...", "title": "..."} cho Layout E
    steps_data: dict = field(default_factory=dict) # {"title": "...", "items": [{"n": "1", "text": "..."}]} Layout F
    list_data: dict = field(default_factory=dict) # {"title": "...", "items": ["A", "B"]} Layout G
    rank_data: dict = field(default_factory=dict) # {"value": "TOP 8", "label": "...", "sub": "..."} Layout H
    note_data: dict = field(default_factory=dict) # {"badge": "LƯU Ý", "text": "..."} Layout I
    place_data: dict = field(default_factory=dict) # {"place": "Hà Nội", "fact": "..."} Layout J
    visuals: List[VisualElement] = field(default_factory=list)
    layout_type: str = ""
    enable_image: bool = True # Toggle bật/tắt ảnh độc lập
    candidates: List[dict] = field(default_factory=list) # Danh sách top 3-5 visual candidates
    visual_data: dict = field(default_factory=dict) # To store generated png paths

@dataclass
class VisualStoryboard:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    duration: float = 0.0
    style_preset: str = 'editorial_tech'
    scenes: List[Scene] = field(default_factory=list)
    elements: List[VisualElement] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "duration": self.duration,
            "style_preset": self.style_preset,
            "scenes": [
                {
                    "scene": s.scene,
                    "start": s.start,
                    "end": s.end,
                    "purpose": s.purpose,
                    "visual_intent": s.visual_intent,
                    "entities": s.entities,
                    "text": s.text,
                    "card_text": getattr(s, "card_text", ""),
                    "stat_data": getattr(s, "stat_data", {}),
                    "quote_data": getattr(s, "quote_data", {}),
                    "compare_data": getattr(s, "compare_data", {}),
                    "steps_data": getattr(s, "steps_data", {}),
                    "list_data": getattr(s, "list_data", {}),
                    "rank_data": getattr(s, "rank_data", {}),
                    "note_data": getattr(s, "note_data", {}),
                    "place_data": getattr(s, "place_data", {}),
                    "layout_type": s.layout_type,
                    "enable_image": getattr(s, "enable_image", True),
                    "candidates": getattr(s, "candidates", []),
                    "visuals": [asdict(v) for v in s.visuals]
                }
                for s in self.scenes
            ],
            "elements": [asdict(e) for e in self.elements]
        }

VisualPlan = VisualStoryboard

def open_image_rgb(path: str) -> Image.Image:
    """Mở ảnh và trải alpha lên nền tối — tránh khung trắng khi RGBA bị bỏ kênh A."""
    img = Image.open(path)
    if img.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", img.size, (15, 15, 25))
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img.convert("RGB")


def ensure_dir(d):
    if not os.path.exists(d):
        os.makedirs(d)

def format_time_ass(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def get_gradient_image(width, height, c1, c2):
    cmid = ((c1[0]+c2[0])//2, (c1[1]+c2[1])//2, (c1[2]+c2[2])//2, 255)
    base = Image.new('RGB', (2, 2))
    base.putpixel((0,0), c1)
    base.putpixel((1,0), cmid)
    base.putpixel((0,1), cmid)
    base.putpixel((1,1), c2)
    return base.resize((width, height), Image.Resampling.BICUBIC).convert("RGBA")

def create_card_bg(width, height, radius=32, color=(15, 15, 25, 140), outline_color=(255, 255, 255, 50), outline_width=2, shadow_offset=16, shadow_blur=40, shadow_color=(0, 0, 0, 80), gradient_colors=None, gradient_alpha=255, accent_line=True):
    s_blur_px = shadow_blur
    total_w = width + s_blur_px * 2
    total_h = height + s_blur_px * 2
    img = Image.new('RGBA', (total_w, total_h), (0, 0, 0, 0))
    
    shadow = Image.new('RGBA', (total_w, total_h), (0,0,0,0))
    s_draw = ImageDraw.Draw(shadow)
    sx = s_blur_px
    sy = s_blur_px + shadow_offset
    s_draw.rounded_rectangle([sx, sy, sx+width, sy+height], radius=radius, fill=shadow_color)
    shadow = shadow.filter(ImageFilter.GaussianBlur(shadow_blur))
    img.alpha_composite(shadow)
    
    draw = ImageDraw.Draw(img)
    x = s_blur_px
    y = s_blur_px
    
    if gradient_colors:
        grad_img = get_gradient_image(width, height, gradient_colors[0], gradient_colors[1])
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, width, height], radius=radius, fill=gradient_alpha)
        grad_img.putalpha(mask)
        img.alpha_composite(grad_img, dest=(x, y))
    else:
        draw.rounded_rectangle([x, y, x+width, y+height], radius=radius, fill=color, outline=outline_color, width=outline_width)
        # Gradient border (Cam→Hồng) viền ngoài mỏng 3px 
        border_w = 3
        for i in range(height):
            ratio = i / max(height, 1)
            r = int(255 + (236 - 255) * ratio)
            g = int(107 + (72 - 107) * ratio)
            b = int(74 + (153 - 74) * ratio)
            c = (r, g, b, 120)
            # Cạnh trái
            draw.rectangle([x, y+i, x+border_w, y+i+1], fill=c)
            # Cạnh phải
            draw.rectangle([x+width-border_w, y+i, x+width, y+i+1], fill=c)
        for i in range(width):
            ratio = i / max(width, 1)
            r = int(255 + (236 - 255) * ratio)
            g = int(107 + (72 - 107) * ratio)
            b = int(74 + (153 - 74) * ratio)
            c = (r, g, b, 120)
            # Cạnh trên
            draw.rectangle([x+i, y, x+i+1, y+border_w], fill=c)
            # Cạnh dưới
            draw.rectangle([x+i, y+height-border_w, x+i+1, y+height], fill=c)
    return img, s_blur_px

def mask_image(img, radius):
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, img.width, img.height), radius=radius, fill=255)
    img.putalpha(mask)
    return img


def fit_image_contain(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    """Thu nhỏ ảnh cho vừa khung, giữ nguyên tỷ lệ — không crop, không phóng to."""
    im = im.convert("RGBA")
    w, h = im.size
    if w <= 0 or h <= 0:
        return im
    scale = min(max_w / w, max_h / h, 1.0)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    if (new_w, new_h) == (w, h):
        return im
    return im.resize((new_w, new_h), Image.Resampling.LANCZOS)

def create_shadow_bg(width, height, radius, shadow_offset=16, shadow_blur=40):
    s_blur_px = shadow_blur
    total_w = width + s_blur_px * 2
    total_h = height + s_blur_px * 2
    shadow = Image.new('RGBA', (total_w, total_h), (0,0,0,0))
    s_draw = ImageDraw.Draw(shadow)
    sx = s_blur_px
    sy = s_blur_px + shadow_offset
    s_draw.rounded_rectangle([sx, sy, sx+width, sy+height], radius=radius, fill=(0, 0, 0, 45))
    shadow = shadow.filter(ImageFilter.GaussianBlur(shadow_blur))
    return shadow, s_blur_px

def _line_pixel_width(text: str, font: ImageFont.FreeTypeFont) -> int:
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]


def _split_overlong_word(word: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    parts: list[str] = []
    buf = ""
    for ch in word:
        trial = buf + ch
        if _line_pixel_width(trial, font) <= max_width or not buf:
            buf = trial
        else:
            parts.append(buf)
            buf = ch
    if buf:
        parts.append(buf)
    return parts or [word]


def wrap_text_to_width(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Chia dòng theo bề rộng pixel thật, không theo số ký tự."""
    raw = (text or "").strip()
    if not raw:
        return [""]
    words = raw.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else f"{current} {word}"
        if _line_pixel_width(trial, font) <= max_width:
            current = trial
            continue
        if current:
            lines.append(current)
        if _line_pixel_width(word, font) <= max_width:
            current = word
        else:
            parts = _split_overlong_word(word, font, max_width)
            lines.extend(parts[:-1])
            current = parts[-1] if parts else ""
    if current:
        lines.append(current)
    return lines or [raw]


def _text_block_height(lines: list[str], font: ImageFont.FreeTypeFont, line_spacing: int, pad_y: int) -> int:
    if not lines:
        return pad_y * 2
    heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg = max(sum(heights) // len(heights), 1)
    return avg * len(lines) + line_spacing * max(0, len(lines) - 1) + pad_y * 2


def fit_card_text(
    text: str,
    font_path: str,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int = 40,
    pad_y: int = 40,
    line_spacing_ratio: float = 0.18,
) -> tuple[list[str], ImageFont.FreeTypeFont, int]:
    """Giảm cỡ chữ đến khi toàn bộ câu vừa khung. Không cắt từ."""
    raw = (text or "").strip() or " "
    size = int(start_size)
    best_lines = wrap_text_to_width(raw, ImageFont.truetype(font_path, size), max_width)
    best_font = ImageFont.truetype(font_path, size)
    best_h = _text_block_height(best_lines, best_font, max(8, int(size * line_spacing_ratio)), pad_y)
    while size >= min_size:
        font = ImageFont.truetype(font_path, size)
        spacing = max(8, int(size * line_spacing_ratio))
        lines = wrap_text_to_width(raw, font, max_width)
        overflow = any(_line_pixel_width(l, font) > max_width for l in lines)
        height = _text_block_height(lines, font, spacing, pad_y)
        best_lines, best_font, best_h = lines, font, height
        if not overflow and height <= max_height:
            return lines, font, height
        size -= 2
    return best_lines, best_font, best_h


def clamp_card_width(width: int) -> int:
    return min(max(int(width), 240), CARD_MAX_W)


def overlay_y(visual_top: int, blur: int = 0) -> int:
    """Y overlay FFmpeg (PNG gồm shadow) từ mép trên phần tử nhìn thấy."""
    return int(visual_top) - int(blur)


def clamp_top(visual_top: int, visual_h: int, lo: int, hi: int) -> int:
    h = int(visual_h)
    span = int(hi) - int(lo)
    if h >= span:
        return int(lo)
    return min(max(int(visual_top), int(lo)), int(hi) - h)


def stack_below(prev_bottom: int, height: int, gap: int = STACK_GAP, max_bottom: int = CONTENT_BOTTOM) -> int:
    top = prev_bottom + gap
    return clamp_top(top, height, CONTENT_TOP, max_bottom)


def make_y_expr(
    start: float,
    end: float,
    dest_y: int,
    rise_dur: float = RISE_DUR,
    sink_dur: float = SINK_DUR,
    rise_offset: int = 48,
    sink_offset: int = 32,
) -> str:
    """Rise-in cubic ease-out 0.3s, sink-out cubic ease-in 0.2s (design.md)."""
    scene_len = max(end - start, 0.01)
    if scene_len < (rise_dur + sink_dur + 0.05):
        rise_dur = min(rise_dur, scene_len * 0.45)
        sink_dur = min(sink_dur, scene_len * 0.35)
    rise_end = start + rise_dur
    sink_start = end - sink_dur
    rise_in = f"({dest_y}+{rise_offset}*pow(max(0\\,1-(t-{start})/{max(rise_dur, 0.01)}),3))"
    sink_out = (
        f"({dest_y}+{sink_offset}*pow(max(0\\,min(1\\,(t-{sink_start})/{max(sink_dur, 0.01)})),3))"
    )
    return f"if(lte(t,{rise_end}),{rise_in},if(lte(t,{sink_start}),{dest_y},{sink_out}))"


def make_scale_expr(start: float, dur: float = RISE_DUR, from_scale: float = 0.92, to_scale: float = 1.0) -> str:
    """Scale ease-out cubic, không bounce."""
    return (
        f"if(lte(t,{start}),{from_scale},"
        f"if(lte(t,{start+dur}),{from_scale}+({to_scale}-{from_scale})"
        f"*(1-pow(max(0\\,1-(t-{start})/{dur}),3)),{to_scale}))"
    )


def make_still_image_filter(in_ref: str, out_label: str, start: float, end: float) -> str:
    """Ảnh tĩnh + fade — không pan/zoom (user tắt Ken Burns trên ảnh)."""
    fade_out_st = max(end - SINK_DUR, start + 0.05)
    return (
        f"[{in_ref}:v]format=rgba,"
        f"fade=in:st={start}:d={RISE_DUR}:alpha=1,"
        f"fade=out:st={fade_out_st}:d={SINK_DUR}:alpha=1[{out_label}]"
    )


def make_kenburns_filter(in_ref: str, out_label: str, w: int, h: int, start: float, end: float) -> str:
    """Giữ tên cũ cho test/compat; ảnh không còn crop-pan."""
    del w, h
    return make_still_image_filter(in_ref, out_label, start, end)


def format_article_stamp(published_at: str = "", source: str = "") -> str:
    """Tem ngày giờ bài báo, ví dụ '17/08/2026 14:30 · VNExpress'."""
    date_part = ""
    raw = (published_at or "").strip()
    if raw:
        dt = None
        try:
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(raw)
        except Exception:
            dt = None
        if dt is None:
            try:
                dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except Exception:
                dt = None
        if dt is not None:
            date_part = dt.strftime("%d/%m/%Y")
            if dt.hour or dt.minute:
                date_part += dt.strftime(" %H:%M")
        else:
            date_part = raw[:16]
    bits = [p for p in (date_part, (source or "").strip()) if p]
    return " · ".join(bits)


def gen_chrome_chip(out_path: str, text: str, gradient: bool = False, font_size: int = 26) -> dict:
    """Chip header/footer Dark Glass — pill, chữ trắng."""
    text = (text or "").strip() or " "
    font = ImageFont.truetype(FONT_BOLD, font_size)
    bbox = font.getbbox(text)
    lw = bbox[2] - bbox[0]
    ascent, descent = font.getmetrics()
    lh = ascent + descent
    pad_x, pad_y = 22, 10
    chip_w, chip_h = lw + pad_x * 2, lh + pad_y * 2
    kwargs = {"radius": chip_h // 2, "shadow_blur": 18, "shadow_offset": 6, "accent_line": False}
    if gradient:
        kwargs["gradient_colors"] = (GRAD_C1, GRAD_C2)
    chip, blur = create_card_bg(chip_w, chip_h, **kwargs)
    draw = ImageDraw.Draw(chip)
    ty = blur + pad_y + (lh - (bbox[3] - bbox[1])) // 2 - bbox[1]
    draw.text((blur + pad_x, ty), text, font=font, fill=(255, 255, 255, 255))
    chip.save(out_path)
    return {"path": out_path, "w": chip_w, "h": chip_h, "blur": blur}

def gen_hook(out_dir, scene_idx, lines, category_text, img_path=None, font=None):
    lines = [str(l).strip() for l in (lines or []) if str(l).strip()] or [""]
    font_lbl = ImageFont.truetype(FONT_BOLD, 30)
    lw = font_lbl.getbbox(category_text)[2]
    ascent, descent = font_lbl.getmetrics()
    lh = ascent + descent
    pad_x, pad_y = 24, 12
    chip_w, chip_h = lw + pad_x*2, lh + pad_y*2
    chip, cs_blur1 = create_card_bg(chip_w, chip_h, radius=chip_h//2, gradient_colors=(GRAD_C1, GRAD_C2))
    draw = ImageDraw.Draw(chip)
    ty = cs_blur1 + pad_y + (lh - (font_lbl.getbbox(category_text)[3] - font_lbl.getbbox(category_text)[1]))//2 - font_lbl.getbbox(category_text)[1]
    draw.text((cs_blur1 + pad_x, ty), category_text, font=font_lbl, fill=(255,255,255,255))
    lbl_path = f"{out_dir}/s{scene_idx}_h_label.png"
    chip.save(lbl_path)
    
    font_hk = font or ImageFont.truetype(FONT_BLACK, 78)
    line_spacing = max(8, int(getattr(font_hk, "size", 78) * 0.18))
    pad_x, pad_y = 50, 40
    cap_heights = [font_hk.getbbox(l)[3] - font_hk.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights)
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * (len(lines)-1)) + pad_y*2
    max_w = max([font_hk.getbbox(l)[2] - font_hk.getbbox(l)[0] for l in lines])
    card_w = clamp_card_width(max_w + pad_x*2)
    
    card_bg, cs_blur2 = create_card_bg(card_w, total_h, radius=32) 
    draw = ImageDraw.Draw(card_bg)
    
    cy = cs_blur2 + pad_y + avg_cap_height//2
    for li, l in enumerate(lines):
        cx = cs_blur2 + card_w//2
        if li == 0:
            # Dòng đầu tiên: gradient text Cam→Hồng cho nổi bật
            text_img = Image.new('RGBA', (card_w, avg_cap_height + 20), (0,0,0,0))
            text_draw = ImageDraw.Draw(text_img)
            text_draw.text((card_w//2, (avg_cap_height+20)//2), l, font=font_hk, fill=(255,255,255,255), anchor="mm")
            # Tạo gradient mask
            grad = get_gradient_image(card_w, avg_cap_height + 20, GRAD_C1, GRAD_C2)
            # Dùng text làm mask
            text_mask = Image.new('L', text_img.size, 0)
            ImageDraw.Draw(text_mask).text((card_w//2, (avg_cap_height+20)//2), l, font=font_hk, fill=255, anchor="mm")
            grad.putalpha(text_mask)
            card_bg.alpha_composite(grad, dest=(cs_blur2, cy - avg_cap_height//2 - 5))
        else:
            draw.text((cx, cy), l, font=font_hk, fill=(255,255,255,255), anchor="mm")
        cy += avg_cap_height + line_spacing
        
    card_path = f"{out_dir}/s{scene_idx}_h_card.png"
    card_bg.save(card_path)
    result = {"label": lbl_path, "card": card_path, "lbl_w": chip_w, "lbl_h": chip_h, "card_w": card_w, "card_h": total_h, "cs1": cs_blur1, "cs2": cs_blur2}
    
    if img_path and os.path.exists(img_path):
        im = open_image_rgb(img_path)
        max_w, max_h = 900, HOOK_IMG_MAX_H
        w, h = im.size
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w*scale), int(h*scale)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im_rgba = im.convert("RGBA")
        im_rounded = mask_image(im_rgba, 32)
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(s_blur, s_blur))
        im_out = f"{out_dir}/s{scene_idx}_h_image.png"
        shadow.save(im_out)
        result.update({"image": im_out, "im_w": new_w, "im_h": new_h, "im_s": s_blur})
        
    return result

def gen_ending(out_dir, scene_idx, lines, font=None):
    font = font or ImageFont.truetype(FONT_BLACK, 70)
    line_spacing = max(8, int(getattr(font, "size", 70) * 0.18))
    pad_x, pad_y = 50, 40
    
    cap_heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 70
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * max(0, len(lines)-1)) + pad_y*2
    max_w = max([font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines]) if lines else 200
    card_w = clamp_card_width(max_w + pad_x*2)
    
    card_bg, cs_blur = create_card_bg(card_w, total_h, radius=32, gradient_colors=(GRAD_C1, GRAD_C2), gradient_alpha=235)
    draw = ImageDraw.Draw(card_bg)
    cy = cs_blur + pad_y + avg_cap_height//2
    for l in lines:
        cx = cs_blur + card_w//2
        draw.text((cx, cy), l, font=font, fill=(255, 255, 255, 255), anchor="mm")
        cy += avg_cap_height + line_spacing
    path = f"{out_dir}/s{scene_idx}_e_cta.png"
    card_bg.save(path)
    return {"card": path, "card_w": card_w, "card_h": total_h, "cs": cs_blur}

def gen_scene_a(out_dir, scene_idx, img_paths, lines, font=None):
    # img_paths is a list of image paths
    max_w, max_h = 900, LAYOUT_A_IMG_MAX_H
    if len(img_paths) >= 2:
        slot_w, slot_h = (max_w - 40) // 2, LAYOUT_A_IMG_MAX_H
        im1 = mask_image(fit_image_contain(open_image_rgb(img_paths[0]), slot_w, slot_h), 32)
        im2 = mask_image(fit_image_contain(open_image_rgb(img_paths[1]), slot_w, slot_h), 32)
        new_h = max(im1.height, im2.height)
        new_w = slot_w * 2 + 40
        combined = Image.new("RGBA", (new_w, new_h), (0, 0, 0, 0))
        combined.alpha_composite(im1, dest=((slot_w - im1.width) // 2, (new_h - im1.height) // 2))
        combined.alpha_composite(im2, dest=(slot_w + 40 + (slot_w - im2.width) // 2, (new_h - im2.height) // 2))
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(combined, dest=(s_blur, s_blur))
        
    else:
        im_rounded = mask_image(fit_image_contain(open_image_rgb(img_paths[0]), max_w, max_h), 32)
        new_w, new_h = im_rounded.size
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(s_blur, s_blur))

    im_out = f"{out_dir}/s{scene_idx}_a_image.png"
    shadow.save(im_out)
    
    font = font or ImageFont.truetype(FONT_BOLD, 60)
    line_spacing = max(8, int(getattr(font, "size", 60) * 0.18))
    pad_x, pad_y = 40, 20
    cap_heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 60
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * max(0, len(lines)-1)) + pad_y*2
    max_w_t = max([font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines]) if lines else 200
    card_w = clamp_card_width(max_w_t + pad_x*2)
    
    # Dark glass for consistency with design rules
    card_bg, cs_blur = create_card_bg(card_w, total_h, radius=32)
    draw = ImageDraw.Draw(card_bg)
    cy = cs_blur + pad_y + avg_cap_height//2
    for l in lines:
        cx = cs_blur + card_w//2
        draw.text((cx, cy), l, font=font, fill=(255,255,255,255), anchor="mm")
        cy += avg_cap_height + line_spacing
    cap_out = f"{out_dir}/s{scene_idx}_a_caption.png"
    card_bg.save(cap_out)
    return {"image": im_out, "caption": cap_out, "im_s": s_blur, "c_s": cs_blur, "im_w": new_w, "im_h": new_h, "c_w": card_w, "c_h": total_h}

def gen_scene_b(out_dir, scene_idx, target_num, label_text, img_path=None, is_peak=False):
    s_blur_val = 60 if is_peak else 40
    o_width = 4 if is_peak else 2
    o_color = (255, 107, 74, 200) if is_peak else (255, 255, 255, 76)

    test_text = str(target_num).strip()
    clean_num_str = test_text.replace(',', '.').replace('%', '').strip()
    has_percent = '%' in test_text
    
    is_num = True
    is_float = False
    decimals = 0

    try:
        max_val = float(clean_num_str)
        if '.' in clean_num_str:
            is_float = True
            decimals = len(clean_num_str.split('.')[1])
    except ValueError:
        is_num = False

    # Xác định chuỗi dài nhất có thể xuất hiện để tính kích thước canvas chính xác
    if is_num:
        if is_float:
            final_sample_text = f"{max_val:.{decimals}f}".replace('.', ',')
        else:
            final_sample_text = str(int(max_val))
        if has_percent:
            final_sample_text += "%"
    else:
        final_sample_text = test_text

    # Điều chỉnh font size linh hoạt theo độ dài chuỗi
    str_len = max(len(test_text), len(final_sample_text))
    if str_len <= 3:
        f_size = 250
    elif str_len <= 6:
        f_size = 200
    elif str_len <= 9:
        f_size = 150
    else:
        f_size = 110

    font_stat = ImageFont.truetype(FONT_BLACK, f_size)
    frames = 20

    # Xoá frame cũ của scene này: thư mục render dùng chung, chuỗi %03d sẽ nuốt cả frame thừa
    for stale in glob.glob(f"{out_dir}/s{scene_idx}_b_stat_*.png"):
        try:
            os.remove(stale)
        except OSError:
            pass
    
    # Tính bounding box chính xác chống cắt cạnh
    sample_bbox = font_stat.getbbox(final_sample_text)
    test_bbox = font_stat.getbbox(test_text)
    text_w = max(sample_bbox[2] - sample_bbox[0], test_bbox[2] - test_bbox[0])
    ascent, descent = font_stat.getmetrics()
    h = ascent + descent
    
    # Thêm lề an toàn 80px để không bao giờ bị cắt viền ký tự cuối
    img_w = text_w + 80
    img_h = h + 40
    
    for i in range(frames):
        img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        if is_num:
            val = (i / max(1, frames - 1)) * max_val
            if is_float:
                text = f"{val:.{decimals}f}".replace('.', ',')
            else:
                text = str(int(val))
            if has_percent:
                text += "%"
            alpha = 255
        else:
            text = test_text
            alpha = int((i / max(1, frames - 1)) * 255)
            
        cur_bbox = font_stat.getbbox(text)
        w = cur_bbox[2] - cur_bbox[0]
        x = (img_w - w) // 2 - cur_bbox[0]
        y = 20 + (h - (cur_bbox[3] - cur_bbox[1])) // 2 - cur_bbox[1]
        
        draw.text((x, y + 16), text, font=font_stat, fill=(0, 0, 0, int(40 * alpha / 255)))
        text_mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(text_mask).text((x, y), text, font=font_stat, fill=alpha)
        grad = get_gradient_image(img.width, img.height, GRAD_C1, GRAD_C2)
        grad.putalpha(text_mask)
        img.alpha_composite(grad)
        img.save(f"{out_dir}/s{scene_idx}_b_stat_{i:03d}.png")
        
    pad_x, pad_y = 40, 20
    lbl_lines, font_label, _ = fit_card_text(
        label_text, FONT_BOLD, CARD_MAX_W - pad_x * 2, LAYOUT_B_LABEL_BOTTOM - LAYOUT_B_LABEL_TOP,
        start_size=55, min_size=30, pad_y=pad_y,
    )
    cap_height = max(
        (font_label.getbbox(l)[3] - font_label.getbbox(l)[1]) for l in lbl_lines
    )
    line_gap = max(8, int(font_label.size * 0.2))
    w_lbl = max(font_label.getbbox(l)[2] - font_label.getbbox(l)[0] for l in lbl_lines)
    card_w = clamp_card_width(w_lbl + pad_x*2)
    card_h = cap_height * len(lbl_lines) + line_gap * (len(lbl_lines) - 1) + pad_y*2
    
    card_bg, cs_blur = create_card_bg(card_w, card_h, radius=32, shadow_blur=s_blur_val, outline_width=o_width, outline_color=o_color)
    draw = ImageDraw.Draw(card_bg)
    ly = cs_blur + pad_y + cap_height // 2
    for l in lbl_lines:
        draw.text((cs_blur + card_w//2, ly), l, font=font_label, fill=(255,255,255,255), anchor="mm")
        ly += cap_height + line_gap
    lbl_out = f"{out_dir}/s{scene_idx}_b_label.png"
    card_bg.save(lbl_out)
    result = {"stat_frames": f"{out_dir}/s{scene_idx}_b_stat_%03d.png", "label": lbl_out, "st_w": img_w, "st_h": img_h, "lbl_w": card_w, "lbl_h": card_h, "c_s": cs_blur}
    
    if img_path and os.path.exists(img_path):
        im = open_image_rgb(img_path)
        max_w, max_h = 700, 360
        w, h = im.size
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w*scale), int(h*scale)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im_rgba = im.convert("RGBA")
        im_rounded = mask_image(im_rgba, 32)
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(s_blur, s_blur))
        im_out = f"{out_dir}/s{scene_idx}_b_image.png"
        shadow.save(im_out)
        result.update({"image": im_out, "im_w": new_w, "im_h": new_h, "im_s": s_blur})
        
    return result

def gen_scene_c(out_dir, scene_idx, lines, img_path=None, font=None):
    lines = [str(l).strip() for l in (lines or []) if str(l).strip()] or [""]
    font = font or ImageFont.truetype(FONT_BOLD, 52 if img_path else 60)
    font_size = int(getattr(font, "size", 52))
    padding = 60
    line_spacing = max(12, int(font_size * 0.22))
    cap_heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 65
    
    pad_x = 10
    pad_y = int(font_size * 0.2)
    max_w = 0
    total_h = 0
    line_dimensions = []
    
    for line in lines:
        w = font.getbbox(line)[2] - font.getbbox(line)[0]
        w_png = w + pad_x * 2
        h_png = avg_cap_height + pad_y * 2
        line_dimensions.append((w_png, h_png))
        if w_png > max_w: max_w = w_png
        total_h += h_png
        
    total_h += line_spacing * max(0, len(lines) - 1)
    card_w = clamp_card_width(max_w + padding*2)
    card_h = total_h + padding*2
    
    card_img, s_blur = create_card_bg(card_w, card_h, radius=32)
    card_out = f"{out_dir}/s{scene_idx}_c_card.png"
    card_img.save(card_out)
    
    line_paths = []
    for i, line in enumerate(lines):
        w_png, h_png = line_dimensions[i]
        img = Image.new('RGBA', (w_png, h_png), (0,0,0,0))
        # Gradient text cho từng dòng — xen kẽ trắng và gradient
        if i % 2 == 0:
            # Gradient text Cam→Hồng
            text_mask = Image.new('L', (w_png, h_png), 0)
            ImageDraw.Draw(text_mask).text((w_png//2, h_png//2), line, font=font, fill=255, anchor="mm")
            grad = get_gradient_image(w_png, h_png, GRAD_C1, GRAD_C2)
            grad.putalpha(text_mask)
            img.alpha_composite(grad)
        else:
            draw = ImageDraw.Draw(img)
            draw.text((w_png//2, h_png//2), line, font=font, fill=(255,255,255,255), anchor="mm")
        l_out = f"{out_dir}/s{scene_idx}_c_line_{i}.png"
        img.save(l_out)
        line_paths.append(l_out)
        
    result = {"card": card_out, "lines": line_paths, "c_w": card_w, "c_h": card_h, "t_h": total_h, "s_blur": s_blur, "line_dims": line_dimensions}
    
    if img_path and os.path.exists(img_path):
        im = open_image_rgb(img_path)
        max_w, max_h = 700, LAYOUT_C_IMG_MAX_H
        w, h = im.size
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w*scale), int(h*scale)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im_rgba = im.convert("RGBA")
        im_rounded = mask_image(im_rgba, 32)
        shadow, i_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(i_blur, i_blur))
        im_out = f"{out_dir}/s{scene_idx}_c_image.png"
        shadow.save(im_out)
        result.update({"image": im_out, "im_w": new_w, "im_h": new_h, "im_s": i_blur})
        
    return result

def extract_quote_and_author(text: str) -> tuple[str, str]:
    """Tách câu trích dẫn và nguồn/tác giả trích dẫn."""
    quote_match = re.search(r'["“]([^"”]+)["”]', text)
    if quote_match:
        q_text = quote_match.group(1).strip()
        raw_author = text.replace(quote_match.group(0), "").strip(" :.,-")
        for kw in ["cho biết", "nhận định", "chia sẻ", "khẳng định", "nhấn mạnh", "nói rằng", "phát biểu"]:
            if kw in raw_author.lower():
                idx = raw_author.lower().find(kw)
                cand = raw_author[:idx].strip(" :.,-")
                if cand:
                    raw_author = cand
                else:
                    raw_author = raw_author[idx+len(kw):].strip(" :.,-")
                break
        if raw_author.lower().startswith("theo "):
            raw_author = raw_author[5:].strip()
        return q_text or text, raw_author.upper()[:35]
    
    for kw in ["cho biết", "nhận định", "chia sẻ", "khẳng định", "nhấn mạnh"]:
        if kw in text.lower():
            idx = text.lower().find(kw)
            before = text[:idx].strip(" ,.-:")
            after = text[idx+len(kw):].strip(" ,.-:")
            if len(after) >= 8:
                auth = before if not before.lower().startswith("theo") else before[5:].strip()
                return after, auth.upper()[:35]
                
    return text, ""

def extract_comparison_data(text: str) -> tuple[str, str, str, str, str] | None:
    """Tách dữ liệu so sánh 2 vế (trước/sau hoặc đối tượng 1/2)."""
    # Pattern 1: từ X xuống/lên/còn/sang Y
    m1 = re.search(r'(?:từ|giảm từ|tăng từ)\s+([\d,.]+)\s*(?:[a-zA-ZÀ-ỹ]*)\s+(?:xuống còn|xuống|lên|còn|sang|thành)\s+([\d,.]+)', text, re.IGNORECASE)
    if m1:
        return m1.group(1).strip().upper(), "TRƯỚC ĐÂY", m1.group(2).strip().upper(), "HIỆN NAY", "SO SÁNH QUY ĐỊNH"
    
    # Pattern 2: so với X (tăng/giảm/đạt) Y
    m2 = re.search(r'so với\s+([^,]+?)(?:,\s*|\s+)(?:tăng|giảm|đạt|là)\s+([\d,.]+\s*%?)', text, re.IGNORECASE)
    if m2:
        return m2.group(1).strip().upper()[:12], "MỐC SO SÁNH", m2.group(2).strip().upper(), "HIỆN TẠI", "KẾT QUẢ SO SÁNH"

    # Pattern 3: thay vì X ... nay Y
    m3 = re.search(r'thay vì\s+([^,]+?)(?:,\s*|\s+)(?:nay|hiện nay|giờ)\s+([^,.]+)', text, re.IGNORECASE)
    if m3:
        return m3.group(1).strip().upper()[:12], "TRƯỚC ĐÂY", m3.group(2).strip().upper()[:12], "HIỆN TẠI", "SO SÁNH THAY ĐỔI"
        
    return None

def extract_steps_data(text: str) -> dict | None:
    """Tách 2–4 bước tuần tự cho Layout F (timeline)."""
    t = (text or "").strip()
    if not t:
        return None
    numbered = re.findall(
        r'(?:bước|giai đoạn)\s*(\d)\s*[:.\-]?\s*([^.]{6,70}?)(?=(?:bước|giai đoạn)\s*\d|$)',
        t,
        flags=re.I,
    )
    items = []
    for n, raw in numbered:
        txt = raw.strip(" ,;:-")
        if len(txt) >= 4:
            items.append({"n": str(n), "text": txt[:42]})
    if len(items) >= 2:
        return {"title": "CÁC BƯỚC", "items": items[:4]}

    segs = re.findall(
        r'(?:trước hết|đầu tiên|tiếp theo|sau đó|cuối cùng|sau cùng)\s+([^.]{6,70})',
        t,
        flags=re.I,
    )
    items = []
    for i, raw in enumerate(segs, 1):
        txt = raw.strip(" ,;:-")
        if len(txt) >= 4:
            items.append({"n": str(i), "text": txt[:42]})
    if len(items) >= 2:
        return {"title": "CÁC BƯỚC", "items": items[:4]}
    return None


def extract_list_data(text: str) -> dict | None:
    """Tách danh mục ngắn (2–4 mục) cho Layout G."""
    t = (text or "").strip()
    if not t:
        return None
    m = re.search(r'(?:gồm|bao gồm|chỉ gồm|bao gồm có)\s+(.+?)(?:[.!?]|$)', t, flags=re.I)
    if not m:
        return None
    raw_items = re.split(r'\s*(?:,|và|cùng với|cùng)\s+', m.group(1))
    items = []
    for chunk in raw_items:
        item = chunk.strip(" .;:")
        if 1 <= len(item.split()) <= 6 and 2 <= len(item) <= 32:
            items.append(item)
    if len(items) >= 2:
        return {"title": "DANH MỤC", "items": items[:4]}
    return None


def extract_rank_data(text: str) -> dict | None:
    """Tách xếp hạng / danh hiệu cho Layout H (podium)."""
    t = (text or "").strip()
    if not t:
        return None
    m = re.search(r'\btop\s*(\d{1,3})\b', t, flags=re.I)
    if m:
        return {"value": f"TOP {m.group(1)}", "label": "XẾP HẠNG", "sub": ""}
    m = re.search(r'(?:đứng thứ|xếp thứ|hạng)\s*(\d{1,3})', t, flags=re.I)
    if m:
        return {"value": f"HẠNG {m.group(1)}", "label": "THỨ HẠNG", "sub": ""}
    m = re.search(r'huy chương\s+(vàng|bạc|đồng)', t, flags=re.I)
    if m:
        return {"value": m.group(1).upper(), "label": "HUY CHƯƠNG", "sub": ""}
    m = re.search(r'\b(thủ khoa|á khoa|quán quân)\b', t, flags=re.I)
    if m:
        return {"value": m.group(1).upper(), "label": "DANH HIỆU", "sub": ""}
    return None


def extract_note_data(text: str) -> dict | None:
    """Tách câu lưu ý / chưa chốt cho Layout I."""
    t = (text or "").strip()
    if not t:
        return None
    lowered = t.lower()
    rules = (
        ("chưa phải quyết định", "CHƯA CHỐT"),
        ("chưa chốt", "CHƯA CHỐT"),
        ("phương án lấy ý kiến", "CHƯA CHỐT"),
        ("cần nhớ", "CẦN NHỚ"),
        ("lưu ý", "LƯU Ý"),
        ("chú ý rằng", "CHÚ Ý"),
    )
    for kw, badge in rules:
        if kw in lowered:
            return {"badge": badge, "text": t[:110]}
    return None


def extract_place_data(text: str) -> dict | None:
    """Tách địa danh + fact ngắn cho Layout J."""
    t = (text or "").strip()
    if not t:
        return None
    patterns = (
        r"Thành phố Hồ Chí Minh",
        r"TP\.?\s*HCM",
        r"Hà Nội",
        r"Đà Nẵng",
        r"Cần Thơ",
        r"Huế",
        r"Hải Phòng",
        r"tỉnh\s+[A-ZÀ-ỸĐ][\wÀ-ỹđ ]{2,24}",
        r"thành phố\s+[A-ZÀ-ỸĐ][\wÀ-ỹđ ]{2,24}",
    )
    for pat in patterns:
        m = re.search(pat, t, flags=re.I)
        if not m:
            continue
        place = m.group(0).strip(" ,.")
        if place.upper().replace(" ", "") in ("TPHCM", "TP.HCM", "TP HCM"):
            place = "TP.HCM"
        fact = re.sub(re.escape(m.group(0)), " ", t, count=1, flags=re.I)
        fact = re.sub(r"\s+", " ", fact).strip(" ,.-")[:48]
        return {"place": place[:28], "fact": fact}
    return None

def detect_scene_layout(text: str, purpose: str = "explain", has_image: bool = False, stat_value: str = "") -> str:
    """
    Routing Layout: HOOK -> CTA -> E -> D -> H (hạng) -> B -> F -> G -> I (lưu ý) -> J (địa danh) -> A -> C.
    Không bịa Layout E khi không tách được 2 vế. Không coi 'chia sẻ video' là trích dẫn.
    """
    if purpose == "hook":
        return "HOOK"
    if purpose == "cta":
        return "CTA"

    body = (text or "").strip()
    lowered = body.lower()

    if extract_comparison_data(body):
        return "E"

    has_quotes = any(q in body for q in ['"', "“", "”"])
    speech_verbs = ("cho biết", "nhận định", "khẳng định", "nhấn mạnh", "nói rằng", "phát biểu")
    has_speech = any(kw in lowered for kw in speech_verbs)
    is_cta_share = bool(re.search(r"chia sẻ\s+(video|bài|link|cho bạn)", lowered))
    if (has_quotes or has_speech) and not is_cta_share:
        quote, author = extract_quote_and_author(body)
        if has_quotes or (author and len(quote) >= 12):
            return "D"

    if extract_rank_data(body):
        return "H"

    if purpose == "emphasize_stat" or (stat_value or "").strip() or extract_real_metric_or_stat(body):
        return "B"

    if extract_steps_data(body):
        return "F"
    if extract_list_data(body):
        return "G"
    if extract_note_data(body):
        return "I"
    if extract_place_data(body):
        return "J"

    if has_image:
        return "A"
    return "C"

def gen_scene_d(out_dir, scene_idx, quote_lines: list[str], author_text: str = "", font=None) -> dict:
    """
    Layout D — 'Trích dẫn nổi bật' (Quote Highlight).
    Thẻ Dark Glassmorphism, dấu ngoặc kép lớn màu Gradient Cam-Hồng, text canh giữa trang trọng.
    """
    font_quote_mark = ImageFont.truetype(FONT_BLACK, 130)
    font_quote = font or ImageFont.truetype(FONT_BOLD, 58)
    font_author = ImageFont.truetype(FONT_BOLD, 42)
    
    padding_x = 65
    padding_y = 55
    line_spacing = 24
    
    cap_heights = [font_quote.getbbox(l)[3] - font_quote.getbbox(l)[1] for l in quote_lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 58
    
    # Mỗi dòng là 1 PNG cao (avg + 20) và cách nhau line_spacing — card phải chừa đúng khoảng đó
    line_png_h = avg_cap_height + 20
    line_stride = line_png_h + line_spacing
    text_total_h = line_stride * len(quote_lines) - line_spacing if quote_lines else 0
    max_line_w = max([font_quote.getbbox(l)[2] - font_quote.getbbox(l)[0] for l in quote_lines]) if quote_lines else 300
    
    author_h = 62 if author_text else 0
    author_gap = 44 if author_text else 0
    quote_mark_h = 70
    
    card_w = clamp_card_width(max(max_line_w + padding_x * 2, 780))
    text_top = padding_y + quote_mark_h
    author_top = text_top + text_total_h + author_gap
    card_h = author_top + author_h + padding_y
    
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    
    # Vẽ dấu ngoặc kép “ màu Gradient ở góc trên bên trái
    q_w = font_quote_mark.getbbox("“")[2] - font_quote_mark.getbbox("“")[0]
    q_h = font_quote_mark.getbbox("“")[3] - font_quote_mark.getbbox("“")[1]
    q_img = Image.new('RGBA', (q_w + 30, q_h + 30), (0, 0, 0, 0))
    q_mask = Image.new('L', (q_w + 30, q_h + 30), 0)
    ImageDraw.Draw(q_mask).text((15, 10), "“", font=font_quote_mark, fill=255)
    q_grad = get_gradient_image(q_w + 30, q_h + 30, GRAD_C1, GRAD_C2)
    q_grad.putalpha(q_mask)
    q_img.alpha_composite(q_grad)
    
    card_bg.alpha_composite(q_img, dest=(s_blur + 40, s_blur + 25))
    
    card_out = f"{out_dir}/s{scene_idx}_d_card.png"
    card_bg.save(card_out)
    
    # Tạo từng dòng text trích dẫn để animate rise-in
    line_paths = []
    line_dimensions = []
    for i, line in enumerate(quote_lines):
        w = font_quote.getbbox(line)[2] - font_quote.getbbox(line)[0]
        w_png = w + 20
        h_png = avg_cap_height + 20
        line_dimensions.append((w_png, h_png))
        img = Image.new('RGBA', (w_png, h_png), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.text((w_png//2, h_png//2), line, font=font_quote, fill=(255, 255, 255, 255), anchor="mm")
        l_out = f"{out_dir}/s{scene_idx}_d_line_{i}.png"
        img.save(l_out)
        line_paths.append(l_out)
        
    author_out = None
    auth_w, auth_h = 0, 0
    if author_text:
        auth_w = font_author.getbbox(author_text)[2] - font_author.getbbox(author_text)[0] + 40
        auth_h = author_h
        auth_img = Image.new('RGBA', (auth_w, auth_h), (0, 0, 0, 0))
        chip_draw = ImageDraw.Draw(auth_img)
        chip_draw.rounded_rectangle([0, 0, auth_w, auth_h], radius=16, fill=(255, 255, 255, 25), outline=(255, 255, 255, 60), width=1)
        chip_draw.text((auth_w//2, auth_h//2), author_text, font=font_author, fill=(255, 200, 180, 240), anchor="mm")
        author_out = f"{out_dir}/s{scene_idx}_d_author.png"
        auth_img.save(author_out)
        
    return {
        "card": card_out,
        "lines": line_paths,
        "line_dims": line_dimensions,
        "author": author_out,
        "author_w": auth_w,
        "author_h": auth_h,
        "c_w": card_w,
        "c_h": card_h,
        "t_h": text_total_h,
        "text_top": text_top,
        "line_stride": line_stride,
        "author_top": author_top,
        "s_blur": s_blur
    }

def gen_scene_e(out_dir, scene_idx, left_val: str, left_lbl: str, right_val: str, right_lbl: str, title_text: str = "") -> dict:
    """
    Layout E — 'So sánh / Trước-Sau' (Comparison / Before-After).
    Thẻ 2 vế đối xứng nối nhau bằng mũi tên Gradient → phát sáng.
    """
    def get_fitting_font(text_str, max_w=280):
        for size in [76, 66, 56, 48, 40, 34]:
            f = ImageFont.truetype(FONT_BLACK, size)
            bbox = f.getbbox(text_str)
            if (bbox[2] - bbox[0]) <= max_w:
                return f
        return ImageFont.truetype(FONT_BLACK, 30)

    font_val_left = get_fitting_font(left_val, max_w=280)
    font_val_right = get_fitting_font(right_val, max_w=280)
    font_lbl = ImageFont.truetype(FONT_BOLD, 36)
    font_arrow = ImageFont.truetype(FONT_BLACK, 70)
    font_title = ImageFont.truetype(FONT_BOLD, 44)
    
    card_w = clamp_card_width(940)
    card_h = 440
    
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    
    if title_text:
        draw_card = ImageDraw.Draw(card_bg)
        draw_card.text((s_blur + card_w//2, s_blur + 45), title_text.upper(), font=font_title, fill=(255, 220, 200, 230), anchor="mm")
    
    box_w = 340
    box_h = 230
    box_left = Image.new('RGBA', (box_w, box_h), (0, 0, 0, 0))
    d_left = ImageDraw.Draw(box_left)
    d_left.rounded_rectangle([0, 0, box_w, box_h], radius=24, fill=(255, 255, 255, 18), outline=(255, 255, 255, 45), width=1)
    d_left.text((box_w//2, 80), left_val, font=font_val_left, fill=(210, 220, 240, 255), anchor="mm")
    d_left.text((box_w//2, 165), left_lbl.upper(), font=font_lbl, fill=(170, 185, 210, 230), anchor="mm")
    
    arr_w, arr_h = 90, 60
    arr_img = Image.new('RGBA', (arr_w, arr_h), (0, 0, 0, 0))
    d_arr = ImageDraw.Draw(arr_img)
    d_arr.rounded_rectangle([10, 24, 55, 36], radius=4, fill=(255, 255, 255, 255))
    d_arr.polygon([(50, 12), (82, 30), (50, 48)], fill=(255, 255, 255, 255))
    
    arr_grad = get_gradient_image(arr_w, arr_h, GRAD_C1, GRAD_C2)
    arr_mask = arr_img.split()[3]
    arr_grad.putalpha(arr_mask)
    arr_final = arr_grad
    
    box_right = Image.new('RGBA', (box_w, box_h), (0, 0, 0, 0))
    d_right = ImageDraw.Draw(box_right)
    d_right.rounded_rectangle([0, 0, box_w, box_h], radius=24, fill=(255, 107, 74, 30), outline=(255, 107, 74, 120), width=2)
    
    rv_w = font_val_right.getbbox(right_val)[2] - font_val_right.getbbox(right_val)[0] + 20
    rv_h = font_val_right.getbbox(right_val)[3] - font_val_right.getbbox(right_val)[1] + 20
    rv_img = Image.new('RGBA', (rv_w, rv_h), (0, 0, 0, 0))
    rv_mask = Image.new('L', (rv_w, rv_h), 0)
    ImageDraw.Draw(rv_mask).text((rv_w//2, rv_h//2), right_val, font=font_val_right, fill=255, anchor="mm")
    rv_grad = get_gradient_image(rv_w, rv_h, GRAD_C1, GRAD_C2)
    rv_grad.putalpha(rv_mask)
    rv_img.alpha_composite(rv_grad)
    
    box_right.alpha_composite(rv_img, dest=((box_w - rv_w)//2, 80 - rv_h//2))
    d_right.text((box_w//2, 165), right_lbl.upper(), font=font_lbl, fill=(255, 255, 255, 255), anchor="mm")
    
    y_boxes = s_blur + (card_h - box_h)//2 + (20 if title_text else 0)
    card_bg.alpha_composite(box_left, dest=(s_blur + 50, y_boxes))
    card_bg.alpha_composite(arr_final, dest=(s_blur + (card_w - arr_w)//2, y_boxes + (box_h - arr_h)//2))
    card_bg.alpha_composite(box_right, dest=(s_blur + card_w - box_w - 50, y_boxes))
    
    card_out = f"{out_dir}/s{scene_idx}_e_card.png"
    card_bg.save(card_out)
    
    return {
        "card": card_out,
        "c_w": card_w,
        "c_h": card_h,
        "s_blur": s_blur
    }

def gen_scene_f(out_dir, scene_idx, title: str, items: list[dict]) -> dict:
    """Layout F — Timeline / các bước (2–4 hàng đánh số)."""
    font_title = ImageFont.truetype(FONT_BOLD, 40)
    font_num = ImageFont.truetype(FONT_BLACK, 36)
    font_item = ImageFont.truetype(FONT_BOLD, 38)
    safe_items = [it for it in (items or []) if str(it.get("text", "")).strip()][:4]
    if not safe_items:
        safe_items = [{"n": "1", "text": "Theo dõi thông tin chính thức"}]

    card_w = clamp_card_width(940)
    row_h = 88
    pad_y = 36
    title_h = 52 if title else 0
    card_h = pad_y * 2 + title_h + row_h * len(safe_items) + 12 * max(0, len(safe_items) - 1)
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    draw = ImageDraw.Draw(card_bg)
    y = s_blur + pad_y
    if title:
        draw.text((s_blur + card_w // 2, y + 8), title.upper()[:28], font=font_title, fill=(255, 220, 200, 230), anchor="mt")
        y += title_h

    for i, it in enumerate(safe_items):
        n = str(it.get("n") or (i + 1))
        txt = str(it.get("text") or "").strip()[:42]
        circle = Image.new("RGBA", (56, 56), (0, 0, 0, 0))
        mask = Image.new("L", (56, 56), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 55, 55), fill=255)
        grad = get_gradient_image(56, 56, GRAD_C1, GRAD_C2)
        grad.putalpha(mask)
        nd = ImageDraw.Draw(grad)
        nd.text((28, 28), n, font=font_num, fill=(255, 255, 255, 255), anchor="mm")
        card_bg.alpha_composite(grad, dest=(s_blur + 36, y + 16))
        lines = wrap_text_to_width(txt, font_item, card_w - 160)
        line = " ".join(lines[:2])
        draw.text((s_blur + 110, y + row_h // 2), line, font=font_item, fill=(255, 255, 255, 255), anchor="lm")
        y += row_h + 12

    card_out = f"{out_dir}/s{scene_idx}_f_card.png"
    card_bg.save(card_out)
    return {"card": card_out, "c_w": card_w, "c_h": card_h, "s_blur": s_blur}


def gen_scene_g(out_dir, scene_idx, title: str, items: list[str]) -> dict:
    """Layout G — Danh sách pill xếp chồng (2–4 mục)."""
    font_title = ImageFont.truetype(FONT_BOLD, 40)
    font_item = ImageFont.truetype(FONT_BOLD, 40)
    safe_items = [str(x).strip() for x in (items or []) if str(x).strip()][:4]
    if not safe_items:
        safe_items = ["Theo dõi thông tin chính thức"]

    card_w = clamp_card_width(940)
    row_h = 78
    pad_y = 36
    title_h = 52 if title else 0
    card_h = pad_y * 2 + title_h + row_h * len(safe_items) + 10 * max(0, len(safe_items) - 1)
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    draw = ImageDraw.Draw(card_bg)
    y = s_blur + pad_y
    if title:
        draw.text((s_blur + card_w // 2, y + 8), title.upper()[:28], font=font_title, fill=(255, 220, 200, 230), anchor="mt")
        y += title_h

    pill_w = card_w - 72
    for item in safe_items:
        pill = Image.new("RGBA", (pill_w, row_h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([0, 0, pill_w - 1, row_h - 1], radius=20, fill=(255, 255, 255, 18), outline=(255, 255, 255, 50), width=1)
        bar = get_gradient_image(8, row_h - 20, GRAD_C1, GRAD_C2)
        pill.alpha_composite(bar, dest=(16, 10))
        lines = wrap_text_to_width(item[:36], font_item, pill_w - 50)
        pd.text((36, row_h // 2), lines[0], font=font_item, fill=(255, 255, 255, 255), anchor="lm")
        card_bg.alpha_composite(pill, dest=(s_blur + 36, y))
        y += row_h + 10

    card_out = f"{out_dir}/s{scene_idx}_g_card.png"
    card_bg.save(card_out)
    return {"card": card_out, "c_w": card_w, "c_h": card_h, "s_blur": s_blur}


def gen_scene_h(out_dir, scene_idx, value: str, label: str, sub: str = "") -> dict:
    """Layout H — Ranking / podium: hạng lớn + nhãn."""
    val = (value or "TOP").strip().upper()[:14]
    lbl = (label or "XẾP HẠNG").strip().upper()[:28]
    sub_t = (sub or "").strip()[:36]
    font_val = ImageFont.truetype(FONT_BLACK, 120 if len(val) <= 8 else 88)
    font_lbl = ImageFont.truetype(FONT_BOLD, 42)
    font_sub = ImageFont.truetype(FONT_SEMIBOLD, 36)

    card_w = clamp_card_width(940)
    card_h = 420 if sub_t else 360
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    draw = ImageDraw.Draw(card_bg)

    vb = font_val.getbbox(val)
    vw, vh = vb[2] - vb[0] + 24, vb[3] - vb[1] + 24
    v_mask = Image.new("L", (vw, vh), 0)
    ImageDraw.Draw(v_mask).text((vw // 2, vh // 2), val, font=font_val, fill=255, anchor="mm")
    v_grad = get_gradient_image(vw, vh, GRAD_C1, GRAD_C2)
    v_grad.putalpha(v_mask)
    card_bg.alpha_composite(v_grad, dest=(s_blur + (card_w - vw) // 2, s_blur + 70))
    draw.text((s_blur + card_w // 2, s_blur + 70 + vh + 28), lbl, font=font_lbl, fill=(255, 255, 255, 255), anchor="mt")
    if sub_t:
        draw.text((s_blur + card_w // 2, s_blur + 70 + vh + 78), sub_t, font=font_sub, fill=(255, 220, 200, 210), anchor="mt")

    card_out = f"{out_dir}/s{scene_idx}_h_rank.png"
    card_bg.save(card_out)
    return {"card": card_out, "c_w": card_w, "c_h": card_h, "s_blur": s_blur}


def gen_scene_i(out_dir, scene_idx, badge: str, body_text: str) -> dict:
    """Layout I — Chip LƯU Ý + câu nhấn mạnh."""
    badge_t = (badge or "LƯU Ý").strip().upper()[:16]
    body = (body_text or "").strip()[:120]
    font_badge = ImageFont.truetype(FONT_BLACK, 32)
    font_body = ImageFont.truetype(FONT_BOLD, 46)
    lines = wrap_text_to_width(body, font_body, 780)[:4]
    if not lines:
        lines = [body or "Theo dõi thông tin chính thức"]

    line_h = 58
    card_w = clamp_card_width(940)
    card_h = 90 + 56 + line_h * len(lines) + 40
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    draw = ImageDraw.Draw(card_bg)

    bb = font_badge.getbbox(badge_t)
    bw, bh = bb[2] - bb[0] + 36, bb[3] - bb[1] + 22
    chip = get_gradient_image(bw, bh, GRAD_C1, GRAD_C2)
    chip_mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(chip_mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=255)
    chip.putalpha(chip_mask)
    cd = ImageDraw.Draw(chip)
    cd.text((bw // 2, bh // 2), badge_t, font=font_badge, fill=(255, 255, 255, 255), anchor="mm")
    card_bg.alpha_composite(chip, dest=(s_blur + (card_w - bw) // 2, s_blur + 36))

    y = s_blur + 36 + bh + 28
    for line in lines:
        draw.text((s_blur + card_w // 2, y), line, font=font_body, fill=(255, 255, 255, 255), anchor="mt")
        y += line_h

    card_out = f"{out_dir}/s{scene_idx}_i_note.png"
    card_bg.save(card_out)
    return {"card": card_out, "c_w": card_w, "c_h": card_h, "s_blur": s_blur}


def gen_scene_j(out_dir, scene_idx, place: str, fact: str, img_path=None) -> dict:
    """Layout J — Địa danh lớn + fact ngắn; ảnh Wikipedia/bài dưới card nếu có."""
    place_t = (place or "").strip()[:28] or "VIỆT NAM"
    fact_t = (fact or "").strip()[:48]
    font_place = ImageFont.truetype(FONT_BLACK, 72 if len(place_t) <= 16 else 52)
    font_fact = ImageFont.truetype(FONT_BOLD, 40)

    card_w = clamp_card_width(940)
    card_h = 340
    card_bg, s_blur = create_card_bg(card_w, card_h, radius=32)
    draw = ImageDraw.Draw(card_bg)

    pb = font_place.getbbox(place_t)
    pw, ph = pb[2] - pb[0] + 20, pb[3] - pb[1] + 16
    p_mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(p_mask).text((pw // 2, ph // 2), place_t, font=font_place, fill=255, anchor="mm")
    p_grad = get_gradient_image(pw, ph, GRAD_C1, GRAD_C2)
    p_grad.putalpha(p_mask)
    card_bg.alpha_composite(p_grad, dest=(s_blur + (card_w - pw) // 2, s_blur + 70))
    if fact_t:
        flines = wrap_text_to_width(fact_t, font_fact, 800)[:2]
        draw.text((s_blur + card_w // 2, s_blur + 70 + ph + 36), flines[0], font=font_fact, fill=(255, 255, 255, 240), anchor="mt")

    card_out = f"{out_dir}/s{scene_idx}_j_place.png"
    card_bg.save(card_out)
    result = {"card": card_out, "c_w": card_w, "c_h": card_h, "s_blur": s_blur}
    if img_path and os.path.exists(img_path):
        im = open_image_rgb(img_path)
        max_w, max_h = 700, LAYOUT_C_IMG_MAX_H
        w, h = im.size
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im_rounded = mask_image(im.convert("RGBA"), 32)
        shadow, i_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(i_blur, i_blur))
        im_out = f"{out_dir}/s{scene_idx}_j_image.png"
        shadow.save(im_out)
        result.update({"image": im_out, "im_w": new_w, "im_h": new_h, "im_s": i_blur})
    return result

def gen_progress_bar(out_dir):
    w = 192
    h = 6
    bg = Image.new('RGBA', (w, h), (255, 255, 255, 38))
    fg = get_gradient_image(w, h, GRAD_C1, GRAD_C2) 
    bg.save(f"{out_dir}/prog_bg.png")
    fg.save(f"{out_dir}/prog_fg.png")
    return {"bg": f"{out_dir}/prog_bg.png", "fg": f"{out_dir}/prog_fg.png"}

def align_scenes_with_words(scenes_data: list[dict], word_segments: list[dict], total_duration: float) -> list[Scene]:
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
        if s_len == 0: continue

        start_time = word_segments[min(word_idx, total_words - 1)]["start"]
        end_idx = min(word_idx + s_len - 1, total_words - 1)
        end_time = word_segments[end_idx]["end"]
        if i == len(scenes_data) - 1:
            end_time = max(end_time, total_duration)

        word_idx = end_idx + 1
        
        visual_elements = []
        for j, v_raw in enumerate(s_raw.get("visuals", [])):
            v_st = v_raw.get("start", round(start_time + 0.3, 2))
            v_en = v_raw.get("end", round(end_time - 0.2, 2))
            visual_elements.append(VisualElement(
                id=f"scene_{i+1}_vis_{j+1}",
                type=v_raw.get("type", "image"),
                asset_query=v_raw.get("asset_query", ""),
                asset_path=v_raw.get("asset_path"),
                text=v_raw.get("text", ""),
                value=v_raw.get("value", ""),
                start=v_st,
                end=v_en,
                scale=v_raw.get("scale", 0.70)
            ))

        aligned_scenes.append(Scene(
            scene=i + 1,
            start=round(start_time, 2),
            end=round(end_time, 2),
            purpose=purpose,
            visual_intent=s_raw.get("visual_intent", "identify_entity"),
            entities=s_raw.get("entities", []),
            text=s_text,
            card_text=s_raw.get("card_text", ""),
            stat_data=s_raw.get("stat_data", {}) or {},
            quote_data=s_raw.get("quote_data", {}) or {},
            compare_data=s_raw.get("compare_data", {}) or {},
            steps_data=s_raw.get("steps_data", {}) or {},
            list_data=s_raw.get("list_data", {}) or {},
            rank_data=s_raw.get("rank_data", {}) or {},
            note_data=s_raw.get("note_data", {}) or {},
            place_data=s_raw.get("place_data", {}) or {},
            layout_type=s_raw.get("layout_type", ""),
            enable_image=s_raw.get("enable_image", True),
            visuals=visual_elements
        ))

    return aligned_scenes


def split_text_into_lines(text, max_words=5):
    words = text.split()
    lines = []
    curr = []
    for w in words:
        curr.append(w)
        if len(curr) >= max_words:
            lines.append(" ".join(curr))
            curr = []
    if curr:
        lines.append(" ".join(curr))
    return lines

def clean_text_from_dates_and_ordinals(text: str) -> str:
    """Loại bỏ các cụm ngày tháng, năm, thứ, lần, lớp, giờ, số văn bản khỏi chuỗi để không bị bắt nhầm thành số liệu nổi bật."""
    if not text:
        return ""
    t = text
    # 1. Xóa định dạng ngày/tháng dạng số có gạch: ngày 20/07/2026, 20/07, 20-07
    t = re.sub(r'(?:ngày\s*)?\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b', ' ', t, flags=re.I)
    # 2. Xóa định dạng ngày tháng chữ: ngày 15 tháng 8 năm 2026, ngày 15, tháng 8, năm 2026
    t = re.sub(r'ngày\s*\d{1,2}(?:\s*tháng\s*\d{1,2})?(?:\s*năm\s*\d{4})?', ' ', t, flags=re.I)
    t = re.sub(r'tháng\s*\d{1,2}(?:\s*năm\s*\d{4})?', ' ', t, flags=re.I)
    t = re.sub(r'năm\s*\d{4}', ' ', t, flags=re.I)
    t = re.sub(r'\b(202[0-9]|201[0-9]|199[0-9])\b', ' ', t) # Năm 4 chữ số
    # 3. Xóa thông tư, nghị định, quyết định, luật, điều, khoản
    t = re.sub(r'\b(thông\s*tư|nghị\s*định|quyết\s*định|văn\s*bản|luật|điều|khoản|mục)\s*(?:số)?\s*\d+[a-zA-Z0-9_\-/]*\b', ' ', t, flags=re.I)
    # 4. Xóa thứ, lần, đợt, lớp, khối, kỳ, tập, phần, bước, số, câu, đề
    t = re.sub(r'\b(thứ|lần|đợt|lớp|khối|kỳ|tập|phần|bước|số|câu|đề|môn|bài)\s*(?:thứ|số)?\s*\d+\b', ' ', t, flags=re.I)
    # 5. Xóa giờ phút
    t = re.sub(r'\b\d{1,2}h(?:\d{1,2})?\b', ' ', t, flags=re.I)
    t = re.sub(r'\b\d{1,2}\s*(?:giờ|phút|giây)\b', ' ', t, flags=re.I)
    # 6. Xóa tên kênh, 24h, 24/7
    t = re.sub(r'@?[a-zA-Z0-9_-]*24h\b', ' ', t, flags=re.I)
    t = re.sub(r'\b24/7\b', ' ', t)
    return t.strip()

def convert_vietnamese_number_words(text: str) -> str:
    """Chuyển đổi các cụm từ số bằng chữ tiếng Việt sang chữ số (ví dụ: 'ba trăm hai mươi sáu' -> '326')."""
    if not text:
        return ""
    
    UNIT_MAP = {
        "không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4,
        "năm": 5, "lăm": 5, "nhất": 1, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9
    }
    
    t = re.sub(r'\bmột\s+trăm\s+phần\s+trăm\b', '100%', text, flags=re.I)
    t = re.sub(r'(\d+)\s+phần\s+trăm\b', r'\1%', t, flags=re.I)
    
    def replace_hundreds(m):
        w_hundred = m.group(1).lower()
        w_tens = m.group(2).lower() if m.group(2) else ""
        w_units = m.group(3).lower() if m.group(3) else ""
        
        h_val = UNIT_MAP.get(w_hundred, 1) * 100
        t_val = 0
        if "mươi" in w_tens or "chục" in w_tens:
            ten_digit = w_tens.split()[0]
            t_val = UNIT_MAP.get(ten_digit, 1) * 10
        elif "mười" in w_tens:
            t_val = 10
        elif "linh" in w_tens or "lẻ" in w_tens:
            t_val = 0
            
        u_val = UNIT_MAP.get(w_units, 0) if w_units else 0
        return str(h_val + t_val + u_val)

    t = re.sub(
        r'\b(không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\s+trăm(?:\s+(linh|lẻ|mười|[a-zà-ỹ]+\s+mươi|[a-zà-ỹ]+\s+chục))?(?:\s+(không|một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín))?\b',
        replace_hundreds,
        t,
        flags=re.I
    )

    def replace_tens(m):
        prefix = m.group(1).lower()
        unit = m.group(2).lower() if m.group(2) else ""
        if prefix == "mười":
            t_val = 10
        else:
            ten_digit = prefix.split()[0]
            t_val = UNIT_MAP.get(ten_digit, 1) * 10
        u_val = UNIT_MAP.get(unit, 0) if unit else 0
        return str(t_val + u_val)

    t = re.sub(
        r'\b(mười|[a-zà-ỹ]+\s+mươi|[a-zà-ỹ]+\s+chục)(?:\s+(không|một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín))?\b',
        replace_tens,
        t,
        flags=re.I
    )
    
    return t

def extract_real_metric_or_stat(text: str, visuals: Optional[list] = None) -> Optional[tuple[str, str]]:
    """
    Trích xuất số liệu / chỉ số THỰC SỰ nổi bật từ văn bản hoặc visual elements.
    Loại bỏ hoàn toàn ngày tháng, năm, lần thi, thứ tự...
    Trả về: (display_value, label_text) hoặc None nếu không có số liệu thực.
    """
    # 0. Kiểm tra nếu có visual element do user hoặc script định nghĩa sẵn
    if visuals:
        for v in visuals:
            v_type = getattr(v, "type", "") if not isinstance(v, dict) else v.get("type", "")
            v_val = getattr(v, "value", "") if not isinstance(v, dict) else v.get("value", "")
            v_txt = getattr(v, "text", "") if not isinstance(v, dict) else v.get("text", "")
            val_to_check = v_val or v_txt
            if (v_type == "stat" or val_to_check) and val_to_check:
                stat_from_vis = extract_real_metric_or_stat(val_to_check)
                if stat_from_vis:
                    return stat_from_vis
                nums = re.findall(r'\d+', val_to_check)
                if nums:
                    return nums[0], "SỐ LIỆU NỔI BẬT"

    if not text:
        return None

    # 1. Chuyển đổi chữ số tiếng Việt sang số (ba trăm hai mươi sáu -> 326)
    text_with_digits = convert_vietnamese_number_words(text)
    cleaned = clean_text_from_dates_and_ordinals(text_with_digits)

    # 2. Điểm số: '28,63 điểm', '28.63', '9.5 điểm', '10 điểm', '28,63'
    score_match = re.search(r'(\d+[\.,]\d+|\b10\b|\b[7-9]\b)\s*(?:điểm|đ)', cleaned, flags=re.I)
    if score_match:
        val = score_match.group(1).replace('.', ',')
        return val, "ĐIỂM XÉT TUYỂN"

    # 3. Phần trăm: '100%', '85%', '0.5%'
    pct_match = re.search(r'(\d+[\.,]?\d*)\s*%', cleaned)
    if pct_match:
        val = pct_match.group(1).replace('.', ',') + "%"
        return val, "TỶ LỆ NỔI BẬT"

    # 4. Tiền tệ: '50 triệu', '1,2 tỷ', '500.000 VNĐ'
    money_match = re.search(r'(\d+[\.,]?\d*)\s*(triệu|tỷ|nghìn|usd|đồng|vnđ)', cleaned, flags=re.I)
    if money_match:
        unit = money_match.group(2).upper()
        val = money_match.group(1).replace('.', ',')
        return f"{val} {unit}", "KINH PHÍ / HỌC PHÍ"

    # 5. Số lượng thí sinh, học sinh, trường, chỉ tiêu:
    count_match = re.search(r'(\d+[\.,]?\d*)\s*(thí sinh|học sinh|sinh viên|chỉ tiêu|trường|cơ sở|suất|chỗ)', cleaned, flags=re.I)
    if count_match:
        unit = count_match.group(2).upper()
        val = count_match.group(1).replace('.', ',')
        return val, f"SỐ LƯỢNG {unit}"

    # 6. Xếp hạng Top / Hạng: 'top 1', 'top 5', 'hạng 1'
    top_match = re.search(r'\b(top|hạng|thứ hạng)\s*(\d+)\b', cleaned, flags=re.I)
    if top_match:
        return f"TOP {top_match.group(2)}", "XẾP HẠNG"

    # 7. Số thập phân rõ ràng (ví dụ 28.63 / 28,63 độc lập trong câu)
    decimal_match = re.search(r'\b(\d{1,2}[\.,]\d{1,3})\b', cleaned)
    if decimal_match:
        val = decimal_match.group(1).replace('.', ',')
        return val, "SỐ LIỆU NỔI BẬT"

    # 8. Số nguyên lớn (>= 10, loại trừ năm)
    raw_nums = re.findall(r'\b\d{2,}\b', cleaned)
    if raw_nums:
        valid_nums = [int(n) for n in raw_nums if int(n) < 1900 or int(n) > 2099]
        if valid_nums:
            max_num = max(valid_nums)
            return str(max_num), "SỐ LIỆU NỔI BẬT"

    # 9. Từ khóa danh hiệu so sánh nổi bật
    comp_match = re.search(r'\b(thủ khoa|á khoa|quán quân|dẫn đầu|độc tôn|kỷ lục)\b', cleaned, flags=re.I)
    if comp_match:
        return comp_match.group(1).upper(), "DANH HIỆU NỔI BẬT"

    return None

def generate_visual_storyboard(
    script_data: dict,
    word_segments: list[dict],
    duration: float,
    channel_handle: str = CHANNEL_HANDLE,
    category_title: str = CHANNEL_DISPLAY_NAME
) -> VisualStoryboard:
    storyboard = VisualStoryboard(duration=duration)

    scenes_raw = script_data.get("scenes", [])
    if scenes_raw:
        storyboard.scenes = align_scenes_with_words(scenes_raw, word_segments, duration)
    else:
        # Fallback if no scenes found
        hook_end = min(3.5, duration/2)
        storyboard.scenes = [
            Scene(scene=1, start=0.0, end=hook_end, purpose="hook", text=script_data.get("hook", "")),
            Scene(scene=2, start=hook_end, end=duration-4.0, purpose="explain", text=script_data.get("body", "")),
            Scene(scene=3, start=duration-4.0, end=duration, purpose="cta", text=script_data.get("ending", ""))
        ]

    for sc in storyboard.scenes:
        if not getattr(sc, "steps_data", None):
            sc.steps_data = extract_steps_data(sc.text) or {}
        if not getattr(sc, "list_data", None):
            sc.list_data = extract_list_data(sc.text) or {}
        if not getattr(sc, "rank_data", None):
            sc.rank_data = extract_rank_data(sc.text) or {}
        if not getattr(sc, "note_data", None):
            sc.note_data = extract_note_data(sc.text) or {}
        if not getattr(sc, "place_data", None):
            sc.place_data = extract_place_data(sc.text) or {}
        if sc.layout_type:
            continue
        stat_info = extract_real_metric_or_stat(sc.text, sc.visuals)
        has_valid_img = any(v.asset_path and os.path.exists(v.asset_path) for v in sc.visuals)
        stat_value = ""
        if stat_info:
            stat_value = stat_info[0]
            sc.stat_data = sc.stat_data or {"value": stat_info[0], "label": stat_info[1]}
        if not sc.steps_data:
            sc.steps_data = extract_steps_data(sc.text) or {}
        if not sc.list_data:
            sc.list_data = extract_list_data(sc.text) or {}
        if not sc.rank_data:
            sc.rank_data = extract_rank_data(sc.text) or {}
        if not sc.note_data:
            sc.note_data = extract_note_data(sc.text) or {}
        if not sc.place_data:
            sc.place_data = extract_place_data(sc.text) or {}
        sc.layout_type = detect_scene_layout(sc.text, sc.purpose, has_valid_img, stat_value)

    # Global elements metadata for compatibility
    storyboard.elements = [
        VisualElement(id="global_badge", type="badge", text=category_title, layer=4),
        VisualElement(id="global_progress", type="progress_bar", layer=5),
        VisualElement(id="global_watermark", type="watermark", text=channel_handle, layer=6),
        VisualElement(id="global_hook_card", type="hook_card", layer=3),
        VisualElement(id="global_image", type="image", layer=3)
    ]

    return storyboard

def extract_stat_highlights(script_data: dict, word_segments: list[dict], hook_end_time: float = 3.3) -> list[dict]:
    body_text = script_data.get("body", "")
    matches = re.findall(r'(\d+[\d,\.]*)\s*([a-zA-ZÀ-ỹ%]+)?', body_text)
    stats = []
    for m in matches:
        val_str = m[0]
        matching_seg = next((w for w in word_segments if val_str in w.get("text", "") or val_str in w.get("word", "")), None)
        st = max(hook_end_time, matching_seg["start"] if matching_seg else hook_end_time + 1.0)
        en = st + 2.5
        stats.append({
            "value": val_str,
            "start": round(st, 2),
            "end": round(en, 2)
        })
    if not stats:
        stats.append({"value": "100%", "start": round(hook_end_time + 1.0, 2), "end": round(hook_end_time + 3.5, 2)})
    return stats

generate_visual_plan = generate_visual_storyboard
VisualPlan = VisualStoryboard

def build_composed_ass(
    visual_plan: VisualStoryboard,
    subtitle_events: list[dict],
    script_data: dict,
    output_ass_path: str
):
    ass_header = f"""[Script Info]
Title: AI Short Video Factory - Composed Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Be Vietnam Pro,54,&H00FFFFFF,&H000000FF,&H40000000,&H00000000,1,0,0,0,100,100,0,0,1,6,3,2,40,40,{SUBTITLE_MARGIN_V},1
Style: Glow,Be Vietnam Pro,54,&H004AE5FF,&H000000FF,&H40000000,&H00000000,1,0,0,0,100,100,0,0,1,6,3,2,40,40,{SUBTITLE_MARGIN_V},1
Style: CatBadge,Be Vietnam Pro,45,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,4,0,2,20,20,180,1
Style: ProgressBar,Be Vietnam Pro,10,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,2,0,0,0,1
Style: WatermarkStyle,Be Vietnam Pro,35,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,2,0,3,30,30,1750,1
Style: StatCard,Be Vietnam Pro,80,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,5,0,2,20,20,800,1
Style: HookStyle,Be Vietnam Pro,95,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,8,0,2,20,20,500,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
; Global Elements: BẢN TIN GIÁO DỤC | @bantingiaoduc.ai | ProgressBar
"""
    events = []
    
    hook_scene = next((s for s in visual_plan.scenes if s.purpose == "hook"), None)
    hook_end_time = hook_scene.end if hook_scene else 0.0
    
    cta_scene = next((s for s in visual_plan.scenes if s.purpose == "cta"), None)
    cta_start_time = cta_scene.start if cta_scene else float('inf')

    for seg in subtitle_events:
        t_start = seg["start"]
        t_end = seg["end"]
        start_str = format_time_ass(t_start)
        end_str = format_time_ass(t_end)
        text_clean = seg["text"].strip()

        if t_start >= cta_start_time:
            events.append(f"Dialogue: 1,{start_str},{end_str},Default,,0,0,0,,{text_clean}\n")
        elif t_start < hook_end_time:
            continue
        else:
            events.append(f"Dialogue: 1,{start_str},{end_str},Default,,0,0,0,,{text_clean}\n")

    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        for ev in events:
            f.write(ev)
    print(f"✨ [Visual Composer] Đã biên dịch Subtitles chuẩn xác vào {output_ass_path}")

def generate_background_if_needed():
    bg_dir = "assets/backgrounds/gradient"
    ensure_dir(bg_dir)
    bg_path = f"{bg_dir}/gradient_orange_pink_still.mp4"
    if not os.path.exists(bg_path):
        print("Tạo nền gradient tối sâu...")
        w, h = WIDTH // 10, HEIGHT // 10
        # Nền gần đen — chỉ hơi tím nhẹ để không phẳng hoàn toàn
        img = Image.new('RGB', (w, h), (8, 5, 18))
        draw = ImageDraw.Draw(img)
        
        # Blobs NHỎ hơn và MỜ hơn — chỉ là vệt sáng xa xa, không chói
        c_orange_dim = (140, 55, 35)   # Cam tối
        c_pink_dim = (120, 35, 80)     # Hồng tối  
        c_blue_dim = (30, 50, 110)     # Xanh lam rất tối
        
        blobs = [
            (-25, -15, 80, c_orange_dim),
            (w - 50, h - 60, 90, c_pink_dim),
            (-15, h // 2 - 20, 60, c_pink_dim),
            (w - 40, h // 3, 70, c_orange_dim),
            (15, h // 2 + 20, 50, c_blue_dim),
            (w // 2 - 25, h - 35, 55, c_orange_dim)
        ]
        for bx, by, br, bcolor in blobs:
            draw.ellipse([bx, by, bx+br, by+br], fill=bcolor)
            
        # Blur cực mạnh — blobs chỉ là ánh hào quang mờ
        img = img.filter(ImageFilter.GaussianBlur(30))
        img = img.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)
        
        # Giảm sáng thêm 40% để nền THỰC SỰ tối
        from PIL import ImageEnhance
        img = ImageEnhance.Brightness(img).enhance(0.6)
        
        png_path = f"{bg_dir}/gradient_orange_pink.png"
        img.save(png_path)
        # Nền tĩnh lặp — không zoompan (ảnh nội dung cũng không pan)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loop", "1", "-i", png_path,
                "-t", "16", "-vf", "scale=1080:1920,fps=25",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
                bg_path,
            ],
            check=True,
        )
    return bg_path

def render_storyboard_video(
    audio_path: str,
    subtitle_ass_path: str,
    bg_file: str,
    output_video_path: str,
    storyboard: Optional[VisualStoryboard] = None,
    timeout_sec: int = 180,
    category_title: str = CHANNEL_DISPLAY_NAME,
    **kwargs
):
    peak_idx = -1
    if storyboard:
        # Tìm scene chứa con số ấn tượng nhất, hoặc hook làm peak
        for i, s in enumerate(storyboard.scenes):
            if s.layout_type == "B":
                peak_idx = i
                break
        if peak_idx == -1:
            peak_idx = 0 # Default hook

    # Lấy background từ generator nếu không có bg_file hợp lệ, hoặc luôn luôn dùng generator
    gen_bg_file = generate_background_if_needed()
    out_dir = "output/.temp_render"
    ensure_dir(out_dir)
    
    prog_data = gen_progress_bar(out_dir)
    
    inputs = []
    input_idx = 0
    filters = []
    
    inputs.extend(["-stream_loop", "-1", "-i", gen_bg_file])
    bg_idx = input_idx; input_idx += 1
    filters.append(f"[{bg_idx}:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT}[base]")
    last_v = "base"
    
    if not storyboard:
        cmd = ["ffmpeg", "-y", "-stream_loop", "-1", "-i", gen_bg_file, "-i", audio_path, "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={subtitle_ass_path.replace(chr(92), '/')}", "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p", "-shortest", output_video_path]
        subprocess.run(cmd, check=True)
        return

    def fade_png(in_idx: int, out_label: str, t0: float, t1: float) -> str:
        fade_out_st = max(t1 - SINK_DUR, t0 + 0.05)
        return (
            f"[{in_idx}:v]format=rgba,fade=in:st={t0}:d={RISE_DUR}:alpha=1,"
            f"fade=out:st={fade_out_st}:d={SINK_DUR}:alpha=1[{out_label}]"
        )

    for idx, sc in enumerate(storyboard.scenes):
        st = sc.start
        en = sc.end
        display_text = (getattr(sc, "card_text", "") or sc.text).strip()
        if sc.layout_type == "E":
            user_cd = getattr(sc, "compare_data", {}) or {}
            if not (user_cd.get("left_val", "").strip() and user_cd.get("right_val", "").strip()) and not extract_comparison_data(display_text):
                sc.layout_type = "C"
        if sc.layout_type == "B":
            user_stat = getattr(sc, "stat_data", {}) or {}
            if not user_stat.get("value", "").strip() and not extract_real_metric_or_stat(display_text, sc.visuals):
                sc.layout_type = "C"
        if sc.layout_type == "H":
            user_rd = getattr(sc, "rank_data", {}) or {}
            if not user_rd.get("value", "").strip() and not extract_rank_data(display_text):
                sc.layout_type = "C"
        if sc.layout_type == "J":
            user_pd = getattr(sc, "place_data", {}) or {}
            if not user_pd.get("place", "").strip() and not extract_place_data(display_text):
                sc.layout_type = "C"

        if sc.layout_type == "HOOK":
            cat_text = kwargs.get("category_title", category_title) or CHANNEL_DISPLAY_NAME
            enable_img = getattr(sc, "enable_image", True)
            img_path = next((v.asset_path for v in sc.visuals if v.asset_path and os.path.exists(v.asset_path)), None) if enable_img else None
            lines, font_hk, _ = fit_card_text(
                display_text, FONT_BLACK, CARD_MAX_W - 100, HOOK_CARD_MAX_H,
                start_size=78, min_size=44, pad_y=40,
            )
            data = gen_hook(out_dir, sc.scene, lines, cat_text, img_path, font=font_hk)

            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1

            hc_y = overlay_y(HOOK_CARD_TOP, data["cs2"])
            expr_hc = make_y_expr(st+0.3, en, hc_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st+0.3}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[v_hc_{idx}]")
            filters.append(f"[{last_v}][v_hc_{idx}]overlay=x='(W-({data['card_w']}+{data['cs2']}*2))/2':y='{expr_hc}':enable='between(t,{st+0.3},{en})'[vo3_{idx}]")
            last_v = f"vo3_{idx}"

            if "image" in data:
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                im_top = stack_below(
                    HOOK_CARD_TOP + data["card_h"] + data["cs2"],
                    data["im_h"],
                    max_bottom=HOOK_IMG_BOTTOM_MAX,
                )
                im_y = overlay_y(im_top, data["im_s"])
                expr_im = make_y_expr(st+0.5, en, im_y)
                filters.append(make_still_image_filter(str(img_idx), f"h_im_{idx}", st + 0.5, en))
                filters.append(f"[{last_v}][h_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.5},{en})'[vo2_im_{idx}]")
                last_v = f"vo2_im_{idx}"
            
        elif sc.layout_type == "A":
            enable_img = getattr(sc, "enable_image", True)
            img_paths = [v.asset_path for v in sc.visuals if v.asset_path and os.path.exists(v.asset_path)] if enable_img else []
            lines, font_cap, _ = fit_card_text(
                display_text, FONT_BOLD, CARD_MAX_W - 80, 250,
                start_size=60, min_size=36, pad_y=20,
            )
            
            if img_paths:
                data = gen_scene_a(out_dir, sc.scene, img_paths, lines, font=font_cap)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["caption"]])
                cap_idx = input_idx; input_idx += 1
                
                im_y = overlay_y(LAYOUT_A_IMG_TOP, data["im_s"])
                cap_top = max(LAYOUT_A_CAPTION_TOP, LAYOUT_A_IMG_TOP + data["im_h"] + STACK_GAP)
                cap_top = clamp_top(cap_top, data["c_h"], LAYOUT_A_CAPTION_TOP, CONTENT_BOTTOM)
                cap_y = overlay_y(cap_top, data["c_s"])
                
                expr_im = make_y_expr(st, en, im_y)
                filters.append(make_still_image_filter(str(img_idx), f"a_im_{idx}", st, en))
                filters.append(f"[{last_v}][a_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st},{en})'[va1_{idx}]")
                last_v = f"va1_{idx}"
                
                expr_cap = make_y_expr(st+0.4, en, cap_y)
                filters.append(f"[{cap_idx}:v]format=rgba,fade=in:st={st+0.4}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_cap_{idx}]")
                filters.append(f"[{last_v}][a_cap_{idx}]overlay=x='(W-({data['c_w']}+{data['c_s']}*2))/2':y='{expr_cap}':enable='between(t,{st+0.4},{en})'[va2_{idx}]")
                last_v = f"va2_{idx}"
            else:
                # Fallback sang Layout C không ảnh nếu tắt ảnh
                data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_cap)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                c_card_y = overlay_y(card_top, data["s_blur"])
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_c_card_{idx}]")
                filters.append(f"[{last_v}][a_c_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[va1_{idx}]")
                last_v = f"va1_{idx}"
                
                current_y = card_top + 60
                for i, l_path in enumerate(data["lines"]):
                    inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                    l_idx = input_idx; input_idx += 1
                    w_png, h_png = data["line_dims"][i]
                    l_start = st + 0.3 + i * LINE_STAGGER
                    expr_cl = make_y_expr(l_start, en, current_y)
                    filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_c_l_{idx}_{i}]")
                    filters.append(f"[{last_v}][a_c_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_cl}':enable='between(t,{l_start},{en})'[va{2+i}_{idx}]")
                    last_v = f"va{2+i}_{idx}"
                    current_y += (h_png + 24)
            
        elif sc.layout_type == "B":
            user_stat = getattr(sc, "stat_data", {}) or {}
            val_text = user_stat.get("value", "").strip()
            lbl_text = user_stat.get("label", "").strip()
            if not val_text:
                stat_info = extract_real_metric_or_stat(display_text, sc.visuals)
                if stat_info:
                    val_text, lbl_text = stat_info
                else:
                    val_text, lbl_text = "—", "SỐ LIỆU NỔI BẬT"
            if not lbl_text:
                lbl_text = "SỐ LIỆU NỔI BẬT"

            enable_img = getattr(sc, "enable_image", True)
            img_path = None
            if enable_img:
                img_path = next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path) and v.style.get("provenance", {}).get("source_type") == "user_custom"), None) or \
                           next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path)), None)
            data = gen_scene_b(out_dir, sc.scene, val_text, lbl_text, img_path, is_peak=(idx == peak_idx))
            
            inputs.extend(["-framerate", "25", "-i", data["stat_frames"]])
            st_idx = input_idx; input_idx += 1
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["label"]])
            lbl_idx = input_idx; input_idx += 1
            
            st_y = overlay_y(LAYOUT_B_STAT_TOP + max(0, (LAYOUT_B_STAT_BOTTOM - LAYOUT_B_STAT_TOP - data["st_h"]) // 2), 0)
            lbl_y = overlay_y(LAYOUT_B_LABEL_TOP, data["c_s"])
            
            expr_st = make_y_expr(st, en, st_y)
            filters.append(f"[{st_idx}:v]format=rgba,setpts=PTS-STARTPTS+{st}/TB,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[b_stat_{idx}]")
            filters.append(f"[{last_v}][b_stat_{idx}]overlay=x='(W-{data['st_w']})/2':y='{expr_st}':enable='between(t,{st},{en})'[vb1_{idx}]")
            last_v = f"vb1_{idx}"
            
            expr_bl = make_y_expr(st+0.5, en, lbl_y)
            filters.append(f"[{lbl_idx}:v]format=rgba,fade=in:st={st+0.5}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[b_lbl_{idx}]")
            filters.append(f"[{last_v}][b_lbl_{idx}]overlay=x='(W-({data['lbl_w']}+{data['c_s']}*2))/2':y='{expr_bl}':enable='between(t,{st+0.5},{en})'[vb2_{idx}]")
            last_v = f"vb2_{idx}"
            
            if "image" in data:
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                im_top = stack_below(
                    LAYOUT_B_LABEL_BOTTOM + data["c_s"],
                    data["im_h"],
                    max_bottom=LAYOUT_C_IMG_BOTTOM,
                )
                im_y = overlay_y(im_top, data["im_s"])
                expr_im = make_y_expr(st+0.7, en, im_y)
                filters.append(make_still_image_filter(str(img_idx), f"b_im_{idx}", st + 0.7, en))
                filters.append(f"[{last_v}][b_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.7},{en})'[vb3_{idx}]")
                last_v = f"vb3_{idx}"
            
        elif sc.layout_type == "C":
            enable_img = getattr(sc, "enable_image", True)
            img_path = None
            if enable_img:
                img_path = next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path) and v.style.get("provenance", {}).get("source_type") == "user_custom"), None) or \
                           next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path)), None)
            max_h = LAYOUT_C_CARD_MAX_H if img_path else min(LAYOUT_C_CARD_MAX_H + 120, 720)
            start_sz = 52 if img_path else 60
            lines, font_c, _ = fit_card_text(
                display_text, FONT_BOLD, CARD_MAX_W - 140, max_h,
                start_size=start_sz, min_size=36, pad_y=60,
            )
            data = gen_scene_c(out_dir, sc.scene, lines, img_path, font=font_c)
            
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            card_top = LAYOUT_C_CARD_TOP
            max_card_bottom = (LAYOUT_C_IMG_BOTTOM - LAYOUT_C_IMG_MAX_H - STACK_GAP) if "image" in data else 1200
            card_top = clamp_top(card_top, data["c_h"], CONTENT_TOP, max_card_bottom)
            c_card_y = overlay_y(card_top, data["s_blur"])
            
            expr_cc = make_y_expr(st, en, c_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[c_card_{idx}]")
            filters.append(f"[{last_v}][c_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vc1_{idx}]")
            last_v = f"vc1_{idx}"
            
            current_y = card_top + 60
            for i, l_path in enumerate(data["lines"]):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                l_idx = input_idx; input_idx += 1
                w_png, h_png = data["line_dims"][i]
                l_start = st + 0.3 + i * LINE_STAGGER
                expr_cl = make_y_expr(l_start, en, current_y)
                filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[c_l_{idx}_{i}]")
                filters.append(f"[{last_v}][c_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_cl}':enable='between(t,{l_start},{en})'[vc{2+i}_{idx}]")
                last_v = f"vc{2+i}_{idx}"
                current_y += (h_png + 24)
                
            if "image" in data:
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                im_top = stack_below(
                    card_top + data["c_h"] + data["s_blur"],
                    data["im_h"],
                    max_bottom=LAYOUT_C_IMG_BOTTOM,
                )
                im_y = overlay_y(im_top, data["im_s"])
                expr_im = make_y_expr(st+0.6, en, im_y)
                filters.append(make_still_image_filter(str(img_idx), f"c_im_{idx}", st + 0.6, en))
                filters.append(f"[{last_v}][c_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.6},{en})'[vc_im_{idx}]")
                last_v = f"vc_im_{idx}"

        elif sc.layout_type == "D":
            # Layout D: Trích dẫn nổi bật (Quote Highlight)
            user_qd = getattr(sc, "quote_data", {}) or {}
            quote_text = user_qd.get("quote", "").strip()
            author_text = user_qd.get("author", "").strip()
            if not quote_text:
                quote_text, parsed_auth = extract_quote_and_author(display_text)
                if not author_text:
                    author_text = parsed_auth
            lines, font_q, _ = fit_card_text(
                quote_text, FONT_BOLD, CARD_MAX_W - 160, 420,
                start_size=58, min_size=36, pad_y=55,
            )
            data = gen_scene_d(out_dir, sc.scene, lines, author_text, font=font_q)
            
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            card_top = clamp_top(520, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
            d_card_y = overlay_y(card_top, data["s_blur"])
            expr_dc = make_y_expr(st, en, d_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[d_card_{idx}]")
            filters.append(f"[{last_v}][d_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_dc}':enable='between(t,{st},{en})'[vd1_{idx}]")
            last_v = f"vd1_{idx}"
            
            current_y = card_top + data["text_top"]
            for i, l_path in enumerate(data["lines"]):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                l_idx = input_idx; input_idx += 1
                w_png, h_png = data["line_dims"][i]
                l_start = st + 0.25 + i * 0.12
                expr_dl = make_y_expr(l_start, en, current_y)
                filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[d_l_{idx}_{i}]")
                filters.append(f"[{last_v}][d_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_dl}':enable='between(t,{l_start},{en})'[vd{2+i}_{idx}]")
                last_v = f"vd{2+i}_{idx}"
                current_y += data["line_stride"]
                
            if data.get("author"):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["author"]])
                auth_idx = input_idx; input_idx += 1
                auth_y = card_top + data["author_top"]
                auth_start = st + 0.25 + len(data["lines"]) * 0.12
                expr_auth = make_y_expr(auth_start, en, auth_y)
                filters.append(f"[{auth_idx}:v]format=rgba,fade=in:st={auth_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[d_auth_{idx}]")
                filters.append(f"[{last_v}][d_auth_{idx}]overlay=x='(W-{data['author_w']})/2':y='{expr_auth}':enable='between(t,{auth_start},{en})'[vd_auth_{idx}]")
                last_v = f"vd_auth_{idx}"

        elif sc.layout_type == "E":
            # Layout E: So sánh / Trước-Sau (Comparison)
            user_cd = getattr(sc, "compare_data", {}) or {}
            l_val = user_cd.get("left_val", "").strip()
            l_lbl = user_cd.get("left_lbl", "").strip() or "TRƯỚC ĐÂY"
            r_val = user_cd.get("right_val", "").strip()
            r_lbl = user_cd.get("right_lbl", "").strip() or "HIỆN NAY"
            title_t = user_cd.get("title", "").strip() or "SO SÁNH THAY ĐỔI"

            if not l_val or not r_val:
                comp_data = extract_comparison_data(display_text)
                if comp_data:
                    pl_val, pl_lbl, pr_val, pr_lbl, ptitle_t = comp_data
                    l_val = l_val or pl_val
                    l_lbl = user_cd.get("left_lbl", "").strip() or pl_lbl
                    r_val = r_val or pr_val
                    r_lbl = user_cd.get("right_lbl", "").strip() or pr_lbl
                    title_t = user_cd.get("title", "").strip() or ptitle_t
                else:
                    sc.layout_type = "C"
                    lines, font_fb, _ = fit_card_text(
                        display_text, FONT_BOLD, CARD_MAX_W - 140, LAYOUT_C_CARD_MAX_H,
                        start_size=60, min_size=36, pad_y=60,
                    )
                    data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_fb)
                    inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                    card_idx = input_idx; input_idx += 1
                    card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                    c_card_y = overlay_y(card_top, data["s_blur"])
                    expr_cc = make_y_expr(st, en, c_card_y)
                    filters.append(fade_png(card_idx, f"e_fb_card_{idx}", st, en))
                    filters.append(f"[{last_v}][e_fb_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[ve1_{idx}]")
                    last_v = f"ve1_{idx}"
                    current_y = card_top + 60
                    for i, l_path in enumerate(data["lines"]):
                        inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                        l_idx = input_idx; input_idx += 1
                        w_png, h_png = data["line_dims"][i]
                        l_start = st + 0.3 + i * LINE_STAGGER
                        expr_cl = make_y_expr(l_start, en, current_y)
                        filters.append(fade_png(l_idx, f"e_fb_l_{idx}_{i}", l_start, en))
                        filters.append(f"[{last_v}][e_fb_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_cl}':enable='between(t,{l_start},{en})'[ve{2+i}_{idx}]")
                        last_v = f"ve{2+i}_{idx}"
                        current_y += (h_png + 24)
                    continue

            data = gen_scene_e(out_dir, sc.scene, l_val, l_lbl, r_val, r_lbl, title_t)
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            e_card_y = overlay_y(clamp_top(620, data["c_h"], 400, 1400), data["s_blur"])
            expr_ec = make_y_expr(st, en, e_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[e_card_{idx}]")
            filters.append(f"[{last_v}][e_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_ec}':enable='between(t,{st},{en})'[ve1_{idx}]")
            last_v = f"ve1_{idx}"

        elif sc.layout_type == "F":
            user_sd = getattr(sc, "steps_data", {}) or {}
            items = user_sd.get("items") or []
            if len(items) < 2:
                parsed = extract_steps_data(display_text) or extract_steps_data(sc.text)
                if parsed:
                    user_sd = parsed
                    items = parsed.get("items") or []
                    sc.steps_data = parsed
            if len(items) < 2:
                sc.layout_type = "C"
                lines, font_fb, _ = fit_card_text(
                    display_text, FONT_BOLD, CARD_MAX_W - 140, LAYOUT_C_CARD_MAX_H,
                    start_size=60, min_size=36, pad_y=60,
                )
                data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_fb)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                c_card_y = overlay_y(card_top, data["s_blur"])
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(fade_png(card_idx, f"f_fb_card_{idx}", st, en))
                filters.append(f"[{last_v}][f_fb_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vf1_{idx}]")
                last_v = f"vf1_{idx}"
            else:
                data = gen_scene_f(out_dir, sc.scene, user_sd.get("title", "CÁC BƯỚC"), items)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                f_y = overlay_y(clamp_top(420, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM), data["s_blur"])
                expr_f = make_y_expr(st, en, f_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[f_card_{idx}]")
                filters.append(f"[{last_v}][f_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_f}':enable='between(t,{st},{en})'[vf1_{idx}]")
                last_v = f"vf1_{idx}"

        elif sc.layout_type == "G":
            user_ld = getattr(sc, "list_data", {}) or {}
            items = user_ld.get("items") or []
            if len(items) < 2:
                parsed = extract_list_data(display_text) or extract_list_data(sc.text)
                if parsed:
                    user_ld = parsed
                    items = parsed.get("items") or []
                    sc.list_data = parsed
            if len(items) < 2:
                sc.layout_type = "C"
                lines, font_fb, _ = fit_card_text(
                    display_text, FONT_BOLD, CARD_MAX_W - 140, LAYOUT_C_CARD_MAX_H,
                    start_size=60, min_size=36, pad_y=60,
                )
                data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_fb)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                c_card_y = overlay_y(card_top, data["s_blur"])
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(fade_png(card_idx, f"g_fb_card_{idx}", st, en))
                filters.append(f"[{last_v}][g_fb_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vg1_{idx}]")
                last_v = f"vg1_{idx}"
            else:
                data = gen_scene_g(out_dir, sc.scene, user_ld.get("title", "DANH MỤC"), items)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                g_y = overlay_y(clamp_top(420, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM), data["s_blur"])
                expr_g = make_y_expr(st, en, g_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[g_card_{idx}]")
                filters.append(f"[{last_v}][g_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_g}':enable='between(t,{st},{en})'[vg1_{idx}]")
                last_v = f"vg1_{idx}"

        elif sc.layout_type == "H":
            user_rd = getattr(sc, "rank_data", {}) or {}
            if not (user_rd.get("value") or "").strip():
                parsed = extract_rank_data(display_text) or extract_rank_data(sc.text)
                if parsed:
                    user_rd = parsed
                    sc.rank_data = parsed
            if not (user_rd.get("value") or "").strip():
                sc.layout_type = "C"
                lines, font_fb, _ = fit_card_text(
                    display_text, FONT_BOLD, CARD_MAX_W - 140, LAYOUT_C_CARD_MAX_H,
                    start_size=60, min_size=36, pad_y=60,
                )
                data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_fb)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                c_card_y = overlay_y(card_top, data["s_blur"])
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(fade_png(card_idx, f"h_fb_card_{idx}", st, en))
                filters.append(f"[{last_v}][h_fb_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vh1_{idx}]")
                last_v = f"vh1_{idx}"
            else:
                data = gen_scene_h(
                    out_dir, sc.scene,
                    user_rd.get("value", "TOP"),
                    user_rd.get("label", "XẾP HẠNG"),
                    user_rd.get("sub", ""),
                )
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                h_y = overlay_y(clamp_top(480, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM), data["s_blur"])
                expr_h = make_y_expr(st, en, h_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[h_card_{idx}]")
                filters.append(f"[{last_v}][h_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_h}':enable='between(t,{st},{en})'[vh1_{idx}]")
                last_v = f"vh1_{idx}"

        elif sc.layout_type == "I":
            user_nd = getattr(sc, "note_data", {}) or {}
            note_text = (user_nd.get("text") or "").strip()
            badge = (user_nd.get("badge") or "").strip()
            if not note_text:
                parsed = extract_note_data(display_text) or extract_note_data(sc.text)
                if parsed:
                    user_nd = parsed
                    sc.note_data = parsed
                    note_text = parsed.get("text", "")
                    badge = parsed.get("badge", "")
            if not note_text:
                note_text = display_text[:110]
            data = gen_scene_i(out_dir, sc.scene, badge or "LƯU Ý", note_text)
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            i_y = overlay_y(clamp_top(480, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM), data["s_blur"])
            expr_i = make_y_expr(st, en, i_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[i_card_{idx}]")
            filters.append(f"[{last_v}][i_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_i}':enable='between(t,{st},{en})'[vi1_{idx}]")
            last_v = f"vi1_{idx}"

        elif sc.layout_type == "J":
            user_pd = getattr(sc, "place_data", {}) or {}
            place = (user_pd.get("place") or "").strip()
            fact = (user_pd.get("fact") or "").strip()
            if not place:
                parsed = extract_place_data(display_text) or extract_place_data(sc.text)
                if parsed:
                    user_pd = parsed
                    sc.place_data = parsed
                    place = parsed.get("place", "")
                    fact = parsed.get("fact", "") or fact
            if not place:
                sc.layout_type = "C"
                lines, font_fb, _ = fit_card_text(
                    display_text, FONT_BOLD, CARD_MAX_W - 140, LAYOUT_C_CARD_MAX_H,
                    start_size=60, min_size=36, pad_y=60,
                )
                data = gen_scene_c(out_dir, sc.scene, lines, None, font=font_fb)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
                c_card_y = overlay_y(card_top, data["s_blur"])
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(fade_png(card_idx, f"j_fb_card_{idx}", st, en))
                filters.append(f"[{last_v}][j_fb_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vj1_{idx}]")
                last_v = f"vj1_{idx}"
            else:
                if not fact:
                    fact = (getattr(sc, "card_text", "") or display_text)[:48]
                enable_img = getattr(sc, "enable_image", True)
                img_path = None
                if enable_img:
                    img_path = next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path) and v.style.get("provenance", {}).get("source_type") == "user_custom"), None) or \
                               next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path)), None)
                data = gen_scene_j(out_dir, sc.scene, place, fact, img_path)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                max_card_bottom = (LAYOUT_C_IMG_BOTTOM - LAYOUT_C_IMG_MAX_H - STACK_GAP) if "image" in data else CONTENT_BOTTOM
                j_top = clamp_top(420, data["c_h"], CONTENT_TOP, max_card_bottom)
                j_y = overlay_y(j_top, data["s_blur"])
                expr_j = make_y_expr(st, en, j_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[j_card_{idx}]")
                filters.append(f"[{last_v}][j_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_j}':enable='between(t,{st},{en})'[vj1_{idx}]")
                last_v = f"vj1_{idx}"
                if "image" in data:
                    inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                    img_idx = input_idx; input_idx += 1
                    im_top = stack_below(
                        j_top + data["c_h"] + data["s_blur"],
                        data["im_h"],
                        max_bottom=LAYOUT_C_IMG_BOTTOM,
                    )
                    im_y = overlay_y(im_top, data["im_s"])
                    expr_im = make_y_expr(st + 0.6, en, im_y)
                    filters.append(make_still_image_filter(str(img_idx), f"j_im_{idx}", st + 0.6, en))
                    filters.append(f"[{last_v}][j_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.6},{en})'[vj_im_{idx}]")
                    last_v = f"vj_im_{idx}"
            
        elif sc.layout_type == "CTA":
            lines, font_cta, _ = fit_card_text(
                display_text, FONT_BLACK, CARD_MAX_W - 120, 480,
                start_size=70, min_size=40, pad_y=40,
            )
            data = gen_ending(out_dir, sc.scene, lines, font=font_cta)
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            end_idx = input_idx; input_idx += 1
            
            cta_y = overlay_y(clamp_top(620, data["card_h"], 400, 1400), data["cs"])
            expr_cta = make_y_expr(st, en, cta_y)
            filters.append(fade_png(end_idx, f"e_cta_{idx}", st, en))
            filters.append(f"[{last_v}][e_cta_{idx}]overlay=x='(W-({data['card_w']}+{data['cs']}*2))/2':y='{expr_cta}':enable='between(t,{st},{en})'[ve1_{idx}]")
            last_v = f"ve1_{idx}"

    # Chrome kênh: header trái, ngày báo phải (vùng 100–260), handle trên progress
    cat_text = kwargs.get("category_title", category_title) or CHANNEL_DISPLAY_NAME
    handle_text = kwargs.get("channel_handle") or CHANNEL_HANDLE
    stamp_text = kwargs.get("article_stamp") or ""

    hdr = gen_chrome_chip(f"{out_dir}/chrome_header.png", cat_text, gradient=True, font_size=26)
    inputs.extend(["-loop", "1", "-framerate", "25", "-i", hdr["path"]])
    hdr_idx = input_idx; input_idx += 1
    hdr_x = SAFE_MARGIN_X - hdr["blur"]
    hdr_y = overlay_y(HEADER_TOP, hdr["blur"])
    filters.append(f"[{last_v}][{hdr_idx}:v]overlay=x={hdr_x}:y={hdr_y}[v_hdr]")
    last_v = "v_hdr"

    if stamp_text:
        date_chip = gen_chrome_chip(f"{out_dir}/chrome_date.png", stamp_text, gradient=False, font_size=22)
        inputs.extend(["-loop", "1", "-framerate", "25", "-i", date_chip["path"]])
        date_idx = input_idx; input_idx += 1
        date_x = WIDTH - SAFE_MARGIN_X - date_chip["w"] - date_chip["blur"]
        date_y = overlay_y(HEADER_TOP, date_chip["blur"])
        filters.append(f"[{last_v}][{date_idx}:v]overlay=x={date_x}:y={date_y}[v_date]")
        last_v = "v_date"

    foot = gen_chrome_chip(f"{out_dir}/chrome_footer.png", handle_text, gradient=False, font_size=24)
    inputs.extend(["-loop", "1", "-framerate", "25", "-i", foot["path"]])
    foot_idx = input_idx; input_idx += 1
    foot_x = (WIDTH - (foot["w"] + foot["blur"] * 2)) // 2
    foot_y = overlay_y(FOOTER_Y, foot["blur"])
    filters.append(f"[{last_v}][{foot_idx}:v]overlay=x={foot_x}:y={foot_y}[v_foot]")
    last_v = "v_foot"

    # Render Progress Bar — 1 thanh liền mạch sát đáy
    bar_w = 900  # Chiều rộng thanh
    bar_h = 6
    # Tạo bg bar
    bar_bg = Image.new('RGBA', (bar_w, bar_h), (255, 255, 255, 38))
    bar_bg_path = f"{out_dir}/prog_bg_full.png"
    bar_bg.save(bar_bg_path)
    # Tạo fg bar gradient
    bar_fg = get_gradient_image(bar_w, bar_h, GRAD_C1, GRAD_C2)
    bar_fg_path = f"{out_dir}/prog_fg_full.png"
    bar_fg.save(bar_fg_path)
    
    inputs.extend(["-loop", "1", "-framerate", "25", "-i", bar_bg_path])
    prog_bg_idx = input_idx; input_idx += 1
    inputs.extend(["-loop", "1", "-framerate", "25", "-i", bar_fg_path])
    prog_fg_idx = input_idx; input_idx += 1
    
    start_x = (WIDTH - bar_w) // 2
    y_prog = PROGRESS_Y
    
    # BG bar cố định
    filters.append(f"[{last_v}][{prog_bg_idx}:v]overlay=x={start_x}:y={y_prog}[vp_bg]")
    last_v = "vp_bg"
    
    # FG bar scale theo tổng thời gian video
    total_dur = storyboard.duration if storyboard.duration > 0 else 20.0
    scale_expr = f"max(1, {bar_w}*max(0, min(1, t/{total_dur})))"
    filters.append(f"[{prog_fg_idx}:v]scale=w='{scale_expr}':h={bar_h}:eval=frame[p_fg_full]")
    filters.append(f"[{last_v}][p_fg_full]overlay=x={start_x}:y={y_prog}[vp_fg_full]")
    last_v = "vp_fg_full"

    # Add ASS subtitles (Escape colon for Windows paths in FFmpeg filtergraph)
    safe_ass_file = subtitle_ass_path.replace("\\", "/").replace(":", "\\:")
    filters.append(f"[{last_v}]ass='{safe_ass_file}':fontsdir=assets/fonts[vout]")
    
    filter_complex = ";".join(filters)
    cmd = [
        "ffmpeg", "-y"
    ] + inputs + [
        "-i", audio_path,
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", f"{input_idx}:a",
        "-c:v", "libx264",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        "-pix_fmt", "yuv420p",
        "-shortest",
        output_video_path
    ]
    
    print(f"🎬 Đang render video qua FFmpeg (Glassmorphism + Kinetic): {output_video_path} (Timeout: {timeout_sec}s)...")
    subprocess.run(cmd, check=True, timeout=timeout_sec)
    print(f"DONE: {output_video_path}")

