"""Jyotish engine - calculation core (v0.1).

Deterministic astronomy + chart arithmetic only. No interpretation here.
Ephemeris: Swiss Ephemeris (pyswisseph). All conventions are explicit config.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import swisseph as swe

EPHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ephe")
swe.set_ephe_path(EPHE_DIR)

SIGNS = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
         "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"]
SIGN_LORD = ["Ma", "Ve", "Me", "Mo", "Su", "Me", "Ve", "Ma", "Ju", "Sa", "Sa", "Ju"]
NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
              "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
              "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
              "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
              "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
              "Revati"]
# Vimshottari order and years (sum 120)
DASHA_ORDER = ["Ke", "Ve", "Su", "Mo", "Ma", "Ra", "Ju", "Sa", "Me"]
DASHA_YEARS = {"Ke": 7, "Ve": 20, "Su": 6, "Mo": 10, "Ma": 7, "Ra": 18,
               "Ju": 16, "Sa": 19, "Me": 17}
PLANET_IDS = {"Su": swe.SUN, "Mo": swe.MOON, "Ma": swe.MARS, "Me": swe.MERCURY,
              "Ju": swe.JUPITER, "Ve": swe.VENUS, "Sa": swe.SATURN}
PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]
NAK_SPAN = 360.0 / 27.0


@dataclass
class Config:
    ayanamsa: str = "LAHIRI"          # LAHIRI | KP (Swiss Ephemeris mode 5)
    node: str = "MEAN"                # MEAN | TRUE
    house_system: str = "P"           # Placidus, used for KP cusps
    dasha_year_days: float = 365.25   # Vimshottari year length


@dataclass
class Birth:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: float
    tz_hours: float
    lat: float
    lon: float

    def utc(self) -> datetime:
        local = datetime(self.year, self.month, self.day, self.hour, self.minute,
                         int(self.second), tzinfo=timezone(timedelta(hours=self.tz_hours)))
        return local.astimezone(timezone.utc)

    def jd_ut(self) -> float:
        u = self.utc()
        return swe.julday(u.year, u.month, u.day,
                          u.hour + u.minute / 60.0 + u.second / 3600.0)

    def shifted(self, minutes: float) -> "Birth":
        local = datetime(self.year, self.month, self.day, self.hour, self.minute,
                         int(self.second)) + timedelta(minutes=minutes)
        return Birth(local.year, local.month, local.day, local.hour, local.minute,
                     local.second, self.tz_hours, self.lat, self.lon)


def _set_sid(cfg_ayanamsa: str) -> None:
    mode = swe.SIDM_LAHIRI if cfg_ayanamsa == "LAHIRI" else swe.SIDM_KRISHNAMURTI
    swe.set_sid_mode(mode)


def norm(x: float) -> float:
    return x % 360.0


def dms(x: float) -> str:
    d = int(x)
    m = int((x - d) * 60)
    s = (x - d - m / 60.0) * 3600
    return f"{d:02d}°{m:02d}'{s:04.1f}\""


def sign_of(lon: float) -> int:
    return int(norm(lon) // 30)


def nak_of(lon: float):
    """Return (nakshatra index, pada 1-4, star lord)."""
    lon = norm(lon)
    idx = int(lon // NAK_SPAN)
    pada = int((lon - idx * NAK_SPAN) // (NAK_SPAN / 4)) + 1
    return idx, pada, DASHA_ORDER[idx % 9]


def sub_of(lon: float):
    """KP star lord, sub lord and sub-sub lord of a longitude."""
    lon = norm(lon)
    idx = int(lon // NAK_SPAN)
    star = DASHA_ORDER[idx % 9]
    pos = lon - idx * NAK_SPAN
    start = idx % 9
    acc = 0.0
    for i in range(9):
        lord = DASHA_ORDER[(start + i) % 9]
        span = NAK_SPAN * DASHA_YEARS[lord] / 120.0
        if pos < acc + span or i == 8:
            # sub-sub inside this sub
            p2 = pos - acc
            s2 = (start + i) % 9
            acc2 = 0.0
            for j in range(9):
                l2 = DASHA_ORDER[(s2 + j) % 9]
                sp2 = span * DASHA_YEARS[l2] / 120.0
                if p2 < acc2 + sp2 or j == 8:
                    return star, lord, l2
                acc2 += sp2
        acc += span
    raise RuntimeError("unreachable")


def kp_249_table():
    """Generate the 249 KP horary rows: (number, start_lon, end_lon, sign lord, star lord, sub lord)."""
    rows = []
    lon = 0.0
    for n in range(27):
        start = n % 9
        for i in range(9):
            lord = DASHA_ORDER[(start + i) % 9]
            span = NAK_SPAN * DASHA_YEARS[lord] / 120.0
            a, b = lon, lon + span
            # split at a sign boundary if the sub straddles one
            k = int(a // 30 + 1) * 30.0
            if a < k - 1e-9 and b > k + 1e-9:
                rows.append((a, k, DASHA_ORDER[n % 9], lord))
                rows.append((k, b, DASHA_ORDER[n % 9], lord))
            else:
                rows.append((a, b, DASHA_ORDER[n % 9], lord))
            lon = b
    out = []
    for i, (a, b, star, sub) in enumerate(rows, 1):
        out.append((i, a, b, SIGN_LORD[int((a + 1e-9) // 30) % 12], star, sub))
    return out


def navamsa_sign(lon: float) -> int:
    return int(norm(lon) // (30.0 / 9.0)) % 12


def dasamsa_sign(lon: float) -> int:
    s = sign_of(lon)
    part = int((norm(lon) % 30) // 3)
    return (s + part) % 12 if s % 2 == 0 else (s + 8 + part) % 12


@dataclass
class Chart:
    birth: Birth
    cfg: Config
    jd: float
    ayanamsa_value: float
    lagna: float
    cusps: list            # 12 Placidus cusps (sidereal, under cfg.ayanamsa)
    planets: dict          # code -> (longitude, speed)
    extra: dict = field(default_factory=dict)


def compute_chart(birth: Birth, cfg: Config | None = None) -> Chart:
    cfg = cfg or Config()
    _set_sid(cfg.ayanamsa)
    jd = birth.jd_ut()
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    planets = {}
    for code, pid in PLANET_IDS.items():
        xx, _ = swe.calc_ut(jd, pid, flags)
        planets[code] = (norm(xx[0]), xx[3])
    node_id = swe.MEAN_NODE if cfg.node == "MEAN" else swe.TRUE_NODE
    xx, _ = swe.calc_ut(jd, node_id, flags)
    planets["Ra"] = (norm(xx[0]), xx[3])
    planets["Ke"] = (norm(xx[0] + 180.0), xx[3])
    try:
        cusps, ascmc = swe.houses_ex(jd, birth.lat, birth.lon, cfg.house_system.encode(),
                                     swe.FLG_SIDEREAL)
    except swe.Error:
        # Placidus is undefined inside the polar circles (about |lat| > 66.5 deg): fall back to Porphyry
        # cusps and record it in cfg, so callers can show that KP cusp results are not Placidus-based.
        from dataclasses import replace
        cfg = replace(cfg, house_system="O")
        cusps, ascmc = swe.houses_ex(jd, birth.lat, birth.lon, b"O", swe.FLG_SIDEREAL)
    return Chart(birth, cfg, jd, swe.get_ayanamsa_ut(jd), norm(ascmc[0]),
                 [norm(c) for c in cusps], planets)


def vimshottari(chart: Chart, levels: int = 2):
    """Mahadasha (and antardasha) list from the Moon's longitude. Returns list of dicts."""
    moon = chart.planets["Mo"][0]
    idx = int(moon // NAK_SPAN)
    frac = (moon - idx * NAK_SPAN) / NAK_SPAN
    start_lord = idx % 9
    yd = chart.cfg.dasha_year_days
    birth_utc = chart.birth.utc()
    first = DASHA_ORDER[start_lord]
    t = birth_utc - timedelta(days=frac * DASHA_YEARS[first] * yd)
    out = []
    for i in range(9):
        lord = DASHA_ORDER[(start_lord + i) % 9]
        end = t + timedelta(days=DASHA_YEARS[lord] * yd)
        md = {"lord": lord, "start": t, "end": end, "antar": []}
        if levels >= 2:
            ta = t
            for j in range(9):
                al = DASHA_ORDER[(start_lord + i + j) % 9]
                ea = ta + timedelta(days=DASHA_YEARS[lord] * DASHA_YEARS[al] / 120.0 * yd)
                md["antar"].append({"lord": al, "start": ta, "end": ea})
                ta = ea
        out.append(md)
        t = end
    return out


def house_of(lon: float, cusps: list) -> int:
    """KP house: a planet is in house h if it lies from cusp h up to cusp h+1."""
    for h in range(12):
        a, b = cusps[h], cusps[(h + 1) % 12]
        span = (b - a) % 360.0
        if (lon - a) % 360.0 < span:
            return h + 1
    return 12


def kp_significators(chart: Chart):
    """KP four-level significators per house: A, B, C, D (strongest first)."""
    c = chart.cusps
    occ = {h: [] for h in range(1, 13)}
    for p in PLANETS:
        occ[house_of(chart.planets[p][0], c)].append(p)
    star = {p: nak_of(chart.planets[p][0])[2] for p in PLANETS}
    res = {}
    for h in range(1, 13):
        lord = SIGN_LORD[sign_of(c[h - 1])]
        B = occ[h]
        A = [p for p in PLANETS if star[p] in B]
        C = [p for p in PLANETS if star[p] == lord]
        res[h] = {"A": A, "B": B, "C": C, "D": [lord]}
    return res
