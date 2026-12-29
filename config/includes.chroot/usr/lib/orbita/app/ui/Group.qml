import QtQuick

// Riquadro con delle righe (Line) una sotto l'altra
Column {
    id: g
    property string title: ""
    property string note: ""
    default property alias content: col.data
    width: parent ? parent.width : 0
    spacing: 8
    Text { visible: g.title !== ""; x: 4; text: g.title; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
    Rectangle {
        width: parent.width; height: col.implicitHeight; radius: Ui.rL
        color: Ui.card; border.width: 1; border.color: Ui.line
        Column { id: col; width: parent.width }
    }
    Text { horizontalAlignment: Text.AlignLeft; visible: g.note !== ""; x: 4; width: parent.width - 8; wrapMode: Text.Wrap; text: g.note; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; lineHeight: 1.15 }
}
