import QtQuick
import "../ui"

// Nome, valore e cursore: si trascina, si muove con le frecce, doppio clic sul nome per tornare com'era
Item {
    id: c
    property string nome
    property real valore: 0
    property real da: 0
    property real a: 1
    property real solito: 0
    property real passo: (a - da) / 50
    property bool dalCentro: false
    property var dice: v => String(Math.round(v * 100))
    signal mosso(real v)
    signal finito()
    width: parent ? parent.width : 0; height: 48
    function vai(v) { c.mosso(Math.max(da, Math.min(a, v))); }
    Text { id: t; width: parent.width - 70; elide: Text.ElideRight; text: c.nome; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold
        MouseArea { anchors.fill: parent; onDoubleClicked: { c.vai(c.solito); c.finito(); } } }
    Text { anchors.right: parent.right; text: c.dice(b.live); color: Math.abs(c.valore - c.solito) < 1e-4 ? Ui.subtle : Ui.accent; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
    Rectangle { visible: c.activeFocus; anchors.fill: b; anchors.margins: -2; radius: 12; color: "transparent"; border.width: 2; border.color: Ui.fuoco }
    Bar { id: b; y: 18; width: parent.width; from: c.da; to: c.a; value: c.valore; centered: c.dalCentro
        // vicino al valore di partenza ci si aggancia
        onMoved: v => c.vai(Math.abs(v - c.solito) < (c.a - c.da) * 0.018 ? c.solito : v); onReleased: { b.value = Qt.binding(() => c.valore); c.finito(); } }
    activeFocusOnTab: true
    Accessible.role: Accessible.Slider; Accessible.name: c.nome + ", " + c.dice(c.valore); Accessible.focusable: true
    Accessible.onIncreaseAction: { vai(valore + passo); finito(); }
    Accessible.onDecreaseAction: { vai(valore - passo); finito(); }
    Keys.onPressed: e => {
        const v = e.key === Qt.Key_Right || e.key === Qt.Key_Up ? 1 : e.key === Qt.Key_Left || e.key === Qt.Key_Down ? -1 : 0;
        if (v) { e.accepted = true; vai(valore + v * passo); } else if (e.key === Qt.Key_Backspace) { e.accepted = true; vai(solito); finito(); }
    }
    Keys.onReleased: e => { if (!e.isAutoRepeat && [Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down].includes(e.key)) finito(); }
}
