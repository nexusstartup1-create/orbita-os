import QtQuick

// La testata delle app: il cielo di Orbita e un oggetto 3D al centro delle sue orbite
Cielo {
    id: s
    property string oggetto: ""
    property string titolo: ""
    property string sotto: ""
    property real grande: height * 0.84            // l'oggetto
    default property alias dentro: col.data
    height: 156; radius: Ui.rXl; sdraiato: true
    cx: width - 34 - grande / 2; cy: height * 0.5; passo: grande * 0.62
    Og { nome: s.oggetto; width: s.grande; height: width; anchors.right: parent.right; anchors.rightMargin: 34; anchors.verticalCenter: parent.verticalCenter }
    Column {
        id: col
        x: 28; width: parent.width - s.grande - 76; anchors.verticalCenter: parent.verticalCenter; spacing: 5
        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; text: s.titolo; visible: text !== ""; elide: Text.ElideRight; textFormat: Text.PlainText; color: "white"; font.family: Ui.display; font.pixelSize: Ui.tTestata; font.weight: Font.Bold }
        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; text: s.sotto; visible: text !== ""; elide: Text.ElideRight; textFormat: Text.PlainText; color: Qt.rgba(1, 1, 1, 0.9); font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
    }
}
