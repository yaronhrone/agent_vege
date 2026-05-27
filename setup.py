"""
First-time setup: saves Gmail App Password to credentials.json
and registers a daily Task Scheduler job at 08:00 Israel time.

Run once: python setup.py
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CREDS = ROOT / "config" / "credentials.json"


def main():
    print("\n" + "="*55)
    print("  Vegetable Price Agent – First-Time Setup")
    print("="*55)

    # ── Email setup ──────────────────────────────────────────
    print("\n[EMAIL] Gmail configuration\n")
    print("  To send email via Gmail you need an App Password.")
    print("  Steps:")
    print("  1. Go to myaccount.google.com")
    print("  2. Security -> 2-Step Verification (enable if off)")
    print("  3. Security -> App passwords -> Create ('Price Scraper')")
    print("  4. Copy the 16-character password\n")

    sender = input("  Sender Gmail address [yaronharoni99@gmail.com]: ").strip()
    if not sender:
        sender = "yaronharoni99@gmail.com"

    recipient = input("  Recipient email address [same as sender]: ").strip()
    if not recipient:
        recipient = sender

    app_password = input("  Gmail App Password (16 chars): ").strip().replace(" ", "")
    if len(app_password) != 16:
        print(f"  [WARN] Password is {len(app_password)} chars (expected 16)")

    creds = {"email": {"sender": sender, "recipient": recipient, "app_password": app_password}}
    with open(CREDS, "w", encoding="utf-8") as f:
        json.dump(creds, f, ensure_ascii=False, indent=2)
    print("  [OK] Credentials saved\n")

    # ── Task Scheduler ────────────────────────────────────────
    print("[SCHEDULER] Registering daily task at 08:00\n")

    python_exe = sys.executable
    main_script = str(ROOT / "main.py")

    xml = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-01T08:00:00</StartBoundary>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Actions Context="Author">
    <Exec>
      <Command>{python_exe}</Command>
      <Arguments>"{main_script}"</Arguments>
      <WorkingDirectory>{ROOT}</WorkingDirectory>
    </Exec>
  </Actions>
  <Settings>
    <ExecutionTimeLimit>PT30M</ExecutionTimeLimit>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <StartWhenAvailable>true</StartWhenAvailable>
  </Settings>
</Task>"""

    xml_path = ROOT / "task_scheduler.xml"
    xml_path.write_text(xml, encoding="utf-16")

    result = subprocess.run(
        ["schtasks", "/Create", "/XML", str(xml_path), "/TN", "VegetablePriceScraper", "/F"],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        print("  [OK] Daily task scheduled successfully (every day at 08:00)")
    else:
        print(f"  [WARN] Task Scheduler error: {result.stderr.strip()}")
        print(f"  Run manually: schtasks /Create /XML \"{xml_path}\" /TN VegetablePriceScraper /F")

    print("\n  [DONE] Setup complete!")
    print("  To run now: python main.py\n")


if __name__ == "__main__":
    main()
