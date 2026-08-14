import unittest
import os
import subprocess
from unittest.mock import patch, MagicMock
from scheduler import SchedulerManager, TASK_NAME, BAT_RUNNER, BASE_DIR

class TestScheduler(unittest.TestCase):

    def test_run_daily_scripts_exist(self):
        """Kiểm tra file run_daily.bat và run_daily.ps1 tồn tại và chứa lệnh --force-crawl."""
        bat_path = os.path.join(BASE_DIR, "run_daily.bat")
        ps1_path = os.path.join(BASE_DIR, "run_daily.ps1")

        self.assertTrue(os.path.exists(bat_path), "run_daily.bat không tồn tại")
        self.assertTrue(os.path.exists(ps1_path), "run_daily.ps1 không tồn tại")

        with open(bat_path, "r", encoding="utf-8") as f:
            content_bat = f.read()
            self.assertIn("main.py --force-crawl", content_bat)

        with open(ps1_path, "r", encoding="utf-8") as f:
            content_ps1 = f.read()
            self.assertIn("main.py --force-crawl", content_ps1)

    def test_setup_invalid_time_format(self):
        """Kiểm tra setup_task từ chối định dạng thời gian sai."""
        success, msg = SchedulerManager.setup_task("7:00am")
        self.assertFalse(success)
        self.assertIn("Định dạng thời gian không hợp lệ", msg)

        success2, msg2 = SchedulerManager.setup_task("invalid_time")
        self.assertFalse(success2)

    def test_setup_task_schtasks_call(self):
        """Kiểm tra setup_task gọi đúng lệnh schtasks /Create."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="SUCCESS: The scheduled task was successfully created.", stderr="")
            success, msg = SchedulerManager.setup_task("07:00")
            self.assertTrue(success)
            self.assertIn("Đã đăng ký thành công", msg)

            called_cmd = mock_run.call_args[0][0]
            self.assertEqual(called_cmd[0], "schtasks")
            self.assertIn("/Create", called_cmd)
            self.assertIn(TASK_NAME, called_cmd)
            self.assertIn("07:00", called_cmd)

    def test_remove_task_schtasks_call(self):
        """Kiểm tra remove_task gọi đúng lệnh schtasks /Delete."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="SUCCESS: The scheduled task was deleted.", stderr="")
            success, msg = SchedulerManager.remove_task()
            self.assertTrue(success)
            self.assertIn("Đã xóa thành công", msg)

            called_cmd = mock_run.call_args[0][0]
            self.assertEqual(called_cmd[0], "schtasks")
            self.assertIn("/Delete", called_cmd)
            self.assertIn(TASK_NAME, called_cmd)

    def test_get_status_installed_parsing(self):
        """Kiểm tra get_status parse chính xác output của schtasks /Query."""
        sample_query_output = """
Folder: \\
TaskName:                             \\AIVideoFactory_Daily
Next Run Time:                        15/08/2026 07:00:00
Status:                               Ready
Last Run Time:                        14/08/2026 23:30:00
Last Result:                          0
"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout=sample_query_output, stderr="")
            info = SchedulerManager.get_status()
            self.assertTrue(info["is_installed"])
            self.assertEqual(info["task_name"], TASK_NAME)
            self.assertEqual(info["next_run_time"], "15/08/2026 07:00:00")
            self.assertEqual(info["last_run_time"], "14/08/2026 23:30:00")
            self.assertEqual(info["last_result"], "0")
            self.assertEqual(info["status"], "Ready")

    def test_get_status_not_installed(self):
        """Kiểm tra get_status khi task chưa được cài đặt."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="ERROR: The system cannot find the file specified.")
            info = SchedulerManager.get_status()
            self.assertFalse(info["is_installed"])
            self.assertIn("Chưa đăng ký", info["status"])

if __name__ == "__main__":
    unittest.main()
