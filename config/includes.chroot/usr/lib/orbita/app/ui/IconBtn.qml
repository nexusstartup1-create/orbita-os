import QtQuick

Rectangle {
    id: b
    property string icon
    property string tip: ""
    property bool on: false
    property color ink: Ui.ink
    property color over: Ui.hover
    signal clicked()
    implicitWidth: 36; implicitHeight: 36; radius: 11
    opacity: enabled ? 1 : 0.35
    color: on ? Ui.alpha(Ui.accent, 0.18) : ma.containsMouse && enabled ? over : "transparent"
    Ic { anchors.centerIn: parent; name: b.icon; size: 19; color: b.on ? Ui.accent : b.ink }
    Rectangle {
        visible: b.tip !== "" && ma.containsMouse && wait.done
        z: 50; y: parent.height + 6
        x: Math.max(-b.mapToItem(null, 0, 0).x + 6, Math.min((parent.width - width) / 2, (b.Window.width || 9999) - b.mapToItem(null, 0, 0).x - width - 6))
        width: t.implicitWidth + 18; height: 26; radius: 9; color: Ui.dark ? "#0B1019" : "#1C2430"
        Text { id: t; anchors.centerIn: parent; text: b.tip; color: "white"; font.family: Ui.font; font.pixelSize: 12 }
    }
    Timer { id: wait; property bool done: false; interval: 500; running: ma.containsMouse; onTriggered: done = true; onRunningChanged: if (!running && !ma.containsMouse) done = false }
    Tasto { nome: b.tip; chiaro: b.ink.hslLightness > 0.9 && !Ui.dark; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked(); onExited: wait.done = false }
}
