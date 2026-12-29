import QtQuick
import "../ui"

// Pulsantini uniti in una fila:  voci: [[nome, simbolo o lettera, suggerimento, acceso, stile], …]   stile: b i u s per le lettere
Rectangle {
    id: r
    property var voci: []
    signal scelto(string nome)
    width: parent ? parent.width : 200; height: 36; radius: Ui.rS
    color: Ui.side
    Row {
        anchors.fill: parent; anchors.margins: 3
        Repeater {
            model: r.voci
            Rectangle {
                id: v
                required property var modelData
                readonly property string stile: modelData[4] || ""
                width: (r.width - 6) / Math.max(1, r.voci.length); height: 30; radius: Ui.rS
                color: modelData[3] ? Ui.card : ma.containsMouse ? Ui.alpha(Ui.card, 0.55) : "transparent"
                border.width: modelData[3] ? 1 : 0; border.color: Ui.line
                Text { visible: v.stile !== ""; anchors.centerIn: parent; text: v.modelData[1]; color: v.modelData[3] ? Ui.accent : Ui.ink; font.family: Ui.font; font.pixelSize: v.stile === "t" ? 12 : 15; font.weight: v.stile === "b" || v.stile === "t" ? Font.Bold : Font.Medium; font.italic: v.stile === "i"; font.underline: v.stile === "u"; font.strikeout: v.stile === "s" }
                Segno { visible: v.stile === ""; anchors.centerIn: parent; name: v.stile === "" ? v.modelData[1] : ""; size: 17; color: v.modelData[3] ? Ui.accent : Ui.ink }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: r.scelto(v.modelData[0]) }
                Fumetto { testo: v.modelData[2] || ""; sopra: ma.containsMouse; z: 60; y: -30 }
            }
        }
    }
}
