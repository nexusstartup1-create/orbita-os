import QtQuick
import "../ui"

// Pulsante che sta sulla testata colorata: chiaro e trasparente, oppure pieno per la cosa principale
Rectangle {
    id: b
    property string icon: ""
    property string text: ""
    property string tip: ""
    property bool pieno: false
    property bool on: false
    property bool specchio: false
    readonly property color tinta: pieno || on ? (Ui.dark ? Ui.fam.t1 : Ui.accent) : "white"
    signal clicked()
    implicitWidth: text === "" ? 36 : r.implicitWidth + 28; implicitHeight: 36; radius: 12
    opacity: enabled ? 1 : 0.45
    color: pieno || on ? (ma.containsMouse ? "#F1F5FB" : "white") : Qt.rgba(1, 1, 1, ma.containsMouse ? 0.26 : text === "" ? 0 : 0.15)
    scale: ma.pressed ? 0.95 : 1
    Behavior on scale { NumberAnimation { duration: 90 } } Behavior on color { ColorAnimation { duration: 100 } }
    Row { id: r; anchors.centerIn: parent; spacing: 8
        Segno { visible: b.icon !== ""; anchors.verticalCenter: parent.verticalCenter; name: b.icon; size: b.text === "" ? 19 : 17; color: b.tinta; transform: Scale { xScale: b.specchio ? -1 : 1; origin.x: 9.5 } }
        Text { visible: b.text !== ""; anchors.verticalCenter: parent.verticalCenter; text: b.text; color: b.tinta; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold } }
    Rectangle { visible: b.tip !== "" && ma.containsMouse && w.fatto; z: 50; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height + 7; width: s.implicitWidth + 18; height: 26; radius: 9; color: Ui.dark ? "#0B1019" : "#1C2430"; Text { id: s; anchors.centerIn: parent; text: b.tip; color: "white"; font.family: Ui.font; font.pixelSize: 12 } }
    Timer { id: w; property bool fatto: false; interval: 500; running: ma.containsMouse; onTriggered: fatto = true; onRunningChanged: if (!ma.containsMouse) fatto = false }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
