import QtQuick
import "../ui"

// Fila di colori:  scelto(colore) con "" = nessuno
Row {
    id: r
    property var colori: ["#131A26", "#4B5668", "#1F7CF0", "#12348C", "#14995A", "#FF8A2A", "#EC4C4C", "#7652F0"]
    property bool nessuno: false
    property int ora: -2                   // quello di adesso, come numero
    signal scelto(string c)
    function num(c) { return parseInt(c.slice(1), 16); }
    readonly property int quanti: colori.length + (nessuno ? 1 : 0)
    width: parent ? parent.width : 220; height: 26
    spacing: quanti > 1 ? (width - quanti * 23) / (quanti - 1) : 0
    Repeater {
        model: (r.nessuno ? [""] : []).concat(r.colori)
        Item {
            id: c
            required property string modelData
            readonly property bool on: modelData === "" ? r.ora === -1 : r.num(modelData) === r.ora
            width: 23; height: 26
            Rectangle { anchors.centerIn: parent; width: 26; height: 26; radius: height / 2; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: c.on }
            Rectangle { anchors.centerIn: parent; width: 19; height: 19; radius: height / 2; color: c.modelData === "" ? Ui.card : c.modelData; border.width: 1; border.color: Ui.dark ? Qt.rgba(1, 1, 1, 0.18) : Qt.rgba(0.05, 0.15, 0.3, 0.16); scale: ma.containsMouse ? 1.14 : 1; Behavior on scale { NumberAnimation { duration: Ui.rapido } }
                Rectangle { visible: c.modelData === ""; anchors.centerIn: parent; width: 17; height: 2; rotation: -45; color: Ui.danger; radius: height / 2 } }
            MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: r.scelto(c.modelData) }
        }
    }
}
