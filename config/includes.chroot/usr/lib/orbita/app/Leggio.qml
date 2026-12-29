import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Dialogs
import QtQuick.Window
import "ui"
import "leggio"

// Leggio: leggere i PDF e lavorarci sopra.  orbita-app leggio FILE
// Le pagine le disegna poppler, i file li scrive leggio/bottega.py; qui la finestra. L'originale si tocca solo dicendolo.
Window {
    id: win
    width: 1180; height: 800
    minimumWidth: 640; minimumHeight: 440
    visible: true
    title: (Leg.percorso !== "" ? Leg.percorso.split("/").pop() + " · " : "") + Ui.t("Leggio")
    color: Ui.side

    property var pagine: JSON.parse(Leg.pagine)
    property real zoom: 1
    property string adatta: "largo"          // largo, intera, "" = a mano
    property int qui: 0
    property bool lato: width > 900
    property string scheda: "pagine"         // pagine, indice, segni
    property bool pieno: false
    readonly property bool pronto: Leg.stato === "pronto"
    readonly property bool puo: pronto && Leg.dati.modifica === true
    property alias menu: menu

    // attrezzi
    property string attrezzo: "mano"
    readonly property var attrezzi: [["mano", "mano", Ui.t("Scegli e seleziona"), "V"], ["evidenzia", "marker", Ui.t("Evidenzia"), "E"], ["sottolinea", "sottolinea", Ui.t("Sottolinea"), "U"], ["barra", "barra", Ui.t("Barra il testo"), "B"], ["nota", "note", Ui.t("Nota"), "N"], ["testo", "text", Ui.t("Scrivi"), "T"], ["penna", "pen", Ui.t("Penna"), "P"], ["freccia", "arrow", Ui.t("Freccia"), "F"], ["firma", "firma", Ui.t("Firma"), "G"], ["nascondi", "copri", Ui.t("Nascondi per davvero"), "X"]]
    property var colori: ({ evidenzia: "#FFC928", sottolinea: "#1F7CF0", barra: "#EC4C4C", nota: "#FF7A1A", testo: "#101828", penna: "#1F7CF0", freccia: "#EC4C4C" })
    readonly property color tinta: colori[attrezzo] || "#FF7A1A"
    property real grosso: 2.5
    property real corpo: 14
    property string segno: ""                // quello scelto
    property int segnoP: -1
    property string scriveSu: ""             // il testo che si sta riscrivendo
    property string firmaPronta: ""

    // testo scelto col mouse, ricerca
    property var selDa: null
    property var selA: null
    property var selB: null
    property var trovati: []
    property int trovato: -1
    property bool cercando: false
    property var perPagina: ({})
    property var lente: null
    property var ricordi: ({})
    property bool chiudi: false
    property var miei: ({})                  // i file nati qui: si salvano senza richiedere
    property var dopo: null

    function di(t) { avv.text = t; avvT.restart(); }
    function nomeSegno(k) { const a = attrezzi.find(x => x[0] === k); return a ? a[2] : k; }
    function torna() { tasti.forceActiveFocus(); }
    readonly property bool scrivendo: activeFocusItem !== null && activeFocusItem.cursorPosition !== undefined
    readonly property bool sopraTutto: ask.visible || menu.visible || [dPass, dSalva, dPeso, dChiave, dDividi, dFirma, dEsci, dNota].some(d => d.visible)

    // ── dove stanno le pagine ──
    readonly property real aria: 14
    function fattore(p) { return Math.min(1, 14400 / Math.max(p.w, p.h, 1)); }
    function largo(p) { return (p.g % 180 ? p.h : p.w) * fattore(p); }
    function alto(p) { return (p.g % 180 ? p.w : p.h) * fattore(p); }
    property var ys: []
    property real totale: 0
    property real massima: 1
    function misura() { const r = []; let y = aria, m = 1; for (let i = 0; i < pagine.length; i++) { r.push(y); y += alto(pagine[i]) * zoom + aria; m = Math.max(m, largo(pagine[i])); } ys = r; massima = m; totale = y; }
    function paginaA(y) { let a = 0, b = ys.length - 1; while (a < b) { const m = (a + b + 1) >> 1; if (ys[m] <= y) a = m; else b = m - 1; } return Math.max(0, a); }
    // resta fermo il punto (cx, cy) della vista
    function ingrandisci(z, cx, cy) {
        z = Math.max(.1, Math.min(6, z)); if (cx === undefined) cx = fl.width / 2; if (cy === undefined) cy = fl.height / 3;
        const y = fl.contentY + cy, i = paginaA(y), p = pagine[i]; if (!p) { zoom = z; misura(); return; }
        const h = alto(p) * zoom, q = Math.max(0, Math.min(1, (y - ys[i]) / h)), x = (fl.contentX + cx - fl.contentWidth / 2) / zoom;
        zoom = z; misura(); fl.contentY = limita(ys[i] + q * alto(p) * z - cy); fl.contentX = Math.max(0, Math.min(fl.contentWidth - fl.width, x * z + fl.contentWidth / 2 - cx)); chiediPresto();
    }
    function limita(y) { return Math.max(0, Math.min(Math.max(0, fl.contentHeight - fl.height), y)); }
    function perLargo() { const p = pagine[qui]; return p ? Math.max(.1, Math.min(3, (fl.width - 36) / largo(p))) : 1; }
    function perIntera() { const p = pagine[qui]; return p ? Math.max(.05, Math.min((fl.width - 24) / largo(p), (fl.height - 2 * aria) / alto(p))) : 1; }
    function riadatta() { if (!pagine.length || fl.width < 50) return; const i = qui, q = Math.max(0, (fl.contentY - (ys[i] || 0)) / Math.max(1, alto(pagine[i] || { w: 1, h: 1, g: 0 }) * zoom)); if (adatta !== "") zoom = adatta === "largo" ? perLargo() : perIntera(); misura(); fl.contentY = limita(adatta === "intera" ? ys[i] - aria : ys[i] + q * alto(pagine[i]) * zoom); fl.contentX = Math.max(0, (fl.contentWidth - fl.width) / 2); chiediPresto(); }
    function vai(i, y) { if (!pagine.length) return; i = Math.max(0, Math.min(pagine.length - 1, i)); const p = pagine[i]; qui = i; if (adatta === "intera" && y === undefined) { zoom = perIntera(); misura(); } fl.contentY = limita(ys[i] + (y > 0 && p.g === 0 ? y * fattore(p) * zoom : 0) - (y > 0 ? 40 : aria)); if (y === undefined || y <= 0) qui = i; chiediPresto(); }
    function scorri(d) { fl.contentY = limita(fl.contentY + d); }
    function foglio(i) { for (let k = 0; k < pool.count; k++) { const o = pool.itemAt(k); if (o && o.i === i) return o; } return null; }
    onPagineChanged: { if (qui >= pagine.length) qui = Math.max(0, pagine.length - 1); if (ys.length === 0 && pagine.length) riadatta(); else { misura(); fl.contentY = limita(fl.contentY); } selA = selB = null; aggiornaTrovati(); chiediPresto(); }

    // ── quali disegni servono, dal più urgente ──
    readonly property real dpr: Screen.devicePixelRatio || 1
    function chiave(p, z) { const f = z * fattore(p) * dpr; let w = p.w * f, h = p.h * f; const k = Math.min(1, Math.sqrt(9e6 / (w * h))); return [p.s, p.n, Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k))].join("."); }
    function piccola(p) { const k = 132 * Math.max(1, dpr) / Math.max(p.w, p.h * .78, 1); return [p.s, p.n, Math.max(1, Math.round(p.w * k)), Math.max(1, Math.round(p.h * k))].join("."); }
    function chiediPresto() { if (!presto.running) presto.start(); }
    Timer { id: presto; interval: 40; onTriggered: win.chiedi() }
    function chiedi() {
        if (!pronto) return; let r = [];
        if (!tavolo.visible) {
            const a = pool.prima, b = pool.ultima; for (let i = a; i <= b; i++) if (pagine[i]) r.push(piccola(pagine[i]));
            const c = []; for (let i = a; i <= b; i++) if (pagine[i]) c.push(i); c.sort((x, y) => Math.abs(x - qui) - Math.abs(y - qui)); r = c.map(i => chiave(pagine[i], zoom)).slice(0, 1).concat(r, c.slice(1).map(i => chiave(pagine[i], zoom)));
            const l = guardaLente(); if (l) r.push(l);
            if (zoom < 3) for (const i of [b + 1, a - 1]) if (pagine[i]) r.push(chiave(pagine[i], zoom));
            if (lato && scheda === "pagine") r = r.concat(minia.vuole());
        } else r = tavolo.vuole();
        Leg.chiedi(r);
    }
    // oltre i 9 milioni di punti la pagina intera peserebbe troppo: si disegna nitida solo la parte che si vede
    function guardaLente() {
        const i = qui, p = pagine[i]; if (!p) return null; const f = zoom * fattore(p) * dpr, W = Math.round(p.w * f), H = Math.round(p.h * f), o = foglio(i);
        if (W * H <= 9e6 || !o || p.g !== 0) { lente = null; return null; }
        const x0 = Math.max(0, Math.floor((fl.contentX - o.x) * dpr)), y0 = Math.max(0, Math.floor((fl.contentY - o.y) * dpr)), x1 = Math.min(W, Math.ceil((fl.contentX + fl.width - o.x) * dpr)), y1 = Math.min(H, Math.ceil((fl.contentY + fl.height - o.y) * dpr));
        if (x1 - x0 < 8 || y1 - y0 < 8) { lente = null; return null; }
        const k = [p.s, p.n, W, H, x0, y0, x1 - x0, y1 - y0].join("."); if (!lente || lente.k !== k) lente = { i: i, k: k, x: x0 / dpr, y: y0 / dpr, w: (x1 - x0) / dpr, h: (y1 - y0) / dpr };
        return k;
    }

    // ── testo scelto ──
    property point tiroA: Qt.point(0, 0)
    function tiraSelezione(x, y) {
        tiroA = Qt.point(x, y); if (!selDa) return; const v = fl.mapFromItem(contentItem, x, y), cy = fl.contentY + v.y; let i = paginaA(cy); const o = foglio(i); if (!o) return;
        const c = o.mapFromItem(contentItem, x, y), m = o.k, g = pagine[i].g, w = pagine[i].w, h = pagine[i].h, q = g === 0 ? [c.x / m, c.y / m] : g === 90 ? [c.y / m, h - c.x / m] : g === 180 ? [w - c.x / m, h - c.y / m] : [w - c.y / m, c.x / m];
        const j = o.parolaA(q[0], q[1], true); if (j < 0) return; selA = selDa; selB = { p: i, w: j }; tiro.running = v.y < 24 || v.y > fl.height - 24;
    }
    function fermaTiro() { tiro.running = false; }
    Timer { id: tiro; interval: 16; repeat: true; onTriggered: { const v = fl.mapFromItem(win.contentItem, win.tiroA.x, win.tiroA.y); win.scorri(v.y < 24 ? -12 : 12); win.tiraSelezione(win.tiroA.x, win.tiroA.y); } }
    function ordinata() { if (!selA || !selB) return null; const g = selA.p > selB.p || (selA.p === selB.p && selA.w > selB.w); return g ? [selB, selA] : [selA, selB]; }
    function copia() { const s = ordinata(); if (s) Leg.copia(s[0].p, s[0].w, s[1].p, s[1].w); }
    function segnaTesto(k) {
        if (!selA && selDa) { selA = selDa; selB = selDa; } const s = ordinata(); if (!s) return;
        for (let i = s[0].p; i <= s[1].p; i++) { const o = foglio(i); if (!o) continue; const r = o.righe(i === s[0].p ? s[0].w : 0, i === s[1].p ? s[1].w : o.parole.length - 1); if (!r.length) continue;
            if (k === "nascondi") r.forEach(q => Leg.aggiungiSegno(i, { k: k, x: q[0], y: q[1], w: q[2], h: q[3] })); else Leg.aggiungiSegno(i, { k: k, c: colori[k], rr: r }); }
        selA = selB = selDa = null;
    }

    // ── ricerca ──
    function cerca() { cercando = cer.text.trim() !== ""; trovato = -1; trovati = []; aggiornaTrovati(); Leg.cerca(cer.text); }
    function aggiornaTrovati() { const d = {}; trovati.forEach((t, n) => { const l = d[t.id] || (d[t.id] = []); t.rr.forEach(r => l.push({ n: n, r: r })); }); perPagina = d; }
    function trovatiQui(id) { return perPagina[id] || []; }
    function passa(v) {
        if (!trovati.length) return; const n = trovati.length; let k = trovato < 0 ? (v > 0 ? 0 : n - 1) : (trovato + v + n) % n;
        for (let g = 0; g < n; g++, k = (k + v + n) % n) { const i = pagine.findIndex(p => p.id === trovati[k].id); if (i >= 0) { trovato = k; const r = trovati[k].rr[0]; if (r) { const y = ys[i] + r[1] * fattore(pagine[i]) * zoom; if (pagine[i].g !== 0) vai(i); else if (y < fl.contentY + 40 || y > fl.contentY + fl.height - 120) vai(i, r[1] - fl.height * .3 / zoom); } return; } }
    }
    function chiudiCerca() { cer.text = ""; cercando = false; trovati = []; trovato = -1; aggiornaTrovati(); Leg.cerca(""); torna(); }

    // ── segni ──
    function fuocoPagina(i) { if (!scrivendo || dentroTesto.visible) { if (dentroTesto.visible) fissa(); torna(); } }
    function scegliSegno(i, s) { segno = s ? s.id : ""; segnoP = i; if (s && ["evidenzia", "sottolinea", "barra", "nota", "testo", "penna", "freccia"].includes(s.k)) segnoK = s; else segnoK = null; }
    property var segnoK: null
    function togliSegno() { if (segno !== "" && puo) { Leg.togliSegno(segnoP, segno); scegliSegno(-1, null); } }
    function tingi(c) { const d = Object.assign({}, colori); if (segnoK && attrezzo === "mano") { Leg.cambiaSegno(segnoP, segno, { c: c }); return; } d[attrezzo] = c; colori = d; }
    // un testo o una firma stanno dritti per chi guarda, anche se la pagina è girata
    function posto(p, q, w, h) { const g = (360 - p.g) % 360; return g === 0 ? { x: q[0], y: q[1], w: w, h: h, g: g } : g === 90 ? { x: q[0] - h, y: q[1], w: h, h: w, g: g } : g === 180 ? { x: q[0] - w, y: q[1] - h, w: w, h: h, g: g } : { x: q[0], y: q[1] - w, w: h, h: w, g: g }; }
    function scrivi(f, s, q) {
        if (!puo) return; fissa(); const p = f.p; let a = q;
        if (s) { const g = s.g || 0; a = g === 0 ? [s.x, s.y] : g === 90 ? [s.x + s.w, s.y] : g === 180 ? [s.x + s.w, s.y + s.h] : [s.x, s.y + s.h]; }
        dentroTesto.f = f; dentroTesto.pag = f.i; dentroTesto.id_ = f.chi; dentroTesto.a = a; dentroTesto.vecchio = s; dentroTesto.corpo = s ? s.s : corpo; dentroTesto.tinta_ = s ? s.c : tinta; txt.text = s ? s.t : ""; scriveSu = s ? s.id : ""; dentroTesto.visible = true; txt.forceActiveFocus(); txt.cursorPosition = txt.text.length;
    }
    function fissa() {
        if (!dentroTesto.visible) return; const t = txt.text.replace(/\s+$/, ""), v = dentroTesto.vecchio, i = pagine.findIndex(p => p.id === dentroTesto.id_); dentroTesto.visible = false; scriveSu = "";
        if (i >= 0) { txt.text = t; const m = Object.assign({ k: "testo", t: t, c: String(dentroTesto.tinta_), s: dentroTesto.corpo }, posto(pagine[i], dentroTesto.a, Math.ceil(txt.contentWidth) + 2, Math.ceil(txt.contentHeight))); if (v) { if (t === "") Leg.togliSegno(i, v.id); else if (t !== v.t) Leg.cambiaSegno(i, v.id, m); } else if (t !== "") Leg.aggiungiSegno(i, m); }
        txt.text = ""; if (attrezzo === "testo") attrezzo = "mano";
    }
    function nota(f, s, q) { dNota.pag = f.i; dNota.vecchia = s; dNota.a = q; notaT.text = s ? s.t : ""; dNota.solo = !puo; dNota.apri(); attrezzo = "mano"; }
    function posaFirma(f, q) {
        if (firmaPronta === "") { dFirma.poi = null; dFirma.prepara(); return; }
        const p = f.p, w = Math.min(170, p.w * .4), h = w * Leg.forma(firmaPronta), d = Leg.aggiungiSegno(f.i, Object.assign({ k: "firma", f: firmaPronta }, posto(p, q, w, h))); attrezzo = "mano"; if (d !== "") { segno = d; segnoP = f.i; segnoK = null; }
    }
    function firmaIn(f, r) { const i = f.i, fatto = () => { const o = Leg.forma(firmaPronta), k = Math.min(r[2], r[3] / o), w = k, h = k * o; Leg.aggiungiSegno(i, { k: "firma", f: firmaPronta, x: r[0] + (r[2] - w) / 2, y: r[1] + (r[3] - h) / 2, w: w, h: h, g: 0 }); }; if (firmaPronta !== "") fatto(); else { dFirma.poi = fatto; dFirma.prepara(); } }
    function segui(l) { if (l[1] === "") { storia.push([qui, fl.contentY]); vai(l[2], l[3]); return; } const u = l[1], web = /^(https?:\/\/|mailto:)\S+$/i.test(u); if (web) ask.show(Ui.t("Aprire questo indirizzo?"), u, Ui.t("Apri"), null, () => Leg.apriFuori(u)); else ask.show(Ui.t("Questo collegamento non si apre"), Ui.t("Non porta a una pagina web: %1", u), Ui.t("Va bene"), null, () => {}); }
    property var storia: []
    function menuPagina(f, s, l, p) {
        const v = []; if (s) { scegliSegno(f.i, s); if (puo) { if (s.k === "testo") v.push([Ui.t("Modifica"), "pencil", () => scrivi(f, s, [0, 0])]); if (s.k === "nota") v.push([Ui.t("Modifica"), "pencil", () => nota(f, s, null)]); v.push([Ui.t("Togli"), "trash", () => togliSegno(), true]); } }
        else {
            if (selA && Leg.dati.copia) v.push([Ui.t("Copia"), "copy", () => copia()]);
            if (selA && puo) v.push([Ui.t("Evidenzia"), "marker", () => segnaTesto("evidenzia")], [Ui.t("Sottolinea"), "text", () => segnaTesto("sottolinea")], [Ui.t("Barra il testo"), "minus", () => segnaTesto("barra")], [Ui.t("Nascondi per davvero"), "blur", () => segnaTesto("nascondi")]);
            if (l && l[1] !== "") v.push([Ui.t("Copia l'indirizzo"), "copy", () => Sys.copy(l[1])]);
            if (v.length) v.push(null);
            if (puo) v.push([Ui.t("Ruota la pagina"), "rotate", () => Leg.gira([f.i], 90)]);
            v.push([Ui.t("Tutte le pagine"), "grid", () => sulTavolo(f.i)]);
        }
        if (v.length) menu.show(p.x, p.y, v);
    }
    function sulTavolo(i) { fissa(); attrezzo = "mano"; tavolo.apri(i === undefined ? qui : i); chiediPresto(); }
    function lasciaTavolo(i) { tavolo.visible = false; if (i >= 0) vai(i); torna(); chiediPresto(); }

    // ── file ──
    FileDialog { id: fApri; title: Ui.t("Apri un PDF"); nameFilters: ["PDF (*.pdf *.PDF)"]; onAccepted: win.apri(Sys.path(String(selectedFile))) }
    FileDialog { id: fPiu; property int dove: 0; title: Ui.t("Aggiungi PDF o foto"); fileMode: FileDialog.OpenFiles; nameFilters: [Ui.t("PDF e immagini") + " (*.pdf *.PDF *.png *.jpg *.jpeg *.webp *.gif *.bmp *.tif *.tiff *.heic *.avif *.PNG *.JPG *.JPEG *.HEIC)"]; onAccepted: Leg.aggiungi(selectedFiles.map(String), dove) }
    FileDialog { id: fDove; property var come: ({}); title: Ui.t("Salva una copia"); fileMode: FileDialog.SaveFile; defaultSuffix: "pdf"; nameFilters: ["PDF (*.pdf)"]; onAccepted: win.salvaIn(Sys.path(String(selectedFile)), come) }
    FileDialog { id: fFirma; title: Ui.t("Scegli la foto della firma"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.heic *.PNG *.JPG *.JPEG *.HEIC)"]; onAccepted: dFirma.foto(String(selectedFile)) }
    function apri(f, pw) { const via = () => { ys = []; chiudiCerca(); lente = null; selA = selB = null; tavolo.visible = false; qui = 0; Leg.apri(f, pw || ""); }; ricorda(); if (Leg.sporco && f !== Leg.percorso) { dEsci.poi = via; dEsci.apri(); } else via(); }
    function scegliDaAggiungere(i) { fPiu.dove = i; fPiu.open(); }
    function salva(poi) { fissa(); finito = poi || null; if (!pronto || !puo) return; if (!Leg.sporco) { di(Ui.t("Non c'è niente da salvare.")); return; } if (miei[Leg.percorso] && !Leg.cambiatoFuori()) salvaIn(Leg.percorso, {}); else dSalva.prepara(); }
    function salvaIn(f, come) { rimettiA = [qui, fl.contentY / Math.max(1, totale), zoom, adatta]; Leg.salva(f, come); }
    property var rimettiA: null
    function ricorda() { if (!pronto) return; const r = Object.assign({}, ricordi); r[Leg.percorso] = { p: qui, q: (fl.contentY - (ys[qui] || 0)) / Math.max(1, alto(pagine[qui] || { w: 1, h: 1, g: 0 }) * zoom), z: zoom, a: adatta, t: Date.now() }; const k = Object.keys(r).sort((a, b) => r[b].t - r[a].t).slice(0, 200), o = {}; k.forEach(x => o[x] = r[x]); ricordi = o; Sys.remember("leggio", JSON.stringify(o)); }
    function voce(cosa, d) {
        if (!pronto) return null;
        if (cosa === "avanti") vai(qui + 1); else if (cosa === "indietro") vai(qui - 1); else if (cosa === "piu") { adatta = ""; ingrandisci(zoom * 1.25); } else if (cosa === "meno") { adatta = ""; ingrandisci(zoom / 1.25); } else if (cosa === "cerca" && d) { cer.text = d; cerca(); } else return null;
        return "";
    }
    Component.onCompleted: { try { ricordi = JSON.parse(Sys.recall("leggio")) || {}; } catch (e) {} torna(); if (Sys.arg !== "") apri(Sys.arg); }
    onClosing: c => { fissa(); ricorda(); if (Leg.sporco && !chiudi) { c.accepted = false; dEsci.poi = () => { chiudi = true; win.close(); }; dEsci.apri(); } }
    onWidthChanged: if (width < 900 && lato) lato = false

    Connections {
        target: Leg
        function onAperto() {
            if (Leg.stato === "password") { dPass.apri(); pwd.text = ""; } else dPass.chiudi();
            if (Leg.stato !== "pronto") return;
            Sys.here(Leg.percorso); const r = win.rimettiA, m = win.ricordi[Leg.percorso]; win.rimettiA = null; win.scheda = Leg.dati.indice.length && win.pagine.length > 12 && !r ? "indice" : win.scheda;
            if (r) { win.adatta = r[3]; win.zoom = r[2]; win.misura(); win.qui = Math.min(r[0], win.pagine.length - 1); fl.contentY = win.limita(r[1] * win.totale); }
            else { win.adatta = m ? m.a : "largo"; if (m) { win.zoom = Math.max(.1, Math.min(6, m.z)); win.qui = Math.max(0, Math.min(win.pagine.length - 1, m.p)); } win.misura(); win.riadatta(); if (m) fl.contentY = win.limita(win.ys[win.qui] + m.q * win.alto(win.pagine[win.qui]) * win.zoom); }
            const d = Leg.dati; if (Leg.ritrovata) win.di(Ui.t("Ho ritrovato le modifiche che non avevi salvato.")); else if (!d.modifica) win.di(Ui.t("Protetto: si legge, ma per cambiarlo serve la password del proprietario.")); else if (d.xfa) win.di(Ui.t("Questo modulo è di un tipo vecchio che qui non si può compilare.")); else if (d.campi > 0 && !r) win.di(d.calcoli ? Ui.t("È un modulo: scrivi nei campi azzurri. I totali non si calcolano da soli.") : Ui.t("È un modulo: scrivi nei campi azzurri.")); else if (d.allegati > 0) win.di(Ui.t("Dentro ci sono file allegati: Leggio non li apre."));
            win.torna(); win.chiediPresto(); if (win.dopo) { const f = win.dopo; win.dopo = null; f(); }
        }
        function onTrovatiPronti(j, fine, n) { const l = JSON.parse(j); win.trovati = l; win.aggiornaTrovati(); win.cercando = !fine; if (win.trovato < 0 && l.length) { const q = l.findIndex(t => win.pagine.findIndex(p => p.id === t.id) >= win.qui); win.trovato = (q < 0 ? 0 : q) - 1; win.trovato < 0 ? win.passa(1) : win.passa(1); } }
        function onCopiato(n) { win.di(n === 1 ? Ui.t("Copiata una parola") : Ui.t("Copiate %1 parole", String(n))); }
        function onErrore(t, x) { ask.show(t, x, Ui.t("Va bene"), null, () => {}); }
        function onAggiunte(a, n) { win.di(n === 1 ? Ui.t("Una pagina in più") : Ui.t("%1 pagine in più", String(n))); if (tavolo.visible) tavolo.fila(a, n); else win.vai(a); }
        function onFatto(cosa, f) { ask.show(cosa === "diviso" ? Ui.t("Diviso") : Ui.t("Estratto"), Ui.t("È in «%1».", f.split("/").pop()), Ui.t("Mostra la cartella"), null, () => Leg.mostra(f)); }
        function onSalvato(f, r) {
            const m = Object.assign({}, win.miei); m[f] = true; win.miei = m; const n = f.split("/").pop();
            win.dopo = () => { if (r.altrove && r.altrove.length) { const a = r.altrove[0]; ask.show(Ui.t("Nascosto. Ma compare anche altrove"), r.altrove.map(x => "«" + x.t + "»: " + (x.pagine.length === 1 ? Ui.t("pagina %1", x.pagine[0]) : Ui.t("pagine %1", x.pagine.join(", ")))).join("\n"), Ui.t("Cercalo"), null, () => { cer.text = a.t; win.cerca(); }); } else if (r.coperte) win.di(Ui.t("Salvato: quello che hai coperto non è più nel file.")); else if (win.pesato) { win.di(r.peso < r.prima * .97 ? Ui.t("Da %1 a %2", win.peso(r.prima), win.peso(r.peso)) : Ui.t("Era già leggero: più di così non si riduce.")); win.pesato = false; } else win.di(Ui.t("Salvato come «%1»", n)); if (win.finito) win.finito(); };
            Leg.apri(f, r.password || "");
        }
    }
    property bool pesato: false
    property var finito: null
    function peso(b) { return b > 1e6 ? (b / 1e6).toLocaleString(Ui.loc, "f", 1) + " MB" : Math.max(1, Math.round(b / 1000)) + " kB"; }

    // ── tasti ──
    Item {
        id: tasti
        focus: true
        Keys.onPressed: e => {
            if (!win.pronto || tavolo.visible) return; e.accepted = true; const c = e.modifiers & Qt.ControlModifier, a = fl.height * .88;
            if (e.key === Qt.Key_Down) win.scorri(60); else if (e.key === Qt.Key_Up) win.scorri(-60);
            else if (e.key === Qt.Key_Left && !(e.modifiers & Qt.AltModifier)) { if (fl.contentWidth > fl.width + 2) fl.contentX = Math.max(0, fl.contentX - 60); else win.vai(win.qui - 1); } else if (e.key === Qt.Key_Right) { if (fl.contentWidth > fl.width + 2) fl.contentX = Math.min(fl.contentWidth - fl.width, fl.contentX + 60); else win.vai(win.qui + 1); }
            else if (e.key === Qt.Key_Left && win.storia.length) { const s = win.storia.pop(); fl.contentY = win.limita(s[1]); }
            else if (e.key === Qt.Key_PageDown || (e.key === Qt.Key_Space && !(e.modifiers & Qt.ShiftModifier))) { if (win.pieno || win.adatta === "intera") win.vai(win.qui + 1); else win.scorri(a); }
            else if (e.key === Qt.Key_PageUp || e.key === Qt.Key_Space) { if (win.pieno || win.adatta === "intera") win.vai(win.qui - 1); else win.scorri(-a); }
            else if (e.key === Qt.Key_Home) win.vai(0); else if (e.key === Qt.Key_End) win.vai(win.pagine.length - 1);
            else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) win.togliSegno();
            else if (e.key === Qt.Key_Escape) { if (win.pieno) win.piena(false); else if (win.attrezzo !== "mano") win.attrezzo = "mano"; else if (win.segno !== "") win.scegliSegno(-1, null); else { win.selA = win.selB = null; if (cer.text !== "") win.chiudiCerca(); } }
            else if (!c && !(e.modifiers & Qt.AltModifier) && win.puo && !win.pieno && win.attrezzi.some(x => x[3] === e.text.toUpperCase())) win.attrezzo = win.attrezzi.find(x => x[3] === e.text.toUpperCase())[0];
            else e.accepted = false;
        }
    }
    onAttrezzoChanged: { if (dentroTesto.visible && attrezzo !== "testo") fissa(); if (attrezzo !== "mano") { scegliSegno(-1, null); selA = selB = null; } if (attrezzo === "firma" && firmaPronta === "") { dFirma.poi = null; dFirma.prepara(); } }
    function piena(v) { pieno = v; if (v) { fissa(); attrezzo = "mano"; tavolo.visible = false; prima_ = adatta; adatta = "intera"; win.showFullScreen(); } else { adatta = prima_; win.showNormal(); } Qt.callLater(riadatta); torna(); }
    property string prima_: "largo"
    Shortcut { sequence: "Ctrl+Z"; enabled: !win.scrivendo && !win.sopraTutto; onActivated: Leg.annulla() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: !win.scrivendo && !win.sopraTutto; onActivated: Leg.ripeti() }
    Shortcut { sequence: "Ctrl+S"; enabled: !win.sopraTutto; onActivated: { win.torna(); win.salva(null); } }
    Shortcut { sequence: "Ctrl+Shift+S"; enabled: win.pronto && !win.sopraTutto; onActivated: win.scegliDove({}, Ui.t(" – copia")) }
    Shortcut { sequence: "Ctrl+O"; enabled: !win.sopraTutto; onActivated: fApri.open() }
    Shortcut { sequence: "Ctrl+P"; enabled: win.pronto && !win.sopraTutto; onActivated: win.stampa() }
    Shortcut { sequence: "Ctrl+F"; enabled: win.pronto && !win.sopraTutto; onActivated: { if (win.pieno) win.piena(false); tavolo.visible = false; cer.input.forceActiveFocus(); cer.input.selectAll(); } }
    Shortcut { sequences: ["F3", "Ctrl+G"]; onActivated: win.passa(1) }
    Shortcut { sequences: ["Shift+F3", "Ctrl+Shift+G"]; onActivated: win.passa(-1) }
    Shortcut { sequence: "Ctrl+C"; enabled: !win.scrivendo && win.selA !== null; onActivated: win.copia() }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; onActivated: { win.adatta = ""; win.ingrandisci(win.zoom * 1.2); } }
    Shortcut { sequence: "Ctrl+-"; onActivated: { win.adatta = ""; win.ingrandisci(win.zoom / 1.2); } }
    Shortcut { sequence: "Ctrl+0"; onActivated: { win.adatta = "largo"; win.riadatta(); } }
    Shortcut { sequence: "F11"; enabled: win.pronto && !win.sopraTutto; onActivated: win.piena(!win.pieno) }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    function stampa() { if (!Leg.dati.stampa) { di(Ui.t("Chi ha fatto questo PDF ha vietato di stamparlo.")); return; } fissa(); Leg.stampa(); }

    // ── a sinistra: miniature, indice, segni ──
    Item {
        id: sin
        z: 1                                 // i nomi dei pulsanti passano sopra il foglio
        visible: win.lato && win.pronto && !win.pieno; width: visible ? 208 : 0; height: parent.height
        Row {
            x: 12; y: 16; spacing: 4
            Repeater { model: [["pagine", "img", Ui.t("Miniature")], ["indice", "list", Ui.t("Indice")], ["segni", "note", Ui.t("Note e segni")]]
                IconBtn { required property var modelData; width: 58; icon: modelData[1]; tip: modelData[2]; on: win.scheda === modelData[0]; onClicked: { win.scheda = modelData[0]; win.chiediPresto(); } } }
        }
        ListView {
            id: minia
            function vuole() { const r = [], a = Math.max(0, Math.floor(contentY / 186)), b = Math.min(win.pagine.length, a + Math.ceil(height / 186) + 1); for (let i = a; i < b; i++) r.push(win.piccola(win.pagine[i])); return r; }
            visible: win.scheda === "pagine"; anchors.fill: parent; anchors.topMargin: 64; anchors.bottomMargin: 8; clip: true; model: win.pagine.length; cacheBuffer: 100; boundsBehavior: Flickable.StopAtBounds
            onContentYChanged: win.chiediPresto()
            C.ScrollBar.vertical: C.ScrollBar {}
            Connections { target: win; function onQuiChanged() { if (!minia.moving) minia.positionViewAtIndex(win.qui, ListView.Contain); } }
            delegate: Item {
                id: mi
                required property int index
                readonly property var p: win.pagine[index] || null
                readonly property string chiave: p ? win.piccola(p) : ""
                readonly property bool storta: p !== null && p.g % 180 !== 0
                readonly property real k: p ? Math.min(118 / (storta ? p.h : p.w), 150 / (storta ? p.w : p.h)) : 1
                property string vista: ""
                function guarda() { vista = chiave !== "" && Leg.ce(chiave) ? chiave : ""; }
                onChiaveChanged: guarda()
                Component.onCompleted: guarda()
                Connections { target: Leg; function onVisto(k, ok) { if (ok && k === mi.chiave) mi.vista = k; } }
                width: minia.width; height: 186
                Rectangle { anchors.fill: parent; anchors.margins: 4; anchors.leftMargin: 14; anchors.rightMargin: 14; radius: 14; color: win.qui === mi.index ? Ui.alpha(Ui.accent, .16) : mm.containsMouse ? Ui.hover : "transparent" }
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 84 - height / 2; width: mi.p ? mi.p.w * mi.k : 1; height: mi.p ? mi.p.h * mi.k : 1; rotation: mi.p ? mi.p.g : 0; color: "white"; border.width: 1; border.color: Ui.dark ? "#0A0E16" : "#BFCDE0"
                    Image { anchors.fill: parent; anchors.margins: 1; source: mi.vista !== "" ? "image://leggio/" + mi.vista : ""; cache: false; smooth: true; mipmap: true } }
                Text { anchors.horizontalCenter: parent.horizontalCenter; y: 162; text: String(mi.index + 1); color: win.qui === mi.index ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                Accessible.role: Accessible.ListItem; Accessible.name: Ui.t("Pagina %1", String(index + 1)); Accessible.onPressAction: win.vai(index)
                MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor; onDoubleClicked: win.sulTavolo(mi.index)
                    onClicked: e => { if (e.button === Qt.LeftButton) { win.vai(mi.index); win.torna(); return; } const q = mapToItem(null, e.x, e.y), i = mi.index, v = [[Ui.t("Tutte le pagine"), "grid", () => win.sulTavolo(i)]]; if (win.puo) v.push([Ui.t("Ruota a destra"), "rotate", () => Leg.gira([i], 90)], [Ui.t("Togli"), "trash", () => { if (!Leg.togli([i])) win.di(Ui.t("Almeno una pagina deve restare.")); }, true]); menu.show(q.x, q.y, v); } }
            }
        }
        ListView {
            id: ind
            visible: win.scheda === "indice"; anchors.fill: parent; anchors.topMargin: 64; anchors.bottomMargin: 8; clip: true; model: win.pronto ? Leg.dati.indice : []; boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: C.ScrollBar {}
            Text { visible: ind.count === 0; x: 18; y: 8; width: parent.width - 36; wrapMode: Text.Wrap; text: Ui.t("Questo PDF non ha un indice."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
            delegate: Rectangle {
                id: vi
                required property var modelData
                x: 8; width: ind.width - 16; height: ti.implicitHeight + 14; radius: 10; color: mv.containsMouse ? Ui.hover : "transparent"
                function vai() { const i = Leg.dov_e(0, modelData.p); if (i < 0) win.di(Ui.t("Questa pagina non c'è più.")); else win.vai(i, modelData.y); }
                Text { id: ti; x: 10 + vi.modelData.liv * 12; width: parent.width - x - 8; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; textFormat: Text.PlainText; text: vi.modelData.t; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: vi.modelData.liv ? Font.Medium : Font.Bold }
                Tasto { nome: vi.modelData.t; ruolo: Accessible.TreeItem; onPremuto: vi.vai() }
                MouseArea { id: mv; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vi.vai() }
            }
        }
        ListView {
            id: sgn
            property var tutti: []
            function rifai() { tutti = visible ? Leg.tuttiSegni() : tutti; }
            onVisibleChanged: rifai()
            Connections { target: Leg; function onCambiato() { sgn.rifai(); } }
            visible: win.scheda === "segni" && sin.visible; anchors.fill: parent; anchors.topMargin: 64; anchors.bottomMargin: 8; clip: true; model: tutti; boundsBehavior: Flickable.StopAtBounds; spacing: 4
            C.ScrollBar.vertical: C.ScrollBar {}
            Text { visible: sgn.count === 0; x: 18; y: 8; width: parent.width - 36; wrapMode: Text.Wrap; text: Ui.t("Ancora nessun segno. Gli attrezzi sono in basso."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
            delegate: Rectangle {
                id: vs
                required property var modelData
                x: 8; width: sgn.width - 16; height: 50; radius: 12; color: win.segno === modelData.id ? Ui.alpha(Ui.accent, .16) : mg.containsMouse ? Ui.hover : "transparent"
                function vai() { const s = Leg.segni(modelData.p).find(x => x.id === modelData.id); if (!s) return; win.vai(modelData.p, Math.max(1, (s.y !== undefined ? s.y : s.rr ? s.rr[0][1] : s.pts[0][1]) - 80)); win.attrezzo = "mano"; win.scegliSegno(modelData.p, s); }
                Rectangle { x: 10; anchors.verticalCenter: parent.verticalCenter; width: 10; height: 26; radius: 5; color: vs.modelData.c || "#0B0E14"; border.width: 1; border.color: Ui.line }
                Column { x: 30; width: parent.width - 38; anchors.verticalCenter: parent.verticalCenter
                    Text { width: parent.width; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; textFormat: Text.PlainText; text: vs.modelData.t.replace(/\s+/g, " ") || win.nomeSegno(vs.modelData.k); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                    Text { text: Ui.t("Pagina %1", String(vs.modelData.p + 1)); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                Tasto { nome: win.nomeSegno(vs.modelData.k) + ", " + Ui.t("Pagina %1", String(vs.modelData.p + 1)) + ", " + vs.modelData.t; onPremuto: vs.vai() }
                MouseArea { id: mg; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vs.vai() }
            }
        }
    }

    // ── il foglio ──
    Rectangle {
        id: tela
        x: sin.width + (win.pieno ? 0 : 8); y: win.pieno ? 0 : 8; width: parent.width - x - (win.pieno ? 0 : 8); height: parent.height - (win.pieno ? 0 : 16); radius: win.pieno ? 0 : 18; clip: true
        color: win.pieno ? "#0B0E14" : Ui.card; border.width: win.pieno ? 0 : 1; border.color: Ui.line
        readonly property real testa: win.pieno ? 0 : 60

        Rectangle { visible: win.pronto; y: tela.testa; x: win.pieno ? 0 : 1; width: parent.width - 2 * x; height: parent.height - y - (win.pieno ? 0 : 1); color: win.pieno ? "#0B0E14" : Ui.dark ? "#121824" : "#E4ECF7"; bottomLeftRadius: win.pieno ? 0 : 17; bottomRightRadius: win.pieno ? 0 : 17 }
        Flickable {
            id: fl
            visible: win.pronto && !tavolo.visible; x: 1; y: tela.testa; width: parent.width - 2; height: parent.height - y - 1; clip: true; boundsBehavior: Flickable.StopAtBounds; pixelAligned: true
            contentWidth: Math.max(width, win.massima * win.zoom + 36); contentHeight: win.totale + (win.pieno ? 0 : 56); flickDeceleration: 4500; maximumFlickVelocity: 9000
            onContentYChanged: { const y = contentY + height * .35; if (win.ys.length) win.qui = contentY >= contentHeight - height - 1 && contentHeight > height ? Math.max(win.paginaA(y), Math.min(win.qui, win.pagine.length - 1)) : win.paginaA(y); win.chiediPresto(); if (dentroTesto.visible) win.fissa(); }
            onContentXChanged: win.chiediPresto()
            onWidthChanged: Qt.callLater(win.riadatta)
            onHeightChanged: Qt.callLater(win.riadatta)
            C.ScrollBar.vertical: C.ScrollBar { id: sb; policy: C.ScrollBar.AsNeeded; minimumSize: .04
                Rectangle { visible: sb.pressed; x: -width - 8; y: sb.visualPosition * sb.height; width: np.implicitWidth + 22; height: 30; radius: 15; color: Ui.accent; Text { id: np; anchors.centerIn: parent; text: String(win.qui + 1); color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } } }
            C.ScrollBar.horizontal: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
            MouseArea { width: fl.contentWidth; height: fl.contentHeight; onPressed: e => { win.fuocoPagina(-1); win.scegliSegno(-1, null); win.selA = win.selB = null; e.accepted = false; } }
            Repeater {
                id: pool
                model: 14
                // poche pagine vere, che si scambiano il posto mentre si scorre: 5 o 5000 pagine pesano uguale
                readonly property int prima: win.ys.length ? win.paginaA(fl.contentY) : 0
                readonly property int ultima: win.ys.length ? Math.min(prima + count - 1, win.paginaA(fl.contentY + fl.height)) : -1
                Foglietto {
                    required property int index
                    fin: win
                    ing: win.zoom
                    i: { const n = pool.count, p = pool.prima + ((index - pool.prima) % n + n) % n; return p <= pool.ultima ? p : -1; }
                    x: Math.round((fl.contentWidth - width) / 2); y: i >= 0 ? Math.round(win.ys[i] || 0) : 0
                }
            }
            // il testo che si sta scrivendo, sempre dritto
            Item {
                id: dentroTesto
                property var f: null
                property int pag: -1
                property string id_: ""
                property var a: [0, 0]
                property var vecchio: null
                property real corpo: 14
                property color tinta_: "#101828"
                visible: false
                readonly property real k: f ? f.k : 1
                readonly property point o: { if (!f || !f.p) return Qt.point(0, 0); const g = f.p.g, w = f.p.w, h = f.p.h; return g === 0 ? Qt.point(a[0], a[1]) : g === 90 ? Qt.point(h - a[1], a[0]) : g === 180 ? Qt.point(w - a[0], h - a[1]) : Qt.point(a[1], w - a[0]); }
                x: f ? f.x + o.x * k : 0; y: f ? f.y + o.y * k : 0; scale: k; transformOrigin: Item.TopLeft; width: txt.width; height: txt.height
                Rectangle { anchors.fill: parent; anchors.margins: -4 / dentroTesto.k; radius: 4 / dentroTesto.k; color: Qt.rgba(1, 1, 1, .85); border.width: 2 / dentroTesto.k; border.color: "#1F7CF0" }
                TextEdit { id: txt; width: Math.max(60 / dentroTesto.k, contentWidth + 4); height: contentHeight; textFormat: TextEdit.PlainText; color: dentroTesto.tinta_; font.family: "Manrope"; font.weight: Font.DemiBold; font.pixelSize: dentroTesto.corpo; font.letterSpacing: .005; selectByMouse: true; selectionColor: "#1F7CF0"
                    Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Scrivi")
                    Keys.onPressed: e => { if (e.key === Qt.Key_Escape || ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier))) { e.accepted = true; win.fissa(); win.torna(); } } }
            }
            WheelHandler { acceptedModifiers: Qt.ControlModifier; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad; onWheel: e => { win.adatta = ""; const p = fl.mapToItem(fl, point.position.x, point.position.y); win.ingrandisci(win.zoom * Math.pow(1.0018, e.angleDelta.y), point.position.x - fl.contentX < 0 ? undefined : point.position.x - (point.position.x > fl.width ? fl.contentX : 0), point.position.y - (point.position.y > fl.height ? fl.contentY : 0)); e.accepted = true; } }
        }
        PinchHandler { target: null; enabled: win.pronto && !tavolo.visible; onScaleChanged: d => { win.adatta = ""; win.ingrandisci(win.zoom * d, centroid.position.x, centroid.position.y - tela.testa); } }
        Tavolo { id: tavolo; fin: win; visible: false; x: 1; y: tela.testa; width: parent.width - 2; height: parent.height - y - 1; bottomLeftRadius: 17; bottomRightRadius: 17 }

        // ── testata ──
        Item {
            id: testata
            visible: !win.pieno && win.pronto; width: parent.width; height: 60
            IconBtn { id: bl; x: 12; y: 12; icon: "app"; tip: Ui.t("Colonna di lato"); on: win.lato; onClicked: { win.lato = !win.lato; win.chiediPresto(); } }
            Column {
                x: 58; y: 11; width: Math.max(60, destri.x - x - 14)
                Text { width: parent.width; horizontalAlignment: Text.AlignLeft; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: (Leg.percorso.split("/").pop() || "").replace(/\.pdf$/i, ""); color: Ui.ink; font.family: Ui.display; font.pixelSize: 16; font.weight: Font.Bold }
                Text { width: parent.width; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; text: Leg.lavora !== "" ? Leg.lavora : Ui.t("Pagina %1 di %2", String(win.qui + 1), String(win.pagine.length)) + (Leg.sporco ? " · " + Ui.t("da salvare") : ""); color: Leg.lavora !== "" ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
            }
            Row {
                id: destri
                anchors.right: parent.right; anchors.rightMargin: 12; y: 12; spacing: 4
                Text { visible: cer.text !== "" && (win.trovati.length > 0 || !win.cercando); anchors.verticalCenter: parent.verticalCenter; rightPadding: 4; text: win.trovati.length ? Ui.t("%1 di %2", String(win.trovato + 1), String(win.trovati.length)) : Ui.t("Niente"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                IconBtn { visible: win.trovati.length > 0; width: 28; icon: "left"; rotation: 90; onClicked: win.passa(-1); Accessible.name: Ui.t("Risultato prima") }
                IconBtn { visible: win.trovati.length > 0; width: 28; icon: "right"; rotation: 90; onClicked: win.passa(1); Accessible.name: Ui.t("Risultato dopo") }
                Field { id: cer; width: testata.width > 760 ? 210 : 130; hint: Ui.t("Cerca"); icon: "search"; onTextChanged: cerT.restart(); onAccepted: { if (cerT.running) { cerT.stop(); win.cerca(); } else win.passa(1); } onEscaped: win.chiudiCerca()
                    Keys.onPressed: e => { if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && e.modifiers & Qt.ShiftModifier) { win.passa(-1); e.accepted = true; } }
                    Timer { id: cerT; interval: 260; onTriggered: win.cerca() } }
                IconBtn { icon: "undo"; tip: Ui.t("Annulla"); enabled: Leg.puoAnnulla; onClicked: Leg.annulla() }
                IconBtn { visible: testata.width > 620; icon: "grid"; tip: Ui.t("Tutte le pagine"); on: tavolo.visible; onClicked: tavolo.visible ? win.lasciaTavolo(-1) : win.sulTavolo() }
                IconBtn { id: bm; icon: ""; tip: Ui.t("Altro"); onClicked: { const q = mapToItem(null, 0, height + 4); win.altro(q.x + width - 230, q.y); }
                    Row { anchors.centerIn: parent; spacing: 3; Repeater { model: 3; Rectangle { width: 4; height: 4; radius: 2; color: Ui.ink } } } }
                Btn { text: Ui.t("Salva"); main: Leg.sporco; enabled: win.puo && Leg.lavora === ""; onClicked: win.salva(null) }
            }
            Rectangle { y: 59; width: parent.width; height: 1; color: Ui.line }
        }

        // ── attrezzi ──
        Rectangle {
            id: barra
            visible: win.pronto && !win.pieno && !tavolo.visible && win.puo
            anchors.horizontalCenter: parent.horizontalCenter; anchors.horizontalCenterOffset: tela.width > 760 ? 0 : -((zz.width + 8) / 2); anchors.bottom: parent.bottom; anchors.bottomMargin: 14
            width: atr.implicitWidth + 16; height: 50; radius: 25; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent; hoverEnabled: true }
            Row { id: atr; anchors.centerIn: parent; spacing: tela.width > 760 ? 2 : 0; Repeater { model: win.attrezzi; Attrezzo { required property var modelData; lato: tela.width > 760 ? 38 : 34; icona: modelData[1]; nome: modelData[2]; lettera: modelData[3]; on: win.attrezzo === modelData[0]; onClicked: { win.attrezzo = modelData[0]; win.torna(); } } } }
        }
        Rectangle {
            readonly property string k: win.attrezzo !== "mano" ? win.attrezzo : win.segnoK ? win.segnoK.k : ""
            visible: barra.visible && (["evidenzia", "sottolinea", "barra", "nota", "testo", "penna", "freccia", "nascondi", "firma"].includes(k))
            anchors.horizontalCenter: barra.horizontalCenter; anchors.bottom: barra.top; anchors.bottomMargin: 8
            width: Math.min(sotto.implicitWidth + 28, tela.width - 24); height: Math.max(42, sotto.implicitHeight + 14); radius: 21; color: Ui.card; border.width: 1; border.color: Ui.line
            id: scelteA
            MouseArea { anchors.fill: parent; hoverEnabled: true }
            Row {
                id: sotto
                anchors.centerIn: parent; spacing: 6
                Text { visible: scelteA.k === "nascondi"; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, tela.width - 60, 560); wrapMode: Text.Wrap; text: Ui.t("Copri quello che non si deve leggere. Quando salvi sparisce davvero dal file, e la pagina diventa un'immagine."); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { visible: scelteA.k === "firma"; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Clicca dove vuoi firmare."); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Btn { visible: scelteA.k === "firma"; text: Ui.t("Cambia firma"); implicitHeight: 30; onClicked: { dFirma.poi = null; dFirma.prepara(); } }
                Repeater { model: scelteA.k === "nascondi" || scelteA.k === "firma" ? [] : ["#FFC928", "#FF7A1A", "#EC4C4C", "#DB3F78", "#7652F0", "#1F7CF0", "#19B36B", "#101828"]
                    Item { id: cb; required property string modelData; width: 28; height: 28; readonly property bool on: Qt.colorEqual(win.segnoK && win.attrezzo === "mano" ? win.segnoK.c : win.tinta, modelData)
                        Rectangle { anchors.centerIn: parent; width: 27; height: 27; radius: 14; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: cb.on }
                        Rectangle { anchors.centerIn: parent; width: 19; height: 19; radius: 10; color: cb.modelData; border.width: 1; border.color: Ui.line }
                        Tasto { radius: 14; ruolo: Accessible.RadioButton; acceso: cb.on; nome: Ui.t("Colore") + " " + cb.modelData; onPremuto: win.tingi(cb.modelData) }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.tingi(cb.modelData) } } }
                Repeater { model: win.attrezzo === "penna" || win.attrezzo === "freccia" ? [1.2, 2.5, 5] : []
                    Rectangle { id: th; required property real modelData; width: 28; height: 28; radius: 9; color: win.grosso === modelData ? Ui.alpha(Ui.accent, .18) : "transparent"; Rectangle { anchors.centerIn: parent; width: 5 + th.modelData * 2; height: width; radius: width / 2; color: win.grosso === th.modelData ? Ui.accent : Ui.muted } Tasto { nome: Ui.t("Spessore") + " " + th.modelData; acceso: win.grosso === th.modelData; ruolo: Accessible.RadioButton; onPremuto: win.grosso = th.modelData } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.grosso = th.modelData } } }
                Repeater { model: win.attrezzo === "testo" ? [10, 14, 20, 30] : []
                    Rectangle { id: co; required property int modelData; width: 32; height: 28; radius: 9; color: win.corpo === modelData ? Ui.alpha(Ui.accent, .18) : "transparent"; Text { anchors.centerIn: parent; text: String(co.modelData); color: win.corpo === co.modelData ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } Tasto { nome: Ui.t("Grandezza") + " " + co.modelData; acceso: win.corpo === co.modelData; ruolo: Accessible.RadioButton; onPremuto: win.corpo = co.modelData } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.corpo = co.modelData } } }
                IconBtn { visible: win.segnoK !== null && win.attrezzo === "mano"; implicitWidth: 30; implicitHeight: 30; icon: "trash"; ink: Ui.danger; Accessible.name: Ui.t("Togli"); onClicked: win.togliSegno() }
            }
        }
        Rectangle {
            id: zz
            visible: win.pronto && !win.pieno && !tavolo.visible
            anchors.right: parent.right; anchors.rightMargin: 18; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; width: zr.implicitWidth + 12; height: 50; radius: 25; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent; hoverEnabled: true }
            Row {
                id: zr
                anchors.centerIn: parent; spacing: 0
                Attrezzo { lato: 32; icona: "minus"; nome: Ui.t("Più piccolo"); onClicked: { win.adatta = ""; win.ingrandisci(win.zoom / 1.2); } }
                Rectangle { width: 54; height: 38; radius: 12; color: zp.containsMouse ? Ui.hover : "transparent"
                    Text { anchors.centerIn: parent; text: Math.round(win.zoom * 100) + "%"; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                    function apri() { const q = mapToItem(null, 0, 0), z = v => { win.adatta = ""; win.ingrandisci(v); }; menu.show(q.x - 90, q.y - 230, [[Ui.t("Larga quanto la finestra"), win.adatta === "largo" ? "check" : "", () => { win.adatta = "largo"; win.riadatta(); }], [Ui.t("Pagina intera"), win.adatta === "intera" ? "check" : "", () => { win.adatta = "intera"; win.riadatta(); }], null, ["50%", "", () => z(.5)], ["100%", "", () => z(1)], ["200%", "", () => z(2)], ["400%", "", () => z(4)]]); }
                    Tasto { nome: Ui.t("Ingrandimento") + " " + Math.round(win.zoom * 100) + "%"; onPremuto: parent.apri() }
                    MouseArea { id: zp; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.apri() } }
                Attrezzo { lato: 32; icona: "plus"; nome: Ui.t("Più grande"); onClicked: { win.adatta = ""; win.ingrandisci(win.zoom * 1.2); } }
            }
        }
        Rectangle { visible: win.pieno; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 16; width: pn.implicitWidth + 28; height: 32; radius: 16; color: "#1C2430"; opacity: pnT.running ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 250 } } Text { id: pn; anchors.centerIn: parent; text: Ui.t("%1 di %2", String(win.qui + 1), String(win.pagine.length)) + " · " + Ui.t("Esc per uscire"); color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } Timer { id: pnT; interval: 1800 } Connections { target: win; function onQuiChanged() { if (win.pieno) pnT.restart(); } function onPienoChanged() { pnT.restart(); } } }

        // ── niente di aperto ──
        Column {
            visible: !win.pronto; anchors.centerIn: parent; width: Math.min(460, parent.width - 48); spacing: 14
            Og { anchors.horizontalCenter: parent.horizontalCenter; width: win.height > 620 ? 168 : 110; height: width; nome: "leggio" }
            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: Leg.stato === "apro" ? Ui.t("Apro…") : Leg.stato === "rotto" ? Ui.t("«%1» non si apre", Leg.percorso.split("/").pop()) : Leg.stato === "password" ? Ui.t("È protetto da una password") : Ui.t("Metti un PDF sul leggio"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 25; font.weight: Font.Bold }
            Text { visible: text !== ""; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Leg.stato === "rotto" ? Leg.perche : Leg.stato === "vuoto" ? Ui.t("Leggi, evidenzia, compila, firma, sposta le pagine. Puoi anche trascinarlo qui.") : ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
            Btn { visible: Leg.stato !== "apro"; anchors.horizontalCenter: parent.horizontalCenter; implicitHeight: 42; main: true; text: Leg.stato === "password" ? Ui.t("Scrivi la password") : Ui.t("Apri un PDF"); onClicked: Leg.stato === "password" ? dPass.apri() : fApri.open() }
            Column {
                visible: Leg.stato === "vuoto" && rec.count > 0; width: parent.width; spacing: 4; topPadding: 6
                Repeater { id: rec; model: Object.keys(win.ricordi).sort((a, b) => win.ricordi[b].t - win.ricordi[a].t).slice(0, win.height > 700 ? 5 : 3)
                    Rectangle { id: rc; required property string modelData; width: parent.width; height: 44; radius: 13; color: rm.containsMouse ? Ui.hover : "transparent"
                        Og { x: 8; anchors.verticalCenter: parent.verticalCenter; width: 28; height: 28; nome: "f-pdf" }
                        Text { x: 46; width: parent.width - 150; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: rc.modelData.split("/").pop(); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
                        Text { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Pagina %1", String((win.ricordi[rc.modelData] || { p: 0 }).p + 1)); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                        Tasto { nome: rc.modelData.split("/").pop(); onPremuto: win.apri(rc.modelData) }
                        MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.apri(rc.modelData) } } }
            }
        }
    }
    Rectangle { visible: !win.pieno; anchors.fill: tela; anchors.margins: -8; radius: 26; color: Ui.alpha(Ui.side, 0); border.width: 8; border.color: Ui.side }          // gli angoli tondi anche sopra le pagine
    DropArea {
        anchors.fill: parent; keys: ["text/uri-list"]
        onDropped: d => { const u = d.urls.map(String); if (!u.length) return; d.accept(); if (win.pronto && win.puo && (tavolo.visible || u.length > 1 || !/\.pdf$/i.test(u[0]))) Leg.aggiungi(u, tavolo.visible && tavolo.elenco.length ? tavolo.elenco[tavolo.elenco.length - 1] + 1 : win.pagine.length); else win.apri(Sys.path(u[0])); }
        Rectangle { visible: parent.containsDrag; anchors.fill: parent; anchors.margins: 14; radius: 22; color: Ui.alpha(Ui.accent, .14); border.width: 3; border.color: Ui.accent }
    }

    function altro(x, y) {
        const v = [[Ui.t("Apri…"), "folder", () => fApri.open()], [Ui.t("Salva una copia…"), "save", () => scegliDove({}, Ui.t(" – copia"))], [Ui.t("Stampa…"), "print", () => stampa()], null];
        if (win.puo) v.push([Ui.t("Aggiungi PDF o foto…"), "plus", () => scegliDaAggiungere(pagine.length)]);
        v.push([Ui.t("Tutte le pagine"), "grid", () => sulTavolo()]);
        if (win.puo) v.push([Ui.t("Riduci il peso…"), "down", () => { fissa(); dPeso.apri(); }], [Leg.dati.cifrato ? Ui.t("Togli la password…") : Ui.t("Metti una password…"), "lock", () => { fissa(); dChiave.prepara(); }]);
        else if (Leg.dati.cifrato) v.push([Ui.t("Ho la password del proprietario"), "lock", () => { dPass.apri(); pwd.text = ""; }]);
        if (win.puo && trovati.length) v.push(null, [Ui.t("Evidenzia tutti i risultati"), "marker", () => Leg.segnaTrovati(trovati, "evidenzia", colori.evidenzia)], [Ui.t("Nascondi tutti i risultati"), "blur", () => { Leg.segnaTrovati(trovati, "nascondi", ""); di(Ui.t("Coperti: spariscono davvero quando salvi.")); }]);
        v.push(null, [Ui.t("Schermo intero"), "fit", () => piena(true)]); menu.show(x, y, v);
    }
    function scegliDove(come, coda) { fissa(); fDove.come = come; fDove.selectedFile = Sys.url(Leg.proponi(coda)); fDove.open(); }

    // ── schede ──
    component T: Text { width: parent ? parent.width : 0; horizontalAlignment: Text.AlignLeft; wrapMode: Text.Wrap; textFormat: Text.PlainText; color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
    component Giu: Row { anchors.right: parent ? parent.right : undefined; spacing: 8 }
    Riquadro {
        id: dPass
        titolo: win.pronto ? Ui.t("Password del proprietario") : Ui.t("Serve la password"); testo: Leg.percorso.split("/").pop(); primo: pwd.input
        function via() { const p = pwd.text; if (p === "") return; pwd.text = ""; Leg.apri(Leg.percorso, p); }
        Field { id: pwd; width: parent.width; hint: Ui.t("Password"); icon: "lock"; input.echoMode: TextInput.Password; onAccepted: dPass.via(); onEscaped: dPass.chiudi() }
        T { visible: text !== ""; text: Leg.perche; color: Ui.danger; font.weight: Font.Bold }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dPass.chiudi() } Btn { main: true; text: Ui.t("Apri"); onClicked: dPass.via() } }
    }
    Riquadro {
        id: dSalva
        property string copia: ""
        titolo: Ui.t("Come lo salvo?"); larga: 460; primo: sc1.tasto
        function prepara() { copia = Leg.proponi(Leg.coperte ? Ui.t(" – oscurato") : Ui.t(" – modificato")); apri(); }
        T { visible: Leg.coperte > 0; text: (Leg.coperte === 1 ? Ui.t("Una pagina ha qualcosa di coperto: diventa un'immagine.") : Ui.t("%1 pagine hanno qualcosa di coperto: diventano immagini.", String(Leg.coperte))) + " " + Ui.t("Il testo sotto sparisce davvero, ma in quelle pagine non si potrà più cercare né selezionare. Se tieni l'originale, lì c'è ancora tutto.") + (Leg.dati.cifrato ? " " + Ui.t("D'ora in poi si apre con la password che hai scritto tu.") : ""); color: Ui.ink; font.weight: Font.DemiBold }
        T { visible: win.pronto && Leg.dati.firmato === true; text: Ui.t("C'è già una firma digitale: cambiando il file non vale più."); color: Ui.danger; font.weight: Font.Bold }
        Scelta { id: sc1; forte: true; icona: "copy"; nome: Ui.t("Salva una copia"); spiega: dSalva.copia.split("/").pop(); onScelta: { dSalva.chiudi(); win.salvaIn(dSalva.copia, {}); } }
        Scelta { icona: "folder"; nome: Ui.t("Scegli dove…"); onScelta: { dSalva.chiudi(); win.scegliDove({}, Ui.t(" – modificato")); } }
        Scelta { enabled: dSalva.visible && Leg.sostituibile(); icona: "save"; nome: Ui.t("Sostituisci l'originale"); spiega: dSalva.visible && Leg.cambiatoFuori() ? Ui.t("Attenzione: intanto un altro programma lo ha cambiato, e quelle modifiche si perderebbero.") : Ui.t("«%1» com'era prima non torna più.", Leg.percorso.split("/").pop()); onScelta: { dSalva.chiudi(); win.salvaIn(Leg.percorso, {}); } }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dSalva.chiudi() } }
    }
    Riquadro {
        id: dPeso
        titolo: Ui.t("Riduci il peso"); testo: Ui.t("Rimpicciolisce le foto dentro il PDF e ne fa una copia. Testo e disegni restano nitidi."); larga: 460
        function fai(l) { chiudi(); win.pesato = true; win.salvaIn(Leg.proponi(Ui.t(" – leggero")), { leggero: l }); }
        Scelta { icona: "img"; nome: Ui.t("Un po'"); spiega: Ui.t("Le foto restano buone anche da stampare."); onScelta: dPeso.fai("poco") }
        Scelta { forte: true; icona: "down"; nome: Ui.t("Giusto per mandarlo"); spiega: Ui.t("Va bene per la posta e per leggere sullo schermo."); onScelta: dPeso.fai("medio") }
        Scelta { icona: "minus"; nome: Ui.t("Più che puoi"); spiega: Ui.t("Le foto si vedono un po' sgranate."); onScelta: dPeso.fai("tanto") }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dPeso.chiudi() } }
    }
    Riquadro {
        id: dChiave
        property bool togli: false
        titolo: togli ? Ui.t("Togliere la password?") : Ui.t("Metti una password"); testo: togli ? Ui.t("Ne faccio una copia che si apre senza chiedere niente. L'originale resta protetto.") : Ui.t("Ne faccio una copia che si apre solo con questa password. Se la dimentichi non la può recuperare nessuno."); primo: togli ? null : k1.input
        readonly property bool va: togli || (k1.text.length >= 6 && k1.text === k2.text)
        function prepara() { togli = Leg.dati.cifrato === true; k1.text = k2.text = ""; apri(); }
        function via() { if (!va) return; const p = togli ? "" : k1.text; k1.text = k2.text = ""; chiudi(); win.salvaIn(Leg.proponi(togli ? Ui.t(" – senza password") : Ui.t(" – protetto")), { password: p }); }
        Field { id: k1; visible: !dChiave.togli; width: parent.width; hint: Ui.t("Password, almeno 6 caratteri"); icon: "lock"; input.echoMode: TextInput.Password; onAccepted: k2.input.forceActiveFocus(); onEscaped: dChiave.chiudi() }
        Field { id: k2; visible: !dChiave.togli; width: parent.width; hint: Ui.t("Scrivila di nuovo"); icon: "lock"; input.echoMode: TextInput.Password; onAccepted: dChiave.via(); onEscaped: dChiave.chiudi() }
        T { visible: !dChiave.togli && k2.text !== "" && k1.text !== k2.text; text: Ui.t("Non sono uguali."); color: Ui.danger; font.weight: Font.Bold }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dChiave.chiudi() } Btn { main: true; enabled: dChiave.va; text: Ui.t("Salva una copia"); onClicked: dChiave.via() } }
    }
    function chiediDividi() { dDividi.apri(); }
    Riquadro {
        id: dDividi
        property int ogni: 1
        titolo: Ui.t("Dividi in più file"); testo: Ui.t("Finiscono in una cartella nuova accanto al PDF, che resta com'è.")
        Row { spacing: 8
            Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Un file ogni"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
            IconBtn { icon: "minus"; tip: Ui.t("Meno"); enabled: dDividi.ogni > 1; onClicked: dDividi.ogni -= 1 }
            Text { anchors.verticalCenter: parent.verticalCenter; width: 36; horizontalAlignment: Text.AlignHCenter; text: String(dDividi.ogni); color: Ui.ink; font.family: Ui.font; font.pixelSize: 17; font.weight: Font.Bold }
            IconBtn { icon: "plus"; tip: Ui.t("Più"); enabled: dDividi.ogni < win.pagine.length; onClicked: dDividi.ogni += 1 }
            Text { anchors.verticalCenter: parent.verticalCenter; text: dDividi.ogni === 1 ? Ui.t("pagina") : Ui.t("pagine"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold } }
        T { text: Ui.t("Vengono %1 file.", String(Math.ceil(win.pagine.length / dDividi.ogni))) }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dDividi.chiudi() } Btn { main: true; text: Ui.t("Dividi"); enabled: win.pagine.length > dDividi.ogni; onClicked: { dDividi.chiudi(); Leg.dividi(dDividi.ogni); } } }
    }
    Riquadro {
        id: dFirma
        property var poi: null
        property var tratti: []
        property var vecchie: []
        titolo: Ui.t("La tua firma"); larga: 520
        function prepara() { tratti = []; vecchie = Leg.firme(); ric.on = false; apri(); }
        function pronta(n) { if (n === "") { win.di(Ui.t("Non ci trovo una firma: prova con una foto più chiara.")); return; } if (ric.on) Leg.ricordaFirma(n); win.firmaPronta = n; const p = poi; poi = null; fatta = true; chiudi(); fatta = false; if (p) p(); else { win.attrezzo = "firma"; win.torna(); } }
        property bool fatta: false
        onChiuso: if (!fatta && win.attrezzo === "firma" && win.firmaPronta === "") win.attrezzo = "mano"
        function foto(f) { pronta(Leg.firmaDaFoto(f)); }
        Rectangle {
            id: campo
            width: parent.width; height: 170; radius: 16; color: "white"; border.width: 1; border.color: Ui.line
            Rectangle { x: 24; width: parent.width - 48; y: 128; height: 1.5; color: "#C5D2E4" }
            Text { visible: dFirma.tratti.length === 0; anchors.centerIn: parent; text: Ui.t("Disegna qui la firma"); color: "#7C8AA0"; font.family: Ui.font; font.pixelSize: 14 }
            Repeater { model: dFirma.tratti; Segno { required property var modelData; m: ({ k: "penna", c: "#12245E", s: 3.4, pts: modelData }) } }
            MouseArea { anchors.fill: parent; preventStealing: true; cursorShape: Qt.CrossCursor; property var ora: []
                function q(m) { return [Math.max(2, Math.min(width - 2, m.x)), Math.max(2, Math.min(height - 2, m.y))]; }
                onPressed: m => { ora = [q(m)]; dFirma.tratti = dFirma.tratti.concat([ora]); }
                onPositionChanged: m => { const p = q(m), l = ora[ora.length - 1]; if (Math.hypot(p[0] - l[0], p[1] - l[1]) < 2) return; ora = ora.concat([p]); dFirma.tratti = dFirma.tratti.slice(0, -1).concat([ora]); } }
            Accessible.role: Accessible.Canvas; Accessible.name: Ui.t("Disegna qui la firma")
        }
        Flow { width: parent.width; spacing: 8
            Btn { text: Ui.t("Usa una foto"); icon: "img"; onClicked: fFirma.open() }
            Btn { text: Ui.t("Ricomincia"); enabled: dFirma.tratti.length > 0; onClicked: dFirma.tratti = [] }
            Repeater { model: dFirma.vecchie
                Rectangle { id: fv; required property var modelData; width: 110; height: 36; radius: 12; color: "white"; border.width: fm.containsMouse ? 2 : 1; border.color: fm.containsMouse ? Ui.accent : Ui.line
                    Image { anchors.fill: parent; anchors.margins: 4; anchors.rightMargin: 24; source: fv.modelData.url; fillMode: Image.PreserveAspectFit; mipmap: true }
                    Tasto { nome: Ui.t("Usa questa firma"); onPremuto: dFirma.pronta(Leg.usaFirma(fv.modelData.nome)) }
                    MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { ric.on = false; dFirma.pronta(Leg.usaFirma(fv.modelData.nome)); } }
                    IconBtn { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; implicitWidth: 24; implicitHeight: 24; icon: "close"; ink: "#4B5668"; tip: Ui.t("Dimentica"); onClicked: { Leg.dimenticaFirma(fv.modelData.nome); dFirma.vecchie = Leg.firme(); } } } } }
        Row { spacing: 10; Toggle { id: ric; anchors.verticalCenter: parent.verticalCenter; onToggled: v => ric.on = v } Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Ricordala su questo computer"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } }
        Rectangle { width: parent.width; height: av.implicitHeight + 20; radius: 14; color: Ui.dark ? "#3A2A14" : "#FFF0DC"; T { id: av; x: 14; y: 10; width: parent.width - 28; text: Ui.t("È solo l'immagine della tua firma: non è una firma digitale con valore legale."); color: Ui.dark ? "#FFD9A3" : "#7A3E00"; font.weight: Font.Bold } }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dFirma.chiudi() } Btn { main: true; text: Ui.t("Usa questa"); enabled: dFirma.tratti.length > 0; onClicked: dFirma.pronta(Leg.firmaDisegnata(dFirma.tratti, campo.width, campo.height)) } }
    }
    Riquadro {
        id: dNota
        property int pag: 0
        property var vecchia: null
        property var a: null
        property bool solo: false
        titolo: Ui.t("Nota"); primo: notaT
        function via() { const t = notaT.text.trim(), v = vecchia; chiudi(); if (solo) return; if (v) { if (t === "") Leg.togliSegno(pag, v.id); else if (t !== v.t) Leg.cambiaSegno(pag, v.id, { t: t }); } else if (t !== "") Leg.aggiungiSegno(pag, { k: "nota", c: win.colori.nota, x: a[0], y: a[1], t: t }); }
        Rectangle { width: parent.width; height: 140; radius: 16; color: Ui.bg; border.width: notaT.activeFocus ? 2 : 1; border.color: notaT.activeFocus ? Ui.accent : Ui.line
            Flickable { id: nf; anchors.fill: parent; anchors.margins: 12; clip: true; contentHeight: notaT.implicitHeight; boundsBehavior: Flickable.StopAtBounds
                TextEdit { id: notaT; width: nf.width; height: Math.max(implicitHeight, nf.height); readOnly: dNota.solo; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; color: Ui.ink; selectionColor: Ui.accent; selectByMouse: true; font.family: Ui.font; font.pixelSize: 14; Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Nota")
                    onCursorRectangleChanged: { const r = cursorRectangle; if (r.y < nf.contentY) nf.contentY = r.y; else if (r.y + r.height > nf.contentY + nf.height) nf.contentY = r.y + r.height - nf.height; }
                    Keys.onPressed: e => { if (e.key === Qt.Key_Return && e.modifiers & Qt.ControlModifier) { e.accepted = true; dNota.via(); } } } } }
        Giu { Btn { visible: dNota.vecchia !== null && !dNota.solo; text: Ui.t("Togli"); onClicked: { notaT.text = ""; dNota.via(); } } Btn { text: Ui.t("Annulla"); onClicked: dNota.chiudi() } Btn { main: true; text: Ui.t("Fatto"); onClicked: dNota.via() } }
    }
    Riquadro {
        id: dEsci
        property var poi: null
        titolo: Ui.t("Ci sono modifiche non salvate"); larga: 460; primo: es1.tasto
        Scelta { id: es1; forte: true; icona: "save"; nome: Ui.t("Salva…"); onScelta: { dEsci.chiudi(); const p = dEsci.poi; win.salva(() => { win.finito = null; p(); }); } }
        Scelta { visible: Leg.tiene; icona: "clock"; nome: Ui.t("Finisco dopo"); spiega: Ui.t("Il file resta com'era; riaprendolo qui ritrovi le modifiche."); onScelta: { dEsci.chiudi(); dEsci.poi(); } }
        Scelta { icona: "trash"; nome: Ui.t("Butta le modifiche"); onScelta: { dEsci.chiudi(); Leg.scarta(); dEsci.poi(); } }
        Giu { Btn { text: Ui.t("Annulla"); onClicked: dEsci.chiudi() } }
    }
    Rectangle { anchors.horizontalCenter: tela.horizontalCenter; y: 78; z: 70; width: Math.min(avv.implicitWidth + 34, tela.width - 30); height: avv.implicitHeight + 18; radius: 18; color: "#1C2430"; opacity: avvT.running ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Text { id: avv; anchors.centerIn: parent; width: Math.min(implicitWidth, tela.width - 60); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold; Accessible.role: Accessible.AlertMessage; Accessible.name: text } Timer { id: avvT; interval: 3600 } }
    Menu { id: menu }
    Ask { id: ask }
}
