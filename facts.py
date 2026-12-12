"""Chart facts for Parashari analysis (whole-sign houses from lagna).

Every table here is a fact taken from a named source; the reference is kept next to it.
"""
from core import SIGN_LORD, PLANETS, sign_of, navamsa_sign, dasamsa_sign

P7 = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NAME = {"Su": "Surya", "Mo": "Chandra", "Ma": "Mangal", "Me": "Budh", "Ju": "Guru",
        "Ve": "Shukra", "Sa": "Shani", "Ra": "Rahu", "Ke": "Ketu"}

# PVR textbook 3.3, Table 6 (pdf p.47)
OWN = {"Su": [4], "Mo": [3], "Ma": [0, 7], "Me": [2, 5], "Ju": [8, 11], "Ve": [1, 6], "Sa": [9, 10],
       "Ra": [10], "Ke": [7]}
EXALT = {"Su": 0, "Mo": 1, "Ma": 9, "Me": 5, "Ju": 3, "Ve": 11, "Sa": 6, "Ra": 2, "Ke": 8}
DEBIL = {p: (s + 6) % 12 for p, s in EXALT.items()}
MOOLA = {"Su": (4, 0, 20), "Mo": (1, 3, 30), "Ma": (0, 0, 12), "Me": (5, 15, 20), "Ju": (8, 0, 10),
         "Ve": (6, 0, 15), "Sa": (10, 0, 20)}

# PVR textbook 3.4, Table 7 (pdf p.49) natural relationships
FRIENDS = {"Su": "Mo Ma Ju", "Mo": "Su Me", "Ma": "Su Mo Ju", "Me": "Su Ve", "Ju": "Su Mo Ma",
           "Ve": "Me Sa", "Sa": "Me Ve"}
ENEMIES = {"Su": "Ve Sa", "Mo": "", "Ma": "Me", "Me": "Mo", "Ju": "Me Ve", "Ve": "Su Mo", "Sa": "Su Mo Ma"}

# PVR textbook 13.2, Table 30 (pdf p.179) functional nature by lagna
FUNCTIONAL = {
    0: ("", "Su Ma Ju", "", "Me Ve Sa"), 1: ("Sa", "Su Me Sa", "Ma", "Mo Ju Ve"),
    2: ("", "Ve", "Mo Me Sa", "Su Ma Ju"), 3: ("Ma", "Mo Ma Ju", "Su Sa", "Me Ve"),
    4: ("Ma", "Su Ma Ju", "Mo", "Me Ve Sa"), 5: ("", "Me Ve", "Su Sa", "Mo Ma Ju"),
    6: ("Sa", "Me Ve Sa", "", "Su Ma Ju"), 7: ("", "Mo Ju", "Su Ma", "Me Ve Sa"),
    8: ("", "Su Ma", "Mo Me Ju", "Ve Sa"), 9: ("Ve", "Ve Me Sa", "Su", "Ma Ju"),
    10: ("Ve", "Ve Sa", "Su Me", "Mo Ma Ju"), 11: ("", "Mo Ma", "Ju", "Su Me Ve Sa"),
}

# Graha drishti (special aspects), counted inclusively; all planets aspect the 7th
SPECIAL_ASPECTS = {"Ma": [4, 8], "Ju": [5, 9], "Sa": [3, 10]}
# Combustion orbs in degrees (retrograde value in brackets where it differs)
COMBUST = {"Mo": 12, "Ma": 17, "Me": (14, 12), "Ju": 11, "Ve": (10, 8), "Sa": 15}

# House significations used to map dasha lords to life areas (standard Parashari karakatva)
HOUSE_AREAS = {
    1: "self, health, body, overall direction", 2: "family, savings, speech, food",
    3: "effort, courage, siblings, communication, short travel", 4: "home, mother, property, vehicles, schooling, inner peace",
    5: "intelligence, higher learning, children, creativity, romance", 6: "competition, service, disease, debt, rivals",
    7: "marriage, spouse, partnerships, clients", 8: "obstacles, sudden change, research, hidden matters, longevity",
    9: "fortune, father, teachers, dharma, long travel", 10: "career, status, public role",
    11: "income, gains, networks, fulfilment of desires", 12: "expenses, losses, foreign lands, isolation, spirituality",
}
KENDRA, TRIKONA, DUSTHANA, UPACHAYA = {1, 4, 7, 10}, {1, 5, 9}, {6, 8, 12}, {3, 6, 10, 11}


class Facts:
    def __init__(self, chart):
        self.c = chart
        self.lagna_sign = sign_of(chart.lagna)
        self.lon = {p: chart.planets[p][0] for p in PLANETS}
        self.speed = {p: chart.planets[p][1] for p in PLANETS}
        self.sign = {p: sign_of(self.lon[p]) for p in PLANETS}
        self.house = {p: (self.sign[p] - self.lagna_sign) % 12 + 1 for p in PLANETS}
        self.d9 = {p: navamsa_sign(self.lon[p]) for p in PLANETS}
        self.d10 = {p: dasamsa_sign(self.lon[p]) for p in PLANETS}

    # ---- houses and lords
    def sign_of_house(self, h):
        return (self.lagna_sign + h - 1) % 12

    def lord(self, h):
        return SIGN_LORD[self.sign_of_house(h)]

    def houses_owned(self, p):
        return sorted(h for h in range(1, 13) if self.lord(h) == p)

    def occupants(self, h, include_nodes=True):
        ps = PLANETS if include_nodes else P7
        return [p for p in ps if self.house[p] == h]

    def from_planet(self, ref, p):
        """House position of planet p counted from planet ref (1-12)."""
        return (self.sign[p] - self.sign[ref]) % 12 + 1

    # ---- dignity
    def dignity(self, p):
        s, deg = self.sign[p], self.lon[p] % 30
        if p in MOOLA and s == MOOLA[p][0] and MOOLA[p][1] <= deg < MOOLA[p][2]:
            return "moolatrikona"
        if s == EXALT.get(p):
            return "exalted"
        if s == DEBIL.get(p):
            return "debilitated"
        if s in OWN.get(p, []):
            return "own"
        if p in FRIENDS:
            lord = SIGN_LORD[s]
            if lord in FRIENDS[p].split():
                return "friend"
            if lord in ENEMIES[p].split():
                return "enemy"
            return "neutral"
        return "neutral"

    def strong_dignity(self, p):
        return self.dignity(p) in ("exalted", "moolatrikona", "own")

    def retro(self, p):
        return self.speed[p] < 0 and p not in ("Ra", "Ke")

    def combust(self, p):
        if p in ("Su", "Ra", "Ke"):
            return False
        orb = COMBUST[p]
        if isinstance(orb, tuple):
            orb = orb[1] if self.retro(p) else orb[0]
        d = abs((self.lon[p] - self.lon["Su"] + 180) % 360 - 180)
        return d <= orb

    # ---- natural nature
    def moon_waxing(self):
        return (self.lon["Mo"] - self.lon["Su"]) % 360 < 180

    def natural_benefic(self, p):
        if p in ("Ju", "Ve"):
            return True
        if p == "Mo":
            return self.moon_waxing()
        if p == "Me":
            return not any(self.sign[q] == self.sign["Me"] for q in ("Su", "Ma", "Sa", "Ra", "Ke"))
        return False

    def functional(self, p):
        if p in ("Ra", "Ke"):
            return "node"
        yk, fb, fn, fm = FUNCTIONAL[self.lagna_sign]
        if p in yk.split():
            return "yogakaraka"
        if p in fb.split():
            return "benefic"
        if p in fn.split():
            return "neutral"
        if p in fm.split():
            return "malefic"
        # Moon omitted for some movable lagnas: depends on phase (PVR 13.2)
        return "malefic" if self.moon_waxing() else "neutral"

    # ---- aspects (Parashari graha drishti, sign based)
    def aspects_house(self, p, h):
        dist = (h - self.house[p]) % 12 + 1
        return dist == 7 or dist in SPECIAL_ASPECTS.get(p, [])

    def aspects_planet(self, p, q):
        return p != q and self.aspects_house(p, self.house[q])

    def conjunct(self, p, q):
        return p != q and self.sign[p] == self.sign[q]

    def associated(self, p, q):
        """Conjunction, mutual aspect or exchange (PVR 11.7.1)."""
        if p == q:
            return False
        exchange = (self.sign[p] in OWN.get(q, []) and self.sign[q] in OWN.get(p, []))
        mutual = self.aspects_planet(p, q) and self.aspects_planet(q, p)
        return self.conjunct(p, q) or mutual or exchange
