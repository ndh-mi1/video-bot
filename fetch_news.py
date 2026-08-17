import os
import sys
import json
import hashlib
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime

# Force UTF-8 for Windows console
sys.stdout.reconfigure(encoding='utf-8')

# Các nguồn RSS chuyên mục Giáo dục (chỉ giáo dục — không GitHub/chuyện lạ)
RSS_SOURCES = [
    {"name": "VNExpress", "url": "https://vnexpress.net/rss/giao-duc.rss"},
    {"name": "Tuổi Trẻ", "url": "https://tuoitre.vn/rss/giao-duc.rss"},
    {"name": "Dân Trí", "url": "https://dantri.com.vn/rss/giao-duc-huong-nghiep.rss"},
    {"name": "Thanh Niên", "url": "https://thanhnien.vn/rss/giao-duc.rss"},
    {"name": "Vietnamnet", "url": "https://vietnamnet.vn/rss/giao-duc.rss"},
    {"name": "Tiền Phong", "url": "https://www.tienphong.vn/rss/giao-duc-11.rss"},
    {"name": "Người Lao Động", "url": "https://nld.com.vn/giao-duc.rss"},
    {"name": "Giáo dục Việt Nam", "url": "https://giaoduc.net.vn/rss.rss"},
]

DATA_DIR = "data"
OUTPUT_FILE = os.path.join(DATA_DIR, "candidates.json")

def clean_html(raw_html):
    """Sử dụng BeautifulSoup để loại bỏ thẻ HTML, lấy plain text sạch."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    # Trả về text thuần, thay thế các thẻ bằng khoảng trắng
    text = soup.get_text(separator=" ", strip=True)
    return text

def generate_id(url):
    """Tạo ID duy nhất dựa trên URL bài báo."""
    return hashlib.md5(url.encode('utf-8')).hexdigest()

def fetch_and_normalize():
    candidates = []
    seen_ids = set()

    for source in RSS_SOURCES:
        print(f"Đang crawl nguồn: {source['name']} ({source['url']})")
        try:
            feed = feedparser.parse(source['url'])
        except Exception as exc:
            print(f"⚠️ Bỏ qua {source['name']}: {exc}")
            continue
        if not getattr(feed, "entries", None):
            print(f"⚠️ {source['name']} không có bài (feed rỗng hoặc lỗi).")
            continue

        for entry in feed.entries[:15]:
            article_url = (entry.get("link") or "").strip()
            if not article_url:
                continue
            cand_id = generate_id(article_url)
            if cand_id in seen_ids:
                continue

            raw_summary = entry.get('summary', '') or entry.get('description', '')
            clean_summary = clean_html(raw_summary)
            if not clean_summary or len(clean_summary) < 20:
                continue

            published_at = entry.get('published') or entry.get('updated') or datetime.now().isoformat()

            candidate = {
                "id": cand_id,
                "title": entry.get("title") or "",
                "summary": clean_summary,
                "url": article_url,
                "source": source['name'],
                "published_at": published_at,
                "crawled_at": datetime.now().isoformat()
            }
            if not candidate["title"]:
                continue
            seen_ids.add(cand_id)
            candidates.append(candidate)

    return candidates

def save_candidates(candidates, output_file=OUTPUT_FILE):
    out_dir = os.path.dirname(output_file)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
        
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(candidates, f, ensure_ascii=False, indent=4)
    print(f"\n✅ Đã lưu {len(candidates)} bài báo giáo dục vào {output_file}")

# Alias tiện dụng cho orchestrator
fetch_all_news = fetch_and_normalize

def main():
    print("=== Khởi chạy Milestone 3: Content Source ===")
    candidates = fetch_and_normalize()
    save_candidates(candidates)

if __name__ == "__main__":
    main()

