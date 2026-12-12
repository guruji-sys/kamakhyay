"""Offline place lookup and historical time-zone offsets.

Places: built once from VedAstro's GeoLocationCache.csv (MIT) into data/places.json.gz.
Time zone: timezonefinder (offline polygon data) + Python zoneinfo, which knows historical
offsets (e.g. India used +06:30 war time in 1942-45 and Calcutta time before 1948).
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import re
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "places.json.gz")
SRC = os.path.join(HERE, "..", "sources", "VedAstro", "HuggingFace", "GeoLocationCache.csv")


def build_index():
    seen, out = set(), []
    with open(SRC, encoding="utf8", errors="ignore") as f:
        for r in csv.DictReader(f):
            name = (r["PartitionKey"] or "").strip()
            try:
                lat, lon = round(float(r["Latitude"]), 4), round(float(r["Longitude"]), 4)
            except ValueError:
                continue
            key = (name.lower(), lat, lon)
            if not name or key in seen or (lat == 0 and lon == 0):
                continue
            seen.add(key)
            out.append([name, lat, lon])
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with gzip.open(DATA, "wt", encoding="utf8") as f:
        json.dump({"source": "VedAstro GeoLocationCache.csv (MIT)", "places": out}, f)
    return len(out)


@lru_cache(maxsize=1)
def _places():
    if not os.path.exists(DATA):
        build_index()
    with gzip.open(DATA, "rt", encoding="utf8") as f:
        return json.load(f)["places"]


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def search(q: str, limit: int = 10):
    nq = _norm(q)
    if len(nq) < 2:
        return []
    hits = []
    for name, lat, lon in _places():
        n = _norm(name)
        if nq in n:
            # prefer names that start with the query and Indian places
            score = (0 if n.startswith(nq) else 1, 0 if "india" in n else 1, len(n))
            hits.append((score, name, lat, lon))
    hits.sort()
    return [{"name": n, "lat": la, "lon": lo} for _, n, la, lo in hits[:limit]]


@lru_cache(maxsize=1)
def _tf():
    from timezonefinder import TimezoneFinder
    return TimezoneFinder()


def tz_offset_hours(lat: float, lon: float, local: datetime):
    """UTC offset (hours) in force at that place and local time, plus the zone name."""
    zone = _tf().timezone_at(lat=lat, lng=lon) or "UTC"
    off = local.replace(tzinfo=ZoneInfo(zone)).utcoffset()
    return off.total_seconds() / 3600.0, zone
