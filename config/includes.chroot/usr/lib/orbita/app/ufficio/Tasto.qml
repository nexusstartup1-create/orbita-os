import QtQuick
import "../ui"

// Pulsante della barra degli strumenti: simbolo con il nome sotto. "forte" = la cosa che si fa più spesso
Rectangle {
    id: b
    property string icon
    property string text
    property bool corto: false      // poco posto: solo il simbolo
    property bool on: false
    property bool forte: false
    signal clicked()
    implicitWidth: corto ? 42 : Math.max(60, t.implicitWidth + 18); implicitHeight: 50; radius: Ui.rM
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.alpha(Ui.accent, 0.16) : ma.containsMouse && enabled ? Ui.hover : "transparent"
    scale: ma.pressed ? Ui.premuto : 1
    Behavior on scale { NumberAnimation { duration: Ui.rapido } }
    Behavior on color { ColorAnimation { duration: Ui.rapido } }
    Rectangle { visible: b.forte; anchors.centerIn: s; width: 28; height: 24; radius: Ui.rS; color: Ui.accent }
    Segno { id: s; anchors.horizontalCenter: parent.horizontalCenter; y: (b.corto ? 14 : 6) + (b.forte ? 2.5 : 0); name: b.icon; size: b.forte ? 17 : 22; duo: !b.forte; color: b.forte ? "white" : b.on ? Ui.accent : Ui.ink }
    Text { id: t; visible: !b.corto; anchors.horizontalCenter: parent.horizontalCenter; y: 31; text: b.text; color: b.on || b.forte ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Bold }
    Fumetto { testo: b.text; sopra: b.corto && ma.containsMouse; sotto: 9 }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
