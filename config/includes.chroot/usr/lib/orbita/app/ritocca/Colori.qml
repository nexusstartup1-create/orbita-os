import QtQuick
import "../ui"

// I colori di Orbita in fila e, con l'ultimo, uno qualsiasi: si apre la tavolozza sopra
Row {
    id: c
    property color colore: "#FF7A1A"
    property var pronti: ["#FF7A1A", "#1F7CF0", "#EC4C4C", "#19B36B", "#FFC928", "#101828", "#FFFFFF"]
    property var nomi: [Ui.t("Arancio"), Ui.t("Blu"), Ui.t("Rosso"), Ui.t("Verde"), Ui.t("Giallo"), Ui.t("Nero"), Ui.t("Bianco")]
    property var tavolozza: null              // la Tavolozza della finestra
    signal scelto(color v)
    Repeater {
        model: c.pronti
        Item {
            id: p
            required property string modelData
            required property int index
            width: 28; height: 36
            Rectangle { anchors.centerIn: parent; width: 27; height: 27; radius: 14; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: Qt.colorEqual(c.colore, p.modelData) }
            Rectangle { id: t; anchors.centerIn: parent; width: 19; height: 19; radius: 10; color: p.modelData; border.width: 1; border.color: Ui.line; Tasto { anchors.margins: -4; nome: c.nomi[p.index]; acceso: Qt.colorEqual(c.colore, p.modelData); onPremuto: c.scelto(p.modelData) } }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: c.scelto(p.modelData) }
        }
    }
    Item {
        id: q
        readonly property bool suo: !c.pronti.some(x => Qt.colorEqual(x, c.colore))
        function apri() { const o = q.mapToItem(null, q.width / 2, 0); c.tavolozza.apri(o.x, o.y, c.colore, v => c.scelto(v)); }
        width: 30; height: 36
        Rectangle { anchors.centerIn: parent; width: 27; height: 27; radius: 14; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: q.suo }
        Rectangle { anchors.centerIn: parent; width: 19; height: 19; radius: 10; color: q.suo ? c.colore : Ui.bg; border.width: 1; border.color: Ui.line; Ic { visible: !q.suo; anchors.centerIn: parent; name: "plus"; size: 11; color: Ui.muted } Tasto { anchors.margins: -4; nome: Ui.t("Altro colore"); onPremuto: q.apri() } }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: q.apri() }
    }
}
