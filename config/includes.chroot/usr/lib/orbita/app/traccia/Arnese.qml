import QtQuick
import "../ui"

// Un pulsante con il simbolo; il nome esce dal lato libero (a destra per la colonna degli arnesi, sotto per gli altri)
Rectangle {
    id: b
    property string icon
    property string tip
    property string tasti: ""
    property bool on: false
    property bool lato: false
    property real grande: 20
    signal clicked()
    implicitWidth: 34; implicitHeight: 34; radius: 11
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.accent : ma.containsMouse && enabled ? Ui.hover : "transparent"
    Simb { anchors.centerIn: parent; name: b.icon; size: b.grande; color: b.on ? "white" : Ui.ink }
    Rectangle {
        visible: ma.containsMouse && conto.passato
        z: 60; y: b.lato ? (parent.height - height) / 2 : parent.height + 5
        x: b.lato ? parent.width + 8 : Math.max(-b.mapToItem(null, 0, 0).x + 6, Math.min((parent.width - width) / 2, (b.Window.width || 9999) - b.mapToItem(null, 0, 0).x - width - 6))
        width: t.implicitWidth + 20; height: 27; radius: 9; color: Ui.dark ? "#0B1019" : "#1C2430"
        Text { id: t; anchors.centerIn: parent; text: b.tip + (b.tasti ? "  " + b.tasti : ""); color: "white"; font.family: Ui.font; font.pixelSize: 12 }
    }
    Timer { id: conto; property bool passato: false; interval: 450; running: ma.containsMouse; onTriggered: passato = true }
    Tasto { nome: b.tip; acceso: b.on; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked(); onExited: conto.passato = false }
}
