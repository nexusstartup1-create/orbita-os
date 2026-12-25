// La scrivania dell'apertura si usa davvero: finestre da trascinare, app, widget, cestino.
// Le misure sono quelle vere dello schermo, 1920 × 1080, scritte in percentuale.
const vivo = [...document.querySelectorAll("#desk .v")];
const scr = document.querySelector("#desk"), D = (s, d = scr) => d.querySelector(s), DD = (s, d = scr) => [...d.querySelectorAll(s)];
const dice = (en, it) => document.documentElement.lang === "it" ? it : en;

/* ── avvisi: scendono dall'alto, come nel sistema ── */
const isola = D(".isola"); let isolaT = 0;
function avvisa(icona, en, it) {
  isola.innerHTML = `<img src="icons/${icona}" alt=""><span>${dice(en, it)}</span>`;
  isola.classList.add("on"); clearTimeout(isolaT); isolaT = setTimeout(() => isola.classList.remove("on"), 4200);
}

scr.addEventListener("dragstart", e => e.preventDefault());

/* ── finestre ── */
const ombra = D(".ombra"), posto = { sx: [.7, 1.2, 49, 91], dx: [50.3, 1.2, 49, 91], su: [.7, 1.2, 98.6, 91] };
let cima_ = 3;
const mette = (f, [x, y, w, h]) => { f.style.left = x + "%"; f.style.top = y + "%"; f.style.width = w + "%"; f.style.height = h + "%"; };
const legge = f => [f.offsetLeft / scr.offsetWidth * 100, f.offsetTop / scr.offsetHeight * 100, f.offsetWidth / scr.offsetWidth * 100, f.offsetHeight / scr.offsetHeight * 100];
const davanti = f => { f.style.zIndex = ++cima_; DD(".window, .fin").forEach(x => x.classList.toggle("fuoco", x === f)); };
function apri(nome) {
  const f = D(`[data-win="${nome}"]`); f.classList.remove("giu"); davanti(f); segna();
  if (nome === "calc") f.querySelector("canvas").focus({ preventScroll: true });
  if (nome === "note") f.querySelector("textarea").focus({ preventScroll: true });
}
function chiudi(f) { f.classList.add("giu"); segna(); }
function segna() { DD("[data-app]").forEach(b => { const f = D(`[data-win="${b.dataset.app}"]`); if (f) b.classList.toggle("acceso", !f.classList.contains("giu")); }); }
function aggancia(f, dove) {
  if (!f.dataset.prima) f.dataset.prima = JSON.stringify(legge(f));
  f.classList.add("scatta"); mette(f, posto[dove]); f.dataset.dove = dove;
}
function libera(f) {
  if (!f.dataset.prima) return;
  f.classList.add("scatta"); mette(f, JSON.parse(f.dataset.prima)); delete f.dataset.prima; delete f.dataset.dove;
}
DD(".window, .fin").forEach(f => {
  f.addEventListener("pointerdown", () => davanti(f));
  f.addEventListener("transitionend", e => { if (e.target === f) f.classList.remove("scatta"); });
  const b = D(".barra", f);
  b.addEventListener("click", e => {
    const t = e.target.closest("button"); if (!t) return;
    if (t.classList.contains("max")) f.dataset.dove === "su" ? libera(f) : aggancia(f, "su"); else chiudi(f);
  });
  if (!f.classList.contains("nuda")) b.addEventListener("dblclick", e => { if (!e.target.closest("button")) f.dataset.dove ? libera(f) : aggancia(f, "su"); });
  b.addEventListener("keydown", e => {
    const d = { ArrowLeft: "sx", ArrowRight: "dx", ArrowUp: "su" }[e.key];
    if (e.target !== b || f.classList.contains("nuda")) return;
    if (d) { e.preventDefault(); aggancia(f, d); } else if (e.key === "ArrowDown") { e.preventDefault(); libera(f); }
  });
  b.addEventListener("mousedown", e => { if (!e.target.closest("button")) e.preventDefault(); });          // niente trascinamento del browser al posto del nostro
  b.addEventListener("pointerdown", e => {
    if (e.button || e.target.closest("button")) return;
    let [x, y, w, h] = legge(f), px = e.clientX, py = e.clientY, mossa = false, dove = "";
    const W = scr.offsetWidth, H = scr.offsetHeight, R = scr.getBoundingClientRect();
    b.setPointerCapture(e.pointerId); f.classList.remove("scatta");
    const va = m => {
      if (!mossa && Math.hypot(m.clientX - e.clientX, m.clientY - e.clientY) < 5) return;
      if (!mossa) {
        mossa = true; f.classList.add("presa");
        if (f.dataset.prima) {                                                     // tirata via dal bordo torna grande com'era, sotto il puntatore
          const [, , pw, ph] = JSON.parse(f.dataset.prima), k = (e.clientX - R.left) / W * 100 - x;
          x += k - k / w * pw; w = pw; h = ph; delete f.dataset.prima; delete f.dataset.dove;
        }
      }
      x += (m.clientX - px) / W * 100; y += (m.clientY - py) / H * 100; px = m.clientX; py = m.clientY;
      mette(f, [x, Math.max(0, Math.min(88, y)), w, h]);
      const qx = (px - R.left) / W, qy = (py - R.top) / H;
      dove = f.classList.contains("nuda") ? "" : qx < .025 ? "sx" : qx > .975 ? "dx" : qy < .015 ? "su" : "";
      ombra.classList.toggle("on", !!dove); if (dove) mette(ombra, posto[dove]);
    };
    const fine = () => {
      b.removeEventListener("pointermove", va); b.removeEventListener("pointerup", va); f.classList.remove("presa"); ombra.classList.remove("on");
      if (dove) { f.dataset.prima = JSON.stringify([Math.max(1, Math.min(99 - w, x)), Math.max(2, y), w, h]); aggancia(f, dove); }
      else if (x < -w * .7 || x > 100 - w * .3) { f.classList.add("scatta"); mette(f, [Math.max(-w * .5, Math.min(100 - w * .5, x)), Math.max(0, Math.min(88, y)), w, h]); }
    };
    b.addEventListener("pointermove", va); b.addEventListener("pointerup", va, { once: true });
    b.addEventListener("lostpointercapture", fine, { once: true });
  });
});

/* ── barra ── */
const assenti = { cometa: ["cometa.webp", "Cometa browses for real once Orbita is running.", "Cometa naviga davvero quando Orbita è acceso."], code: ["orbita-progetti.webp", "VS Code opens from here, with your projects.", "Da qui si apre VS Code, con i tuoi progetti."], negozio: ["orbita-negozio.webp", "The store opens Flathub. Thousands of apps, one click.", "Il negozio apre Flathub: migliaia di app, un clic."], imp: ["orbita-impostazioni.webp", "Settings need the real computer. Try the moon instead.", "Le impostazioni vogliono il computer vero. Prova la luna."], chiavi: ["orbita-impostazioni.webp", "KeePassXC keeps your passwords here.", "Qui KeePassXC custodisce le tue password."] };
function lancia(n) {
  mostraLauncher(false);
  if (assenti[n]) return avvisa(...assenti[n]);
  apri(n);
}
DD("[data-app]").forEach(b => b.addEventListener("click", () => {
  const f = D(`[data-win="${b.dataset.app}"]`);
  if (f && !f.classList.contains("giu") && f.classList.contains("fuoco")) return chiudi(f);
  lancia(b.dataset.app);
}));
D(".luna").addEventListener("click", () => { const n = scr.classList.toggle("notte"); D(".luna").setAttribute("aria-pressed", n); });
D(".campana").addEventListener("click", () => avvisa("orbita-note.webp", "Look up tonight. The moon is almost full.", "Stasera guarda in alto. La luna è quasi piena."));

/* ── launcher: cerca fra le app e fa i conti ── */
const lan = D(".lancia"), cerca = D(".lancia input"), griglia = D(".lancia ul");
const elenco = [["term", "orbita-terminale.webp", "Terminal", "Terminale"], ["files", "orbita-file.webp", "Files", "File"], ["calc", "orbita-calcolatrice.webp", "Calculator", "Calcolatrice"], ["note", "orbita-note.webp", "Notes", "Note"], ["foto", "orbita-immagini.webp", "Pictures", "Immagini"], ["cometa", "cometa.webp", "Cometa", "Cometa"], ["code", "orbita-progetti.webp", "Projects", "Progetti"], ["negozio", "orbita-negozio.webp", "Store", "Negozio"], ["imp", "orbita-impostazioni.webp", "Settings", "Impostazioni"]];
function conto(t) {
  t = t.replace(/[x×]/g, "*").replace(/÷/g, "/").replace(/,/g, ".").replace(/=$/, "").trim();
  if (!/^[\d.+\-*/() ]+$/.test(t) || !/\d\s*[+\-*/]\s*[\d(]/.test(t)) return "";
  try { const r = Function(`return (${t})`)(); return Number.isFinite(r) ? String(+r.toFixed(8)).replace(".", dice(".", ",")) : ""; } catch (e) { return ""; }
}
function filtra() {
  const q = cerca.value.trim().toLowerCase(), r = conto(cerca.value);
  D(".lancia output").textContent = r ? "= " + r : "";
  griglia.innerHTML = "";
  for (const [n, i, en, it] of elenco) if (!q || r || (en + " " + it).toLowerCase().includes(q)) {
    const li = document.createElement("li"), b = document.createElement("button");
    b.type = "button"; b.innerHTML = `<img src="icons/${i}" alt="">${dice(en, it)}`; b.onclick = () => lancia(n); li.append(b); griglia.append(li);
  }
}
function mostraLauncher(si) { lan.classList.toggle("on", si); lan.inert = !si; if (si) { cerca.value = ""; filtra(); lan.style.zIndex = 9000; cerca.focus({ preventScroll: true }); } }
D(".logo").addEventListener("click", () => mostraLauncher(!lan.classList.contains("on")));
cerca.addEventListener("input", filtra);
lan.addEventListener("keydown", e => { if (e.key === "Escape") { mostraLauncher(false); D(".logo").focus({ preventScroll: true }); } if (e.key === "Enter" && e.target === cerca && !conto(cerca.value)) griglia.querySelector("button")?.click(); });
scr.addEventListener("pointerdown", e => { if (lan.classList.contains("on") && !e.target.closest(".lancia, .logo")) mostraLauncher(false); });

/* ── widget, immagini, cestino ── */
DD(".fatto").forEach(b => b.addEventListener("click", () => {
  b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true");
  const n = DD('.fatto[aria-pressed="true"]').length; D(".quanti").textContent = dice(`${n} of 2`, `${n} di 2`);
}));
const foto = D('[data-win="foto"]');
DD(".foto button", foto).forEach(b => b.addEventListener("click", () => { const g = D(".grande", foto); g.querySelector("img").src = b.querySelector("img").src; g.hidden = false; g.focus({ preventScroll: true }); }));
D(".grande", foto).addEventListener("click", e => { e.currentTarget.hidden = true; });

const camion = D(".camion");
D(".cestino").addEventListener("click", () => {
  if (scr.classList.contains("lavori")) return;
  if (!camion.src) camion.src = camion.dataset.src;
  scr.classList.remove("notte"); D(".luna").setAttribute("aria-pressed", false); mostraLauncher(false);
  scr.classList.add("lavori"); camion.currentTime = 0; camion.play().catch(finito);
});
function finito() { if (!scr.classList.contains("lavori")) return; scr.classList.remove("lavori"); avvisa("orbita-file.webp", "Trash emptied. See you next time.", "Cestino vuoto. Alla prossima."); }
camion.addEventListener("ended", finito); camion.addEventListener("error", finito);

/* ── si accende quando lo zoom è finito; tornando su, tutto torna a posto ── */
let viva = null, salutato = false;
function accendi(si) {
  if (si === viva) return;
  viva = si; scr.classList.toggle("viva", si);
  vivo.forEach(e => { if (e !== lan) e.inert = !si; }); D(".barra").inert = !si;
  if (si && !salutato) { salutato = true; setTimeout(() => viva && avvisa("orbita-terminale.webp", "Drag a window to the edge", "Trascina una finestra verso il bordo"), 500); }
  if (!si) {
    mostraLauncher(false);
    const t = D('[data-win="term"]'); t.style.cssText = ""; t.classList.remove("giu", "scatta"); delete t.dataset.prima; delete t.dataset.dove;
    DD(".fin").forEach(f => f.classList.add("giu")); scr.classList.remove("lavori"); isola.classList.remove("on"); camion.pause(); segna();
  }
}
const nota = D("#nota"); let toccata = false;
nota.addEventListener("input", () => { toccata = true; });
function traduci() { filtra(); if (!toccata) nota.value = dice("Ideas for tonight\n\nBring a blanket\nFind Saturn\nWrite here, it works", "Idee per la notte\n\nPrendere la coperta\nTrovare Saturno\nScrivi pure qui, funziona"); }
lan.inert = true; traduci(); segna();
