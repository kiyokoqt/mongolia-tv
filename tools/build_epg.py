#!/usr/bin/env python3
"""Build epg.json for the Mongolia TV site.

Downloads the public Mongolian EPG feed, converts it to a compact JSON file
covering roughly the last 6 hours and the next 48 hours, and writes it next to
index.html. The site then shows a rolling 24-hour guide in the viewer's local
timezone.

Run manually:  python3 tools/build_epg.py
It is also run every 6 hours by .github/workflows/epg.yml.
"""

import datetime as dt
import gzip
import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

URL = "https://epgshare01.online/epgshare01/epg_ripper_MN1.xml.gz"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/144.0.0.0 Safari/537.36"

# App channel name -> EPG channel id
MAP = {
    "MNB HD": "МҮОНТ.mn",
    "MNB Монголын Мэдээ": "Mонголын.Мэдээ.mn",
    "MNB Sport": "MNB.Sport.mn",
    "MNB Гэр бүл": "MNB.Гэр.Бүл.mn",
    "MN25": "MN25.mn",
    "TV5": "TV5.mn",
    "TV8 HD": "TV8.mn",
    "TV9": "TV9.mn",
    "NTV": "NTV.mn",
    "UBS": "UBS-1.mn",
    "SBN": "SBN.mn",
    "C1": "C1.mn",
    "Central HD": "Central.TV.mn",
    "MovieBox": "MovieBox.mn",
    "AsianBox": "AsianBox.mn",
    "Education TV": "Боловсрол.ТВ.mn",
    "ETV": "ETV.HD.mn",
    "N Sports": "NTV.Sports.mn",
    "Tanin Mehehgui TV": "TM.mn",
    "Malchin TV": "Малчин.HD.mn",
    "Parliament TV": "Парламент.телевиз.mn",
    "Star TV": "Star.TV.mn",
    "Suld TV": "Сүлд.ТВ.mn",
    "Seven Channel": "TV7.mn",
    "MNC": "MNC.mn",
    "Bloomberg TV Mongolia HD": "Bloomberg.TV.MGL.mn",
    "Cinema": "Cinema.HD.mn",
    "Mongol TV (YouTube)": "Монгол.ТВ.mn",
}
EPG_IDS = set(MAP.values())

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "epg.json"


def parse_time(s: str) -> dt.datetime:
    """Parse XMLTV timestamp like 20261227000500 +0800."""
    base = dt.datetime.strptime(s[:14], "%Y%m%d%H%M%S")
    off = s[15:20]
    sign = 1 if off[0] == "+" else -1
    tz = dt.timezone(sign * dt.timedelta(hours=int(off[1:3]), minutes=int(off[3:5])))
    return base.replace(tzinfo=tz)


def iso_utc(d: dt.datetime) -> str:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    raw = urllib.request.urlopen(req, timeout=60).read()
    root = ET.fromstring(gzip.decompress(raw))

    now = dt.datetime.now(dt.timezone.utc)
    lo = now - dt.timedelta(hours=6)
    hi = now + dt.timedelta(hours=48)

    names = {}
    for ch in root.findall("channel"):
        dn = ch.find("display-name")
        names[ch.get("id")] = (dn.text or "").strip() if dn is not None else ch.get("id")

    channels: dict[str, list] = {}
    for p in root.findall("programme"):
        cid = p.get("channel")
        if cid not in EPG_IDS:
            continue
        try:
            start = parse_time(p.get("start"))
            stop = parse_time(p.get("stop"))
        except (ValueError, TypeError):
            continue
        if stop < lo or start > hi:
            continue
        title_el = p.find("title")
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        if not title:
            continue
        channels.setdefault(cid, []).append([iso_utc(start), iso_utc(stop), title])

    for progs in channels.values():
        progs.sort(key=lambda x: x[0])

    out = {
        "generated": iso_utc(now),
        "source": URL,
        "channels": {
            cid: {"name": names.get(cid, cid), "programmes": progs}
            for cid, progs in channels.items()
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total = sum(len(v) for v in channels.values())
    print(f"wrote {OUT} — {len(channels)} channels, {total} programmes")


if __name__ == "__main__":
    main()
