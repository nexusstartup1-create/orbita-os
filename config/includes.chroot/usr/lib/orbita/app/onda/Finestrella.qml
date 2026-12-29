import QtQuick
import "../ui"

// Il foglio al centro, sopra l'app: titolo e contenuto.  Esc chiude
Rectangle {
    id: f
    property string titolo
    property real larga: 460
    default property alias dentro: col.data
    function apri() { visible = true; fuoco.forceActiveFocus(); }
    function via() { visible = false; win.allaTela(); }
    anchors.fill: parent; visible: false; z: 80; color: Ui.velo
    Accessible.role: Accessible.Dialog; Accessible.name: titolo
    Keys.onEscapePressed: via()
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    Item { id: fuoco }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(f.larga, parent.width - 40); height: col.implicitHeight + 48; radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line
        Column { id: col; x: 24; y: 24; width: parent.width - 48; spacing: 16
            Text { width: parent.width; wrapMode: Text.Wrap; text: f.titolo; color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold } }
    }
}
