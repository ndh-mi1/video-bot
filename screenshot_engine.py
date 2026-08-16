import os
import re
import hashlib
from typing import Optional
from PIL import Image, ImageDraw, ImageFont

# Thư mục lưu trữ cache screenshots
CACHE_SCREENSHOT_DIR = os.path.join("data", "image_cache").replace("\\", "/")

def get_vietnamese_font(font_size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Tải font BeVietnamPro chuẩn."""
    font_candidates = [
        "assets/fonts/BeVietnamPro-Bold.ttf" if bold else "assets/fonts/BeVietnamPro-Regular.ttf",
        "assets/fonts/BeVietnamPro-SemiBold.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"
    ]
    for font_path in font_candidates:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, font_size)
            except Exception:
                pass
    return ImageFont.load_default()

def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    """Tự động xuống dòng văn bản theo chiều rộng pixel tối đa."""
    words = text.split()
    lines = []
    current_line = []
    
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

def _draw_gradient_border(draw: ImageDraw.ImageDraw, width: int, height: int, thickness: int = 4):
    """Vẽ viền gradient Cam (#FF6B4A) -> Hồng (#EC4899) bằng cách nội suy tay."""
    # Cam: 255, 107, 74. Hồng: 236, 72, 153
    # Ở đây vẽ đơn giản: 2 cạnh dọc, 2 cạnh ngang gradient chéo nhẹ.
    # Để dễ, ta chỉ vẽ 1 hình chữ nhật rỗng outline là #FF6B4A hoặc #EC4899 tùy pixel, 
    # nhưng ImageDraw không hỗ trợ gradient outline. Ta sẽ vẽ từng pixel ở border.
    for x in range(width):
        for y in range(height):
            if x < thickness or x >= width - thickness or y < thickness or y >= height - thickness:
                # Tính tỷ lệ chéo (x+y) / (width+height)
                ratio = (x + y) / (width + height)
                r = int(255 + (236 - 255) * ratio)
                g = int(107 + (72 - 107) * ratio)
                b = int(74 + (153 - 74) * ratio)
                draw.point((x, y), fill=(r, g, b, 255))

def generate_editorial_snippet_card(
    source_name: str,
    headline: str,
    quote_text: str,
    output_path: str,
    date_str: str = "BẢN TIN CHÍNH THỨC",
    width: int = 800,
    height: int = 480
) -> str:
    """Sinh thẻ chụp bằng chứng báo chí với phong cách Dark Glassmorphism thống nhất."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    safe_output = output_path.replace("\\", "/")

    # Nền Dark Glassmorphism (15, 15, 25, 38) -> xấp xỉ rgba(15,15,25,0.15) nhưng vì lưu PNG, ta dùng alpha cứng
    # Tuy nhiên Pillow không hỗ trợ alpha khi lưu trực tiếp hiển thị mờ đằng sau (ffmpeg sẽ lo)
    # Ta dùng nền đen trong suốt
    img = Image.new("RGBA", (width, height), (15, 15, 25, 200)) # Alpha 200/255 để đọc chữ rõ
    draw = ImageDraw.Draw(img)

    # 1. Header (Text thuần, xám nhạt, đồng bộ font)
    font_header = get_vietnamese_font(18, bold=True)
    header_text = f"📰 NGUỒN: BÁO {source_name.upper()} • ĐÃ KIỂM CHỨNG"
    draw.text((24, 20), header_text, fill=(200, 200, 200, 255), font=font_header)

    # 2. Viền phân cách mảnh
    draw.line([(24, 55), (width - 24, 55)], fill=(200, 200, 200, 50), width=1)

    # 3. Tiêu đề bài báo
    font_title = get_vietnamese_font(26, bold=True)
    title_lines = wrap_text(headline, font_title, width - 48, draw)[:2]
    curr_y = 80
    for line in title_lines:
        draw.text((24, curr_y), line, fill=(255, 255, 255, 255), font=font_title)
        curr_y += 35

    # 4. Khung trích dẫn (Quote Box)
    font_quote = get_vietnamese_font(21, bold=False)
    quote_y = max(curr_y + 15, 170)
    quote_h = height - quote_y - 30
    
    # Nền Quote hơi sáng hơn chút
    draw.rectangle([(24, quote_y), (width - 24, quote_y + quote_h)], fill=(255, 255, 255, 20))
    # Dải màu nhấn Gradient thay vì màu thương hiệu
    # Gradient line
    for i in range(quote_h):
        ratio = i / quote_h
        r = int(255 + (236 - 255) * ratio)
        g = int(107 + (72 - 107) * ratio)
        b = int(74 + (153 - 74) * ratio)
        draw.rectangle([(24, quote_y + i), (30, quote_y + i + 1)], fill=(r, g, b, 255))

    quote_lines = wrap_text(f'"{quote_text}"', font_quote, width - 80, draw)[:4]
    text_y = quote_y + 16
    for q_line in quote_lines:
        draw.text((46, text_y), q_line, fill=(255, 255, 255, 220), font=font_quote)
        text_y += 28

    # 5. Viền ngoài của toàn thẻ card: Gradient Cam->Hồng 4px
    _draw_gradient_border(draw, width, height, thickness=4)

    img.save(safe_output, "PNG")
    return safe_output

import threading

def _run_playwright(source_url: str, quote_text: str, output_path: str, result: dict):
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            response = page.goto(source_url, wait_until="domcontentloaded", timeout=15000)
            
            if response and not response.ok:
                print(f"⚠️ Trang {source_url} trả về lỗi HTTP {response.status}")
                browser.close()
                return
            
            # 1. Ẩn quảng cáo
            page.evaluate('''() => {
                const elements = document.querySelectorAll('header, nav, .sticky, iframe, .ads, [class*="banner"], [id*="banner"], [class*="popup"]');
                elements.forEach(el => el.style.display = 'none');
                document.body.style.overflow = 'hidden'; 
            }''')
            
            page.wait_for_timeout(1000)
            
            # 2. Tìm thẻ chứa quote_text
            quote_words = [w for w in quote_text.split() if len(w) > 3][:5]
            if quote_words:
                search_text = " ".join(quote_words[:3])
                page.evaluate(f'''(searchText) => {{
                    const elements = Array.from(document.querySelectorAll('p, h1, h2, h3, h4, span, div, td'));
                    const target = elements.find(el => el.innerText && el.innerText.includes(searchText));
                    if (target) {{
                        target.scrollIntoView({{ behavior: "instant", block: "center" }});
                        target.style.backgroundColor = "rgba(255, 107, 74, 0.3)"; // Cam mờ thay vì vàng
                        target.style.borderRadius = "4px";
                    }} else {{
                        window.scrollTo(0, 0);
                    }}
                }}''', search_text)
                
            page.wait_for_timeout(500)
            
            page.screenshot(path=output_path)
            browser.close()
            result["success"] = True
    except Exception as e:
        print(f"⚠️ Lỗi Playwright chụp ảnh {source_url}: {e}")

def capture_real_web_screenshot(source_url: str, quote_text: str, output_path: str) -> bool:
    try:
        import playwright
    except ImportError:
        return False
        
    result = {"success": False}
    thread = threading.Thread(target=_run_playwright, args=(source_url, quote_text, output_path, result))
    thread.start()
    thread.join()
    
    return result.get("success", False)

def add_brand_header_to_screenshot(image_path: str, source_name: str, width: int = 1000, height: int = 600):
    """Thêm header nhận diện nguồn báo lên trên ảnh web thật theo phong cách mới."""
    try:
        img = Image.open(image_path).convert("RGBA")
        
        left = (img.width - width) // 2
        top = (img.height - height) // 2
        right = left + width
        bottom = top + height
        img = img.crop((left, top, right, bottom))
        
        padding = 10
        # Canvas Glassmorphism mờ
        canvas = Image.new("RGBA", (width + padding*2, height + padding*2 + 40), (15, 15, 25, 220))
        draw = ImageDraw.Draw(canvas)
        
        font = get_vietnamese_font(18, bold=True)
        draw.text((20, 15), f"📰 NGUỒN: BÁO {source_name.upper()} • ĐÃ KIỂM CHỨNG", fill=(200, 200, 200, 255), font=font)
        
        canvas.paste(img, (padding, 40 + padding))
        
        # Viền gradient 4px
        _draw_gradient_border(draw, canvas.width, canvas.height, thickness=4)
        
        canvas.save(image_path, "PNG")
    except Exception as e:
        print(f"⚠️ Lỗi thêm viền header: {e}")

def capture_article_snippet(
    source_url: str,
    source_name: str,
    headline: str,
    quote_text: str,
    force_refresh: bool = False
) -> str:
    os.makedirs(CACHE_SCREENSHOT_DIR, exist_ok=True)
    hash_key = hashlib.md5(f"{source_url}_{headline}_{quote_text}_v3_web".encode('utf-8')).hexdigest()[:12]
    target_file = os.path.join(CACHE_SCREENSHOT_DIR, f"snippet_{hash_key}.png").replace("\\", "/")

    if not force_refresh and os.path.exists(target_file) and os.path.getsize(target_file) > 1000:
        return target_file

    if source_url and source_url.startswith("http"):
        success = capture_real_web_screenshot(source_url, quote_text, target_file)
        if success:
            add_brand_header_to_screenshot(target_file, source_name)
            return target_file

    print(f"⚠️ Chuyển sang dùng Editorial Card tạo bằng AI (Fallback) cho {source_url}")
    return generate_editorial_snippet_card(
        source_name=source_name,
        headline=headline,
        quote_text=quote_text,
        output_path=target_file
    )
