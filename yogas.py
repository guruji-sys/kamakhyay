"""Yoga rules. Every rule cites its source; result lines are short paraphrases in own words.

Source for all rules here: PVR textbook ch.11 (p.112-144), section noted per rule.
Each rule returns None (absent) or a dict with the planets that form it (used for timing:
PVR 16.5.3 - yogas give results in the dashas of the planets forming them).
"""
from analysis import Analysis, KENDRA, TRIKONA, DUSTHANA, UPACHAYA
from core import PLANETS, SIGN_LORD

P7 = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
RULES = []


def rule(rid, name, ref, domains, result, polarity=+1, timeline=True):
    # timeline=False: shown in the report but not fed into the dasha timeline (keeps frozen v0.2 outputs reproducible)
    def deco(fn):
        RULES.append(dict(id=rid, name=name, ref=ref, domains=domains, result=result,
                          polarity=polarity, timeline=timeline, fn=fn))
        return fn
    return deco


def in_house_from(A, ref_planet, n, exclude=()):
    target = (A.sign[ref_planet] + n - 1) % 12
    return [p for p in P7 if A.sign[p] == target and p not in exclude and p != ref_planet]


# ---------------- Ravi yogas (PVR 11.2, p.112-113)
@rule("Y.RAVI.VESI", "Vesi", "PVR 11.2.1 p.112", [1], "santulit drishtikon, satyavadi; kam dhan me bhi santusht")
def vesi(A):
    p = in_house_from(A, "Su", 2, exclude=("Mo",))
    return {"planets": ["Su"] + p} if p else None


@rule("Y.RAVI.VOSI", "Vosi (Vasi)", "PVR 11.2.2 p.112", [1, 10], "kushal, daani, prasiddh, vidvaan")
def vosi(A):
    p = in_house_from(A, "Su", 12, exclude=("Mo",))
    return {"planets": ["Su"] + p} if p else None


@rule("Y.RAVI.UBHAYA", "Ubhayachari", "PVR 11.2.3 p.112", [1, 10], "sukh-suvidha, ucch sthiti")
def ubhaya(A):
    a, b = in_house_from(A, "Su", 2, ("Mo",)), in_house_from(A, "Su", 12, ("Mo",))
    return {"planets": ["Su"] + a + b} if a and b else None


@rule("Y.RAVI.BUDHADITYA", "Budha-Aditya", "PVR 11.2.4 p.113", [5, 10], "buddhimaan, har kaam me kushal, pratishtha")
def budhaditya(A):
    if A.sign["Su"] == A.sign["Me"]:
        return {"planets": ["Su", "Me"], "note": "Budh ast (combust) hai, isliye yoga kamzor" if A.combust["Me"] else ""}
    return None


# ---------------- Chandra yogas (PVR 11.3, p.113-115)
@rule("Y.CHANDRA.SUNAPHA", "Sunapha", "PVR 11.3.1 p.114", [2, 11], "swayam kamaya dhan, buddhi, yash")
def sunapha(A):
    p = in_house_from(A, "Mo", 2, exclude=("Su",))
    return {"planets": ["Mo"] + p} if p else None


@rule("Y.CHANDRA.ANAPHA", "Anapha", "PVR 11.3.2 p.114", [1], "achha swasthya, charitra, pratishtha, sukh-suvidha")
def anapha(A):
    p = in_house_from(A, "Mo", 12, exclude=("Su",))
    return {"planets": ["Mo"] + p} if p else None


@rule("Y.CHANDRA.DURADHARA", "Duradhara", "PVR 11.3.3 p.114", [2, 4], "anek sukh, daan-vritti, dhan va vahan")
def duradhara(A):
    a, b = in_house_from(A, "Mo", 2, ("Su",)), in_house_from(A, "Mo", 12, ("Su",))
    return {"planets": ["Mo"] + a + b} if a and b else None


@rule("Y.CHANDRA.KEMADRUMA", "Kemadruma", "PVR 11.3.4 p.114", [1, 2], "kathin parishram se safalta; doosre yogon ka phal ghatata hai", -1)
def kemadruma(A):
    near = [p for p in P7 if p not in ("Su", "Mo") and A.house_from_moon[p] in (1, 2, 12)]
    kendra = [p for p in P7 if p != "Mo" and A.house[p] in KENDRA]
    return {"planets": ["Mo"]} if not near and not kendra else None


@rule("Y.CHANDRA.CHANDRAMANGALA", "Chandra-Mangala", "PVR 11.3.5 p.115", [2, 11], "duniyadaari me tez, bhautik safalta")
def chandra_mangala(A):
    return {"planets": ["Mo", "Ma"]} if A.sign["Mo"] == A.sign["Ma"] else None


@rule("Y.CHANDRA.ADHI", "Adhi", "PVR 11.3.6 p.115", [10], "ucch pad, mantri/senapati jaisi sthiti")
def adhi(A):
    ben = [p for p in ("Me", "Ju", "Ve") if A.house_from_moon[p] in (6, 7, 8)]
    return {"planets": ["Mo"] + ben} if len(ben) == 3 else None


# ---------------- Pancha Mahapurusha (PVR 11.4, p.115-117)
def _mahapurusha(planet):
    def fn(A):
        ok = A.house[planet] in KENDRA and A.dignity[planet] in ("swagrahi", "uchcha", "moolatrikona")
        return {"planets": [planet]} if ok else None
    return fn


for _pl, _nm, _sec, _res in [("Ma", "Ruchaka", "11.4.1", "netritva, utsah, shatru par vijay"),
                             ("Me", "Bhadra", "11.4.2", "vidvatta, sudridh vaani, vyavasthit jeevan"),
                             ("Sa", "Sasa", "11.4.3", "buddhimaan, ghoomne wala, saahasi"),
                             ("Ve", "Malavya", "11.4.4", "sukh-sadhan, kala, achha swasthya"),
                             ("Ju", "Hamsa", "11.4.5", "aadhyatmik bal, sammaan, vaakpatuta")]:
    rule(f"Y.MP.{_nm.upper()}", _nm, f"PVR {_sec} p.116-117", [1, 10], _res)(_mahapurusha(_pl))


# ---------------- Nabhasa: Aasraya, Dala, Sankhya (PVR 11.5, p.117-123)
def _signs7(A):
    return {A.sign[p] for p in P7}


@rule("Y.NABHASA.ASRAYA", "Rajju / Musala / Nala", "PVR 11.5.1 p.118", [1], "sabhi graha ek hi prakaar ki rashi (char/sthir/dwiswabhav) me")
def asraya(A):
    q = {s % 3 for s in _signs7(A)}
    if len(q) == 1:
        return {"planets": P7, "variant": ["Rajju", "Musala", "Nala"][q.pop()]}
    return None


@rule("Y.NABHASA.MAALA", "Maala", "PVR 11.5.2 p.118", [4, 7], "sukhi jeevan, vastra-vahan-sukh")
def maala(A):
    k = [h for h in KENDRA if any(p in A.natural_benefics for p in A.occupants(h))]
    return {"planets": [p for h in k for p in A.occupants(h)]} if len(k) >= 3 else None


@rule("Y.NABHASA.SARPA", "Sarpa", "PVR 11.5.2 p.118", [1, 6], "kathinaiyan aur parishram; ashubh yoga", -1)
def sarpa(A):
    k = [h for h in KENDRA if A.occupants(h) and all(p in A.natural_malefics for p in A.occupants(h))]
    return {"planets": [p for h in k for p in A.occupants(h)]} if len(k) >= 3 else None


SANKHYA = {7: ("Veena", "sangeet-kala prem, kushal, netritva"), 6: ("Daama", "dhanvaan, prasiddh, paropkari"),
           5: ("Paasa", "karya me saksham, vaakpatu; bandhan/rukavat ka khatra"),
           4: ("Kedara", "khet/zameen se jud, sukhi, sahayak"), 3: ("Soola", "tez, saahasi, sangharsh"),
           2: ("Yuga", "parampara se alag raah, kasht"), 1: ("Gola", "balwaan par kasht")}


@rule("Y.NABHASA.SANKHYA", "Sankhya yoga", "PVR 11.5.4 p.121-122", [1], "saat grahon dwara ghiri rashiyon ki ginti par")
def sankhya(A):
    n = len(_signs7(A))
    nm, res = SANKHYA[n]
    return {"planets": P7, "variant": nm, "result_override": res}


# ---------------- Other popular yogas (PVR 11.6, p.123-129)
@rule("Y.GAJAKESARI", "Gaja-Kesari", "PVR 11.6 p.124", [1, 10, 9], "yash, dhan, buddhi, sthaayi kirti")
def gajakesari(A):
    if A.house_from_moon["Ju"] not in (1, 4, 7, 10):
        return None
    helped = any(A.sign[b] == A.sign["Ju"] or A.aspects(b, A.house["Ju"]) for b in ("Me", "Ve", "Mo") if b in A.natural_benefics)
    bad = A.dignity["Ju"] == "neecha" or A.combust.get("Ju") or A.relation_to_dispositor.get("Ju") in ("Shatru", "Adhishatru")
    return {"planets": ["Ju", "Mo"]} if helped and not bad else None


@rule("Y.GURUMANGALA", "Guru-Mangala", "PVR 11.6 p.124", [9], "dharmik aur urjavan, shakti sahi raah me")
def guru_mangala(A):
    return {"planets": ["Ju", "Ma"]} if (A.sign["Ju"] - A.sign["Ma"]) % 12 in (0, 6) else None


@rule("Y.AMALA", "Amala", "PVR 11.6 p.124", [10], "nirmal kirti, sammaan, paropkaar")
def amala(A):
    for ref in ("lagna", "Mo"):
        occ = [p for p in PLANETS if (A.house[p] if ref == "lagna" else A.house_from_moon[p]) == 10]
        if occ and all(p in A.natural_benefics for p in occ):
            return {"planets": occ, "note": f"10th from {ref}"}
    return None


@rule("Y.HARSHA", "Harsha (Viparita)", "PVR 11.6 p.129", [6], "sukhi, balwaan, shatru par haavi")
def harsha(A):
    return {"planets": [A.lords[6]]} if A.house[A.lords[6]] == 6 else None


@rule("Y.SARALA", "Sarala (Viparita)", "PVR 11.6 p.129", [8], "deerghayu, nirbhay, vidvaan, samriddh")
def sarala(A):
    return {"planets": [A.lords[8]]} if A.house[A.lords[8]] == 8 else None


@rule("Y.VIMALA", "Vimala (Viparita)", "PVR 11.6 p.129", [12], "kifaayati, swatantra, sukhi")
def vimala(A):
    return {"planets": [A.lords[12]]} if A.house[A.lords[12]] == 12 else None


@rule("Y.SARASWATI", "Saraswati", "PVR 11.6 p.127", [5, 2], "vidya, kushalta, dhan, prasiddhi")
def saraswati(A):
    good = KENDRA | TRIKONA | {2}
    ok = all(A.house[p] in good for p in ("Me", "Ju", "Ve"))
    ju_ok = A.dignity["Ju"] in ("swagrahi", "uchcha", "moolatrikona") or A.relation_to_dispositor.get("Ju") in ("Mitra", "Adhimitra")
    return {"planets": ["Me", "Ju", "Ve"]} if ok and ju_ok else None


@rule("Y.KHADGA", "Khadga", "PVR 11.6 p.125", [2, 9], "kushal, dhanvaan, bhagyashaali")
def khadga(A):
    ok = A.house[A.lords[2]] == 9 and A.house[A.lords[9]] == 2 and A.house[A.lords[1]] in KENDRA | TRIKONA
    return {"planets": [A.lords[2], A.lords[9]]} if ok else None


@rule("Y.SIVA", "Siva", "PVR 11.6 p.126", [9, 10], "buddhimaan, vijeta")
def siva(A):
    ok = A.house[A.lords[5]] == 9 and A.house[A.lords[9]] == 10 and A.house[A.lords[10]] == 5
    return {"planets": [A.lords[5], A.lords[9], A.lords[10]]} if ok else None


@rule("Y.TRILOCHANA", "Trilochana", "PVR 11.6 p.126", [1, 11], "dhan, buddhi, bina adhik rukavat ke safalta")
def trilochana(A):
    s = [A.sign[p] for p in ("Su", "Mo", "Ma")]
    ok = all((s[i] - s[j]) % 12 in (0, 4, 8) for i in range(3) for j in range(3)) and len(set(s)) == 3
    return {"planets": ["Su", "Mo", "Ma"]} if ok else None


@rule("Y.KALANIDHI", "Kalanidhi", "PVR 11.6 p.125", [2, 5], "charitra, sukh, swasthya, dhan, vidya")
def kalanidhi(A):
    if A.house["Ju"] not in (2, 5):
        return None
    ok = all(A.sign[x] == A.sign["Ju"] or A.aspects(x, A.house["Ju"]) for x in ("Me", "Ve"))
    return {"planets": ["Ju", "Me", "Ve"]} if ok else None


# ---------------- Raja yogas (PVR 11.7.1, p.130)
@rule("Y.RAJA.KENDRA_TRIKONA", "Raja yoga (kendra-trikona lords)", "PVR 11.7.1 p.130", [10, 9, 1],
      "shakti aur samriddhi; dasha me pad/pratishtha")
def raja_kt(A):
    found = []
    kl = {A.lords[h] for h in KENDRA}
    tl = {A.lords[h] for h in TRIKONA}
    for a in kl:
        for b in tl:
            if a < b or a not in tl or b not in kl:
                rel = A.associated(a, b)
                if rel and a != b:
                    found.append((a, b, rel))
    found = list({tuple(sorted(f[:2])): f for f in found}.values())
    return {"planets": sorted({x for f in found for x in f[:2]}), "pairs": found} if found else None


@rule("Y.RAJA.YOGAKARAKA", "Yogakaraka graha", "PVR 13.2 p.166", [10, 9], "ek hi graha kendra aur trikona ka swami")
def yogakaraka(A):
    yk = [p for p in P7 if set(A.owns[p]) & (KENDRA - {1}) and set(A.owns[p]) & (TRIKONA - {1})]
    return {"planets": yk} if yk else None


@rule("Y.RAJA.DHARMAKARMA", "Dharma-Karmadhipati", "PVR 11.7.1 p.130", [9, 10], "sachcha, dharmik, bhagyashaali karya-jeevan")
def dharma_karma(A):
    a, b = A.lords[9], A.lords[10]
    rel = A.associated(a, b) if a != b else "same planet"
    return {"planets": [a, b], "relation": rel} if rel else None


@rule("Y.RAJA.VIPARITA", "Vipareeta Raja yoga", "PVR 11.7.1 p.131", [6, 8, 12], "shuruaati sangharsh ke baad badi safalta")
def viparita(A):
    ds = [A.lords[h] for h in DUSTHANA if A.house[A.lords[h]] in DUSTHANA]
    return {"planets": sorted(set(ds))} if ds else None


@rule("Y.PARIVARTANA", "Parivartana (exchange)", "PVR 11.7.1 p.130", [], "do bhavon ke swami ka aapas me sthaan badalna")
def parivartana(A):
    pairs = []
    for a in P7:
        b = SIGN_LORD[A.sign[a]]
        if b != a and b in P7 and SIGN_LORD[A.sign[b]] == a and (b, a) not in pairs:
            pairs.append((a, b))
    return {"planets": sorted({x for p in pairs for x in p}), "pairs": pairs} if pairs else None


# ---------------- Dhana yoga basic principle (PVR 11.9, p.140)
@rule("Y.DHANA.BASIC", "Dhana yoga (5/9 lords with 2/11 lords)", "PVR 11.9 p.140", [2, 11], "dhan sanchay ki kshamata")
def dhana_basic(A):
    found = []
    for a in {A.lords[5], A.lords[9]}:
        for b in {A.lords[2], A.lords[11]}:
            if a != b and A.associated(a, b):
                found.append((a, b, A.associated(a, b)))
    return {"planets": sorted({x for f in found for x in f[:2]}), "pairs": found} if found else None


# ---------------- Neecha bhanga raja yoga (Phaladeepika ch.7 sl.27-30; translator's note lists 5 forms)
import tables as _T


def _kendra_from(A, planet, ref_sign):
    return (A.sign[planet] - ref_sign) % 12 + 1 in (1, 4, 7, 10)


@rule("Y.PD7.NEECHABHANGA", "Neecha bhanga raja yoga", "Phaladeepika 7.27-30 (Sastri tr., p.118-119)", [1, 10],
      "neecha graha ka dosh toot-ta hai; sangharsh ke baad unnati", timeline=False)
def neecha_bhanga(A):
    found = []
    for p in P7:
        if A.sign[p] != _T.DEBIL[p][0]:
            continue
        disp = SIGN_LORD[A.sign[p]]
        ex_lord = SIGN_LORD[_T.EXALT[p][0]]
        ex_here = [q for q in P7 if _T.EXALT[q][0] == A.sign[p] and q != p]
        refs = (A.lagna_sign, A.sign["Mo"])
        why = []
        if any(_kendra_from(A, q, r) for q in [disp] + ex_here for r in refs):
            why.append("rashi-swami ya us rashi me uchch hone wala graha lagna/Chandra se kendra me (roop 1)")
        if (A.sign[ex_lord] - A.sign[disp]) % 12 + 1 in (1, 4, 7, 10):
            why.append("rashi-swami aur uchch-rashi swami aapas me kendra me (sl.27)")
        if disp != p and A.house[p] in A.aspects_houses[disp]:
            why.append("rashi-swami ki drishti neecha graha par (sl.28)")
        if any(_kendra_from(A, q, r) for q in (disp, ex_lord) for r in refs):
            why.append("rashi-swami ya uchch-rashi swami lagna/Chandra se kendra me (sl.29-30)")
        if any(_kendra_from(A, p, r) for r in refs):
            why.append("neecha graha khud lagna/Chandra se kendra me (roop 5)")
        if why:
            found.append((p, why))
    if not found:
        return None
    return {"planets": [p for p, _ in found],
            "note": "; ".join(f"{p}: " + ", ".join(w) for p, w in found)}


# ---------------- Graha yuddha (planetary war). Definition from Surya Siddhanta ch.7 (outside our corpus):
# two of Mars, Mercury, Jupiter, Venus, Saturn within 1 degree of longitude. Sun and Moon do not take part.
@rule("Y.GRAHA.YUDDHA", "Graha yuddha (planetary war)", "Surya Siddhanta ch.7 (definition; not in local corpus)", [],
      "do graha 1 ansh ke andar: dono ke phal par asar, haarne wala graha kamzor", polarity=-1, timeline=False)
def graha_yuddha(A):
    lon = {p: A.chart.planets[p][0] for p in ("Ma", "Me", "Ju", "Ve", "Sa")}
    pairs = []
    ks = list(lon)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            d = abs((lon[ks[i]] - lon[ks[j]] + 180) % 360 - 180)
            if d < 1.0:
                pairs.append((ks[i], ks[j], round(d, 2)))
    if not pairs:
        return None
    return {"planets": sorted({x for a, b, _ in pairs for x in (a, b)}),
            "note": "; ".join(f"{a}-{b} {d} ansh" for a, b, d in pairs) + ". Vijeta graha shar (latitude) se tay hota hai; yahan nahi nikala gaya."}


def find_yogas(A: Analysis):
    out = []
    for r in RULES:
        res = r["fn"](A)
        if res:
            out.append({**{k: v for k, v in r.items() if k != "fn"}, **res})
    return out
