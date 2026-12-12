const $ = s => document.querySelector(s), esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
$("#yr").textContent = new Date().getFullYear();
document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => {
  document.querySelectorAll(".tabs button,.tool").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); $("#" + b.dataset.t).classList.add("on");
});
function form(id, p) {
  $("#" + id).innerHTML = `<div class="grid">
 <div><label>Naam</label><input id="${p}n" maxlength="80"></div>
 <div><label>Janm tarikh</label><input type="date" id="${p}d" min="1800-01-01" max="2100-12-31"></div>
 <div><label>Janm samay</label><input type="time" id="${p}t"></div>
 <div class="place"><label>Janm sthaan</label><input id="${p}p" placeholder="Shahar ka naam likhein" autocomplete="off"><div class="sug" id="${p}s" hidden></div></div></div>`;
  placeBox(p + "p", p + "s");
}
const picked = {};
function placeBox(inp, sug) {
  const i = $("#" + inp), s = $("#" + sug); let tm;
  i.oninput = () => {
    delete picked[inp]; clearTimeout(tm); const q = i.value.trim();
    if (q.length < 2) { s.hidden = true; return; }
    tm = setTimeout(async () => {
      try {
        const d = await (await fetch("/api/places?q=" + encodeURIComponent(q))).json();
        s.innerHTML = d.map((x, k) => `<div data-k="${k}">${esc(x.name)}</div>`).join(""); s.hidden = !d.length;
        s.querySelectorAll("div").forEach(o => o.onclick = () => { picked[inp] = d[o.dataset.k]; i.value = o.textContent; s.hidden = true; });
      } catch (e) {}
    }, 250);
  };
  i.onblur = () => setTimeout(() => s.hidden = true, 200);
}
function birth(p) {
  const pl = picked[p + "p"], d = $("#" + p + "d").value, t = $("#" + p + "t").value;
  if (!d || !t) throw "Tarikh aur samay bhariye";
  if (!pl) throw "Janm sthaan list se chuniye";
  return {name: $("#" + p + "n").value, place: $("#" + p + "p").value, date: d, time: t, lat: +pl.lat, lon: +pl.lon};
}
async function post(u, b) {
  const r = await fetch(u, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(b)});
  const j = await r.json(); if (!r.ok) throw (typeof j.detail == "string" ? j.detail : "Input sahi nahi hai"); return j;
}
form("fk", "k"); form("fb", "b"); form("fg", "g"); placeBox("pp", "ps"); $("#pd").valueAsDate = new Date();
const SH = {Surya: "Su", Chandra: "Ch", Mangal: "Ma", Budh: "Bu", Guru: "Gu", Shukra: "Shu", Shani: "Sa", Rahu: "Ra", Ketu: "Ke"};
function northChart(L, planets) {
  const P = [[200,110],[110,50],[50,110],[110,200],[50,290],[110,350],[200,290],[290,350],[350,290],[290,200],[350,110],[290,50]],
    N = [[200,175],[110,22],[22,110],[180,200],[22,290],[110,378],[200,225],[290,378],[378,290],[220,200],[378,110],[290,22]];
  let s = `<svg viewBox="0 0 400 400" font-family="Inter" font-size="14"><rect x="1" y="1" width="398" height="398" fill="none" stroke="#c8962e" stroke-width="2"/><path d="M1 1L399 399M399 1L1 399M200 1L1 200L200 399L399 200Z" fill="none" stroke="#c8962e" stroke-width="1.5"/>`;
  for (let h = 0; h < 12; h++) {
    s += `<text x="${N[h][0]}" y="${N[h][1]}" text-anchor="middle" fill="var(--mute)" font-size="12">${(L + h) % 12 + 1}</text>`;
    const ps = planets.filter(p => p.house == h + 1).map(p => (SH[p.name] || p.name.slice(0, 2)) + (p.retro ? "*" : ""));
    ps.forEach((t, k) => s += `<text x="${P[h][0]}" y="${P[h][1] + (k - (ps.length - 1) / 2) * 16}" text-anchor="middle" fill="var(--red)" font-weight="700">${esc(t)}</text>`);
  }
  return s + `<text x="200" y="140" text-anchor="middle" fill="#c8962e" font-size="11">Lagna</text></svg>`;
}
const upsell = (t, d, label, id) => `<div class="card" style="text-align:center"><h2 class="t" style="text-align:center">${t}</h2><p class="mute">${d}</p><a class="b1" href="/pricing?s=${id}#book">${label}</a></div>`;
$("#gok").onclick = async () => {
  const e = $("#ek"), btn = $("#gok"); e.textContent = "";
  try {
    const b = birth("k"); btn.disabled = true; btn.textContent = "Ganana ho rahi hai…";
    const r = await post("/api/kundli", b);
    let h = `<div class="card"><h2 class="t">${esc(r.input.name || "Aapki")} kundli</h2>
 <p class="mute">${esc(r.input.date)} · ${esc(r.input.time)} · ${esc(r.input.place)} · Lahiri ayanamsha</p>
 <div class="grid"><div><b>Lagna:</b> ${esc(r.lagna.sign)} ${esc(r.lagna.degree)}</div><div><b>Rashi:</b> ${esc(r.moon.sign)}</div><div><b>Nakshatra:</b> ${esc(r.moon.nakshatra)}</div><div><b>Paksha:</b> ${esc(r.moon.paksha)}</div></div>
 <div class="chart">${northChart(r.lagna.sign_index, r.planets)}</div><p class="mute" style="text-align:center">Uttar Bhartiya shaili · ank = rashi · * = vakri</p></div>
 <div class="card"><h2 class="t">Grah sthiti</h2><div class="wrap"><table><tr><th>Grah</th><th>Rashi</th><th>Ansh</th><th>Bhav</th><th>Nakshatra</th><th>Avastha</th></tr>
 ${r.planets.map(p => `<tr><td><b>${esc(p.name)}</b>${p.retro ? " (V)" : ""}</td><td>${esc(p.sign)}</td><td>${esc(p.degree)}</td><td>${p.house}</td><td>${esc(p.nakshatra)} ${p.pada}</td><td>${esc(p.dignity || "")}</td></tr>`).join("")}</table></div></div>`;
    const m = r.doshas.manglik, ks = r.doshas.kaal_sarp;
    h += `<div class="card"><h2 class="t">Dosh</h2><p><b>Manglik:</b> ${m.severity == "none" ? '<span class="pill g">Nahi</span>' : `<span class="pill b">${m.severity == "high" ? "Haan (lagna se)" : "Aanshik"}</span>`} &nbsp; <b>Kaal Sarp:</b> ${ks.status == "none" ? '<span class="pill g">Nahi</span>' : `<span class="pill b">${esc(ks.status)} · ${esc(ks.type)}</span>`}</p><p class="mute">${esc(r.doshas.note)}</p></div>`;
    if (r.yogas.length) h += `<div class="card"><h2 class="t">Yog (${r.yogas.length})</h2>${r.yogas.map(y => `<p><b>${esc(y.name)}</b>${y.variant ? " · " + esc(y.variant) : ""} <span class="mute">(${esc(y.planets.join(", "))})</span><br>${esc(y.result)} <span class="mute">— ${esc(y.ref)}</span></p>`).join("")}</div>`;
    h += `<div class="card"><h2 class="t">Vimshottari Dasha</h2><div class="wrap"><table><tr><th>Mahadasha</th><th>Shuru</th><th>Ant</th></tr>${r.dashas.map(d => `<tr class="${d.current ? "cur" : ""}"><td><b>${esc(d.name)}</b>${d.current ? " ← abhi" : ""}</td><td>${d.start}</td><td>${d.end}</td></tr>`).join("")}</table></div>`;
    const cur = r.dashas.find(d => d.current);
    if (cur) h += `<h3>${esc(cur.name)} mahadasha ki antardasha</h3><div class="wrap"><table><tr><th>Antardasha</th><th>Shuru</th><th>Ant</th></tr>${cur.antar.map(a => `<tr class="${a.current ? "cur" : ""}"><td>${esc(a.name)}${a.current ? " ← abhi" : ""}</td><td>${a.start}</td><td>${a.end}</td></tr>`).join("")}</table></div>`;
    h += "</div>" + upsell("Apni kundli ka vistrit phal jaaniye", "Career, vivah, dhan aur upay par Guruji ki vyaktigat report.", "Vistrit report lein · ₹499", "report");
    $("#rk").innerHTML = h; $("#rk").scrollIntoView({behavior: "smooth"});
  } catch (x) { e.textContent = x; } finally { btn.disabled = false; btn.textContent = "Kundli dekhein"; }
};
$("#gom").onclick = async () => {
  const e = $("#em"), btn = $("#gom"); e.textContent = "";
  try {
    const body = {boy: birth("b"), girl: birth("g")}; btn.disabled = true; btn.textContent = "Milan ho raha hai…";
    const r = await post("/api/milan", body), col = r.total >= 18 ? "g" : "b";
    $("#rm").innerHTML = `<div class="card" style="text-align:center"><div class="score">${r.total} / 36</div><p><span class="pill ${col}">${esc(r.verdict)}</span></p>
 <p>${esc(r.boy.name || "Ladka")}: ${esc(r.boy.rashi)}, ${esc(r.boy.nakshatra)} ${r.boy.pada} &nbsp;·&nbsp; ${esc(r.girl.name || "Ladki")}: ${esc(r.girl.rashi)}, ${esc(r.girl.nakshatra)} ${r.girl.pada}</p>
 ${r.notes.map(n => `<p><span class="pill ${/kat|parihaar/.test(n) ? "g" : "b"}">${esc(n)}</span></p>`).join("")}</div>
 <div class="card"><h2 class="t">Ashtakoot</h2><div class="wrap"><table><tr><th>Koot</th><th>Ladka</th><th>Ladki</th><th>Ank</th><th>Arth</th></tr>
 ${r.koots.map(k => `<tr><td><b>${k.koot}</b></td><td>${esc(k.boy)}</td><td>${esc(k.girl)}</td><td><b>${k.score}</b> / ${k.max}</td><td class="mute">${esc(k.meaning)}</td></tr>`).join("")}</table></div><p class="mute">${esc(r.caveat)}</p></div>`
      + upsell("Gun-milan se aage", "Dono kundliyon ke graha-yog, dosh-parihaar aur vivah ka shubh samay.", "Vivah paramarsh · ₹1,100", "milan");
    $("#rm").scrollIntoView({behavior: "smooth"});
  } catch (x) { e.textContent = x; } finally { btn.disabled = false; btn.textContent = "Milan dekhein"; }
};
$("#gop").onclick = async () => {
  const e = $("#ep"); e.textContent = "";
  try {
    const pl = picked["pp"] || {lat: 28.6139, lon: 77.209};
    const r = await (await fetch(`/api/panchang?date=${$("#pd").value}&lat=${pl.lat}&lon=${pl.lon}`)).json(); if (r.detail) throw r.detail;
    const f = v => typeof v == "object" && v ? esc(Object.values(v).join(" – ")) : esc(v);
    $("#rp").innerHTML = `<div class="card"><h2 class="t">${esc(r.date)} · ${esc(r.vara)}</h2><div class="wrap"><table>
 ${[["Tithi", r.tithi], ["Nakshatra", r.nakshatra + " " + (r.pada || "")], ["Yog", r.yoga], ["Karan", r.karana], ["Suryoday", r.sunrise], ["Suryast", r.sunset], ["Rahu kaal", r.rahu_kaal], ["Yamaganda", r.yamaganda], ["Gulik kaal", r.gulika_kaal], ["Abhijit muhurt", r.abhijit], ["Dishashool", r.dishashool]].map(([a, b]) => `<tr><th>${a}</th><td>${f(b)}</td></tr>`).join("")}</table></div></div>`;
  } catch (x) { e.textContent = x; }
};
$("#gop").click();
