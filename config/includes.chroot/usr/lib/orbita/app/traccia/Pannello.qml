import QtQuick
import "../ui"

// A destra: quello che si può cambiare di ciò che è scelto; con niente di scelto, la tavola e il disegno
Flickable {
    id: p
    property var menu
    property var tavolozza
    readonly property var s: Tra.stato
    readonly property bool scelto: s.n > 0
    contentHeight: col.implicitHeight + 24; clip: true; boundsBehavior: Flickable.StopAtBounds
    function m(k, v) { Tra.metti(k, v); }
    function vernice(t, da, k, nessuno) { const q = da.mapToItem(tavolozza, 0, 0); tavolozza.apri(t, q.x, q.y, k === "riemp" ? s.riemp || null : k === "contp" ? (s.cont ? s.cont.p : null) : { t: "pieno", c: s.tavola.sfondo || "#FFFFFF", a: 1 }, nessuno, v => k === "sfondo" ? Tra.tavola("sfondo", v ? (v.c || v.s[0][1]) : "") : Tra.metti(k, v)); }
    readonly property var misure: [["", Ui.t("Misura libera")], ["1080x1080", Ui.t("Quadrato") + " 1080"], ["1080x1920", Ui.t("Verticale") + " 1080 × 1920"], ["1920x1080", Ui.t("Schermo") + " 1920 × 1080"], ["512x512", Ui.t("Icona") + " 512"], ["793.7x1122.5", "A4"], ["1122.5x793.7", "A4 " + Ui.t("steso")], ["559.4x793.7", "A5"], ["321.3x207.9", Ui.t("Biglietto") + " 85 × 55 mm"]]

    component Parte: Column {
        property alias titolo: t.text
        default property alias dentro: c.data
        width: parent.width; spacing: 8
        Text { id: t; visible: text !== ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
        Column { id: c; width: parent.width; spacing: 7 }
    }
    component Filo: Rectangle { width: parent.width; height: 1; color: Ui.line }
    component Due: Row { width: parent.width; spacing: 7 }
    component Interruttore: Item { id: it; property string testo; property bool on; signal cambia(bool v); width: parent.width; height: 30
        Text { width: parent.width - 60; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: it.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium }
        Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; nome: it.testo; on: it.on; onToggled: v => it.cambia(v) } }
    component Largo: Btn { width: parent.width; height: 34 }

    Column {
        id: col
        x: 14; y: 12; width: p.width - 28; spacing: 13

        // ── allineare ──
        Column { visible: p.scelto && !(Tra.arnese === "nodi" && p.s.nodi > 0); width: parent.width; spacing: 4
            Row { spacing: (parent.width - 34 * 7) / 6
                Repeater { model: [["sinistra", Ui.t("Allinea a sinistra")], ["centro", Ui.t("Allinea al centro")], ["destra", Ui.t("Allinea a destra")], ["alto", Ui.t("Allinea in alto")], ["mezzo", Ui.t("Allinea a metà altezza")], ["basso", Ui.t("Allinea in basso")]]
                    Arnese { required property var modelData; icon: modelData[0]; tip: modelData[1]; onClicked: Tra.allinea(modelData[0]) } }
                Arnese { icon: "altro"; tip: Ui.t("Distribuisci, ordina, specchia"); onClicked: { const q = mapToItem(p.menu, 0, height + 4), F = x => () => Tra.fai(x); p.menu.show(q.x - 196, q.y, [[Ui.t("Stessi spazi in orizzontale"), "", () => Tra.allinea("spazioO")], [Ui.t("Stessi spazi in verticale"), "", () => Tra.allinea("spazioV")], null, [Ui.t("Porta davanti a tutto"), "", F("cima")], [Ui.t("Porta avanti"), "", F("su")], [Ui.t("Porta indietro"), "", F("giu")], [Ui.t("Porta dietro a tutto"), "", F("fondo")], null, [Ui.t("Specchia in orizzontale"), "", F("specchiaO")], [Ui.t("Specchia in verticale"), "", F("specchiaV")]]); } }
            }
        }
        // ── punti ──
        Parte { visible: Tra.arnese === "nodi"; titolo: p.s.nodi > 0 ? (p.s.nodi === 1 ? Ui.t("Un punto scelto") : Ui.t("%1 punti scelti", p.s.nodi)) : Ui.t("Punti")
            Text { visible: p.s.nodi === 0; width: parent.width; wrapMode: Text.Wrap; text: p.s.k === "tracciato" ? Ui.t("Tocca un punto per muoverlo. Doppio clic sulla linea: un punto in più.") : Ui.t("Scegli una linea o una forma."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
            Row { visible: p.s.nodi > 0; spacing: 6
                Repeater { model: [["angolo", "angolo", Ui.t("Ad angolo")], ["liscio", "liscio", Ui.t("Morbido")], ["apri", "apri", Ui.t("Apri la linea qui")], ["chiudi", "chiudi", Ui.t("Chiudi la linea")], ["togli", "trash", Ui.t("Togli il punto")]]
                    Arnese { required property var modelData; width: 44; height: 36; border.width: 1; border.color: Ui.line; icon: modelData[1]; tip: modelData[2]; onClicked: p.m("nodo", modelData[0]) } } }
            Largo { visible: ["rett", "ell", "poli", "stella", "testo"].includes(p.s.k); text: Ui.t("Modifica i punti"); onClicked: Tra.fai("punti") }
        }
        // ── posto e misura ──
        Parte { visible: p.scelto; titolo: p.s.n > 1 ? Ui.t("%1 figure", p.s.n) : win.nomeDi(p.s.k)
            Due { Num { width: (parent.width - 7) / 2; label: "X"; misura: true; value: p.s.x || 0; onCambia: v => p.m("x", v) } Num { width: (parent.width - 7) / 2; label: "Y"; misura: true; value: p.s.y || 0; onCambia: v => p.m("y", v) } }
            Due { Num { width: (parent.width - 7) / 2; label: "L"; nome: Ui.t("Larghezza"); misura: true; da: 0.01; value: p.s.w || 0; onCambia: v => p.m("w", v) } Num { width: (parent.width - 7) / 2; label: "A"; nome: Ui.t("Altezza"); misura: true; da: 0.01; value: p.s.h || 0; onCambia: v => p.m("h", v) } }
            Due { Num { width: (parent.width - 7) / 2; label: Ui.t("Giro"); value: p.s.giro || 0; dopo: "°"; onCambia: v => p.m("giro", v) } Num { width: (parent.width - 7) / 2; label: Ui.t("Visibile"); value: Math.round((p.s.op === undefined ? 1 : p.s.op) * 100); da: 0; a: 100; dopo: "%"; onCambia: v => p.m("op", v / 100) } }
            Due { visible: ["poli", "stella"].includes(p.s.k); Num { width: (parent.width - 7) / 2; label: p.s.k === "stella" ? Ui.t("Punte") : Ui.t("Lati"); da: 3; a: 60; value: p.s.f_lati || 5; onCambia: v => p.m("lati", Math.round(v)) } Num { width: (parent.width - 7) / 2; label: Ui.t("Angoli"); misura: true; da: 0; value: p.s.f_r || 0; onCambia: v => p.m("r", v) } }
            Num { visible: p.s.k === "rett"; width: parent.width; label: Ui.t("Angoli tondi"); misura: true; da: 0; value: p.s.f_r || 0; onCambia: v => p.m("r", v) }
            Num { visible: p.s.k === "stella"; width: parent.width; label: Ui.t("Quanto è aperta"); da: 5; a: 100; dopo: "%"; value: Math.round((p.s.f_dentro || 0.5) * 100); onCambia: v => p.m("dentro", v / 100) }
        }
        // ── unire le forme ──
        Parte { visible: p.s.n > 1; titolo: Ui.t("Unisci le forme")
            Row { spacing: (parent.width - 40 * 6) / 5
                Repeater { model: [["unisci", Ui.t("Unisci")], ["sottrai", Ui.t("Togli quelle sopra")], ["interseca", Ui.t("Tieni solo dove si toccano")], ["escludi", Ui.t("Togli dove si toccano")], ["ritaglia", Ui.t("Ritaglia con quella sopra")], ["raggruppa", Ui.t("Raggruppa")]]
                    Arnese { required property var modelData; width: 40; height: 36; border.width: 1; border.color: Ui.line; icon: modelData[0] === "raggruppa" ? "gruppo" : modelData[0]; tip: modelData[1]; onClicked: Tra.fai(modelData[0]) } } } }
        // ── testo ──
        Parte { visible: p.s.f_font !== undefined; titolo: Ui.t("Testo")
            Rectangle { id: car; width: parent.width; height: 34; radius: 11; color: cma.containsMouse ? Ui.hover : Ui.bg; border.width: 1; border.color: Ui.line
                Text { x: 12; width: parent.width - 40; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: p.s.f_font || ""; color: Ui.ink; font.family: p.s.f_font || Ui.font; font.pixelSize: 14 }
                Ic { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; name: "right"; rotation: 90; size: 13; color: Ui.muted }
                Tasto { ruolo: Accessible.ComboBox; nome: Ui.t("Carattere") + ", " + (p.s.f_font || ""); onPremuto: win.scegliCarattere(car) }
                MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.scegliCarattere(car) } }
            Due { Num { width: (parent.width - 7) / 2; label: Ui.t("Corpo"); da: 1; value: p.s.f_corpo || 16; onCambia: v => p.m("corpo", v) } Num { width: (parent.width - 7) / 2; label: Ui.t("Peso"); da: 100; a: 900; passo: 100; value: p.s.f_peso || 400; onCambia: v => p.m("peso", v) } }
            Due { Num { width: (parent.width - 7) / 2; label: Ui.t("Righe"); da: 30; a: 500; passo: 5; dopo: "%"; value: Math.round((p.s.f_inter || 1) * 100); onCambia: v => p.m("inter", v / 100) } Num { width: (parent.width - 7) / 2; label: Ui.t("Lettere"); passo: 0.5; cifre: 1; value: p.s.f_spazio || 0; onCambia: v => p.m("spazio", v) } }
            Due { Spicchi { width: parent.width - 47; value: p.s.f_allinea; onScelto: v => p.m("allinea", v); voci: [[0, "", "testoSx", Ui.t("Allinea a sinistra")], [1, "", "testoCx", Ui.t("Allinea al centro")], [2, "", "testoDx", Ui.t("Allinea a destra")]] }
                Arnese { width: 40; height: 32; border.width: 1; border.color: Ui.line; icon: "corsivo"; tip: Ui.t("Corsivo"); on: p.s.f_corsivo === true; onClicked: p.m("corsivo", !p.s.f_corsivo) } }
        }
        Filo { visible: aspetto.visible && p.scelto }
        // ── colore e contorno ──
        Parte { id: aspetto; visible: p.s.vernici !== false; titolo: p.scelto ? "" : Ui.t("Per la prossima figura")
            Text { text: Ui.t("Riempimento"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Due { Campione { id: cr; width: parent.width - 41; nome: Ui.t("Riempimento"); vernice: p.s.riemp || null; onClicked: p.vernice(Ui.t("Riempimento"), cr, "riemp", true) }
                Arnese { icon: "scambia_"; tip: Ui.t("Scambia riempimento e contorno"); Text { anchors.centerIn: parent; text: "⇅"; color: Ui.ink; font.pixelSize: 17 } onClicked: { const a = p.s.riemp || null, b = p.s.cont ? p.s.cont.p : null; p.m("riemp", b); p.m("contp", a); } } }
            Text { text: Ui.t("Contorno"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Due { Campione { id: cc; width: parent.width - 89; nome: Ui.t("Contorno"); vernice: p.s.cont ? p.s.cont.p : null; onClicked: p.vernice(Ui.t("Contorno"), cc, "contp", true) }
                Num { width: 82; height: 34; label: "≡"; nome: Ui.t("Spessore del contorno"); da: 0.05; cifre: 1; value: p.s.cont ? p.s.cont.w : 2; onCambia: v => p.m("contw", v) } }
            Spicchi { id: tr; visible: !!p.s.cont && !!p.s.cont.p; width: parent.width; readonly property var t: p.s.cont ? p.s.cont.tratto : []; readonly property real w: p.s.cont ? p.s.cont.w : 1
                value: t.length === 0 ? 0 : t[0] < w * 0.5 ? 2 : 1; voci: [[0, Ui.t("Intero")], [1, Ui.t("A tratti")], [2, Ui.t("A punti")]]; onScelto: v => { if (v === 2) { p.m("capo", 1); } p.m("tratto", v === 0 ? [] : v === 1 ? [w * 3, w * 2.2] : [0.01, w * 2]); } }
            Due { visible: !!p.s.cont && !!p.s.cont.p
                Spicchi { width: (parent.width - 7) / 2; value: p.s.cont ? p.s.cont.capo : 0; onScelto: v => p.m("capo", v); voci: [[0, "", "capo0", Ui.t("Punta tagliata")], [1, "", "capo1", Ui.t("Punta tonda")], [2, "", "capo2", Ui.t("Punta quadra")]] }
                Spicchi { width: (parent.width - 7) / 2; value: p.s.cont ? p.s.cont.giunto : 0; onScelto: v => p.m("giunto", v); voci: [[0, "", "giunto0", Ui.t("Angolo vivo")], [1, "", "giunto1", Ui.t("Angolo tondo")], [2, "", "giunto2", Ui.t("Angolo tagliato")]] } }
        }
        Largo { visible: ["rett", "ell", "poli", "stella", "testo"].includes(p.s.k) && Tra.arnese !== "nodi"; text: Ui.t("Modifica i punti"); onClicked: Tra.fai("punti") }
        Largo { visible: p.s.k === "gruppo"; text: p.s.clip ? Ui.t("Togli il ritaglio") : Ui.t("Separa il gruppo"); onClicked: Tra.fai("separa") }

        // ── niente di scelto: la tavola ──
        Filo { visible: !p.scelto }
        Parte { visible: !p.scelto; titolo: p.s.nTavole > 1 ? Ui.t("Tavola %1 di %2", p.s.iTavola + 1, p.s.nTavole) : Ui.t("Tavola")
            Field { width: parent.width; height: 34; hint: Ui.t("Nome della tavola"); text: p.s.tavola.nome; input.onEditingFinished: if (text !== p.s.tavola.nome) Tra.tavola("nome", text); onAccepted: win.allaTela() }
            Pick { width: parent.width; menu: p.menu; nome: Ui.t("Misura"); blank: Ui.t("Misura libera"); options: p.misure; value: { const x = p.misure.find(q => q[0] !== "" && Math.abs(parseFloat(q[0].split("x")[0]) - p.s.tavola.w) < 0.6 && Math.abs(parseFloat(q[0].split("x")[1]) - p.s.tavola.h) < 0.6); return x ? x[0] : ""; } onPicked: v => { if (v !== "") Tra.tavola("misura", v.split("x").map(parseFloat)); } }
            Due { Num { width: (parent.width - 7) / 2; label: "L"; nome: Ui.t("Larghezza"); misura: true; da: 1; value: p.s.tavola.w; onCambia: v => Tra.tavola("w", v) } Num { width: (parent.width - 7) / 2; label: "A"; nome: Ui.t("Altezza"); misura: true; da: 1; value: p.s.tavola.h; onCambia: v => Tra.tavola("h", v) } }
            Campione { id: cs; width: parent.width; nome: Ui.t("Sfondo"); vernice: p.s.tavola.sfondo ? { t: "pieno", c: p.s.tavola.sfondo, a: 1 } : null; testo: Ui.t("Sfondo") + (p.s.tavola.sfondo ? "" : ": " + Ui.t("trasparente")); onClicked: p.vernice(Ui.t("Sfondo"), cs, "sfondo", true) }
            Row { spacing: 6
                Arnese { width: 44; height: 34; border.width: 1; border.color: Ui.line; icon: "plus"; tip: Ui.t("Aggiungi una tavola"); onClicked: Tra.tavola("aggiungi", null) }
                Arnese { width: 44; height: 34; border.width: 1; border.color: Ui.line; icon: "copy"; tip: Ui.t("Duplica la tavola"); onClicked: Tra.tavola("copia", null) }
                Arnese { width: 44; height: 34; border.width: 1; border.color: Ui.line; icon: "trash"; tip: Ui.t("Togli la tavola"); enabled: p.s.nTavole > 1; onClicked: Tra.tavola("togli", null) }
                Arnese { width: 44; height: 34; border.width: 1; border.color: Ui.line; icon: "prev"; tip: Ui.t("Tavola prima"); enabled: p.s.iTavola > 0; onClicked: Tra.tavola("vai", p.s.iTavola - 1) }
                Arnese { width: 44; height: 34; border.width: 1; border.color: Ui.line; icon: "next"; tip: Ui.t("Tavola dopo"); enabled: p.s.iTavola < p.s.nTavole - 1; onClicked: Tra.tavola("vai", p.s.iTavola + 1) } }
        }
        Filo { visible: !p.scelto }
        Parte { visible: !p.scelto; titolo: Ui.t("Aiuti per disegnare")
            Spicchi { width: parent.width; value: p.s.unita; onScelto: v => Tra.foglio("unita", v); voci: [["px", Ui.t("Punti (px)")], ["mm", Ui.t("Millimetri")]] }
            Interruttore { testo: Ui.t("Aggancia a bordi e centri"); on: Tra.aggancio; onCambia: v => Tra.aggancio = v }
            Interruttore { testo: Ui.t("Griglia"); on: Tra.griglia; onCambia: v => Tra.griglia = v }
            Num { visible: Tra.griglia; width: parent.width; label: Ui.t("Passo della griglia"); misura: true; da: 0.5; a: 1000; value: p.s.passo; onCambia: v => Tra.foglio("passo", v) }
            Interruttore { testo: Ui.t("Righelli e guide"); on: Tra.righelli; onCambia: v => Tra.righelli = v }
            Text { visible: Tra.righelli; width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Trascina da un righello per mettere una guida; riportala lì per toglierla."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
        }
    }
    Rectangle { visible: p.contentHeight > p.height; parent: p; anchors.right: parent.right; anchors.rightMargin: 2; y: p.visibleArea.yPosition * p.height; width: 4; height: p.visibleArea.heightRatio * p.height; radius: 2; color: Ui.alpha(Ui.muted, 0.35) }
}
