"""count_events.py turns calendar exports (any provider) into the numbers the scenes need."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "count_events.py"

ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:weekly-1
DTSTART;TZID=America/Sao_Paulo:20260105T110000
DTEND;TZID=America/Sao_Paulo:20260105T114500
RRULE:FREQ=WEEKLY;COUNT=4;BYDAY=MO,WE
EXDATE;TZID=America/Sao_Paulo:20260107T110000
SUMMARY:Interview - Product Designer
END:VEVENT
BEGIN:VEVENT
UID:one-off
DTSTART:20260310T140000Z
DTEND:20260310T150000Z
SUMMARY:Client QBR
END:VEVENT
BEGIN:VEVENT
UID:holiday
DTSTART;VALUE=DATE:20260401
SUMMARY:Holiday
END:VEVENT
BEGIN:VEVENT
UID:cancelled
DTSTART:20260311T140000Z
DTEND:20260311T150000Z
STATUS:CANCELLED
SUMMARY:Interview - cancelled
END:VEVENT
END:VCALENDAR
"""

CSV = """Subject,Start Date,Start Time,End Date,End Time,All day event
Interview - PM,1/19/2026,9:00:00 AM,1/19/2026,9:45:00 AM,False
Interview - TPM,1/19/2026,11:00:00 AM,1/19/2026,11:45:00 AM,False
Interview - BA,1/20/2026,11:00:00 AM,1/20/2026,11:45:00 AM,False
Team offsite,2/2/2026,12:00:00 AM,2/3/2026,12:00:00 AM,True
"""


def run(path, *args):
    out = subprocess.run([sys.executable, str(SCRIPT), str(path), "--year", "2026", *args], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


def test_ics_expands_weekly_rule_and_skips_all_day_and_cancelled(tmp_path):
    f = tmp_path / "cal.ics"
    f.write_text(ICS)
    res = run(f, "--tz", "America/Sao_Paulo")
    # 4 occurrences (Mon 5, Wed 7, Mon 12, Wed 14) minus the Jan 7 exception = 3, plus the QBR
    assert res["events"] == 4
    assert res["by_month"]["Jan"] == 3 and res["by_month"]["Mar"] == 1
    interviews = run(f, "--tz", "America/Sao_Paulo", "--match", "interview")
    assert interviews["events"] == 3
    assert interviews["favourite_hour"]["hour"] == "11 AM"
    assert interviews["favourite_weekday"]["day"] == "Monday"


def test_outlook_csv_and_split(tmp_path):
    f = tmp_path / "outlook.csv"
    f.write_text(CSV)
    res = run(f, "--match", "interview", "--split", "Product=PM|TPM;Analysis=BA")
    assert res["events"] == 3
    assert res["busiest_day"] == {"date": "2026-01-19", "weekday": "Monday", "count": 2}
    assert res["longest_streak"]["working_days"] == 2
    assert {s["label"] for s in res["hours_split"]} == {"Product", "Analysis"}
