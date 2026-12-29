import QtQuick
import "../ui"

// Un numero con il suo nome: si scrive, si gira la rotella, si usano le frecce (Maiusc = dieci volte tanto)
Rectangle {
    id: n
    property string nome
    property real valore: 0
    property string unita: "mm"
    property real passo: 1
    property int cifre: 1
    property real da: -9999
    property real a: 9999
    signal scelto(real v)
    function mostra(v) { const k = Math.pow(10, cifre); return String(Math.round(v * k) / k).replace(".", Ui.loc.decimalPoint); }
    function leggi() { const v = parseFloat(c.text.replace(",", ".")); if (isNaN(v)) c.text = mostra(valore); else if (Math.abs(v - valore) > 1e-6) scelto(Math.max(da, Math.min(a, v))); c.text = Qt.binding(() => n.mostra(n.valore)); }
    function passa(k) { const v = Math.max(da, Math.min(a, Math.round((valore + k * passo) * 1000) / 1000)); if (v !== valore) scelto(v); }
    implicitWidth: 124; implicitHeight: 34; radius: 11
    opacity: enabled ? 1 : 0.45
    color: Ui.bg; border.width: c.activeFocus ? 2 : 1; border.color: c.activeFocus ? Ui.accent : Ui.line
    Text { id: e; x: 11; anchors.verticalCenter: parent.verticalCenter; text: n.nome; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Medium; elide: Text.ElideRight; width: Math.min(implicitWidth, n.width - u.width - 58) }
    Text { id: u; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; text: n.unita; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 11 }
    TextInput {
        id: c
        anchors.left: e.right; anchors.right: u.left; anchors.leftMargin: 6; anchors.rightMargin: 4; height: parent.height
        horizontalAlignment: TextInput.AlignRight; verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true; activeFocusOnTab: true
        text: n.mostra(n.valore); color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold
        Accessible.role: Accessible.SpinBox; Accessible.name: n.nome + " " + n.unita
        onActiveFocusChanged: if (activeFocus) selectAll(); else n.leggi()
        onAccepted: { n.leggi(); selectAll(); }
        Keys.onUpPressed: e => { n.leggi(); n.passa(e.modifiers & Qt.ShiftModifier ? 10 : 1); }
        Keys.onDownPressed: e => { n.leggi(); n.passa(e.modifiers & Qt.ShiftModifier ? -10 : -1); }
        Keys.onEscapePressed: { text = Qt.binding(() => n.mostra(n.valore)); n.parent.forceActiveFocus(); }
    }
    WheelHandler { enabled: c.activeFocus; onWheel: e => n.passa(e.angleDelta.y > 0 ? 1 : -1) }
}
