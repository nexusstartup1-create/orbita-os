import QtQuick
import "../ui"

// Una regolazione: nome, numero e cursore. Con le frecce si va di poco, doppio clic (o Canc) torna com'era
Item {
    id: r
    property string nome
    property real valore: 0
    property real da: -100
    property real a: 100
    property real base: 0
    property bool curvo: false                // i valori piccoli hanno più spazio (grandezza del pennello)
    property string unita: ""
    property int cifre: 0
    readonly property real vivo: ma.pressed ? mano : valore
    property real mano: 0
    signal mossa(real v)
    signal lasciata(real v)
    readonly property real k: { const t = Math.max(0, Math.min(1, (vivo - da) / (a - da))); return curvo ? Math.sqrt(t) : t; }
    readonly property real k0: curvo ? 0 : Math.max(0, Math.min(1, (Math.max(da, Math.min(a, da < 0 ? 0 : da)) - da) / (a - da)))
    implicitWidth: 232; implicitHeight: 40
    function tondo(v) { const p = Math.pow(10, cifre); return Math.round(Math.max(da, Math.min(a, v)) * p) / p; }
    function in_(x) { let t = Math.max(0, Math.min(1, (x - 9) / (width - 18))); if (curvo) t *= t; const v = tondo(da + t * (a - da)); return da < 0 && Math.abs(v) < (a - da) * 0.012 ? 0 : v; }
    function passo(d) { lasciata(tondo(valore + d * (curvo ? Math.max(1, valore * 0.08) : (a - da) / 100))); }
    Text { text: r.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold; elide: Text.ElideRight; width: parent.width - n.width - 8 }
    Text { id: n; anchors.right: parent.right; text: (r.da < 0 && r.vivo > 0 ? "+" : "") + Number(r.vivo).toLocaleString(Ui.loc, "f", r.cifre) + r.unita; color: Math.abs(r.vivo - r.base) > 1e-6 ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
    Rectangle { x: 0; y: 25; width: parent.width; height: 5; radius: 2.5; color: Ui.dark ? "#3A465B" : "#D5DEEA" }
    Rectangle { x: 9 + Math.min(r.k, r.k0) * (r.width - 18) - (r.k0 === 0 ? 9 : 0); y: 25; width: Math.abs(r.k - r.k0) * (r.width - 18) + (r.k0 === 0 ? 9 : 0); height: 5; radius: 2.5; color: Ui.accent }
    Rectangle { x: r.k * (r.width - 18); y: 18.5; width: 18; height: 18; radius: 9; color: "white"; border.width: 1; border.color: Qt.rgba(0.07, 0.15, 0.3, 0.22); scale: ma.pressed ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: 90 } } }
    Rectangle {
        anchors.fill: parent; anchors.margins: -4; radius: 10; color: "transparent"; border.width: activeFocus ? 2 : 0; border.color: Ui.fuoco; activeFocusOnTab: true
        Accessible.role: Accessible.Slider; Accessible.name: r.nome + ", " + n.text; Accessible.focusable: true; Accessible.onIncreaseAction: r.passo(1); Accessible.onDecreaseAction: r.passo(-1)
        Keys.onPressed: e => { const d = e.modifiers & Qt.ShiftModifier ? 10 : 1; e.accepted = true; if (e.key === Qt.Key_Right || e.key === Qt.Key_Up) r.passo(d); else if (e.key === Qt.Key_Left || e.key === Qt.Key_Down) r.passo(-d); else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) r.lasciata(r.base); else e.accepted = false; }
    }
    MouseArea {
        id: ma
        property bool doppio: false
        y: 14; width: parent.width; height: 26; preventStealing: true; cursorShape: Qt.PointingHandCursor
        onPressed: m => { doppio = false; r.mano = r.in_(m.x); r.mossa(r.mano); }
        onPositionChanged: m => { if (pressed && !doppio) { const v = r.in_(m.x); if (v !== r.mano) { r.mano = v; r.mossa(v); } } }
        onReleased: if (!doppio) r.lasciata(r.mano)
        onDoubleClicked: { doppio = true; r.mano = r.base; r.lasciata(r.base); }
    }
}
