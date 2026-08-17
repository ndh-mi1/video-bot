"""
Gemini Layout Director — gợi ý layout + text hiển thị cho từng scene.
Không viết lại lời nói; code render cố định theo design.md.
"""
import copy
import json
import os
import re
import sys

from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
VALID_LAYOUTS = frozenset({"HOOK", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "CTA"})

LAYOUT_CATALOG = """
BẢNG LAYOUT (chọn đúng 1 layout_type cho mỗi scene):
- HOOK: slide mở — card_text ≤12 từ. enable_image=true + entities (địa danh Wikipedia).
- A: ảnh lớn + caption — dùng khi có trường/địa danh/sự kiện. enable_image=true bắt buộc.
- B: số liệu khổng lồ — stat_data {value, label}. enable_image=true (ảnh phụ dưới số). CHỈ điểm/%/số người/tiền.
- C: text nhấn mạnh — enable_image=true nếu scene mang bối cảnh (visual_intent=show_document → screenshot báo).
- D: trích dẫn — quote_data {quote, author}. enable_image=false.
- E: so sánh trước/sau — compare_data {left_val, left_lbl, right_val, right_lbl, title}. enable_image=false.
- F: timeline / các bước — steps_data {title, items:[{n,text}]} tối thiểu 2 bước (nộp hồ sơ → thi → nhận kết quả). enable_image=false.
- G: danh sách pill — list_data {title, items:["mục 1","mục 2"]} 2–4 mục ngắn (gồm Toán, Văn, Anh). enable_image=false.
- H: ranking / podium — rank_data {value, label, sub}. Dùng cho TOP 8, đứng thứ 3, huy chương vàng/bạc/đồng, thủ khoa. enable_image=false. KHÔNG dùng Layout B cho hạng.
- I: lưu ý / myth-bust — note_data {badge, text}. Chip LƯU Ý / CHƯA CHỐT + 1 câu. enable_image=false.
- J: địa danh — place_data {place, fact}. Tên nơi lớn + 1 fact; enable_image=true + entities Wikipedia (Hà Nội, TP.HCM, tỉnh...).
- CTA: slide kết — enable_image=false.

QUY TẮC ẢNH (BẮT BUỘC — design.md):
- Mỗi video cần ≥2 ảnh thật: (1) screenshot trích dẫn báo show_document, (2) ảnh bài báo/Wikipedia show_source hoặc identify_entity.
- enable_image=true trên HOOK + ít nhất 2 scene body (không tính CTA).
- Chỉ CTA (và D/E/F/G/H/I nếu không cần) được enable_image=false.
- CÙNG MỘT ảnh (file/URL) chỉ được lặp tối đa 2 lần trong video; scene sau phải dùng ảnh khác.
- Scene có địa danh/trường → ưu tiên layout A hoặc HOOK có entities + asset_query Wikipedia.
- Scene nhắc nguồn tin/bối cảnh → visual_intent=show_document, enable_image=true.

Quy tắc layout:
- Scene 1 = HOOK, scene cuối = CTA.
- Luân phiên A/B/C/D/E/F/G/H/I/J — tránh 3 scene C liên tiếp.
- card_text ≤12 từ. KHÔNG đổi scene.text (lời nói TTS giữ nguyên).
"""


def build_layout_director_prompt(script_data: dict) -> str:
    scenes = script_data.get("scenes") or []
    if not scenes:
        hook = script_data.get("hook", "")
        body = script_data.get("body", "")
        ending = script_data.get("ending", "")
        scenes = [
            {"scene": 1, "purpose": "hook", "text": hook},
            {"scene": 2, "purpose": "explain", "text": body},
            {"scene": 3, "purpose": "cta", "text": ending},
        ]

    scene_lines = []
    for sc in scenes:
        scene_lines.append(
            f'  Scene {sc.get("scene", "?")} | purpose={sc.get("purpose", "explain")} | '
            f'text="{sc.get("text", "").strip()}"'
        )

    return f"""Bạn là đạo diễn hình ảnh video dọc tin giáo dục Việt Nam.
Nhiệm vụ: gợi ý LAYOUT và TEXT HIỂN THỊ (card, số, trích dẫn) cho từng scene — KHÔNG sửa lời nói.

TIÊU ĐỀ: {script_data.get("source_title", "")}
NGUỒN: {script_data.get("source_name", "")}
TÓM TẮT: {script_data.get("source_summary", "")}

SCENES (giữ nguyên trường "text"):
{chr(10).join(scene_lines)}

{LAYOUT_CATALOG}

YÊU CẦU JSON (không markdown):
{{
  "scenes": [
    {{
      "scene": 1,
      "layout_type": "HOOK",
      "card_text": "dòng card ≤12 từ",
      "enable_image": true,
      "visual_intent": "show_document",
      "entities": ["Tên riêng Wikipedia"],
      "asset_query": "Tên Wikipedia đầy đủ",
      "stat_data": {{}},
      "quote_data": {{}},
      "compare_data": {{}},
      "steps_data": {{}},
      "list_data": {{}},
      "rank_data": {{}},
      "note_data": {{}},
      "place_data": {{}}
    }}
  ],
  "notes": "1 câu giải thích lựa chọn layout"
}}
"""


def parse_director_json(response_text: str) -> dict:
    from generate_script import parse_llm_json_text

    return parse_llm_json_text(response_text)


def direct_layout_with_gemini(
    script_data: dict,
    model_name: str,
    api_key: str,
    max_retries: int = 2,
) -> dict:
    """Gọi Gemini để gợi ý layout + text hiển thị cho từng scene."""
    from generate_script import build_generate_content_config

    from google import genai

    client = genai.Client(api_key=api_key)
    prompt = build_layout_director_prompt(script_data)
    config = build_generate_content_config()

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            print(f"🎬 Gemini Layout Director ({model_name}) — lần {attempt + 1}/{max_retries + 1}...")
            chat = client.chats.create(model=model_name, config=config)
            response = chat.send_message(prompt)
            text = (response.text or "").strip()
            if not text:
                raise ValueError("Gemini trả về nội dung rỗng")
            direction = parse_director_json(text)
            ok, msg = validate_layout_direction(script_data, direction)
            if not ok:
                raise ValueError(msg)
            print(f"✅ Layout Director: {msg}")
            if direction.get("notes"):
                print(f"   📝 {direction['notes']}")
            return direction
        except Exception as e:
            last_error = e
            print(f"⚠️ Layout Director lần {attempt + 1}: {e}")

    raise RuntimeError(f"Layout Director thất bại sau {max_retries + 1} lần: {last_error}")


def validate_layout_direction(script_data: dict, direction: dict) -> tuple[bool, str]:
    input_scenes = script_data.get("scenes") or []
    dir_scenes = direction.get("scenes") or []
    if not dir_scenes:
        return False, "Thiếu mảng scenes trong phản hồi"

    input_ids = {sc.get("scene") for sc in input_scenes}
    dir_ids = {sc.get("scene") for sc in dir_scenes}
    if input_ids and input_ids != dir_ids:
        missing = input_ids - dir_ids
        extra = dir_ids - input_ids
        parts = []
        if missing:
            parts.append(f"thiếu scene {sorted(missing)}")
        if extra:
            parts.append(f"thừa scene {sorted(extra)}")
        return False, "Số scene không khớp: " + ", ".join(parts)

    for sc in dir_scenes:
        lt = str(sc.get("layout_type", "")).upper()
        if lt not in VALID_LAYOUTS:
            return False, f"layout_type không hợp lệ: {lt}"
        if lt == "B":
            val = (sc.get("stat_data") or {}).get("value", "")
            if not str(val).strip():
                return False, f"Scene {sc.get('scene')}: Layout B thiếu stat_data.value"
        if lt == "D":
            quote = (sc.get("quote_data") or {}).get("quote", "")
            if not str(quote).strip():
                return False, f"Scene {sc.get('scene')}: Layout D thiếu quote_data.quote"
        if lt == "E":
            cd = sc.get("compare_data") or {}
            if not cd.get("left_val") or not cd.get("right_val"):
                return False, f"Scene {sc.get('scene')}: Layout E thiếu compare_data 2 vế"
        if lt == "F":
            items = (sc.get("steps_data") or {}).get("items") or []
            if len(items) < 2:
                return False, f"Scene {sc.get('scene')}: Layout F cần ≥2 bước trong steps_data.items"
        if lt == "G":
            items = (sc.get("list_data") or {}).get("items") or []
            if len(items) < 2:
                return False, f"Scene {sc.get('scene')}: Layout G cần ≥2 mục trong list_data.items"
        if lt == "H":
            val = (sc.get("rank_data") or {}).get("value", "")
            if not str(val).strip():
                return False, f"Scene {sc.get('scene')}: Layout H thiếu rank_data.value"
        if lt == "I":
            text = (sc.get("note_data") or {}).get("text", "")
            if not str(text).strip():
                return False, f"Scene {sc.get('scene')}: Layout I thiếu note_data.text"
        if lt == "J":
            place = (sc.get("place_data") or {}).get("place", "")
            if not str(place).strip():
                return False, f"Scene {sc.get('scene')}: Layout J thiếu place_data.place"

    layouts = [str(s.get("layout_type", "")).upper() for s in sorted(dir_scenes, key=lambda x: x.get("scene", 0))]
    if layouts and layouts[0] != "HOOK":
        return False, "Scene 1 phải là HOOK"
    if layouts and layouts[-1] != "CTA":
        return False, "Scene cuối phải là CTA"

    image_enabled = sum(
        1 for sc in dir_scenes
        if sc.get("enable_image", True) and str(sc.get("layout_type", "")).upper() not in ("CTA",)
    )
    if image_enabled < 2:
        return False, f"Cần enable_image=true trên ≥2 scene (hiện {image_enabled})"

    return True, f"{len(dir_scenes)} scene — layouts: {' → '.join(layouts)}"


def strip_layout_hints(script_data: dict) -> dict:
    """Xoá gợi ý layout để code tự route (detect_scene_layout)."""
    out = copy.deepcopy(script_data)
    for sc in out.get("scenes", []):
        sc.pop("layout_type", None)
        sc["stat_data"] = {}
        sc["quote_data"] = {}
        sc["compare_data"] = {}
        sc["steps_data"] = {}
        sc["list_data"] = {}
        sc["rank_data"] = {}
        sc["note_data"] = {}
        sc["place_data"] = {}
        sc["card_text"] = ""
        sc["visuals"] = []
        sc.pop("candidates", None)
    out.pop("visual_storyboard", None)
    return out


def enforce_image_policy(script_data: dict) -> dict:
    """
    Ép chính sách ảnh sau khi gắn layout Gemini — bù khi model tắt enable_image quá nhiều.
    """
    scenes = script_data.get("scenes") or []
    if not scenes:
        return script_data

    body_scenes = [s for s in scenes if str(s.get("layout_type", "")).upper() not in ("CTA",)]
    cta_scenes = [s for s in scenes if str(s.get("layout_type", "")).upper() == "CTA"]

    TEXT_ONLY_LAYOUTS = ("D", "E", "F", "G", "H", "I")

    for sc in cta_scenes:
        sc["enable_image"] = False

    for sc in body_scenes:
        lt = str(sc.get("layout_type", "")).upper()
        if lt in TEXT_ONLY_LAYOUTS:
            sc["enable_image"] = False
        else:
            sc["enable_image"] = True

    # Đảm bảo ≥1 scene show_document (screenshot báo) trên layout cho phép ảnh
    doc_scene = next(
        (s for s in body_scenes if s.get("visual_intent") in ("show_document", "show_source")),
        None,
    )
    if not doc_scene:
        image_ok = [
            s for s in body_scenes
            if str(s.get("layout_type", "")).upper() not in TEXT_ONLY_LAYOUTS
        ]
        target = next((s for s in image_ok if s.get("scene") == 3), None)
        if not target and image_ok:
            target = image_ok[1] if len(image_ok) >= 2 else image_ok[0]
        if target:
            target["enable_image"] = True
            target["visual_intent"] = "show_document"

    # Đảm bảo ≥1 scene có entity để tìm ảnh Wikipedia/bài báo
    if not any(s.get("entities") for s in body_scenes if s.get("enable_image")):
        hook = next((s for s in scenes if s.get("scene") == 1), body_scenes[0])
        title = script_data.get("source_title", "")
        # Trích địa danh đơn giản từ tiêu đề
        for pat in (r"TP\.?\s*HCM", r"Thành phố Hồ Chí Minh", r"Hà Nội", r"Đà Nẵng"):
            m = re.search(pat, title, re.I)
            if m:
                hook.setdefault("entities", [])
                entity = "Thành phố Hồ Chí Minh" if "HCM" in m.group(0).upper() or "Thành phố" in m.group(0) else m.group(0)
                if entity not in hook["entities"]:
                    hook["entities"].append(entity)
                hook["enable_image"] = True
                if hook.get("layout_type") == "HOOK" and not hook.get("visual_intent"):
                    hook["visual_intent"] = "identify_entity"
                break

    # Bật ảnh trên scene cho phép nếu vẫn thiếu slot ảnh
    enabled_count = sum(1 for s in body_scenes if s.get("enable_image"))
    if enabled_count < 2:
        for sc in body_scenes:
            if not sc.get("enable_image") and str(sc.get("layout_type", "")).upper() not in TEXT_ONLY_LAYOUTS:
                sc["enable_image"] = True
                enabled_count += 1
            if enabled_count >= 2:
                break

    return script_data


def apply_layout_direction(script_data: dict, direction: dict) -> dict:
    """Gắn gợi ý layout từ Gemini vào script (giữ nguyên scene.text)."""
    out = copy.deepcopy(script_data)
    dir_map = {sc.get("scene"): sc for sc in direction.get("scenes", [])}

    for sc in out.get("scenes", []):
        d = dir_map.get(sc.get("scene"))
        if not d:
            continue
        for key in (
            "layout_type",
            "card_text",
            "stat_data",
            "quote_data",
            "compare_data",
            "steps_data",
            "list_data",
            "rank_data",
            "note_data",
            "place_data",
            "enable_image",
            "visual_intent",
            "entities",
            "asset_query",
        ):
            if key in d and d[key] is not None:
                sc[key] = copy.deepcopy(d[key])
        sc["visuals"] = []
        sc.pop("candidates", None)

    enforce_image_policy(out)

    out.pop("visual_storyboard", None)
    out["layout_source"] = "gemini_director"
    out["layout_director_notes"] = direction.get("notes", "")
    return out


def scenes_layout_summary(storyboard) -> list[dict]:
    """Tóm tắt layout từng scene để so sánh."""
    rows = []
    for sc in storyboard.scenes:
        img_count = sum(
            1 for v in sc.visuals
            if getattr(v, "asset_path", None) and v.type not in ("stat", "no_visual_needed")
        )
        rows.append({
            "scene": sc.scene,
            "layout_type": sc.layout_type,
            "card_text": getattr(sc, "card_text", "") or "",
            "purpose": sc.purpose,
            "enable_image": getattr(sc, "enable_image", True),
            "image_count": img_count,
        })
    return rows
