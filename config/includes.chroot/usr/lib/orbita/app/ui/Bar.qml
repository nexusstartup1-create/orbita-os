import QtQuick

// Cursore da 0 a 1 (o da "from" a "to"): moved mentre si trascina, released alla fine
Item {
    id: b
    property real value: 0
    property real from: 0
    property real to: 1
    property bool centered: false                  // si riempie dal centro (velocità del mouse)
    readonly property real live: ma.pressed ? hand : value
    property real hand: 0
    readonly property real k: Math.max(0, Math.min(1, (live - from) / (to - from)))
    signal moved(real v)
    signal released(real v)
    implicitWidth: 220; implicitHeight: 28
    function at(x) { return from + Math.max(0, Math.min(1, (x - 11) / (width - 22))) * (to - from); }
    Rectangle { y: 11; width: parent.width; height: 6; radius: height / 2; color: Ui.binario }
    Rectangle { readonly property real c: b.centered ? 0.5 : 0; y: 11; height: 6; radius: height / 2; color: Ui.accent; x: 11 * (b.centered ? 1 : 0) + Math.min(b.k, c) * (b.width - 22); width: Math.abs(b.k - c) * (b.width - 22) + (b.centered ? 0 : 11) }
    Rectangle { x: b.k * (b.width - 22); y: 3; width: 22; height: 22; radius: height / 2; color: "white"; border.width: 1; border.color: Qt.rgba(0.07, 0.15, 0.3, 0.18); scale: ma.pressed ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: Ui.rapido } } }
    MouseArea {
        id: ma
        anchors.fill: parent; preventStealing: true; cursorShape: Qt.PointingHandCursor
        onPressed: m => { b.hand = b.at(m.x); b.moved(b.hand); }
        onPositionChanged: m => { if (pressed) { b.hand = b.at(m.x); b.moved(b.hand); } }
        onReleased: { b.value = b.hand; b.released(b.hand); }
    }
}
