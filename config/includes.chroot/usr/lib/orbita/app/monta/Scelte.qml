import QtQuick
import "../ui"

// Poche scelte una accanto all'altra: [[valore, testo, simbolo?], …]
Flow {
    id: s
    property var voci: []
    property var valore
    property string nome: ""
    signal scelto(var v)
    width: parent ? parent.width : 0; spacing: 6
    Repeater { model: s.voci
        Rectangle {
            id: v
            required property var modelData
            readonly property bool on: s.valore === modelData[0]
            width: r.implicitWidth + 24; height: 32; radius: 11
            color: on ? Ui.accent : m.containsMouse ? Ui.hover : Ui.card; border.width: on ? 0 : 1; border.color: Ui.line
            Row { id: r; anchors.centerIn: parent; spacing: 6
                Ic { visible: !!v.modelData[2]; name: v.modelData[2] || ""; size: 15; color: v.on ? "white" : Ui.ink; anchors.verticalCenter: parent.verticalCenter }
                Text { text: v.modelData[1]; color: v.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } }
            Tasto { ruolo: Accessible.RadioButton; nome: (s.nome !== "" ? s.nome + ", " : "") + v.modelData[1]; acceso: v.on; onPremuto: s.scelto(v.modelData[0]) }
            MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.scelto(v.modelData[0]) }
        } }
}
