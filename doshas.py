"""Common dosha checks as popular software computes them (e.g. Tadhpatra's free kundli), with what our data says.

Manglik (Kuja dosha): natal Mars in house 1, 2, 4, 7, 8 or 12 counted from the lagna, from the Moon and from Venus
  (whole-sign). Severity "high" when from the lagna, "low" when only from the Moon or Venus. No cancellation rules.
Kaal Sarp: the seven planets measured from Rahu; all on one side of the Rahu-Ketu axis = "full", one outside =
  "partial". The type is named from Rahu's house (Anant ... Sheshnag).

Tested on AA-rated Astro-Databank people (dosha_test.py; see TESTED). The numbers go out with every result so a
reader sees that these labels did not predict marriage age or divorce in the data.
"""
from facts import Facts

HOUSES = (1, 2, 4, 7, 8, 12)
KS_TYPES = ["Anant", "Kulik", "Vasuki", "Shankhpal", "Padma", "Mahapadma", "Takshak", "Karkotak", "Shankhachud",
            "Ghatak", "Vishdhar", "Sheshnag"]
SEVEN = ("Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa")
# dosha_test.py, 15 Nov 2026: 1,890 AA-rated people with a Wikidata first-marriage date (VedAstro marriage file absent,
# so "divorce" = a second marriage). Age difference and divorce difference within birth-decade strata.
TESTED = {
    "Manglik from lagna": dict(n=953, share="50%", marriage_age_diff_years=-0.72, z=-1.45, remarriage="+3.6 pts", z_div=1.67),
    "Manglik from any of lagna/Moon/Venus": dict(n=1678, share="89%", marriage_age_diff_years=-1.11, z=-1.41, remarriage="-0.1 pts", z_div=-0.04),
    "Kaal Sarp full": dict(n=134, share="7%", marriage_age_diff_years=1.24, z=1.11, remarriage="-13.6 pts", z_div=-3.37),
    "Kaal Sarp full or partial": dict(n=674, share="36%", marriage_age_diff_years=0.18, z=0.34, remarriage="-0.6 pts", z_div=-0.26),
    "earlier test (VedAstro, 9,654 people)": "Kuja dosha from lagna: marriage 0.01 years later, z 0.05",
}


def manglik(f: Facts):
    ma = f.sign["Ma"]
    frm = {"lagna": f.lagna_sign, "moon": f.sign["Mo"], "venus": f.sign["Ve"]}
    h = {k: (ma - s) % 12 + 1 for k, s in frm.items()}
    on = {k: v in HOUSES for k, v in h.items()}
    sev = "high" if on["lagna"] else "low" if on["moon"] or on["venus"] else "none"
    return dict(houses=h, from_lagna=on["lagna"], from_moon=on["moon"], from_venus=on["venus"], severity=sev)


def kaal_sarp(f: Facts):
    ra = f.lon["Ra"]
    a, b = [], []
    for p in SEVEN:
        d = (f.lon[p] - ra) % 360
        if d not in (0, 180):
            (a if d < 180 else b).append(p)
    out = a if len(a) <= len(b) else b
    status = "full" if not out else "partial" if len(out) == 1 else "none"
    return dict(status=status, rahu_house=f.house["Ra"], type=KS_TYPES[f.house["Ra"] - 1], outside=out)


def check(chart):
    f = Facts(chart)
    return dict(manglik=manglik(f), kaal_sarp=kaal_sarp(f), tested=TESTED,
                note="Ye paramparik jaanch hain (bhang ke niyam nahi lagaye). AA-rated janm-samay wale logon par vivah ki umr aur "
                     "dobara vivah se milaane par Manglik ka koi asar nahi mila; 89% log kisi na kisi taraf se Manglik nikalte hain. "
                     "Poorn Kaal Sarp me dobara vivah ulta kam mila (134 log, ek dataset): 'kasht ka yog' wala daava data me nahi tikta.")
