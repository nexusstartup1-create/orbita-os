import QtQuick
import Orbita 1.0 as Tela
import "../ui"

// Luce e colore: i cursori lavorano su un livello di regolazione, la foto sotto non cambia mai
Flickable {
    id: p
    required property var foglio
    required property var menu
    readonly property var r: foglio.regolazioni
    readonly property var cur: r.curve || ({})
    property string canale: "t"
    contentHeight: col.height + 24; clip: true; boundsBehavior: Flickable.StopAtBounds
    component Titolo: Text { width: parent.width; topPadding: 4; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
    component Voce: Regolo { property string k; width: col.width; valore: p.r[k] || 0; onMossa: v => p.foglio.regola(k, v, true); onLasciata: v => p.foglio.regola(k, v, false) }
    // su che cosa si lavora: tutta la foto, una selezione, o una regolazione di prima
    function quali() {
        const v = p.foglio.livelli.filter(l => l.tipo === "regola").map(l => [l.nome, l.masc ? "" : "sun", () => p.foglio.scegli(l.id), false]);
        return v.concat(v.length ? [null] : [], [[Ui.t("Una regolazione in più"), "plus", () => p.nuova(), false]]);
    }
    signal nuova()
    Column {
        id: col
        x: 18; y: 14; width: p.width - 36; spacing: 11
        Item {
            width: parent.width; height: 40
            Og { width: 38; height: 38; nome: "sole" }
            Column { x: 48; width: parent.width - 84; anchors.verticalCenter: parent.verticalCenter
                Text { text: Ui.t("Luce e colore"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 17; font.weight: Font.Bold }
                Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: p.foglio.selezione ? Ui.t("Solo nella selezione") : p.foglio.dove !== "" && p.foglio.attivo.tipo === "regola" ? p.foglio.attivo.nome : Ui.t("Su tutta la foto"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
            Attrezzo { id: alt; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; sotto: true; icona: "livelli"; nome: Ui.t("Altre regolazioni"); onClicked: { const q = alt.mapToItem(p.menu, 0, 40); p.menu.show(q.x - 190, q.y, p.quali()); } }
        }
        Btn { width: parent.width; text: Ui.t("Migliora da sola"); icon: "sparkle"; onClicked: p.foglio.daSola() }
        Rectangle {
            width: parent.width; height: 150; radius: 14; color: Ui.dark ? "#141A25" : "#F1F6FC"; border.width: 1; border.color: Ui.line
            Tela.Grafico {
                id: g
                anchors.fill: parent; anchors.margins: 9; foglio: p.foglio; canale: p.canale
                colori: [p.canale === "t" ? Ui.accent : p.canale === "r" ? "#EC4C4C" : p.canale === "g" ? "#19B36B" : "#1F7CF0", Ui.line]
                property var pts: p.cur[p.canale] && p.cur[p.canale].length ? p.cur[p.canale] : [[0, 0], [1, 1]]
                punti: pts
                Accessible.role: Accessible.Graphic; Accessible.name: Ui.t("Curva")
                function dai(v, vivo) { const c = {}; for (const k of ["t", "r", "g", "b"]) if (p.cur[k]) c[k] = p.cur[k]; c[p.canale] = v; p.foglio.regola("curve", c, vivo); }
                MouseArea {
                    property int preso: -1
                    property var v: []
                    anchors.fill: parent; anchors.margins: -7; preventStealing: true; cursorShape: Qt.CrossCursor
                    function xy(m) { return [Math.max(0, Math.min(1, (m.x - 7) / g.width)), Math.max(0, Math.min(1, 1 - (m.y - 7) / g.height))]; }
                    onPressed: m => {
                        const q = xy(m); v = g.pts.map(z => [z[0], z[1]]); preso = v.findIndex(z => Math.hypot((z[0] - q[0]) * g.width, (z[1] - q[1]) * g.height) < 13);
                        if (preso < 0 && v.length < 12) { v.push(q); v.sort((a, b) => a[0] - b[0]); preso = v.findIndex(z => z === q); }
                    }
                    onPositionChanged: m => {
                        if (preso < 0) return;
                        const q = xy(m), a = preso > 0 ? v[preso - 1][0] + 0.02 : 0, z = preso < v.length - 1 ? v[preso + 1][0] - 0.02 : 1; v[preso] = [Math.max(a, Math.min(z, q[0])), q[1]]; g.dai(v, true);
                    }
                    // un punto trascinato fuori, o con un doppio clic, si toglie
                    onReleased: m => { if (preso < 0) return; if (preso > 0 && preso < v.length - 1 && (m.y < -24 || m.y > height + 24)) v.splice(preso, 1); preso = -1; g.dai(v, false); }
                    onDoubleClicked: m => { const q = xy(m), i = g.pts.findIndex(z => Math.hypot((z[0] - q[0]) * g.width, (z[1] - q[1]) * g.height) < 15); preso = -1; if (i > 0 && i < g.pts.length - 1) g.dai(g.pts.filter((_, k) => k !== i), false); }
                }
                Repeater { model: g.pts; Rectangle { required property var modelData; x: modelData[0] * g.width - 5; y: (1 - modelData[1]) * g.height - 5; width: 10; height: 10; radius: 5; color: "white"; border.width: 2.5; border.color: g.colori[0] } }
            }
        }
        Item {
            width: parent.width; height: 32
            Scelte { valore: p.canale; voci: [["t", Ui.t("Tutti")], ["r", Ui.t("R")], ["g", Ui.t("V")], ["b", Ui.t("B")]]; onScelta: v => p.canale = v }
            Attrezzo { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; icona: "undo"; nome: Ui.t("Curva dritta"); lato: 17; enabled: !!p.cur[p.canale]; onClicked: g.dai([], false) }
        }
        Titolo { text: Ui.t("Luce") }
        Voce { k: "luce"; nome: Ui.t("Luminosità") }
        Voce { k: "contrasto"; nome: Ui.t("Contrasto") }
        Voce { k: "ombre"; nome: Ui.t("Ombre") }
        Voce { k: "alteluci"; nome: Ui.t("Alte luci") }
        Titolo { text: Ui.t("Colore") }
        Voce { k: "calore"; nome: Ui.t("Temperatura") }
        Voce { k: "tinta"; nome: Ui.t("Tinta") }
        Voce { k: "saturazione"; nome: Ui.t("Saturazione"); enabled: !p.r.bn; opacity: enabled ? 1 : 0.4 }
        Item { property string title: Ui.t("Bianco e nero"); width: parent.width; height: 30
            Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Bianco e nero"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
            Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; on: !!p.r.bn; onToggled: v => p.foglio.regola("bn", v, false) } }
        Titolo { text: Ui.t("Dettaglio") }
        Voce { k: "nitidezza"; nome: Ui.t("Nitidezza"); da: 0 }
        Titolo { text: Ui.t("Inquadratura") }
        Regolo { width: parent.width; nome: Ui.t("Raddrizza"); da: -20; a: 20; cifre: 1; unita: "°"; valore: p.foglio.angolo; onMossa: v => p.foglio.raddrizza(v, true); onLasciata: v => p.foglio.raddrizza(v, false) }
        Btn { visible: p.foglio.ritagliata; width: parent.width; text: Ui.t("Togli il ritaglio"); onClicked: p.foglio.tuttaLaFoto() }
        Btn { width: parent.width; text: Ui.t("Azzera le regolazioni"); enabled: p.foglio.dove !== ""; onClicked: p.foglio.azzera() }
    }
}
