"""One entry point for the tool: birth details in, complete JSON-safe report out."""
from __future__ import annotations

from datetime import datetime, timezone

from core import (Birth, Config, compute_chart, SIGNS, NAKSHATRAS, PLANETS, SIGN_LORD, nak_of, sub_of,
                  sign_of, dms, navamsa_sign, dasamsa_sign, house_of, vimshottari, kp_significators)
from analysis import analyse
from yogas import find_yogas, RULES
from timeline import build_timeline, tone_label
import doshas
import places
import tables as T
import btr as BTR

VERSION = "1.4.0"


def make_birth(date: str, time: str, lat: float, lon: float, tz: float | None = None):
    y, m, d = (int(x) for x in date.split("-"))
    parts = [int(float(x)) for x in time.split(":")] + [0, 0]
    hh, mm, ss = parts[:3]
    zone = None
    if tz is None:
        tz, zone = places.tz_offset_hours(lat, lon, datetime(y, m, d, hh, mm, ss))
    return Birth(y, m, d, hh, mm, ss, float(tz), float(lat), float(lon)), zone


def _row(r):
    return dict(md=r["md"], ad=r["ad"], md_name=T.NAME[r["md"]], ad_name=T.NAME[r["ad"]],
                start=f"{r['start']:%Y-%m-%d}", end=f"{r['end']:%Y-%m-%d}",
                age=f"{r['age_start']:.1f}-{r['age_end']:.1f}",
                themes=[dict(house=h, label=lab, weight=w, why=why) for h, lab, w, why in r["themes"]],
                tone=r["tone"], tone_label=tone_label(r["tone"]), trace=r["trace"],
                jupiter_from_moon=r["jupiter_house_from_moon"],
                jupiter_good=(r["jupiter_house_from_moon"] in T.TRANSIT_GOOD["Ju"]) if r["jupiter_house_from_moon"] else None,
                saturn_from_moon=r["saturn_houses_from_moon"], sade_sati=r["sade_sati"])


def sensitivity(b: Birth, minutes=30):
    def snap(x):
        l = compute_chart(x, Config(ayanamsa="LAHIRI"))
        k = compute_chart(x, Config(ayanamsa="KP"))
        return {"Lagna rashi": SIGNS[sign_of(l.lagna)], "Navamsa lagna": SIGNS[navamsa_sign(l.lagna)],
                "Dashamsa lagna": SIGNS[dasamsa_sign(l.lagna)], "KP lagna star lord": T.NAME[sub_of(k.cusps[0])[0]],
                "KP lagna sub-lord": T.NAME[sub_of(k.cusps[0])[1]], "KP 7th cusp sub-lord": T.NAME[sub_of(k.cusps[6])[1]],
                "KP 10th cusp sub-lord": T.NAME[sub_of(k.cusps[9])[1]],
                "Chandra nakshatra-pada": "%s-%d" % (NAKSHATRAS[nak_of(l.planets['Mo'][0])[0]], nak_of(l.planets['Mo'][0])[1])}
    base, out = snap(b), []
    for key, val in base.items():
        lo = hi = None
        for m in range(1, minutes + 1):
            if lo is None and snap(b.shifted(-m))[key] != val:
                lo = m - 1
            if hi is None and snap(b.shifted(m))[key] != val:
                hi = m - 1
        out.append(dict(factor=key, value=val, stable_before=lo, stable_after=hi))
    return out


def full_report(date, time, lat, lon, tz=None, name="", place="", ayanamsa="LAHIRI", node="MEAN",
                forecast_years=8, now: datetime | None = None):
    b, zone = make_birth(date, time, lat, lon, tz)
    now = now or datetime.now(timezone.utc)
    C = compute_chart(b, Config(ayanamsa=ayanamsa, node=node))
    A = analyse(C)
    Y = find_yogas(A)
    planets = []
    for p in PLANETS:
        lon_, spd = C.planets[p]
        n, pada, star = nak_of(lon_)
        planets.append(dict(code=p, name=T.NAME[p], sign=SIGNS[A.sign[p]], sign_index=A.sign[p],
                            degree=dms(lon_ % 30), longitude=round(lon_, 4), nakshatra=NAKSHATRAS[n], pada=pada,
                            star_lord=T.NAME[star], house=A.house[p], owns=A.owns[p], dignity=A.dignity[p],
                            relation=A.relation_to_dispositor.get(p), functional=A.functional[p],
                            combust=bool(A.combust.get(p)), retro=A.retro[p],
                            bindus=A.bav[p][A.sign[p]] if p in T.PLANETS7 else None,
                            d9=SIGNS[A.d9[p]], d9_index=A.d9[p], d10=SIGNS[A.d10[p]], d10_index=A.d10[p]))
    md_list = vimshottari(C, levels=2)
    dashas = [dict(lord=m["lord"], name=T.NAME[m["lord"]], start=f"{m['start']:%Y-%m-%d}", end=f"{m['end']:%Y-%m-%d}",
                   current=m["start"] <= now < m["end"],
                   antar=[dict(lord=a["lord"], name=T.NAME[a["lord"]], start=f"{a['start']:%Y-%m-%d}",
                               end=f"{a['end']:%Y-%m-%d}", current=a["start"] <= now < a["end"]) for a in m["antar"]])
              for m in md_list]
    past, _, _ = build_timeline(A, Y, until=now)
    fut, _, _ = build_timeline(A, Y, until=now.replace(year=now.year + forecast_years), since=now)
    K = compute_chart(b, Config(ayanamsa="KP", node=node))
    kp_cusps = []
    for h in range(12):
        c = K.cusps[h]
        st, sb, ss = sub_of(c)
        kp_cusps.append(dict(cusp=h + 1, sign=SIGNS[sign_of(c)], degree=dms(c % 30), sign_lord=T.NAME[SIGN_LORD[sign_of(c)]],
                             star_lord=T.NAME[st], sub_lord=T.NAME[sb], sub_sub_lord=T.NAME[ss]))
    kp_planets = []
    for p in PLANETS:
        l = K.planets[p][0]
        st, sb, ss = sub_of(l)
        kp_planets.append(dict(name=T.NAME[p], sign=SIGNS[sign_of(l)], degree=dms(l % 30), star_lord=T.NAME[st],
                               sub_lord=T.NAME[sb], sub_sub_lord=T.NAME[ss], house=house_of(l, K.cusps)))
    sigs = {h: {k: [T.NAME[x] for x in v] for k, v in s.items()} for h, s in kp_significators(K).items()}
    try:
        import strength_vargas
        bal_varga = strength_vargas.compute(b.year, b.month, b.day, b.hour, b.minute, b.second, b.tz_hours,
                                            b.lat, b.lon, planets)
    except Exception as e:  # optional layer; the core report must not fail because of it
        bal_varga = dict(available=False, reason=f"jyotishganit nahi chala: {e}")
    return dict(
        version=VERSION,
        input=dict(name=name, place=place, date=date, time=time, lat=lat, lon=lon, tz=b.tz_hours, zone=zone,
                   ayanamsa=ayanamsa, node=node, house_system=K.cfg.house_system),
        warnings=(["Placidus is janm-akshansh par nahi banta (dhruviya kshetra); KP cusps Porphyry se hain, "
                   "KP sub-lord aur rectification ke nateeje par bharosa na karein."] if K.cfg.house_system != "P" else []),
        ayanamsa_value=dms(C.ayanamsa_value),
        lagna=dict(sign=SIGNS[A.lagna_sign], sign_index=A.lagna_sign, degree=dms(C.lagna % 30),
                   nakshatra=NAKSHATRAS[nak_of(C.lagna)[0]], pada=nak_of(C.lagna)[1],
                   d9=SIGNS[navamsa_sign(C.lagna)], d9_index=navamsa_sign(C.lagna),
                   d10=SIGNS[dasamsa_sign(C.lagna)], d10_index=dasamsa_sign(C.lagna)),
        moon=dict(sign=SIGNS[A.sign["Mo"]], nakshatra=NAKSHATRAS[nak_of(C.planets["Mo"][0])[0]],
                  paksha="shukla" if A.waxing_moon else "krishna"),
        planets=planets,
        sav=[A.sav[(A.lagna_sign + h) % 12] for h in range(12)],
        yogas=[dict(name=y["name"], variant=y.get("variant"), planets=[T.NAME[p] for p in y["planets"] if p in T.NAME],
                    result=y.get("result_override", y["result"]), note=y.get("note", ""), ref=y["ref"]) for y in Y],
        yoga_rules_checked=len(RULES),
        doshas=doshas.check(C),
        dashas=dashas,
        timeline_past=[_row(r) for r in past],
        timeline_future=[_row(r) for r in fut],
        kp=dict(ayanamsa_value=dms(K.ayanamsa_value), cusps=kp_cusps, planets=kp_planets, significators=sigs),
        sensitivity=sensitivity(b),
        bal_varga=bal_varga,
        notes=["Phal niyamon se tay hote hain; har niyam ka granth aur panna trace me hai.",
               "KP sub-lord aur D10 janm samay ke kuch minute ke antar se badal sakte hain: 'sensitivity' dekhiye.",
               "Mrityu, aayu aur rog-vishesh ke phal jaan-boojhkar nahi diye jaate."])


def rectify_report(date, time, lat, lon, events, tz=None, window_min=30, node="MEAN"):
    b, zone = make_birth(date, time, lat, lon, tz)
    evs = []
    for e in events:
        d = datetime.strptime(e["date"], "%Y-%m-%d")
        if e.get("type") and e["type"] != "custom":
            evs.append(BTR.Event.of(d, kind=e["type"], label=e.get("label", "")))
        else:
            evs.append(BTR.Event.of(d, primary=e["primary"], secondary=e.get("secondary", []), label=e.get("label", "")))
    res = BTR.rectify(b, evs, window_min=window_min, cfg=Config(ayanamsa="KP", node=node))
    best = res["best"]
    return dict(
        input_time=time, tz=b.tz_hours, zone=zone, window_min=window_min,
        band=[f"{res['band'][0]:%H:%M}", f"{res['band'][1]:%H:%M}"],
        best=dict(time=f"{best.local:%H:%M}", score=best.score, lsl=T.NAME[best.lsl], lagna=best.lagna,
                  d9_lagna=best.d9_lagna, d10_lagna=best.d10_lagna, strikes=best.strikes, per_event=best.per_event),
        segments=[dict(frm=f"{s['frm']:%H:%M}", to=f"{s['to']:%H:%M}", lsl=T.NAME[s["lsl"]], score=s["score"],
                       d9=s["d9"], d10=s["d10"], strikes=s["strikes"]) for s in res["segments"]],
        method=BTR.__doc__.split("\n\n")[1],
        caution="Yeh tareeka janm samay ko kuch minute ke daayre tak laata hai. Paas-paas ke sub-lord agar wahi bhav darshayein to unme farq nahi ho sakta.",
    )


EVENT_TYPES = {k: dict(primary=v[0], secondary=list(v[1]), label=v[2]) for k, v in BTR.EVENT_TYPES.items()}
