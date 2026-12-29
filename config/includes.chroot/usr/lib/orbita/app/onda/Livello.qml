import QtQuick
import "../ui"

// Quanto suona forte, sinistra e destra, da -60 a 0 dB.  Il numero è il punto più alto: rosso se ha passato lo zero, un clic lo azzera
Item {
    id: l
    property bool uno: false                      // un canale solo (il microfono)
    implicitWidth: 230; implicitHeight: 34
    readonly property var v: Ond.livello
    function k(d) { return Math.max(0, Math.min(1, (d + 60) / 60)); }
    Accessible.role: Accessible.Indicator; Accessible.name: Ui.t("Livello") + ", " + Math.round(v[2]) + " dB"
    Column {
        y: l.uno ? 6 : 3; width: parent.width - 52; spacing: 4
        Repeater { model: l.uno ? 1 : 2
            Rectangle { id: b; required property int index; width: parent.width; height: l.uno ? 14 : 8; radius: height / 2; color: Ui.binario; clip: true
                readonly property real d: l.v[index]
                Rectangle { height: parent.height; radius: height / 2; width: parent.width * l.k(b.d); color: b.d > -1 ? Ui.danger : b.d > -9 ? Ui.sole : Ui.bene } } }
    }
    Row { y: 23; width: parent.width - 52; visible: !l.uno
        Repeater { model: ["-60", "-40", "-20", "0"]
            Text { required property string modelData; required property int index; width: index < 3 ? parent.width / 3 - (index === 2 ? 6 : 0) : 6; text: modelData; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tMini } } }
    Rectangle { anchors.right: parent.right; y: 1; width: 46; height: 22; radius: Ui.rXs; readonly property bool rosso: l.v[2] > 0; color: rosso ? Ui.danger : "transparent"
        Text { anchors.centerIn: parent; text: l.v[2] <= -100 ? "–" : l.v[2].toFixed(1).replace(".", Ui.loc.decimalPoint); color: parent.rosso ? "white" : Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Ond.scordaPicco() } }
}
