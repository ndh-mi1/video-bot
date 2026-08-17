"""Tự kiểm tra storyboard / overlay so với design.md (không sửa design)."""
from __future__ import annotations

import json
import os
import sys
from typing import Any

from visual_composer import (
    CARD_MAX_W,
    CHANNEL_HANDLE,
    CONTENT_BOTTOM,
    CONTENT_TOP,
    FONT_BLACK,
    FONT_BOLD,
    FONT_SEMIBOLD,
    FOOTER_Y,
    GRAD_C1,
    GRAD_C2,
    HEADER_TOP,
    HEIGHT,
    PROGRESS_Y,
    SAFE_MARGIN_X,
    WIDTH,
    VisualStoryboard,
    detect_scene_layout,
    extract_comparison_data,
    extract_quote_and_author,
)

SAFE_TOP = 100
DEAD_BOTTOM = 1780
MAX_ACTIVE_LAYERS = 4
ALLOWED_FONTS = {FONT_BLACK, FONT_BOLD, FONT_SEMIBOLD}


def _issue(level: str, code: str, message: str, scene: int | None = None) -> dict[str, Any]:
    item = {"level": level, "code": code, "message": message}
    if scene is not None:
        item["scene"] = scene
    return item


def check_storyboard(storyboard: VisualStoryboard | dict) -> dict[str, Any]:
    data = storyboard.to_dict() if isinstance(storyboard, VisualStoryboard) else storyboard
    issues: list[dict[str, Any]] = []
    scenes = data.get("scenes") or []

    if int(data.get("width", WIDTH)) != WIDTH or int(data.get("height", HEIGHT)) != HEIGHT:
        issues.append(_issue("error", "canvas", "Canvas phải là 1080x1920."))

    image_count = 0
    for sc in scenes:
        for vis in sc.get("visuals") or []:
            path = vis.get("asset_path")
            if vis.get("type") == "image" and path:
                image_count += 1
        layout = sc.get("layout_type") or ""
        purpose = sc.get("purpose") or "explain"
        text = sc.get("card_text") or sc.get("text") or ""
        has_image = any((v.get("asset_path") for v in (sc.get("visuals") or [])))
        expected = detect_scene_layout(text, purpose, bool(has_image), "")
        if layout and layout != expected and purpose not in ("hook", "cta"):
            issues.append(_issue(
                "warn", "routing",
                f"layout_type={layout} khác gợi ý auto={expected}",
                sc.get("scene"),
            ))

        if layout == "D":
            qd = sc.get("quote_data") or {}
            quote = (qd.get("quote") or "").strip()
            author = (qd.get("author") or "").strip()
            if not quote:
                parsed_q, parsed_a = extract_quote_and_author(text)
                quote, author = parsed_q, author or parsed_a
            if author and not quote:
                issues.append(_issue("error", "invent_author", "Author chip Layout D không được bịa khi không có trích dẫn.", sc.get("scene")))

        if layout == "E":
            cd = sc.get("compare_data") or {}
            if not (cd.get("left_val") and cd.get("right_val")) and not extract_comparison_data(text):
                issues.append(_issue("error", "invent_compare", "Layout E thiếu 2 vế so sánh — không được bịa số liệu.", sc.get("scene")))

    if image_count < 2:
        issues.append(_issue("error", "mandatory_visuals", "Video phải có ≥ 2 hình (screenshot snippet + ảnh bài báo/mạng)."))

    if not (SAFE_TOP <= HEADER_TOP < CONTENT_TOP):
        issues.append(_issue("error", "header_y", f"Header Y={HEADER_TOP} phải nằm vùng label (100–260)."))
    if not (CONTENT_BOTTOM <= FOOTER_Y < PROGRESS_Y):
        issues.append(_issue("error", "footer_y", f"Footer Y={FOOTER_Y} phải giữa subtitle và progress."))
    if CHANNEL_HANDLE != "@bantingiaoduc.ai":
        issues.append(_issue("error", "channel_handle", "Handle kênh phải là @bantingiaoduc.ai."))
    if not (SAFE_TOP <= PROGRESS_Y <= DEAD_BOTTOM):
        issues.append(_issue("error", "progress_y", f"Progress bar Y={PROGRESS_Y} nằm ngoài vùng watermark/safe."))
    elif PROGRESS_Y > 1780:
        issues.append(_issue("error", "progress_dead", "Progress bar đang ở vùng chết TikTok (Y>1780)."))

    missing_fonts = [p for p in ALLOWED_FONTS if not os.path.exists(p)]
    if missing_fonts:
        issues.append(_issue("error", "font", f"Thiếu font: {missing_fonts}"))

    if GRAD_C1 != (255, 107, 74) or GRAD_C2 != (236, 72, 153):
        issues.append(_issue("error", "gradient", "Cặp gradient Cam→Hồng đã bị đổi."))

    errors = [i for i in issues if i["level"] == "error"]
    return {
        "ok": len(errors) == 0,
        "card_max_w": CARD_MAX_W,
        "safe_margin_x": SAFE_MARGIN_X,
        "progress_y": PROGRESS_Y,
        "max_active_layers": MAX_ACTIVE_LAYERS,
        "issues": issues,
    }


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python check_design_compliance.py <storyboard.json>")
        return 2
    path = sys.argv[1]
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    result = check_storyboard(payload)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
