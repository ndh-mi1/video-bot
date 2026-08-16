import os
import sys
import re
import json
import math
import subprocess
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.stdout.reconfigure(encoding='utf-8')

WIDTH, HEIGHT = 1080, 1920
FONT_REGULAR = "assets/fonts/BeVietnamPro-Regular.ttf"
FONT_BOLD = "assets/fonts/BeVietnamPro-Bold.ttf"
FONT_BLACK = "assets/fonts/BeVietnamPro-Black.ttf"
GRAD_C1 = (255, 107, 74)   # Cam
GRAD_C2 = (236, 72, 153)   # Hồng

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
    visuals: List[VisualElement] = field(default_factory=list)
    layout_type: str = "C" # "HOOK", "A", "B", "C", "D", "E", "CTA"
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

def make_y_expr(start, end, dest_y, rise_dur=0.25, sink_dur=0.15, rise_offset=60, sink_offset=40):
    """Animation y với offset lớn hơn (60px) và nhanh hơn (0.25s) để có năng lượng."""
    rise_in = f"({dest_y+rise_offset} - {rise_offset}*sin((t-{start})/{rise_dur}*PI/2))"
    sink_out = f"({dest_y} + {sink_offset}*sin((t-{end-sink_dur})/{sink_dur}*PI/2))"
    return f"if(lte(t, {start+rise_dur}), {rise_in}, if(lte(t, {end-sink_dur}), {dest_y}, {sink_out}))"

def make_scale_expr(start, dur=0.3, from_scale=0.85, to_scale=1.0):
    """Scale bounce: phóng từ 0.85 lên 1.0 trong 0.3s với easing."""
    return f"if(lte(t,{start}),{from_scale},if(lte(t,{start+dur}),{from_scale}+({to_scale}-{from_scale})*sin((t-{start})/{dur}*PI/2),{to_scale}))"

def gen_hook(out_dir, scene_idx, lines, category_text, img_path=None):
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
    
    font_hk = ImageFont.truetype(FONT_BLACK, 100)  # Lớn hơn nhiều để hook gây ấn tượng
    line_spacing = 15
    pad_x, pad_y = 50, 40
    cap_heights = [font_hk.getbbox(l)[3] - font_hk.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights)
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * (len(lines)-1)) + pad_y*2
    max_w = max([font_hk.getbbox(l)[2] - font_hk.getbbox(l)[0] for l in lines])
    card_w = max_w + pad_x*2
    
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
        im = Image.open(img_path).convert("RGB")
        max_w, max_h = 900, 700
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

def gen_ending(out_dir, scene_idx, lines):
    font = ImageFont.truetype(FONT_BLACK, 70)
    line_spacing = 20
    pad_x, pad_y = 50, 40
    
    cap_heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 70
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * max(0, len(lines)-1)) + pad_y*2
    max_w = max([font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines]) if lines else 200
    card_w = max_w + pad_x*2
    
    frames = []
    for i in range(30):
        t = i / 25.0
        op_val = 0.925 + 0.075 * math.sin(t * 2 * math.pi / 1.2)
        alpha_bg = int(255 * op_val) 
        alpha_text = int(255 * op_val)
        
        card_bg, cs_blur = create_card_bg(card_w, total_h, radius=32, gradient_colors=(GRAD_C1, GRAD_C2), gradient_alpha=alpha_bg) 
        draw = ImageDraw.Draw(card_bg)
        cy = cs_blur + pad_y + avg_cap_height//2
        for l in lines:
            cx = cs_blur + card_w//2
            draw.text((cx, cy), l, font=font, fill=(255,255,255, alpha_text), anchor="mm")
            cy += avg_cap_height + line_spacing
        path = f"{out_dir}/s{scene_idx}_e_cta_{i:03d}.png"
        card_bg.save(path)
        frames.append(path)
        
    return {"frames": f"{out_dir}/s{scene_idx}_e_cta_%03d.png", "card_w": card_w, "card_h": total_h, "cs": cs_blur, "frame_count": 30}

def gen_scene_a(out_dir, scene_idx, img_paths, lines):
    # img_paths is a list of image paths
    max_w, max_h = 900, 800
    if len(img_paths) >= 2:
        # Lấy 2 ảnh đầu tiên
        im1 = Image.open(img_paths[0]).convert("RGB")
        im2 = Image.open(img_paths[1]).convert("RGB")
        
        # Resize và crop thành hình chữ nhật đứng (ví dụ 430x700)
        target_w, target_h = (max_w - 40) // 2, 700
        def crop_and_resize(im, tw, th):
            im_ratio = im.width / im.height
            t_ratio = tw / th
            if im_ratio > t_ratio:
                new_w = int(im.height * t_ratio)
                left = (im.width - new_w) // 2
                im = im.crop((left, 0, left + new_w, im.height))
            else:
                new_h = int(im.width / t_ratio)
                top = (im.height - new_h) // 2
                im = im.crop((0, top, im.width, top + new_h))
            return im.resize((tw, th), Image.Resampling.LANCZOS)
            
        im1 = crop_and_resize(im1, target_w, target_h).convert("RGBA")
        im2 = crop_and_resize(im2, target_w, target_h).convert("RGBA")
        
        im1 = mask_image(im1, 32)
        im2 = mask_image(im2, 32)
        
        new_w, new_h = target_w * 2 + 40, target_h
        combined = Image.new("RGBA", (new_w, new_h), (0,0,0,0))
        combined.paste(im1, (0, 0))
        combined.paste(im2, (target_w + 40, 0))
        
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(combined, dest=(s_blur, s_blur))
        
    else:
        im = Image.open(img_paths[0]).convert("RGB")
        w, h = im.size
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w*scale), int(h*scale)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im_rgba = im.convert("RGBA")
        im_rounded = mask_image(im_rgba, 32)
        shadow, s_blur = create_shadow_bg(new_w, new_h, 32)
        shadow.alpha_composite(im_rounded, dest=(s_blur, s_blur))

    im_out = f"{out_dir}/s{scene_idx}_a_image.png"
    shadow.save(im_out)
    
    font = ImageFont.truetype(FONT_BOLD, 60)
    line_spacing = 20
    pad_x, pad_y = 40, 20
    cap_heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l in lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 60
    
    total_h = (avg_cap_height * len(lines)) + (line_spacing * max(0, len(lines)-1)) + pad_y*2
    max_w_t = max([font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines]) if lines else 200
    card_w = max_w_t + pad_x*2
    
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
    for i in range(frames, 60): # 60 frames max loop cache
        img.save(f"{out_dir}/s{scene_idx}_b_stat_{i:03d}.png")
        
    font_label = ImageFont.truetype(FONT_BOLD, 55)
    cap_height = font_label.getbbox(label_text)[3] - font_label.getbbox(label_text)[1]
    pad_x, pad_y = 40, 20
    w_lbl = font_label.getbbox(label_text)[2] - font_label.getbbox(label_text)[0]
    card_w = w_lbl + pad_x*2
    card_h = cap_height + pad_y*2
    
    card_bg, cs_blur = create_card_bg(card_w, card_h, radius=32, shadow_blur=s_blur_val, outline_width=o_width, outline_color=o_color)
    draw = ImageDraw.Draw(card_bg)
    draw.text((cs_blur + card_w//2, cs_blur + card_h//2), label_text, font=font_label, fill=(255,255,255,255), anchor="mm")
    lbl_out = f"{out_dir}/s{scene_idx}_b_label.png"
    card_bg.save(lbl_out)
    result = {"stat_frames": f"{out_dir}/s{scene_idx}_b_stat_%03d.png", "label": lbl_out, "st_w": img_w, "st_h": img_h, "lbl_w": card_w, "lbl_h": card_h, "c_s": cs_blur}
    
    if img_path and os.path.exists(img_path):
        im = Image.open(img_path).convert("RGB")
        max_w, max_h = 700, 500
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

def gen_scene_c(out_dir, scene_idx, lines, img_path=None):
    font_size = 65
    padding = 60
    line_spacing = 30
    font = ImageFont.truetype(FONT_BOLD, font_size)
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
    card_w = max_w + padding*2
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
        im = Image.open(img_path).convert("RGB")
        max_w, max_h = 700, 450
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

def detect_scene_layout(text: str, purpose: str = "explain", has_image: bool = False, stat_value: str = "") -> str:
    """
    Tự động phát hiện và routing Layout phù hợp nhất cho phân cảnh.
    Thứ tự ưu tiên: HOOK -> CTA -> Layout E (So sánh) -> Layout D (Trích dẫn) -> Layout B (Số liệu) -> Layout A (Ảnh) -> Layout C (Kinetic Text)
    """
    if purpose == "hook":
        return "HOOK"
    if purpose == "cta":
        return "CTA"
        
    # 1. So sánh
    if any(kw in text.lower() for kw in ["so với", "thay vì", "trước đây"]) or extract_comparison_data(text):
        return "E"
        
    # 2. Trích dẫn
    if any(q in text for q in ['"', '“', '”']) or any(kw in text.lower() for kw in ["cho biết", "nhận định", "chia sẻ", "khẳng định", "nhấn mạnh"]):
        return "D"
        
    # 3. Số liệu nổi bật
    if stat_value or extract_real_metric_or_stat(text):
        return "B"
        
    # 4. Có ảnh
    if has_image:
        return "A"
        
    # 5. Mặc định
    return "C"

def gen_scene_d(out_dir, scene_idx, quote_lines: list[str], author_text: str = "") -> dict:
    """
    Layout D — 'Trích dẫn nổi bật' (Quote Highlight).
    Thẻ Dark Glassmorphism, dấu ngoặc kép lớn màu Gradient Cam-Hồng, text canh giữa trang trọng.
    """
    font_quote_mark = ImageFont.truetype(FONT_BLACK, 130)
    font_quote = ImageFont.truetype(FONT_BOLD, 58)
    font_author = ImageFont.truetype(FONT_BOLD, 42)
    
    padding_x = 65
    padding_y = 55
    line_spacing = 24
    
    cap_heights = [font_quote.getbbox(l)[3] - font_quote.getbbox(l)[1] for l in quote_lines]
    avg_cap_height = sum(cap_heights)//len(cap_heights) if cap_heights else 58
    
    text_total_h = (avg_cap_height * len(quote_lines)) + (line_spacing * max(0, len(quote_lines) - 1))
    max_line_w = max([font_quote.getbbox(l)[2] - font_quote.getbbox(l)[0] for l in quote_lines]) if quote_lines else 300
    
    author_h = 55 if author_text else 0
    quote_mark_h = 70
    
    card_w = max(max_line_w + padding_x * 2, 780)
    card_h = quote_mark_h + text_total_h + author_h + padding_y * 2
    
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
        auth_h = font_author.getbbox(author_text)[3] - font_author.getbbox(author_text)[1] + 20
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
    
    card_w = 940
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
            visuals=visual_elements
        ))

    return aligned_scenes

import textwrap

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

def extract_real_metric_or_stat(text: str, visuals: Optional[list] = None) -> Optional[Tuple[str, str]]:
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
    channel_handle: str = "@GiaoDuc24h",
    category_title: str = "🔴 BẢN TIN GIÁO DỤC"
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
        if sc.purpose == "hook":
            sc.layout_type = "HOOK"
        elif sc.purpose == "cta":
            sc.layout_type = "CTA"
        else:
            # Body Auto-Routing: Kiểm tra số liệu thực sự (loại bỏ ngày tháng, quét cả số chữ tiếng Việt & visuals)
            stat_info = extract_real_metric_or_stat(sc.text, sc.visuals)
            has_valid_img = any(v.asset_path and os.path.exists(v.asset_path) for v in sc.visuals)
            
            if sc.visual_intent == "show_number" and stat_info:
                sc.layout_type = "B"
            elif stat_info:
                sc.layout_type = "B"
            elif has_valid_img:
                sc.layout_type = "A"
            else:
                sc.layout_type = "C"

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
    ass_header = """[Script Info]
Title: AI Short Video Factory - Composed Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Be Vietnam Pro,85,&H00FFFFFF,&H000000FF,&H40000000,&H00000000,1,0,0,0,100,100,0,0,1,5,4,2,30,30,200,1
Style: Glow,Be Vietnam Pro,85,&H004AE5FF,&H000000FF,&H40000000,&H00000000,1,0,0,0,100,100,0,0,1,6,4,2,30,30,200,1
Style: CatBadge,Be Vietnam Pro,45,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,4,0,2,20,20,180,1
Style: ProgressBar,Be Vietnam Pro,10,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,2,0,0,0,1
Style: WatermarkStyle,Be Vietnam Pro,35,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,2,0,3,30,30,1750,1
Style: StatCard,Be Vietnam Pro,80,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,5,0,2,20,20,800,1
Style: HookStyle,Be Vietnam Pro,95,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,8,0,2,20,20,500,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
; Global Elements: 🔴 BẢN TIN GIÁO DỤC | @GiaoDuc24h | ProgressBar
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
    bg_path = f"{bg_dir}/gradient_orange_pink_animated.mp4"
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
        
        vf = ("zoompan=z='min(zoom+0.0008,1.08)':d=375:s=1080x1920:x='iw/2-(iw/zoom/2)+sin(on/100)*20':y='ih/2-(ih/zoom/2)+cos(on/100)*15',fps=25,"
              "split[v1][v2];[v1]trim=start=0:end=14,setpts=PTS-STARTPTS[main];"
              "[v2]trim=start=14:end=15,setpts=PTS-STARTPTS[tail];"
              "[tail][main]xfade=transition=fade:duration=1:offset=0[out]")
        subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", png_path, "-filter_complex", vf, "-map", "[out]", "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", bg_path], check=True)
    return bg_path

def render_storyboard_video(
    audio_path: str,
    subtitle_ass_path: str,
    bg_file: str,
    output_video_path: str,
    storyboard: Optional[VisualStoryboard] = None,
    timeout_sec: int = 180,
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
        
    # Flash overlay giữa các scene
    flash_png = f"{out_dir}/flash_white.png"
    flash_img = Image.new('RGBA', (WIDTH, HEIGHT), (255, 255, 255, 255))
    flash_img.save(flash_png)
    inputs.extend(["-loop", "1", "-framerate", "25", "-i", flash_png])
    flash_input_idx = input_idx; input_idx += 1
    
    for idx, sc in enumerate(storyboard.scenes):
        st = sc.start
        en = sc.end
        
        # Flash trắng nháy 0.15s đầu mỗi scene (trừ scene đầu)
        if idx > 0 and st > 0.2:
            filters.append(f"[{flash_input_idx}:v]format=rgba,fade=in:st={st-0.05}:d=0.05:alpha=1,fade=out:st={st}:d=0.12:alpha=1[flash_{idx}]")
            filters.append(f"[{last_v}][flash_{idx}]overlay=0:0:enable='between(t,{st-0.05},{st+0.12})'[vflash_{idx}]")
            last_v = f"vflash_{idx}"
        display_text = (getattr(sc, "card_text", "") or sc.text).strip()
        
        if sc.layout_type == "HOOK":
            lines = textwrap.wrap(display_text, width=15)
            # category_title có thể được truyền vào từ ngoài, tạm thời fallback nếu script không có
            cat_text = script_data.get("category_title", "🔴 BẢN TIN GIÁO DỤC") if 'script_data' in locals() else "🔴 BẢN TIN GIÁO DỤC"
            enable_img = getattr(sc, "enable_image", True)
            img_path = next((v.asset_path for v in sc.visuals if v.asset_path and os.path.exists(v.asset_path)), None) if enable_img else None
            data = gen_hook(out_dir, sc.scene, lines, cat_text, img_path)
            
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["label"]])
            lbl_idx = input_idx; input_idx += 1
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            hl_y = 280 - data["cs1"]
            expr_hl = make_y_expr(st, en, hl_y)
            filters.append(f"[{lbl_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[v_hlbl_{idx}]")
            filters.append(f"[{last_v}][v_hlbl_{idx}]overlay=x='(W-({data['lbl_w']}+{data['cs1']}*2))/2':y='{expr_hl}':enable='between(t,{st},{en})'[vo2_{idx}]")
            last_v = f"vo2_{idx}"
            
            if "image" in data:
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                im_y = 850 - data["im_s"]
                expr_im = make_y_expr(st+0.5, en, im_y)
                filters.append(f"[{img_idx}:v]format=rgba,zoompan=z='min(zoom+0.0015,1.05)':d=1:s={data['im_w']+(data['im_s']*2)}x{data['im_h']+(data['im_s']*2)}:fps=25,fade=in:st={st+0.5}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[h_im_{idx}]")
                filters.append(f"[{last_v}][h_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.5},{en})'[vo2_im_{idx}]")
                last_v = f"vo2_im_{idx}"
            
            hc_y = hl_y + data['lbl_h'] + 60 - data['cs2'] + data['cs1']
            expr_hc = make_y_expr(st+0.3, en, hc_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st+0.3}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[v_hc_{idx}]")
            filters.append(f"[{last_v}][v_hc_{idx}]overlay=x='(W-({data['card_w']}+{data['cs2']}*2))/2':y='{expr_hc}':enable='between(t,{st+0.3},{en})'[vo3_{idx}]")
            last_v = f"vo3_{idx}"
            
        elif sc.layout_type == "A":
            enable_img = getattr(sc, "enable_image", True)
            img_paths = [v.asset_path for v in sc.visuals if v.asset_path and os.path.exists(v.asset_path)] if enable_img else []
            lines = split_text_into_lines(display_text, max_words=6)
            
            if img_paths:
                data = gen_scene_a(out_dir, sc.scene, img_paths, lines[:2])
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["caption"]])
                cap_idx = input_idx; input_idx += 1
                
                im_y = 300 - data["im_s"]
                cap_y = 300 + data["im_h"] + 40 - data["c_s"]
                
                expr_im = make_y_expr(st, en, im_y)
                filters.append(f"[{img_idx}:v]format=rgba,zoompan=z='min(zoom+0.0015,1.05)':d=1:s={data['im_w']+(data['im_s']*2)}x{data['im_h']+(data['im_s']*2)}:fps=25,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_im_{idx}]")
                filters.append(f"[{last_v}][a_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st},{en})'[va1_{idx}]")
                last_v = f"va1_{idx}"
                
                expr_cap = make_y_expr(st+0.4, en, cap_y)
                filters.append(f"[{cap_idx}:v]format=rgba,fade=in:st={st+0.4}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_cap_{idx}]")
                filters.append(f"[{last_v}][a_cap_{idx}]overlay=x='(W-({data['c_w']}+{data['c_s']}*2))/2':y='{expr_cap}':enable='between(t,{st+0.4},{en})'[va2_{idx}]")
                last_v = f"va2_{idx}"
            else:
                # Fallback sang Layout C không ảnh nếu tắt ảnh
                data = gen_scene_c(out_dir, sc.scene, lines, None)
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
                card_idx = input_idx; input_idx += 1
                c_card_y = 800 - data["c_h"]//2 - data["s_blur"]
                expr_cc = make_y_expr(st, en, c_card_y)
                filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_c_card_{idx}]")
                filters.append(f"[{last_v}][a_c_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[va1_{idx}]")
                last_v = f"va1_{idx}"
                
                current_y = 800 - data["t_h"]//2
                for i, l_path in enumerate(data["lines"]):
                    inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                    l_idx = input_idx; input_idx += 1
                    w_png, h_png = data["line_dims"][i]
                    l_start = st + 0.3 + i*0.15
                    expr_cl = make_y_expr(l_start, en, current_y)
                    filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[a_c_l_{idx}_{i}]")
                    filters.append(f"[{last_v}][a_c_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_cl}':enable='between(t,{l_start},{en})'[va{2+i}_{idx}]")
                    last_v = f"va{2+i}_{idx}"
                    current_y += (h_png + 30)
            
        elif sc.layout_type == "B":
            user_stat = getattr(sc, "stat_data", {}) or {}
            val_text = user_stat.get("value", "").strip()
            lbl_text = user_stat.get("label", "").strip()
            if not val_text:
                stat_info = extract_real_metric_or_stat(display_text, sc.visuals)
                if stat_info:
                    val_text, lbl_text = stat_info
                else:
                    val_text, lbl_text = "100%", "SỐ LIỆU NỔI BẬT"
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
            
            st_y = (600 - data["st_h"]//2) if "image" in data else (750 - data["st_h"]//2)
            lbl_y = (600 + data["st_h"]//2 + 20 - data["c_s"]) if "image" in data else (750 + data["st_h"]//2 + 20 - data["c_s"])
            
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
                im_y = 1000 - data["im_s"]
                expr_im = make_y_expr(st+0.7, en, im_y)
                filters.append(f"[{img_idx}:v]format=rgba,zoompan=z='min(zoom+0.0015,1.05)':d=1:s={data['im_w']+(data['im_s']*2)}x{data['im_h']+(data['im_s']*2)}:fps=25,fade=in:st={st+0.7}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[b_im_{idx}]")
                filters.append(f"[{last_v}][b_im_{idx}]overlay=x='(W-({data['im_w']} + {data['im_s']}*2))/2':y='{expr_im}':enable='between(t,{st+0.7},{en})'[vb3_{idx}]")
                last_v = f"vb3_{idx}"
            
        elif sc.layout_type == "C":
            lines = split_text_into_lines(display_text, max_words=5)
            enable_img = getattr(sc, "enable_image", True)
            img_path = None
            if enable_img:
                img_path = next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path) and v.style.get("provenance", {}).get("source_type") == "user_custom"), None) or \
                           next((v.asset_path for v in sc.visuals if v.type != "stat" and v.asset_path and os.path.exists(v.asset_path)), None)
            data = gen_scene_c(out_dir, sc.scene, lines, img_path)
            
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            if "image" in data:
                c_card_y = 600 - data["c_h"]//2 - data["s_blur"]
            else:
                c_card_y = 800 - data["c_h"]//2 - data["s_blur"]
            
            expr_cc = make_y_expr(st, en, c_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[c_card_{idx}]")
            filters.append(f"[{last_v}][c_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_cc}':enable='between(t,{st},{en})'[vc1_{idx}]")
            last_v = f"vc1_{idx}"
            
            if "image" in data:
                current_y = 600 - data["t_h"]//2
            else:
                current_y = 800 - data["t_h"]//2
                
            for i, l_path in enumerate(data["lines"]):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                l_idx = input_idx; input_idx += 1
                w_png, h_png = data["line_dims"][i]
                l_start = st + 0.3 + i*0.15
                expr_cl = make_y_expr(l_start, en, current_y)
                filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[c_l_{idx}_{i}]")
                filters.append(f"[{last_v}][c_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_cl}':enable='between(t,{l_start},{en})'[vc{2+i}_{idx}]")
                last_v = f"vc{2+i}_{idx}"
                current_y += (h_png + 30)
                
            if "image" in data:
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["image"]])
                img_idx = input_idx; input_idx += 1
                im_y = 950 - data["im_s"]
                expr_im = make_y_expr(st+0.6, en, im_y)
                filters.append(f"[{img_idx}:v]format=rgba,zoompan=z='min(zoom+0.0015,1.05)':d=1:s={data['im_w']+(data['im_s']*2)}x{data['im_h']+(data['im_s']*2)}:fps=25,fade=in:st={st+0.6}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[c_im_{idx}]")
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
            lines = split_text_into_lines(quote_text, max_words=5)
            data = gen_scene_d(out_dir, sc.scene, lines, author_text)
            
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            d_card_y = 780 - data["c_h"]//2 - data["s_blur"]
            expr_dc = make_y_expr(st, en, d_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[d_card_{idx}]")
            filters.append(f"[{last_v}][d_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_dc}':enable='between(t,{st},{en})'[vd1_{idx}]")
            last_v = f"vd1_{idx}"
            
            current_y = 780 - data["t_h"]//2 + 35
            for i, l_path in enumerate(data["lines"]):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", l_path])
                l_idx = input_idx; input_idx += 1
                w_png, h_png = data["line_dims"][i]
                l_start = st + 0.25 + i * 0.12
                expr_dl = make_y_expr(l_start, en, current_y)
                filters.append(f"[{l_idx}:v]format=rgba,fade=in:st={l_start}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[d_l_{idx}_{i}]")
                filters.append(f"[{last_v}][d_l_{idx}_{i}]overlay=x='(W-{w_png})/2':y='{expr_dl}':enable='between(t,{l_start},{en})'[vd{2+i}_{idx}]")
                last_v = f"vd{2+i}_{idx}"
                current_y += (h_png + 24)
                
            if data.get("author"):
                inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["author"]])
                auth_idx = input_idx; input_idx += 1
                auth_y = current_y + 15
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
                    l_val = l_val or "TRƯỚC"
                    r_val = r_val or "NAY"
                
            data = gen_scene_e(out_dir, sc.scene, l_val, l_lbl, r_val, r_lbl, title_t)
            inputs.extend(["-loop", "1", "-framerate", "25", "-i", data["card"]])
            card_idx = input_idx; input_idx += 1
            
            e_card_y = 780 - data["c_h"]//2 - data["s_blur"]
            expr_ec = make_y_expr(st, en, e_card_y)
            filters.append(f"[{card_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[e_card_{idx}]")
            filters.append(f"[{last_v}][e_card_{idx}]overlay=x='(W-({data['c_w']}+{data['s_blur']}*2))/2':y='{expr_ec}':enable='between(t,{st},{en})'[ve1_{idx}]")
            last_v = f"ve1_{idx}"
            
        elif sc.layout_type == "CTA":
            lines = split_text_into_lines(display_text, max_words=5)
            data = gen_ending(out_dir, sc.scene, lines)
            inputs.extend(["-framerate", "25", "-loop", "1", "-i", data["frames"]])
            end_idx = input_idx; input_idx += 1
            
            cta_y = 800 - data["card_h"]//2 - data["cs"]
            expr_cta = make_y_expr(st, en, cta_y)
            filters.append(f"[{end_idx}:v]format=rgba,fade=in:st={st}:d=0.3:alpha=1,fade=out:st={en-0.2}:d=0.2:alpha=1[e_cta_{idx}]")
            filters.append(f"[{last_v}][e_cta_{idx}]overlay=x='(W-({data['card_w']}+{data['cs']}*2))/2':y='{expr_cta}':enable='between(t,{st},{en})'[ve1_{idx}]")
            last_v = f"ve1_{idx}"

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
    y_prog = 1860  # Sát đáy, dưới subtitle
    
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

