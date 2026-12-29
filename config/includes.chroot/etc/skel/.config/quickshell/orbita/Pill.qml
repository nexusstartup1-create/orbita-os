import QtQuick

// Pulsante: cambia forma quando lo premi o quando è attivo (tema chiaro)
Rectangle {
    id: b
    property string glyph: ""
    property string text: ""
    property bool active: false
    property real h: 42
    property color bg: active ? Theme.accent : Theme.surface800
    property color fg: active ? Theme.inkOnAccent : Theme.ink
    signal clicked()

    implicitHeight: h
    implicitWidth: text === "" ? h : row.implicitWidth + 32
    radius: (ma.pressed || active) ? 14 : h / 2
    color: ma.containsMouse && !active ? Qt.darker(bg, 1.06) : bg
    Behavior on radius { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.2 } }
    Behavior on color { ColorAnimation { duration: Theme.medio } }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 10
        Glyph { visible: b.glyph !== ""; path: b.glyph; color: b.fg; size: 18; stroke: 2.2; anchors.verticalCenter: parent.verticalCenter }
        Text {
            visible: b.text !== ""
            text: b.text
            color: b.fg
            font.family: Theme.fontUi
            font.pixelSize: Theme.tTesto
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
