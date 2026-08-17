import os
import sys
import json
import re
import hashlib
import urllib.request
import urllib.parse
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple

from asset_extractor import extract_article_assets
from screenshot_engine import capture_article_snippet

# Đảm bảo UTF-8
sys.stdout.reconfigure(encoding='utf-8')

ASSETS_IMAGE_DIR = os.path.join("assets", "images").replace("\\", "/")
CACHE_IMAGE_DIR = os.path.join("data", "image_cache").replace("\\", "/")
ASSET_INDEX_FILE = os.path.join("data", "asset_index.json").replace("\\", "/")
MAX_ASSET_REUSE = 2  # Cùng một ảnh tối đa xuất hiện 2 lần / video


def _normalize_asset_key(key: str) -> str:
    if not key:
        return ""
    key = str(key).strip()
    if "/" in key or "\\" in key:
        return os.path.normpath(key).replace("\\", "/")
    return key


class AssetUsageTracker:
    """Theo dõi số lần tái sử dụng ảnh — mỗi ảnh (URL hoặc file cache) tối đa MAX_ASSET_REUSE lần."""

    def __init__(self, max_reuse: int = MAX_ASSET_REUSE):
        self.max_reuse = max_reuse
        self._counts: dict[str, int] = {}
        self._alias: dict[str, str] = {}

    def _resolve(self, key: str) -> str:
        nk = _normalize_asset_key(key)
        if not nk:
            return ""
        seen = set()
        while nk in self._alias and nk not in seen:
            seen.add(nk)
            nk = self._alias[nk]
        return nk

    def usage_count(self, key: str) -> int:
        resolved = self._resolve(key)
        return self._counts.get(resolved, 0) if resolved else 0

    def can_use(self, *keys: str) -> bool:
        for key in keys:
            if not key:
                continue
            resolved = self._resolve(key)
            if resolved and self._counts.get(resolved, 0) >= self.max_reuse:
                return False
        return True

    def mark_used(self, *keys: str):
        primary = _normalize_asset_key(next((k for k in keys if k), ""))
        if not primary:
            return
        canonical = self._resolve(primary)
        for key in keys:
            if key:
                self._alias[_normalize_asset_key(key)] = canonical
        self._counts[canonical] = self._counts.get(canonical, 0) + 1

    def __contains__(self, key: str) -> bool:
        """True = đã dùng đủ số lần cho phép → bỏ qua khi chọn ảnh."""
        return not self.can_use(key)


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

def normalize_text_key(s: str) -> str:
    """Loại bỏ dấu tiếng Việt và ký tự đặc biệt để so khớp gần đúng."""
    if not s:
        return ""
    import unicodedata
    s = unicodedata.normalize('NFD', s.lower())
    s = re.sub(r'[\u0300-\u036f]', '', s)
    s = re.sub(r'[^a-z0-9\s_]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def download_and_cache_image(
    image_url: str,
    prefix_id: str = "art",
    tags: Optional[List[str]] = None,
    source_name: str = "Web",
    source_article_url: str = "",
    caption: str = "",
    evidence_value: float = 0.85
) -> Optional[str]:
    """
    Tải hình ảnh từ URL về data/image_cache phục vụ render video hiện tại.
    LƯU Ý: KHÔNG ghi vào asset_index.json chung để tránh cross-contamination sang bài khác.
    """
    if not image_url or not image_url.startswith("http"):
        return None
    path_only = image_url.lower().split("?", 1)[0]
    if path_only.endswith(".svg"):
        return None

    init_asset_store()

    url_hash = hashlib.md5(image_url.encode('utf-8')).hexdigest()[:12]
    ext = ".jpg"
    if ".png" in image_url.lower():
        ext = ".png"
    elif ".webp" in image_url.lower():
        ext = ".webp"

    safe_prefix = re.sub(r'[^a-zA-Z0-9_-]', '', prefix_id)[:15]
    filename = f"{safe_prefix}_{url_hash}{ext}"
    out_path = os.path.join(CACHE_IMAGE_DIR, filename).replace("\\", "/")

    if os.path.exists(out_path) and os.path.getsize(out_path) > 4000:
        return out_path

    try:
        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
                "Referer": "https://www.google.com/"
            }
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            content_type = response.headers.get("Content-Type", "")
            data = response.read()
            if "text/html" in content_type or data[:15].lower().startswith(b"<!doctype") or b"<html" in data[:100].lower():
                print(f"🔄 URL là trang bài viết HTML, tự động bóc tách ảnh đại diện: {image_url}")
                try:
                    html_str = data.decode('utf-8', errors='ignore')
                    candidates = extract_article_assets(image_url, html_override=html_str)
                    if candidates:
                        real_img_url = candidates[0].get("asset_url")
                        if real_img_url and real_img_url != image_url:
                            return download_and_cache_image(
                                real_img_url,
                                prefix_id=prefix_id,
                                tags=tags,
                                source_name=source_name,
                                source_article_url=image_url,
                                caption=candidates[0].get("caption", caption),
                                evidence_value=evidence_value
                            )
                except Exception as ex:
                    print(f"⚠️ Không thể bóc tách ảnh từ HTML {image_url}: {ex}")
                return None

            with open(out_path, "wb") as f:
                f.write(data)

        # Validate PIL: đảm bảo file thực sự là ảnh hợp lệ
        try:
            from PIL import Image
            with Image.open(out_path) as img:
                img.verify()
        except Exception as pil_err:
            print(f"⚠️ File tải về không phải ảnh hợp lệ ({image_url}): {pil_err}")
            if os.path.exists(out_path):
                os.remove(out_path)
            return None

        return out_path

    except Exception as e:
        print(f"⚠️ Lỗi khi tải ảnh từ {image_url}: {e}")
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
        return None


VIETNAMESE_STOPWORDS = {
    "và", "của", "là", "có", "được", "này", "trong", "các", "những", "đã", "cho",
    "với", "vào", "ở", "từ", "ra", "đến", "khi", "lại", "để", "thì", "mà", "như", "một", "về",
    "hình", "họa", "tư", "liệu", "nguồn", "chụp", "theo", "tại", "do", "bản", "tin", "báo"
}

GENERIC_EDUCATION_TERMS = {
    "giao duc", "hoc sinh", "sinh vien", "ky thi", "tot nghiep", "thpt",
    "truong hoc", "nha truong", "thay co", "giao vien", "hoc phi", "dap an",
    "bo giao duc", "de thi", "phu huynh", "lop hoc", "truong", "thi sinh",
    "phong thi", "bai thi", "mon thi", "tin tuc", "thoi su", "ban tin",
    "cac thi sinh", "thi sinh phong thi"
}

WIKI_USER_AGENT = "VideoBot/1.0 (https://github.com/ndh-mi1/video-bot; education-shorts)"
WIKI_SKIP_TITLE = re.compile(
    r"(định hướng|disambiguation|danh sách|list of|\bstub\b|portal:)",
    re.I,
)
WIKI_BAD_FILE = re.compile(
    r"(icon|commons-logo|wikipedia-logo|edit-clear|ambox|question_book|"
    r"crystal_clear|wikimedia-button|fileicon|sound-icon|video-icon|"
    r"padlock|red_pog|location_dot|wiki\.png|poweredby)",
    re.I,
)
SEARCHABLE_ENTITY_PATTERNS = [
    r"olympic\s+[\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,5}",
    r"(?:trường\s+)?(?:thpt\s+)?chuyên\s+[\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,4}",
    r"đại\s*học\s+[\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,5}",
    r"bộ\s+giáo\s+dục(?:\s+và\s+đào\s+tạo)?",
    r"visa\s+[\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,2}",
]


def is_generic_entity(entity: str) -> bool:
    """Kiểm tra xem thực thể có phải là từ khóa chung chung hay không."""
    norm = normalize_text_key(entity)
    if not norm or len(norm.split()) < 2:
        return True
    return norm in GENERIC_EDUCATION_TERMS


def title_relevance(query: str, title: str) -> float:
    """Tỷ lệ token truy vấn xuất hiện trong tiêu đề trang/ảnh Wikipedia."""
    q_tokens = {t for t in normalize_text_key(query).split() if len(t) > 1}
    t_tokens = {t for t in normalize_text_key(title).split() if len(t) > 1}
    if not q_tokens or not t_tokens:
        return 0.0
    return len(q_tokens & t_tokens) / len(q_tokens)


def extract_searchable_entity_from_text(text: str) -> Optional[str]:
    """Lấy tên riêng có thể tra cứu (Olympic, chuyên, đại học...) từ tiêu đề/câu."""
    if not text:
        return None
    for pattern in SEARCHABLE_ENTITY_PATTERNS:
        match = re.search(pattern, text, flags=re.I)
        if not match:
            continue
        entity = re.sub(r"\s+", " ", match.group(0)).strip(" ,.-")
        if entity and not is_generic_entity(entity):
            return entity
    return None


def expand_image_search_queries(entity_name: str) -> List[str]:
    """Sinh vài biến thể tên để Wikipedia/Commons dễ khớp hơn."""
    name = (entity_name or "").strip()
    if not name:
        return []
    queries = [name]
    low = name.lower()
    if low.startswith("chuyên ") and "thpt" not in low:
        queries.insert(0, f"Trường THPT {name}")
    elif "đại học" in low and not low.startswith("trường"):
        queries.insert(0, f"Trường {name}")
    seen: set = set()
    ordered: List[str] = []
    for query in queries:
        key = normalize_text_key(query)
        if key and key not in seen:
            seen.add(key)
            ordered.append(query)
    return ordered


def is_usable_wiki_image_url(image_url: str, width: Optional[int] = None) -> bool:
    """Bỏ SVG, icon wiki, thumbnail quá nhỏ — FFmpeg/PIL khó dùng cho video."""
    if not image_url or not image_url.startswith("http"):
        return False
    path_only = image_url.lower().split("?", 1)[0]
    if path_only.endswith(".svg") or "/svg/" in path_only:
        return False
    if WIKI_BAD_FILE.search(image_url):
        return False
    if width is not None and width < 280:
        return False
    return True


def wiki_api_json(url: str, timeout: int = 8) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": WIKI_USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def wiki_opensearch(base: str, query: str, limit: int = 8) -> List[str]:
    url = (
        f"{base}/w/api.php?action=opensearch&search={urllib.parse.quote(query)}"
        f"&limit={limit}&namespace=0&format=json"
    )
    data = wiki_api_json(url)
    if isinstance(data, list) and len(data) > 1:
        return [title for title in data[1] if title]
    return []


def wiki_page_thumbnail(base: str, title: str) -> Optional[Tuple[str, int]]:
    url = (
        f"{base}/w/api.php?action=query&titles={urllib.parse.quote(title)}"
        "&prop=pageimages|pageprops&piprop=thumbnail&pithumbsize=1000&format=json"
    )
    data = wiki_api_json(url)
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        if "disambiguation" in (page.get("pageprops") or {}):
            return None
        thumb = page.get("thumbnail") or {}
        source = thumb.get("source")
        width = int(thumb.get("width") or 0)
        if source and is_usable_wiki_image_url(source, width):
            return source, width
    return None


def get_primary_search_entity(candidate: Optional[dict] = None, scene_text: str = "", entities: Optional[List[str]] = None) -> str:
    """Trích xuất thực thể hoặc chủ đề trọng tâm nhất của bài báo để tìm kiếm ảnh minh họa."""
    if entities:
        for ent in entities:
            if not is_generic_entity(ent):
                return ent

    haystacks = []
    if candidate and candidate.get("title"):
        haystacks.append(candidate["title"])
    if scene_text:
        haystacks.append(scene_text)
    if candidate and candidate.get("summary"):
        haystacks.append(candidate["summary"][:400])

    for text in haystacks:
        found = extract_searchable_entity_from_text(text)
        if found:
            return found

    if candidate and candidate.get("title"):
        title = candidate["title"]
        clean_title = re.sub(
            r"^(đáp án|đề thi|kết quả|hướng dẫn|thông báo|bí quyết|lịch thi|tra cứu)\s*",
            "",
            title,
            flags=re.I,
        )
        tokens = [
            word for word in clean_title.split()
            if normalize_text_key(word) not in VIETNAMESE_STOPWORDS
            and len(word) > 2
            and normalize_text_key(word) not in GENERIC_EDUCATION_TERMS
        ]
        if tokens:
            phrase = " ".join(tokens[:5])
            if not is_generic_entity(phrase):
                return phrase

    return ""

def score_candidate_relevance(
    cand: Dict,
    scene_text: str,
    entities: List[str],
    visual_intent: str,
    asset_query: str,
    source_article_url: str = ''
) -> Tuple[float, Dict]:
    """
    Chấm điểm mức độ phù hợp đa tiêu chí (Multi-Signal Semantic Scoring):
    - Strict Scope: Nếu ứng viên không thuộc bài báo đang xử lý -> 0 điểm.
    - Semantic & Keyword Overlap (30%)
    - Entity Match (30%)
    - Caption Relevance (15%)
    - Visual Intent Fit (15%)
    - Position Relevance (5%)
    - Quality (5%)
    """
    cand_article_url = cand.get("source_article_url", "")
    if source_article_url and cand_article_url and cand_article_url != source_article_url:
        return 0.0, {"reason": "cross_article_rejection", "total_score": 0.0}

    clean_scene = normalize_text_key(f"{scene_text} {asset_query}")
    scene_tokens = {t for t in clean_scene.split() if t not in VIETNAMESE_STOPWORDS and len(t) > 1}

    raw_cand_text = f"{cand.get('alt', '')} {cand.get('caption', '')} {cand.get('extracted_text', '')}"
    cleaned_cand_text = re.sub(r'h[iì]nh\s*ảnh|minh\s*h[oọ]a|tư\s*liệu', ' ', raw_cand_text, flags=re.I)
    cand_norm = normalize_text_key(cleaned_cand_text)
    cand_tokens = {t for t in cand_norm.split() if t not in VIETNAMESE_STOPWORDS and len(t) > 1}

    overlap_tokens = scene_tokens.intersection(cand_tokens)
    overlap_count = len(overlap_tokens)
    
    if overlap_count >= 2:
        s_semantic = min(1.0, overlap_count / max(2, len(scene_tokens) * 0.35))
    elif overlap_count == 1 and len(scene_tokens) <= 3:
        s_semantic = 0.35
    else:
        s_semantic = 0.0

    s_entity = 0.0
    matched_entities = []
    for ent in entities:
        ent_norm = normalize_text_key(ent)
        if ent_norm and (ent_norm in cand_norm or set(ent_norm.split()).issubset(cand_tokens)):
            matched_entities.append(ent)
    if entities:
        s_entity = len(matched_entities) / len(entities)
    else:
        s_entity = s_semantic

    cand_caption = cand.get('caption', '')
    if not cand_caption:
        s_caption = 0.0
    else:
        clean_caption = re.sub(r'h[iì]nh\s*ảnh|minh\s*h[oọ]a|tư\s*liệu', ' ', cand_caption, flags=re.I)
        cap_norm = normalize_text_key(clean_caption)
        cap_tokens = {t for t in cap_norm.split() if t not in VIETNAMESE_STOPWORDS and len(t) > 1}
        cap_overlap = scene_tokens.intersection(cap_tokens)
        if len(cap_overlap) >= 2:
            s_caption = min(1.0, len(cap_overlap) / max(2, len(scene_tokens) * 0.35))
        elif len(cap_overlap) == 1 and len(scene_tokens) <= 3:
            s_caption = 0.35
        else:
            s_caption = 0.0

    c_type = cand.get("type", "article_image")
    s_intent = 0.7
    if visual_intent in ("identify_entity", "show_place", "show_person") and c_type in ("article_image", "hero_image", "og_image"):
        s_intent = 1.0
    elif visual_intent in ("show_document", "show_source") and c_type in ("article_screenshot", "table_image"):
        s_intent = 1.0
    elif visual_intent == "no_visual_needed":
        s_intent = 0.0

    pos = cand.get("position_in_article", 1)
    s_position = max(0.5, 1.0 - (pos - 1) * 0.1)
    s_quality = 0.95

    base_score = (
        0.30 * s_semantic +
        0.30 * s_entity +
        0.15 * s_caption +
        0.15 * s_intent +
        0.05 * s_position +
        0.05 * s_quality
    )

    relevance_factor = max(s_semantic, s_entity)
    if relevance_factor < 0.25 and overlap_count < 2 and not matched_entities:
        total_score = 0.0
    else:
        total_score = base_score

    breakdown = {
        "total_score": round(total_score, 3),
        "semantic": round(s_semantic, 2),
        "entity_match": matched_entities,
        "caption": round(s_caption, 2),
        "intent_fit": round(s_intent, 2),
        "position": round(s_position, 2),
        "quality": round(s_quality, 2)
    }
    return total_score, breakdown

def find_matching_local_asset(query: str, entities: Optional[List[str]] = None, used_assets: Optional[set] = None) -> Optional[str]:
    """
    Tìm kiếm CHỈ trong kho local assets chuẩn (`assets/images/`) được đăng ký trong asset_index.json.
    Quy tắc nghiêm ngặt: Phải khớp chính xác tên thực thể (Named Entity Match).
    """
    if not query and not entities:
        return None

    index = load_asset_index()
    if not index.get("assets"):
        return None

    search_targets = []
    if entities:
        search_targets.extend([normalize_text_key(e) for e in entities if not is_generic_entity(e)])
    if query:
        norm_q = normalize_text_key(query)
        if not is_generic_entity(norm_q):
            search_targets.append(norm_q)

    if not search_targets:
        return None

    for item in index["assets"]:
        item_path = item.get("file", "")
        if not os.path.exists(item_path):
            continue
        if used_assets and item_path in used_assets:
            continue

        item_tags = [normalize_text_key(t) for t in item.get("tags", [])]
        item_entity = normalize_text_key(item.get("entity_name", ""))

        for target in search_targets:
            if item_entity and (item_entity in target or target in item_entity):
                return item_path

            for tag in item_tags:
                tag_tokens = set(tag.split())
                if len(tag_tokens) >= 2 and tag_tokens.issubset(set(target.split())):
                    return item_path

    return None

def query_web_image(entity_name: str, prefix_id: str = "web", used_assets: Optional[set] = None) -> Tuple[Optional[str], Optional[str]]:
    """
    Tìm ảnh thực thể trên Wikipedia (vi → en) rồi Wikimedia Commons.
    Chấm điểm tiêu đề trang so với truy vấn, bỏ trang định hướng / icon / SVG.
    """
    if not entity_name or is_generic_entity(entity_name):
        return None, None

    search_queries = expand_image_search_queries(entity_name)
    wiki_bases = ("https://vi.wikipedia.org", "https://en.wikipedia.org")
    scored: List[Tuple[float, str, str]] = []

    for query in search_queries:
        for base in wiki_bases:
            try:
                titles = wiki_opensearch(base, query, limit=8)
            except Exception as err:
                print(f"⚠️ Lỗi opensearch Wikipedia ({base}) '{query}': {err}")
                continue
            for title in titles:
                if WIKI_SKIP_TITLE.search(title):
                    continue
                score = title_relevance(query, title)
                if score < 0.34:
                    continue
                try:
                    thumb = wiki_page_thumbnail(base, title)
                except Exception as err:
                    print(f"⚠️ Lỗi thumbnail '{title}': {err}")
                    continue
                if not thumb:
                    continue
                img_url, _width = thumb
                if used_assets and img_url in used_assets:
                    continue
                scored.append((score, img_url, f"Wikipedia:{title}"))

        try:
            commons_url = (
                "https://commons.wikimedia.org/w/api.php?action=query"
                f"&generator=search&gsrsearch={urllib.parse.quote(query)}"
                "&gsrnamespace=6&gsrlimit=8&prop=imageinfo"
                "&iiprop=url|size|mime&iiurlwidth=1000&format=json"
            )
            data_c = wiki_api_json(commons_url)
            pages = (data_c.get("query") or {}).get("pages") or {}
            for page in pages.values():
                file_title = (page.get("title") or "").replace("File:", "")
                if WIKI_SKIP_TITLE.search(file_title) or WIKI_BAD_FILE.search(file_title):
                    continue
                infos = page.get("imageinfo") or []
                if not infos:
                    continue
                info = infos[0]
                mime = (info.get("mime") or "").lower()
                if mime.startswith("image/svg"):
                    continue
                img_url = info.get("thumburl") or info.get("url")
                width = int(info.get("thumbwidth") or info.get("width") or 0)
                if not img_url or not is_usable_wiki_image_url(img_url, width):
                    continue
                if used_assets and img_url in used_assets:
                    continue
                score = max(title_relevance(query, file_title), 0.25)
                scored.append((score, img_url, f"Commons:{file_title}"))
        except Exception as err:
            print(f"⚠️ Lỗi Wikimedia Commons '{query}': {err}")

    scored.sort(key=lambda item: item[0], reverse=True)
    seen_urls: set = set()
    for _score, img_url, source_label in scored:
        if img_url in seen_urls:
            continue
        seen_urls.add(img_url)
        local_path = download_and_cache_image(
            image_url=img_url,
            prefix_id=f"web_{prefix_id}",
            source_name=source_label.split(":", 1)[0],
        )
        if local_path and os.path.exists(local_path):
            return local_path, img_url

    return None, None

def select_best_visual_for_scene(
    scene_text: str,
    entities: List[str],
    visual_intent: str,
    asset_query: str,
    article_candidates: List[Dict],
    article_meta: Optional[Dict] = None,
    used_assets: Optional[Any] = None
) -> Tuple[Optional[str], str, float, Optional[Dict]]:
    """
    Lựa chọn visual tối ưu nhất cho một scene theo thứ tự ưu tiên:
    1. Ảnh bài báo (score >= 0.65).
    2. Targeted Screenshot Snippet từ bài báo (nếu cần dẫn chứng số liệu/văn bản).
    3. Ảnh kho Curated Local (nếu khớp thực thể).
    4. Ảnh Wikipedia / Web (nếu có Named Entity).
    5. Clean Fallback: None.
    """
    src_url = article_meta.get("url") or article_meta.get("source_url") or "" if article_meta else ""

    # Tầng 1: Đánh giá danh sách ảnh trong bài báo hiện tại
    best_cand = None
    max_score = 0.0
    best_breakdown = {}

    for cand in article_candidates:
        asset_url = cand.get("asset_url", "")
        if used_assets and asset_url in used_assets:
            continue
        score, breakdown = score_candidate_relevance(
            cand=cand,
            scene_text=scene_text,
            entities=entities,
            visual_intent=visual_intent,
            asset_query=asset_query,
            source_article_url=src_url
        )
        if score > max_score:
            max_score = score
            best_cand = cand
            best_breakdown = breakdown

    if best_cand and max_score >= 0.65:
        local_img = download_and_cache_image(
            image_url=best_cand["asset_url"],
            prefix_id=best_cand["id"],
            source_name=best_cand.get("source_name", "Báo chí"),
            source_article_url=src_url,
            caption=best_cand.get("caption", ""),
            evidence_value=max_score
        )
        if local_img and os.path.exists(local_img):
            provenance = {
                "source_type": "article_image",
                "source_name": best_cand.get("source_name", "Báo chí"),
                "source_url": src_url,
                "original_asset_url": best_cand.get("asset_url", ""),
                "caption": best_cand.get("caption") or best_cand.get("alt") or "",
                "score": max_score,
                "intent": visual_intent
            }
            return local_img, "article_image", max_score, provenance

    # Tầng 2: Targeted Screenshot Snippet từ bài báo hiện tại
    if visual_intent in ("show_source", "show_document", "show_number", "emphasize_claim", "evidence") and article_meta and src_url:
        src_name = article_meta.get("source") or article_meta.get("source_name") or "Tin tức"
        headline = article_meta.get("title") or article_meta.get("source_title") or "Bản tin thời sự"
        
        snippet_file = capture_article_snippet(
            source_url=src_url,
            source_name=src_name,
            headline=headline,
            quote_text=scene_text
        )
        if snippet_file and os.path.exists(snippet_file):
            norm_snip_file = snippet_file.replace("\\", "/")
            if used_assets and norm_snip_file in used_assets:
                pass
            else:
                provenance = {
                    "source_type": "article_screenshot",
                    "source_name": src_name,
                    "source_url": src_url,
                    "original_asset_url": norm_snip_file,
                    "caption": f"Trích dẫn bài báo: {headline}",
                    "score": 0.88,
                    "intent": visual_intent
                }
                return snippet_file, "article_screenshot", 0.88, provenance

    # Tầng 3: Tìm trong kho Local Curated Assets
    local_match = find_matching_local_asset(query=asset_query or scene_text, entities=entities, used_assets=used_assets)
    if local_match and (not used_assets or local_match not in used_assets):
        norm_local = local_match.replace("\\", "/")
        provenance = {
            "source_type": "curated_local",
            "source_name": "Kho lưu trữ nội bộ",
            "source_url": "",
            "original_asset_url": norm_local,
            "caption": f"Ảnh tư liệu thực thể: {asset_query}",
            "score": 0.80,
            "intent": visual_intent
        }
        return local_match, "curated_local", 0.80, provenance

    # Tầng 4: Tìm ảnh ngoài (Wikipedia) nếu thực thể cụ thể và không phải từ khóa chung chung
    search_term = get_primary_search_entity(article_meta, scene_text, entities)
    if search_term and not is_generic_entity(search_term):
        web_img, web_url = query_web_image(search_term, used_assets=used_assets)
        if web_img:
            norm_web = web_img.replace("\\", "/")
            provenance = {
                "source_type": "web_image",
                "source_url": web_url,
                "original_asset_url": norm_web,
                "score": 0.70,
                "caption": f"Ảnh bách khoa toàn thư: {search_term}",
                "intent": visual_intent
            }
            return web_img, "web_image", 0.70, provenance

    # Tầng 5: Clean Fallback
    return None, "no_visual_needed", 0.0, None

def get_ranked_candidates_for_scene(
    scene_text: str = "",
    entities: Optional[List[str]] = None,
    visual_intent: str = "identify_entity",
    asset_query: str = "",
    article_candidates: Optional[List[dict]] = None,
    article_meta: Optional[dict] = None,
    limit: int = 5
) -> list[dict]:
    """
    Trả về danh sách các ứng viên hình ảnh (Top candidates) được xếp hạng theo điểm số
    để hiển thị trên Web Studio Scene Editor cho người dùng tự do lựa chọn 1 chạm.
    """
    ranked = []
    entities = entities or []
    src_url = ""
    src_name = "Báo chí"
    headline = "Bản tin thời sự"
    if article_meta:
        src_url = article_meta.get("url") or article_meta.get("source_url") or ""
        src_name = article_meta.get("source") or article_meta.get("source_name") or "Báo chí"
        headline = article_meta.get("title") or article_meta.get("source_title") or "Bản tin thời sự"

    # 1. Ứng viên từ Article Candidates
    if article_candidates:
        for cand in article_candidates:
            score, _ = score_candidate_relevance(
                cand=cand,
                scene_text=scene_text,
                entities=entities,
                visual_intent=visual_intent,
                asset_query=asset_query or scene_text,
                source_article_url=src_url
            )
            local_path = download_and_cache_image(
                image_url=cand["asset_url"],
                prefix_id=cand["id"],
                source_name=cand.get("source_name", src_name),
                source_article_url=src_url,
                caption=cand.get("caption", ""),
                evidence_value=cand.get("evidence_value", 0.7)
            )
            if local_path and os.path.exists(local_path):
                norm_p = local_path.replace("\\", "/")
                ranked.append({
                    "id": cand["id"],
                    "asset_url": cand["asset_url"],
                    "asset_path": norm_p,
                    "score": round(score, 2),
                    "source_type": "article_image",
                    "source_name": cand.get("source_name", src_name),
                    "caption": cand.get("caption") or cand.get("alt") or headline,
                    "title": f"Ảnh bài báo ({int(score*100)}%)"
                })

    # 2. Ứng viên Targeted Screenshot
    if src_url:
        snippet_file = capture_article_snippet(
            source_url=src_url,
            source_name=src_name,
            headline=headline,
            quote_text=scene_text
        )
        if snippet_file and os.path.exists(snippet_file):
            norm_snip = snippet_file.replace("\\", "/")
            ranked.append({
                "id": f"snippet_{src_url[:10]}",
                "asset_url": norm_snip,
                "asset_path": norm_snip,
                "score": 0.88,
                "source_type": "article_screenshot",
                "source_name": src_name,
                "caption": f"Trích dẫn bài báo: {headline}",
                "title": "Chụp trích dẫn (88%)"
            })

    # 3. Ứng viên Local Curated
    local_match = find_matching_local_asset(query=asset_query or scene_text, entities=entities)
    if local_match and os.path.exists(local_match):
        norm_loc = local_match.replace("\\", "/")
        ranked.append({
            "id": f"local_{os.path.basename(local_match)}",
            "asset_url": norm_loc,
            "asset_path": norm_loc,
            "score": 0.80,
            "source_type": "curated_local",
            "source_name": "Kho nội bộ",
            "caption": f"Ảnh tư liệu thực thể: {asset_query or scene_text[:30]}",
            "title": "Kho nội bộ (80%)"
        })

    # 4. Ứng viên Wikipedia / Web Image
    search_term = get_primary_search_entity(article_meta, scene_text, entities)
    if search_term and not is_generic_entity(search_term):
        web_img, web_url = query_web_image(search_term)
        if web_img and os.path.exists(web_img):
            norm_web = web_img.replace("\\", "/")
            ranked.append({
                "id": f"web_{search_term[:10]}",
                "asset_url": web_url,
                "asset_path": norm_web,
                "score": 0.70,
                "source_type": "web_image",
                "source_name": "Wikipedia",
                "caption": f"Ảnh bách khoa toàn thư: {search_term}",
                "title": f"Wikipedia ({search_term})"
            })

    # Sắp xếp và deduplicate
    seen = set()
    unique_ranked = []
    ranked.sort(key=lambda x: x["score"], reverse=True)
    for r in ranked:
        if r["asset_path"] not in seen:
            seen.add(r["asset_path"])
            unique_ranked.append(r)

    return unique_ranked[:limit]

def resolve_storyboard_assets(storyboard, candidate: Optional[dict] = None):
    """
    Duyệt toàn bộ Visual Storyboard và tự động trích xuất + chấm điểm ảnh từ bài báo nguồn.
    QUY TẮC BẮT BUỘC: Đảm bảo mỗi video luôn có ít nhất 2 ảnh:
    - 1 ảnh chụp trích dẫn bài báo (Article Screenshot Snippet Card)
    - 1 ảnh từ bài báo hoặc từ mạng (Article Photo / Web Image)
    """
    from visual_composer import VisualElement, Position

    article_candidates = []
    if candidate and candidate.get("url"):
        article_candidates = extract_article_assets(
            source_url=candidate["url"],
            source_name=candidate.get("source", "Báo chí")
        )

    used_asset_paths = AssetUsageTracker()

    # Vòng 1: Quét và gán asset cho các visual elements đã được định nghĩa
    for idx, scene in enumerate(storyboard.scenes):
        entities = getattr(scene, "entities", [])
        intent = getattr(scene, "visual_intent", "identify_entity")

        # Thu thập danh sách Top 3-5 candidates cho Scene này (phục vụ Web Studio)
        scene.candidates = get_ranked_candidates_for_scene(
            scene_text=scene.text,
            entities=entities,
            visual_intent=intent,
            asset_query=scene.text,
            article_candidates=article_candidates,
            article_meta=candidate,
            limit=5
        )

        # Nếu người dùng tắt ảnh ở scene này -> Xóa các visuals không phải stat và bỏ qua
        if not getattr(scene, "enable_image", True):
            scene.visuals = [v for v in scene.visuals if v.type == "stat"]
            continue

        # Đảm bảo Scene 2 & 3 có ít nhất 1 slot visual nếu chưa có
        if not scene.visuals and scene.purpose in ("explain", "emphasize_stat", "evidence") and scene.scene > 1:
            scene.visuals.append(VisualElement(
                id=f"scene_{scene.scene}_auto_vis",
                type="image" if scene.scene == 2 else "screenshot",
                asset_query=scene.text,
                start=round(scene.start + 0.3, 2),
                end=round(max(scene.start + 1.5, scene.end - 0.2), 2),
                position=Position(x=540, y=1000, align="center")
            ))

        for vis in scene.visuals:
            # 1. ELEMENT LOẠI STAT (SỐ LIỆU ĐẾM SỐ): TUYỆT ĐỐI KHÔNG GÁN ASSET_PATH / KHÔNG ĐỔI TYPE THÀNH ẢNH
            if vis.type == "stat":
                continue

            # 2. ELEMENT DO USER TÙY CHỈNH: GIỮ NGUYÊN 100%
            if vis.style.get("provenance", {}).get("source_type") == "user_custom":
                if vis.asset_path and os.path.exists(vis.asset_path):
                    prov = vis.style.get("provenance", {})
                    used_asset_paths.mark_used(vis.asset_path, prov.get("original_asset_url", ""))
                continue

            # 3. NẾU ELEMENT ĐÃ CÓ ẢNH HỢP LỆ TRÊN ĐĨA -> GIỮ NGUYÊN
            if vis.asset_path and os.path.exists(vis.asset_path):
                prov = vis.style.get("provenance") if vis.style.get("provenance") else {}
                used_asset_paths.mark_used(vis.asset_path, prov.get("original_asset_url", ""))
                if not vis.style.get("provenance"):
                    vis.style["provenance"] = {
                        "source_type": vis.type,
                        "source_name": "Tùy chỉnh",
                        "source_url": vis.asset_path,
                        "original_asset_url": vis.asset_path,
                        "caption": f"Ảnh Scene {scene.scene}",
                        "score": 1.0
                    }
                continue

            if vis.type in ("image", "screenshot", "logo", "illustration", "curated_local", "article_image", "article_screenshot"):
                target_intent = "show_document" if scene.scene >= 3 or scene.purpose in ("emphasize_stat", "evidence") else intent
                if scene.purpose == "hook" and vis.id.endswith("_auto"):
                    target_intent = "identify_entity"
                
                available_candidates = [c for c in article_candidates if c.get("asset_url") not in used_asset_paths]

                asset_path, v_type, score, prov = select_best_visual_for_scene(
                    scene_text=scene.text,
                    entities=entities,
                    visual_intent=target_intent,
                    asset_query=vis.asset_query or scene.text,
                    article_candidates=available_candidates,
                    article_meta=candidate,
                    used_assets=used_asset_paths
                )

                if asset_path and os.path.exists(asset_path):
                    vis.asset_path = asset_path
                    vis.type = v_type
                    vis.style["provenance"] = prov
                    used_asset_paths.mark_used(asset_path, prov.get("original_asset_url", ""))
                else:
                    if vis.type != "stat":
                        vis.asset_path = None
                        vis.type = "no_visual_needed"

    # Vòng 2 (BẢO ĐẢM NGUYÊN TẮC BẮT BUỘC >= 2 ẢNH: 1 SCREENSHOT BÁO + 1 ẢNH MINH HỌA)
    if candidate:
        has_screenshot = any(v.type == "article_screenshot" and v.asset_path for s in storyboard.scenes for v in s.visuals)
        # Ảnh thực sự = không phải stat, không phải no_visual_needed, có asset_path hợp lệ
        has_photo = any(
            v.type in ("article_image", "web_image", "curated_local", "user_custom") and v.asset_path and os.path.exists(v.asset_path)
            for s in storyboard.scenes for v in s.visuals
        ) or any(
            v.style.get("provenance", {}).get("source_type") == "user_custom" and v.asset_path and os.path.exists(v.asset_path)
            for s in storyboard.scenes for v in s.visuals
        )

        # Helper: scene chưa có ảnh thực sự (bỏ qua stat, user_custom và scene bị tắt ảnh)
        def scene_needs_real_photo(s):
            if not getattr(s, "enable_image", True):
                return False
            real_imgs = [v for v in s.visuals if v.type not in ("stat", "no_visual_needed") and v.asset_path and os.path.exists(v.asset_path)]
            has_custom = any(v.style.get("provenance", {}).get("source_type") == "user_custom" for v in s.visuals)
            return len(real_imgs) == 0 and not has_custom

        # 1. Bảo đảm có Ảnh chụp bài báo (Targeted Screenshot)
        if not has_screenshot:
            # Chọn scene chưa có ảnh thực sự và không phải user_custom
            target_scene = next((s for s in storyboard.scenes if s.scene == 3 and scene_needs_real_photo(s)), None) or \
                           next((s for s in storyboard.scenes if s.purpose in ("emphasize_stat", "evidence", "explain") and scene_needs_real_photo(s)), None)

            if not target_scene:
                s3 = next((s for s in storyboard.scenes if s.scene == 3 and getattr(s, "enable_image", True)), None)
                if s3 and not any(v.style.get("provenance", {}).get("source_type") == "user_custom" for v in s3.visuals):
                    target_scene = s3

            if target_scene:
                target_scene.enable_image = True
                src_url = candidate.get("url") or candidate.get("source_url") or ""
                src_name = candidate.get("source") or candidate.get("source_name") or "Tin tức"
                headline = candidate.get("title") or "Bản tin thời sự"
                
                snippet_file = capture_article_snippet(
                    source_url=src_url,
                    source_name=src_name,
                    headline=headline,
                    quote_text=target_scene.text
                )
                if snippet_file and os.path.exists(snippet_file) and used_asset_paths.can_use(snippet_file):
                    prov = {
                        "source_type": "article_screenshot",
                        "source_name": src_name,
                        "source_url": src_url,
                        "original_asset_url": snippet_file,
                        "caption": f"Trích dẫn bài báo: {headline}",
                        "score": 0.90,
                        "intent": "show_document"
                    }
                    slot = next((v for v in target_scene.visuals if v.type not in ("stat", "no_visual_needed") and v.style.get("provenance", {}).get("source_type") != "user_custom"), None)
                    if slot:
                        slot.type = "article_screenshot"
                        slot.asset_path = snippet_file
                        slot.style["provenance"] = prov
                    else:
                        target_scene.visuals.append(VisualElement(
                            id=f"scene_{target_scene.scene}_screenshot_guaranteed",
                            type="article_screenshot",
                            asset_path=snippet_file,
                            start=round(target_scene.start + 0.3, 2),
                            end=round(max(target_scene.start + 1.5, target_scene.end - 0.2), 2),
                            style={"provenance": prov}
                        ))
                    used_asset_paths.mark_used(snippet_file, prov.get("original_asset_url", ""))

        # 2. Bảo đảm có Ảnh minh họa từ bài báo hoặc từ mạng
        if not has_photo:
            target_scene = next((s for s in storyboard.scenes if s.scene == 2 and scene_needs_real_photo(s)), None) or \
                           next((s for s in storyboard.scenes if s.purpose in ("explain", "hook") and scene_needs_real_photo(s)), None)

            if not target_scene:
                s2 = next((s for s in storyboard.scenes if s.scene == 2), None)
                if s2 and not any(v.style.get("provenance", {}).get("source_type") == "user_custom" for v in s2.visuals):
                    target_scene = s2

            if target_scene:
                target_scene.enable_image = True
                # Ưu tiên lấy ảnh từ article_candidates nếu có
                photo_path = None
                prov_photo = None
                unused_cands = [c for c in article_candidates if c.get("asset_url") not in used_asset_paths]
                if unused_cands:
                    best_c = unused_cands[0]
                    photo_path = download_and_cache_image(
                        image_url=best_c["asset_url"],
                        prefix_id=best_c["id"],
                        source_name=best_c.get("source_name", "Báo chí"),
                        source_article_url=candidate.get("url", ""),
                        caption=best_c.get("caption", ""),
                        evidence_value=0.85
                    )
                    if photo_path:
                        prov_photo = {
                            "source_type": "article_image",
                            "source_name": best_c.get("source_name", "Báo chí"),
                            "source_url": candidate.get("url", ""),
                            "original_asset_url": best_c.get("asset_url", ""),
                            "caption": best_c.get("caption") or best_c.get("alt") or "",
                            "score": 0.85,
                            "intent": "identify_entity"
                        }
                
                # Nếu bài báo không có ảnh -> Tìm ảnh trên mạng (Wikipedia)
                if not photo_path:
                    search_term = get_primary_search_entity(candidate, target_scene.text, getattr(target_scene, "entities", []))
                    if search_term:
                        web_img, web_url = query_web_image(search_term, used_assets=used_asset_paths)
                        if web_img:
                            photo_path = web_img
                            prov_photo = {
                                "source_type": "web_image",
                                "source_url": web_url,
                                "original_asset_url": web_url,
                                "score": 0.70,
                                "caption": f"Ảnh bách khoa toàn thư: {search_term}",
                                "intent": "identify_entity"
                            }

                if photo_path and os.path.exists(photo_path):
                    # Tìm slot không phải stat và không phải user_custom để ghi vào
                    slot = next((v for v in target_scene.visuals if v.type not in ("stat", "no_visual_needed") and v.style.get("provenance", {}).get("source_type") != "user_custom"), None)
                    if slot:
                        slot.type = prov_photo.get("source_type", "article_image")
                        slot.asset_path = photo_path
                        slot.style["provenance"] = prov_photo
                    else:
                        target_scene.visuals.append(VisualElement(
                            id=f"scene_{target_scene.scene}_photo_guaranteed",
                            type=prov_photo.get("source_type", "article_image"),
                            asset_path=photo_path,
                            start=round(target_scene.start + 0.3, 2),
                            end=round(max(target_scene.start + 1.5, target_scene.end - 0.2), 2),
                            style={"provenance": prov_photo}
                        ))
                    used_asset_paths.mark_used(photo_path, prov_photo.get("original_asset_url", ""))

    total_valid_visuals = sum(1 for s in storyboard.scenes for v in s.visuals if v.asset_path and os.path.exists(v.asset_path))
    print(f"🖼️ [Asset Manager] Đã ánh xạ thành công {total_valid_visuals} visual assets (Bảo đảm: 1 screenshot bài báo + 1 ảnh minh họa).")
