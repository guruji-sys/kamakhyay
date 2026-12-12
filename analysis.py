"""Parashari chart analysis: houses, lordships, aspects, dignity, functional nature,
combustion, ashtakavarga. Whole-sign houses from lagna (Parashari convention)."""
from __future__ import annotations

from dataclasses import dataclass, field

from core import Chart, PLANETS, SIGN_LORD, sign_of, navamsa_sign, dasamsa_sign
import tables as T

KENDRA, TRIKONA, DUSTHANA, UPACHAYA = {1, 4, 7, 10}, {1, 5, 9}, {6, 8, 12}, {3, 6, 10, 11}


def ang(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


@dataclass
class Analysis:
    chart: Chart
    lagna_sign: int
    sign: dict = field(default_factory=dict)        # planet -> sign index
    house: dict = field(default_factory=dict)       # planet -> house from lagna (1..12)
    house_from_moon: dict = field(default_factory=dict)
    lords: dict = field(default_factory=dict)       # house -> lord
    owns: dict = field(default_factory=dict)        # planet -> [houses]
    aspects_houses: dict = field(default_factory=dict)  # planet -> [houses aspected]
    dignity: dict = field(default_factory=dict)
    relation_to_dispositor: dict = field(default_factory=dict)
    functional: dict = field(default_factory=dict)  # planet -> YK/FB/FN/FM
    combust: dict = field(default_factory=dict)
    retro: dict = field(default_factory=dict)
    waxing_moon: bool = True
    natural_benefics: set = field(default_factory=set)
    natural_malefics: set = field(default_factory=set)
    bav: dict = field(default_factory=dict)          # planet -> 12 bindus by sign
    sav: list = field(default_factory=list)
    d9: dict = field(default_factory=dict)
    d10: dict = field(default_factory=dict)

    # helpers
    def occupants(self, h):
        return [p for p in PLANETS if self.house[p] == h]

    def aspects(self, p, h):
        return h in self.aspects_houses[p]

    def associated(self, a, b):
        """Conjunction, mutual graha drishti, or exchange (PVR 11.7.1, p.130)."""
        if a == b:
            return None
        if self.sign[a] == self.sign[b]:
            return "yuti"
        if self.aspects(a, self.house[b]) and self.aspects(b, self.house[a]):
            return "parasparik drishti"
        if a in SIGN_LORD and b in SIGN_LORD:
            if SIGN_LORD[self.sign[a]] == b and SIGN_LORD[self.sign[b]] == a:
                return "parivartana"
        return None


def _dignity(p, lon):
    s, deg = sign_of(lon), lon % 30
    ex_s, _ = T.EXALT[p]
    if s == ex_s:
        if p in T.EXALT_RANGE_IN_MOOLA_SIGN and T.MOOLA[p] == s:
            lo, hi = T.EXALT_RANGE_IN_MOOLA_SIGN[p]
            if lo <= deg < hi:
                return "uchcha"
        else:
            return "uchcha"
    if s == T.DEBIL[p][0]:
        return "neecha"
    if s == T.MOOLA[p] and p in T.MOOLA_RANGE:
        lo, hi = T.MOOLA_RANGE[p]
        if lo <= deg < hi:
            return "moolatrikona"
    elif s == T.MOOLA[p]:
        return "moolatrikona"
    if s in T.OWN[p]:
        return "swagrahi"
    return None


def analyse(chart: Chart) -> Analysis:
    A = Analysis(chart, sign_of(chart.lagna))
    L = A.lagna_sign
    for p in PLANETS:
        lon, spd = chart.planets[p]
        A.sign[p] = sign_of(lon)
        A.house[p] = (A.sign[p] - L) % 12 + 1
        A.retro[p] = spd < 0 and p not in ("Ra", "Ke")
        A.d9[p] = navamsa_sign(lon)
        A.d10[p] = dasamsa_sign(lon)
    for p in PLANETS:
        A.house_from_moon[p] = (A.sign[p] - A.sign["Mo"]) % 12 + 1
    for h in range(1, 13):
        A.lords[h] = SIGN_LORD[(L + h - 1) % 12]
    A.owns = {p: [h for h in range(1, 13) if A.lords[h] == p] for p in PLANETS}
    for p in PLANETS:
        A.aspects_houses[p] = [((A.house[p] - 1 + n - 1) % 12) + 1 for n in T.ASPECTS[p]]
    # dignity and relation with dispositor (compound relationship, PVR Tables 7-8)
    for p in PLANETS:
        A.dignity[p] = _dignity(p, chart.planets[p][0])
        disp = SIGN_LORD[A.sign[p]]
        if p in T.PLANETS7 and disp != p:
            nat = "F" if disp in T.FRIENDS[p] else ("E" if disp in T.ENEMIES[p] else "N")
            gap = (A.sign[disp] - A.sign[p]) % 12 + 1
            A.relation_to_dispositor[p] = T.COMPOUND[(nat, gap in T.TEMP_FRIEND_HOUSES)]
    # waxing moon and natural benefic/malefic sets
    elong = (chart.planets["Mo"][0] - chart.planets["Su"][0]) % 360
    A.waxing_moon = elong < 180
    A.natural_benefics = {"Ju", "Ve", "Me"} | ({"Mo"} if A.waxing_moon else set())
    A.natural_malefics = {"Su", "Ma", "Sa", "Ra", "Ke"} | (set() if A.waxing_moon else {"Mo"})
    # functional nature (PVR Table 30). Rahu/Ketu follow their dispositor.
    f = T.FUNCTIONAL[T.SIGN_SHORT[L]]
    for p in PLANETS:
        q = SIGN_LORD[A.sign[p]] if p in ("Ra", "Ke") else p
        if q in f["yk"]:
            A.functional[p] = "YK"
        elif q in f["fb"]:
            A.functional[p] = "FB"
        elif q in f["fm"]:
            A.functional[p] = "FM"
        elif q in f["fn"]:
            A.functional[p] = "FN"
        else:  # Moon for movable lagnas: waxing + kendra lordship -> FM, waning -> FN (PVR p.166-167)
            A.functional[p] = "FM" if A.waxing_moon else "FN"
        if p in ("Ra", "Ke"):
            A.functional[p] += "*"   # * = derived via dispositor
    # combustion
    su = chart.planets["Su"][0]
    for p in ["Mo", "Ma", "Me", "Ju", "Ve", "Sa"]:
        orb = T.COMBUST_RETRO.get(p, T.COMBUST[p]) if A.retro[p] else T.COMBUST[p]
        A.combust[p] = ang(chart.planets[p][0], su) <= orb
    # ashtakavarga (PVR Tables 19-26). Reference "La" = lagna sign.
    ref_sign = {**{p: A.sign[p] for p in T.PLANETS7}, "La": L}
    for p in T.PLANETS7:
        b = [0] * 12
        for ref, flags in T.ASHTAKAVARGA[p].items():
            for h in range(12):
                if flags[h]:
                    b[(ref_sign[ref] + h) % 12] += 1
        A.bav[p] = b
    A.sav = [sum(A.bav[p][s] for p in T.PLANETS7) for s in range(12)]
    assert sum(A.sav) == 337
    return A
