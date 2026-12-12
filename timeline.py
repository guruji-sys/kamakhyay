"""Dasha timeline engine (Parashari, Vimshottari).

For each Mahadasha-Antardasha it works out which houses (life areas) are activated and with
what tone, and records every reason so a reader can audit it.

Principles used (all from PVR textbook unless noted):
- A planet gives the results of the houses it owns and occupies (16.5.1 p.211).
- For antardashas, the dasha lord is a temporary lagna (16.5.1 p.211); Moon is the key
  reference for antardasha results, Sun for mahadasha ("tripod of life", 16.5.3 p.212).
- Functional benefics in kendra/trikona do good; functional malefics do good in 3rd and
  dusthanas (13.2 p.167).
- Yogas give results in the dashas of the planets forming them (16.5.3 p.212).
- Transits of Jupiter and Saturn from janma rasi (Tables 57, 59, p.316-318).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

import swisseph as swe

from analysis import Analysis, KENDRA, TRIKONA, DUSTHANA
from core import vimshottari, PLANETS
import tables as T

W_OWN, W_OCC, W_ASP, W_KARAKA, W_MOON = 1.0, 1.0, 0.35, 0.25, 0.5


def planet_tone(A: Analysis, p: str):
    """Return (score, reasons). Positive = supportive period, negative = testing period."""
    r, s = [], 0.0
    f = A.functional[p].rstrip("*")
    base = {"YK": 1.5, "FB": 1.0, "FN": 0.0, "FM": -1.0}[f]
    s += base
    r.append(f"{T.NAME[p]} is lagna ke liye {'yogakaraka' if f == 'YK' else {'FB': 'functional benefic', 'FN': 'functional neutral', 'FM': 'functional malefic'}[f]} (PVR Table 30)")
    d = A.dignity[p]
    if d in ("uchcha", "moolatrikona", "swagrahi"):
        s += 1.0
        r.append(f"{T.NAME[p]} {d} hai (PVR Table 6)")
    elif d == "neecha":
        s -= 1.0
        r.append(f"{T.NAME[p]} neecha hai (PVR Table 6)")
    rel = A.relation_to_dispositor.get(p)
    if rel in ("Adhimitra", "Mitra"):
        s += 0.5
        r.append(f"{T.NAME[p]} mitra rashi me ({rel})")
    elif rel in ("Shatru", "Adhishatru"):
        s -= 0.5
        r.append(f"{T.NAME[p]} shatru rashi me ({rel})")
    if A.combust.get(p):
        s -= 0.5
        r.append(f"{T.NAME[p]} ast (Surya ke paas)")
    h = A.house[p]
    if f in ("FB", "YK") and h in KENDRA | TRIKONA:
        s += 0.5
        r.append(f"shubh graha kendra/trikona ({h}) me")
    if f in ("FB", "YK") and h in DUSTHANA:
        s -= 0.5
        r.append(f"shubh graha dusthana ({h}) me")
    if f == "FM" and h in DUSTHANA | {3}:
        s += 0.5
        r.append(f"ashubh-swami graha {h}th me: bure bhav ka phal bigadta hai, jo achha hai (PVR p.167)")
    if f == "FM" and h in KENDRA | TRIKONA:
        s -= 0.5
        r.append(f"ashubh-swami graha kendra/trikona ({h}) me")
    if p in T.PLANETS7:
        b = A.bav[p][A.sign[p]]
        if b >= 5:
            s += 0.5
            r.append(f"apne ashtakavarga me {b} bindu (balwaan)")
        elif b <= 3:
            s -= 0.5
            r.append(f"apne ashtakavarga me sirf {b} bindu (kamzor)")
    return s, r


def planet_houses(A: Analysis, p: str):
    w = defaultdict(float)
    why = defaultdict(list)
    for h in A.owns.get(p, []):
        w[h] += W_OWN
        why[h].append(f"{T.NAME[p]} {h}th ka swami")
    w[A.house[p]] += W_OCC
    why[A.house[p]].append(f"{T.NAME[p]} {A.house[p]}th me baitha")
    for h in A.aspects_houses[p]:
        w[h] += W_ASP
    for h in T.KARAKA_HOUSES.get(p, []):
        w[h] += W_KARAKA
    hm = A.house_from_moon[p]
    w[hm] += W_MOON * 0.5
    return w, why


def transit_sign(jd, pid):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return int(swe.calc_ut(jd, pid, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] // 30)


def jd_of(dt):
    return swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60)


def transit_periods(A: Analysis, start: datetime, end: datetime, pid, code):
    """Contiguous periods with the planet's sign, as houses from janma rasi."""
    out, cur, t0 = [], None, start
    t = start
    while t < end:
        s = transit_sign(jd_of(t), pid)
        if cur is None:
            cur = s
        elif s != cur:
            out.append((t0, t, (cur - A.sign["Mo"]) % 12 + 1))
            cur, t0 = s, t
        t += timedelta(days=5)
    out.append((t0, end, (cur - A.sign["Mo"]) % 12 + 1))
    return out


# ---- v0.4 additions (off by default so the frozen v0.2 timeline is reproducible) ----
# Saturn / Jupiter transit from janma rasi, time-weighted over the antardasha.
# Weights fixed a priori from PVR Tables 57/59 (good houses) and the Sade Sati / Dhaiya rule,
# not fitted to any person's events.
SA_W = {3: 0.75, 6: 0.75, 11: 0.75, 1: -1.25, 12: -1.0, 2: -1.0, 4: -1.0, 8: -1.0}
SA_DEFAULT = -0.5
JU_W = {2: 0.5, 5: 0.5, 7: 0.5, 9: 0.5, 11: 0.5, 8: -0.75, 12: -0.75}
JU_DEFAULT = -0.5

RELATIVES = {"bade bhai-behen": 11, "chhote bhai-behen": 3, "maa": 4, "pita": 9,
             "jeevansaathi": 7, "santaan": 5}


def _overlap_weighted(periods, a, b, table, default):
    tot, acc, hs = 0.0, 0.0, []
    for s, e, h in periods:
        lo, hi = max(s, a), min(e, b)
        if hi <= lo:
            continue
        d = (hi - lo).total_seconds()
        tot += d
        acc += d * table.get(h, default)
        hs.append(h)
    return (acc / tot if tot else 0.0), hs


def transit_tone(ju, sa, a, b):
    js, jh = _overlap_weighted(ju, a, b, JU_W, JU_DEFAULT)
    ss, sh = _overlap_weighted(sa, a, b, SA_W, SA_DEFAULT)
    why = [f"Shani gochar (Chandra se {sorted(set(sh))}): {ss:+.2f}", f"Guru gochar (Chandra se {sorted(set(jh))}): {js:+.2f}"]
    return ss + js, why


def relative_alerts(A: Analysis, M: str, X: str):
    """Bhavat bhavam: for a relative's house R, the 2nd and 7th from R are its maraka houses
    and the 8th from R its house of obstacles. Flags periods whose lords own those houses or
    sit in the 8th from R. This is a caution flag for that relative, never a death prediction."""
    out = []
    for name, R in RELATIVES.items():
        mk = {(R + 1 - 1) % 12 + 1, (R + 6 - 1) % 12 + 1}
        eighth = (R + 7 - 1) % 12 + 1
        sc, why = 0.0, []
        for p, wt in ((X, 1.0), (M, 0.5)):
            hit = [h for h in A.owns.get(p, []) if h in mk]
            if hit:
                sc += wt * len(hit)
                why.append(f"{T.NAME[p]} {R}th se maraka bhav {hit} ka swami")
            if A.house[p] == eighth:
                sc += 0.5 * wt
                why.append(f"{T.NAME[p]} {R}th se 8th ({eighth}) me")
        if sc >= 2.0:
            out.append((name, round(sc, 2), why))
    return out


def build_timeline(A: Analysis, yogas, until: datetime, since: datetime | None = None, exclude_houses_from_themes=(),
                   transit=False, relatives=False, sandhi=False):
    md_list = vimshottari(A.chart, levels=2)
    birth = A.chart.birth.utc()
    since = since or birth
    tones = {p: planet_tone(A, p) for p in PLANETS}
    phouses = {p: planet_houses(A, p) for p in PLANETS}
    yoga_by_planet = defaultdict(list)
    for y in yogas:
        for p in y["planets"]:
            if y["id"] != "Y.NABHASA.SANKHYA" and y.get("timeline", True):
                yoga_by_planet[p].append(y)
    ju = transit_periods(A, birth, until, swe.JUPITER, "Ju")
    sa = transit_periods(A, birth, until, swe.SATURN, "Sa")
    rows = []
    for md in md_list:
        for ad in md["antar"]:
            if ad["end"] <= birth or ad["start"] >= until or ad["end"] <= since:
                continue
            M, X = md["lord"], ad["lord"]
            w = defaultdict(float)
            reasons = defaultdict(list)
            for h, v in phouses[X][0].items():
                w[h] += v
            for h, v in phouses[M][0].items():
                w[h] += 0.4 * v
            for h, lst in phouses[X][1].items():
                reasons[h] += lst
            for h, lst in phouses[M][1].items():
                reasons[h] += [f"(mahadasha) {x}" for x in lst]
            rel = (A.sign[X] - A.sign[M]) % 12 + 1
            tone = tones[X][0] + 0.5 * tones[M][0]
            trace = list(tones[X][1])
            if M != X and rel in (6, 8, 12):
                tone -= 1.0
                trace.append(f"antardasha swami mahadasha swami se {rel}th: tanav ka yog")
            elif M != X and rel in (2,):
                tone -= 0.5
                trace.append("antardasha swami mahadasha swami se 2nd (2/12 sambandh)")
            elif M != X and rel in (1, 4, 5, 7, 9, 10):
                tone += 0.5
                trace.append(f"antardasha swami mahadasha swami se {rel}th: sahyog")
            for y in yoga_by_planet[X]:
                for h in y["domains"]:
                    w[h] += 0.6
                trace.append(f"{T.NAME[X]} '{y['name']}' yoga me shamil ({y['ref']})")
                tone += 0.3 * y["polarity"]
            mid = ad["start"] + (ad["end"] - ad["start"]) / 2
            ju_h = next(h for a, b, h in ju if a <= mid < b) if any(a <= mid < b for a, b, _ in ju) else None
            sa_list = [h for a, b, h in sa if a < ad["end"] and b > ad["start"]]
            sade = any(h in (12, 1, 2) for h in sa_list)
            extra = {}
            if transit:
                tt, twhy = transit_tone(ju, sa, max(ad["start"], birth), ad["end"])
                tone += tt
                trace += twhy
                extra["transit_tone"] = round(tt, 2)
            if sandhi and ad is md["antar"][-1]:
                tone -= 0.5
                trace.append("dasha sandhi: mahadasha ka aakhri antardasha (badlav ka nazuk samay)")
                extra["sandhi"] = True
            if relatives:
                extra["relative_alerts"] = relative_alerts(A, M, X)
            ranked = sorted((h for h in w if h not in exclude_houses_from_themes), key=lambda h: -w[h])
            top = ranked[:3]
            rows.append(dict(md=M, ad=X, start=max(ad["start"], since), end=ad["end"],
                             age_start=(max(ad["start"], since) - birth).days / 365.25,
                             age_end=(ad["end"] - birth).days / 365.25,
                             themes=[(h, (T.HOUSE_THEMES_CHILD if (max(ad["start"], birth) - birth).days / 365.25 < 16 else T.HOUSE_THEMES)[h], round(w[h], 2), reasons[h][:3]) for h in top],
                             tone=round(tone, 2), trace=trace, jupiter_house_from_moon=ju_h,
                             saturn_houses_from_moon=sorted(set(sa_list)), sade_sati=sade, **extra))
    return rows, ju, sa


def tone_label(t):
    if t >= 1.5:
        return "sahayak (anukool)"
    if t >= 0.25:
        return "mila-jula, jhukaav anukool"
    if t > -0.75:
        return "mila-jula"
    return "kasauti / sangharsh wala"
