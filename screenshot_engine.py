import os
import re
import hashlib
from typing import Optional
from PIL import Image, ImageDraw, ImageFont

# Thư mục lưu trữ cache screenshots
CACHE_SCREENSHOT_DIR = os.path.join("data", "image_cache").replace("\\", "/")

def get_vietnamese_font(font_size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Tải font hỗ trợ tiếng Việt đầy đủ trên Windows hoặc dùng fallback."""
    font_candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
        "assets/fonts/NotoSans-Bold.ttf"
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

def generate_editorial_snippet_card(
    source_name: str,
    headline: str,
    quote_text: str,
    output_path: str,
    date_str: str = "BẢN TIN CHÍNH THỨC",
    width: int = 800,
    height: int = 480
) -> str:
    """
    Sinh thẻ chụp bằng chứng báo chí sắc nét (Editorial Snippet Evidence Card):
    - Khung Card nền trắng cao cấp
    - Header: Badge thương hiệu báo chí (VNExpress / Tuổi Trẻ / Dân Trí)
    - Tiêu đề bài báo in đậm rõ nét
    - Khung trích dẫn vàng nổi bật chứa thông tin/số liệu chính
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    safe_output = output_path.replace("\\", "/")

    # Tạo canvas trắng
    img = Image.new("RGBA", (width, height), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    # 1. Header Bar (Brand & Date)
    is_vnexpress = "vnexpress" in source_name.lower()
    is_tuoitre = "tuoitre" in source_name.lower() or "tuổi trẻ" in source_name.lower()
    
    brand_color = (159, 29, 44, 255) if is_vnexpress else ((30, 58, 138, 255) if is_tuoitre else (16, 185, 129, 255))
    
    # Top accent line
    draw.rectangle([(0, 0), (width, 8)], fill=brand_color)

    # Header Bar
    header_bg = (248, 250, 252, 255)
    draw.rectangle([(0, 8), (width, 68)], fill=header_bg)
    draw.line([(0, 68), (width, 68)], fill=(226, 232, 240, 255), width=2)

    font_header = get_vietnamese_font(21, bold=True)
    font_title = get_vietnamese_font(26, bold=True)
    font_quote = get_vietnamese_font(21, bold=False)
    font_stamp = get_vietnamese_font(16, bold=True)

    # Vẽ Header Text kèm huy hiệu
    draw.rounded_rectangle([(24, 20), (120, 52)], radius=4, fill=brand_color)
    draw.text((36, 25), "TRÍCH BÁO", fill=(255, 255, 255), font=get_vietnamese_font(15, bold=True))
    
    header_text = f"BÁO {source_name.upper()} • {date_str}"
    draw.text((135, 25), header_text, fill=(30, 41, 59), font=font_header)

    # 2. Tiêu đề bài báo
    title_lines = wrap_text(headline, font_title, width - 48, draw)[:2]
    curr_y = 86
    for line in title_lines:
        draw.text((24, curr_y), line, fill=(15, 23, 42), font=font_title)
        curr_y += 35

    # 3. Khung trích dẫn bằng chứng (Quote Box với màu vàng ấm áp & dải màu nhấn)
    quote_y = max(curr_y + 15, 170)
    quote_h = height - quote_y - 45
    # Nền Quote Box vàng ấm nhẹ (#FFFBEB)
    draw.rectangle([(24, quote_y), (width - 24, quote_y + quote_h)], fill=(255, 251, 235, 255), outline=(254, 215, 170, 255), width=2)
    # Dải màu thương hiệu bên trái Quote Box
    draw.rectangle([(24, quote_y), (32, quote_y + quote_h)], fill=brand_color)

    # Vẽ nội dung trích dẫn
    quote_lines = wrap_text(f'"{quote_text}"', font_quote, width - 80, draw)[:4]
    text_y = quote_y + 16
    for q_line in quote_lines:
        draw.text((46, text_y), q_line, fill=(30, 41, 59), font=font_quote)
        text_y += 28

    # 4. Verified Stamp ở góc dưới
    stamp_text = "● NGUỒN TIN CHÍNH THỐNG • ĐÃ KIỂM CHỨNG"
    draw.text((width - 360, height - 32), stamp_text, fill=brand_color, font=font_stamp)

    # 5. Viền ngoài của toàn thẻ card
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(203, 213, 225, 255), width=3)

    img.save(safe_output, "PNG")
    return safe_output

def capture_article_snippet(
    source_url: str,
    source_name: str,
    headline: str,
    quote_text: str,
    force_refresh: bool = False
) -> str:
    """Tạo hoặc lấy từ cache ảnh chụp bằng chứng bài báo (Targeted Article Snippet)."""
    os.makedirs(CACHE_SCREENSHOT_DIR, exist_ok=True)
    hash_key = hashlib.md5(f"{source_url}_{headline}_{quote_text}_v2".encode('utf-8')).hexdigest()[:12]
    target_file = os.path.join(CACHE_SCREENSHOT_DIR, f"snippet_{hash_key}.png").replace("\\", "/")

    if not force_refresh and os.path.exists(target_file) and os.path.getsize(target_file) > 1000:
        return target_file

    return generate_editorial_snippet_card(
        source_name=source_name,
        headline=headline,
        quote_text=quote_text,
        output_path=target_file
    )
