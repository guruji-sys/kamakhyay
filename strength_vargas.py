"""Shadbala, Bhava bala and all divisional charts (D2-D60) via jyotishganit (MIT licence,
github.com/northtara/jyotishganit, Skyfield + NASA JPL DE421).

jyotishganit uses its own ayanamsa (True Chitra Paksha, Spica at 180°), about 1 arc-minute from
Lahiri; this only matters for a planet within ~1' of a varga boundary. Its DE421 kernel covers
1900-2053. Our own D9/D10 are compared with its D9/D10 and any mismatch is reported.
"""
from __future__ import annotations

import os
import shutil
from datetime import datetime

from skyfield.api import Star
import jyotishganit.core.astronomical as _ast

_src = os.path.join(os.path.dirname(__import__("skyfield_data").__file__), "data", "de421.bsp")
if not os.path.exists(os.path.join(_ast.DATA_DIR, "de421.bsp")):
    shutil.copy(_src, os.path.join(_ast.DATA_DIR, "de421.bsp"))
# Spica (HIP 65474), Hipparcos new reduction, given directly so no catalogue download is needed.
_ast._get_spica = lambda: Star(ra_hours=(13, 25, 11.5794), dec_degrees=(-11, 9, 40.759),
                               ra_mas_per_year=-42.35, dec_mas_per_year=-30.67, parallax_mas=13.06)
from jyotishganit import calculate_birth_chart, get_birth_chart_json  # noqa: E402

EN2HI = {"Aries": "Mesha", "Taurus": "Vrishabha", "Gemini": "Mithuna", "Cancer": "Karka", "Leo": "Simha",
         "Virgo": "Kanya", "Libra": "Tula", "Scorpio": "Vrishchika", "Sagittarius": "Dhanu",
         "Capricorn": "Makara", "Aquarius": "Kumbha", "Pisces": "Meena"}
PL = {"Sun": "Surya", "Moon": "Chandra", "Mars": "Mangal", "Mercury": "Budh", "Jupiter": "Guru",
      "Venus": "Shukra", "Saturn": "Shani", "Rahu": "Rahu", "Ketu": "Ketu"}
VARGA_USE = {"d2": "dhan", "d3": "bhai-behen", "d4": "bhagya, sampatti", "d7": "santaan", "d9": "vivah, dharma",
             "d10": "career", "d12": "mata-pita", "d16": "vahan, sukh", "d20": "upasana", "d24": "shiksha",
             "d27": "bal", "d30": "kasht", "d40": "maatri vansh", "d45": "pitri vansh", "d60": "poorva karma"}


def compute(y, mo, d, h, mi, s, tz, lat, lon, our_planets=None):
    if not 1900 <= y <= 2052:
        return dict(available=False, reason="jyotishganit ka JPL DE421 data 1900-2053 tak hi hai")
    j = get_birth_chart_json(calculate_birth_chart(datetime(y, mo, d, h, mi, int(s)), lat, lon, tz))
    occ = {o["celestialBody"]: o for hs in j["d1Chart"]["houses"] for o in hs.get("occupants", [])}
    shad = []
    for en, hi in PL.items():
        if en in ("Rahu", "Ketu"):
            continue
        sb = occ[en]["shadbala"]
        tot = sb["Shadbala"]
        shad.append(dict(planet=hi, sthana=sb["Sthanabala"]["Total"], dig=sb["Digbala"], kaala=sb["Kaalabala"]["Total"],
                         cheshta=sb["Cheshtabala"], naisargika=sb["Naisargikabala"], drik=sb["Drikbala"],
                         total_virupa=tot["Total"], rupas=tot["Rupas"], min_rupas=tot["MinRequired"],
                         ratio=round(tot["Rupas"] / tot["MinRequired"], 2), meets=tot["MeetsRequirement"] == "Yes",
                         ishta=sb["Ishtabala"], kashta=sb["Kashtabala"]))
    bhava = [dict(house=hs["number"], sign=EN2HI[hs["sign"]], bala=hs.get("bhavaBala")) for hs in j["d1Chart"]["houses"]]
    vargas = {}
    for k, ch in j["divisionalCharts"].items():
        row = {"Lagna": EN2HI[ch["ascendant"]["sign"]]}
        for hs in ch["houses"]:
            for o in hs.get("occupants", []):
                row[PL[o["celestialBody"]]] = EN2HI[o["sign"]]
        vargas[k.upper()] = dict(use=VARGA_USE.get(k, ""), signs=row)
    mismatch = []
    if our_planets:
        for p in our_planets:
            for v, key in (("D9", "d9"), ("D10", "d10")):
                theirs = vargas.get(v, {}).get("signs", {}).get(p["name"])
                if theirs and theirs != p[key]:
                    mismatch.append(f"{p['name']} {v}: engine {p[key]}, jyotishganit {theirs}")
    return dict(available=True, source="jyotishganit 0.1.7 (MIT), True Chitra Paksha ayanamsa",
                ayanamsa=round(j["ayanamsa"]["value"], 5), shadbala=shad, bhava_bala=bhava, vargas=vargas,
                d9_d10_mismatch=mismatch)
