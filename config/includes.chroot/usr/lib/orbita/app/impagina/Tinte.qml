import QtQuick
import "../ui"

// I colori del documento: un clic li usa, il tasto destro li cambia (e cambiano dappertutto)
Flow {
    id: t
    property string ora: ""                // il colore di adesso: un nome di quelli del documento oppure un codice
    property bool senza: true
    property var scelta                    // il selettore (Colore) della finestra
    property var menu
    property string nome: ""
    signal preso(string c)
    readonly property var colori: Imp.doc.colori || []
    readonly property var tutti: (senza ? [{ id: "", n: Ui.t("Nessun colore"), c: "" }] : []).concat(colori, ora.startsWith("#") ? [{ id: ora, n: ora, c: ora }] : [])
    spacing: 6
    Repeater {
        model: t.tutti
        Rectangle {
            id: q
            required property var modelData
            readonly property bool qui: modelData.id === t.ora
            width: 28; height: 28; radius: 14; color: "transparent"; border.width: qui ? 2 : 0; border.color: Ui.accent
            Rectangle { anchors.centerIn: parent; width: 22; height: 22; radius: 11; color: q.modelData.c || Ui.bg; border.width: 1; border.color: Ui.dark ? Qt.rgba(1, 1, 1, 0.22) : Qt.rgba(0, 0.05, 0.15, 0.16); clip: true
                Rectangle { visible: q.modelData.c === ""; anchors.centerIn: parent; width: 2; height: 22; rotation: 45; color: Ui.danger; antialiasing: true } }
            Tasto { nome: (t.nome !== "" ? t.nome + ": " : "") + Ui.t(q.modelData.n); acceso: q.qui; onPremuto: t.preso(q.modelData.id) }
            MouseArea {
                anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor
                onClicked: m => {
                    const d = q.modelData;
                    if (m.button === Qt.LeftButton) { t.preso(d.id); return; }
                    if (d.id === "" || d.id.startsWith("#")) return;
                    const p = q.mapToItem(null, 0, 32);
                    t.menu.show(p.x, p.y, [[Ui.t("Cambia questo colore"), "brush", () => t.scelta.apri(d.c, p.x, p.y, c => Imp.cambiaColore(d.id, c))], [Ui.t("Togli dai colori del documento"), "trash", () => Imp.togliColore(d.id), true]]);
                }
            }
        }
    }
    Rectangle {
        width: 28; height: 28; radius: 14; color: pm.containsMouse ? Ui.hover : "transparent"; border.width: 1; border.color: Ui.line
        Ic { anchors.centerIn: parent; name: "plus"; size: 14; color: Ui.muted }
        function apri() { const p = mapToItem(null, 0, 34), v = t.tutti.find(x => x.id === t.ora); t.scelta.apri(v && v.c || "", p.x - 120, p.y, c => t.preso(Imp.colore(c))); }
        Tasto { nome: Ui.t("Colore nuovo"); onPremuto: parent.apri() }
        MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.apri() }
    }
}
