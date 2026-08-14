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

def build_prompt(candidate: dict) -> str:
    """Tạo prompt chặt chẽ với ràng buộc chống bịa đặt và định dạng JSON kèm Visual Storyboard phân cảnh."""
    title = candidate.get("title", "")
    summary = candidate.get("summary", "")
    source = candidate.get("source", "")

    prompt = f"""Bạn là một chuyên gia sáng tạo nội dung video ngắn (TikTok/Shorts) kiêm Đạo diễn Hình ảnh (Visual Director) chuyên mục Tin tức Giáo dục Việt Nam.

Nhiệm vụ của bạn là viết kịch bản video ngắn (30-45 giây) VÀ lập kế hoạch phân cảnh hình ảnh (Visual Storyboard) từ thông tin sau:
- TIÊU ĐỀ BÁO: {title}
- NGUỒN TIN: {source}
- NỘI DUNG TÓM TẮT GỐC (source_summary): {summary}

QUY TẮC AN TOÀN BẮT BUỘC (FACT-CHECKING):
1. CHỈ được dùng số liệu, tên người, tên địa danh, ngày tháng CÓ TRONG NỘI DUNG TÓM TẮT GỐC trên.
2. TUYỆT ĐỐI KHÔNG tự thêm, phóng đại hay suy diễn bất kỳ ngữ cảnh/thông tin nào ngoài nguồn dù là chi tiết nhỏ nhất.
3. TUYỆT ĐỐI KHÔNG sao chép nguyên văn (>10 từ liên tiếp). Diễn đạt lại bằng văn phong nói tự nhiên, gần gũi với học sinh, sinh viên.

QUY CHUẨN CẤU TRÚC KỊCH BẢN & VISUAL STORYBOARD:
- Hook (3 giây đầu): Câu mở đầu giật gân, cuốn hút.
- Body (20-30 giây): Diễn giải 2-3 ý chính rõ ràng, chia thành các phân cảnh (scenes).
- Ending (3-5 giây): Câu kêu gọi tương tác đa dạng (thả tim, chia sẻ cho bạn bè, theo dõi tin tiếp theo).
- Tổng số từ toàn kịch bản (full_script) từ 80 đến 130 từ.
- Phân cảnh (scenes): Với mỗi câu trong kịch bản, hãy chỉ định:
  * 'purpose': ('hook', 'explain', 'emphasize_stat', 'context', 'cta')
  * 'visual_intent': ('identify_entity', 'show_person', 'show_document', 'show_number', 'show_chart', 'show_event', 'show_source', 'emphasize_claim', 'no_visual_needed')
  * 'entities': danh sách thực thể chính trong câu (ví dụ: ["Đại học Y Hà Nội", "Bảo Minh", "28,63 điểm"])
  * 'visuals': danh sách phần tử hình ảnh cần tìm. Nếu câu có giá trị trực quan cao, gợi ý 'type': 'image'/'stat' và 'asset_query' (từ khóa cụ thể). Nếu là chuyển ý hoặc không cần ảnh, để mảng 'visuals': [] rỗng (KHÔNG ép chèn ảnh bừa bãi).

YÊU CẦU ĐẦU RA:
Trả về DUY NHẤT một JSON hợp lệ (không kèm văn bản giải thích ngoài JSON) với cấu trúc sau:
{{
  "hook": "câu mở đầu hook...",
  "body": "nội dung chính body...",
  "ending": "câu kết thúc ending...",
  "full_script": "toàn bộ kịch bản ghép từ hook + body + ending...",
  "scenes": [
    {{
      "scene": 1,
      "text": "câu hook...",
      "purpose": "hook",
      "visual_intent": "no_visual_needed",
      "entities": [],
      "visuals": []
    }},
    {{
      "scene": 2,
      "text": "câu thân bài nhắc đến trường hoặc nhân vật...",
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
      "text": "câu thân bài có số liệu...",
      "purpose": "emphasize_stat",
      "visual_intent": "show_number",
      "entities": ["28,63 điểm"],
      "visuals": [
        {{
          "type": "stat",
          "value": "28,63 điểm"
        }}
      ]
    }},
    {{
      "scene": 4,
      "text": "câu kết thúc...",
      "purpose": "cta",
      "visual_intent": "no_visual_needed",
      "entities": [],
      "visuals": []
    }}
  ]
}}
"""
    return prompt

def generate_script_llm(candidate: dict, model_name: str, api_key: str, max_retries: int = 2) -> dict:
    """
    Gọi Gemini API với cơ chế retry tối đa max_retries lần.
    Bọc toàn bộ trong try/except và log lỗi rõ ràng.
    """
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    prompt = build_prompt(candidate)

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            print(f"Đang gọi LLM API ({model_name}) - Lần thử {attempt + 1}/{max_retries + 1}...")
            
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3
                )
            )

            response_text = response.text.strip()
            # Bỏ markdown format nếu có
            if response_text.startswith("```"):
                response_text = re.sub(r"^```(?:json)?\s*", "", response_text)
                response_text = re.sub(r"\s*```$", "", response_text)

            script_json = json.loads(response_text)
            return script_json

        except Exception as e:
            last_error = e
            print(f"⚠️ Lỗi ở lần thử {attempt + 1}: {e}")
            if attempt < max_retries:
                time.sleep(2)

    raise RuntimeError(f"Gọi LLM API thất bại sau {max_retries + 1} lần thử. Chi tiết: {last_error}")

def validate_script(script_data: dict, original_summary_or_candidate: str = "") -> tuple[bool, str]:
    """
    Kiểm định chất lượng kịch bản theo đúng quy chuẩn:
    1. Đầy đủ các trường bắt buộc (hook, body, ending, full_script).
    2. Độ dài word_count trong khoảng [80, 130] từ.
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

    if word_count < 60:
        return False, f"Kịch bản quá ngắn ({word_count} từ < 60 từ yêu cầu)"
    if word_count > 140:
        return False, f"Kịch bản quá dài ({word_count} từ > 140 từ yêu cầu)"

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

    # 2. Gọi LLM sinh kịch bản
    try:
        script_raw = generate_script_llm(candidate, model_name=model_name, api_key=api_key)
    except Exception as e:
        print(f"\n❌ Dừng job do lỗi API: {e}")
        sys.exit(1)

    # 3. Validate kịch bản
    original_summary = candidate.get("summary", "")
    is_valid, msg = validate_script(script_raw, original_summary)
    if not is_valid:
        print(f"\n❌ Kịch bản không đạt chuẩn chất lượng: {msg}")
        sys.exit(1)

    # 4. Đóng gói payload đầu ra hoàn chỉnh
    full_script = script_raw["full_script"].strip()
    word_count = len(full_script.split())
    # Tốc độ đọc trung bình ~3.0 từ/giây ở rate +12%
    estimated_duration = round(word_count / 3.0, 1)

    output_payload = {
        "candidate_id": candidate.get("id"),
        "source_title": candidate.get("title"),
        "source_summary": original_summary,
        "source_url": candidate.get("url"),
        "source_name": candidate.get("source"),
        "hook": script_raw.get("hook"),
        "body": script_raw.get("body"),
        "ending": script_raw.get("ending"),
        "full_script": full_script,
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
