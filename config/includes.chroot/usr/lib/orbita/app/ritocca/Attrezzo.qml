import QtQuick
import "../ui"

// Un attrezzo della barra: simbolo, e il nome che compare sopra (o sotto) quando ci si passa
Rectangle {
    id: b
    property string nome
    property string icona
    property string tasto: ""                 // la lettera che lo sceglie
    property bool on: false
    property bool sotto: false
    property bool pericolo: false
    property real lato: 20
    property real gira: 0
    property bool specchio: false
    signal clicked()
    implicitWidth: 36; implicitHeight: 36; radius: 11
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.alpha(Ui.accent, 0.18) : ma.containsMouse && enabled ? Ui.hover : "transparent"
    Segno { anchors.centerIn: parent; transform: Scale { xScale: b.specchio ? -1 : 1; origin.x: b.lato / 2 } nome: b.icona; lato: b.lato; rotation: b.gira; colore: b.on ? Ui.accent : b.pericolo ? Ui.danger : Ui.ink }
    Rectangle {
        visible: b.nome !== "" && ma.containsMouse && aspetta.fatto
        z: 50; y: b.sotto ? parent.height + 6 : -height - 10; width: t.implicitWidth + 20; height: 27; radius: 10; color: Ui.dark ? "#0B1019" : "#1C2430"
        x: Math.max(-b.mapToItem(null, 0, 0).x + 6, Math.min((parent.width - width) / 2, (b.Window.width || 9999) - b.mapToItem(null, 0, 0).x - width - 6))
        Text { id: t; anchors.centerIn: parent; text: b.nome + (b.tasto !== "" ? "  " + b.tasto : ""); color: "white"; font.family: Ui.font; font.pixelSize: 12 }
    }
    Timer { id: aspetta; property bool fatto: false; interval: 250; running: ma.containsMouse; onTriggered: fatto = true; onRunningChanged: if (!running && !ma.containsMouse) fatto = false }
    Tasto { nome: b.nome; acceso: b.on; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked(); onExited: aspetta.fatto = false }
}
