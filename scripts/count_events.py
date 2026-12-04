#!/usr/bin/env python3
"""Count calendar events from an export, for charts and fun facts.

Works with any calendar: an .ics file (Google Calendar, Outlook, Apple, Fastmail, Proton...) or a CSV
(Outlook's CSV export, or any file with start, end and title columns). No connector needed and nothing
leaves the machine.

Usage:
    python3 scripts/count_events.py calendar.ics [--match REGEX] [--year 2026] [--tz America/Sao_Paulo]
                                                [--me you@company.com] [--split "Label=regex;Label=regex"]

Prints JSON: matching events per month, total hours, busiest and quietest months, favourite weekday and
hour, longest run of working days, busiest single day and (with --split) an hours split for a donut chart.
Every number comes with the rule that produced it.

Only timed events count: all-day events, cancelled events and, with --me, events you declined are skipped.
Recurring .ics events are expanded for DAILY and WEEKLY rules (INTERVAL, COUNT, UNTIL, BYDAY, EXDATE);
anything more complex is counted once and listed under "flags".
"""
import csv
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BYDAY = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def tzinfo(name):
    if not name or ZoneInfo is None:
        return None
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- .ics
def unfold(text):
    lines = []
    for raw in text.splitlines():
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def parse_prop(line):
    head, _, value = line.partition(":")
    name, *params = head.split(";")
    return name.upper(), dict(p.split("=", 1) for p in params if "=" in p), value


def parse_dt(value, params, tz):
    """Returns (datetime in the person's time zone, is_all_day)."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        return datetime.strptime(value[:8], "%Y%m%d"), True
    dt = datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        dt = dt.replace(tzinfo=timezone.utc)
        return (dt.astimezone(tz).replace(tzinfo=None) if tz else dt.replace(tzinfo=None)), False
    src = tzinfo(params.get("TZID"))
    if src and tz:
        return dt.replace(tzinfo=src).astimezone(tz).replace(tzinfo=None), False
    return dt, False


def read_ics(path, tz, me, flags):
    events, overrides, cur = [], set(), None
    for line in unfold(open(path, encoding="utf-8", errors="replace").read()):
        if line == "BEGIN:VEVENT":
            cur = {"attendees": 0, "exdates": set()}
        elif line == "END:VEVENT" and cur is not None:
            events.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            name, params, value = parse_prop(line)
            if name in ("DTSTART", "DTEND"):
                cur[name], cur[name + "_allday"] = parse_dt(value, params, tz)
            elif name == "DURATION":
                m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", value.strip())
                if m:
                    d, h, mi = (int(x or 0) for x in m.groups())
                    cur["DURATION"] = timedelta(days=d, hours=h, minutes=mi)
            elif name == "SUMMARY":
                cur["title"] = value.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ")
            elif name == "STATUS":
                cur["status"] = value.upper()
            elif name == "RRULE":
                cur["rrule"] = dict(p.split("=", 1) for p in value.split(";") if "=" in p)
            elif name == "EXDATE":
                for v in value.split(","):
                    cur["exdates"].add(parse_dt(v, params, tz)[0].date())
            elif name == "RECURRENCE-ID":
                cur["recurrence_id"] = parse_dt(value, params, tz)[0].date()
            elif name == "UID":
                cur["uid"] = value
            elif name == "ATTENDEE":
                cur["attendees"] += 1
                if me and me.lower() in value.lower() and params.get("PARTSTAT", "").upper() == "DECLINED":
                    cur["declined"] = True
    for e in events:
        if e.get("recurrence_id") and e.get("uid"):
            overrides.add((e["uid"], e["recurrence_id"]))
    out = []
    for e in events:
        if "DTSTART" not in e or e.get("DTSTART_allday") or e.get("status") == "CANCELLED" or e.get("declined"):
            continue
        dur = e.get("DURATION") or ((e["DTEND"] - e["DTSTART"]) if "DTEND" in e else timedelta(minutes=30))
        title = e.get("title", "")
        rule = e.get("rrule")
        if not rule or e.get("recurrence_id"):
            out.append((e["DTSTART"], dur, title, e["attendees"]))
            continue
        freq = rule.get("FREQ")
        if freq not in ("DAILY", "WEEKLY"):
            flags.append(f"'{title}' repeats {freq or 'with an unusual rule'}: counted once")
            out.append((e["DTSTART"], dur, title, e["attendees"]))
            continue
        interval = int(rule.get("INTERVAL", 1))
        count = int(rule["COUNT"]) if "COUNT" in rule else None
        until = parse_dt(rule["UNTIL"], {}, tz)[0] if "UNTIL" in rule else None
        days = [BYDAY[d[-2:]] for d in rule.get("BYDAY", "").split(",") if d[-2:] in BYDAY] or [e["DTSTART"].weekday()]
        start, n, k = e["DTSTART"], 0, 0
        while k < 2000:
            if freq == "DAILY":
                occ = [start + timedelta(days=k * interval)]
            else:
                week0 = start - timedelta(days=start.weekday()) + timedelta(weeks=k * interval)
                occ = sorted(week0 + timedelta(days=d) for d in days)
                occ = [o.replace(hour=start.hour, minute=start.minute, second=0) for o in occ if o >= start.replace(hour=0, minute=0)]
            stop = False
            for o in occ:
                if (until and o > until) or (count is not None and n >= count):
                    stop = True
                    break
                n += 1
                if o.date() in e["exdates"] or (e.get("uid"), o.date()) in overrides:
                    continue
                out.append((o, dur, title, e["attendees"]))
            if stop or (until is None and count is None and k > 400):
                break
            k += 1
    return out


# ---------------------------------------------------------------- .csv
def pick(cols, *names):
    low = {c.lower().strip(): c for c in cols}
    for n in names:
        if n in low:
            return low[n]
    return None


def parse_any(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%m/%d/%Y %I:%M:%S %p",
                "%m/%d/%Y %I:%M %p", "%m/%d/%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s.replace("Z", "").strip(), fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def read_csv(path, flags):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig", errors="replace")))
    if not rows:
        return []
    cols = rows[0].keys()
    title_c = pick(cols, "title", "subject", "summary", "name", "event")
    start_c = pick(cols, "start", "start time", "start_time", "starts", "start datetime", "date")
    end_c = pick(cols, "end", "end time", "end_time", "ends", "end datetime")
    sdate, stime = pick(cols, "start date"), pick(cols, "start time")      # Outlook CSV
    edate, etime = pick(cols, "end date"), pick(cols, "end time")
    allday_c = pick(cols, "all day event", "all day", "allday", "all_day")
    att_c = pick(cols, "attendees", "required attendees", "guests")
    out = []
    for r in rows:
        if allday_c and str(r.get(allday_c, "")).strip().lower() in ("true", "yes", "1"):
            continue
        st = parse_any(f'{r[sdate]} {r[stime]}') if sdate and stime and r.get(stime) else parse_any(r.get(start_c, "")) if start_c else None
        en = parse_any(f'{r[edate]} {r[etime]}') if edate and etime and r.get(etime) else parse_any(r.get(end_c, "")) if end_c else None
        if not st:
            continue
        if st.hour == 0 and st.minute == 0 and (not en or en - st >= timedelta(hours=23)):
            continue   # looks all-day
        att = len([a for a in re.split(r"[;,]", r.get(att_c, "") or "") if a.strip()]) if att_c else 0
        out.append((st, (en - st) if en and en > st else timedelta(minutes=30), r.get(title_c, "") if title_c else "", att))
    if not title_c:
        flags.append("No title column found: --match and --split were applied to empty titles")
    return out


# ---------------------------------------------------------------- stats
def stats(events, match, year, split):
    rx = re.compile(match, re.I) if match else None
    ev = sorted(e for e in events if e[0].year == year and (not rx or rx.search(e[2] or "")))
    res = {"year": year, "filter": match or "all timed events", "events": len(ev)}
    if not ev:
        return res
    hours = sum(e[1].total_seconds() for e in ev) / 3600
    res["hours"] = round(hours, 1)
    res["hours_as_days"] = f"{int(hours // 24)} days and {int(round(hours % 24))} hours of nonstop time"
    by_m = Counter(e[0].month for e in ev)
    res["by_month"] = {MONTHS[m - 1]: by_m.get(m, 0) for m in range(1, 13)}
    active = {m: c for m, c in by_m.items()}
    top = max(active, key=active.get)
    low = min(active, key=active.get)
    res["busiest_month"] = {"month": MONTHS[top - 1], "count": active[top]}
    res["quietest_month"] = {"month": MONTHS[low - 1], "count": active[low], "rule": "among months with at least one event"}
    wd = Counter(e[0].weekday() for e in ev)
    d, c = wd.most_common(1)[0]
    res["favourite_weekday"] = {"day": DAYS[d], "count": c, "share": round(c / len(ev), 2)}
    hr = Counter(e[0].hour for e in ev)
    h, c = hr.most_common(1)[0]
    res["favourite_hour"] = {"hour": f"{(h % 12) or 12} {'AM' if h < 12 else 'PM'}", "count": c, "rule": "start time, in the calendar's time zone"}
    by_day = Counter(e[0].date() for e in ev)
    day, c = by_day.most_common(1)[0]
    res["busiest_day"] = {"date": day.isoformat(), "weekday": DAYS[day.weekday()], "count": c}
    # longest run of working days (Mon-Fri) with at least one matching event
    best, run, run_start, best_span = 0, 0, None, None
    cur = date(year, 1, 1)
    while cur <= date(year, 12, 31):
        if cur.weekday() < 5:
            if by_day.get(cur):
                run, run_start = run + 1, run_start or cur
                if run > best:
                    best, best_span = run, (run_start, cur)
            else:
                run, run_start = 0, None
        cur += timedelta(days=1)
    if best_span:
        res["longest_streak"] = {"working_days": best, "from": best_span[0].isoformat(), "to": best_span[1].isoformat(),
                                 "rule": "working days (Mon to Fri) in a row with at least one matching event; weekends don't break a run"}
    if split:
        buckets = [(lab.strip(), re.compile(pat, re.I)) for lab, _, pat in (p.partition("=") for p in split.split(";")) if pat]
        hrs = Counter()
        for e in ev:
            lab = next((lab for lab, r in buckets if r.search(e[2] or "")), "Other")
            hrs[lab] += e[1].total_seconds() / 3600
        tot = sum(hrs.values()) or 1
        res["hours_split"] = [{"label": k, "hours": round(v, 1), "percent": round(100 * v / tot)} for k, v in hrs.most_common()]
    return res


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    path = argv[0]
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    tz = tzinfo(opt("--tz"))
    flags = []
    events = read_ics(path, tz, opt("--me"), flags) if path.lower().endswith((".ics", ".ical", ".ifb")) else read_csv(path, flags)
    res = stats(events, opt("--match"), int(opt("--year", datetime.now().year)), opt("--split"))
    res["source"] = path.split("/")[-1]
    res["method"] = "Timed events only; all-day, cancelled and (with --me) declined events skipped."
    if flags:
        res["flags"] = sorted(set(flags))
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
