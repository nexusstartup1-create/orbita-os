import QtQuick

// Pulsante della finestra Tor
Rectangle {
    id: b
    property string label
    property bool primary: false
    signal clicked
    width: t.implicitWidth + 34; height: 40; radius: height / 2
    color: primary ? (ma.pressed ? "#1C63D8" : ma.containsMouse ? "#4B9BFF" : "#2F86FF") : Qt.rgba(1, 1, 1, ma.pressed ? 0.24 : ma.containsMouse ? 0.19 : 0.12)
    Behavior on color { ColorAnimation { duration: P.breve } }
    Text { id: t; anchors.centerIn: parent; text: b.label; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: "white" }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
