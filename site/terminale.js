// Il terminale di prova: le risposte hanno la forma e le parole dei comandi veri, con dati di esempio
{
  const g = document.querySelector("#guscio"), fuori = g.querySelector(".fuori"), riga = g.querySelector("input"), pulsanti = [...document.querySelectorAll("[data-cmd]")];
  const calmo = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const s = (c, t) => `<span class="${c}">${t}</span>`, ok = t => s("ok", "●") + " " + t, av = t => s("av", "▲") + " " + t, no = t => s("no", "■") + " " + t, sub = t => "  " + s("g", t);
  const testa = (t, d) => ["", s("bl", t) + "  " + s("g", d), ""];
  const pulito = t => t.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  let giro_ = 0, orologio = 0;
  const comandi = {
    scudo: () => [...testa("Scudo", "come sta la sicurezza di questo computer"),
      av("Disco non cifrato"), sub("Chi ti ruba il computer può leggere i file."),
      ok("Firewall acceso"), ok("Nessun aggiornamento di sicurezza in attesa"), ok("Le correzioni di sicurezza si installano da sole"), ok("I programmi sono tenuti nei loro limiti (AppArmor)"), ok("La tua cartella è chiusa agli altri utenti"), ok("Antivirus aggiornato"), ok("Nessun cambiamento sospetto (sentinella)"),
      "", s("ok", "━".repeat(28)) + s("g", "━━") + "  " + s("ok ff", "94/100")],
    controlla: a => /pdf\.exe$/.test(a) || !a ? [...testa("Controlla", pulito(a || "fattura.pdf.exe")), no("Si finge un .pdf ma è un .exe"), sub("Doppia estensione: un trucco classico."), av("È un programma per Windows"), sub("Aprilo solo se sai chi lo ha fatto."), ok("Nessun virus conosciuto"), "", s("no ff", "Non aprirlo.")]
      : [...testa("Controlla", pulito(a)), ok("Nessun virus conosciuto"), "", s("ok ff", "Non vedo niente di strano.") + s("g", "  Nessun controllo è perfetto: conta anche chi te l'ha mandato.")],
    gabbia: a => [...testa("Gabbia", "senza internet"), s("g", "Vede solo i programmi del sistema e i file che gli hai dato. La sua cartella sparisce alla fine."), "", `${pulito((a || "gioco").replace("./", ""))}: benvenuto, terrestre`, `${pulito((a || "gioco").replace("./", ""))}: rete non raggiungibile`, "", s("g", "○") + " Ha creato 1 file nella sua cartella finta", sub(".config/gioco.ini"), "", s("g", "uscita 0")],
    pulisci: a => [...testa("Pulisci", pulito(a || "foto.jpg")), no("Diceva dove è stata scattata: 45.43710, 12.33265"), av("Fatta con: Pixel 9"), av("Quando: 2026:12:24 21:14:08"), ok(`Copia pulita: ~/${pulito((a || "foto.jpg").replace(/(\.\w+)$/, "-pulito$1"))}`), sub("L'originale non è cambiato: manda in giro la copia.")],
    pianeta: () => [{ video: ["star", "planets"][giro_++ % 2] }],
    cruscotto: () => [{ quadro: true }],
    luna: () => [...testa("Luna", "stanotte"), "Gibbosa calante", s("g", "Prossima luna piena: 22 gennaio")],
    orbita: () => ["", ...pulsanti.map(b => s("pr", "❯") + " " + b.dataset.cmd)],
  };
  comandi.help = comandi.aiuto = comandi.ls = comandi.orbita;
  const giu = () => { fuori.scrollTop = fuori.scrollHeight; };
  function scrivi(x) {
    const d = document.createElement("div"); d.className = "riga";
    if (x.video) d.innerHTML = `<video muted loop playsinline ${calmo ? "" : "autoplay"} poster="media/${x.video}.jpg" src="media/${x.video}.mp4"></video>`;
    else if (x.quadro) quadro(d); else d.innerHTML = x;
    fuori.append(d); giu();
    if (x.video) d.firstChild.addEventListener("loadedmetadata", giu, { once: true });
  }
  function quadro(d) {
    d.innerHTML = `<div class="quadro"><div>Processore <span class="bl"></span><canvas width="400" height="120"></canvas></div><div>Rete <span class="bl"></span><canvas width="400" height="120"></canvas></div><div>Memoria <span class="g">5,2 GB di 16 GB</span><div class="st"><i style="width:33%"></i></div>Disco <span class="g">340 GB liberi</span><div class="st"><i style="width:46%;background:#ff9a2e"></i></div></div><div><span class="g">programma</span><br>cometa <span class="g">12%</span><br>quickshell <span class="g">3%</span></div></div>`;
    const c = [...d.querySelectorAll("canvas")], t = d.querySelectorAll(".bl"), v = [[], []];
    const passo = () => c.forEach((k, i) => {
      const n = v[i]; n.push(Math.max(.05, Math.min(.95, (n.at(-1) ?? .4) + (Math.random() - .5) * .28))); if (n.length > 40) n.shift();
      t[i].textContent = i ? (n.at(-1) * 9).toFixed(1).replace(".", ",") + " MB/s" : Math.round(n.at(-1) * 60) + "%";
      const x = k.getContext("2d"); x.clearRect(0, 0, 400, 120); x.fillStyle = i ? "#ff9a2e" : "#4d8dff";
      n.forEach((q, j) => { for (let y = 0; y < q * 15; y++) { x.globalAlpha = .4 + y / 20; x.fillRect(j * 10, 114 - y * 8, 7, 5); } });
    });
    for (let i = 0; i < 40; i++) passo();
    clearInterval(orologio); if (!calmo) orologio = setInterval(() => { if (!d.isConnected) return clearInterval(orologio); passo(); }, 600);
  }
  let coda = 0;
  function esegui(t) {
    t = t.trim(); const io = ++coda, [n, ...a] = t.split(/\s+/);
    pulsanti.forEach(b => b.setAttribute("aria-pressed", b.dataset.cmd === t));
    if (n === "clear") { fuori.innerHTML = ""; return; }
    while (fuori.children.length > 120) fuori.firstChild.remove();
    scrivi((fuori.children.length ? "\n" : "") + s("pr", "❯") + " " + pulito(t)); if (!t) return;
    const r = Object.hasOwn(comandi, n) ? comandi[n](a.join(" ")) : ["zsh: command not found: " + pulito(n), s("g", dice("Try one of the commands on this page, or type orbita.", "Prova uno dei comandi di questa pagina, o scrivi orbita."))];
    r.forEach((x, i) => calmo ? scrivi(x) : setTimeout(() => io === coda && scrivi(x), 120 + i * 55));
  }
  // chi clicca vede il comando scriversi lettera per lettera
  function batti(t) {
    const io = ++coda; riga.value = "";
    if (calmo) return esegui(t);
    [...t].forEach((c, i) => setTimeout(() => { if (io === coda) riga.value += c; }, i * 34));
    setTimeout(() => { if (io === coda) { riga.value = ""; esegui(t); } }, t.length * 34 + 160);
  }
  const storia = []; let qui = 0;
  g.querySelector("form").addEventListener("submit", e => { e.preventDefault(); if (riga.value.trim()) storia.push(riga.value); qui = storia.length; const t = riga.value; riga.value = ""; esegui(t); });
  riga.addEventListener("keydown", e => { const d = { ArrowUp: -1, ArrowDown: 1 }[e.key]; if (d) { e.preventDefault(); qui = Math.max(0, Math.min(storia.length, qui + d)); riga.value = storia[qui] || ""; } });
  g.addEventListener("click", e => { if (!getSelection().toString() && !e.target.closest("video")) riga.focus({ preventScroll: true }); });
  pulsanti.forEach(b => b.addEventListener("click", () => batti(b.dataset.cmd)));
  new IntersectionObserver((l, o) => { if (l[0].isIntersecting) { o.disconnect(); batti("scudo"); } }, { threshold: .5 }).observe(g);
}
