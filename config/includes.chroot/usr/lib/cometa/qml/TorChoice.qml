import QtQuick

// Una scelta con titolo e spiegazione (livelli, ponti)
Rectangle {
    id: c
    property string title
    property string sub
    property bool on: false
    signal clicked
    width: parent ? parent.width : 300; height: tx.height + 20; radius: P.rM
    color: on ? Qt.rgba(0.24, 0.57, 1, 0.26) : ma.containsMouse ? Qt.rgba(1, 1, 1, 0.09) : "transparent"
    border.width: on ? 1.5 : 0; border.color: "#5AA6FF"
    Rectangle { x: 14; anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18; radius: height / 2; color: "transparent"; border.width: 2; border.color: c.on ? "#7CC8FF" : Qt.rgba(1, 1, 1, 0.4)
        Rectangle { visible: c.on; anchors.centerIn: parent; width: 8; height: 8; radius: height / 2; color: "#7CC8FF" } }
    Column {
        id: tx
        x: 44; width: parent.width - 58; anchors.verticalCenter: parent.verticalCenter; spacing: 1
        Text { text: c.title; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Bold; color: "white" }
        Text { width: parent.width; wrapMode: Text.WordWrap; text: c.sub; font.family: P.ui; font.pixelSize: P.tNota; color: Qt.rgba(1, 1, 1, 0.7) }
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.clicked() }
}
