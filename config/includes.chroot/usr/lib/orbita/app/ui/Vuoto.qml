import QtQuick

// Quando non c'è niente da mostrare: un oggetto, cosa succede e, sotto, cosa si può fare (i pulsanti si mettono dentro)
Column {
    id: v
    property string oggetto: ""
    property string titolo: ""
    property string sotto: ""
    property real grande: 180
    property bool su: false
    default property alias dentro: sott.data
    width: Math.min(420, (parent ? parent.width : 460) - 40); spacing: 8
    Og { visible: v.oggetto !== ""; anchors.horizontalCenter: parent.horizontalCenter; width: v.grande; height: v.grande; nome: v.oggetto; su: v.su }
    Text { visible: v.titolo !== ""; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: v.titolo; color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
    Text { visible: v.sotto !== ""; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: v.sotto; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tTesto }
    Row { id: sott; anchors.horizontalCenter: parent.horizontalCenter; topPadding: 8; spacing: 8; visible: children.length > 0 }
}
