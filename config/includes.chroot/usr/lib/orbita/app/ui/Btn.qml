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
    implicitWidth: row.implicitWidth + 30; implicitHeight: Ui.hNormale
    radius: height / 2
    opacity: enabled ? 1 : 0.45
    color: danger ? Ui.danger : bianco ? (ma.containsMouse ? Ui.sopraBianco : "white") : main ? (ma.containsMouse ? Qt.darker(Ui.accent, 1.08) : Ui.accent) : ma.containsMouse ? Ui.hover : Ui.card
    border.width: main || danger || bianco ? 0 : 1; border.color: Ui.line
    scale: ma.pressed ? Ui.premuto : 1
    Behavior on scale { NumberAnimation { duration: Ui.rapido } }
    Row {
        id: row
        anchors.centerIn: parent; spacing: 8
        Ic { visible: b.icon !== ""; name: b.icon; size: 16; color: label.color; anchors.verticalCenter: parent.verticalCenter }
        Text { id: label; text: b.text; color: b.bianco ? Ui.suBianco : b.main || b.danger ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
    }
    Tasto { id: ta; anchors.margins: -2; chiaro: b.bianco; nome: b.text; onPremuto: b.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
