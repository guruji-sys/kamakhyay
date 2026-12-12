// One list of services and prices, used by the home page and /pricing. Change prices here only.
const SERVICES = [
  {id: "report", ic: "📜", name: "Vistrit Janm Kundli Report", price: 499,
   pts: ["Lagna, grah, yog aur dosh", "Vimshottari dasha: agle 10 saal", "Career, vivah, dhan, swasthya ke sanket", "Upay aur mantra", "48 ghante me PDF, email par"]},
  {id: "milan", ic: "💞", name: "Kundli Milan + Vivah Paramarsh", price: 1100, pop: true,
   pts: ["36 gun ashtakoot milan", "Manglik, Nadi, Bhakoot dosh aur parihaar", "Dono kundliyon ka graha-yog milaan", "Vivah ka shubh samay", "48 ghante me PDF"]},
  {id: "call", ic: "🪔", name: "Vyaktigat Paramarsh (30 min)", price: 2100,
   pts: ["Phone ya video call par Guruji se seedhi baat", "Aapke 3 mukhya prashn", "Dasha aur gochar ke hisaab se samay", "Upay aur saadhna"]},
  {id: "upay", ic: "🔱", name: "Graha Shanti / Upay Margdarshan", price: 1500,
   pts: ["Kundli ke hisaab se graha-shanti vidhi", "Mantra, daan aur hawan samagri", "Ghar par karne ki saral vidhi", "48 ghante me PDF"]},
];
const UPI_ID = "viditagarwal7792@oksbi", UPI_NAME = "Kamakhyay Life Guidance", CONTACT = "guruji@kamakhyay.com";
const inr = n => "₹" + n.toLocaleString("en-IN");
(function () {
  const box = document.getElementById("svc");
  if (!box) return;
  box.innerHTML = SERVICES.map(s => `<div class="card svc${s.pop ? " pop" : ""}"><div class="ic">${s.ic}</div><h3>${s.name}</h3>
    <div class="price">${inr(s.price)}</div><ul>${s.pts.map(p => `<li>${p}</li>`).join("")}</ul>
    <a class="b1" href="/pricing?s=${s.id}#book">Book karein</a></div>`).join("");
})();
