import QtQuick
import "../ui"

// Un pulsante con il solo simbolo; il nome compare fermandosi sopra
Rectangle {
    id: b
    property string icon
    property string tip: ""
    property bool on: false
    property bool sopra: false             // il nome si apre verso l'alto (in fondo alla finestra)
    signal clicked()
    implicitWidth: 36; implicitHeight: 36; radius: 11
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.accent : ma.containsMouse && enabled ? Ui.hover : "transparent"
    Segno { anchors.centerIn: parent; name: b.icon; size: Math.min(19, b.width - 14); color: b.on ? "white" : Ui.ink }
    Rectangle {
        visible: b.tip !== "" && ma.containsMouse && fermo.fatto
        z: 50; y: b.sopra ? -height - 6 : b.height + 6
        x: Math.max(-b.mapToItem(null, 0, 0).x + 6, Math.min((b.width - width) / 2, (b.Window.width || 9999) - b.mapToItem(null, 0, 0).x - width - 6))
        width: t.implicitWidth + 18; height: 26; radius: 9; color: Ui.dark ? "#0B1019" : "#1C2430"
        Text { id: t; anchors.centerIn: parent; text: b.tip; color: "white"; font.family: Ui.font; font.pixelSize: 12 }
    }
    Timer { id: fermo; property bool fatto: false; interval: 450; running: ma.containsMouse; onTriggered: fatto = true; onRunningChanged: if (!running && !ma.containsMouse) fatto = false }
    Tasto { nome: b.tip; acceso: b.on; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked(); onExited: fermo.fatto = false }
}
