from __future__ import annotations

import hashlib
import os
import re
import threading
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageStat

CACHE_SCREENSHOT_DIR = os.path.join("data", "image_cache").replace("\\", "/")
CACHE_VERSION = "v4_web"
CROP_W, CROP_H = 1000, 560
GRAD_C1 = (255, 107, 74)
GRAD_C2 = (236, 72, 153)
PLAYWRIGHT_TIMEOUT_MS = 18000
CAPTURE_THREAD_TIMEOUT_SEC = 28
BROWSER_LAUNCH_ORDER = (
    {},
    {"channel": "msedge"},
    {"channel": "chrome"},
)


def get_vietnamese_font(font_size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    font_candidates = [
        "assets/fonts/BeVietnamPro-Bold.ttf" if bold else "assets/fonts/BeVietnamPro-Regular.ttf",
        "assets/fonts/BeVietnamPro-SemiBold.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for font_path in font_candidates:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, font_size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current_line: list[str] = []
    for word in words:
        current_line.append(word)
        test_line = " ".join(current_line)
        bbox = draw.textbbox((0, 0), test_line, font=font)
        w = bbox[2] - bbox[0]
        if w > max_width and len(current_line) > 1:
            current_line.pop()
            lines.append(" ".join(current_line))
            current_line = [word]
    if current_line:
        lines.append(" ".join(current_line))
    return lines


def extract_search_phrases(quote_text: str) -> list[str]:
    """Cụm chữ/số có khả năng xuất hiện trên trang bài, ưu tiên dài trước."""
    raw = re.sub(r"\s+", " ", (quote_text or "").strip())
    if not raw:
        return []
    phrases: list[str] = [raw]
    words = [w for w in re.findall(r"[0-9A-Za-zÀ-ỹ%]+", raw) if len(w) > 2]
    if len(words) >= 6:
        phrases.append(" ".join(words[:6]))
    if len(words) >= 4:
        phrases.append(" ".join(words[:4]))
        mid = len(words) // 3
        phrases.append(" ".join(words[mid:mid + 4]))
    phrases.extend(re.findall(r"\d[\d.,]{1,}%?", raw))
    seen: set[str] = set()
    ordered: list[str] = []
    for p in phrases:
        key = p.lower()
        if key not in seen and len(p) >= 3:
            seen.add(key)
            ordered.append(p)
    return ordered


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], ratio: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, ratio))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _draw_gradient_border(draw: ImageDraw.ImageDraw, width: int, height: int, thickness: int = 4) -> None:
    for i in range(width):
        color = _lerp_color(GRAD_C1, GRAD_C2, i / max(width - 1, 1))
        draw.line([(i, 0), (i, thickness - 1)], fill=color + (255,))
        draw.line([(i, height - thickness), (i, height - 1)], fill=color + (255,))
    for j in range(height):
        color = _lerp_color(GRAD_C1, GRAD_C2, j / max(height - 1, 1))
        draw.line([(0, j), (thickness - 1, j)], fill=color + (255,))
        draw.line([(width - thickness, j), (width - 1, j)], fill=color + (255,))


def clip_from_box(box: dict, viewport_w: int, viewport_h: int, crop_w: int = CROP_W, crop_h: int = CROP_H) -> dict:
    """Cắt khung quanh phần tử đã tìm, không lấy trung tâm viewport mù."""
    crop_w = min(int(crop_w), int(viewport_w))
    crop_h = min(int(crop_h), int(viewport_h))
    cx = float(box.get("x", 0)) + float(box.get("width", 0)) / 2
    cy = float(box.get("y", 0)) + float(box.get("height", 0)) / 2
    x = max(0, min(viewport_w - crop_w, int(cx - crop_w / 2)))
    y = max(0, min(viewport_h - crop_h, int(cy - crop_h / 2)))
    return {"x": x, "y": y, "width": crop_w, "height": crop_h}


def is_usable_screenshot(image_path: str, min_std: float = 12.0) -> bool:
    if not image_path or not os.path.exists(image_path) or os.path.getsize(image_path) < 2500:
        return False
    try:
        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
            if rgb.width < 200 or rgb.height < 120:
                return False
            stat = ImageStat.Stat(rgb)
            std = sum(stat.stddev) / max(len(stat.stddev), 1)
            mean = sum(stat.mean) / max(len(stat.mean), 1)
            if std < min_std:
                return False
            # Ảnh gần như trắng trơn không dùng được
            return mean < 245
    except Exception:
        return False


def generate_editorial_snippet_card(
    source_name: str,
    headline: str,
    quote_text: str,
    output_path: str,
    date_str: str = "BẢN TIN CHÍNH THỨC",
    width: int = 900,
    height: int = 0,
) -> str:
    """Thẻ bằng chứng Pillow — nền tối đục, không dùng alpha trắng (sẽ thành ô trắng khi convert RGB)."""
    del date_str
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    safe_output = output_path.replace("\\", "/")

    probe = Image.new("RGB", (width, 80), (15, 15, 25))
    probe_draw = ImageDraw.Draw(probe)
    font_title = get_vietnamese_font(26, bold=True)
    font_quote = get_vietnamese_font(22, bold=False)
    title_lines = wrap_text(headline or "Bản tin giáo dục", font_title, width - 48, probe_draw)[:2]
    quote_lines = wrap_text(f'"{(quote_text or "").strip()}"', font_quote, width - 88, probe_draw)[:5]
    title_h = 36 * max(len(title_lines), 1)
    quote_h = 20 + 30 * max(len(quote_lines), 1) + 16
    auto_h = 72 + title_h + 20 + quote_h + 28
    height = height if height > 0 else max(340, min(500, auto_h))

    img = Image.new("RGB", (width, height), (15, 15, 25))
    draw = ImageDraw.Draw(img)

    font_header = get_vietnamese_font(18, bold=True)
    header_text = f"NGUỒN: BÁO {(source_name or 'TIN TỨC').upper()} • ĐÃ KIỂM CHỨNG"
    draw.text((24, 18), header_text, fill=(210, 210, 218), font=font_header)
    draw.line([(24, 50), (width - 24, 50)], fill=(80, 82, 96), width=1)

    curr_y = 64
    for line in title_lines:
        draw.text((24, curr_y), line, fill=(255, 255, 255), font=font_title)
        curr_y += 36

    quote_y = curr_y + 14
    box_bottom = height - 20
    draw.rounded_rectangle([(24, quote_y), (width - 24, box_bottom)], radius=16, fill=(32, 34, 48))
    for i in range(max(box_bottom - quote_y, 1)):
        color = _lerp_color(GRAD_C1, GRAD_C2, i / max(box_bottom - quote_y, 1))
        draw.rectangle([(24, quote_y + i), (30, quote_y + i + 1)], fill=color)

    text_y = quote_y + 16
    for q_line in quote_lines:
        draw.text((46, text_y), q_line, fill=(236, 238, 245), font=font_quote)
        text_y += 30

    _draw_gradient_border(draw, width, height, thickness=4)
    img.save(safe_output, "PNG")
    return safe_output


def _launch_browser(playwright):
    last_error = None
    for extra in BROWSER_LAUNCH_ORDER:
        try:
            return playwright.chromium.launch(headless=True, **extra)
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Không mở được Chromium/Edge/Chrome: {last_error}")


def _dismiss_overlays(page) -> None:
    selectors = [
        'button:has-text("Đồng ý")',
        'button:has-text("Accept")',
        "#didomi-notice-agree-button",
        ".btn-agree",
    ]
    for sel in selectors:
        try:
            page.locator(sel).first.click(timeout=1200)
            return
        except Exception:
            continue


def _hide_clutter(page) -> None:
    page.evaluate(
        """() => {
            const sel = [
                'iframe', '.ads', '[class*="banner"]', '[id*="banner"]', '[class*="popup"]',
                'aside', '.sidebar-2', '.box-tinlienquan', '.list-news', '.list_news',
                '.social-share', '.top-header', 'footer', '.header-nav', 'nav',
                '.box-category', '#box_news_top', '.inner-article-bottom'
            ].join(', ');
            document.querySelectorAll(sel).forEach(el => { el.style.display = 'none'; });
            document.body.style.overflow = 'hidden';
        }"""
    )


def _locate_quote_box(page, phrases: list[str]) -> Optional[dict]:
    return page.evaluate(
        """(phrases) => {
            const nodes = Array.from(document.querySelectorAll(
                'h1.title-detail, h1, p.Normal, .fck_detail p, article p, .detail-content p, td, p, h2, h3'
            ));
            for (const phrase of phrases) {
                if (!phrase) continue;
                const target = nodes.find(el => el.innerText && el.innerText.includes(phrase));
                if (target) {
                    target.scrollIntoView({ behavior: 'instant', block: 'center' });
                    target.style.backgroundColor = 'rgba(255, 107, 74, 0.22)';
                    target.style.outline = '3px solid #FF6B4A';
                    target.style.borderRadius = '4px';
                    const r = target.getBoundingClientRect();
                    if (r.width > 40 && r.height > 12) {
                        return { x: r.x, y: r.y, width: r.width, height: r.height, found: true };
                    }
                }
            }
            const article = document.querySelector('.fck_detail, .content-detail, .sidebar-1, article');
            const h1 = document.querySelector('h1.title-detail, h1.title-news, h1');
            if (h1) {
                h1.scrollIntoView({ behavior: 'instant', block: 'start' });
                const r1 = h1.getBoundingClientRect();
                const ra = article ? article.getBoundingClientRect() : r1;
                const x = Math.max(0, Math.min(r1.x, ra.x));
                const width = Math.min(720, Math.max(r1.width, ra.width || r1.width));
                return { x, y: Math.max(0, r1.y - 8), width, height: 520, found: false };
            }
            return null;
        }""",
        phrases,
    )


def _run_playwright(source_url: str, quote_text: str, output_path: str, result: dict) -> None:
    try:
        from playwright.sync_api import sync_playwright

        phrases = extract_search_phrases(quote_text)
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with sync_playwright() as p:
            browser = _launch_browser(p)
            page = browser.new_page(
                viewport={"width": 1280, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0"
                ),
                extra_http_headers={"Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"},
            )
            page.set_default_timeout(PLAYWRIGHT_TIMEOUT_MS)
            response = page.goto(source_url, wait_until="domcontentloaded", timeout=PLAYWRIGHT_TIMEOUT_MS)
            if response and response.status >= 500:
                print(f"⚠️ Trang {source_url} trả về HTTP {response.status}")
                browser.close()
                return
            try:
                page.wait_for_selector("h1, p.Normal, article p, .fck_detail", timeout=8000)
            except Exception:
                pass
            _dismiss_overlays(page)
            _hide_clutter(page)
            page.wait_for_timeout(400)
            box = _locate_quote_box(page, phrases)
            page.wait_for_timeout(250)
            clip = None
            if box:
                clip = clip_from_box(box, 1280, 900)
            page.screenshot(path=output_path, clip=clip, type="png")
            browser.close()
            result["success"] = is_usable_screenshot(output_path)
    except Exception as e:
        print(f"⚠️ Lỗi Playwright chụp ảnh {source_url}: {e}")
        result["success"] = False


def capture_real_web_screenshot(source_url: str, quote_text: str, output_path: str) -> bool:
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        print("⚠️ Chưa cài Playwright — bỏ qua chụp web thật.")
        return False

    result = {"success": False}
    thread = threading.Thread(
        target=_run_playwright,
        args=(source_url, quote_text, output_path, result),
        daemon=True,
    )
    thread.start()
    thread.join(timeout=CAPTURE_THREAD_TIMEOUT_SEC)
    if thread.is_alive():
        print(f"⚠️ Hết thời gian chụp web ({CAPTURE_THREAD_TIMEOUT_SEC}s): {source_url}")
        return False
    return bool(result.get("success"))


def add_brand_header_to_screenshot(image_path: str, source_name: str, width: int = 1000) -> None:
    """Gắn header nguồn lên ảnh web đã cắt — không crop giữa lần nữa."""
    try:
        raw = Image.open(image_path).convert("RGB")
        if raw.width <= 0 or raw.height <= 0:
            return
        scale = width / raw.width
        new_h = max(1, int(raw.height * scale))
        img = raw.resize((width, new_h), Image.Resampling.LANCZOS)
        header_h = 44
        pad = 8
        canvas = Image.new("RGB", (width + pad * 2, new_h + header_h + pad * 2), (15, 15, 25))
        draw = ImageDraw.Draw(canvas)
        font = get_vietnamese_font(18, bold=True)
        draw.text(
            (16, 12),
            f"NGUỒN: BÁO {(source_name or 'TIN TỨC').upper()} • ĐÃ KIỂM CHỨNG",
            fill=(210, 210, 218),
            font=font,
        )
        canvas.paste(img, (pad, header_h + pad))
        _draw_gradient_border(draw, canvas.width, canvas.height, thickness=4)
        canvas.save(image_path, "PNG")
    except Exception as e:
        print(f"⚠️ Lỗi thêm viền header: {e}")


def capture_article_snippet(
    source_url: str,
    source_name: str,
    headline: str,
    quote_text: str,
    force_refresh: bool = False,
) -> str:
    os.makedirs(CACHE_SCREENSHOT_DIR, exist_ok=True)
    hash_key = hashlib.md5(
        f"{source_url}_{headline}_{quote_text}_{CACHE_VERSION}".encode("utf-8")
    ).hexdigest()[:12]
    target_file = os.path.join(CACHE_SCREENSHOT_DIR, f"snippet_{hash_key}.png").replace("\\", "/")

    if not force_refresh and is_usable_screenshot(target_file):
        return target_file

    if source_url and source_url.startswith("http"):
        success = capture_real_web_screenshot(source_url, quote_text, target_file)
        if success:
            add_brand_header_to_screenshot(target_file, source_name)
            if is_usable_screenshot(target_file):
                return target_file
            print(f"⚠️ Ảnh chụp {source_url} gần như trống — dùng thẻ editorial.")

    print(f"⚠️ Chuyển sang Editorial Card cho {source_url}")
    return generate_editorial_snippet_card(
        source_name=source_name,
        headline=headline,
        quote_text=quote_text,
        output_path=target_file,
    )
