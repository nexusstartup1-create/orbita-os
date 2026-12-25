pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Le lingue di Orbita. Tr.t( "…", valore): il testo italiano è la chiave, le traduzioni stanno in
// /usr/share/orbita/lingue/CODICE.json (le scrive strumenti/lingue.py). Se una manca si usa l'inglese, poi l'italiano.
// La lingua scelta sta in ~/.config/orbita/lingua; cambiandola le scritte cambiano subito, senza riavviare niente.
Singleton {
    id: tr
    property string codice: "it"
    // nessuno ha ancora scelto: la lingua del sistema se Orbita la conosce, sennò inglese (come lingua.py)
    property bool nessuna: false       // non c'è una lingua scelta
    function dalSistema() {
        if (!nessuna || !elenco.length) return;      // si richiama quando sono arrivate tutte e due le risposte
        const l = (Quickshell.env("LANG") || "").split(".")[0].split("@")[0]; if (l === "" || l === "C" || l === "POSIX") return;
        const v = elenco.find(x => x[2] === l) || elenco.find(x => x[0] === l || x[0] === l.split("_")[0]); codice = v ? v[0] : "en";
    }
    property var dic: ({})
    property var ing: ({})
    property int pronta: 0
    property var elenco: []            // [codice, nome, locale, tastiera, variante, quanto è tradotta: 2 tutta, 1 le cose principali, 0 solo date e tastiera]
    readonly property var voce: elenco.find(l => l[0] === codice) || ["it", "Italiano", "it_IT", "it", "", 2]
    readonly property var loc: Qt.locale(voce[2])
    readonly property bool destra: loc.textDirection === Qt.RightToLeft        // arabo, ebraico, persiano, urdu…
    property string tasti: ""
    readonly property string sigla: (tasti || voce[3]).toUpperCase()

    function t(k, a, b) {
        if (k === "" || k === undefined) return "";
        let s = (codice === "it" ? "" : dic[k] || ing[k]) || k;
        if (a !== undefined) s = s.replace("%1", () => a);
        if (b !== undefined) s = s.replace("%2", () => b);
        return s;
    }
    // date nell'ordine giusto per la lingua: 24 dicembre · December 24 · 12月24日
    function data(d, f) {
        const c = codice.slice(0, 2), sett = f.indexOf("dddd") === 0 ? "dddd" : f.indexOf("ddd") === 0 ? "ddd" : "", mese = f.indexOf("MMMM") >= 0 ? "MMMM" : f.indexOf("MMM") >= 0 ? "MMM" : "";
        const g = x => d.toLocaleString(loc, x);
        if (c === "zh" || c === "ja" || c === "yu") return (mese ? g("M") + "月" : "") + g("d") + "日" + (sett ? " " + g(sett) : "");
        if (c === "ko") return (mese ? g("M") + "월 " : "") + g("d") + "일" + (sett ? " " + g(sett) : "");
        if (codice === "en" && mese) return (sett ? g(sett) + (sett === "dddd" ? ", " : " ") : "") + g(mese) + " " + g("d");
        return g(f);
    }
    readonly property var frasi: { pronta; const L = []; for (let i = 1; i <= 24; i++) { const f = t("frase " + i); if (f !== "frase " + i) L.push(f); } return L; }
    // app: anche i programmi degli altri (LANG al prossimo accesso) e la tastiera, se si vuole
    function scegli(c, tastiera) {
        const v = elenco.find(l => l[0] === c); if (!v) return;
        codice = c;
        Quickshell.execDetached(["orbita-lingua", c].concat(tastiera ? ["tastiera"] : []));
    }

    readonly property string dove: "/usr/share/orbita/lingue/"
    FileView { path: tr.dove + "elenco.json"; blockLoading: true; printErrors: false; onLoaded: { try { tr.elenco = JSON.parse(text()); tr.dalSistema(); } catch (e) {} } }
    FileView { path: tr.dove + "en.json"; blockLoading: true; printErrors: false; onLoaded: { try { tr.ing = JSON.parse(text()); tr.pronta++; } catch (e) {} } }
    FileView {
        path: tr.codice === "it" ? "" : tr.dove + tr.codice + ".json"; printErrors: false; blockLoading: true
        onLoaded: { try { tr.dic = JSON.parse(text()); } catch (e) { tr.dic = {}; } tr.pronta++; }
        onLoadFailed: { tr.dic = {}; tr.pronta++; }
    }
    FileView {
        path: Quickshell.env("HOME") + "/.config/orbita/lingua"; printErrors: false; watchChanges: true; blockLoading: true
        onFileChanged: reload()
        onLoadFailed: { tr.nessuna = true; tr.dalSistema(); }
        onLoaded: { const c = text().trim(); if (/^[a-z]{2,3}(_[A-Za-z]+)?$/.test(c) && c !== tr.codice) tr.codice = c; }
    }
    FileView {
        path: Quickshell.env("HOME") + "/.config/orbita/tastiera"; printErrors: false; watchChanges: true
        onFileChanged: reload()
        onLoaded: tr.tasti = text().trim().split(",")[0]
    }
}
