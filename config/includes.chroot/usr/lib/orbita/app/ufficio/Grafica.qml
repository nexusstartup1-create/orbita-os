import QtQuick
import "../ui"

// La scheda della grafica: pagine già composte, stili, movimento; in Fogli celle vestite e numeri che si leggono da soli
Column {
    id: g
    property var app
    readonly property string n: Uff.nome
    // titoli | testo | fondo | carta | inchiostro | tenue | colore | secondo | scuro | maiuscolo: gli stessi stili che usa Astro
    readonly property var stili: ({
        orbita: ["Space Grotesk", "Manrope", 0xFFFFFF, 0xEAF2FE, 0x0E1A33, 0x5A6679, 0x1F7CF0, 0xFF8A2A, 0x0C1F52, 0], rivista: ["Noto Serif Display", "Inter", 0xF6F1E7, 0xEAE1D0, 0x1B1613, 0x6E6257, 0xA8281C, 0xC28F2C, 0x1E1916, 0],
        manifesto: ["Bebas Neue", "Inter", 0xF3F2EE, 0xE3E1DA, 0x0B0B0B, 0x5C5A55, 0xE3170A, 0x0B0B0B, 0x0B0B0B, 1], notte: ["Inter Display", "Inter", 0x0A0F1C, 0x172036, 0xF3F6FC, 0x9DABC4, 0x3E8BFF, 0xFF9440, 0x050812, 0] })
    readonly property var nomi: ({ orbita: "Orbita", rivista: Ui.t("Rivista"), manifesto: Ui.t("Manifesto"), notte: Ui.t("Notte") })
    property string stile: "orbita"
    // Scrivi ha il foglio bianco: la notte lì prende l'inchiostro scuro
    readonly property var st: { const v = stili[stile].slice(); if (n === "scrivi" && stile === "notte") { v[2] = 0xFFFFFF; v[3] = 0xE9EEF7; v[4] = 0x0A0F1C; v[5] = 0x4B5668; } return v; }
    readonly property string filo: st.join("|")
    property string come: "sale"
    property string quando: "solo"
    property string chi: "scelto"
    property string cambio: "dissolvi"
    readonly property string pdiapo: [Ui.t("Il titolo della diapositiva"), Ui.t("Scrivi qui due righe che spiegano il titolo, brevi e chiare."), Ui.t("Metti qui una foto"), Ui.t("Nome e cognome"), Ui.t("Ieri"), Ui.t("Oggi"), Ui.t("Punto chiave")].join("|")
    readonly property string pdoc: [Ui.t("Le idee grandi si dicono con parole piccole."), Ui.t("Scrivi qui due righe che spiegano il tema della pagina."), Ui.t("In breve"), Ui.t("Il titolo del documento")].join("|")
    readonly property string pquadro: [Ui.t("Righe"), Ui.t("in tutto"), Ui.t("Il più alto"), Ui.t("Il più basso"), Ui.t("Somma"), Ui.t("Media")].join("|")
    readonly property var pagine: [["copertina", Ui.t("Copertina")], ["capitolo", Ui.t("Capitolo")], ["foto", Ui.t("Foto piena")], ["numero", Ui.t("Numero gigante")], ["citazione", Ui.t("Citazione")], ["confronto", Ui.t("Confronto")], ["tre", Ui.t("Tre punti")], ["linea", Ui.t("Linea del tempo")], ["mosaico", Ui.t("Mosaico")]]
    readonly property var blocchi: [["copertina", Ui.t("Copertina")], ["capitolo", Ui.t("Capitolo")], ["fascia", Ui.t("Fascia in alto")], ["numero", Ui.t("Numero gigante")], ["citazione", Ui.t("Citazione")], ["riquadro", Ui.t("Riquadro")], ["capolettera", Ui.t("Capolettera")], ["filo", Ui.t("Separatore")], ["col2", Ui.t("Due colonne")], ["col3", Ui.t("Tre colonne")], ["col1", Ui.t("Una colonna")]]
    readonly property var celle: [["titolo", Ui.t("Titolo")], ["testa", Ui.t("Intestazione")], ["scrivi", Ui.t("Da scrivere")], ["totale", Ui.t("Totale")], ["chiave", Ui.t("Numero chiave")], ["altro", Ui.t("Da un altro foglio")], ["bene", Ui.t("Va bene")], ["male", Ui.t("Attenzione")], ["nota", Ui.t("Nota")]]
    readonly property var segnali: [["barre", Ui.t("Barrette")], ["scala", Ui.t("Scala di blu")], ["alti", Ui.t("I 3 più alti")], ["bassi", Ui.t("I 3 più bassi")], ["zero", Ui.t("Sotto zero")], ["doppi", Ui.t("Doppioni")]]
    function m(nome, a) { Uff.macro(nome, a); app.torna(); }
    function pagina(q) { m("Composta", [q, filo, pdiapo, ""]); }
    function blocco(q) { m("Blocco", [q, filo, pdoc]); }
    function cella(q) { m("StileCella", [q]); }
    function segnale(q) { m("Condiziona", [q]); }
    function quadro() { m("Quadro", [Ui.t("Quadro"), pquadro]); }
    function totali() { m("Totali", [Ui.t("Totale")]); }
    function vestiTutto() {
        const s = st;
        if (n === "scrivi") m("Aspetto", [s[0], s[1], s[6], 11, 130, stile === "manifesto" ? 34 : 28]); else m("StileTutto", [filo, Object.values(stili).map(x => x.join("|")).join("~")]);
    }
    function anima(c) { come = c; m("Anima", [c, quando, c === "vola" ? "0.6" : "0.7", chi]); }
    Connections { target: Uff; function onAperto(e) { if (e === "") { const s = Uff.stileDelFile(); if (g.stili[s]) g.stile = s; } } }
    spacing: 22

    // ── lo stile ──
    Sezione {
        visible: g.n !== "fogli"; titolo: Ui.t("Stile grafico")
        Grid {
            width: parent.width; columns: 2; spacing: 8
            Repeater {
                model: Object.keys(g.stili)
                Rectangle {
                    id: q
                    required property string modelData
                    readonly property var s: g.stili[modelData]
                    readonly property bool on: g.stile === modelData
                    function c(i) { return "#" + s[i].toString(16).padStart(6, "0"); }
                    width: (parent.width - 8) / 2; height: 66; radius: Ui.rM; color: c(2); border.width: on || qm.containsMouse ? 2 : 1; border.color: on ? Ui.accent : qm.containsMouse ? Ui.alpha(Ui.accent, 0.5) : Ui.line
                    Text { x: 12; y: 8; text: "Aa"; color: q.c(4); font.family: q.s[0]; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
                    Text { x: 12; y: 42; text: g.nomi[q.modelData]; color: q.c(5); font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                    Row { anchors.right: parent.right; anchors.rightMargin: 11; y: 14; spacing: -5; Repeater { model: [6, 7, 8]; Rectangle { required property int modelData; width: 16; height: 16; radius: height / 2; color: q.c(modelData); border.width: 1.5; border.color: q.c(2) } } }
                    Accessible.role: Accessible.RadioButton; Accessible.name: g.nomi[modelData]; Accessible.checked: on
                    MouseArea { id: qm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.stile = q.modelData }
                }
            }
        }
        Btn { text: g.n === "scrivi" ? Ui.t("Vesti tutto il documento") : Ui.t("Vesti tutta la presentazione"); onClicked: g.vestiTutto() }
    }

    // ── pagine e blocchi ──
    Sezione {
        visible: g.n !== "fogli"; titolo: g.n === "scrivi" ? Ui.t("Aggiungi un blocco") : Ui.t("Aggiungi una diapositiva composta")
        Grid {
            width: parent.width; columns: g.n === "scrivi" ? 3 : 2; columnSpacing: 8; rowSpacing: 10
            Repeater {
                model: g.n === "scrivi" ? g.blocchi : g.pagine
                Column {
                    id: v
                    required property var modelData
                    width: (parent.width - 8 * (parent.columns - 1)) / parent.columns; spacing: 5
                    Tavola { width: parent.width; height: g.n === "scrivi" ? width * 1.28 : width * 0.5625; quale: v.modelData[0]; nome: v.modelData[1]; st: g.st; onClicked: g.n === "scrivi" ? g.blocco(v.modelData[0]) : g.pagina(v.modelData[0]) }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: v.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                }
            }
        }
    }

    // ── movimento ──
    Sezione {
        visible: g.n === "presenta"; titolo: Ui.t("Animazione")
        Serie { voci: [["scelto", Ui.t("Oggetto scelto"), "", g.chi === "scelto", "t"], ["tutto", Ui.t("Tutta la diapositiva"), "", g.chi === "tutto", "t"]]; onScelto: v => g.chi = v }
        Serie { voci: [["solo", Ui.t("Da sola"), "", g.quando === "solo", "t"], ["insieme", Ui.t("Insieme"), "", g.quando === "insieme", "t"], ["clic", Ui.t("A ogni clic"), "", g.quando === "clic", "t"]]; onScelto: v => g.quando = v }
        Grid {
            width: parent.width; columns: 3; spacing: 6
            Repeater {
                model: [["appare", Ui.t("Appare")], ["sale", Ui.t("Sale")], ["cresce", Ui.t("Cresce")], ["scopre", Ui.t("Si scopre")], ["vola", Ui.t("Arriva")], ["niente", Ui.t("Ferma")]]
                Rectangle {
                    id: a
                    required property var modelData
                    readonly property bool su: am.containsMouse
                    width: (parent.width - 12) / 3; height: 68; radius: Ui.rM; color: su ? Ui.hover : Ui.card; border.width: 1; border.color: su ? Ui.accent : Ui.line
                    Item {      // passandoci sopra, il quadratino fa vedere il movimento
                        id: s; property real k: 1; width: 34; height: 26; x: (parent.width - width) / 2; y: 12; clip: true
                        Rectangle { readonly property string e: a.modelData[0]; readonly property real gr: e === "cresce" ? 0.5 + 0.5 * s.k : 1; width: (e === "scopre" ? s.k : 1) * 30 * gr; height: 20 * gr; radius: Ui.rXs; x: e === "scopre" ? 2 : 17 - width / 2; y: 13 - height / 2 + (e === "sale" ? 8 : e === "vola" ? 26 : 0) * (1 - s.k); opacity: e === "scopre" || e === "vola" || e === "niente" ? 1 : s.k; color: e === "niente" ? Ui.alpha(Ui.ink, 0.22) : Ui.accent }
                        NumberAnimation on k { id: an; running: false; from: 0; to: 1; duration: 700; easing.type: Easing.OutCubic }
                    }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; y: 45; text: a.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                    Accessible.role: Accessible.Button; Accessible.name: a.modelData[1]
                    MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: if (a.modelData[0] !== "niente") an.restart(); onClicked: g.anima(a.modelData[0]) }
                }
            }
        }
        Text { visible: g.chi === "scelto" && !(Uff.oggetto.w > 0); width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Prima scegli un oggetto nella diapositiva."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota }
        Btn { text: Ui.t("Guarda"); icon: "play"; onClicked: g.app.proietta(Uff.parte) }
    }
    Sezione {
        visible: g.n === "presenta"; titolo: Ui.t("Passaggio alla diapositiva")
        Serie { voci: [["dissolvi", Ui.t("Sfuma"), "", g.cambio === "dissolvi", "t"], ["spingi", Ui.t("Spinge"), "", g.cambio === "spingi", "t"], ["scopri", Ui.t("Scopre"), "", g.cambio === "scopri", "t"], ["niente", Ui.t("Nessuno"), "", g.cambio === "niente", "t"]]; onScelto: v => { g.cambio = v; g.m("Cambio", [v, "0.8", "questa"]); } }
        Btn { text: Ui.t("Usa questo per tutte"); onClicked: g.m("Cambio", [g.cambio, "0.8", "tutte"]) }
    }

    // ── Fogli ──
    Sezione {
        visible: g.n === "fogli"; titolo: Ui.t("Quadro d'insieme")
        Rectangle {
            width: parent.width; height: 116; radius: Ui.rM; color: qf.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: qf.containsMouse ? Ui.accent : Ui.line
            Row { x: 14; y: 14; spacing: 6; Repeater { model: 4; Rectangle { required property int index; width: (qf.width - 46) / 4; height: 24; radius: Ui.rXs; color: index === 0 ? "#12348C" : Ui.alpha(Ui.accent, 0.16); Rectangle { x: 7; y: 9; width: parent.width * 0.5; height: 6; radius: 2; color: parent.index === 0 ? "white" : Ui.accent } } } }
            Row { x: 14; y: 46; height: 56; spacing: 8; Repeater { model: [0.95, 0.7, 0.56, 0.48, 0.36, 0.3, 0.22]; Rectangle { required property real modelData; anchors.bottom: parent.bottom; width: (qf.width - 76) / 7; height: 56 * modelData; radius: 3; color: Ui.accent } } }
            Accessible.role: Accessible.Button; Accessible.name: Ui.t("Crea il quadro d'insieme")
            MouseArea { id: qf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.quadro() }
        }
        Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Dalla tabella dove ti trovi: numeri chiave e grafico in un foglio nuovo, che si aggiorna da solo."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota }
        Btn { text: Ui.t("Aggiungi la riga dei totali"); icon: "plus"; onClicked: g.totali() }
    }
    Sezione {
        visible: g.n === "fogli"; titolo: Ui.t("Stili di cella")
        Grid {
            width: parent.width; columns: 2; spacing: 6
            Repeater {
                model: g.celle
                Rectangle {
                    id: ce
                    required property var modelData
                    readonly property var d: ({ titolo: ["white", "#12348C", 700, 17], testa: ["#12348C", "white", 700, 13], scrivi: ["#F8FBFF", "#0B5FD0", 500, 13], totale: ["#EDF4FD", "#12348C", 700, 13], chiave: ["#EDF4FD", "#12348C", 700, 17], altro: ["white", "#0E7A45", 500, 13], bene: ["#E4F5EC", "#0E7A45", 700, 13], male: ["#FDE8E6", "#B3261E", 700, 13], nota: ["white", "#5A6679", 500, 12] })[modelData[0]]
                    width: (parent.width - 6) / 2; height: 38; radius: Ui.rS; color: d[0]; border.width: cm.containsMouse ? 2 : 1; border.color: cm.containsMouse ? Ui.accent : Ui.line
                    Text { x: 11; width: parent.width - 18; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: ce.modelData[1]; color: ce.d[1]; font.family: ce.d[3] > 14 ? Ui.display : Ui.font; font.pixelSize: Math.min(15, ce.d[3]); font.weight: ce.d[2] }
                    Accessible.role: Accessible.Button; Accessible.name: ce.modelData[1]
                    MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.cella(ce.modelData[0]) }
                }
            }
        }
    }
    Sezione {
        visible: g.n === "fogli"; titolo: Ui.t("Fai parlare i numeri")
        Grid {
            width: parent.width; columns: 3; spacing: 6
            Repeater {
                model: g.segnali
                Rectangle {
                    id: se
                    required property var modelData
                    readonly property string k: modelData[0]
                    width: (parent.width - 12) / 3; height: 80; radius: Ui.rM; color: em.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: em.containsMouse ? Ui.accent : Ui.line
                    Column { x: (parent.width - 44) / 2; y: 11; spacing: 3
                        Repeater { model: [0.9, 0.55, 0.3]; Rectangle { required property real modelData; required property int index; width: se.k === "barre" ? 44 * modelData : 44; height: 9; radius: 2
                            color: se.k === "barre" ? "#A9CDFB" : se.k === "scala" ? ["#1F7CF0", "#8DBDF9", "#DCEAFD"][index] : se.k === "alti" ? (index === 0 ? "#7FD3A6" : Ui.alpha(Ui.ink, 0.09)) : se.k === "bassi" || se.k === "zero" ? (index === 2 ? "#F4A59E" : Ui.alpha(Ui.ink, 0.09)) : index !== 1 ? "#F4A59E" : Ui.alpha(Ui.ink, 0.09) } } }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; y: 54; width: parent.width - 6; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: se.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                    Accessible.role: Accessible.Button; Accessible.name: se.modelData[1]
                    MouseArea { id: em; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.segnale(se.k) }
                }
            }
        }
        Btn { text: Ui.t("Togli i colori automatici"); onClicked: g.segnale("togli") }
    }
}
