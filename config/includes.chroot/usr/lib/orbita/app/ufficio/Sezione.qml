import QtQuick
import "../ui"

// Un pezzo del pannello di destra
Column {
    property string titolo: ""
    default property alias dentro: c.data
    width: parent ? parent.width : 0; spacing: 9
    Text { visible: parent.titolo !== ""; text: parent.titolo; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
    Column { id: c; width: parent.width; spacing: 9 }
}
