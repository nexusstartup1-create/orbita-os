import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Dialogs
import QtQuick.Window
import "ui"
import "mente"

// Mente: pagine fatte di blocchi, una dentro l'altra e collegate fra loro. Ogni pagina è un file .md in Documenti/Mente, si salva da sola.
Window {
    id: win
    width: 1240; height: 800
    minimumWidth: 640; minimumHeight: 420
    visible: true
    title: cur !== "" && pag ? titoloVisto + " · Mente" : "Mente"
    color: Ui.side

    property var pagine: []
    property string cur: ""
    property var pag: null
    property var aperte: ({})
    property bool sporca: false
    property int fuoco: -1
    property int sa: -1
    property int sb: -1
    property var vis: []
    property var num: []
    property int rev: 0
    property int tira: -1                  // blocco che si sta trascinando
    property int mira: -1                  // dove finirebbe
    property bool barraTocca: false
    property bool fermo: false             // la pagina si sta riempiendo: non è la persona che scrive
    property var storia: []
    property int passo: -1
    property bool vuota: true
    property var giro: []                  // le pagine viste prima, per tornare indietro
    property int astroDopo: -1
    property bool astroVa: false
    readonly property bool chiusa: pag !== null && pag.scrive === false
    readonly property string senza: Ui.t("Senza titolo")
    readonly property string titoloVisto: pag ? pag.titolo : ""
    readonly property var tinte: ({ blu: ["#0F33A6", "#2C7DF7"], notte: ["#0B1437", "#2A3F86"], celeste: ["#0A5E9E", "#2FA4E6"], verde: ["#07573A", "#17A067"], arancio: ["#B04400", "#F2861C"], rosso: ["#8E1F2B", "#E0524B"], viola: ["#3B2A9E", "#7A63F0"], grafite: ["#232C3B", "#5A6883"] })
    readonly property var tinta: tinte[pag ? pag.colore : "blu"] || tinte.blu
    property alias menu: menu
    readonly property var tipi: [
        ["testo", Ui.t("Testo"), "text", "", "testo paragrafo text"], ["h1", Ui.t("Titolo grande"), "pen", "#", "titolo h1 heading"], ["h2", Ui.t("Titolo medio"), "pen", "##", "titolo h2 heading"], ["h3", Ui.t("Titolo piccolo"), "pen", "###", "titolo h3 heading"],
        ["fare", Ui.t("Cose da fare"), "check", "[]", "attività compiti todo task"], ["punto", Ui.t("Elenco puntato"), "list", "-", "punti lista list bullet"], ["numero", Ui.t("Elenco numerato"), "sort", "1.", "numeri lista list number"], ["piega", Ui.t("Elenco a scomparsa"), "right", ">>", "piega chiudi toggle"],
        ["tabella", Ui.t("Tabella"), "grid", "", "table righe colonne"], ["bacheca", Ui.t("Bacheca"), "box", "", "board kanban schede"], ["img", Ui.t("Immagine"), "img", "", "foto image picture"], ["avviso", Ui.t("In evidenza"), "bell", "!!", "avviso nota callout"],
        ["cita", Ui.t("Citazione"), "note", ">", "frase quote"], ["codice", Ui.t("Codice"), "code", "```", "code programma"], ["riga", Ui.t("Linea"), "minus", "---", "separa divider"]]
    function nomeTipo(t) { const v = tipi.find(x => x[0] === t); return v ? v[1] : ""; }

    ListModel { id: bl }

    // ── blocchi: dal file al modello e ritorno ──
    function dentro(b) { return { tipo: String(b.t || "testo"), testo: String(b.x || ""), on: !!b.on, dati: String(b.dati || ""), liv: Math.max(0, Math.round(b.liv || 0)) }; }
    function uno(i) { const b = bl.get(i); return { t: b.tipo, x: b.testo, on: b.on, dati: b.dati, liv: b.liv }; }
    function blocchi() { const r = []; for (let i = 0; i < bl.count; i++) r.push(uno(i)); return r; }
    function uguali(a, b) { return a.t === b.t && a.x === b.x && !!a.on === !!b.on && (a.dati || "") === (b.dati || "") && (a.liv || 0) === (b.liv || 0); }
    // cambia solo quello che è diverso: il resto della pagina non si muove
    function sostituisci(nn) {
        const vv = blocchi(); let a = 0, z = 0;
        while (a < vv.length && a < nn.length && uguali(vv[a], nn[a])) a++;
        while (z < vv.length - a && z < nn.length - a && uguali(vv[vv.length - 1 - z], nn[nn.length - 1 - z])) z++;
        const via = vv.length - a - z, metti = nn.length - a - z, pari = Math.min(via, metti);
        for (let i = 0; i < pari; i++) { const d = dentro(nn[a + i]); for (const k in d) if (bl.get(a + i)[k] !== d[k]) bl.setProperty(a + i, k, d[k]); }
        if (via > pari) bl.remove(a + pari, via - pari);
        for (let i = pari; i < metti; i++) bl.insert(a + i, dentro(nn[a + i]));
        conta();
    }
    function conta() {
        const v = [], n = [], conti = []; let chiuso = 99;
        for (let i = 0; i < bl.count; i++) {
            const b = bl.get(i); if (b.liv <= chiuso) chiuso = 99;
            v.push(chiuso === 99); if (b.tipo === "piega" && !b.on && chiuso === 99) chiuso = b.liv;
            conti.length = b.liv + 1; if (b.tipo === "numero") conti[b.liv] = (conti[b.liv] || 0) + 1; else conti[b.liv] = 0;
            n.push(conti[b.liv]);
        }
        vis = v; num = n; vuota = bl.count === 0 || (bl.count === 1 && bl.get(0).tipo === "testo" && bl.get(0).testo === ""); rev++;
    }
    function fineGruppo(i) { let f = i; while (f + 1 < bl.count && bl.get(f + 1).liv > bl.get(i).liv) f++; return f; }
    function el(i) { return rep.itemAt(i); }
    function vai(i, p) { sa = sb = -1; const x = el(i); if (x) { x.prendi(p); mostraBlocco(x); } }
    function mostraBlocco(x) { Qt.callLater(() => { if (!x || !x.parent) return; const c = x.campo && x.scrivibile ? x.campo.cursorRectangle : null, y = x.mapToItem(corpo, 0, 0).y + (c ? c.y : 0), h = c ? c.height : Math.min(x.height, 200); if (y - 70 < fo.contentY) fo.contentY = Math.max(0, y - 70); else if (y + h + 60 > fo.contentY + fo.height) fo.contentY = Math.min(Math.max(0, fo.contentHeight - fo.height), y + h + 60 - fo.height); }); }
    function prendeFuoco(i) { if (!astroVa) astro.via(); fuoco = i; sa = sb = -1; if (scelta.per >= 0 && scelta.per !== i) scelta.via(); }
    function vicino(i, v) { let j = i + v; while (j >= 0 && j < bl.count && vis[j] === false) j += v; return j >= 0 && j < bl.count ? j : -1; }
    function accanto(i, v) { const j = vicino(i, v); if (j >= 0) vai(j, v > 0 ? 0 : -1); else if (v < 0) tit.forceActiveFocus(); else { prima(); bl.append(dentro({})); dopo(); vai(bl.count - 1, 0); } }

    // ── annulla e ripeti, per tutta la pagina ──
    function stato() { const x = el(fuoco); return { bb: JSON.stringify(blocchi()), f: fuoco, c: x && x.scrivibile ? x.campo.cursorPosition : 0 }; }
    function annota() { posa.stop(); const s = stato(); if (passo >= 0 && storia[passo].bb === s.bb) return; const h = storia.slice(Math.max(0, passo - 199), passo + 1); h.push(s); storia = h; passo = h.length - 1; }
    function prima() { annota(); }
    function dopo() { conta(); annota(); tocca(); }
    function tocca() { sporca = true; tardi.restart(); }
    function torna(v) { annota(); const k = passo + v; if (k < 0 || k >= storia.length) return; passo = k; const s = storia[k]; sostituisci(JSON.parse(s.bb)); tocca(); scelta.via(); if (s.f >= 0 && s.f < bl.count) vai(s.f, s.c); }
    function annulla() { torna(-1); }
    function ripeti() { torna(1); }
    function soloAnnulla(e) {
        const c = e.modifiers & Qt.ControlModifier;
        if (c && e.key === Qt.Key_Z) { e.accepted = true; if (e.modifiers & Qt.ShiftModifier) ripeti(); else annulla(); return true; }
        if (c && e.key === Qt.Key_Y) { e.accepted = true; ripeti(); return true; }
        return false;
    }
    Timer { id: posa; interval: 500; onTriggered: win.annota() }

    // ── scrivere ──
    function digitato(i, ed) {
        if (fermo || i < 0 || i >= bl.count) return;
        const b = bl.get(i), prec = b.testo, t = ed.text; if (prec === t) return;
        if (!posa.running) annota();
        bl.setProperty(i, "testo", t); if (vuota) conta(); posa.restart(); tocca();
        const p = ed.cursorPosition, c = t[p - 1];
        if (scelta.per === i) scelta.filtra(ed);
        if (t.length !== prec.length + 1 || p === 0 || b.tipo === "codice") return;
        const capo = t.slice(0, p);
        if (scelta.per < 0 && c === "/" && (p === 1 || /\s/.test(t[p - 2]))) { scelta.mostra("/", i, ed, p); return; }
        if (scelta.per < 0 && capo.endsWith("[[")) { scelta.mostra("[[", i, ed, p); return; }
        let n = "";
        if (b.tipo === "testo" || b.tipo === "punto") {
            if (c === " ") { const s = capo.slice(0, -1); n = s === "#" ? "h1" : s === "##" ? "h2" : s === "###" ? "h3" : /^[-*•+]$/.test(s) ? "punto" : /^\d+[.)]$/.test(s) ? "numero" : /^\[[ xX]?\]$/.test(s) ? "fare" : s === ">" ? "cita" : s === ">>" ? "piega" : s === "!!" ? "avviso" : ""; }
            else if (capo === "```") n = "codice"; else if (capo === "---") n = "riga";
        }
        if (n === "" || (b.tipo === "punto" && n !== "fare")) return;
        annota(); fermo = true; ed.remove(0, p); fermo = false; bl.setProperty(i, "testo", ed.text); if (/x\]/i.test(capo)) bl.setProperty(i, "on", true); trasforma(i, n);
    }
    function trasforma(i, n) {
        prima(); const b = uno(i), speciale = n === "riga" || n === "img" || n === "tabella" || n === "bacheca";
        const dati = n === "tabella" ? JSON.stringify([["", "", ""], ["", "", ""], ["", "", ""]]) : n === "bacheca" ? JSON.stringify([Ui.t("Da fare"), Ui.t("In corso"), Ui.t("Fatto")].map(x => ({ nome: x, schede: [] }))) : "";
        if (speciale) {
            let q = i; if (b.x !== "") { q = i + 1; bl.insert(q, dentro({ t: n, dati: dati, liv: b.liv })); } else { bl.setProperty(i, "dati", dati); bl.setProperty(i, "tipo", n); }
            if (q === bl.count - 1) bl.append(dentro({ liv: b.liv }));
            dopo(); if (n === "riga") vai(q + 1, 0); else if (n === "tabella") vai(q, 0); else forma.forceActiveFocus(); return;
        }
        const x = el(i), p = x && x.scrivibile ? x.campo.cursorPosition : 0;
        bl.setProperty(i, "dati", ""); bl.setProperty(i, "tipo", n); if (n === "piega") bl.setProperty(i, "on", true); else if (b.t === "piega") bl.setProperty(i, "on", false);
        dopo(); vai(i, p);
    }
    function spunta(i) { if (chiusa) return; prima(); bl.setProperty(i, "on", !bl.get(i).on); dopo(); }
    function datiNuovi(i, d) { if (bl.get(i).dati === d) return; if (!posa.running) annota(); bl.setProperty(i, "dati", d); posa.restart(); tocca(); }
    function didascalia(i, t) { if (bl.get(i).testo === t) return; if (!posa.running) annota(); bl.setProperty(i, "testo", t); posa.restart(); tocca(); }
    function aggiungiSotto(i) { if (chiusa) return; const b = bl.get(i); if (b.tipo === "testo" && b.testo === "") { vai(i, 0); } else { prima(); bl.insert(i + 1, dentro({ liv: b.tipo === "piega" && b.on ? b.liv + 1 : b.liv })); dopo(); vai(i + 1, 0); i++; } const e = el(i).campo; e.insert(e.cursorPosition, "/"); }
    function togli(a, z) { prima(); bl.remove(a, z - a + 1); if (!bl.count) bl.append(dentro({})); dopo(); const j = Math.min(a, bl.count - 1); vai(a > 0 ? a - 1 : j, -1); }
    function rientra(a, z, v) { prima(); for (let i = a; i <= z; i++) { const l = bl.get(i).liv, t = i > 0 ? bl.get(i - 1).liv + 1 : 0; bl.setProperty(i, "liv", Math.max(0, Math.min(8, v > 0 ? Math.min(l + 1, t) : l - 1))); } dopo(); }
    function sposta(a, z, d) {      // i blocchi da a a z prima del posto d
        if (d >= a && d <= z + 1) return; prima(); const n = z - a + 1, k = d > z ? d - n : d; bl.move(a, k, n);
        const l = bl.get(k).liv, t = k > 0 ? bl.get(k - 1).liv + 1 : 0, dopoL = k + n < bl.count ? bl.get(k + n).liv : 0, giusto = Math.min(l, t) < dopoL && dopoL <= t ? dopoL : Math.min(l, t);
        if (giusto !== l) for (let i = k; i < k + n; i++) bl.setProperty(i, "liv", Math.max(0, bl.get(i).liv + giusto - l));
        dopo(); if (sa >= 0) scegli(k, k + n - 1); else if (n === 1 && el(k).scrivibile) vai(k, -1);
    }
    function trascina(i, y) {
        tira = i; const a = sa >= 0 && i >= sa && i <= sb ? sa : i; let m = bl.count;
        for (let k = 0; k < bl.count; k++) { const x = el(k); if (!x.vivo) continue; if (y < x.y + x.height / 2) { m = k; break; } }
        mira = m; const q = mapY(y); spinta.v = q < 90 ? -9 : q > fo.height - 50 ? 9 : 0;
    }
    function mapY(y) { return colonna.mapToItem(fo, 0, y).y; }
    Timer { id: spinta; property int v: 0; interval: 16; repeat: true; running: win.tira >= 0 && v !== 0; onTriggered: fo.contentY = Math.max(0, Math.min(fo.contentHeight - fo.height, fo.contentY + v)) }
    function lascia() { const i = tira, d = mira; tira = -1; mira = -1; spinta.v = 0; if (chiusa) return; if (sa >= 0 && i >= sa && i <= sb) sposta(sa, fineGruppo(sb), d); else { sa = sb = -1; sposta(i, fineGruppo(i), d); } }

    function incolla(i, ed, p) {
        if (p === "" && ed) { const f = Men.immagine_appunti(); if (f !== "") mettiFoto(i, f); return; }
        p = p.replace(/\r\n?/g, "\n");
        if (ed && (bl.get(i).tipo === "codice" || p.indexOf("\n") < 0)) { ed.remove(ed.selectionStart, ed.selectionEnd); ed.insert(ed.cursorPosition, p); return; }
        const bb = Men.leggi(p); if (!bb.length) return; prima(); let q = i, coda = ""; const liv = bl.get(i).liv;
        if (ed) { ed.remove(ed.selectionStart, ed.selectionEnd); const c = ed.cursorPosition; coda = ed.text.slice(c); if (coda !== "") bl.setProperty(i, "testo", ed.text.slice(0, c)); }
        const vuoto = ed && bl.get(i).testo === "" && bl.get(i).tipo === "testo"; if (vuoto) bl.remove(i); else q++;
        bb.forEach((b, n) => { b.liv = (b.liv || 0) + liv; bl.insert(q + n, dentro(b)); }); if (coda !== "") bl.insert(q + bb.length, dentro({ x: coda, liv: liv }));
        dopo(); vai(q + bb.length - 1, -1);
    }
    function avvolgi(i, ed, s, z) {
        z = z || s; const a = ed.selectionStart, f = ed.selectionEnd, t = ed.text; prima();
        if (t.slice(a - s.length, a) === s && t.slice(f, f + z.length) === z && !(s === "*" && t.slice(a - 2, a) === "**" && t.slice(a - 3, a) !== "***")) { ed.remove(f, f + z.length); ed.remove(a - s.length, a); ed.select(a - s.length, f - s.length); }
        else if (f - a > s.length + z.length && t.slice(a, a + s.length) === s && t.slice(f - z.length, f) === z) { ed.remove(f - z.length, f); ed.remove(a, a + s.length); ed.select(a, f - s.length - z.length); }
        else { ed.insert(f, z); ed.insert(a, s); if (a === f) ed.cursorPosition = a + s.length; else ed.select(a + s.length, f + s.length); }
        dopo();
    }
    function tasto(i, ed, e) {
        const c = e.modifiers & Qt.ControlModifier, m = e.modifiers & Qt.ShiftModifier, b = bl.get(i), p = ed.cursorPosition, scelto = ed.selectedText !== "", invio = e.key === Qt.Key_Return || e.key === Qt.Key_Enter;
        if (!b) return;
        if (soloAnnulla(e)) return;
        if (scelta.per === i) {
            if (e.key === Qt.Key_Down || e.key === Qt.Key_Up) { e.accepted = true; scelta.muovi(e.key === Qt.Key_Down ? 1 : -1); return; }
            if (invio || e.key === Qt.Key_Tab) { e.accepted = true; scelta.prendi(ed); return; }
            if (e.key === Qt.Key_Escape) { e.accepted = true; scelta.via(); return; }
        }
        if (c && e.key === Qt.Key_A) { if (scelto && ed.selectionStart === 0 && ed.selectionEnd === ed.length || ed.length === 0) { e.accepted = true; scegli(0, bl.count - 1); } return; }
        if (c && e.key === Qt.Key_V || m && e.key === Qt.Key_Insert) { e.accepted = true; if (!chiusa) incolla(i, ed, Sys.paste()); return; }
        if (e.key === Qt.Key_Escape) { e.accepted = true; scegli(i, i); return; }
        if (m && (e.key === Qt.Key_Up && ed.positionToRectangle(0).y === ed.cursorRectangle.y || e.key === Qt.Key_Down && ed.positionToRectangle(ed.length).y === ed.cursorRectangle.y) && !c) { const j = vicino(i, e.key === Qt.Key_Up ? -1 : 1); if (j >= 0) { e.accepted = true; ancora = i; scegli(i, j); } return; }
        if (e.key === Qt.Key_Up && !m && !(e.modifiers & Qt.AltModifier) && ed.positionToRectangle(0).y === ed.cursorRectangle.y) { e.accepted = true; const j = vicino(i, -1); if (j < 0) tit.forceActiveFocus(); else if (el(j).scrivibile) { el(j).daX(ed.mapToItem(null, ed.cursorRectangle.x, 0).x, true); mostraBlocco(el(j)); } else vai(j, -1); return; }
        if (e.key === Qt.Key_Down && !m && !(e.modifiers & Qt.AltModifier) && ed.positionToRectangle(ed.length).y === ed.cursorRectangle.y) { const j = vicino(i, 1); if (j >= 0) { e.accepted = true; if (el(j).scrivibile) { el(j).daX(ed.mapToItem(null, ed.cursorRectangle.x, 0).x, false); mostraBlocco(el(j)); } else vai(j, 0); } return; }
        if (e.key === Qt.Key_Left && p === 0 && !m && !scelto) { const j = vicino(i, -1); if (j >= 0) { e.accepted = true; vai(j, -1); } return; }
        if (e.key === Qt.Key_Right && p === ed.length && !m && !scelto) { const j = vicino(i, 1); if (j >= 0) { e.accepted = true; vai(j, 0); } return; }
        if (chiusa) return;
        if (e.modifiers & Qt.AltModifier && (e.key === Qt.Key_Up || e.key === Qt.Key_Down)) { e.accepted = true; const f = fineGruppo(i); if (e.key === Qt.Key_Up && i > 0) sposta(i, f, i - 1); else if (e.key === Qt.Key_Down && f + 1 < bl.count) sposta(i, f, f + 2); return; }
        if (c && b.tipo !== "codice" && [Qt.Key_B, Qt.Key_I, Qt.Key_E].indexOf(e.key) >= 0) { e.accepted = true; avvolgi(i, ed, e.key === Qt.Key_B ? "**" : e.key === Qt.Key_I ? "*" : "`"); return; }
        if (c && e.key === Qt.Key_D) { e.accepted = true; doppio(i, fineGruppo(i)); return; }
        if (e.key === Qt.Key_Tab || e.key === Qt.Key_Backtab) { e.accepted = true; if (b.tipo === "codice") { if (e.key === Qt.Key_Tab) ed.insert(p, "    "); } else rientra(i, fineGruppo(i), e.key === Qt.Key_Tab ? 1 : -1); return; }
        if (invio) {
            if (b.tipo === "codice" && !c) { const riga = ed.text.slice(ed.text.lastIndexOf("\n", p - 1) + 1, p).match(/^\s*/)[0]; e.accepted = true; ed.remove(ed.selectionStart, ed.selectionEnd); ed.insert(ed.cursorPosition, "\n" + riga); return; }
            e.accepted = true;
            if (m) { ed.remove(ed.selectionStart, ed.selectionEnd); ed.insert(ed.cursorPosition, "\n"); return; }
            const lista = b.tipo === "punto" || b.tipo === "numero" || b.tipo === "fare";
            if (b.tipo !== "codice" && ed.text === "" && (lista || b.tipo !== "testo" || b.liv > 0)) { if (b.liv > 0) rientra(i, i, -1); else if (b.tipo !== "testo") trasforma(i, "testo"); return; }
            prima(); if (scelto) ed.remove(ed.selectionStart, ed.selectionEnd);
            const q = b.tipo === "codice" ? ed.length : ed.cursorPosition, resto = ed.text.slice(q), figlio = b.tipo === "piega" && b.on;
            if (q === 0 && resto !== "" && !figlio) { bl.insert(i, dentro({ t: lista ? b.tipo : "testo", liv: b.liv })); dopo(); vai(i + 1, 0); return; }
            const posto = b.tipo === "piega" && !b.on ? fineGruppo(i) + 1 : i + 1;
            if (resto !== "") bl.setProperty(i, "testo", ed.text.slice(0, q));
            bl.insert(posto, dentro({ t: lista ? b.tipo : b.tipo === "piega" && !b.on ? "piega" : "testo", x: resto, liv: figlio ? b.liv + 1 : b.liv })); dopo(); vai(posto, 0); return;
        }
        if (e.key === Qt.Key_Backspace && p === 0 && !scelto) {
            e.accepted = true;
            if (b.tipo !== "testo") { if (b.tipo !== "codice" || ed.text === "") trasforma(i, "testo"); return; }
            if (b.liv > 0) { rientra(i, fineGruppo(i), -1); vai(i, 0); return; }
            const j = vicino(i, -1); if (j < 0) { if (ed.text === "" && bl.count > 1) togli(i, i); tit.forceActiveFocus(); return; }
            const o = bl.get(j); prima();
            if (o.tipo === "riga") { bl.remove(j); dopo(); vai(i - 1, 0); }
            else if (!el(j).scrivibile || o.tipo === "codice") { if (ed.text === "") { bl.remove(i); dopo(); } vai(j, -1); }
            else { const k = o.testo.length; bl.setProperty(j, "testo", o.testo + ed.text); bl.remove(i); dopo(); vai(j, k); }
            return;
        }
        if (e.key === Qt.Key_Delete && p === ed.length && !scelto && b.tipo !== "codice") {
            const j = vicino(i, 1); if (j < 0) return; e.accepted = true; prima(); const k = ed.length;
            if (bl.get(j).tipo === "riga") bl.remove(j); else if (!el(j).scrivibile || bl.get(j).tipo === "codice") { scegli(j, j); return; } else { bl.setProperty(i, "testo", ed.text + bl.get(j).testo); bl.remove(j); }
            dopo(); vai(i, k);
        }
    }
    function doppio(a, z) { prima(); for (let k = 0; k <= z - a; k++) bl.insert(z + 1 + k, dentro(uno(a + k))); dopo(); vai(z + 1, -1); }

    // ── più blocchi insieme ──
    property int ancora: -1
    function scegli(a, z) { if (sa < 0 || a === z) ancora = a; const x = el(fuoco); if (x && x.scrivibile) x.campo.deselect(); sa = Math.min(a, z); sb = Math.max(a, z); while (sb + 1 < bl.count && vis[sb + 1] === false) sb++; scelta.via(); const s = sa, t = sb; forma.forceActiveFocus(); sa = s; sb = t; }
    function testoScelto() { const r = []; let m = 99; for (let i = sa; i <= sb; i++) m = Math.min(m, bl.get(i).liv); for (let i = sa; i <= sb; i++) { const b = uno(i); b.liv -= m; r.push(b); } return Men.markdown(r); }
    Item {
        id: forma
        Keys.onPressed: e => {
            const c = e.modifiers & Qt.ControlModifier, m = e.modifiers & Qt.ShiftModifier; if (win.soloAnnulla(e)) return; if (win.sa < 0) return; e.accepted = true; const a = win.sa, z = win.sb;
            if (e.key === Qt.Key_Up || e.key === Qt.Key_Down) {
                const v = e.key === Qt.Key_Up ? -1 : 1;
                if (e.modifiers & Qt.AltModifier) { if (!win.chiusa && (v < 0 ? a > 0 : z + 1 < bl.count)) win.sposta(a, z, v < 0 ? a - 1 : z + 2); return; }
                if (m) { const w = win.ancora === a ? z : a, j = win.vicino(w, v); if (j >= 0) { const k = win.ancora; win.scegli(k, j); win.ancora = k; win.mostraBlocco(win.el(j)); } }
                else { const j = win.vicino(v < 0 ? a : z, v); if (j >= 0) { win.scegli(j, j); win.mostraBlocco(win.el(j)); } }
            } else if (e.key === Qt.Key_Escape) { win.sa = win.sb = -1; }
            else if (c && e.key === Qt.Key_A) win.scegli(0, bl.count - 1);
            else if (c && (e.key === Qt.Key_C || e.key === Qt.Key_X)) { Sys.copy(win.testoScelto()); if (e.key === Qt.Key_X && !win.chiusa) win.togli(a, z); }
            else if (win.chiusa) return;
            else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) win.togli(a, z);
            else if (c && e.key === Qt.Key_V) win.incolla(z, null, Sys.paste());
            else if (c && e.key === Qt.Key_D) win.doppio(a, z);
            else if (e.key === Qt.Key_Tab || e.key === Qt.Key_Backtab) { win.rientra(a, z, e.key === Qt.Key_Tab ? 1 : -1); win.scegli(a, z); }
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { if (win.el(a).scrivibile) win.vai(a, -1); else win.accanto(a, 1); }
            else e.accepted = false;
        }
    }

    // ── menù ──
    function trasformaIn(i, x, y) { menu.show(x, y, tipi.filter(t => ["riga", "img", "tabella", "bacheca"].indexOf(t[0]) < 0).map(t => [t[1], t[2], () => trasforma(i, t[0])])); }
    function menuBlocco(i, x, y) {
        const a = sa >= 0 && i >= sa && i <= sb ? sa : i, z = a === i && sa < 0 ? fineGruppo(i) : sa >= 0 ? sb : i; scegli(a, z);
        const v = [[Ui.t("Copia"), "copy", () => Sys.copy(testoScelto())]];
        if (!chiusa) v.push([Ui.t("Duplica"), "plus", () => doppio(a, z)]);
        if (!chiusa && el(i).scrivibile) v.push([Ui.t("Trasforma in…"), "refresh", () => trasformaIn(i, x, y)]);
        if (!chiusa) v.push([Ui.t("Chiedi ad Astro"), "sparkle", () => apriAstro(z)], null, [Ui.t("Sposta su"), "up", () => { if (a > 0) sposta(a, z, vicino(a, -1)); }], [Ui.t("Sposta giù"), "down", () => { if (z + 1 < bl.count) sposta(a, z, fineGruppo(z + 1) + 1); }], null, [Ui.t("Elimina"), "trash", () => togli(a, z), true]);
        menu.show(x, y, v);
    }
    function menuTesto(i, ed, x, y) {
        const s = ed.selectedText !== "", v = [];
        if (s && !chiusa) v.push([Ui.t("Taglia"), "crop", () => ed.cut()]);
        if (s) v.push([Ui.t("Copia"), "copy", () => ed.copy()]);
        if (!chiusa) v.push([Ui.t("Incolla"), "note", () => incolla(i, ed, Sys.paste())]);
        v.push([Ui.t("Seleziona tutto"), "text", () => { ed.forceActiveFocus(); ed.selectAll(); }]);
        if (!chiusa) v.push(null, [Ui.t("Trasforma in…"), "refresh", () => trasformaIn(i, x, y)], [Ui.t("Chiedi ad Astro"), "sparkle", () => apriAstro(i)]);
        menu.show(x, y, v);
    }

    // ── pagine ──
    function salva() {
        tardi.stop(); rinomina(); if (!sporca || cur === "" || chiusa) return true;
        const r = Men.salva(cur, blocchi()); if (r === "" || r === "cambiata") { sporca = false; if (r !== "") avviso.mostra(Ui.t("La pagina era cambiata anche fuori da qui: l'altra copia è fra le versioni di prima.")); return true; }
        avviso.mostra(Ui.t(r)); return false;
    }
    function rinomina() {
        if (!pag || fermo) return; const t = tit.text.trim().replace(/\s+/g, " ") || senza; if (t === pag.titolo || (t === senza && pag.titolo.startsWith(senza))) return;
        if (sporca) { const r = Men.salva(cur, blocchi()); if (r === "" || r === "cambiata") sporca = false; }
        const n = Men.rinomina(cur, t); if (n !== "") { const q = Object.assign({}, pag); q.titolo = n; pag = q; const d = Men.apri(cur); if (d.path) { q.path = d.path; q.arrivi = d.arrivi; } if (tit.text !== n && !tit.activeFocus) { fermo = true; tit.text = n; fermo = false; } rinfresca(); }
    }
    Timer { id: tardi; interval: 700; onTriggered: win.salva() }
    Timer { id: tardiTitolo; interval: 1500; onTriggered: win.rinomina() }
    // l'elenco si ridisegna solo se è cambiato davvero, e mai mentre si trascina una pagina
    function prendiPagine() { if (lv.premuta) { lv.poi = true; return; } const n = Men.elenco(), f = v => JSON.stringify(v.map(p => [p.id, p.titolo, p.icona, p.colore, p.padre, p.preferita, p.path])); if (f(n) !== f(pagine)) pagine = n; }
    function rinfresca() { prendiPagine(); if (cur !== "" && !pagine.some(p => p.id === cur)) { cur = ""; pag = null; fermo = true; bl.clear(); fermo = false; conta(); const p = pagine.find(x => x.padre === ""); if (p) apri(p.id); } }
    function apri(i, senzaGiro) {
        if (i === cur && pag) return true;
        if (!salva()) return false;
        const d = Men.apri(i); if (!d.id) return false;
        if (cur !== "" && !senzaGiro) giro = giro.slice(-40).concat([cur]);
        riempi(d); let q = d.padre; const a = Object.assign({}, aperte); while (q) { a[q] = true; const p = pagine.find(x => x.id === q); q = p ? p.padre : ""; } aperte = a; ricorda(); return true;
    }
    function riempi(d) {
        fermo = true; scelta.via(); astro.via(); forma.forceActiveFocus(); fuoco = sa = sb = -1; cur = d.id; pag = d; bl.clear(); d.blocchi.forEach(b => bl.append(dentro(b))); tit.text = d.titolo.startsWith(senza) ? "" : d.titolo; conta(); fo.contentY = 0; storia = []; passo = -1; sporca = false; fermo = false; annota(); Sys.here(d.path);
    }
    function ricorda() { Sys.remember("mente", JSON.stringify({ cur: cur, aperte: aperte })); }
    function apriTitolo(t) { t = t.trim(); let i = Men.per_titolo(t); if (i === "") { i = Men.crea(t, cur, [], "f-scritto", pag ? pag.colore : "blu"); rinfresca(); } if (i !== "") apri(i); }
    function nuova(padre, bb, titolo, icona, colore) {
        salva(); const i = Men.crea(titolo || senza, padre || "", bb || [], icona || "", colore || ""); if (i === "") { avviso.mostra(Ui.t("Non riesco a salvare: il disco è pieno o il file è protetto.")); return ""; }
        if (padre) { const a = Object.assign({}, aperte); a[padre] = true; aperte = a; } rinfresca(); apri(i); if (!titolo) tit.forceActiveFocus(); else vai(0, 0); return i;
    }
    function nomePagina(p) { return p.titolo; }
    function butta(i) {
        const p = pagine.find(x => x.id === i); if (!p) return; const vicina = pagine.find(x => x.id === p.padre) || pagine.find(x => x.id !== i && x.padre !== i && x.padre === ""); if (i === cur) salva();
        const via = Men.butta(i); if (!via.length) return; const era = cur; prendiPagine();
        if (!pagine.some(x => x.id === cur)) { cur = ""; pag = null; sporca = false; if (vicina) apri(vicina.id, true); else { fermo = true; bl.clear(); fermo = false; } }
        avviso.mostra(Ui.t("«%1» è nel cestino", p.titolo), Ui.t("Annulla"), () => { Men.rimetti(via); prendiPagine(); apri(era === i || cur === "" ? i : cur); });
    }
    function menuPagina(p, x, y) {
        const v = [[Ui.t("Pagina nuova qui dentro"), "plus", () => nuova(p.id)], [p.preferita ? Ui.t("Togli dai preferiti") : Ui.t("Metti nei preferiti"), "stella", () => preferisci(p)], [Ui.t("Duplica"), "copy", () => { salva(); const i = Men.duplica(p.id); rinfresca(); if (i !== "") apri(i); }], [Ui.t("Copia il collegamento"), "note", () => Sys.copy("[[" + p.titolo + "]]")]];
        if (p.padre !== "") v.push([Ui.t("Porta fuori, in cima"), "up", () => { salva(); Men.sposta(p.id, "", -1); }]);
        v.push(null);
        if (p.id === cur) v.push([Ui.t("Versioni di prima"), "undo", () => vers.apri()]);
        v.push([Ui.t("Mostra nella cartella"), "folder", () => Sys.open(Sys.parent(p.path))]);
        if (p.id === cur) v.push([Ui.t("Astro può leggere le pagine"), Men.legge ? "check" : "eye", () => leggere()]);
        v.push(null, [Ui.t("Sposta nel cestino"), "trash", () => butta(p.id), true]); menu.show(x, y, v);
    }
    function leggere() { if (Men.legge) { Men.lascia_leggere(false); avviso.mostra(Ui.t("Astro non legge più le pagine")); } else ask.show(Ui.t("Astro può leggere le pagine?"), Ui.t("Quando gli chiedi qualcosa cerca anche fra le tue pagine. Se usi i cervelli online, i pezzi che c'entrano escono dal computer."), Ui.t("Sì, può leggerle"), null, () => { Men.lascia_leggere(true); avviso.mostra(Ui.t("Astro ora può leggere le pagine")); }); }
    function preferisci(p) { if (p.id === cur) salva(); Men.cambia(p.id, { preferita: p.preferita ? "" : "sì" }); if (p.id === cur) aggiorna({ preferita: !p.preferita }); prendiPagine(); }
    function aggiorna(o) { pag = Object.assign({}, pag, o); }
    function cambia(o) { salva(); Men.cambia(cur, o); aggiorna(o); prendiPagine(); }
    function sopraDi(p) { const r = []; let q = p ? p.padre : ""; while (q && r.length < 12) { const x = pagine.find(y => y.id === q); if (!x) break; r.unshift(x); q = x.padre; } return r; }
    readonly property var figlie: pagine.filter(p => cur !== "" && p.padre === cur)
    readonly property var albero: {
        const r = [], a = aperte, su = {}; pagine.forEach(p => (su[p.padre] = su[p.padre] || []).push(p));
        const giu = (id, l) => (su[id] || []).forEach((p, n) => { const f = !!su[p.id]; r.push({ p: p, liv: l, figlie: f, aperta: f && !!a[p.id], posto: n }); if (f && a[p.id]) giu(p.id, l + 1); }); giu("", 0); return r;
    }

    // la pagina trascinata nell'albero: dentro un'altra (zona 0), o prima e dopo di lei
    function posaPagina(x) {
        const t = lv.tiro; lv.tiro = null; if (!t || (x && x.id === t.id)) return; salva();
        if (!x) Men.sposta(t.id, "", -1);
        else if (t.zona === 0) { const a = Object.assign({}, aperte); a[x.id] = true; aperte = a; Men.sposta(t.id, x.id, -1); }
        else { const s = pagine.filter(y => y.padre === x.padre && y.id !== t.id).findIndex(y => y.id === x.id); Men.sposta(t.id, x.padre, s + (t.zona > 0 ? 1 : 0)); }
        prendiPagine(); if (cur === t.id) aggiorna({ padre: (pagine.find(y => y.id === t.id) || { padre: "" }).padre });
    }

    // ── immagini ──
    property int fotoPer: -1
    function scegliFoto(i) { if (chiusa) return; fotoPer = i; foto.open(); }
    function mettiFoto(i, dati) {
        if (dati === "") { avviso.mostra(Ui.t("Questa immagine non si apre")); return; } prima();
        const b = i >= 0 && i < bl.count ? bl.get(i) : null;
        if (b && b.tipo === "img" && Men.url(b.dati) === "") bl.setProperty(i, "dati", dati);
        else if (b && b.tipo === "testo" && b.testo === "") { bl.setProperty(i, "dati", dati); bl.setProperty(i, "tipo", "img"); if (i === bl.count - 1) bl.append(dentro({})); }
        else { const q = b ? i + 1 : bl.count; bl.insert(q, dentro({ t: "img", dati: dati, liv: b ? b.liv : 0 })); if (q === bl.count - 1) bl.append(dentro({})); }
        dopo();
    }
    FileDialog { id: foto; title: Ui.t("Scegli un'immagine"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.svg *.gif *.bmp)"]; onAccepted: win.mettiFoto(win.fotoPer, Men.immagine(String(selectedFile))) }

    // ── Astro ──
    function apriAstro(i) { sa = sb = -1; astroDopo = i; astro.apri(); }
    Connections {
        target: Men
        function onRisposto(chi, bb, male) {
            win.astroVa = false; if (male !== "") { avviso.mostra(Ui.t(male)); return; }
            if (chi !== win.cur) { avviso.mostra(Ui.t("Hai cambiato pagina: il testo di Astro non è stato messo.")); return; }
            win.prima(); let i = Math.min(win.astroDopo, bl.count - 1); const b = i >= 0 ? bl.get(i) : null; if (b && b.tipo === "testo" && b.testo === "") { bl.remove(i); i--; }
            bb.forEach((x, n) => bl.insert(i + 1 + n, win.dentro(x))); win.dopo(); astro.via(); win.vai(i + bb.length, -1); win.scegli(i + 1, i + bb.length);
        }
        function onCambiate() { win.prendiPagine(); if (win.cur === "" || win.astroVa) return; if (!win.pagine.some(p => p.id === win.cur)) { win.rinfresca(); return; } if (!win.sporca && !tit.activeFocus && Men.altrove(win.cur)) { const y = fo.contentY, d = Men.apri(win.cur); if (d.id) { win.riempi(d); fo.contentY = y; } } }
    }

    // ── a voce ──
    function voce(cosa, d) {
        if (cosa === "nota") { const t = d.trim(); nuova("", t === "" ? [] : [{ t: "testo", x: t.charAt(0).toUpperCase() + t.slice(1), on: false, dati: "", liv: 0 }], t === "" ? "" : t.split(/\s+/).slice(0, 6).join(" ").slice(0, 60)); return ""; }
        if (cosa === "scrivi") {
            if (cur === "") nuova(""); if (chiusa) return null; const x = el(fuoco);
            if (x && x.scrivibile) { const e = x.campo, p = e.cursorPosition, k = p > 0 ? e.text[p - 1] : "\n"; e.insert(p, (/\s/.test(k) ? "" : " ") + d); e.forceActiveFocus(); }
            else { prima(); const u = bl.count - 1, b = u >= 0 ? bl.get(u) : null; if (b && b.tipo === "testo" && b.testo === "") bl.setProperty(u, "testo", d); else bl.append(dentro({ x: d })); dopo(); vai(bl.count - 1, -1); } return "";
        }
        return null;
    }
    function mostraCervello() { salva(); cer.active = true; if (cer.item) cer.item.mostra(cur); }

    onClosing: e => { if (!salva()) e.accepted = false; }
    function modelli(n) {
        const f = x => "- [ ] " + x, o = Ui.data(new Date(), "d MMMM");
        return n === 0 ? [Ui.t("Diario") + ", " + o, "orologio", "notte", ["## " + Ui.t("Com'è andata"), "<br>", "## " + Ui.t("Tre cose belle"), "- <br>", "## " + Ui.t("Domani"), f("")]]
            : n === 1 ? [Ui.t("Progetto"), "razzo", "blu", ["> [!nota] " + Ui.t("A cosa serve, in una frase"), "## " + Ui.t("Cose da fare"), "```bacheca\n## " + Ui.t("Da fare") + "\n## " + Ui.t("In corso") + "\n## " + Ui.t("Fatto") + "\n```", "## " + Ui.t("Appunti"), "<br>"]]
            : n === 2 ? [Ui.t("Riunione") + ", " + o, "fumetto", "verde", ["| " + [Ui.t("Chi c'era"), Ui.t("Ruolo")].join(" | ") + " |\n| --- | --- |\n| | |\n| | |", "## " + Ui.t("Di cosa si è parlato"), "- <br>", "## " + Ui.t("Cose da fare"), f("")]]
            : [Ui.t("Lista della spesa"), "borsa", "arancio", [f(""), f(""), f("")]];
    }
    function usaModello(n) {
        const m = modelli(n), bb = Men.leggi(m[3].join("\n\n").replace(/- <br>/g, "- ")); if (cur === "") { nuova("", bb, m[0], m[1], m[2]); return; }
        prima(); sostituisci(bb); dopo(); if (tit.text.trim() === "") { fermo = true; tit.text = m[0]; fermo = false; rinomina(); } cambia({ icona: m[1], colore: m[2] }); const k = Math.max(0, blocchi().findIndex(b => b.t === "avviso" || b.x === "" && (b.t === "testo" || b.t === "fare" || b.t === "punto"))); vai(k, 0); if (el(k).tipo === "avviso") el(k).campo.selectAll();
    }
    Component.onCompleted: {
        Men.colori(String(Ui.accent), String(Ui.subtle), String(Ui.hover));
        if (Men.nuova_casa()) {
            const idee = Ui.t("Idee"), prog = Ui.t("Progetti"), casa = Ui.t("Comincia da qui");
            Men.prepara([[casa, "bandiera", "blu", "", [Ui.t("Mente tiene insieme quello che pensi: pagine, liste, tabelle e bacheche, collegate fra loro."), "## " + Ui.t("Prova subito"), "- [ ] " + Ui.t("Scrivi / in una riga vuota per scegliere un blocco"), "- [ ] " + Ui.t("Prendi un blocco dalla maniglia a sinistra e spostalo"), "- [ ] " + Ui.t("Scrivi [[ per collegare un'altra pagina, come questa:") + " [[" + idee + "]]", "- [ ] " + Ui.t("Apri il Cervello e guarda le pagine diventare stelle"), "> [!nota] " + Ui.t("Ogni pagina è un file di testo in Documenti/Mente: resta tuo, anche senza quest'app.")].join("\n\n")],
                [idee, "tavolozza", "arancio", "", [Ui.t("Una riga per ogni idea. Quelle buone diventano pagine."), "- " + Ui.t("Un viaggio per la primavera"), "- " + Ui.t("Cosa portare in un progetto nuovo:") + " [[" + prog + "]]"].join("\n\n")],
                [prog, "razzo", "verde", "", ["```bacheca\n## " + Ui.t("Da fare") + "\n- " + Ui.t("Scegliere da dove partire") + "\n## " + Ui.t("In corso") + "\n- " + Ui.t("Provare Mente") + "\n## " + Ui.t("Fatto") + "\n```", Ui.t("Torna a") + " [[" + casa + "]]"].join("\n\n")]]);
        }
        prendiPagine(); let r = {}; try { r = JSON.parse(Sys.recall("mente")) || {}; } catch (e) {} aperte = r.aperte || {};
        const a = Sys.arg, p = pagine.find(x => x.id === a || x.path === a) || pagine.find(x => x.id === r.cur) || pagine[0]; if (p) apri(p.id, true); conta();
        if (a === "cervello") Qt.callLater(mostraCervello);
    }
    Connections { target: Ui; function onAccentChanged() { Men.colori(String(Ui.accent), String(Ui.subtle), String(Ui.hover)); } function onDarkChanged() { Men.colori(String(Ui.accent), String(Ui.subtle), String(Ui.hover)); } }
    Connections { target: Sys; function onFinished(t) { if (t !== "") avviso.mostra(Ui.t(t)); } }
    Shortcut { sequence: "Ctrl+N"; onActivated: win.nuova("") }
    Shortcut { sequence: "Ctrl+S"; onActivated: win.salva() }
    Shortcut { sequences: ["Ctrl+K", "Ctrl+P", "Ctrl+F"]; onActivated: { q.input.forceActiveFocus(); q.input.selectAll(); } }
    Shortcut { sequence: "Ctrl+G"; onActivated: win.mostraCervello() }
    Shortcut { sequence: "Alt+Left"; onActivated: win.indietro() }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    function indietro() { while (giro.length) { const g = giro.slice(), i = g.pop(); giro = g; if (pagine.some(p => p.id === i)) { apri(i, true); return; } } }

    // ── colonna ──
    Item {
        id: lato
        width: Math.round(Math.min(286, win.width * 0.34)); height: parent.height
        Cielo { x: 10; y: 10; width: parent.width - 20; height: parent.height - 20; radius: 22; sdraiato: false; pianeta: false }
        Og { x: 22; y: 21; width: 42; height: 42; nome: "mente" }
        Text { x: 76; y: 27; text: "Mente"; color: "white"; font.family: Ui.display; font.pixelSize: 25; font.weight: Font.Bold }
        IconBtn { anchors.right: parent.right; anchors.rightMargin: 24; y: 26; radius: 18; color: "white"; icon: "plus"; tip: Ui.t("Pagina nuova"); ink: Ui.dark ? Ui.t1 : Ui.accent; onClicked: win.nuova("") }
        Field { id: q; x: 22; y: 78; width: parent.width - 44; icon: "search"; hint: Ui.t("Cerca nelle pagine"); onEscaped: { text = ""; forma.forceActiveFocus(); } onAccepted: { const r = Men.cerca(text); if (r.length) { win.apri(r[0].id); text = ""; } } }
        VoceLato { id: vc; x: 18; y: 124; width: parent.width - 36; oggetto: "mente"; testo: Ui.t("Cervello"); conto: String(win.pagine.length); onClicked: win.mostraCervello() }
        ListView {
            id: lv
            readonly property bool cerca: q.text.trim() !== ""
            readonly property var preferite: win.pagine.filter(p => p.preferita)
            property var tiro: null            // {id, nome, y, riga, zona}
            property bool premuta: false
            property bool poi: false
            onPremutaChanged: if (!premuta && poi) { poi = false; Qt.callLater(win.prendiPagine); }
            property var voci: cerca ? Men.cerca(q.text).map(p => ({ p: p, liv: 0, figlie: false, aperta: false, riga: p.riga, capo: "" }))
                : [].concat(preferite.map((p, i) => ({ p: p, liv: 0, figlie: false, aperta: false, stella: true, capo: i === 0 ? Ui.t("Preferiti") : "" })), win.albero.map((a, i) => Object.assign({ capo: i === 0 ? Ui.t("Pagine") : "" }, a)))
            onVociChanged: { const y = contentY; model = voci; forceLayout(); contentY = Math.max(originY, Math.min(y, originY + contentHeight + bottomMargin - height)); }
            x: 18; y: 172; width: parent.width - 36; height: parent.height - y - 20; clip: true; spacing: 2; bottomMargin: 10; interactive: !tiro; boundsBehavior: Flickable.StopAtBounds
            reuseItems: false
            C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Qt.rgba(1, 1, 1, 0.4) } }
            Text { visible: lv.cerca && lv.count === 0; x: 8; y: 10; width: parent.width - 16; wrapMode: Text.Wrap; text: Ui.t("Nessuna pagina con queste parole"); color: Qt.rgba(1, 1, 1, 0.85); font.family: Ui.font; font.pixelSize: 13 }
            delegate: Item {
                id: vo
                required property var modelData
                required property int index
                readonly property var p: modelData.p
                readonly property bool stella: modelData.stella === true
                readonly property bool on: p.id === win.cur && !stella
                readonly property bool sotto: lv.tiro !== null && lv.tiro.riga === index
                width: lv.width; height: (modelData.capo ? 30 : 0) + (modelData.riga ? 52 : 36)
                Text { visible: vo.modelData.capo !== ""; x: 8; y: 9; text: vo.modelData.capo || ""; color: Qt.rgba(1, 1, 1, 0.85); font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                Rectangle {
                    id: ri
                    y: vo.modelData.capo ? 30 : 0; width: parent.width; height: parent.height - y; radius: 12
                    color: vo.on ? "white" : vo.stella && vo.p.id === win.cur ? Qt.rgba(1, 1, 1, 0.22) : vo.sotto && lv.tiro.zona === 0 ? Qt.rgba(1, 1, 1, 0.36) : vm.containsMouse || piu.containsMouse ? Qt.rgba(1, 1, 1, 0.16) : "transparent"
                    MouseArea {
                        id: vm
                        property real da: 0
                        anchors.fill: parent; hoverEnabled: true; preventStealing: lv.tiro !== null; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor
                        onPressed: m => { da = m.y; if (m.button === Qt.LeftButton) lv.premuta = true; }
                        onPositionChanged: m => {
                            if (!(pressedButtons & Qt.LeftButton) || lv.cerca || vo.modelData.stella || (!lv.tiro && Math.abs(m.y - da) < 8)) return;
                            const c = mapToItem(lv.contentItem, 10, m.y), i = lv.indexAt(10, c.y), x = i >= 0 ? lv.itemAtIndex(i) : null, r = x && x.modelData.stella ? null : x, k = r ? (c.y - r.y) / r.height : 1;
                            lv.tiro = { id: vo.p.id, nome: vo.p.titolo, y: mapToItem(lato, 0, m.y).y, riga: r ? i : -1, zona: !r ? 1 : k < 0.28 ? -1 : k > 0.76 ? 1 : 0 };
                        }
                        onReleased: m => {
                            lv.premuta = false;
                            if (lv.tiro) { const x = lv.tiro.riga >= 0 ? lv.itemAtIndex(lv.tiro.riga) : null; win.posaPagina(x ? x.p : null);
                            } else if (m.button === Qt.RightButton) { const c = mapToItem(null, m.x, m.y); win.menuPagina(win.pagine.find(y => y.id === vo.p.id) || vo.p, c.x, c.y); }
                            else if (containsMouse) { win.apri(vo.p.id); }
                        }
                        onCanceled: { lv.tiro = null; lv.premuta = false; }
                    }
                    Item { x: 6 + vo.modelData.liv * 14; width: 18; height: 36; visible: vo.modelData.figlie === true
                        Ic { anchors.centerIn: parent; name: "right"; size: 13; color: vo.on ? Ui.accent : "white"; rotation: vo.modelData.aperta ? 90 : 0 }
                        MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: { const a = Object.assign({}, win.aperte); if (a[vo.p.id]) delete a[vo.p.id]; else a[vo.p.id] = true; win.aperte = a; win.ricorda(); } } }
                    Og { x: 26 + vo.modelData.liv * 14; y: 6; width: 24; height: 24; nome: vo.p.icona }
                    Text { id: nt; x: 57 + vo.modelData.liv * 14; y: vo.modelData.riga ? 8 : (36 - height) / 2; width: parent.width - x - (piu.visible ? 32 : 10); elide: Text.ElideRight; textFormat: Text.PlainText; text: vo.on && win.pag ? win.pag.titolo : vo.p.titolo; color: vo.on ? (Ui.dark ? Ui.t1 : Ui.accent) : "white"; font.family: Ui.font; font.pixelSize: 14; font.weight: vo.on ? Font.ExtraBold : Font.DemiBold }
                    Text { visible: !!vo.modelData.riga; x: 57; y: 29; width: parent.width - 67; elide: Text.ElideRight; textFormat: Text.PlainText; text: vo.modelData.riga || ""; color: vo.on ? "#5A6579" : Qt.rgba(1, 1, 1, 0.8); font.family: Ui.font; font.pixelSize: 12 }
                    Rectangle { visible: !lv.cerca && !vo.modelData.stella && (vm.containsMouse || piu.containsMouse) && !lv.tiro; anchors.right: parent.right; anchors.rightMargin: 5; y: 5; width: 26; height: 26; radius: 9; color: piu.containsMouse ? (vo.on ? Ui.hover : Qt.rgba(1, 1, 1, 0.24)) : "transparent"; Ic { anchors.centerIn: parent; name: "plus"; size: 14; color: vo.on ? Ui.accent : "white" }
                        MouseArea { id: piu; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.nuova(vo.p.id) } }
                    Rectangle { visible: vo.sotto && lv.tiro.zona !== 0; x: 10; y: lv.tiro && lv.tiro.zona < 0 ? -2 : parent.height - 1; width: parent.width - 20; height: 3; radius: 2; color: "#FFA53D" }
                }
            }
        }
        Rectangle { visible: lv.tiro !== null; z: 5; x: 40; y: lv.tiro ? lv.tiro.y - 16 : 0; width: tt.implicitWidth + 28; height: 32; radius: 11; color: "white"; Text { id: tt; anchors.centerIn: parent; text: lv.tiro ? lv.tiro.nome : ""; color: "#131A26"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } }
    }

    // ── il foglio ──
    Rectangle { visible: foglio.visible; anchors.fill: foglio; anchors.topMargin: 6; anchors.bottomMargin: -4; anchors.leftMargin: 5; anchors.rightMargin: 5; radius: 26; color: Ui.alpha("#12245A", Ui.dark ? 0.35 : 0.07) }
    Rectangle {
        id: foglio
        visible: win.pag !== null; anchors.left: lato.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 10; anchors.leftMargin: 0
        radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line
        Flickable {
            id: fo
            anchors.fill: parent; anchors.margins: 1; clip: true; contentHeight: corpo.height; boundsBehavior: Flickable.StopAtBounds; interactive: win.tira < 0
            C.ScrollBar.vertical: C.ScrollBar { z: 9; visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.muted, 0.4) } }
            Item {
                id: corpo
                width: fo.width; height: Math.max(fo.height, colonna.y + colonna.height + coda.height + 120)
                Cielo { id: testata; width: parent.width; height: 172; radius: 21; sdraiato: true; c1: win.tinta[0]; c2: win.tinta[1] }
                Rectangle { y: 148; width: parent.width; height: 26; color: Ui.card }
                // sotto l'ultimo blocco: un clic e si scrive
                MouseArea { y: colonna.y + colonna.height; width: parent.width; height: parent.height - y; onClicked: { const u = bl.count - 1; if (win.chiusa) return; if (u >= 0 && bl.get(u).tipo === "testo" && bl.get(u).testo === "") win.vai(u, 0); else { win.prima(); bl.append(win.dentro({})); win.dopo(); win.vai(bl.count - 1, 0); } } }
                Rectangle { x: colonna.x - 7; y: 95; width: 102; height: 102; radius: 30; color: Ui.card
                    Rectangle { visible: im.containsMouse; anchors.fill: parent; anchors.margins: 6; radius: 25; color: Ui.hover }
                    Og { anchors.centerIn: parent; width: 84; height: 84; nome: win.pag ? win.pag.icona : ""; su: im.containsMouse }
                    MouseArea { id: im; anchors.fill: parent; hoverEnabled: true; enabled: !win.chiusa; cursorShape: Qt.PointingHandCursor; onClicked: vestito.visible = true } }
                TextEdit {
                    id: tit
                    x: colonna.x; y: 208; width: colonna.width; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; selectByMouse: true; readOnly: win.chiusa
                    color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.display; font.pixelSize: 40; font.weight: Font.Bold
                    onTextChanged: { if (win.fermo) return; if (text.indexOf("\n") >= 0) text = text.replace(/\s*\n\s*/g, " "); tardiTitolo.restart(); }
                    onActiveFocusChanged: { if (activeFocus) win.prendeFuoco(-1); else { tardiTitolo.stop(); win.rinomina(); } }
                    Keys.onPressed: e => {
                        if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { e.accepted = true; const p = cursorPosition, r = text.slice(p); if (win.vuota && r === "") { win.vai(0, 0); return; } win.prima(); if (r !== "") text = text.slice(0, p); bl.insert(0, win.dentro({ x: r })); win.dopo(); win.vai(0, 0); }
                        else if (e.key === Qt.Key_Down && positionToRectangle(length).y === cursorRectangle.y || e.key === Qt.Key_Tab) { e.accepted = true; win.accanto(-1, 1); }
                    }
                    Text { visible: tit.text === "" && tit.preeditText === ""; text: win.senza; font: tit.font; color: Ui.dark ? "#4B586E" : "#C3CCD9" }
                    MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton; cursorShape: Qt.IBeamCursor }
                }
                Column {
                    id: colonna
                    readonly property real larga: Math.min(760, corpo.width - 124)
                    x: Math.max(66, (corpo.width - larga) / 2); y: tit.y + tit.height + 16; width: larga
                    Repeater { id: rep; model: bl; delegate: Blocco { casa: win } }
                }
                Rectangle { visible: win.tira >= 0 && win.mira >= 0; x: colonna.x - 8; width: colonna.width + 16; height: 4; radius: 2; color: Ui.accent; y: { if (win.mira < 0) return 0; let k = win.mira, e; if (k < bl.count) { e = win.el(k); return colonna.y + (e ? e.y : 0) - 1; } return colonna.y + colonna.height; } }
                // selezionare trascinando da un blocco all'altro
                Item { anchors.fill: parent; z: 3
                PointHandler {
                    id: ph
                    property int da: -1
                    function quale(y) { const p = y - colonna.y; for (let k = 0; k < bl.count; k++) { const x = win.el(k); if (x && x.vivo && p >= x.y && p < x.y + x.height) return k; } return -1; }
                    acceptedButtons: Qt.LeftButton
                    onActiveChanged: { if (active) { const p = point.pressPosition, k = quale(p.y); da = p.x > colonna.x - 4 && k >= 0 && win.el(k).scrivibile ? k : -1; if (win.sa >= 0 && da < 0) win.sa = win.sb = -1; } else da = -1; }
                    onPointChanged: { if (!active || da < 0 || win.tira >= 0) return; const k = quale(point.position.y); if (k >= 0 && (k !== da || win.sa >= 0) && win.el(da) && Math.abs(point.position.y - point.pressPosition.y) > 6) { const e = win.el(da).campo; e.deselect(); win.sa = -1; win.fuoco = da; win.scegli(da, k); } }
                }
                }
                // ── in fondo: modelli, pagine dentro, chi porta qui ──
                Column {
                    id: coda
                    x: colonna.x; y: colonna.y + colonna.height + 26; width: colonna.width; spacing: 22
                    Column { visible: win.vuota && !win.chiusa; width: parent.width; spacing: 10
                        Titoletto { text: Ui.t("Oppure parti da un modello") }
                        Flow { width: parent.width; spacing: 10
                            Repeater { model: [[Ui.t("Diario"), "orologio"], [Ui.t("Progetto"), "razzo"], [Ui.t("Riunione"), "fumetto"], [Ui.t("Lista della spesa"), "borsa"]]
                                Rectangle { id: mo; required property var modelData; required property int index; width: Math.max(150, mt.implicitWidth + 76); height: 60; radius: 16; color: mm.containsMouse ? Ui.hover : Ui.side
                                    Og { x: 12; width: 40; height: 40; anchors.verticalCenter: parent.verticalCenter; nome: mo.modelData[1]; su: mm.containsMouse } Text { id: mt; x: 60; anchors.verticalCenter: parent.verticalCenter; text: mo.modelData[0]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.usaModello(mo.index) } } } } }
                    Pillole { titolo: Ui.t("Pagine qui dentro"); voci: win.figlie }
                    Pillole { titolo: Ui.t("Portano qui"); voci: win.pag ? win.pag.arrivi : [] }
                }
            }
        }
        // ── striscia in alto: percorso e pulsanti ──
        Rectangle {
            id: striscia
            readonly property bool piena: fo.contentY > 100
            readonly property color ink: piena ? Ui.ink : "white"
            x: 1; y: 1; width: parent.width - 2; height: 54; color: "transparent"
            Item { visible: striscia.piena; anchors.fill: parent; clip: true; Rectangle { width: parent.width; height: 90; radius: 21; color: Ui.card } }
            Rectangle { visible: striscia.piena; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Ui.line }
            Row {
                x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                IconBtn { visible: win.giro.length > 0; icon: "left"; tip: Ui.t("Indietro"); ink: striscia.ink; over: striscia.piena ? Ui.hover : Qt.rgba(1, 1, 1, 0.18); onClicked: win.indietro() }
                Repeater { model: win.sopraDi(win.pag).slice(-2)
                    Row { id: br; required property var modelData; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                        Text { leftPadding: 6; text: br.modelData.titolo; width: Math.min(implicitWidth, 150); elide: Text.ElideRight; textFormat: Text.PlainText; color: striscia.ink; opacity: bm.containsMouse ? 1 : 0.85; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; font.underline: bm.containsMouse; MouseArea { id: bm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.apri(br.modelData.id) } }
                        Ic { anchors.verticalCenter: parent.verticalCenter; name: "right"; size: 11; color: striscia.ink } } }
                Text { visible: striscia.piena || (win.pag && win.pag.padre !== ""); anchors.verticalCenter: parent.verticalCenter; leftPadding: 6; width: Math.min(implicitWidth, 240); elide: Text.ElideRight; textFormat: Text.PlainText; text: win.titoloVisto; color: striscia.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                Text { anchors.verticalCenter: parent.verticalCenter; rightPadding: 8; text: win.chiusa ? Ui.t("solo lettura") : win.sporca ? Ui.t("salvo…") : ""; color: striscia.ink; opacity: 0.85; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
                IconBtn { icon: "sparkle"; tip: Ui.t("Chiedi ad Astro"); visible: !win.chiusa; ink: striscia.ink; over: striscia.piena ? Ui.hover : Qt.rgba(1, 1, 1, 0.18); onClicked: win.apriAstro(win.fuoco >= 0 ? win.fuoco : bl.count - 1) }
                IconBtn { icon: "stella"; tip: win.pag && win.pag.preferita ? Ui.t("Togli dai preferiti") : Ui.t("Metti nei preferiti"); ink: win.pag && win.pag.preferita ? "#FFA53D" : striscia.ink; over: striscia.piena ? Ui.hover : Qt.rgba(1, 1, 1, 0.18); onClicked: win.preferisci(win.pag) }
                IconBtn { id: altro; icon: "gear"; tip: Ui.t("Altro"); ink: striscia.ink; over: striscia.piena ? Ui.hover : Qt.rgba(1, 1, 1, 0.18); onClicked: { const p = mapToItem(null, width - 230, height + 4); win.menuPagina(win.pag, p.x, p.y); } }
            }
        }
        DropArea { anchors.fill: parent; enabled: !win.chiusa; onDropped: e => { let n = 0; for (const u of e.urls) if (/\.(png|jpe?g|webp|svg|gif|bmp|avif)$/i.test(String(u))) { const p = mapToItem(corpo, 0, e.y).y; let k = ph.quale(p); win.mettiFoto(k >= 0 ? k : bl.count - 1, Men.immagine(String(u))); n++; } if (!n && e.urls.length) avviso.mostra(Ui.t("Qui puoi trascinare immagini")); e.accept(); } }

        // barretta sulla selezione
        Rectangle {
            id: barra
            readonly property var x0: win.fuoco >= 0 && win.rev >= 0 ? win.el(win.fuoco) : null
            readonly property var ed: x0 && x0.scrivibile && x0.tipo !== "codice" ? x0.campo : null
            readonly property bool serve: ed !== null && ed.activeFocus && ed.selectedText !== "" && !win.chiusa && !ph.active
            function posto() { if (!serve) return; const r = ed.positionToRectangle(ed.selectionStart), p = ed.mapToItem(foglio, r.x, r.y); x = Math.max(8, Math.min(foglio.width - width - 8, p.x - 40)); y = p.y > 104 ? p.y - height - 8 : p.y + r.height + 8; }
            onServeChanged: posto()
            Connections { target: barra.ed; function onSelectedTextChanged() { barra.posto(); } }
            Connections { target: fo; function onContentYChanged() { barra.posto(); } }
            visible: serve; z: 6; width: bb.width + 12; height: 44; radius: 14; color: Ui.dark ? "#2A3446" : "#101A33"
            HoverHandler { onHoveredChanged: win.barraTocca = hovered }
            Row { id: bb; anchors.centerIn: parent; spacing: 2
                Repeater { model: [["B", "**"], ["I", "*"], ["S", "~~"]]
                    Rectangle { id: fb; required property var modelData; width: 34; height: 34; radius: 10; color: fm.containsMouse ? "#2B3D66" : "transparent"; Text { anchors.centerIn: parent; text: fb.modelData[0]; color: "white"; font.family: Ui.font; font.pixelSize: 16; font.weight: fb.modelData[0] === "B" ? Font.ExtraBold : Font.DemiBold; font.italic: fb.modelData[0] === "I"; font.strikeout: fb.modelData[0] === "S" } MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.avvolgi(win.fuoco, barra.ed, fb.modelData[1]) } } }
                IconBtn { implicitWidth: 34; implicitHeight: 34; icon: "code"; ink: "white"; over: "#2B3D66"; onClicked: win.avvolgi(win.fuoco, barra.ed, "`") }
                Rectangle { width: tl.implicitWidth + 20; height: 34; radius: 10; color: tm.containsMouse ? "#2B3D66" : "transparent"; Text { id: tl; anchors.centerIn: parent; text: Ui.t("Collega"); color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.avvolgi(win.fuoco, barra.ed, "[[", "]]") } } }
        }
        // ── «/» e «[[» ──
        Rectangle {
            id: scelta
            property int per: -1
            property string modo: ""
            property int da: 0
            property int qui: 0
            property var voci: []
            function mostra(m, i, ed, p) { modo = m; per = i; da = p; qui = 0; filtra(ed); posto(ed); Qt.callLater(() => { if (per === i) posto(ed); }); }
            function posto(ed) { const p = da, r = ed.positionToRectangle(p), q = ed.mapToItem(foglio, r.x, r.y); x = Math.max(8, Math.min(foglio.width - width - 8, q.x - 14)); y = q.y + r.height + 8 + height > foglio.height ? Math.max(8, q.y - height - 8) : q.y + r.height + 8; }
            function via() { per = -1; voci = []; }
            function filtra(ed) {
                const p = ed.cursorPosition, w = ed.text.slice(da, p); if (p < da || ed.text.slice(da - modo.length, da) !== modo || w.indexOf("\n") >= 0 || w.length > 40 || w.indexOf("]") >= 0) { via(); return; }
                const n = w.toLowerCase().trim();
                if (modo === "/") {
                    const altre = win.tipi.map(t => ({ tipo: t[0], nome: t[1], ic: t[2], segno: t[3], altro: t[4] })); altre.splice(1, 0, { tipo: "astro", nome: Ui.t("Chiedi ad Astro"), ic: "sparkle", segno: "", altro: "ai scrivi write intelligenza" }); altre.push({ tipo: "pagina", nome: Ui.t("Pagina nuova qui dentro"), ic: "doc", segno: "", altro: "pagina page" }, { tipo: "data", nome: Ui.t("Data di oggi"), ic: "clock", segno: "", altro: "giorno date today" });
                    voci = altre.filter(v => n === "" || v.nome.toLowerCase().indexOf(n) >= 0 || v.altro.split(" ").some(a => a.startsWith(n)));
                } else {
                    voci = win.pagine.filter(x => x.id !== win.cur && x.titolo.toLowerCase().indexOf(n) >= 0).slice(0, 12).map(x => ({ tipo: "lega", nome: x.titolo, og: x.icona, segno: "" }));
                    if (n !== "" && !win.pagine.some(x => x.titolo.toLowerCase() === n)) voci = voci.concat([{ tipo: "lega", nome: w.trim(), og: "f-scritto", segno: Ui.t("nuova") }]);
                }
                if (!voci.length || (modo === "/" && w.startsWith(" "))) { via(); return; } qui = Math.min(qui, voci.length - 1);
            }
            function muovi(v) { qui = (qui + v + voci.length) % voci.length; sl.positionViewAtIndex(qui, ListView.Contain); }
            function prendi(ed) {
                const v = voci[qui], i = per, m = modo, p = ed.cursorPosition; if (!v) return; win.prima(); via();
                if (m === "[[") { const dopo2 = ed.text.slice(p, p + 2) === "]]" ? 2 : 0; ed.remove(da, p + dopo2); ed.insert(da, v.nome + "]]"); ed.cursorPosition = da + v.nome.length + 2; win.dopo(); return; }
                ed.remove(da - 1, p);
                if (v.tipo === "data") { ed.insert(da - 1, Ui.data(new Date(), "d MMMM") + " " + new Date().getFullYear()); win.dopo(); }
                else if (v.tipo === "astro") { win.dopo(); win.apriAstro(i); }
                else if (v.tipo === "pagina") { const id = Men.crea(win.senza, win.cur, [], "f-scritto", win.pag.colore); win.prendiPagine(); const n = win.pagine.find(x => x.id === id); if (n) { ed.insert(da - 1, "[[" + n.titolo + "]]"); win.dopo(); win.apri(id); tit.forceActiveFocus(); } }
                else win.trasforma(i, v.tipo);
            }
            visible: per >= 0; z: 7; width: 290; height: Math.min(sl.contentHeight + 14, 340); radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line
            Rectangle { z: -1; x: 4; y: 8; width: parent.width - 8; height: parent.height; radius: 18; color: Ui.alpha("#12245A", Ui.dark ? 0.45 : 0.13) }
            Rectangle { anchors.fill: parent; radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line }
            ListView {
                id: sl
                anchors.fill: parent; anchors.margins: 7; clip: true; model: scelta.voci; boundsBehavior: Flickable.StopAtBounds
                delegate: Rectangle {
                    id: sv
                    required property var modelData
                    required property int index
                    width: sl.width; height: 42; radius: 12; color: scelta.qui === index ? Ui.hover : "transparent"
                    Rectangle { visible: !sv.modelData.og; x: 7; width: 30; height: 30; radius: 9; anchors.verticalCenter: parent.verticalCenter; color: sv.modelData.tipo === "astro" ? "#F08A1D" : Ui.accent; readonly property int titolo: ["h1", "h2", "h3"].indexOf(sv.modelData.tipo) + 1
                        Ic { visible: !parent.titolo; anchors.centerIn: parent; name: sv.modelData.ic || ""; size: 16; color: "white" }
                        Text { visible: parent.titolo > 0; anchors.centerIn: parent; text: "T" + parent.titolo; color: "white"; font.family: Ui.display; font.pixelSize: 14; font.weight: Font.Bold } }
                    Og { visible: !!sv.modelData.og; x: 8; width: 28; height: 28; anchors.verticalCenter: parent.verticalCenter; nome: sv.modelData.og || "" }
                    Text { x: 48; width: parent.width - x - sg.width - 20; elide: Text.ElideRight; textFormat: Text.PlainText; anchors.verticalCenter: parent.verticalCenter; text: sv.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Text { id: sg; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: sv.modelData.segno; color: Ui.subtle; font.family: Ui.mono; font.pixelSize: 12 }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onPositionChanged: scelta.qui = sv.index; onClicked: { scelta.qui = sv.index; const x = win.el(scelta.per); if (x) scelta.prendi(x.campo); } }
                }
            }
        }
        // ── Astro ──
        Rectangle {
            id: astro
            function apri() { visible = true; qa.text = ""; qa.input.forceActiveFocus(); }
            function via() { visible = false; }
            function chiedi(t) { t = t.trim(); if (t === "" || win.astroVa) return; win.astroVa = true; Men.chiedi(win.cur, t, win.titoloVisto, Men.markdown(win.blocchi())); }
            visible: false; z: 5; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 18; width: Math.min(680, parent.width - 40); height: ac.height + 28; radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line
            Rectangle { z: -1; x: 4; y: 8; width: parent.width - 8; height: parent.height; radius: 22; color: Ui.alpha("#12245A", Ui.dark ? 0.45 : 0.13) }
            Rectangle { anchors.fill: parent; radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line }
            MouseArea { anchors.fill: parent }
            Column { id: ac; x: 16; y: 14; width: parent.width - 32; spacing: 10
                Item { width: parent.width; height: 40
                    Og { width: 38; height: 38; nome: "satellite" }
                    Field { id: qa; visible: !win.astroVa; x: 48; width: parent.width - 48 - 88; height: 40; hint: Ui.t("Cosa scrivo?"); onAccepted: astro.chiedi(text); onEscaped: astro.via() }
                    Text { visible: win.astroVa; x: 52; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Astro scrive…"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.Bold; SequentialAnimation on opacity { running: win.astroVa; loops: Animation.Infinite; NumberAnimation { to: 0.45; duration: 700 } NumberAnimation { to: 1; duration: 700 } } }
                    IconBtn { visible: !win.astroVa; anchors.right: parent.right; anchors.rightMargin: 42; anchors.verticalCenter: parent.verticalCenter; radius: 18; color: Ui.accent; ink: "white"; icon: "arrow"; onClicked: astro.chiedi(qa.text) }
                    IconBtn { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; radius: 18; icon: "close"; onClicked: astro.via() } }
                Flow { visible: !win.astroVa; width: parent.width; spacing: 8
                    Repeater { model: [Ui.t("Continua il testo"), Ui.t("Riassumi la pagina"), Ui.t("Ricava le cose da fare"), Ui.t("Riscrivi più chiaro")]
                        Btn { required property string modelData; implicitHeight: 32; text: modelData; onClicked: astro.chiedi(modelData) } } }
                Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Legge questa pagina per rispondere. Può sbagliare: controlla le cose importanti."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
            }
        }
        // ── messaggio in basso ──
        Rectangle {
            id: avviso
            property var fai: null
            function mostra(t, b, f) { at.text = t; ab.text = b || ""; fai = f || null; visible = true; tempo.restart(); }
            visible: false; z: 8; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 22; width: Math.min(parent.width - 40, at.implicitWidth + 40 + (ab.text ? ab.width + 14 : 0)); height: Math.max(46, at.height + 24); radius: 23; color: Ui.dark ? "#2A3446" : "#101A33"
            Text { id: at; x: 20; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, avviso.parent.width - 80 - (ab.text ? ab.width + 14 : 0)); wrapMode: Text.Wrap; textFormat: Text.PlainText; color: "white"; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
            Text { id: ab; visible: text !== ""; anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; color: "#FFB45C"; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.ExtraBold; MouseArea { anchors.fill: parent; anchors.margins: -10; cursorShape: Qt.PointingHandCursor; onClicked: { avviso.visible = false; avviso.fai(); } } }
            Timer { id: tempo; interval: 7000; onTriggered: avviso.visible = false }
        }
    }
    component Titoletto: Text { color: Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
    component Pillole: Column {
        id: pl
        property string titolo
        property var voci: []
        visible: voci.length > 0; width: parent.width; spacing: 10
        Titoletto { text: pl.titolo }
        Flow { width: parent.width; spacing: 8
            Repeater { model: pl.voci
                Rectangle { id: pi; required property var modelData; width: Math.min(pt.implicitWidth + 56, 300); height: 40; radius: 13; color: pm.containsMouse ? Ui.hover : Ui.side
                    Og { x: 9; width: 26; height: 26; anchors.verticalCenter: parent.verticalCenter; nome: pi.modelData.icona } Text { id: pt; x: 43; width: Math.min(implicitWidth, 245); elide: Text.ElideRight; textFormat: Text.PlainText; anchors.verticalCenter: parent.verticalCenter; text: pi.modelData.titolo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
                    MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.apri(pi.modelData.id) } } } }
    }
    Column {
        visible: win.pag === null; spacing: 14
        x: lato.width + (win.width - lato.width - width) / 2; anchors.verticalCenter: parent.verticalCenter
        Og { anchors.horizontalCenter: parent.horizontalCenter; nome: "anello"; width: 200; height: 200 }
        Btn { anchors.horizontalCenter: parent.horizontalCenter; implicitHeight: 44; text: Ui.t("Scrivi la prima pagina"); main: true; onClicked: win.nuova("") }
    }
    // ── icona e colore della pagina ──
    Item {
        id: vestito
        readonly property var oggetti: ["f-scritto", "taccuino", "f-testo", "cartella", "casa", "razzo", "bandiera", "globo", "lente", "orologio", "campana", "chiave", "lucchetto", "borsa", "scatola", "tavolozza", "foto", "ciak", "musica", "gioco", "fumetto", "persona", "sole", "luna", "nuvola", "satellite", "chip", "cuffie", "monitor", "f-codice", "f-tabella", "asteroide"]
        visible: false; anchors.fill: parent; z: 80
        MouseArea { anchors.fill: parent; hoverEnabled: true; onPressed: vestito.visible = false; onWheel: {} }
        Rectangle {
            x: Math.min(foglio.x + colonna.x, win.width - width - 14); y: Math.min(206 - Math.min(fo.contentY, 120), win.height - height - 14); width: 424; height: vcol.height + 32; radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent }
            Column { id: vcol; x: 16; y: 16; width: parent.width - 32; spacing: 14
                Row { spacing: 10
                    Repeater { model: Object.keys(win.tinte)
                        Rectangle { id: tc; required property string modelData; readonly property bool on: win.pag !== null && win.pag.colore === modelData; width: 38; height: 38; radius: 19; color: win.tinte[modelData][1]; Rectangle { visible: tc.on; anchors.fill: parent; anchors.margins: -4; radius: 23; color: "transparent"; border.width: 2.5; border.color: Ui.accent } Ic { visible: tc.on; anchors.centerIn: parent; name: "check"; size: 18; color: "white"; stroke: 3 }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.cambia({ colore: tc.modelData }) } } } }
                Grid { columns: 8; spacing: 2
                    Repeater { model: vestito.oggetti
                        Rectangle { id: og; required property string modelData; width: 47; height: 47; radius: 13; color: win.pag && win.pag.icona === modelData ? Ui.alpha(Ui.accent, 0.18) : oma.containsMouse ? Ui.hover : "transparent"; Og { anchors.centerIn: parent; width: 38; height: 38; nome: og.modelData; su: oma.containsMouse } MouseArea { id: oma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.cambia({ icona: og.modelData }); vestito.visible = false; } } } } }
            }
        }
    }
    // ── versioni di prima ──
    Rectangle {
        id: vers
        property var lista: []
        property int at: 0
        readonly property var ora: vers.lista.length > vers.at ? vers.lista[vers.at] : null
        function apri() { win.salva(); vers.lista = Sys.versions(win.pag.path); vers.at = 0; visible = true; forceActiveFocus(); }
        function giorno(t) { const d = new Date(t * 1000), n = new Date(), y = new Date(n.getTime() - 864e5); return (d.toDateString() === n.toDateString() ? Ui.t("Oggi") : d.toDateString() === y.toDateString() ? Ui.t("Ieri") : Ui.data(d, "d MMMM")) + ", " + Qt.formatTime(d, "HH:mm"); }
        visible: false; anchors.fill: parent; color: Ui.bg; z: 60
        Keys.onEscapePressed: visible = false
        MouseArea { anchors.fill: parent; onWheel: {} }
        Text { x: 24; y: 20; text: Ui.t("Versioni di prima"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
        Row { anchors.right: parent.right; anchors.rightMargin: 20; y: 16; spacing: 8
            Btn { text: Ui.t("Chiudi"); onClicked: vers.visible = false }
            Btn { text: Ui.t("Rimetti questa"); main: true; enabled: vers.ora !== null && !win.chiusa; onClicked: { win.prima(); win.sostituisci(Men.leggi_pagina(vers.ora.text)); win.dopo(); win.salva(); vers.visible = false; } } }
        Text { visible: vers.lista.length === 0; anchors.centerIn: parent; width: 360; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Ancora nessuna. Mentre scrivi, ogni tanto metto da parte com'era il testo: lo ritrovi qui per 90 giorni."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
        ListView {
            id: vl
            visible: vers.lista.length > 0; x: 14; y: 72; width: 220; height: parent.height - 86; clip: true; spacing: 3; model: vers.lista
            delegate: Rectangle { id: vv; required property var modelData; required property int index; width: vl.width; height: 44; radius: 14; color: vers.at === index ? Ui.card : va.containsMouse ? Ui.hover : "transparent"; border.width: vers.at === index ? 1 : 0; border.color: Ui.line
                Text { x: 14; anchors.verticalCenter: parent.verticalCenter; text: vers.giorno(vv.modelData.id); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold } MouseArea { id: va; anchors.fill: parent; hoverEnabled: true; onClicked: vers.at = vv.index } }
        }
        C.ScrollView { visible: vers.lista.length > 0; x: 250; y: 72; width: parent.width - 266; height: parent.height - 86; contentWidth: availableWidth; clip: true
            C.TextArea { readOnly: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; text: vers.ora ? Men.markdown(Men.leggi_pagina(vers.ora.text)) : ""; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; padding: 20; background: Rectangle { radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line } } }
    }
    // ── il cervello: si carica solo quando serve ──
    Loader { id: cer; anchors.fill: parent; z: 70; active: false; source: "ui/Cervello.qml" }
    Connections { target: cer.item; ignoreUnknownSignals: true; function onChiudi() { cer.item.visible = false; forma.forceActiveFocus(); } function onApriPagina(id) { cer.item.visible = false; win.apri(id); } }
    Menu { id: menu }
    Ask { id: ask }
}
