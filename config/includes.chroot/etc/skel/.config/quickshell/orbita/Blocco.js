.pragma library
// Le scelte della schermata di blocco (~/.config/orbita/blocco) e dove va a finire l'orario con ogni grandezza.
// Le usano la schermata vera (Lock.qml) e l'anteprima di Impostazioni, così sono sempre uguali.
// Le stesse regole di lettura stanno in sistema.py (blocco_pulisci): prove/prova-blocco.py controlla che vadano d'accordo.
var DI_FABBRICA = { ora: 1, posto: "centro", cifre: "piene", colore: "blu", sfondo: "pianeta", data: true, luna: true, musica: true, batteria: true };
var MINUTI = { blu: "#7DB4FF", bianco: "#F4F7FC", arancio: "#FF9A3D", verde: "#74D39C", rosa: "#FF9FBC" };
var CIFRE = {      // carattere, peso, quanto è larga la cifra più larga, spazio fra le lettere, di quanto scende la luna
    piene:   { font: "Space Grotesk", peso: 700, larga: 0.65, spazio: -3, giu: 8 },
    sottili: { font: "Space Grotesk", peso: 300, larga: 0.65, spazio: -3, giu: 8 },
    alte:    { font: "Bebas Neue",    peso: 700, larga: 0.396, spazio: 2,  giu: 4 }
};
var MINIMO = 0.4, MASSIMO = 4;

// qualunque cosa ci sia scritta nel file esce una scelta buona: quello che non torna vale come di fabbrica
function pulisci(o) {
    var r = Object.assign({}, DI_FABBRICA);
    if (o === null || typeof o !== "object" || Array.isArray(o)) return r;
    if (typeof o.ora === "number" && o.ora >= MINIMO && o.ora <= MASSIMO) r.ora = o.ora;
    if (["sinistra", "centro", "destra"].indexOf(o.posto) >= 0) r.posto = o.posto;
    if (["piene", "sottili", "alte"].indexOf(o.cifre) >= 0) r.cifre = o.cifre;
    if (["blu", "bianco", "arancio", "verde", "rosa"].indexOf(o.colore) >= 0) r.colore = o.colore;
    if (o.sfondo === "scrivania" || (typeof o.sfondo === "string" && /^mia:blocco-foto-[0-9]{1,20}\.jpg$/.test(o.sfondo))) r.sfondo = o.sfondo;
    ["data", "luna", "musica", "batteria"].forEach(function (k) { if (typeof o[k] === "boolean") r[k] = o[k]; });
    return r;
}
function leggi(testo) { try { return pulisci(testo.length > 4000 ? null : JSON.parse(testo)); } catch (e) { return pulisci(null); } }

function unita(H) { return Math.max(0.68, Math.min(1.25, H / 1080)); }

// l'orario grande "k" volte: data, cifre e, sotto, il posto dell'accesso (oblò, nome, password)
function posa(W, H, s, k) {
    var u = unita(H), c = CIFRE[s.cifre], cresce = Math.max(0, Math.min(1, (k - 1) / 1.5));
    var px = Math.round(186 * u * k), alta = px * Math.max(0.86, Math.min(1.08, 1.08 - (k - 1) * 0.22));
    var data = s.data ? Math.round(23 * u * Math.max(0.85, Math.min(1.7, Math.sqrt(k)))) : 0;
    var su = H * (0.075 - 0.03 * cresce), fondo = su + data * 1.37 + alta;
    var accesso = k <= 1 ? H * 0.335 : Math.max(H * 0.335, fondo + 18 * u), spinto = accesso > H * 0.335;
    return { u: u, k: k, px: px, alta: alta, data: data, su: su, fondo: fondo, larga: k * u * (186 * 4 * c.larga + 84), accessoY: accesso, spinto: spinto,
             cima: spinto ? Math.max(H * 0.79, Math.min(H * 0.97, accesso + 299 * u + 78)) : H * 0.79 };      // se l'accesso scende, il pianeta scende con lui: il camion non passa dietro la password
}
// ci sta se l'accesso intero, con sotto la scritta "Password errata", resta sopra la musica e i pulsanti in basso
function ciSta(W, H, p) { return p.larga <= W * 0.9 && p.accessoY + 189 * p.u + 78 <= H - 94 - 14; }
function massimo(W, H, s) {
    if (ciSta(W, H, posa(W, H, s, MASSIMO))) return MASSIMO;
    var a = 1, b = MASSIMO;                       // grande come di fabbrica ci si sta sempre
    for (var i = 0; i < 24; i++) { var m = (a + b) / 2; if (ciSta(W, H, posa(W, H, s, m))) a = m; else b = m; }
    return Math.floor(a * 100) / 100;
}
function misure(W, H, s) {
    var m = massimo(W, H, s), p = posa(W, H, s, Math.min(s.ora, m));
    p.massimo = m; return p;
}
