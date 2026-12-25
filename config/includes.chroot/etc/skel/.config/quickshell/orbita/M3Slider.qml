import QtQuick

// Cursore Material 3 Expressive: traccia spessa, maniglia a barra
Item {
    id: s
    property real value: 0.5
    property string glyph: ""
    signal moved(real v)

    implicitHeight: 44

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Theme.sc3
        clip: true

        Rectangle {
            width: Math.max(parent.height, parent.width * s.value)
            height: parent.height
            radius: parent.height / 2
            color: Theme.p
        }
    }
    Rectangle {
        x: Math.max(parent.height, parent.width * s.value) + 4
        y: 6
        width: 4
        height: parent.height - 12
        radius: 2
        color: Theme.p
    }
    Glyph { visible: s.glyph !== ""; path: s.glyph; color: Theme.onp; size: 20; stroke: 2.2; x: 14; anchors.verticalCenter: parent.verticalCenter }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        function upd(mx) { const v = Math.max(0, Math.min(1, mx / width)); s.value = v; s.moved(v); }
        onPressed: m => upd(m.x)
        onPositionChanged: m => { if (pressed) upd(m.x); }
    }
}
