import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// Scelta da un elenco lungo, con ricerca:  apri(elemento, voci, ora, funzione, carattere)   carattere = ogni voce scritta col suo carattere
Item {
    id: t
    anchors.fill: parent; visible: false; z: 92
    property var voci: []
    property string ora: ""
    property var fatto
    property bool carattere: false
    readonly property var mostra: { const w = q.text.trim().toLowerCase(); return w === "" ? voci : voci.filter(v => v.toLowerCase().includes(w)); }
    function apri(el, v, o, f, car) {
        voci = v; ora = o; fatto = f; carattere = !!car; q.text = ""; const p = el.mapToItem(t, 0, el.height + 6);
        box.width = Math.max(el.width, 120); box.x = Math.min(p.x, width - box.width - 10); box.y = Math.min(p.y, height - box.height - 10); visible = true;
        lv.positionViewAtIndex(Math.max(0, v.indexOf(o)), ListView.Center); if (v.length > 14) q.input.forceActiveFocus();
    }
    function prendi(v) { visible = false; fatto(v); }
    MouseArea { anchors.fill: parent; onPressed: t.visible = false; onWheel: {} }
    Rectangle {
        id: box
        height: Math.min(360, (cerca ? 48 : 0) + t.voci.length * 32 + 12); radius: 16; color: Ui.card; border.width: 1; border.color: Ui.line
        readonly property bool cerca: t.voci.length > 14
        Field { id: q; visible: box.cerca; x: 6; y: 6; width: parent.width - 12; height: 34; icon: "search"; hint: Ui.t("Cerca"); onAccepted: if (t.mostra.length) t.prendi(t.mostra[0]); onEscaped: t.visible = false }
        ListView {
            id: lv
            x: 6; y: box.cerca ? 46 : 6; width: parent.width - 12; height: parent.height - y - 6; clip: true; model: t.mostra
            C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }
            delegate: Rectangle {
                id: d
                required property string modelData
                width: lv.width; height: 32; radius: 10; color: ma.containsMouse ? Ui.hover : "transparent"
                Text { x: 11; width: parent.width - 34; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: d.modelData; color: d.modelData === t.ora ? Ui.accent : Ui.ink; font.family: t.carattere ? d.modelData : Ui.font; font.pixelSize: t.carattere ? 14 : 13; font.weight: d.modelData === t.ora ? Font.Bold : Font.Medium }
                Ic { visible: d.modelData === t.ora; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 14; color: Ui.accent }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: t.prendi(d.modelData) }
            }
        }
    }
}
