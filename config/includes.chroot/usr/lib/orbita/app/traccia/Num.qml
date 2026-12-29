import QtQuick
import "../ui"

// Un numero che si scrive, si cambia con le frecce o trascinando l'etichetta.  misura: lunghezza, segue l'unità del disegno
Rectangle {
    id: n
    property string label
    property string nome: label
    property real value: 0
    property bool misura: false
    property real passo: 1
    property int cifre: misura && k !== 1 ? 1 : 0
    property real da: -1e6
    property real a: 1e6
    property string dopo: ""
    readonly property real k: misura && Tra.stato.unita === "mm" ? 25.4 / 96 : 1
    signal cambia(real v)
    function mostra() { const v = Number((value * k).toFixed(Math.max(cifre, 2))); return String(v).replace(".", Ui.loc.decimalPoint) + dopo; }
    function scrivi(t) { const v = parseFloat(t.replace(",", ".")); if (!isNaN(v)) manda(v); }
    function manda(v) { cambia(Math.max(da, Math.min(a, v)) / k); }
    implicitHeight: 32; radius: 10; opacity: enabled ? 1 : 0.45
    color: Ui.bg; border.width: input.activeFocus ? 2 : 1; border.color: input.activeFocus ? Ui.accent : Ui.line
    Text { id: et; x: 9; anchors.verticalCenter: parent.verticalCenter; text: n.label; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
    MouseArea { width: et.width + 12; height: parent.height; cursorShape: Qt.SizeHorCursor; preventStealing: true; property real x0; property real v0
        onPressed: m => { x0 = m.x; v0 = n.value * n.k; } onPositionChanged: m => n.manda(Number((v0 + Math.round((m.x - x0) / 2) * n.passo).toFixed(2))) }
    TextInput {
        id: input
        anchors.fill: parent; anchors.leftMargin: et.width + 15; anchors.rightMargin: 9; horizontalAlignment: TextInput.AlignRight; verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true
        color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold
        activeFocusOnTab: true; Accessible.role: Accessible.EditableText; Accessible.name: n.nome
        text: n.mostra()
        function rimetti() { text = Qt.binding(() => n.mostra()); }
        onActiveFocusChanged: if (activeFocus) selectAll(); else rimetti()
        onTextEdited: sporco = true
        property bool sporco: false
        onEditingFinished: { if (sporco) { sporco = false; n.scrivi(text); } rimetti(); }
        Keys.onPressed: e => {
            const v = e.key === Qt.Key_Up ? 1 : e.key === Qt.Key_Down ? -1 : 0;
            if (v) { e.accepted = true; n.manda(Number((n.value * n.k + v * n.passo * (e.modifiers & Qt.ShiftModifier ? 10 : 1)).toFixed(2))); rimetti(); }
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { n.scrivi(text); sporco = false; rimetti(); selectAll(); e.accepted = true; }
            else if (e.key === Qt.Key_Escape) { sporco = false; rimetti(); win.allaTela(); e.accepted = true; }
        }
    }
}
