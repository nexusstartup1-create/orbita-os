import QtQuick
import "../ui"

// Una scheda sopra la finestra, con quello che serve dentro:  Riquadro { titolo: "…"; Btn {…} }
Rectangle {
    id: r
    property string titolo
    property string testo: ""
    property real larga: 420
    property Item primo: null               // chi prende il fuoco
    property Item da: null
    default property alias dentro: col.data
    signal chiuso()
    anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    Accessible.role: Accessible.Dialog; Accessible.name: titolo; Accessible.description: testo
    function apri() { if (!visible) da = Window.activeFocusItem; visible = true; if (primo) primo.forceActiveFocus(); else tasti.forceActiveFocus(); }
    function chiudi() { if (!visible) return; visible = false; if (da) da.forceActiveFocus(); da = null; chiuso(); }
    Keys.onEscapePressed: chiudi()
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: {} }
    Item { id: tasti; focus: true }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(r.larga, parent.width - 32); height: Math.min(col.implicitHeight + 44, parent.height - 24); radius: 24
        color: Ui.card; border.width: 1; border.color: Ui.line
        Flickable {
            anchors.fill: parent; anchors.margins: 22; contentHeight: col.implicitHeight; clip: contentHeight > height; boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height
            Column {
                id: col
                width: parent.width; spacing: 14
                Text { width: parent.width; horizontalAlignment: Text.AlignLeft; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: r.titolo; color: Ui.ink; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold }
                Text { visible: text !== ""; width: parent.width; horizontalAlignment: Text.AlignLeft; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: r.testo; color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
            }
        }
    }
}
