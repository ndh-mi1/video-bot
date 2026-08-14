import os
import sys
import json
import shutil
import threading
import subprocess
import webbrowser
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime

# Đảm bảo UTF-8 cho Windows console
sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
PENDING_DIR = os.path.join(OUTPUT_DIR, "pending_review")
APPROVED_DIR = os.path.join(OUTPUT_DIR, "approved")
REJECTED_DIR = os.path.join(OUTPUT_DIR, "rejected")

for d in [PENDING_DIR, APPROVED_DIR, REJECTED_DIR]:
    os.makedirs(d, exist_ok=True)

# State theo dõi tiến trình tạo video ngầm
gen_state = {
    "is_running": False,
    "started_at": None,
    "last_result": None,
    "last_error": None
}
gen_lock = threading.Lock()

class ReviewManager:
    """Quản lý các thao tác duyệt và chuyển đổi trạng thái thư mục video."""
    
    @staticmethod
    def _scan_dir(dir_path: str, status_label: str) -> list[dict]:
        items = []
        if not os.path.exists(dir_path):
            return items

        with os.scandir(dir_path) as entries:
            for entry in entries:
                if entry.is_dir():
                    folder_name = entry.name
                    script_path = os.path.join(entry.path, "script.json")
                    video_path = os.path.join(entry.path, "video.mp4")

                    item_info = {
                        "id": folder_name,
                        "status": status_label,
                        "folder_path": entry.path,
                        "has_video": os.path.exists(video_path),
                        "created_at": None,
                        "title": folder_name,
                        "source": "Tin tức",
                        "url": None,
                        "hook": "",
                        "body": "",
                        "ending": "",
                        "source_summary": "",
                        "word_count": 0,
                        "estimated_duration_sec": 0,
                        "review_status": status_label,
                        "needs_review": (status_label == "pending")
                    }

                    if os.path.exists(script_path):
                        try:
                            with open(script_path, "r", encoding="utf-8") as f:
                                sdata = json.load(f)
                            item_info.update({
                                "title": sdata.get("source_title", folder_name),
                                "source": sdata.get("source_name", "Tin tức"),
                                "url": sdata.get("source_url"),
                                "hook": sdata.get("hook", ""),
                                "body": sdata.get("body", ""),
                                "ending": sdata.get("ending", ""),
                                "source_summary": sdata.get("source_summary", ""),
                                "word_count": sdata.get("word_count", 0),
                                "estimated_duration_sec": sdata.get("estimated_duration_sec", 0),
                                "created_at": sdata.get("created_at"),
                                "review_status": sdata.get("review_status", status_label),
                                "reviewed_at": sdata.get("reviewed_at"),
                                "reviewer_note": sdata.get("reviewer_note"),
                                "rejection_reason": sdata.get("rejection_reason"),
                                "visual_storyboard": sdata.get("visual_storyboard"),
                                "scenes": sdata.get("scenes")
                            })
                        except Exception as e:
                            print(f"Lỗi đọc {script_path}: {e}")

                    items.append(item_info)

        # Sắp xếp mới nhất lên đầu theo tên folder timestamp
        items.sort(key=lambda x: x["id"], reverse=True)
        return items

    @classmethod
    def get_all_items(cls) -> dict:
        pending = cls._scan_dir(PENDING_DIR, "pending")
        approved = cls._scan_dir(APPROVED_DIR, "approved")
        rejected = cls._scan_dir(REJECTED_DIR, "rejected")

        return {
            "counts": {
                "pending": len(pending),
                "approved": len(approved),
                "rejected": len(rejected)
            },
            "items": pending + approved + rejected
        }

    @classmethod
    def find_item_folder(cls, item_id: str, search_dir: str = PENDING_DIR) -> str | None:
        """Tìm folder trong search_dir theo ID chính xác hoặc khớp tiền tố/hậu tố."""
        if not os.path.exists(search_dir):
            return None

        # Khớp chính xác
        exact = os.path.join(search_dir, item_id)
        if os.path.exists(exact) and os.path.isdir(exact):
            return exact

        # Khớp mờ (fuzzy)
        with os.scandir(search_dir) as entries:
            for entry in entries:
                if entry.is_dir() and item_id in entry.name:
                    return entry.path

        return None

    @classmethod
    def approve_item(cls, item_id: str, note: str = "") -> tuple[bool, str]:
        src_folder = cls.find_item_folder(item_id, PENDING_DIR)
        if not src_folder:
            return False, f"Không tìm thấy video '{item_id}' trong hàng chờ duyệt."

        folder_name = os.path.basename(src_folder)
        dst_folder = os.path.join(APPROVED_DIR, folder_name)

        # Cập nhật script.json
        script_path = os.path.join(src_folder, "script.json")
        if os.path.exists(script_path):
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                sdata["review_status"] = "approved"
                sdata["needs_review"] = False
                sdata["reviewed_at"] = datetime.now().isoformat()
                if note:
                    sdata["reviewer_note"] = note
                with open(script_path, "w", encoding="utf-8") as f:
                    json.dump(sdata, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Lỗi cập nhật metadata: {e}")

        try:
            if os.path.exists(dst_folder):
                shutil.rmtree(dst_folder)
            shutil.move(src_folder, dst_folder)
            print(f"✅ Đã phê duyệt: {folder_name} -> {dst_folder}")
            return True, "Duyệt thành công."
        except Exception as e:
            return False, f"Lỗi di chuyển file: {e}"

    @classmethod
    def reject_item(cls, item_id: str, reason: str = "") -> tuple[bool, str]:
        src_folder = cls.find_item_folder(item_id, PENDING_DIR)
        if not src_folder:
            return False, f"Không tìm thấy video '{item_id}' trong hàng chờ duyệt."

        folder_name = os.path.basename(src_folder)
        dst_folder = os.path.join(REJECTED_DIR, folder_name)

        # Cập nhật script.json
        script_path = os.path.join(src_folder, "script.json")
        if os.path.exists(script_path):
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                sdata["review_status"] = "rejected"
                sdata["needs_review"] = False
                sdata["reviewed_at"] = datetime.now().isoformat()
                if reason:
                    sdata["rejection_reason"] = reason
                with open(script_path, "w", encoding="utf-8") as f:
                    json.dump(sdata, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Lỗi cập nhật metadata: {e}")

        try:
            if os.path.exists(dst_folder):
                shutil.rmtree(dst_folder)
            shutil.move(src_folder, dst_folder)
            print(f"🔴 Đã từ chối: {folder_name} -> {dst_folder}")
            return True, "Từ chối thành công."
        except Exception as e:
            return False, f"Lỗi di chuyển file: {e}"

def background_generate_worker():
    """Chạy main.py trong background thread."""
    global gen_state
    with gen_lock:
        gen_state["is_running"] = True
        gen_state["started_at"] = datetime.now().isoformat()
        gen_state["last_result"] = None
        gen_state["last_error"] = None

    try:
        print("\n⚡ [API Generate] Bắt đầu chạy main.py tạo video mới...")
        cmd = [sys.executable, "main.py"]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, cwd=BASE_DIR)
        
        with gen_lock:
            gen_state["is_running"] = False
            if res.returncode == 0:
                gen_state["last_result"] = "success"
                print("🎉 [API Generate] Tạo video mới thành công!")
            else:
                gen_state["last_result"] = "error"
                gen_state["last_error"] = res.stderr or res.stdout
                print(f"❌ [API Generate] Lỗi khi tạo video: {gen_state['last_error']}")
    except Exception as e:
        with gen_lock:
            gen_state["is_running"] = False
            gen_state["last_result"] = "error"
            gen_state["last_error"] = str(e)
            print(f"❌ [API Generate] Ngoại lệ: {e}")

class ReviewRequestHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler phục vụ Web App và Streaming Media."""

    def log_message(self, format, *args):
        # Giảm bớt log rác polling trên console
        if args and isinstance(args[0], str):
            if "/api/generate/status" in args[0] or "/api/items" in args[0]:
                return
        super().log_message(format, *args)

    def _send_json(self, data: dict, status_code: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1. API: Lấy danh sách items
        if path == "/api/items":
            data = ReviewManager.get_all_items()
            self._send_json(data)
            return

        # 2. API: Lấy trạng thái generate
        if path == "/api/generate/status":
            with gen_lock:
                self._send_json(gen_state)
            return

        # 3. Media Streaming: /media/<status>/<id>/<filename>
        if path.startswith("/media/"):
            self._serve_media(path[len("/media/"):])
            return

        # 4. Static Files
        if path == "/" or path == "/index.html":
            self._serve_static_file(os.path.join(WEB_DIR, "index.html"), "text/html; charset=utf-8")
            return
        elif path == "/style.css":
            self._serve_static_file(os.path.join(WEB_DIR, "style.css"), "text/css; charset=utf-8")
            return
        elif path == "/app.js":
            self._serve_static_file(os.path.join(WEB_DIR, "app.js"), "application/javascript; charset=utf-8")
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # Đọc request body JSON
        content_length = int(self.headers.get("Content-Length", 0))
        body_data = {}
        if content_length > 0:
            raw_body = self.rfile.read(content_length).decode("utf-8")
            try:
                body_data = json.loads(raw_body)
            except Exception:
                pass

        # API: Approve
        if path.startswith("/api/items/") and path.endswith("/approve"):
            parts = path.split("/")
            item_id = parts[3]
            note = body_data.get("note", "")
            success, msg = ReviewManager.approve_item(item_id, note)
            if success:
                self._send_json({"success": True, "message": msg})
            else:
                self._send_json({"error": msg}, 400)
            return

        # API: Reject
        if path.startswith("/api/items/") and path.endswith("/reject"):
            parts = path.split("/")
            item_id = parts[3]
            reason = body_data.get("reason", "")
            success, msg = ReviewManager.reject_item(item_id, reason)
            if success:
                self._send_json({"success": True, "message": msg})
            else:
                self._send_json({"error": msg}, 400)
            return

        # API: Kích hoạt tạo video mới
        if path == "/api/generate":
            with gen_lock:
                if gen_state["is_running"]:
                    self._send_json({"error": "Tiến trình tạo video đang chạy. Vui lòng chờ."}, 409)
                    return
            t = threading.Thread(target=background_generate_worker, daemon=True)
            t.start()
            self._send_json({"success": True, "message": "Đã khởi động tiến trình tạo video mới."})
            return

        self.send_error(404, "Not Found")

    def _serve_static_file(self, file_path: str, content_type: str):
        if not os.path.exists(file_path):
            self.send_error(404, "Static file not found")
            return
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Error reading file: {e}")

    def _serve_media(self, relative_path: str):
        """Phục vụ file media với hỗ trợ HTTP Range 206 để tua video mượt mà."""
        rel_path_unquoted = unquote(relative_path)
        parts = rel_path_unquoted.split("/", 2)
        if len(parts) < 3:
            self.send_error(400, "Bad media path format")
            return

        status_type, item_id, file_name = parts
        dir_map = {
            "pending": PENDING_DIR,
            "approved": APPROVED_DIR,
            "rejected": REJECTED_DIR
        }
        base_target_dir = dir_map.get(status_type, PENDING_DIR)
        
        target_folder = ReviewManager.find_item_folder(item_id, base_target_dir)
        if not target_folder:
            self.send_error(404, "Item folder not found")
            return

        target_file = os.path.join(target_folder, file_name)
        if not os.path.exists(target_file):
            self.send_error(404, f"File '{file_name}' not found")
            return

        file_size = os.path.getsize(target_file)
        content_type = "application/octet-stream"
        if file_name.endswith(".mp4"):
            content_type = "video/mp4"
        elif file_name.endswith(".mp3"):
            content_type = "audio/mpeg"
        elif file_name.endswith(".m4a"):
            content_type = "audio/mp4"
        elif file_name.endswith(".json"):
            content_type = "application/json; charset=utf-8"
        elif file_name.endswith(".ass") or file_name.endswith(".txt"):
            content_type = "text/plain; charset=utf-8"

        range_header = self.headers.get("Range")
        if range_header:
            # Parse Range: bytes=start-end
            try:
                bytes_range = range_header.strip().replace("bytes=", "").split("-")
                start = int(bytes_range[0]) if bytes_range[0] else 0
                end = int(bytes_range[1]) if len(bytes_range) > 1 and bytes_range[1] else file_size - 1
                end = min(end, file_size - 1)
                chunk_len = end - start + 1

                self.send_response(206)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(chunk_len))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()

                with open(target_file, "rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(chunk_len))
            except Exception as e:
                self.send_error(500, f"Range streaming error: {e}")
        else:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(file_size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with open(target_file, "rb") as f:
                shutil.copyfileobj(f, self.wfile)

def start_server(port: int = 5000, open_browser: bool = True):
    server_address = ("", port)
    httpd = HTTPServer(server_address, ReviewRequestHandler)
    url = f"http://localhost:{port}"
    
    print("=" * 60)
    print(f"🎬 AI SHORT VIDEO FACTORY — REVIEW STUDIO ĐANG CHẠY!")
    print(f"🌐 Địa chỉ truy cập: {url}")
    print("=" * 60)
    print("💡 Nhấn Ctrl + C trong terminal để dừng máy chủ.")
    
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Đang dừng Review Studio...")
        httpd.server_close()

def main():
    parser = argparse.ArgumentParser(description="AI Short Video Factory — Review Studio Web Server")
    parser.add_argument("--port", type=int, default=5000, help="Cổng máy chủ (mặc định: 5000)")
    parser.add_argument("--no-open", action="store_true", help="Không tự động mở trình duyệt")
    args = parser.parse_args()

    start_server(port=args.port, open_browser=not args.no_open)

if __name__ == "__main__":
    main()
