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
DEFAULT_RUN_TIMES = ("10:00", "15:00", "20:00")
DEFAULT_TIME_ARG = ",".join(DEFAULT_RUN_TIMES)

class SchedulerManager:
    """Quản lý Windows Task Scheduler tự động hóa sản xuất video hàng ngày."""

    @staticmethod
    def parse_run_times(time_str: str | None) -> tuple[list[str], str]:
        """Tách 'HH:MM' hoặc 'HH:MM,HH:MM,...'. Trả (danh sách, thông báo lỗi)."""
        raw = (time_str or DEFAULT_TIME_ARG).strip()
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if not parts:
            return [], "Thiếu giờ chạy (ví dụ 10:00,15:00,20:00)."
        times = []
        for p in parts:
            if not re.match(r"^\d{2}:\d{2}$", p):
                return [], f"Định dạng thời gian không hợp lệ: '{p}' (yêu cầu HH:MM, ví dụ 10:00)."
            hour, minute = int(p[:2]), int(p[3:])
            if hour > 23 or minute > 59:
                return [], f"Giờ không hợp lệ: '{p}'."
            times.append(p)
        return times, ""

    @staticmethod
    def build_task_xml(times=None) -> str:
        """XML Task Scheduler: 1 hoặc nhiều mốc mỗi ngày; chạy khi pin, đánh thức máy, bù lịch nếu lỡ giờ."""
        if isinstance(times, str):
            parsed, err = SchedulerManager.parse_run_times(times)
            if err:
                raise ValueError(err)
            times = parsed
        times = list(times) if times else list(DEFAULT_RUN_TIMES)
        now = datetime.now()
        trigger_blocks = []
        for time_str in times:
            hour, minute = time_str.split(":")
            start = now.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
            start_boundary = start.strftime("%Y-%m-%dT%H:%M:%S")
            trigger_blocks.append(
                f"""    <CalendarTrigger>
      <StartBoundary>{start_boundary}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>"""
            )
        triggers_xml = "\n".join(trigger_blocks)
        cmd = os.path.abspath(BAT_RUNNER)
        workdir = os.path.abspath(BASE_DIR)

        def xml_escape(value: str) -> str:
            return (
                value.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )

        slots = ", ".join(times)
        return f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>AI Short Video Factory — cào tin giáo dục và render 1 video/lần vào pending_review ({slots})</Description>
  </RegistrationInfo>
  <Triggers>
{triggers_xml}
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>true</WakeToRun>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>C:/Windows/System32/cmd.exe</Command>
      <Arguments>/c "{xml_escape(cmd)}"</Arguments>
      <WorkingDirectory>{xml_escape(workdir)}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
'''

    @staticmethod
    def setup_task(time_str: str = DEFAULT_TIME_ARG) -> tuple[bool, str]:
        """Đăng ký lịch chạy hàng ngày vào Windows Task Scheduler."""
        times, err = SchedulerManager.parse_run_times(time_str)
        if err:
            return False, err

        if not os.path.exists(BAT_RUNNER):
            return False, f"Không tìm thấy file runner tại: {BAT_RUNNER}"

        os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)
        xml_path = os.path.join(BASE_DIR, "data", "daily_task.xml")
        xml_body = SchedulerManager.build_task_xml(times)
        with open(xml_path, "w", encoding="utf-16") as f:
            f.write(xml_body)

        cmd = ["schtasks", "/Create", "/TN", TASK_NAME, "/XML", xml_path, "/F"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode == 0:
                slots = ", ".join(times)
                msg = (
                    f"Đã đăng ký Task '{TASK_NAME}' lúc {slots} hàng ngày "
                    "(cho phép pin, đánh thức máy, bù lịch nếu lỡ giờ)."
                )
                return True, msg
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
    setup_parser.add_argument(
        "--time",
        type=str,
        default=DEFAULT_TIME_ARG,
        help="Giờ chạy HH:MM hoặc nhiều mốc cách nhau bởi dấu phẩy (mặc định: 10:00,15:00,20:00)",
    )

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
            print("👉 Để cài đặt lịch 10:00, 15:00, 20:00 hàng ngày, gõ:")
            print("   python scheduler.py setup")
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
