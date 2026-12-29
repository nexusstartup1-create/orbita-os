import QtQuick
import "../ui"

// Poche scelte in fila, una accesa.  voci: [[valore, testo, simbolo], …]   (testo o simbolo; il nome serve sempre)
Rectangle {
    id: s
    property var voci: []
    property var valore
    property bool stretta: false              // solo simboli
    signal scelta(var v)
    implicitWidth: fila.implicitWidth + 6; implicitHeight: 32; radius: 12; color: Ui.dark ? "#141A25" : "#E7EEF7"
    Row {
        id: fila
        x: 3; y: 3
        Repeater {
            model: s.voci
            Rectangle {
                id: v
                required property var modelData
                readonly property bool acceso: s.valore === modelData[0]
                width: s.stretta ? 32 : t.implicitWidth + 20; height: s.implicitHeight - 6; radius: 9; color: acceso ? Ui.card : "transparent"
                Text { id: t; visible: !s.stretta; anchors.centerIn: parent; text: v.modelData[1]; color: v.acceso ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                Segno { visible: s.stretta; anchors.centerIn: parent; nome: v.modelData[2] || ""; lato: 17; colore: v.acceso ? Ui.accent : Ui.muted }
                Tasto { ruolo: Accessible.RadioButton; nome: v.modelData[1]; acceso: v.acceso; onPremuto: s.scelta(v.modelData[0]) }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: s.scelta(v.modelData[0]) }
            }
        }
    }
}
