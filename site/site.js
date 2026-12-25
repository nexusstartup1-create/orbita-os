// Lingua: il testo inglese sta nella pagina, quello italiano in data-it
const testi = [...document.querySelectorAll("[data-it]")].map(e => ({ e, en: e.innerHTML, it: e.dataset.it, href: e.getAttribute("href") }));
const titolo = document.title;
function lingua(l) {
  document.documentElement.lang = l;
  document.title = l === "it" ? "Orbita OS: un desktop Linux che sembra un posto" : titolo;
  for (const t of testi) {
    t.e.innerHTML = t[l];
    if (t.e.dataset.itHref) t.e.href = l === "it" ? t.e.dataset.itHref : t.href;
  }
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === l));
}
let scelta = null;
try { scelta = localStorage.getItem("lingua"); } catch (e) {}
lingua(scelta || ((navigator.language || "").startsWith("it") ? "it" : "en"));
document.querySelectorAll("[data-lang]").forEach(b => b.addEventListener("click", () => {
  lingua(b.dataset.lang);
  try { localStorage.setItem("lingua", b.dataset.lang); } catch (e) {}
}));

const $ = (s, d = document) => d.querySelector(s), $$ = (s, d = document) => [...d.querySelectorAll(s)];
const fermo = matchMedia("(prefers-reduced-motion: reduce)").matches;
const liscio = (x, a, b) => { const k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); };

// Sullo schermo largo i filmati del giro stanno tutti nello stesso schermo fermo a destra
const tappe = $$(".stops article"), schermo = $(".screen");
const giri = tappe.map(t => { const v = $("video", t).cloneNode(); v.removeAttribute("aria-label"); schermo.append(v); return v; });
let tappa = -1;
function giro() {
  if (!schermo.offsetWidth) return;
  let n = 0;
  tappe.forEach((t, i) => { if (t.getBoundingClientRect().top < innerHeight * .5) n = i; });
  if (n === tappa) return;
  tappa = n;
  tappe.forEach((t, i) => t.classList.toggle("on", i === n));
  giri.forEach((v, i) => { v.classList.toggle("on", i === n); if (i === n && v.src) v.currentTime = 0; });
}

// I filmati si scaricano e girano solo quando si vedono; con "riduci movimento" resta l'immagine
if (!fermo) {
  const occhio = new IntersectionObserver(l => l.forEach(({ target: v, isIntersecting: si }) => {
    if (!si) return v.pause();
    if (!v.src) v.src = v.dataset.src;
    v.play().catch(() => {});
  }), { rootMargin: "15% 0px" });
  $$("video.clip").forEach(v => occhio.observe(v));
}

// Apertura: all'inizio la finestra del terminale copre tutto, poi torna al suo posto sulla scrivania
const hero = $(".hero"), palco = $(".hero .stage"), desk = $("#desk"), alta = matchMedia("(max-width: 780px), (max-aspect-ratio: 1/1)");
function apertura() {
  if (alta.matches) { palco.style.cssText = ""; desk.style.transform = ""; accendi(false); return; }
  const lungo = hero.offsetHeight - innerHeight, p = Math.max(0, Math.min(1, -hero.getBoundingClientRect().top / (lungo * .62)));
  if (hero.getBoundingClientRect().bottom < 0) return;
  const k = liscio(p, .06, 1), D = desk.offsetWidth, A = desk.offsetHeight, W = innerWidth, H = innerHeight;
  accendi(p === 1); if (p === 1) { desk.style.transform = "none"; palco.style.setProperty("--p", 1); palco.style.setProperty("--b", 1); palco.style.setProperty("--vis", "hidden"); return; }
  const b = D * 38 / 1920, fw = D * .6, fh = A * .76 - b;
  const fx = D * .34 + fw / 2 - D / 2, fy = A * .09 + b + fh / 2 - A / 2;    // centro del vetro, visto dal centro della scrivania
  const s0 = Math.max(W / fw, H / fh) * 1.03, s = Math.pow(s0, 1 - k), q = s0 > 1 ? (s0 - s) / (s0 - 1) : 1;
  const cx = desk.offsetLeft + D / 2, cy = desk.offsetTop + A / 2;
  const x = W / 2 + (cx + fx - W / 2) * q - cx - fx * s, y = H / 2 + (cy + fy - H / 2) * q - cy - fy * s;
  desk.style.transform = `translate(${x}px, ${y}px) scale(${s})`;
  palco.style.setProperty("--p", p); palco.style.setProperty("--b", liscio(p, .3, .75)); palco.style.setProperty("--vis", p > .22 ? "hidden" : "visible");
}

// Il volo: chi scorre fa salire il razzo
const volo = $(".fly"), cielo = $(".fly .stage"), num = $(".num span"), fatti = $$(".fly li");
function vola() {
  const r = volo.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight) return;
  const q = fermo ? .5 : Math.max(0, Math.min(1, -r.top / (r.height - innerHeight) * 1.06)), c = cielo.style;
  c.setProperty("--q", q); c.setProperty("--su", liscio(q, .03, .26)); c.setProperty("--alto", liscio(q, .04, .36)); c.setProperty("--fuoco", liscio(q, .005, .04)); c.setProperty("--meta", liscio(q, .68, .98));
  num.textContent = Math.round(q * 100);
  fatti.forEach((f, i) => f.classList.toggle("on", i === (q < .17 ? -1 : q < .42 ? 0 : q < .7 ? 1 : 2)));
}

// I due pianetini girano piano, e un po' di più quando si scorre
const pianeti = $$(".planet").map(e => ({ e, vede: false }));
const vista = new IntersectionObserver(l => l.forEach(x => { pianeti.find(p => p.e === x.target).vede = x.isIntersecting; }));
pianeti.forEach(p => vista.observe(p.e));
function gira(t) {
  for (const p of pianeti) if (p.vede) p.e.style.transform = `rotate(${(t / 500 + scrollY / 40) % 360}deg)`;
  requestAnimationFrame(gira);
}
if (!fermo) requestAnimationFrame(gira);

// I saluti
const saluti = ["hello", "ciao", "hola", "bonjour", "hallo", "olá", "merhaba", "hej", "habari"], parola = $(".word");
let saluto = 0;
if (!fermo) setInterval(() => {
  parola.classList.add("via");
  setTimeout(() => { parola.textContent = saluti[saluto = (saluto + 1) % saluti.length]; parola.classList.remove("via"); }, 360);
}, 2200);

// Modalità
const modi = $("#modes"), fuoco = { silenzio: .62, lavoro: .6, riposo: .52, cinema: .6, gioco: .52 }, cima = { silenzio: "#fdf3e7", lavoro: "#cfe4ff", riposo: "#0a1330", cinema: "#101f5c", gioco: "#3e6bea" };
function modo(m) {
  modi.dataset.mode = m; modi.style.setProperty("--cx", fuoco[m]); modi.style.setProperty("--top", cima[m]);
  $$("[data-set]").forEach(b => b.setAttribute("aria-pressed", b.dataset.set === m));
}
$$("[data-set]").forEach(b => b.addEventListener("click", () => modo(b.dataset.set)));
modo("riposo");

// Il film si apre davanti a tutto
const sala = $("#cinema"), film = $("video", sala);
$$("[data-film]").forEach(b => b.addEventListener("click", e => { e.preventDefault(); sala.showModal(); film.play().catch(() => {}); }));
sala.addEventListener("close", () => film.pause());
sala.addEventListener("click", e => { if (e.target === sala) sala.close(); });

// Quando la calcolatrice arriva in vista fa da sola un primo conto
const calc = calcolatrice($("#calc"));
new IntersectionObserver((l, o) => { if (l[0].isIntersecting) { o.disconnect(); calc.esce(); [..."365×24="].forEach((k, i) => setTimeout(() => calc.type(k), fermo ? 0 : 900 + i * 230)); } }, { threshold: .6 }).observe($("#calc"));
$$("[data-lang]").forEach(b => b.addEventListener("click", calc.paint));

// La calcolatrice della scrivania, e il camion più sotto
const calc2 = calcolatrice($("#calc2"));
$$("[data-lang]").forEach(b => b.addEventListener("click", () => { calc2.paint(); traduci(); }));
const strada = $("#camion"), svuota = $("#svuota");
function parte() { if (!strada.src) strada.src = strada.dataset.src; strada.currentTime = 0; svuota.disabled = true; strada.play().catch(() => svuota.disabled = false); }
svuota.addEventListener("click", parte); strada.addEventListener("ended", () => svuota.disabled = false);

const nav = $("#nav");
let atteso = false;
function scorri() { atteso = false; nav.classList.toggle("on", scrollY > 40); apertura(); giro(); vola(); }
for (const e of ["scroll", "resize"]) addEventListener(e, () => { if (!atteso) { atteso = true; requestAnimationFrame(scorri); } }, { passive: true });
scorri();
