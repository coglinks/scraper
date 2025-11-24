#!/usr/bin/env python
from bs4 import BeautifulSoup
from datetime import datetime
import yaml
import os

# ----------------------------------------
# Load blacklist file
# ----------------------------------------
def load_blacklist(path="blacklist.txt"):
    if not os.path.exists(path):
        return []
    with open(path, "r") as f:
        return [line.strip().lower() for line in f if line.strip()]


BLACKLIST = load_blacklist()


def is_blacklisted(instructor_list):
    """Return True if any instructor matches blacklist rules."""
    names = " ".join(instructor_list).lower()
    for bad in BLACKLIST:
        if bad in names:     # substring match
            return True
    return False


def to_24h(t):
    """Convert '2:00PM' → '14:00', '11:30AM' → '11:30'."""
    if not t:
        return None
    try:
        return datetime.strptime(t, "%I:%M%p").strftime("%H:%M")
    except:
        return t  # fallback (if unexpected format)


def extract_days(tr):
    meetings = []

    spans = tr.select("span[id^='SSR_CLSRCH_F_WK_SSR_MTG_SCHED_L_1']")
    for sp in spans:
        txt = sp.get_text("\n", strip=True)
        parts = txt.split("\n")

        if len(parts) != 2:
            continue

        day = parts[0].lower()
        time_range = parts[1]

        if " to " in time_range:
            start, end = time_range.split(" to ", 1)
            start = to_24h(start.strip())
            end = to_24h(end.strip())
        else:
            start = None
            end = None

        meetings.append({
            "day": day,
            "start": start,
            "end": end
        })

    return meetings


def parse_course_table(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []

    for tr in soup.select("tbody tr"):

        option_el = tr.select_one("[id^='SSR_CLSRCH_F_WK_SSR_OPTION_DESCR']")
        status_el = tr.select_one("[id^='SSR_DER_CS_GRP_SSR_OPTION_STAT']")
        session_el = tr.select_one("[id^='SSR_DER_CS_GRP_SESSION_CODE']")
        class_el = tr.select_one("[id^='SSR_CLSRCH_F_WK_SSR_CMPNT_DESCR_1']")
        dates_el = tr.select_one("[id^='SSR_CLSRCH_F_WK_SSR_MTG_DT_LONG_1']")
        seats_el = tr.select_one("[id^='SSR_CLSRCH_F_WK_SSR_DESCR50_1']")

        room_els = tr.select("span[id^='SSR_CLSRCH_F_WK_SSR_MTG_LOC_LONG_1']")
        inst_els = tr.select("span[id^='SSR_CLSRCH_F_WK_SSR_INSTR_LONG_1']")

        # Skip garbage rows
        if not class_el and not inst_els and not tr.select("span[id^='SSR_CLSRCH_F_WK_SSR_MTG_SCHED_L_1']"):
            continue

        instructor_list = [i.get_text(strip=True) for i in inst_els]

        # ----------------------------------------
        # ❗ Skip blacklisted instructors
        # ----------------------------------------
        if is_blacklisted(instructor_list):
            continue

        rows.append({
            "option": option_el.get_text(strip=True) if option_el else None,
            "status": status_el.get_text(strip=True) if status_el else None,
            "session": session_el.get_text(strip=True) if session_el else None,
            "class": class_el.get_text(strip=True) if class_el else None,
            "dates": dates_el.get_text(strip=True) if dates_el else None,
            "days": extract_days(tr),
            "room": [r.get_text(strip=True) for r in room_els],
            "instructor": instructor_list,
            "seats": seats_el.get_text(strip=True) if seats_el else None
        })

    return rows


def convert_to_schedule_yaml(parsed, file_basename):
    out = []
    prefix = os.path.splitext(file_basename)[0]

    for i, entry in enumerate(parsed, start=1):
        out.append({
            "name": prefix,
            "class-id": f"{prefix}-{i}",
            "professor": entry["instructor"][0] if entry["instructor"] else None,
            "days": entry["days"],
        })

    return out


directory = "data"

for filename in os.listdir(directory):
    if filename.endswith(".html"):
        with open(os.path.join(directory, filename), "r") as f:
            html = f.read()

        parsed = parse_course_table(html)
        yaml_ready = convert_to_schedule_yaml(parsed, filename)

        print(yaml.dump(yaml_ready, default_flow_style=False, sort_keys=False))
