import QtQuick
import "../ui"

// Bar con il nome, il valore scritto e i tasti: frecce per cambiarlo, doppio clic sul nome per rimetterlo a posto
Item {
    id: c
    property string nome
    property string scritto: ""
    property real value: 0
    property real from: 0
    property real to: 1
    property real passo: (to - from) / 20
    property real base: 0
    property bool centered: false
    property bool stretto: false                 // senza la riga del nome (nelle teste delle tracce)
    signal cambia(real v)
    function manda(v) { cambia(Math.max(from, Math.min(to, v))); }
    implicitHeight: stretto ? 28 : 46; opacity: enabled ? 1 : 0.45
    Text { visible: !c.stretto; width: parent.width - v.width - 6; elide: Text.ElideRight; text: c.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold; MouseArea { anchors.fill: parent; onDoubleClicked: c.manda(c.base) } }
    Text { id: v; visible: !c.stretto; anchors.right: parent.right; text: c.scritto; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
    Bar { id: b; y: c.stretto ? 0 : 18; width: parent.width; from: c.from; to: c.to; centered: c.centered; onMoved: x => c.manda(x); onReleased: b.value = Qt.binding(() => c.value); value: c.value }
    Rectangle {
        anchors.fill: b; anchors.margins: -2; radius: height / 2; color: "transparent"; border.width: activeFocus ? 2 : 0; border.color: Ui.fuoco; activeFocusOnTab: true
        Accessible.role: Accessible.Slider; Accessible.name: c.nome + (c.scritto ? ", " + c.scritto : ""); Accessible.focusable: true; Accessible.focused: activeFocus
        Accessible.onIncreaseAction: c.manda(c.value + c.passo); Accessible.onDecreaseAction: c.manda(c.value - c.passo)
        Keys.onPressed: e => { const s = { [Qt.Key_Right]: 1, [Qt.Key_Up]: 1, [Qt.Key_Left]: -1, [Qt.Key_Down]: -1 }[e.key]; if (s) { e.accepted = true; c.manda(c.value + s * c.passo); } else if (e.key === Qt.Key_Home) { e.accepted = true; c.manda(c.base); } }
    }
}
