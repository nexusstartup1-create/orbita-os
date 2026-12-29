import QtQuick
import "../ui"

// La casella che apre una Tendina
Rectangle {
    id: s
    property string testo
    property string carattere: ""
    signal clicked()
    height: 36; radius: Ui.rS; color: ma.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
    Text { x: 12; width: parent.width - 34; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: s.testo; color: Ui.ink; font.family: s.carattere || Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
    Ic { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; name: "right"; rotation: 90; size: 13; color: Ui.muted }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.clicked() }
}
