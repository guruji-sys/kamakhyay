"""Rule tables for the Parashari layer, each with its source.

PVR = P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated Approach" (author's free release).
Page numbers are the book's printed page numbers.
"""
import os
import re

PLANETS7 = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NAME = {"Su": "Surya", "Mo": "Chandra", "Ma": "Mangal", "Me": "Budh", "Ju": "Guru",
        "Ve": "Shukra", "Sa": "Shani", "Ra": "Rahu", "Ke": "Ketu"}
SIGN_SHORT = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]
S = {s: i for i, s in enumerate(SIGN_SHORT)}

# ---- Dignities. Source: PVR Table 6, p.34-35
# own signs, exaltation sign + deep degree, debilitation sign + deep degree, moolatrikona sign
OWN = {"Su": [S["Le"]], "Mo": [S["Cn"]], "Ma": [S["Ar"], S["Sc"]], "Me": [S["Ge"], S["Vi"]],
       "Ju": [S["Sg"], S["Pi"]], "Ve": [S["Ta"], S["Li"]], "Sa": [S["Cp"], S["Aq"]],
       "Ra": [S["Aq"]], "Ke": [S["Sc"]]}
EXALT = {"Su": (S["Ar"], 10), "Mo": (S["Ta"], 3), "Ma": (S["Cp"], 28), "Me": (S["Vi"], 15),
         "Ju": (S["Cn"], 5), "Ve": (S["Pi"], 27), "Sa": (S["Li"], 20),
         "Ra": (S["Ge"], None), "Ke": (S["Sg"], None)}
DEBIL = {p: ((s + 6) % 12, d) for p, (s, d) in EXALT.items()}
MOOLA = {"Su": S["Le"], "Mo": S["Ta"], "Ma": S["Ar"], "Me": S["Vi"], "Ju": S["Sg"],
         "Ve": S["Li"], "Sa": S["Aq"], "Ra": S["Vi"], "Ke": S["Pi"]}
# Degree ranges inside shared signs. PVR p.35 points (1)-(7).
# Note: PVR point (3) prints "first 12° of Le" for Mars; that is a misprint for Ar
# (Mars' moolatrikona is Ar, per Table 6 on the same page).
MOOLA_RANGE = {"Su": (0, 20), "Mo": (3, 30), "Ma": (0, 12), "Me": (15, 20), "Ju": (0, 10),
               "Ve": (0, 15), "Sa": (0, 20)}
EXALT_RANGE_IN_MOOLA_SIGN = {"Mo": (0, 3), "Me": (0, 15)}

# ---- Natural relationships. Source: PVR Table 7, p.37
FRIENDS = {"Su": ["Mo", "Ma", "Ju"], "Mo": ["Su", "Me"], "Ma": ["Su", "Mo", "Ju"],
           "Me": ["Su", "Ve"], "Ju": ["Su", "Mo", "Ma"], "Ve": ["Me", "Sa"], "Sa": ["Me", "Ve"]}
ENEMIES = {"Su": ["Ve", "Sa"], "Mo": [], "Ma": ["Me"], "Me": ["Mo"], "Ju": ["Me", "Ve"],
           "Ve": ["Su", "Mo"], "Sa": ["Su", "Mo", "Ma"]}
# Temporary friends: planets in 2,3,4,10,11,12 from a planet. PVR 3.4.2, p.37
TEMP_FRIEND_HOUSES = {2, 3, 4, 10, 11, 12}
# Compound: PVR Table 8, p.38
COMPOUND = {("F", True): "Adhimitra", ("F", False): "Sama", ("N", True): "Mitra",
            ("N", False): "Shatru", ("E", True): "Sama", ("E", False): "Adhishatru"}

# ---- Graha drishti. Source: PVR 10.2, p.100
ASPECTS = {"Su": [7], "Mo": [7], "Me": [7], "Ve": [7], "Ma": [4, 7, 8], "Ju": [5, 7, 9],
           "Sa": [3, 7, 10], "Ra": [7], "Ke": [7]}   # Rahu/Ketu 5/9 is a school variant; off by default

# ---- Functional nature per lagna. Source: PVR Table 30, p.167
# Moon is left out for movable lagnas by PVR (depends on waxing/waning) -> resolved in analysis.
FUNCTIONAL = {
    "Ar": dict(yk=[], fb=["Su", "Ma", "Ju"], fn=[], fm=["Me", "Ve", "Sa"]),
    "Ta": dict(yk=["Sa"], fb=["Su", "Me", "Sa"], fn=["Ma"], fm=["Mo", "Ju", "Ve"]),
    "Ge": dict(yk=[], fb=["Ve"], fn=["Mo", "Me", "Sa"], fm=["Su", "Ma", "Ju"]),
    "Cn": dict(yk=["Ma"], fb=["Mo", "Ma", "Ju"], fn=["Su", "Sa"], fm=["Me", "Ve"]),
    "Le": dict(yk=["Ma"], fb=["Su", "Ma", "Ju"], fn=["Mo"], fm=["Me", "Ve", "Sa"]),
    "Vi": dict(yk=[], fb=["Me", "Ve"], fn=["Su", "Sa"], fm=["Mo", "Ma", "Ju"]),
    "Li": dict(yk=["Sa"], fb=["Me", "Ve", "Sa"], fn=[], fm=["Su", "Ma", "Ju"]),
    "Sc": dict(yk=[], fb=["Mo", "Ju"], fn=["Su", "Ma"], fm=["Me", "Ve", "Sa"]),
    "Sg": dict(yk=[], fb=["Su", "Ma"], fn=["Mo", "Me", "Ju"], fm=["Ve", "Sa"]),
    "Cp": dict(yk=["Ve"], fb=["Ve", "Me", "Sa"], fn=["Su"], fm=["Ma", "Ju"]),
    "Aq": dict(yk=["Ve"], fb=["Ve", "Sa"], fn=["Su", "Me"], fm=["Mo", "Ma", "Ju"]),
    "Pi": dict(yk=[], fb=["Mo", "Ma"], fn=["Ju"], fm=["Su", "Me", "Ve", "Sa"]),
}

# ---- Combustion orbs (degrees from Sun). Standard Surya Siddhanta values;
# PVR uses combustion (p.110, p.127) but does not tabulate orbs. Retrograde values in brackets.
COMBUST = {"Mo": 12, "Ma": 17, "Me": 14, "Ju": 11, "Ve": 10, "Sa": 15}
COMBUST_RETRO = {"Me": 12, "Ve": 8}

# ---- House significations. Source: PVR 7.2, p.67-68 (short labels, own words)
HOUSE_THEMES = {
    1: "sharir, swabhav, pehchaan, swasthya ki neenv",
    2: "dhan, parivaar, vaani, bhojan",
    3: "parakram, chhote bhai-behen, sampark, likhna-bolna, chhoti yatra",
    4: "ghar, maa, vahan, zameen-jaaydaad, mann ki shanti, shuruaati shiksha",
    5: "buddhi, padhai, santaan, prem, mantra, poorva punya",
    6: "naukri/seva, pratiyogita, shatru, rog, karz",
    7: "vivah, jeevansaathi, saajhedaari, vyapaar, lambi yatra",
    8: "achanak badlav, rukavatein, gupt vidya, virasat/bina kamaya dhan",
    9: "bhagya, pita, guru, dharm, uchch shiksha, videsh yatra",
    10: "karya, career, pad-pratishtha, samaaj me aacharan",
    11: "aay, laabh, ichhapurti, mitra, bade bhai-behen",
    12: "kharch, nuksaan, videsh/ghar se door rehna, neend, adhyatm",
}
# Age-appropriate wording for childhood rows (same houses, PVR 7.2 meanings that fit a child)
HOUSE_THEMES_CHILD = {
    1: "sharir, swasthya, swabhav", 2: "parivaar ka mahaul, bolna, khaan-paan",
    3: "bhai-behen, khel-kood, himmat", 4: "ghar, maa, school ki shuruaat, mann",
    5: "padhai, buddhi, rachnatmakta", 6: "swasthya par dhyan, pratiyogita, jhagde",
    7: "doosron se mel-jol, yatra", 8: "achanak badlav, ghar ka sthaan badalna, rukavat",
    9: "pita, guru/teacher, bhagya, dharmik mahaul", 10: "padhai me pradarshan, pehchaan",
    11: "dost, laabh, ichhapurti", 12: "kharch, ghar se door rehna, neend",
}
# Natural karakas -> houses. Source: PVR Table 16, p.83-84
KARAKA_HOUSES = {"Su": [1, 5, 9, 10], "Mo": [1, 4, 11], "Ma": [3, 4, 5, 6], "Me": [2, 4, 5, 10, 11],
                 "Ju": [2, 4, 5, 9, 11], "Ve": [4, 7, 12], "Sa": [5, 6, 8, 12], "Ra": [6, 8, 9],
                 "Ke": [8, 9, 12]}

# ---- Transit results from janma rasi (Moon sign). Source: PVR Tables 53-59, p.315-318
TRANSIT_GOOD = {"Su": {3, 6, 10, 11}, "Mo": {1, 3, 6, 7, 10, 11}, "Ma": {3, 6, 11},
                "Me": {2, 4, 6, 8, 10, 11}, "Ju": {2, 5, 7, 9, 11}, "Ve": {1, 2, 3, 4, 5, 9, 11, 12},
                "Sa": {3, 6, 11}}
TRANSIT_NOTE = {
    "Ju": {1: "dhan va buddhi me kami, bhatakna", 2: "sukh, ghar me sauhaard, safalta",
           3: "rukavat, pad me girawat, yatra", 4: "pareshani, haar, nuksaan",
           5: "santaan sukh, buddhi, samriddhi", 6: "mansik bechaini, shatru, chinta",
           7: "swasthya, sukh, kalyan", 8: "rog, dukh, kasht", 9: "safalta, dhan, dharm",
           10: "pad va dhan ki haani, bhatakna", 11: "swasthya va pad me sudhar, sukh",
           12: "pratishtha me girawat, shok"},
    "Sa": {1: "chinta, videsh yatra", 2: "kamzori, asantosh", 3: "dhan, swasthya, safalta",
           4: "parivaar se doori, pet ki takleef", 5: "santaan se doori, kalah",
           6: "rog va shatru se mukti, safalta", 7: "bhatakna, jeevansaathi se kalah",
           8: "kasht, pad va santulan ki haani", 9: "rog, kasht, pad ki haani",
           10: "dhan haani, career me badlav, aalasya", 11: "dhan, safalta, laabh",
           12: "dukh, nuksaan, nirasha"},
}


# ---- Ashtakavarga tables. Authority: Brihat Jataka ch.IX (1905 English, public domain).
# Parsed from PVR Tables 19-26 (p.146-150), then 3 misprints in PVR corrected against BJ (data/ashtakavarga.json).
def _parse_ashtakavarga(path):
    lines = open(path, encoding="utf8", errors="ignore").read().splitlines()
    names = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Lagna"]
    codes = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "La"]
    out = {}
    for name, code in zip(names, codes):
        idx = next(i for i, l in enumerate(lines) if re.search(rf"Definition of {name}'?s Ashtakavarga", l))
        rows = []
        for l in lines[idx + 1: idx + 30]:
            m = re.match(r"^\s*(\d{1,2})(st|nd|rd|th)\s+((?:[01]\s+){7}[01])\s*$", l)
            if m:
                rows.append([int(x) for x in m.group(3).split()])
            if len(rows) == 12:
                break
        assert len(rows) == 12, (name, len(rows))
        # table[ref][house] = 1 if benefic
        out[code] = {ref: [rows[h][j] for h in range(12)] for j, ref in enumerate(codes)}
    return out


_HERE = os.path.dirname(os.path.abspath(__file__))
PVR_TEXT = os.path.join(_HERE, "..", "ocr", "pvr", "full.txt")
_AV_JSON = os.path.join(_HERE, "data", "ashtakavarga.json")  # BJ-verified; see corrections inside
if os.path.exists(_AV_JSON):
    import json as _json
    ASHTAKAVARGA = _json.load(open(_AV_JSON))["tables"]
else:  # regenerate from the textbook text
    ASHTAKAVARGA = _parse_ashtakavarga(PVR_TEXT)
# Published totals used as a check (benefic places per planet; SAV = 337)
AV_TOTALS = {"Su": 48, "Mo": 49, "Ma": 39, "Me": 54, "Ju": 56, "Ve": 52, "Sa": 39}
for _p, _t in AV_TOTALS.items():
    _s = sum(sum(v) for v in ASHTAKAVARGA[_p].values())
    assert _s == _t, f"Ashtakavarga table for {_p} parsed with {_s} places, expected {_t}"
