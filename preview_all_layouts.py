"""Ghép frame tĩnh 1080×1920 cho mọi layout từ data/demo_all_layouts.json."""
from __future__ import annotations

import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

from visual_composer import (
    CARD_MAX_W,
    CHANNEL_DISPLAY_NAME,
    CHANNEL_HANDLE,
    CONTENT_BOTTOM,
    CONTENT_TOP,
    FONT_BLACK,
    FONT_BOLD,
    FOOTER_Y,
    HEADER_TOP,
    HEIGHT,
    HOOK_CARD_MAX_H,
    HOOK_CARD_TOP,
    HOOK_IMG_MAX_H,
    LAYOUT_A_CAPTION_TOP,
    LAYOUT_A_IMG_MAX_H,
    LAYOUT_A_IMG_TOP,
    LAYOUT_B_LABEL_TOP,
    LAYOUT_B_STAT_BOTTOM,
    LAYOUT_B_STAT_TOP,
    LAYOUT_C_CARD_MAX_H,
    LAYOUT_C_CARD_TOP,
    LAYOUT_C_IMG_BOTTOM,
    LAYOUT_C_IMG_MAX_H,
    PROGRESS_Y,
    SAFE_MARGIN_X,
    STACK_GAP,
    SUBTITLE_MARGIN_V,
    WIDTH,
    clamp_top,
    fit_card_text,
    format_article_stamp,
    gen_chrome_chip,
    gen_ending,
    gen_hook,
    gen_scene_a,
    gen_scene_b,
    gen_scene_c,
    gen_scene_d,
    gen_scene_e,
    gen_scene_f,
    gen_scene_g,
    gen_scene_h,
    gen_scene_i,
    gen_scene_j,
    overlay_y,
    stack_below,
)

OUT_DIR = os.path.join("output", "layout_preview")
WORK_DIR = os.path.join(OUT_DIR, "_parts")
BG_CANDIDATES = [
    os.path.join("assets", "backgrounds", "gradient", "gradient_orange_pink.png"),
    os.path.join("assets", "backgrounds", "gradient", "gradient_violet_blue.png"),
]


def pick_image(pattern: str) -> str | None:
    files = sorted(glob.glob(pattern))
    return files[0] if files else None


def load_bg() -> Image.Image:
    for path in BG_CANDIDATES:
        if os.path.exists(path):
            im = Image.open(path).convert("RGBA")
            return im.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    img = Image.new("RGBA", (WIDTH, HEIGHT), (8, 5, 18, 255))
    return img


def paste_png(canvas: Image.Image, path: str, x: int, y: int) -> None:
    im = Image.open(path).convert("RGBA")
    canvas.alpha_composite(im, dest=(int(x), int(y)))


def paste_centered_card(canvas: Image.Image, path: str, visual_top: int, blur: int, inner_w: int) -> int:
    y = overlay_y(visual_top, blur)
    x = (WIDTH - (inner_w + blur * 2)) // 2
    paste_png(canvas, path, x, y)
    return y


def paste_centered_raw(canvas: Image.Image, path: str, y: int, png_w: int | None = None) -> None:
    im = Image.open(path).convert("RGBA")
    w = png_w or im.width
    x = (WIDTH - w) // 2
    canvas.alpha_composite(im, dest=(x, int(y)))


def draw_chrome(canvas: Image.Image, stamp: str, progress_frac: float) -> None:
    hdr = gen_chrome_chip(os.path.join(WORK_DIR, "chrome_header.png"), CHANNEL_DISPLAY_NAME, gradient=True, font_size=26)
    paste_png(canvas, hdr["path"], SAFE_MARGIN_X - hdr["blur"], overlay_y(HEADER_TOP, hdr["blur"]))
    if stamp:
        date_chip = gen_chrome_chip(os.path.join(WORK_DIR, "chrome_date.png"), stamp, gradient=False, font_size=22)
        date_x = WIDTH - SAFE_MARGIN_X - date_chip["w"] - date_chip["blur"]
        paste_png(canvas, date_chip["path"], date_x, overlay_y(HEADER_TOP, date_chip["blur"]))
    foot = gen_chrome_chip(os.path.join(WORK_DIR, "chrome_footer.png"), CHANNEL_HANDLE, gradient=False, font_size=24)
    foot_x = (WIDTH - (foot["w"] + foot["blur"] * 2)) // 2
    paste_png(canvas, foot["path"], foot_x, overlay_y(FOOTER_Y, foot["blur"]))

    bar_w, bar_h = 900, 6
    bar_bg = Image.new("RGBA", (bar_w, bar_h), (255, 255, 255, 38))
    start_x = (WIDTH - bar_w) // 2
    canvas.alpha_composite(bar_bg, dest=(start_x, PROGRESS_Y))
    fill_w = max(1, int(bar_w * max(0.08, min(1.0, progress_frac))))
    from visual_composer import get_gradient_image
    fg = get_gradient_image(bar_w, bar_h, (255, 107, 74), (236, 72, 153)).crop((0, 0, fill_w, bar_h))
    canvas.alpha_composite(fg, dest=(start_x, PROGRESS_Y))


def draw_subtitle(canvas: Image.Image, text: str, show: bool) -> None:
    if not show or not text:
        return
    font = ImageFont.truetype(FONT_BOLD, 54)
    sample = text.strip()[:28]
    bbox = font.getbbox(sample)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    img = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((8 - bbox[0] + 4, 8 - bbox[1] + 4), sample, font=font, fill=(0, 0, 0, 140))
    draw.text((8 - bbox[0], 8 - bbox[1]), sample, font=font, fill=(255, 255, 255, 255))
    y = HEIGHT - SUBTITLE_MARGIN_V - img.height
    canvas.alpha_composite(img, dest=((WIDTH - img.width) // 2, y))


def paste_c_lines(canvas: Image.Image, data: dict, card_top: int) -> None:
    current_y = card_top + 60
    for i, l_path in enumerate(data["lines"]):
        w_png, h_png = data["line_dims"][i]
        paste_centered_raw(canvas, l_path, current_y, w_png)
        current_y += h_png + 24


def render_layout(layout: str, scene: dict, idx: int, img_web: str | None, img_snip: str | None) -> Image.Image:
    canvas = load_bg()
    text = (scene.get("card_text") or scene.get("text") or "").strip()
    enable_img = scene.get("enable_image", True)
    img = img_web if enable_img else None
    n = idx + 1

    if layout == "HOOK":
        lines, font_hk, _ = fit_card_text(
            text, FONT_BLACK, CARD_MAX_W - 100, HOOK_CARD_MAX_H, start_size=78, min_size=44, pad_y=40
        )
        data = gen_hook(WORK_DIR, n, lines, CHANNEL_DISPLAY_NAME, img if enable_img else None, font=font_hk)
        paste_centered_card(canvas, data["card"], HOOK_CARD_TOP, data["cs2"], data["card_w"])
        if "image" in data:
            im_top = stack_below(HOOK_CARD_TOP + data["card_h"] + data["cs2"], data["im_h"], max_bottom=1400)
            paste_centered_card(canvas, data["image"], im_top, data["im_s"], data["im_w"])

    elif layout == "A":
        lines, font_cap, _ = fit_card_text(text, FONT_BOLD, CARD_MAX_W - 80, 250, start_size=60, min_size=36, pad_y=20)
        paths = [p for p in (img_web, img_snip) if p]
        if paths:
            data = gen_scene_a(WORK_DIR, n, paths[:2], lines, font=font_cap)
            paste_centered_card(canvas, data["image"], LAYOUT_A_IMG_TOP, data["im_s"], data["im_w"])
            cap_top = max(LAYOUT_A_CAPTION_TOP, LAYOUT_A_IMG_TOP + data["im_h"] + STACK_GAP)
            cap_top = clamp_top(cap_top, data["c_h"], LAYOUT_A_CAPTION_TOP, CONTENT_BOTTOM)
            paste_centered_card(canvas, data["caption"], cap_top, data["c_s"], data["c_w"])
        else:
            data = gen_scene_c(WORK_DIR, n, lines, None, font=font_cap)
            card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, 1200)
            paste_centered_card(canvas, data["card"], card_top, data["s_blur"], data["c_w"])
            paste_c_lines(canvas, data, card_top)

    elif layout == "B":
        sd = scene.get("stat_data") or {}
        data = gen_scene_b(WORK_DIR, n, sd.get("value", "815"), sd.get("label", "TRIỆU ĐỒNG"), img, is_peak=True)
        last_stat = os.path.join(WORK_DIR, f"s{n}_b_stat_019.png")
        st_y = overlay_y(LAYOUT_B_STAT_TOP + max(0, (LAYOUT_B_STAT_BOTTOM - LAYOUT_B_STAT_TOP - data["st_h"]) // 2), 0)
        paste_centered_raw(canvas, last_stat, st_y, data["st_w"])
        paste_centered_card(canvas, data["label"], LAYOUT_B_LABEL_TOP, data["c_s"], data["lbl_w"])
        if "image" in data:
            im_top = stack_below(LAYOUT_B_LABEL_TOP + data["lbl_h"] + data["c_s"], data["im_h"], max_bottom=LAYOUT_C_IMG_BOTTOM)
            paste_centered_card(canvas, data["image"], im_top, data["im_s"], data["im_w"])

    elif layout == "C":
        img_c = img_snip or img
        max_h = LAYOUT_C_CARD_MAX_H if img_c else min(LAYOUT_C_CARD_MAX_H + 120, 720)
        lines, font_c, _ = fit_card_text(text, FONT_BOLD, CARD_MAX_W - 140, max_h, start_size=52 if img_c else 60, min_size=36, pad_y=60)
        data = gen_scene_c(WORK_DIR, n, lines, img_c, font=font_c)
        max_card_bottom = (LAYOUT_C_IMG_BOTTOM - LAYOUT_C_IMG_MAX_H - STACK_GAP) if "image" in data else 1200
        card_top = clamp_top(LAYOUT_C_CARD_TOP, data["c_h"], CONTENT_TOP, max_card_bottom)
        paste_centered_card(canvas, data["card"], card_top, data["s_blur"], data["c_w"])
        paste_c_lines(canvas, data, card_top)
        if "image" in data:
            im_top = stack_below(card_top + data["c_h"] + data["s_blur"], data["im_h"], max_bottom=LAYOUT_C_IMG_BOTTOM)
            paste_centered_card(canvas, data["image"], im_top, data["im_s"], data["im_w"])

    elif layout == "D":
        qd = scene.get("quote_data") or {}
        quote = qd.get("quote") or text
        author = qd.get("author") or ""
        lines, font_q, _ = fit_card_text(quote, FONT_BOLD, CARD_MAX_W - 160, 420, start_size=58, min_size=36, pad_y=55)
        data = gen_scene_d(WORK_DIR, n, lines, author, font=font_q)
        card_top = clamp_top(520, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
        paste_centered_card(canvas, data["card"], card_top, data["s_blur"], data["c_w"])
        current_y = card_top + data["text_top"]
        for i, l_path in enumerate(data["lines"]):
            w_png, _h = data["line_dims"][i]
            paste_centered_raw(canvas, l_path, current_y, w_png)
            current_y += data["line_stride"]
        if data.get("author"):
            paste_centered_raw(canvas, data["author"], card_top + data["author_top"], data["author_w"])

    elif layout == "E":
        cd = scene.get("compare_data") or {}
        data = gen_scene_e(
            WORK_DIR, n,
            cd.get("left_val", "3 MÔN"), cd.get("left_lbl", "TRƯỚC"),
            cd.get("right_val", "2 MÔN"), cd.get("right_lbl", "NAY"),
            cd.get("title", "SO SÁNH"),
        )
        e_top = clamp_top(620, data["c_h"], 400, 1400)
        paste_centered_card(canvas, data["card"], e_top, data["s_blur"], data["c_w"])

    elif layout == "F":
        sd = scene.get("steps_data") or {}
        data = gen_scene_f(WORK_DIR, n, sd.get("title", "CÁC BƯỚC"), sd.get("items") or [])
        f_top = clamp_top(420, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
        paste_centered_card(canvas, data["card"], f_top, data["s_blur"], data["c_w"])

    elif layout == "G":
        ld = scene.get("list_data") or {}
        data = gen_scene_g(WORK_DIR, n, ld.get("title", "DANH MỤC"), ld.get("items") or [])
        g_top = clamp_top(420, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
        paste_centered_card(canvas, data["card"], g_top, data["s_blur"], data["c_w"])

    elif layout == "H":
        rd = scene.get("rank_data") or {}
        data = gen_scene_h(WORK_DIR, n, rd.get("value", "TOP 8"), rd.get("label", "XẾP HẠNG"), rd.get("sub", ""))
        h_top = clamp_top(480, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
        paste_centered_card(canvas, data["card"], h_top, data["s_blur"], data["c_w"])

    elif layout == "I":
        nd = scene.get("note_data") or {}
        data = gen_scene_i(WORK_DIR, n, nd.get("badge", "LƯU Ý"), nd.get("text") or text)
        i_top = clamp_top(480, data["c_h"], CONTENT_TOP, CONTENT_BOTTOM)
        paste_centered_card(canvas, data["card"], i_top, data["s_blur"], data["c_w"])

    elif layout == "J":
        pd = scene.get("place_data") or {}
        data = gen_scene_j(WORK_DIR, n, pd.get("place", "Hà Nội"), pd.get("fact", ""), img)
        max_card_bottom = (LAYOUT_C_IMG_BOTTOM - LAYOUT_C_IMG_MAX_H - STACK_GAP) if "image" in data else CONTENT_BOTTOM
        j_top = clamp_top(420, data["c_h"], CONTENT_TOP, max_card_bottom)
        paste_centered_card(canvas, data["card"], j_top, data["s_blur"], data["c_w"])
        if "image" in data:
            im_top = stack_below(j_top + data["c_h"] + data["s_blur"], data["im_h"], max_bottom=LAYOUT_C_IMG_BOTTOM)
            paste_centered_card(canvas, data["image"], im_top, data["im_s"], data["im_w"])

    elif layout == "CTA":
        lines, font_cta, _ = fit_card_text(text, FONT_BLACK, CARD_MAX_W - 120, 480, start_size=70, min_size=40, pad_y=40)
        data = gen_ending(WORK_DIR, n, lines, font=font_cta)
        cta_top = clamp_top(620, data["card_h"], 400, 1400)
        paste_centered_card(canvas, data["card"], cta_top, data["cs"], data["card_w"])

    return canvas


def draw_safe_zones() -> Image.Image:
    canvas = load_bg()
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    zones = [
        (0, 100, (80, 30, 30, 90), "CHET TREN 0-100"),
        (100, 260, (80, 70, 20, 80), "LABEL 100-260"),
        (260, 1480, (20, 80, 50, 55), "NOI DUNG 260-1480"),
        (1480, 1650, (20, 50, 90, 80), "SUBTITLE 1480-1650"),
        (1650, 1780, (70, 40, 80, 80), "FOOTER + PROGRESS 1650-1780"),
        (1780, 1920, (80, 30, 30, 90), "CHET DUOI 1780-1920"),
    ]
    font = ImageFont.truetype(FONT_BOLD, 28)
    for y0, y1, color, label in zones:
        d.rectangle([0, y0, WIDTH, y1], fill=color)
        d.line([(0, y0), (WIDTH, y0)], fill=(255, 255, 255, 160), width=2)
        d.text((SAFE_MARGIN_X, y0 + 12), label, font=font, fill=(255, 255, 255, 230))
    d.line([(SAFE_MARGIN_X, 0), (SAFE_MARGIN_X, HEIGHT)], fill=(255, 255, 255, 90), width=2)
    d.line([(WIDTH - SAFE_MARGIN_X, 0), (WIDTH - SAFE_MARGIN_X, HEIGHT)], fill=(255, 255, 255, 90), width=2)
    canvas.alpha_composite(overlay)
    draw_chrome(canvas, "17/08/2026 14:30 · VNExpress", 0.45)
    draw_subtitle(canvas, "mau phu de karaoke", True)
    return canvas


def contact_sheet(paths: list[str]) -> Image.Image:
    cols, rows = 4, 3
    tw, th = 270, 480
    pad = 16
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + 36) + pad), (12, 12, 20))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT_BOLD, 18)
    for i, path in enumerate(paths[:12]):
        r, c = divmod(i, cols)
        im = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad + 36)
        sheet.paste(im, (x, y))
        draw.text((x, y + th + 6), os.path.basename(path).replace(".png", ""), font=font, fill=(255, 255, 255))
    return sheet


def main() -> None:
    import json

    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    script_path = os.path.join("data", "demo_all_layouts.json")
    with open(script_path, encoding="utf-8") as f:
        script = json.load(f)

    img_web = pick_image(os.path.join("data", "image_cache", "web_web_*.jpg")) or pick_image(
        os.path.join("data", "image_cache", "cand_*.jpg")
    )
    img_snip = pick_image(os.path.join("data", "image_cache", "snippet_*.png"))
    stamp = format_article_stamp(script.get("published_at", "Mon, 17 Aug 2026 14:30:00 +0700"), script.get("source_name", "VNExpress"))

    zones = draw_safe_zones()
    zones_path = os.path.join(OUT_DIR, "00_safe_zones.png")
    zones.convert("RGB").save(zones_path, quality=92)
    print(f"saved {zones_path}")

    scenes = script.get("scenes") or []
    saved = []
    total = max(len(scenes), 1)
    for i, sc in enumerate(scenes):
        layout = str(sc.get("layout_type", "C")).upper()
        canvas = render_layout(layout, sc, i, img_web, img_snip)
        draw_chrome(canvas, stamp, (i + 1) / total)
        draw_subtitle(canvas, sc.get("text", ""), layout not in ("HOOK",))
        name = f"{i+1:02d}_{layout}.png"
        out = os.path.join(OUT_DIR, name)
        canvas.convert("RGB").save(out, quality=92)
        saved.append(out)
        print(f"saved {out}")

    sheet = contact_sheet(saved)
    sheet_path = os.path.join(OUT_DIR, "contact_sheet.png")
    sheet.save(sheet_path, quality=92)
    print(f"saved {sheet_path}")
    print(f"DONE {len(saved)} frames + safe zones → {OUT_DIR}")


if __name__ == "__main__":
    main()
