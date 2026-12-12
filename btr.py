"""Birth-time rectification (KP "time of birth" method).

Method (credited): the classic KP web rectification approach, as documented in the MIT-licensed
kpastro project (github.com/Rituparno-Majumdar/kp-astrology, rectification.py). This file is an
independent implementation of that method on this engine's own chart code; no code was copied.

For every candidate birth minute in a window:
- Lagna sub-lord (LSL) testimony: +2 if the LSL signifies the event's primary house,
  +1 per secondary house it signifies, multiplied by a specificity weight
  1 - (n - 3) / 9 (clamped 0..1), where n = number of houses the LSL signifies.
- Dasha testimony: Vimshottari MD / AD / PD lords running on the event date (computed from the
  candidate's own Moon) score 1 / 1 / 0.5 for the primary house and a quarter of that per
  secondary house. An event no dasha lord confirms is a "strike".
- total = LSL + 0.5 * dasha, summed over events.
Weights are heuristics, not calibrated on outcome data. The band reported is the shortest run of
minutes holding 75% of a softmax (T=1.5) over scores: a descriptive band, not a statistical interval.

KP planet significations used (Grah nirdeshan, strongest first): houses occupied by the planet's
star lord, houses occupied by the planet, houses owned by the star lord, houses owned by the
planet. Rahu/Ketu also carry their sign lord's houses.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from core import (Birth, Config, compute_chart, sub_of, nak_of, house_of, sign_of, SIGN_LORD, PLANETS,
                  DASHA_ORDER, DASHA_YEARS, NAK_SPAN, navamsa_sign, dasamsa_sign, SIGNS, dms)

# Event type -> (primary house, secondary houses). KP house groups; see GAPS.md for the
# KP Reader IV/VI check still pending. Death-related events are deliberately not offered.
EVENT_TYPES = {
    "marriage": (7, (2, 11), "Vivah"),
    "childbirth": (5, (2, 11), "Santaan janm"),
    "job_start": (10, (2, 6, 11), "Pehli naukri / naukri lagna"),
    "promotion": (10, (6, 11), "Padonnati"),
    "job_change": (10, (3, 12), "Naukri badalna / transfer"),
    "business_start": (7, (10, 11), "Vyapaar shuru"),
    "property": (4, (11, 12), "Ghar / zameen kharidna"),
    "vehicle": (4, (11,), "Vahan kharidna"),
    "education_milestone": (4, (9, 11), "Shiksha poori / degree"),
    "higher_education": (9, (4, 11), "Uchch shiksha mein pravesh"),
    "foreign_travel": (12, (3, 9), "Videsh yatra"),
    "relocation": (3, (12,), "Shehar badalna"),
    "major_gain": (11, (2,), "Bada laabh"),
    "major_loss": (12, (8,), "Bada nuksaan"),
    "hospitalisation": (6, (8, 12), "Bimari / hospital"),
    "separation": (6, (12, 1, 10), "Alagaav / talaak"),
}
W = dict(lsl_primary=2.0, lsl_secondary=1.0, dasha=(1.0, 1.0, 0.5), dasha_secondary_factor=0.25,
         dasha_weight=0.5, softmax_T=1.5, band_mass=0.75)


@dataclass
class Event:
    date: datetime            # local date of the event (time of day not needed)
    primary: int
    secondary: tuple = ()
    label: str = ""

    @classmethod
    def of(cls, date, kind=None, primary=None, secondary=(), label=""):
        if kind:
            p, s, lab = EVENT_TYPES[kind]
            return cls(date, p, tuple(s), label or lab)
        return cls(date, int(primary), tuple(int(x) for x in secondary), label or f"bhava {primary}")


def planet_significations(chart):
    c = chart.cusps
    occ = {p: house_of(chart.planets[p][0], c) for p in PLANETS}
    owns = {p: {h + 1 for h in range(12) if SIGN_LORD[sign_of(c[h])] == p} for p in PLANETS}
    out = {}
    for p in PLANETS:
        star = nak_of(chart.planets[p][0])[2]
        hs = {occ[star], occ[p]} | owns[star] | owns[p]
        if p in ("Ra", "Ke"):
            sl = SIGN_LORD[sign_of(chart.planets[p][0])]
            hs |= {occ[sl]} | owns[sl]
        out[p] = hs
    return out


def dasha_lords_at(chart, when_utc: datetime):
    """Vimshottari MD, AD, PD lords at a moment, from this chart's Moon."""
    moon = chart.planets["Mo"][0]
    idx = int(moon // NAK_SPAN)
    frac = (moon - idx * NAK_SPAN) / NAK_SPAN
    yd = chart.cfg.dasha_year_days
    start = chart.birth.utc() - timedelta(days=frac * DASHA_YEARS[DASHA_ORDER[idx % 9]] * yd)
    t, i = start, idx % 9
    while True:
        md = DASHA_ORDER[i % 9]
        md_len = DASHA_YEARS[md] * yd
        if when_utc < t + timedelta(days=md_len):
            break
        t += timedelta(days=md_len)
        i += 1
    ta, j = t, i % 9
    for k in range(9):
        ad = DASHA_ORDER[(j + k) % 9]
        ad_len = md_len * DASHA_YEARS[ad] / 120.0
        if when_utc < ta + timedelta(days=ad_len):
            break
        ta += timedelta(days=ad_len)
    tp, a0 = ta, DASHA_ORDER.index(ad)
    for k in range(9):
        pd = DASHA_ORDER[(a0 + k) % 9]
        pd_len = ad_len * DASHA_YEARS[pd] / 120.0
        if when_utc < tp + timedelta(days=pd_len):
            break
        tp += timedelta(days=pd_len)
    return md, ad, pd


@dataclass
class Candidate:
    offset_min: float
    local: datetime
    lagna: str
    lsl: str
    d9_lagna: str
    d10_lagna: str
    score: float
    lsl_score: float
    dasha_score: float
    strikes: list = field(default_factory=list)
    per_event: list = field(default_factory=list)


def score_time(b: Birth, events, cfg: Config):
    ch = compute_chart(b, cfg)
    sig = planet_significations(ch)
    lsl = sub_of(ch.cusps[0])[1]
    n = len(sig[lsl])
    spec = max(0.0, min(1.0, 1 - (n - 3) / 9))
    lsl_total, dasha_total, strikes, per = 0.0, 0.0, [], []
    for e in events:
        ls = (W["lsl_primary"] * (e.primary in sig[lsl]) +
              W["lsl_secondary"] * sum(h in sig[lsl] for h in e.secondary)) * spec
        when = (e.date - timedelta(hours=b.tz_hours)).replace(tzinfo=timezone.utc)
        lords = dasha_lords_at(ch, when)
        ds, confirmed = 0.0, False
        for wgt, lord in zip(W["dasha"], lords):
            if e.primary in sig[lord]:
                ds += wgt
                confirmed = True
            ds += wgt * W["dasha_secondary_factor"] * sum(h in sig[lord] for h in e.secondary)
        if not confirmed:
            strikes.append(e.label)
        lsl_total += ls
        dasha_total += ds
        per.append(dict(event=e.label, date=f"{e.date:%Y-%m-%d}", houses=[e.primary, *e.secondary],
                        dasha="-".join(lords), lsl_points=round(ls, 2), dasha_points=round(ds, 2),
                        confirmed=confirmed))
    local = datetime(b.year, b.month, b.day, b.hour, b.minute, int(b.second))
    return Candidate(0, local, SIGNS[sign_of(ch.lagna)] + " " + dms(ch.lagna % 30), lsl,
                     SIGNS[navamsa_sign(ch.lagna)], SIGNS[dasamsa_sign(ch.lagna)],
                     round(lsl_total + W["dasha_weight"] * dasha_total, 3), round(lsl_total, 3),
                     round(dasha_total, 3), strikes, per)


def rectify(b: Birth, events, window_min=30, step_min=1.0, cfg: Config | None = None):
    cfg = cfg or Config(ayanamsa="KP")
    cands = []
    steps = int(window_min / step_min)
    for k in range(-steps, steps + 1):
        off = k * step_min
        c = score_time(b.shifted(off), events, cfg)
        c.offset_min = off
        cands.append(c)
    # softmax band
    mx = max(c.score for c in cands)
    wts = [math.exp((c.score - mx) / W["softmax_T"]) for c in cands]
    tot = sum(wts)
    probs = [w / tot for w in wts]
    best_len, band = None, (0, 0)
    for i in range(len(cands)):
        s = 0.0
        for j in range(i, len(cands)):
            s += probs[j]
            if s >= W["band_mass"]:
                if best_len is None or (j - i) < best_len:
                    best_len, band = j - i, (i, j)
                break
    # segments of identical (LSL, score)
    segs = []
    for c in cands:
        if segs and segs[-1]["lsl"] == c.lsl and segs[-1]["score"] == c.score:
            segs[-1]["to"] = c.local
        else:
            segs.append(dict(frm=c.local, to=c.local, lsl=c.lsl, score=c.score, d9=c.d9_lagna,
                             d10=c.d10_lagna, strikes=len(c.strikes)))
    top = sorted(cands, key=lambda c: (-c.score, len(c.strikes), abs(c.offset_min)))
    return dict(candidates=cands, segments=segs, band=(cands[band[0]].local, cands[band[1]].local),
                best=top[0], ranked=top[:10])
