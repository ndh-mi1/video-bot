import os
import sys
import json
import re
import time
from datetime import datetime
from dotenv import load_dotenv

# Force UTF-8 for Windows console
sys.stdout.reconfigure(encoding='utf-8')

# Load environment variables
load_dotenv()

DATA_DIR = "data"
CANDIDATES_FILE = os.path.join(DATA_DIR, "candidates.json")
PROCESSED_FILE = os.path.join(DATA_DIR, "processed.json")
OUTPUT_SCRIPT_FILE = os.path.join(DATA_DIR, "current_script.json")

DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Voiceover ~4–4.5 từ/giây sau TTS +18%. 140–220 từ ≈ 35–55 giây nói.
MIN_SCRIPT_WORDS = 140
MAX_SCRIPT_WORDS = 220
VALIDATE_MIN_WORDS = 130
VALIDATE_MAX_WORDS = 240
LLM_TEMPERATURE = 0.45

def load_processed_ids(processed_path: str = PROCESSED_FILE) -> set:
    """Đọc danh sách các candidate ID đã được xử lý thành công."""
    if not os.path.exists(processed_path):
        return set()
    try:
        with open(processed_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(data) if isinstance(data, list) else set()
    except Exception:
        return set()

def save_processed_id(processed_path: str, candidate_id: str):
    """Lưu ID vừa xử lý thành công vào processed.json."""
    os.makedirs(os.path.dirname(processed_path) or ".", exist_ok=True)
    processed_ids = list(load_processed_ids(processed_path))
    if candidate_id not in processed_ids:
        processed_ids.append(candidate_id)
    with open(processed_path, "w", encoding="utf-8") as f:
        json.dump(processed_ids, f, ensure_ascii=False, indent=2)

def select_candidate(candidates_input = CANDIDATES_FILE, processed_input = PROCESSED_FILE):
    """
    Chọn một candidate chưa từng được xử lý.
    Nhận vào filepath hoặc list/set trực tiếp.
    Trả về dictionary candidate hoặc None nếu không còn bài nào.
    """
    if isinstance(candidates_input, list):
        candidates = candidates_input
    elif isinstance(candidates_input, str) and os.path.exists(candidates_input):
        with open(candidates_input, "r", encoding="utf-8") as f:
            candidates = json.load(f)
    else:
        return None

    if not isinstance(candidates, list) or not candidates:
        return None

    if isinstance(processed_input, (set, list)):
        processed_ids = set(processed_input)
    elif isinstance(processed_input, str):
        processed_ids = load_processed_ids(processed_input)
    else:
        processed_ids = set()

    for cand in candidates:
        if cand.get("id") and cand.get("id") not in processed_ids:
            return cand

    return None

def normalize_text_words(text: str) -> list[str]:
    """Tách từ và chuẩn hóa chữ thường để so khớp chuỗi."""
    cleaned = re.sub(r'[^\w\s]', '', text.lower())
    return [w for w in cleaned.split() if w]

def has_consecutive_overlap(text1: str, text2: str, n: int = 10) -> bool:
    """
    Kiểm tra xem text1 có chứa đoạn trùng liên tiếp >= n từ với text2 hay không.
    Trả về True nếu phát hiện trùng lặp > n từ liên tiếp.
    """
    words1 = normalize_text_words(text1)
    words2 = normalize_text_words(text2)

    if len(words1) < n or len(words2) < n:
        return False

    # Tạo tập hợp các n-gram từ text2
    ngrams2 = set()
    for i in range(len(words2) - n + 1):
        ngrams2.add(" ".join(words2[i:i+n]))

    # Kiểm tra từng n-gram trong text1
    for i in range(len(words1) - n + 1):
        ngram1 = " ".join(words1[i:i+n])
        if ngram1 in ngrams2:
            return True

    return False

def build_prompt(candidate: dict, extra_instruction: str = "") -> str:
    """Tạo prompt chặt chẽ với ràng buộc chống bịa đặt và định dạng JSON kèm Visual Storyboard phân cảnh."""
    title = candidate.get("title", "")
    summary = candidate.get("summary", "")
    source = candidate.get("source", "")

    prompt = f"""Bạn là biên tập viên video dọc (TikTok/Reels/Shorts) chuyên tin giáo dục Việt Nam, giọng kể rõ ràng như MC học đường: tự nhiên, có nhịp, không đọc tin nhắn máy.

Nhiệm vụ: viết kịch bản NÓI TO (45–60 giây) VÀ storyboard hình ảnh từ tin sau.
- TIÊU ĐỀ BÁO: {title}
- NGUỒN TIN: {source}
- NỘI DUNG TÓM TẮT GỐC (source_summary): {summary}

QUY TẮC AN TOÀN (FACT-CHECKING):
1. CHỈ dùng số liệu, tên người, trường, địa danh, ngày tháng CÓ TRONG tóm tắt gốc.
2. Không thêm, phóng đại, suy diễn nguyên nhân/hệ quả nếu nguồn không nói.
3. Không sao chép >10 từ liên tiếp từ tóm tắt. Diễn đạt lại bằng lời nói.
4. Nếu nguồn mỏng: kéo dài bằng cách nhấn mạnh từng ý đã có (ai / cái gì / con số / bước tiếp theo), KHÔNG bịa chi tiết mới.

CHẤT LƯỢNG LỜI NÓI:
- Hook 1 câu (4–7 giây): mở bằng con số, tên riêng, hoặc đảo ngược kỳ vọng — không mở bằng "Tin nóng" sáo rỗng nếu có thể dùng sự kiện cụ thể.
- Body: 3–5 nhịp. Mỗi nhịp một ý hoàn chỉnh (khoảng 1–2 câu nói). Nối mạch bằng "tiếp theo", "đáng chú ý là", "cụ thể".
- CTA cuối: hỏi ý kiến hoặc kêu gọi chia sẻ, đổi cách nói mỗi lần (không luôn "thả tim").
- full_script phải là văn nói liền mạch, đủ {MIN_SCRIPT_WORDS}–{MAX_SCRIPT_WORDS} từ (bắt buộc nằm trong khoảng này). Mục tiêu ~180 từ.
- TRƯỚC KHI TRẢ JSON: đếm từ full_script; nếu dưới {MIN_SCRIPT_WORDS} thì thêm 1–2 nhịp explain/context từ nguồn (không bịa chi tiết mới).
- hook + body + ending ghép lại phải khớp full_script.

CAPTION ĐĂNG TẢI (TikTok/Reels — người duyệt copy-paste):
- post_caption: 1–2 câu (80–180 ký tự), giọng kênh học đường, hook sự kiện/số liệu CÓ TRONG nguồn. Không clickbait bịa, không emoji quá 2 cái.
- hashtags: 4–7 tag, luôn gồm #bantingiaoduc #giaoduc; thêm tag đúng chủ đề (vd. #tuyensinh #thpt #daihoc). Không tag rác (#fyp #viral).

PHÂN CẢNH (5–7 scenes, scene 1 = hook, scene cuối = cta):
  * purpose: hook | explain | emphasize_stat | context | cta
  * visual_intent: identify_entity | show_person | show_document | show_number | show_chart | show_event | show_source | emphasize_claim | no_visual_needed
  * entities: TÊN RIÊNG có thể tra Wikipedia (trường, kỳ thi, người, địa danh). CẤM từ chung: học sinh, thí sinh, giáo viên, nhà trường, tin tức.
  * visuals: type image/stat khi có giá trị hình. asset_query = tên Wikipedia-style đầy đủ, ví dụ "Trường THPT Chuyên Tuyên Quang", "Olympic Tin học quốc tế", "Đại học Y Hà Nội" — không dùng "chuyên" hay "học sinh".
  * card_text: tối đa 12 từ hiện trên card, không cắt cụt nghĩa.

YÊU CẦU ĐẦU RA: DUY NHẤT JSON hợp lệ, không markdown, không lời ngoài JSON:
{{
  "hook": "câu hook...",
  "body": "thân bài nhiều câu...",
  "ending": "câu CTA...",
  "full_script": "hook + body + ending, {MIN_SCRIPT_WORDS}-{MAX_SCRIPT_WORDS} từ...",
  "post_caption": "1–2 câu caption đăng TikTok...",
  "hashtags": ["#bantingiaoduc", "#giaoduc", "#tuyensinh"],
  "scenes": [
    {{
      "scene": 1,
      "text": "câu hook...",
      "card_text": "dòng card ngắn",
      "purpose": "hook",
      "visual_intent": "emphasize_claim",
      "entities": [],
      "visuals": []
    }},
    {{
      "scene": 2,
      "text": "câu nêu trường hoặc sự kiện...",
      "card_text": "tên trường hoặc sự kiện",
      "purpose": "explain",
      "visual_intent": "identify_entity",
      "entities": ["Đại học Y Hà Nội"],
      "visuals": [
        {{
          "type": "image",
          "asset_query": "Đại học Y Hà Nội",
          "position": "center",
          "scale": 0.72
        }}
      ]
    }},
    {{
      "scene": 3,
      "text": "câu nêu số liệu...",
      "card_text": "số liệu chính",
      "purpose": "emphasize_stat",
      "visual_intent": "show_number",
      "entities": ["28,63 điểm"],
      "visuals": [{{ "type": "stat", "value": "28,63 điểm" }}]
    }},
    {{
      "scene": 4,
      "text": "câu bối cảnh hoặc bước tiếp theo trong nguồn...",
      "purpose": "context",
      "visual_intent": "show_source",
      "entities": [],
      "visuals": []
    }},
    {{
      "scene": 5,
      "text": "câu CTA...",
      "purpose": "cta",
      "visual_intent": "no_visual_needed",
      "entities": [],
      "visuals": []
    }}
  ]
}}
"""
    if extra_instruction.strip():
        prompt += f"\n\n{extra_instruction.strip()}\n"
    return prompt


def build_validation_retry_instruction(validation_msg: str, script_data: dict | None) -> str:
    """Tạo hướng dẫn bổ sung khi validate thất bại — dùng cho lần gọi LLM tiếp theo."""
    wc = len(str(script_data.get("full_script", "")).split()) if script_data else 0

    if "quá ngắn" in validation_msg:
        need = max(MIN_SCRIPT_WORDS - wc, MIN_SCRIPT_WORDS - VALIDATE_MIN_WORDS)
        return f"""LƯU Ý SỬA LẠI (BẮT BUỘC):
Lần trước full_script chỉ có {wc} từ — KHÔNG ĐẠT (tối thiểu {VALIDATE_MIN_WORDS}, mục tiêu {MIN_SCRIPT_WORDS}–{MAX_SCRIPT_WORDS}).
Viết LẠI toàn bộ JSON với full_script dài ít nhất {MIN_SCRIPT_WORDS} từ.
Mở rộng bằng: thêm 1–2 cảnh explain/context, nhấn lại số liệu/tên riêng từ nguồn, nói rõ bước tiếp theo — cần thêm khoảng {need}+ từ so với bản trước.
KHÔNG bịa chi tiết mới; giữ quy tắc fact-checking."""

    if "quá dài" in validation_msg:
        return f"""LƯU Ý SỬA LẠI (BẮT BUỘC):
Lần trước full_script có {wc} từ — vượt tối đa {VALIDATE_MAX_WORDS} (mục tiêu {MIN_SCRIPT_WORDS}–{MAX_SCRIPT_WORDS}).
Viết LẠI toàn bộ JSON, rút gọn full_script còn {MIN_SCRIPT_WORDS}–{MAX_SCRIPT_WORDS} từ: giữ hook + 3–4 nhịp + CTA."""

    if "sao chép" in validation_msg.lower():
        return """LƯU Ý SỬA LẠI (BẮT BUỘC):
Lần trước sao chép >10 từ liên tiếp từ tóm tắt gốc.
Viết LẠI toàn bộ JSON, diễn đạt lại hoàn toàn bằng lời nói tự nhiên, không copy cụm từ dài từ nguồn."""

    if "Thiếu" in validation_msg or "rỗng" in validation_msg:
        return f"""LƯU Ý SỬA LẠI (BẮT BUỘC):
Lần trước thiếu trường bắt buộc ({validation_msg}).
Viết LẠI toàn bộ JSON đầy đủ hook, body, ending, full_script ({MIN_SCRIPT_WORDS}–{MAX_SCRIPT_WORDS} từ) và scenes."""

    return ""

def build_generate_content_config():
    """JSON-only, tắt AFC — SDK mới cảnh báo/lỗi nếu AFC chạy qua Models.generate_content."""
    from google.genai import types

    kwargs = {
        "response_mime_type": "application/json",
        "temperature": LLM_TEMPERATURE,
    }
    afc_cls = getattr(types, "AutomaticFunctionCallingConfig", None)
    if afc_cls is not None:
        kwargs["automatic_function_calling"] = afc_cls(disable=True)
    return types.GenerateContentConfig(**kwargs)


def parse_llm_json_text(response_text: str) -> dict:
    """Bóc JSON kịch bản từ phản hồi model (có thể bọc markdown)."""
    text = (response_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def generate_script_llm(
    candidate: dict,
    model_name: str,
    api_key: str,
    max_retries: int = 2,
    extra_instruction: str = "",
) -> dict:
    """
    Gọi Gemini API với cơ chế retry tối đa max_retries lần.
    Dùng Chat.send_message (không AFC trên Models.generate_content).
    """
    from google import genai

    client = genai.Client(api_key=api_key)
    prompt = build_prompt(candidate, extra_instruction=extra_instruction)
    config = build_generate_content_config()

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            print(f"Đang gọi LLM API ({model_name}) - Lần thử {attempt + 1}/{max_retries + 1}...")
            chat = client.chats.create(model=model_name, config=config)
            response = chat.send_message(prompt)
            response_text = (response.text or "").strip()
            if not response_text:
                raise ValueError("Gemini trả về nội dung rỗng")
            return parse_llm_json_text(response_text)

        except Exception as e:
            last_error = e
            print(f"⚠️ Lỗi ở lần thử {attempt + 1}: {e}")
            if attempt < max_retries:
                time.sleep(2)

    raise RuntimeError(f"Gọi LLM API thất bại sau {max_retries + 1} lần thử. Chi tiết: {last_error}")


def generate_script_with_validation(
    candidate: dict,
    model_name: str,
    api_key: str,
    *,
    api_max_retries: int = 2,
    validation_max_retries: int = 2,
) -> dict:
    """
    Gọi LLM sinh kịch bản và validate; tự retry khi lỗi độ dài / copy / thiếu trường.
    """
    extra_instruction = ""
    last_reason = "Kịch bản không đạt chuẩn chất lượng"

    for val_attempt in range(validation_max_retries + 1):
        script_raw = generate_script_llm(
            candidate,
            model_name,
            api_key,
            max_retries=api_max_retries,
            extra_instruction=extra_instruction,
        )
        is_valid, reason = validate_script(script_raw, candidate)
        if is_valid:
            normalize_post_meta(script_raw, candidate)
            if val_attempt > 0:
                wc = len(script_raw.get("full_script", "").split())
                print(f"✅ Kịch bản đạt chuẩn sau lần sửa {val_attempt + 1} ({wc} từ)")
            return script_raw

        last_reason = reason
        if val_attempt >= validation_max_retries:
            break

        retry_instruction = build_validation_retry_instruction(reason, script_raw)
        if not retry_instruction:
            break

        print(
            f"⚠️ Kịch bản chưa đạt ({reason}). "
            f"Đang gọi lại AI để sửa (lần {val_attempt + 2}/{validation_max_retries + 1})..."
        )
        extra_instruction = retry_instruction
        time.sleep(1)

    raise ValueError(f"Kịch bản AI không đạt chuẩn chất lượng: {last_reason}")


DEFAULT_HASHTAGS = ["#bantingiaoduc", "#giaoduc", "#tuyensinh", "#thpt"]
MAX_CAPTION_CHARS = 220


def normalize_hashtags(raw) -> list[str]:
    """Chuẩn hoá hashtag: có #, không khoảng trắng, tối đa 8 tag."""
    tags: list[str] = []
    if isinstance(raw, str):
        raw = re.split(r"[\s,;]+", raw)
    if not isinstance(raw, list):
        raw = []
    seen = set()
    for item in raw:
        t = str(item or "").strip()
        if not t:
            continue
        if not t.startswith("#"):
            t = "#" + t.lstrip("#")
        t = re.sub(r"\s+", "", t)
        key = t.lower()
        if key in seen or len(t) < 2:
            continue
        seen.add(key)
        tags.append(t)
        if len(tags) >= 8:
            break
    for required in ("#bantingiaoduc", "#giaoduc"):
        if required.lower() not in seen:
            tags.insert(0, required)
            seen.add(required.lower())
    if len(tags) < 3:
        for extra in DEFAULT_HASHTAGS:
            if extra.lower() not in seen:
                tags.append(extra)
                seen.add(extra.lower())
            if len(tags) >= 4:
                break
    return tags[:8]


def normalize_post_meta(script_data: dict, candidate: dict | None = None) -> dict:
    """Bù caption + hashtags nếu Gemini thiếu — không fail pipeline."""
    caption = str(script_data.get("post_caption") or "").strip()
    if not caption:
        hook = str(script_data.get("hook") or "").strip()
        src = ""
        if candidate:
            src = str(candidate.get("source") or "")
        src = src or str(script_data.get("source_name") or "")
        caption = hook
        if src and src.lower() not in caption.lower():
            caption = f"{hook} Nguồn: {src}.".strip()
    if len(caption) > MAX_CAPTION_CHARS:
        caption = caption[: MAX_CAPTION_CHARS - 1].rstrip() + "…"
    script_data["post_caption"] = caption
    script_data["hashtags"] = normalize_hashtags(script_data.get("hashtags"))
    return script_data


def validate_script(script_data: dict, original_summary_or_candidate: str = "") -> tuple[bool, str]:
    """
    Kiểm định chất lượng kịch bản theo đúng quy chuẩn:
    1. Đầy đủ các trường bắt buộc (hook, body, ending, full_script).
    2. Độ dài word_count trong khoảng [VALIDATE_MIN_WORDS, VALIDATE_MAX_WORDS] từ.
    3. Không sao chép >10 từ liên tiếp từ original_summary.
    """
    if isinstance(original_summary_or_candidate, dict):
        original_summary = original_summary_or_candidate.get("summary", "")
    else:
        original_summary = str(original_summary_or_candidate or "")

    required_fields = ["hook", "body", "ending", "full_script"]
    for field in required_fields:
        if not script_data.get(field) or not str(script_data.get(field)).strip():
            return False, f"Thiếu hoặc rỗng trường bắt buộc: '{field}'"

    full_script = script_data["full_script"].strip()
    words = full_script.split()
    word_count = len(words)

    if word_count < VALIDATE_MIN_WORDS:
        return False, f"Kịch bản quá ngắn ({word_count} từ < {VALIDATE_MIN_WORDS} từ yêu cầu)"
    if word_count > VALIDATE_MAX_WORDS:
        return False, f"Kịch bản quá dài ({word_count} từ > {VALIDATE_MAX_WORDS} từ yêu cầu)"

    # Check chống sao chép nguyên văn
    if original_summary and has_consecutive_overlap(full_script, original_summary, n=10):
        return False, "Phát hiện sao chép nguyên văn >10 từ liên tiếp từ nguồn tóm tắt"

    return True, "OK"

def main():
    print("=== Khởi chạy Milestone 4: AI Script Generation ===")

    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)

    if not api_key:
        print("\n❌ LỖI: Chưa cấu hình GEMINI_API_KEY trong file .env!")
        print("Vui lòng mở file .env và điền API Key: GEMINI_API_KEY=your_key")
        sys.exit(1)

    # 1. Chọn candidate
    candidate = select_candidate(CANDIDATES_FILE, PROCESSED_FILE)
    if not candidate:
        print("\nℹ️ Không còn tin tức mới để xử lý. Vui lòng chạy fetch_news.py để cập nhật tin mới.")
        sys.exit(0)

    print(f"\n📰 Đã chọn bài viết: [{candidate.get('source')}] {candidate.get('title')}")
    print(f"🔗 URL: {candidate.get('url')}")

    # 2. Gọi LLM sinh kịch bản (có retry khi validate fail)
    try:
        script_raw = generate_script_with_validation(candidate, model_name=model_name, api_key=api_key)
    except RuntimeError as e:
        print(f"\n❌ Dừng job do lỗi API: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n❌ {e}")
        sys.exit(1)

    # 4. Đóng gói payload đầu ra hoàn chỉnh
    full_script = script_raw["full_script"].strip()
    word_count = len(full_script.split())
    estimated_duration = round(word_count / 4.0, 1)

    output_payload = {
        "candidate_id": candidate.get("id"),
        "source_title": candidate.get("title"),
        "source_summary": candidate.get("summary", ""),
        "source_url": candidate.get("url"),
        "source_name": candidate.get("source"),
        "published_at": candidate.get("published_at", ""),
        "hook": script_raw.get("hook"),
        "body": script_raw.get("body"),
        "ending": script_raw.get("ending"),
        "full_script": full_script,
        "post_caption": script_raw.get("post_caption", ""),
        "hashtags": script_raw.get("hashtags", []),
        "word_count": word_count,
        "estimated_duration_sec": estimated_duration,
        "needs_review": True,
        "created_at": datetime.now().isoformat()
    }

    # 5. Lưu vào current_script.json
    save_script(output_payload, OUTPUT_SCRIPT_FILE)

    # 6. Đánh dấu đã xử lý vào processed.json
    save_processed_id(PROCESSED_FILE, candidate.get("id"))

    print(f"\n✅ ĐÃ TẠO KỊCH BẢN THÀNH CÔNG!")
    print(f"📄 File lưu: {OUTPUT_SCRIPT_FILE}")
    print(f"📊 Số từ: {word_count} từ (~{estimated_duration}s)")
    print(f"🔍 needs_review: {output_payload['needs_review']}")
    print(f"💡 Hook: {output_payload['hook']}")

def save_script(script_payload: dict, output_path: str = OUTPUT_SCRIPT_FILE):
    """Lưu kịch bản ra file JSON."""
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(script_payload, f, ensure_ascii=False, indent=2)

CURRENT_SCRIPT_FILE = OUTPUT_SCRIPT_FILE


if __name__ == "__main__":
    main()
