import QtQuick

Rectangle {
    id: b
    property string icon
    property string tip: ""
    property bool on: false
    property color ink: Ui.ink
    property color over: Ui.hover
    signal clicked()
    implicitWidth: Ui.hNormale; implicitHeight: Ui.hNormale; radius: Ui.rS
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.scelta : ma.containsMouse && enabled ? over : "transparent"
    Ic { anchors.centerIn: parent; name: b.icon; size: 19; color: b.on ? Ui.accent : b.ink }
    Fumetto { testo: b.tip; sopra: ma.containsMouse }
    Tasto { nome: b.tip; chiaro: b.ink.hslLightness > 0.9 && !Ui.dark; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
