"""Ashtakoota guna milan (36 points) from the Moon of the boy and the girl.

Tables follow the common North-Indian practice (Muhurta Chintamani tradition). Different panchangs differ by
0.5-1 point in Vashya, Yoni and Gana; the total and the Nadi/Bhakoot verdicts are what people act on.
This scoring has not been back-tested against real marriage outcomes; the website says so.
"""
from core import compute_chart, nak_of, sign_of, NAK_SPAN
import doshas
from facts import Facts

SIGNS_HI = ["Mesh", "Vrishabh", "Mithun", "Kark", "Simha", "Kanya", "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbh", "Meen"]
NAK_HI = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
          "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mool",
          "Purva Ashadha", "Uttara Ashadha", "Shravan", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
          "Uttara Bhadrapada", "Revati"]
LORD = ["Ma", "Ve", "Me", "Mo", "Su", "Me", "Ve", "Ma", "Ju", "Sa", "Sa", "Ju"]
LORD_HI = {"Su": "Surya", "Mo": "Chandra", "Ma": "Mangal", "Me": "Budh", "Ju": "Guru", "Ve": "Shukra", "Sa": "Shani"}

VARNA = [2, 1, 0, 3, 2, 1, 0, 3, 2, 1, 0, 3]          # 3 Brahmin, 2 Kshatriya, 1 Vaishya, 0 Shudra
VARNA_HI = ["Shudra", "Vaishya", "Kshatriya", "Brahmin"]

# Vashya groups: C chatushpad, M manav, J jalchar, V vanchar, K keet
VASHYA_SCORE = {"C": {"C": 2, "M": 1, "J": 1, "V": 0.5, "K": 1},
                "M": {"C": 1, "M": 2, "J": 0.5, "V": 0, "K": 1},
                "J": {"C": 1, "M": 0.5, "J": 2, "V": 1, "K": 1},
                "V": {"C": 0.5, "M": 0, "J": 1, "V": 2, "K": 0},
                "K": {"C": 1, "M": 1, "J": 1, "V": 0, "K": 2}}
VASHYA_HI = {"C": "Chatushpad", "M": "Manav", "J": "Jalchar", "V": "Vanchar", "K": "Keet"}

YONI = ["Ashva", "Gaja", "Mesha", "Sarpa", "Sarpa", "Shwan", "Marjar", "Mesha", "Marjar", "Mushak", "Mushak", "Gau",
        "Mahisha", "Vyaghra", "Mahisha", "Vyaghra", "Mriga", "Mriga", "Shwan", "Vanar", "Nakul", "Vanar", "Simha",
        "Ashva", "Simha", "Gau", "Gaja"]
_Y = ["Ashva", "Gaja", "Mesha", "Sarpa", "Shwan", "Marjar", "Mushak", "Gau", "Mahisha", "Vyaghra", "Mriga", "Vanar", "Nakul", "Simha"]
_YM = [[4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1],
       [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
       [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
       [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
       [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
       [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
       [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
       [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
       [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
       [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
       [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
       [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
       [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
       [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4]]

GANA = "DMRMDMDDRRMMDRDRDRRMMDRRMMD"                  # D dev, M manushya, R rakshas, by nakshatra
GANA_HI = {"D": "Dev", "M": "Manushya", "R": "Rakshas"}
GANA_SCORE = {("D", "D"): 6, ("D", "M"): 6, ("D", "R"): 0, ("M", "D"): 5, ("M", "M"): 6, ("M", "R"): 0,
              ("R", "D"): 1, ("R", "M"): 0, ("R", "R"): 6}   # (boy, girl)

NADI_HI = ["Adi", "Madhya", "Antya"]

FRIEND = {"Su": ({"Mo", "Ma", "Ju"}, {"Ve", "Sa"}), "Mo": ({"Su", "Me"}, set()),
          "Ma": ({"Su", "Mo", "Ju"}, {"Me"}), "Me": ({"Su", "Ve"}, {"Mo"}),
          "Ju": ({"Su", "Mo", "Ma"}, {"Me", "Ve"}), "Ve": ({"Me", "Sa"}, {"Su", "Mo"}),
          "Sa": ({"Me", "Ve"}, {"Su", "Mo", "Ma"})}


def _rel(a, b):
    f, e = FRIEND[a]
    return "F" if b in f else "E" if b in e else "N"


def _vashya(sign, lon):
    deg = lon % 30
    if sign == 8:
        return "M" if deg < 15 else "C"
    if sign == 9:
        return "C" if deg < 15 else "J"
    return "CCMJVMMKxxMJ"[sign]


def _nadi(n):
    return [0, 1, 2, 2, 1, 0][n % 6]


def _tara_ok(frm, to):
    t = ((to - frm) % 27 + 1) % 9 or 9
    return t not in (3, 5, 7), t


def moon_facts(chart):
    lon = chart.planets["Mo"][0]
    s = sign_of(lon)
    n, pada, _ = nak_of(lon)
    return dict(lon=lon, sign=s, nak=n, pada=pada)


def milan(boy_chart, girl_chart):
    b, g = moon_facts(boy_chart), moon_facts(girl_chart)
    rows = []

    vb, vg = VARNA[b["sign"]], VARNA[g["sign"]]
    rows.append(dict(koot="Varna", max=1, score=1 if vb >= vg else 0,
                     boy=VARNA_HI[vb], girl=VARNA_HI[vg], meaning="Kaam aur swabhav ka star"))

    ab, ag = _vashya(b["sign"], b["lon"]), _vashya(g["sign"], g["lon"])
    rows.append(dict(koot="Vashya", max=2, score=VASHYA_SCORE[ab][ag], boy=VASHYA_HI[ab], girl=VASHYA_HI[ag],
                     meaning="Ek-doosre par prabhav aur aakarshan"))

    ok1, t1 = _tara_ok(g["nak"], b["nak"])
    ok2, t2 = _tara_ok(b["nak"], g["nak"])
    rows.append(dict(koot="Tara", max=3, score=1.5 * ok1 + 1.5 * ok2, boy=f"tara {t1}", girl=f"tara {t2}",
                     meaning="Bhaagya aur swasthya ka mel"))

    yb, yg = YONI[b["nak"]], YONI[g["nak"]]
    rows.append(dict(koot="Yoni", max=4, score=_YM[_Y.index(yb)][_Y.index(yg)], boy=yb, girl=yg,
                     meaning="Shaareerik aur swabhavik mel"))

    lb, lg = LORD[b["sign"]], LORD[g["sign"]]
    if lb == lg:
        gm = 5
    else:
        r = "".join(sorted(_rel(lb, lg) + _rel(lg, lb)))
        gm = {"FF": 5, "FN": 4, "NN": 3, "EF": 1, "EN": 0.5, "EE": 0}[r]
    rows.append(dict(koot="Graha Maitri", max=5, score=gm, boy=LORD_HI[lb], girl=LORD_HI[lg],
                     meaning="Mann aur vichaar ka mel"))

    gb, gg = GANA[b["nak"]], GANA[g["nak"]]
    rows.append(dict(koot="Gana", max=6, score=GANA_SCORE[(gb, gg)], boy=GANA_HI[gb], girl=GANA_HI[gg],
                     meaning="Swabhav (dev, manushya, rakshas)"))

    d = (g["sign"] - b["sign"]) % 12 + 1
    pair = tuple(sorted((d, 14 - d if d != 1 else 1)))
    bad = {(2, 12), (5, 9), (6, 8)}
    dist = sorted({d, (b["sign"] - g["sign"]) % 12 + 1})
    bhak_bad = tuple(dist) in bad
    bhak_cancel = bhak_bad and (lb == lg or (_rel(lb, lg) == "F" and _rel(lg, lb) == "F"))
    rows.append(dict(koot="Bhakoot", max=7, score=0 if bhak_bad else 7, boy=SIGNS_HI[b["sign"]], girl=SIGNS_HI[g["sign"]],
                     meaning="Prem, dhan aur parivaar", position=f"{dist[0]}/{dist[-1]}",
                     dosha=bhak_bad, cancelled=bhak_cancel))

    nb, ng = _nadi(b["nak"]), _nadi(g["nak"])
    nadi_bad = nb == ng
    nadi_cancel = nadi_bad and ((b["sign"] == g["sign"] and b["nak"] != g["nak"]) or
                                (b["nak"] == g["nak"] and b["sign"] != g["sign"]) or
                                (b["nak"] == g["nak"] and b["pada"] != g["pada"]))
    rows.append(dict(koot="Nadi", max=8, score=0 if nadi_bad else 8, boy=NADI_HI[nb], girl=NADI_HI[ng],
                     meaning="Santan aur swasthya", dosha=nadi_bad, cancelled=nadi_cancel))

    total = sum(r["score"] for r in rows)
    mb, mg = doshas.manglik(Facts(boy_chart)), doshas.manglik(Facts(girl_chart))
    m_b, m_g = mb["severity"] != "none", mg["severity"] != "none"
    if total >= 28:
        verdict = "Uttam milan"
    elif total >= 18:
        verdict = "Achha milan"
    else:
        verdict = "Kamzor milan (18 se kam)"
    notes = []
    if nadi_bad:
        notes.append("Nadi dosh hai" + (" (parihaar laagu)" if nadi_cancel else ""))
    if bhak_bad:
        notes.append("Bhakoot dosh hai" + (" (rashi-swami mitra hain, parihaar laagu)" if bhak_cancel else ""))
    if GANA_SCORE[(gb, gg)] == 0:
        notes.append("Gana dosh hai")
    if m_b != m_g:
        notes.append("Ek hi taraf Manglik hai")
    elif m_b and m_g:
        notes.append("Dono Manglik hain, dosh aapas me kat-ta hai")
    return dict(total=total, max=36, verdict=verdict, koots=rows, notes=notes,
                boy=dict(rashi=SIGNS_HI[b["sign"]], nakshatra=NAK_HI[b["nak"]], pada=b["pada"], manglik=mb),
                girl=dict(rashi=SIGNS_HI[g["sign"]], nakshatra=NAK_HI[g["nak"]], pada=g["pada"], manglik=mg),
                tested=False,
                caveat="Gun-milan paramparik niyam hai; ise asli vivahon ke data par parkha nahi gaya. Manglik ka "
                       "hamare data-test me koi asar nahi mila.")
