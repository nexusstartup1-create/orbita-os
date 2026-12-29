import QtQuick
import "../ui"

// Una scelta grande in una scheda: nome sopra, che cosa succede sotto
Rectangle {
    id: s
    property string icona
    property string nome
    property string spiega: ""
    property bool forte: false
    property alias tasto: ta
    signal scelta()
    width: parent ? parent.width : 300; height: Math.max(58, t.implicitHeight + 22); radius: 16
    opacity: enabled ? 1 : .45
    color: forte ? (ma.containsMouse ? Qt.darker(Ui.accent, 1.08) : Ui.accent) : ma.containsMouse ? Ui.hover : Ui.bg
    border.width: forte ? 0 : 1; border.color: Ui.line
    Ic { x: 18; anchors.verticalCenter: parent.verticalCenter; name: s.icona; size: 20; color: s.forte ? "white" : Ui.accent }
    Column {
        id: t
        x: 54; width: parent.width - 70; anchors.verticalCenter: parent.verticalCenter; spacing: 2
        Text { width: parent.width; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; textFormat: Text.PlainText; text: s.nome; color: s.forte ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
        Text { visible: text !== ""; width: parent.width; horizontalAlignment: Text.AlignLeft; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; textFormat: Text.PlainText; text: s.spiega; color: s.forte ? "white" : Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
    }
    Tasto { id: ta; anchors.margins: -2; nome: s.nome; spiega: s.spiega; onPremuto: s.scelta() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.scelta() }
}
