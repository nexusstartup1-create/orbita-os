import QtQuick

// Pulsante a pillola dei pannelli: normale, "accent" (azzurro), "main" (blu pieno) o "danger" (rosso)
Rectangle {
    id: b
    property string text
    property bool danger: false
    property bool accent: false
    property bool main: false
    signal clicked()
    Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: clicked()
    width: label.implicitWidth + 28
    height: Theme.hNormale
    radius: height / 2
    opacity: enabled ? 1 : 0.5
    color: danger ? (ma.containsMouse ? Qt.darker(Theme.danger, 1.08) : Theme.danger)
         : main ? (ma.containsMouse ? Qt.darker(Theme.accent, 1.08) : Theme.accent)
         : accent ? Theme.alpha(Theme.accent, ma.containsMouse ? 0.24 : 0.14)
         : (ma.containsMouse ? Theme.surface700 : Theme.space950)
    border.width: danger || accent || main ? 0 : 1
    border.color: Theme.line
    scale: ma.pressed ? Theme.premuto : 1
    Behavior on scale { NumberAnimation { duration: Theme.rapido } }
    Text {
        id: label
        anchors.centerIn: parent
        text: b.text
        color: b.danger || b.main ? "white" : b.accent ? (Theme.dark ? Theme.accentSoft : Theme.accent) : Theme.ink
        font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
    }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
