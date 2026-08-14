import os
import sys
import json
import re
import urllib.request
import urllib.parse
from datetime import datetime
from bs4 import BeautifulSoup
from typing import Optional, Dict, List, Any

# Đảm bảo UTF-8
sys.stdout.reconfigure(encoding='utf-8')

ASSETS_IMAGE_DIR = os.path.join("assets", "images")
CACHE_IMAGE_DIR = os.path.join("data", "image_cache")
ASSET_INDEX_FILE = os.path.join("data", "asset_index.json")

def init_asset_store():
    """Khởi tạo cấu trúc thư mục lưu trữ và file index tài nguyên hình ảnh."""
    os.makedirs(ASSETS_IMAGE_DIR, exist_ok=True)
    os.makedirs(CACHE_IMAGE_DIR, exist_ok=True)
    if not os.path.exists(ASSET_INDEX_FILE):
        with open(ASSET_INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump({"assets": []}, f, ensure_ascii=False, indent=2)

def load_asset_index() -> dict:
    init_asset_store()
    try:
        with open(ASSET_INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"assets": []}

def save_asset_index(index_data: dict):
    with open(ASSET_INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False, indent=2)

def register_asset(
    file_path: str,
    tags: List[str],
    source_url: str = "",
    source_name: str = "Local",
    license_type: str = "editorial_use"
) -> dict:
    """Đăng ký một asset hình ảnh vào asset_index.json."""
    index = load_asset_index()
    try:
        rel_path = os.path.relpath(file_path, os.getcwd()).replace("\\", "/")
    except ValueError:
        rel_path = os.path.abspath(file_path).replace("\\", "/")
    
    # Kiểm tra xem đã tồn tại chưa
    for item in index["assets"]:
        if item["file"] == rel_path or (source_url and item.get("source_url") == source_url):
            return item

    asset_id = f"img_{len(index['assets']) + 1:04d}"
    record = {
        "id": asset_id,
        "file": rel_path,
        "tags": [t.lower() for t in tags],
        "source_url": source_url,
        "source_name": source_name,
        "license": license_type,
        "registered_at": datetime.now().isoformat()
    }
    index["assets"].append(record)
    save_asset_index(index)
    return record

def extract_og_image_from_url(url: str, timeout: int = 6) -> Optional[str]:
    """Cào đường dẫn og:image hoặc ảnh đại diện chính từ bài báo RSS."""
    if not url or not url.startswith("http"):
        return None
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=timeout) as response:
            html = response.read().decode('utf-8', errors='ignore')
            soup = BeautifulSoup(html, "html.parser")

            # 1. Ưu tiên thẻ meta og:image
            og_img = soup.find("meta", property="og:image")
            if og_img and og_img.get("content"):
                img_url = og_img["content"].strip()
                if img_url.startswith("http"):
                    return img_url

            # 2. Tìm ảnh trong thẻ twitter:image
            tw_img = soup.find("meta", attrs={"name": "twitter:image"})
            if tw_img and tw_img.get("content"):
                img_url = tw_img["content"].strip()
                if img_url.startswith("http"):
                    return img_url

            # 3. Tìm ảnh đầu tiên trong article body
            first_img = soup.find("img")
            if first_img and first_img.get("src"):
                src = first_img["src"].strip()
                if src.startswith("http"):
                    return src
    except Exception as e:
        print(f"⚠️ Không thể cào ảnh từ {url}: {e}")

    return None

def download_and_cache_image(
    image_url: str,
    prefix_id: str = "art",
    tags: Optional[List[str]] = None,
    source_name: str = "Web"
) -> Optional[str]:
    """Tải hình ảnh từ URL về data/image_cache và lập chỉ mục trong asset_index.json."""
    if not image_url or not image_url.startswith("http"):
        return None

    init_asset_store()
    index = load_asset_index()

    # Kiểm tra xem ảnh này đã được cache chưa
    for item in index["assets"]:
        if item.get("source_url") == image_url and os.path.exists(item["file"]):
            return item["file"]

    try:
        # Làm sạch tên file
        ext = ".jpg"
        if ".png" in image_url.lower():
            ext = ".png"
        elif ".webp" in image_url.lower():
            ext = ".webp"

        safe_id = re.sub(r'[^a-zA-Z0-9_-]', '', prefix_id)[:20]
        filename = f"{safe_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        out_path = os.path.join(CACHE_IMAGE_DIR, filename)

        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            data = response.read()
            # Kiểm tra dung lượng hợp lệ (> 5KB)
            if len(data) < 5120:
                print("⚠️ Ảnh quá nhỏ hoặc rác (<5KB), bỏ qua.")
                return None

            with open(out_path, "wb") as f:
                f.write(data)

        # Đăng ký vào index
        all_tags = tags or []
        record = register_asset(
            file_path=out_path,
            tags=all_tags,
            source_url=image_url,
            source_name=source_name,
            license_type="editorial_news"
        )
        print(f"📥 Đã tải và cache hình ảnh: {out_path}")
        return record["file"]

    except Exception as e:
        print(f"⚠️ Lỗi khi tải ảnh từ {image_url}: {e}")
        return None

def normalize_text_key(s: str) -> str:
    """Loại bỏ dấu tiếng Việt và ký tự đặc biệt để so khớp gần đúng."""
    import unicodedata
    s = unicodedata.normalize('NFD', s.lower())
    s = re.sub(r'[\u0300-\u036f]', '', s)
    s = re.sub(r'[^a-z0-9\s_]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def find_matching_asset(query: str, candidate: Optional[dict] = None) -> Optional[str]:
    """
    Tìm kiếm hình ảnh phù hợp nhất theo 3 tầng ưu tiên:
    1. Trùng tag/query trong asset_index.json (hỗ trợ cả tiếng Việt có dấu/không dấu và ghép từ)
    2. Ảnh đã cache của bài báo hiện tại (nếu query liên quan đến bài báo)
    3. Trả về None nếu không tìm thấy (KHÔNG ép chèn ảnh bừa bãi)
    """
    if not query:
        return None

    clean_query = normalize_text_key(query)
    query_tokens = set(clean_query.split())
    index = load_asset_index()

    # Tầng 1: Tìm trong asset_index đã có
    best_match = None
    max_score = 0

    for item in index["assets"]:
        item_path = item["file"]
        if not os.path.exists(item_path):
            continue

        item_tags = [normalize_text_key(t) for t in item.get("tags", [])]
        score = 0

        for t in item_tags:
            # 1. Khớp từ trực tiếp
            t_tokens = set(t.split())
            overlap = len(query_tokens.intersection(t_tokens))
            if overlap > 0:
                score += overlap * 2
            # 2. Khớp chuỗi con (ví dụ 'bachkhoa' nằm trong query 'bach khoa' sau khi ghép)
            t_compact = t.replace("_", "").replace(" ", "")
            q_compact = clean_query.replace("_", "").replace(" ", "")
            if t_compact and (t_compact in q_compact or q_compact in t_compact):
                score += 3

        if score > max_score:
            max_score = score
            best_match = item_path

    if max_score >= 2 and best_match:
        return best_match

    # Tầng 2: Nếu có candidate bài báo, thử cào và lấy ảnh gốc của bài báo
    if candidate and candidate.get("url"):
        cand_id = candidate.get("id", "cand")
        img_url = extract_og_image_from_url(candidate["url"])
        if img_url:
            tags = list(query_tokens) + [candidate.get("source", "news").lower()]
            cached_file = download_and_cache_image(
                image_url=img_url,
                prefix_id=cand_id,
                tags=tags,
                source_name=candidate.get("source", "Web")
            )
            if cached_file and os.path.exists(cached_file):
                return cached_file

    return None

def resolve_storyboard_assets(storyboard, candidate: Optional[dict] = None):
    """
    Duyệt toàn bộ Visual Storyboard và gán asset_path thực tế cho các phần tử type='image'.
    Nếu không tìm thấy asset phù hợp, đặt asset_path = None để giữ nguyên layout sạch.
    """
    resolved_count = 0
    for scene in storyboard.scenes:
        for vis in scene.visuals:
            if vis.type in ("image", "screenshot", "logo", "illustration"):
                asset_path = find_matching_asset(vis.asset_query, candidate)
                if asset_path and os.path.exists(asset_path):
                    vis.asset_path = asset_path
                    resolved_count += 1
                else:
                    vis.asset_path = None

    print(f"🖼️ [Asset Manager] Đã ánh xạ thành công {resolved_count} hình ảnh minh họa cho kịch bản.")
