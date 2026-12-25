import QtQuick

// Interruttore. Non cambia da solo: chi lo usa aggiorna "on" quando la scelta è arrivata davvero
Rectangle {
    id: t
    property bool on: false
    signal toggled(bool want)
    implicitWidth: 46; implicitHeight: 28; radius: 14
    opacity: enabled ? 1 : 0.45
    color: on ? Ui.accent : Ui.dark ? "#3A465B" : "#C6D0DD"
    Behavior on color { ColorAnimation { duration: 160 } }
    Rectangle { y: 3; x: t.on ? parent.width - width - 3 : 3; width: 22; height: 22; radius: 11; color: "white"; Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } } }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: t.toggled(!t.on) }
}
