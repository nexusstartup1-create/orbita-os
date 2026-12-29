import QtQuick
import "../ui"

// Scelta fra poche cose, una accanto all'altra.  voci: [[valore, testo o "", simbolo, nome]]
Rectangle {
    id: s
    property var voci: []
    property var value
    signal scelto(var v)
    implicitHeight: 32; radius: 11; color: Ui.bg; border.width: 1; border.color: Ui.line
    Row {
        anchors.fill: parent; anchors.margins: 3
        Repeater { model: s.voci
            Rectangle {
                id: v
                required property var modelData
                readonly property bool on: s.value === modelData[0]
                width: (s.width - 6) / s.voci.length; height: parent.height; radius: 8; color: on ? Ui.accent : ma.containsMouse ? Ui.hover : "transparent"
                Simb { visible: !!v.modelData[2]; anchors.centerIn: parent; name: v.modelData[2] || "altro"; size: 20; color: v.on ? "white" : Ui.ink }
                Text { visible: !v.modelData[2]; anchors.centerIn: parent; width: parent.width - 6; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: v.modelData[1]; color: v.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
                Tasto { nome: v.modelData[3] || v.modelData[1]; ruolo: Accessible.RadioButton; acceso: v.on; onPremuto: s.scelto(v.modelData[0]) }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.scelto(v.modelData[0]) }
            }
        }
    }
}
