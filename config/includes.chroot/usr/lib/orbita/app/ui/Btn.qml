import QtQuick

Rectangle {
    id: b
    property string text
    property string icon: ""
    property bool main: false
    property bool danger: false
    property bool bianco: false              // sopra una testata colorata
    signal clicked()
    property alias tasto: ta
    implicitWidth: row.implicitWidth + 30; implicitHeight: 36
    radius: height / 2
    opacity: enabled ? 1 : 0.45
    color: danger ? Ui.danger : bianco ? (ma.containsMouse ? "#E9F1FF" : "white") : main ? (ma.containsMouse ? Qt.darker(Ui.accent, 1.08) : Ui.accent) : ma.containsMouse ? Ui.hover : Ui.card
    border.width: main || danger || bianco ? 0 : 1; border.color: Ui.line
    scale: ma.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 100 } }
    Row {
        id: row
        anchors.centerIn: parent; spacing: 8
        Ic { visible: b.icon !== ""; name: b.icon; size: 16; color: label.color; anchors.verticalCenter: parent.verticalCenter }
        Text { id: label; text: b.text; color: b.bianco ? "#0F2A66" : b.main || b.danger ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
    }
    Tasto { id: ta; anchors.margins: -2; chiaro: b.bianco; nome: b.text; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
