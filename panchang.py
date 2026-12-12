"""Panchang and daily timing (muhurta helpers). Own code.

Rules: tithi, nakshatra, yoga, karana from sidereal Sun and Moon (Lahiri); vara counted from local
sunrise. Rahu Kaal, Yamaganda, Gulika: the daytime (sunrise to sunset) divided into 8 equal parts,
with the weekday's part number. Choghadiya: 8 day parts and 8 night parts. Day order follows the
hora order from the weekday's first choghadiya; the night starts 5 places later and steps back 2.
Hora: day and night each split into 12; first hora = weekday lord, then Sun, Venus, Mercury, Moon,
Saturn, Jupiter, Mars repeating. Abhijit: the 8th of 15 day muhurtas, not on Wednesdays.
Dishashool: weekday to direction table.
Weekday tables cross-checked with the MIT reference by Dr. R.P. Sharma (daily-timing-systems.md).
Sunrise/sunset: Swiss Ephemeris, upper limb with standard refraction.
"""
from datetime import datetime, timedelta, timezone

import swisseph as swe

from core import NAKSHATRAS, DASHA_ORDER, EPHE_DIR

swe.set_ephe_path(EPHE_DIR)

TITHI = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami", "Navami",
         "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi"]
YOGA = ["Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shula", "Ganda",
        "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva",
        "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"]
KARANA_MOVABLE = ["Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti (Bhadra)"]
VARA = ["Ravivar", "Somvar", "Mangalvar", "Budhvar", "Guruvar", "Shukravar", "Shanivar"]   # Sunday first
VARA_LORD = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
HORA_ORDER = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
CHOG = {"Sun": "Udveg", "Venus": "Char", "Mercury": "Labh", "Moon": "Amrit", "Saturn": "Kaal", "Jupiter": "Shubh",
        "Mars": "Rog"}
CHOG_GOOD = {"Amrit", "Shubh", "Labh", "Char"}
RAHU_PART = [8, 2, 7, 5, 6, 4, 3]      # Sunday..Saturday, part of 8
YAMA_PART = [5, 4, 3, 2, 1, 7, 6]
GULIKA_PART = [7, 6, 5, 4, 3, 2, 1]
DISHASHOOL = ["West", "East", "North", "North", "South", "West", "East"]
NAMES = {"Su": "Sun", "Mo": "Moon", "Ma": "Mars", "Me": "Mercury", "Ju": "Jupiter", "Ve": "Venus", "Sa": "Saturn",
         "Ra": "Rahu", "Ke": "Ketu"}


def _jd(dt_utc):
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600)


def _dt(jd, tz):
    y, m, d, h = swe.revjul(jd)
    base = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)
    return base.astimezone(timezone(timedelta(hours=tz)))


def _rise_set(jd0, lat, lon, kind):
    flag = swe.CALC_RISE if kind == "rise" else swe.CALC_SET
    try:
        res, t = swe.rise_trans(jd0, swe.SUN, flag, (lon, lat, 0), 1013.25, 15, swe.FLG_SWIEPH)
    except swe.Error:
        res, t = -2, (0.0,)
    if res == -2 or not 0 <= t[0] - jd0 < 2:
        raise ValueError("Is tareekh ko is sthaan par suryoday/suryast nahi hota (dhruviya din ya raat); "
                         "sunrise par aadharit panchang nahi ban sakta")
    return t[0]


def _sid(jd, pid):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return swe.calc_ut(jd, pid, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]


def _limbs(jd):
    su, mo = _sid(jd, swe.SUN), _sid(jd, swe.MOON)
    el = (mo - su) % 360
    t = int(el // 12)
    paksha = "Shukla" if t < 15 else "Krishna"
    tname = "Purnima" if t == 14 else ("Amavasya" if t == 29 else TITHI[t % 15])
    k = int(el // 6)
    if k == 0:
        kar = "Kimstughna"
    elif k >= 57:
        kar = ["Shakuni", "Chatushpada", "Naga"][k - 57]
    else:
        kar = KARANA_MOVABLE[(k - 1) % 7]
    nk = int(mo // (360 / 27))
    pada = int((mo % (360 / 27)) // (360 / 108)) + 1
    yg = int(((su + mo) % 360) // (360 / 27))
    return dict(tithi=f"{paksha} {tname}", tithi_no=t + 1, nakshatra=NAKSHATRAS[nk], pada=pada,
                nakshatra_lord=NAMES[DASHA_ORDER[nk % 9]], yoga=YOGA[yg], karana=kar,
                sun_sidereal=round(su, 4), moon_sidereal=round(mo, 4))


def _next_change(jd, key, step_h=0.25, max_h=40):
    """Time when a limb (tithi / nakshatra / yoga / karana) next changes, found by stepping then bisection."""
    v0 = _limbs(jd)[key]
    a = jd
    for _ in range(int(max_h / step_h)):
        b = a + step_h / 24
        if _limbs(b)[key] != v0:
            for _ in range(20):
                m = (a + b) / 2
                if _limbs(m)[key] == v0:
                    a = m
                else:
                    b = m
            return b
        a = b
    return None


def _parts(start, end, n):
    span = (end - start) / n
    return [(start + i * span, start + (i + 1) * span) for i in range(n)]


def panchang(year, month, day, lat, lon, tz):
    """Panchang for the civil date at the place; limbs given at sunrise, with their end times."""
    local_midnight = datetime(year, month, day, tzinfo=timezone(timedelta(hours=tz)))
    jd_mid = _jd(local_midnight.astimezone(timezone.utc))
    sr = _rise_set(jd_mid, lat, lon, "rise")
    ss = _rise_set(sr, lat, lon, "set")
    sr_next = _rise_set(ss, lat, lon, "rise")
    wd = (local_midnight.weekday() + 1) % 7          # Python Monday=0 -> Sunday=0
    lim = _limbs(sr)
    fmt = lambda j: _dt(j, tz).strftime("%d %b %H:%M")
    ends = {k: (fmt(_next_change(sr, k)) if _next_change(sr, k) else "-") for k in ("tithi", "nakshatra", "yoga", "karana")}
    day8 = _parts(sr, ss, 8)
    win = lambda part: (fmt(day8[part - 1][0]), fmt(day8[part - 1][1]))
    dstart = HORA_ORDER.index(VARA_LORD[wd])
    day_chog = [CHOG[HORA_ORDER[(dstart + i) % 7]] for i in range(8)]
    nstart = (dstart + 5) % 7
    night_chog = [CHOG[HORA_ORDER[(nstart - 2 * i) % 7]] for i in range(8)]
    chog = [dict(part="day", name=n, good=n in CHOG_GOOD, start=fmt(a), end=fmt(b))
            for n, (a, b) in zip(day_chog, _parts(sr, ss, 8))]
    chog += [dict(part="night", name=n, good=n in CHOG_GOOD, start=fmt(a), end=fmt(b))
             for n, (a, b) in zip(night_chog, _parts(ss, sr_next, 8))]
    horas = []
    for i, (a, b) in enumerate(_parts(sr, ss, 12) + _parts(ss, sr_next, 12)):
        horas.append(dict(part="day" if i < 12 else "night", lord=HORA_ORDER[(dstart + i) % 7], start=fmt(a), end=fmt(b)))
    mu = _parts(sr, ss, 15)[7]
    return dict(
        date=f"{year:04d}-{month:02d}-{day:02d}", vara=VARA[wd], vara_lord=VARA_LORD[wd],
        sunrise=fmt(sr), sunset=fmt(ss), **lim, ends=ends,
        rahu_kaal=win(RAHU_PART[wd]), yamaganda=win(YAMA_PART[wd]), gulika_kaal=win(GULIKA_PART[wd]),
        abhijit=None if wd == 3 else (fmt(mu[0]), fmt(mu[1])), dishashool=DISHASHOOL[wd],
        choghadiya=chog, hora=horas,
        notes="Limbs are given at local sunrise. Abhijit is not observed on Wednesday. Dishashool applies to starting a journey.",
    )


if __name__ == "__main__":
    import json
    p = panchang(2026, 11, 11, 26.8467, 80.9462, 5.5)   # Lucknow
    print(json.dumps({k: v for k, v in p.items() if k not in ("choghadiya", "hora")}, indent=1, ensure_ascii=False))
    print([(c["name"], c["start"]) for c in p["choghadiya"][:8]])
    print([(h["lord"], h["start"]) for h in p["hora"][:3]])
