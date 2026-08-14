import os
import sys
import json
import re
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
    import unicodedata
    s = unicodedata.normalize('NFD', s.lower())
    s = re.sub(r'[\u0300-\u036f]', '', s)
    s = re.sub(r'[^a-z0-9\s_]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def register_asset(
    file_path: str,
    tags: List[str],
    source_url: str = "",
    source_name: str = "Local",
    source_type: str = "curated_local",
    license_type: str = "editorial_use",
    caption: str = "",
    evidence_value: float = 0.8
) -> dict:
    """Đăng ký một asset hình ảnh vào asset_index.json với đầy đủ metadata nguồn gốc."""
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
        "source_type": source_type,
        "license": license_type,
        "caption": caption,
        "evidence_value": evidence_value,
        "registered_at": datetime.now().isoformat()
    }
    index["assets"].append(record)
    save_asset_index(index)
    return record

def download_and_cache_image(
    image_url: str,
    prefix_id: str = "art",
    tags: Optional[List[str]] = None,
    source_name: str = "Web",
    source_article_url: str = "",
    caption: str = "",
    evidence_value: float = 0.85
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
        ext = ".jpg"
        if ".png" in image_url.lower():
            ext = ".png"
        elif ".webp" in image_url.lower():
            ext = ".webp"

        safe_id = re.sub(r'[^a-zA-Z0-9_-]', '', prefix_id)[:20]
        filename = f"{safe_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        out_path = os.path.join(CACHE_IMAGE_DIR, filename).replace("\\", "/")

        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            data = response.read()
            if len(data) < 4000:
                return None

            with open(out_path, "wb") as f:
                f.write(data)

        all_tags = tags or []
        record = register_asset(
            file_path=out_path,
            tags=all_tags,
            source_url=image_url,
            source_name=source_name,
            source_type="article_image",
            license_type="editorial_news",
            caption=caption,
            evidence_value=evidence_value
        )
        return record["file"]

    except Exception as e:
        print(f"⚠️ Lỗi khi tải ảnh từ {image_url}: {e}")
        return None

VIETNAMESE_STOPWORDS = {
    "và", "của", "là", "có", "được", "này", "trong", "các", "những", "đã", "cho",
    "với", "vào", "ở", "từ", "ra", "đến", "khi", "lại", "để", "thì", "mà", "như", "một", "về",
    "hình", "họa", "tư", "liệu", "nguồn", "chụp", "theo", "tại", "do"
}

def score_candidate_relevance(
    cand: Dict,
    scene_text: str,
    entities: List[str],
    visual_intent: str,
    asset_query: str
) -> Tuple[float, Dict]:
    """
    Chấm điểm mức độ phù hợp đa tiêu chí (Multi-Signal Semantic Scoring):
    - Semantic & Keyword Overlap (35%)
    - Entity Match (30%)
    - Visual Intent Fit (10%)
    - Evidence Value (10%)
    - Position Relevance (5%)
    - Visual Quality (10%)
    """
    clean_scene = normalize_text_key(f"{scene_text} {asset_query}")
    scene_tokens = {t for t in clean_scene.split() if t not in VIETNAMESE_STOPWORDS and len(t) > 1}

    # Lọc bỏ cụm từ 'minh hoa' / 'hinh anh' trong caption
    raw_cand_text = f"{cand.get('alt', '')} {cand.get('caption', '')} {cand.get('extracted_text', '')}"
    cleaned_cand_text = re.sub(r'h[iì]nh\s*ảnh|minh\s*h[oọ]a|tư\s*liệu', ' ', raw_cand_text, flags=re.I)
    cand_norm = normalize_text_key(cleaned_cand_text)
    cand_tokens = {t for t in cand_norm.split() if t not in VIETNAMESE_STOPWORDS and len(t) > 1}

    # 1. Semantic Overlap (yêu cầu ít nhất 2 từ khớp hoặc entity khớp)
    overlap_tokens = scene_tokens.intersection(cand_tokens)
    overlap_count = len(overlap_tokens)
    
    if overlap_count >= 2:
        s_semantic = min(1.0, overlap_count / max(2, len(scene_tokens) * 0.35))
    elif overlap_count == 1 and len(scene_tokens) <= 3:
        s_semantic = 0.4
    else:
        s_semantic = 0.0

    # 2. Entity Match (khớp trọn vẹn cụm thực thể)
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

    # 3. Visual Intent Fit
    c_type = cand.get("type", "article_image")
    s_intent = 0.7
    if visual_intent in ("identify_entity", "show_place", "show_person") and c_type in ("article_image", "hero_image"):
        s_intent = 1.0
    elif visual_intent in ("show_document", "show_source") and c_type in ("article_screenshot", "table_image"):
        s_intent = 1.0
    elif visual_intent == "no_visual_needed":
        s_intent = 0.0

    # 4. Evidence Value
    s_evidence = 0.90 if c_type == "article_image" else 0.75

    # 5. Position & Quality
    pos = cand.get("position_in_article", 1)
    s_position = max(0.5, 1.0 - (pos - 1) * 0.1)
    s_quality = 0.95

    # Tổng điểm trọng số cơ bản
    base_score = (
        0.35 * s_semantic +
        0.30 * s_entity +
        0.10 * s_intent +
        0.10 * s_evidence +
        0.05 * s_position +
        0.10 * s_quality
    )

    # Cổng kiểm soát mức độ liên quan (Relevance Gate):
    # Nếu không có từ khóa hoặc thực thể nào khớp (relevance_factor == 0), điểm tổng = 0
    relevance_factor = max(s_semantic, s_entity)
    if relevance_factor < 0.1:
        total_score = 0.0
    else:
        total_score = base_score

    breakdown = {
        "total_score": round(total_score, 3),
        "semantic": round(s_semantic, 2),
        "entity_match": matched_entities,
        "intent_fit": round(s_intent, 2),
        "evidence": round(s_evidence, 2)
    }
    return total_score, breakdown

def select_best_visual_for_scene(
    scene_text: str,
    entities: List[str],
    visual_intent: str,
    asset_query: str,
    article_candidates: List[Dict],
    article_meta: Optional[Dict] = None
) -> Tuple[Optional[str], str, float, Optional[Dict]]:
    """
    Lựa chọn visual tối ưu nhất cho một scene theo quy trình:
    1. Tìm trong danh sách ảnh trích xuất từ bài báo (Article Images Pool) với score >= 0.65.
    2. Nếu cần bằng chứng (show_source/show_document/show_number) hoặc không có ảnh: Chụp Targeted Screenshot bài báo.
    3. Nếu không khả thi: Tìm ảnh tuyển chọn trong kho Local Asset.
    4. Nếu không có gì phù hợp: Trả về None (Zero forced images).
    """
    if visual_intent == "no_visual_needed":
        return None, "no_visual_needed", 0.0, None

    # Tầng 1: Đánh giá danh sách ảnh trong bài báo
    best_cand = None
    max_score = 0.0
    best_breakdown = {}

    for cand in article_candidates:
        score, breakdown = score_candidate_relevance(cand, scene_text, entities, visual_intent, asset_query)
        if score > max_score:
            max_score = score
            best_cand = cand
            best_breakdown = breakdown

    # Nếu tìm được ảnh bài báo có điểm số >= 0.65
    if best_cand and max_score >= 0.65:
        local_img = download_and_cache_image(
            image_url=best_cand["asset_url"],
            prefix_id=best_cand["id"],
            tags=list(set(entities + normalize_text_key(asset_query).split())),
            source_name=best_cand.get("source_name", "Báo chí"),
            caption=best_cand.get("caption", ""),
            evidence_value=max_score
        )
        if local_img and os.path.exists(local_img):
            provenance = {
                "source_type": "article_image",
                "source_name": best_cand.get("source_name", "Báo chí"),
                "source_url": best_cand.get("source_article_url", ""),
                "original_asset_url": best_cand.get("asset_url", ""),
                "caption": best_cand.get("caption") or best_cand.get("alt") or "",
                "score": max_score,
                "intent": visual_intent
            }
            return local_img, "article_image", max_score, provenance

    # Tầng 2: Targeted Screenshot Snippet nếu cần chứng minh luận điểm hoặc thiếu ảnh
    if visual_intent in ("show_source", "show_document", "show_number", "emphasize_claim") and article_meta:
        src_url = article_meta.get("url") or article_meta.get("source_url") or ""
        src_name = article_meta.get("source") or article_meta.get("source_name") or "Tin tức"
        headline = article_meta.get("title") or article_meta.get("source_title") or "Bản tin thời sự"
        
        snippet_file = capture_article_snippet(
            source_url=src_url,
            source_name=src_name,
            headline=headline,
            quote_text=scene_text
        )
        if snippet_file and os.path.exists(snippet_file):
            provenance = {
                "source_type": "article_screenshot",
                "source_name": src_name,
                "source_url": src_url,
                "original_asset_url": src_url,
                "caption": f"Trích dẫn bài báo: {headline}",
                "score": 0.88,
                "intent": visual_intent
            }
            return snippet_file, "article_screenshot", 0.88, provenance

    # Tầng 3: Tìm trong kho Local Curated Assets
    local_match = find_matching_local_asset(asset_query or scene_text)
    if local_match:
        provenance = {
            "source_type": "curated_local",
            "source_name": "Kho lưu trữ nội bộ",
            "source_url": "",
            "original_asset_url": local_match,
            "caption": f"Ảnh tư liệu: {asset_query}",
            "score": 0.70,
            "intent": visual_intent
        }
        return local_match, "curated_local", 0.70, provenance

    # Tầng 4: Clean Fallback
    return None, "no_visual_needed", 0.0, None

def find_matching_local_asset(query: str) -> Optional[str]:
    """Tìm trong kho local assets/images/ và data/asset_index.json."""
    if not query:
        return None
    clean_query = normalize_text_key(query)
    query_tokens = set(clean_query.split())
    index = load_asset_index()

    best_match = None
    max_score = 0
    for item in index["assets"]:
        item_path = item["file"]
        if not os.path.exists(item_path):
            continue
        item_tags = [normalize_text_key(t) for t in item.get("tags", [])]
        score = 0
        for t in item_tags:
            t_tokens = set(t.split())
            overlap = len(query_tokens.intersection(t_tokens))
            if overlap > 0:
                score += overlap * 2
            t_compact = t.replace("_", "").replace(" ", "")
            q_compact = clean_query.replace("_", "").replace(" ", "")
            if t_compact and (t_compact in q_compact or q_compact in t_compact):
                score += 3
        if score > max_score:
            max_score = score
            best_match = item_path

    return best_match if max_score >= 2 else None

def resolve_storyboard_assets(storyboard, candidate: Optional[dict] = None):
    """
    Duyệt toàn bộ Visual Storyboard và tự động trích xuất + chấm điểm ảnh từ bài báo nguồn.
    Đảm bảo:
    - Scene 2 (Explain/Context): Ưu tiên Ảnh bài báo / Ảnh tư liệu thực thể / Hero image.
    - Scene 3 (Evidence/Data): Ưu tiên Ảnh chụp bằng chứng bài báo (Targeted Article Screenshot) + Stat Box.
    """
    from visual_composer import VisualElement, Position

    article_candidates = []
    if candidate and candidate.get("url"):
        article_candidates = extract_article_assets(
            source_url=candidate["url"],
            source_name=candidate.get("source", "Báo chí")
        )

    resolved_count = 0
    used_asset_paths = set()

    for idx, scene in enumerate(storyboard.scenes):
        entities = getattr(scene, "entities", [])
        intent = getattr(scene, "visual_intent", "identify_entity")
        
        # Nếu Scene là phân cảnh nội dung chính (Scene 2, 3) mà chưa có visual image nào, tự động thêm
        has_img = any(v.type in ("image", "screenshot", "curated_local", "article_image", "article_screenshot") for v in scene.visuals)
        
        if not has_img and scene.purpose in ("explain", "context", "emphasize_stat", "evidence") and scene.scene > 1:
            v_start = round(scene.start + 0.3, 2)
            v_end = round(max(v_start + 1.5, scene.end - 0.2), 2)
            new_vis = VisualElement(
                id=f"scene_{scene.scene}_auto_vis",
                type="image" if scene.purpose != "emphasize_stat" else "screenshot",
                asset_query=scene.text,
                start=v_start,
                end=v_end,
                position=Position(x=540, y=800, align="center"),
                scale=0.75,
                animation_in="pop_zoom",
                animation_out="fade",
                layer=3
            )
            scene.visuals.append(new_vis)

        # Xử lý gán asset cho từng visual element trong scene
        for vis in scene.visuals:
            if vis.type in ("image", "screenshot", "logo", "illustration", "curated_local", "article_image", "article_screenshot"):
                # Nếu là Scene 3 (bằng chứng/số liệu), ưu tiên kích hoạt screenshot báo chí uy tín
                target_intent = "show_document" if scene.scene >= 3 or scene.purpose == "emphasize_stat" else intent
                
                # Lọc bỏ các candidates đã dùng ở scene trước để tránh trùng lặp
                available_candidates = [c for c in article_candidates if c.get("asset_url") not in used_asset_paths]

                asset_path, v_type, score, prov = select_best_visual_for_scene(
                    scene_text=scene.text,
                    entities=entities,
                    visual_intent=target_intent,
                    asset_query=vis.asset_query or scene.text,
                    article_candidates=available_candidates,
                    article_meta=candidate
                )

                if asset_path and os.path.exists(asset_path):
                    vis.asset_path = asset_path
                    vis.type = v_type
                    vis.style["provenance"] = prov
                    used_asset_paths.add(prov.get("original_asset_url", asset_path))
                    resolved_count += 1
                else:
                    vis.asset_path = None

    print(f"🖼️ [Asset Manager] Đã ánh xạ thành công {resolved_count} visual assets từ bài báo nguồn.")
