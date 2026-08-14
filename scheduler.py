import os
import sys
import subprocess
import argparse
import re
from datetime import datetime

# Đảm bảo in UTF-8 không lỗi trên Windows console
sys.stdout.reconfigure(encoding='utf-8')

TASK_NAME = "AIVideoFactory_Daily"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BAT_RUNNER = os.path.join(BASE_DIR, "run_daily.bat")
LOG_FILE = os.path.join(BASE_DIR, "logs", "daily_runner.log")

class SchedulerManager:
    """Quản lý Windows Task Scheduler tự động hóa sản xuất video hàng ngày."""

    @staticmethod
    def setup_task(time_str: str = "07:00") -> tuple[bool, str]:
        """Đăng ký lịch chạy hàng ngày vào Windows Task Scheduler."""
        if not re.match(r"^\d{2}:\d{2}$", time_str):
            return False, f"Định dạng thời gian không hợp lệ: '{time_str}' (yêu cầu dạng HH:MM, ví dụ 07:00)."

        if not os.path.exists(BAT_RUNNER):
            return False, f"Không tìm thấy file runner tại: {BAT_RUNNER}"

        cmd = [
            "schtasks", "/Create",
            "/SC", "DAILY",
            "/TN", TASK_NAME,
            "/TR", f'"{BAT_RUNNER}"',
            "/ST", time_str,
            "/F"
        ]

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode == 0:
                msg = f"Đã đăng ký thành công Task '{TASK_NAME}' chạy vào lúc {time_str} hàng ngày."
                return True, msg
            else:
                return False, res.stderr or res.stdout
        except Exception as e:
            return False, str(e)

    @staticmethod
    def remove_task() -> tuple[bool, str]:
        """Hủy bỏ Task khỏi Windows Task Scheduler."""
        cmd = ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode == 0:
                return True, f"Đã xóa thành công Task '{TASK_NAME}' khỏi Task Scheduler."
            else:
                return False, res.stderr or res.stdout
        except Exception as e:
            return False, str(e)

    @staticmethod
    def get_status() -> dict:
        """Kiểm tra thông tin chi tiết lịch trình của Task."""
        info = {
            "is_installed": False,
            "task_name": TASK_NAME,
            "next_run_time": None,
            "last_run_time": None,
            "last_result": None,
            "status": "Chưa cài đặt",
            "raw_output": ""
        }

        cmd = ["schtasks", "/Query", "/TN", TASK_NAME, "/FO", "LIST", "/V"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            info["raw_output"] = res.stdout or res.stderr
            if res.returncode == 0:
                info["is_installed"] = True
                
                # Parse các trường từ output LIST
                for line in res.stdout.splitlines():
                    line_clean = line.strip()
                    if ":" in line_clean:
                        k, v = line_clean.split(":", 1)
                        k = k.strip().lower()
                        v = v.strip()
                        if "next run time" in k or "thời gian chạy tiếp theo" in k:
                            info["next_run_time"] = v
                        elif "last run time" in k or "thời gian chạy lần cuối" in k:
                            info["last_run_time"] = v
                        elif "last result" in k or "kết quả lần cuối" in k:
                            info["last_result"] = v
                        elif "status" in k or "trạng thái" in k:
                            info["status"] = v
            else:
                info["status"] = "Chưa đăng ký trong Windows Task Scheduler"
        except Exception as e:
            info["status"] = f"Lỗi truy vấn: {e}"

        return info

    @staticmethod
    def run_now() -> int:
        """Kích hoạt chạy runner ngay lập tức."""
        print(f"🚀 Đang chạy Daily Runner: {BAT_RUNNER}...")
        if not os.path.exists(BAT_RUNNER):
            print(f"❌ Lỗi: File {BAT_RUNNER} không tồn tại!")
            return 1

        res = subprocess.run([BAT_RUNNER], cwd=BASE_DIR)
        return res.returncode

def main():
    parser = argparse.ArgumentParser(description="AI Short Video Factory — Windows Task Scheduler Manager")
    subparsers = parser.add_subparsers(dest="command", help="Lệnh quản lý")

    # Lệnh status
    subparsers.add_parser("status", help="Xem trạng thái lịch chạy Task Scheduler")

    # Lệnh setup
    setup_parser = subparsers.add_parser("setup", help="Đăng ký lịch chạy tự động hàng ngày")
    setup_parser.add_argument("--time", type=str, default="07:00", help="Giờ chạy hàng ngày (định dạng HH:MM, mặc định: 07:00)")

    # Lệnh remove
    subparsers.add_parser("remove", help="Hủy bỏ lịch chạy tự động")

    # Lệnh run-now
    subparsers.add_parser("run-now", help="Chạy thử nghiệm job ngay lập tức")

    args = parser.parse_args()

    if not args.command or args.command == "status":
        status_info = SchedulerManager.get_status()
        print("=" * 60)
        print("📅 TRẠNG THÁI WINDOWS TASK SCHEDULER — DAILY AUTOMATION")
        print("=" * 60)
        print(f"📌 Tên Task:            {status_info['task_name']}")
        print(f"⚡ Trạng thái:          {'✅ ĐÃ CÀI ĐẶT' if status_info['is_installed'] else '⚪ CHƯA CÀI ĐẶT'}")
        if status_info["is_installed"]:
            print(f"⏰ Lần chạy tiếp theo:  {status_info.get('next_run_time') or 'N/A'}")
            print(f"🕒 Lần chạy gần nhất:   {status_info.get('last_run_time') or 'N/A'}")
            print(f"📊 Kết quả gần nhất:    {status_info.get('last_result') or 'N/A'}")
        print("=" * 60)
        if not status_info["is_installed"]:
            print("👉 Để cài đặt lịch chạy tự động lúc 07:00 sáng, gõ:")
            print("   python scheduler.py setup --time 07:00")
            print("=" * 60)

    elif args.command == "setup":
        success, msg = SchedulerManager.setup_task(args.time)
        if success:
            print(f"✅ {msg}")
        else:
            print(f"❌ Lỗi thiết lập: {msg}")

    elif args.command == "remove":
        success, msg = SchedulerManager.remove_task()
        if success:
            print(f"✅ {msg}")
        else:
            print(f"❌ Lỗi hủy task: {msg}")

    elif args.command == "run-now":
        code = SchedulerManager.run_now()
        if code == 0:
            print("\n🎉 Chạy Daily Job thành công!")
        else:
            print(f"\n❌ Daily Job kết thúc với mã lỗi: {code}")

if __name__ == "__main__":
    main()
