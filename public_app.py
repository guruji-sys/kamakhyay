"""Public website (kamakhyay.com): kundli, kundli-milan, panchang. No client logs, no knowledge base, no LLM.

Run locally:  uvicorn public_app:app --port 8080
"""
import os
import time
from collections import defaultdict, deque
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import api
import milan
import places
from core import Config, compute_chart

HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, "public")
app = FastAPI(title="Kamakhyay Jyotish", version=api.VERSION, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=PUB), name="static")

_hits = defaultdict(deque)
LIMIT, WINDOW = 30, 60   # requests per IP per minute on /api


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        q, now = _hits[ip], time.time()
        while q and now - q[0] > WINDOW:
            q.popleft()
        if len(q) >= LIMIT:
            return JSONResponse({"detail": "Bahut zyada request. Ek minute baad koshish karein."}, 429)
        q.append(now)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return resp


class BirthIn(BaseModel):
    name: str = Field("", max_length=80)
    place: str = Field("", max_length=120)
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(..., pattern=r"^\d{1,2}:\d{2}(:\d{2})?$")
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    tz: float | None = Field(None, ge=-14, le=14)


class MilanIn(BaseModel):
    boy: BirthIn
    girl: BirthIn


def _year_ok(b: BirthIn):
    y = int(b.date[:4])
    if not 1800 <= y <= 2100:
        raise HTTPException(400, "Saal 1800 aur 2100 ke beech hona chahiye")


@app.get("/")
def index():
    return FileResponse(os.path.join(PUB, "index.html"))


@app.get("/pricing")
@app.get("/terms")
@app.get("/privacy")
@app.get("/refund")
@app.get("/contact")
def pages():
    return FileResponse(os.path.join(PUB, "pages.html"))


@app.get("/robots.txt", include_in_schema=False)
def robots():
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse("User-agent: *\nAllow: /\nSitemap: https://kamakhyay.com/sitemap.xml\n")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap():
    from fastapi.responses import Response
    urls = "".join(f"<url><loc>https://kamakhyay.com{u}</loc></url>" for u in ["/", "/pricing", "/contact", "/terms", "/privacy", "/refund"])
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
                    media_type="application/xml")


@app.get("/healthz")
def health():
    return {"ok": True}


@app.get("/api/places")
def place_search(q: str = Query(..., min_length=2, max_length=60)):
    return places.search(q, 10)


@app.post("/api/kundli")
def kundli(b: BirthIn):
    _year_ok(b)
    try:
        r = api.full_report(b.date, b.time, b.lat, b.lon, b.tz, b.name, b.place, forecast_years=5)
    except (ValueError, KeyError) as e:
        raise HTTPException(400, f"Galat input: {e}")
    for k in ("kp", "bal_varga", "timeline_past"):
        r.pop(k, None)
    for row in r.get("timeline_future", []):
        row.pop("trace", None)
    return r


@app.post("/api/milan")
def milan_api(m: MilanIn):
    for b in (m.boy, m.girl):
        _year_ok(b)
    try:
        charts = []
        for b in (m.boy, m.girl):
            birth, _ = api.make_birth(b.date, b.time, b.lat, b.lon, b.tz)
            charts.append(compute_chart(birth, Config()))
    except (ValueError, KeyError) as e:
        raise HTTPException(400, f"Galat input: {e}")
    out = milan.milan(*charts)
    out["boy"]["name"], out["girl"]["name"] = m.boy.name, m.girl.name
    return out


@app.get("/api/panchang")
def panchang_api(date: str, lat: float = 28.6139, lon: float = 77.2090):
    import panchang
    try:
        d = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "date YYYY-MM-DD hona chahiye")
    tz = places.tz_offset_hours(lat, lon, d.replace(hour=12))[0]
    return panchang.panchang(d.year, d.month, d.day, lat, lon, tz)
