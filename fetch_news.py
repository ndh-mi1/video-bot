import os
import sys
import json
import hashlib
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime

# Force UTF-8 for Windows console
sys.stdout.reconfigure(encoding='utf-8')

# Các nguồn RSS chuyên mục Giáo dục
RSS_SOURCES = [
    {"name": "VNExpress", "url": "https://vnexpress.net/rss/giao-duc.rss"},
    {"name": "Tuổi Trẻ", "url": "https://tuoitre.vn/rss/giao-duc.rss"},
    {"name": "Dân Trí", "url": "https://dantri.com.vn/rss/giao-duc-huong-nghiep.rss"}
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
    
    for source in RSS_SOURCES:
        print(f"Đang crawl nguồn: {source['name']} ({source['url']})")
        feed = feedparser.parse(source['url'])
        
        # Lấy tối đa 10 bài mới nhất mỗi nguồn để tránh file JSON quá lớn
        for entry in feed.entries[:10]:
            article_url = entry.link
            
            # Xử lý phần mô tả (summary/description)
            # Dân trí/Tuổi trẻ thường nhúng thẻ <a>, <img> vào summary
            raw_summary = entry.get('summary', '') or entry.get('description', '')
            clean_summary = clean_html(raw_summary)
            
            # Bỏ qua các tin rác không có nội dung
            if not clean_summary or len(clean_summary) < 20:
                continue
                
            published_at = entry.get('published', '')
            
            candidate = {
                "id": generate_id(article_url),
                "title": entry.title,
                "summary": clean_summary,
                "url": article_url,
                "source": source['name'],
                "published_at": published_at,
                "crawled_at": datetime.now().isoformat()
            }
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

