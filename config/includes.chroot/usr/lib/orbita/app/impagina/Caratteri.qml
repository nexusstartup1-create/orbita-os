import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// L'elenco dei caratteri, ognuno scritto con sé stesso.   apri(x, y, adesso, funzione)
Item {
    id: p
    anchors.fill: parent; visible: false; z: 92
    property var fn
    property string ora
    readonly property var lista: Imp.caratteri.filter(f => f.toLowerCase().indexOf(q.text.trim().toLowerCase()) >= 0)
    function apri(x, y, adesso, f) { fn = f; ora = adesso; q.text = ""; box.x = Math.max(8, Math.min(x, width - box.width - 8)); box.y = Math.max(8, Math.min(y, height - box.height - 8)); visible = true; lv.currentIndex = Math.max(0, lista.indexOf(ora)); lv.positionViewAtIndex(lv.currentIndex, ListView.Center); q.input.forceActiveFocus(); }
    function prendi(f) { visible = false; if (f) fn(f); }
    MouseArea { anchors.fill: parent; onPressed: p.visible = false; onWheel: {} }
    Rectangle {
        id: box
        width: 262; height: Math.min(420, p.height - 16); radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Field { id: q; x: 10; y: 10; width: parent.width - 20; icon: "search"; hint: Ui.t("Cerca un carattere"); onEscaped: p.visible = false; onAccepted: p.prendi(p.lista[lv.currentIndex]); onTextChanged: lv.currentIndex = 0; input.Keys.onUpPressed: lv.decrementCurrentIndex(); input.Keys.onDownPressed: lv.incrementCurrentIndex() }
        ListView {
            id: lv
            x: 6; y: 54; width: parent.width - 12; height: parent.height - 60; clip: true; model: p.lista; boundsBehavior: Flickable.StopAtBounds; highlightMoveDuration: 0
            C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Ui.alpha(Ui.ink, 0.25) } }
            delegate: Rectangle {
                id: r
                required property string modelData
                required property int index
                width: lv.width - 8; height: 34; radius: 10; color: ListView.isCurrentItem || m.containsMouse ? Ui.hover : "transparent"
                Accessible.role: Accessible.ListItem; Accessible.name: modelData
                Text { x: 12; width: parent.width - 40; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: r.modelData; font.family: r.modelData; font.pixelSize: 15; color: Ui.ink }
                Ic { visible: r.modelData === p.ora; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 14; color: Ui.accent }
                MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; onClicked: p.prendi(r.modelData) }
            }
        }
    }
}
