import os
import re
import json
import hashlib
import urllib.request
import urllib.parse
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

# Headers chuẩn trình duyệt hiện đại
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Các đuôi file và từ khóa rác cần lọc bỏ
IGNORED_PATTERNS = [
    r"favicon", r"avatar", r"logo_default", r"icon_", r"ad_", r"banner",
    r"1x1", r"pixel", r"\.gif$", r"badge", r"button", r"counter", r"share_btn"
]

def is_valid_image_url(url: str) -> bool:
    """Kiểm tra URL có phải là hình ảnh hợp lệ không (bỏ tracking pixels, icons, ads)."""
    if not url or not url.startswith(("http://", "https://")):
        return False
    lower_url = url.lower()
    for pat in IGNORED_PATTERNS:
        if re.search(pat, lower_url):
            return False
    return True

def fetch_html_content(url: str, timeout: int = 10) -> Optional[str]:
    """Tải mã HTML của bài viết an toàn với timeout và User-Agent."""
    try:
        req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            html = response.read().decode('utf-8', errors='ignore')
            return html
    except Exception as e:
        print(f"⚠️ Không thể tải HTML từ {url}: {e}")
        return None

def extract_candidates_from_html(html: str, source_url: str, source_name: str = "Web") -> List[Dict]:
    """
    Trích xuất toàn bộ ứng viên hình ảnh từ HTML của bài báo:
    - og:image / twitter:image
    - Featured / Hero images
    - Thẻ <figure> kèm <figcaption>
    - Thẻ <img> trong <article> hoặc body kèm alt/title/caption
    """
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    candidates = []
    seen_urls = set()

    def add_candidate(img_url: str, c_type: str, alt: str = "", caption: str = "", pos: int = 0):
        # Chuẩn hóa URL tương đối thành tuyệt đối nếu cần
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        elif img_url.startswith("/"):
            parsed_base = urllib.parse.urlparse(source_url)
            img_url = f"{parsed_base.scheme}://{parsed_base.netloc}{img_url}"

        if not is_valid_image_url(img_url) or img_url in seen_urls:
            return

        seen_urls.add(img_url)
        c_id = hashlib.md5(f"{source_url}_{img_url}".encode('utf-8')).hexdigest()[:12]
        
        extracted_text = f"{alt} {caption}".strip()
        candidates.append({
            "id": f"cand_{c_id}",
            "source_article_url": source_url,
            "source_name": source_name,
            "asset_url": img_url,
            "type": c_type,
            "alt": alt.strip(),
            "caption": caption.strip(),
            "position_in_article": pos,
            "extracted_text": extracted_text,
            "width": 1200,
            "height": 675,
            "aspect_ratio": "16:9"
        })

    # 1. Meta OpenGraph & Twitter Image
    og_tag = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "og:image"})
    if og_tag and og_tag.get("content"):
        add_candidate(og_tag["content"], c_type="og_image", caption="Ảnh đại diện bài báo", pos=0)

    twitter_tag = soup.find("meta", attrs={"name": "twitter:image"}) or soup.find("meta", property="twitter:image")
    if twitter_tag and twitter_tag.get("content"):
        add_candidate(twitter_tag["content"], c_type="twitter_image", caption="Ảnh đại diện bài báo", pos=0)

    # 2. Tìm khối bài viết chính (<article>, .fck_detail, .detail-content, .article-body, ...)
    content_container = (
        soup.find("article") or
        soup.find("div", class_=re.compile(r"detail|content|article-body|fck_detail", re.I)) or
        soup.find("body") or
        soup
    )

    # 3. Trích xuất các thẻ <figure> (thường chứa ảnh báo chí chuẩn kèm chú thích chính xác)
    figures = content_container.find_all("figure")
    pos_counter = 1
    for fig in figures:
        img = fig.find("img")
        if not img:
            continue
        img_src = img.get("src") or img.get("data-src") or img.get("data-original")
        if not img_src:
            continue

        alt_text = img.get("alt") or img.get("title") or ""
        caption_tag = fig.find("figcaption") or fig.find(class_=re.compile(r"caption|desc|text", re.I))
        caption_text = caption_tag.get_text(separator=" ", strip=True) if caption_tag else ""

        add_candidate(img_src, c_type="article_image", alt=alt_text, caption=caption_text, pos=pos_counter)
        pos_counter += 1

    # 4. Trích xuất các thẻ <img> độc lập khác trong nội dung bài viết
    all_imgs = content_container.find_all("img")
    for img in all_imgs:
        img_src = img.get("src") or img.get("data-src") or img.get("data-original") or img.get("data-src-retina")
        if not img_src or img_src in seen_urls:
            continue

        alt_text = img.get("alt") or img.get("title") or ""
        
        # Thử tìm chú thích ở thẻ p/div liền kề hoặc cha
        parent_text = ""
        parent_p = img.find_parent("p") or img.find_next_sibling("p")
        if parent_p:
            parent_text = parent_p.get_text(separator=" ", strip=True)

        add_candidate(img_src, c_type="article_image", alt=alt_text, caption=parent_text, pos=pos_counter)
        pos_counter += 1

    return candidates

def extract_article_assets(source_url: str, source_name: str = "Web", html_override: Optional[str] = None) -> List[Dict]:
    """Hàm chính: Thu thập toàn bộ ứng viên hình ảnh từ URL bài viết hoặc chuỗi HTML có sẵn."""
    if html_override:
        html = html_override
    else:
        html = fetch_html_content(source_url)
        
    if not html:
        return []
        
    return extract_candidates_from_html(html, source_url, source_name)
