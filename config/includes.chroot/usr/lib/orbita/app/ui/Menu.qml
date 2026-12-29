import QtQuick

// Menu del tasto destro:  menu.show(x, y, [[testo, icona, funzione, pericolo], null, …])   null = riga di separazione
Item {
    id: m
    anchors.fill: parent
    visible: false
    z: 90
    property var items: []
    property int qui: -1                   // la voce scelta con le frecce
    property Item da: null                 // chi aveva il fuoco: lo riprende quando il menu si chiude
    function chiudi() { visible = false; if (da) da.forceActiveFocus(Qt.PopupFocusReason); da = null; }
    function fai(i) { const v = items[i]; if (!v) return; chiudi(); v[2](); }
    function muovi(v) { for (let k = 0, i = qui; k < items.length; k++) { i = (i + v + items.length) % items.length; if (i < 0) i += items.length; if (items[i]) { qui = i; return; } } }
    function show(x, y, list) { items = list; qui = -1; if (!visible) da = Window.activeFocusItem; col.forceActiveFocus(Qt.PopupFocusReason); box.x = Math.min(x, width - box.width - 8); box.y = Math.min(y, height - box.height - 8); visible = true; }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: m.chiudi(); onWheel: m.chiudi() }
    Rectangle {
        id: box
        width: 230; height: col.implicitHeight + 12; radius: Ui.rM
        color: Ui.card; border.width: 1; border.color: Ui.line
        Column {
            id: col
            Accessible.role: Accessible.PopupMenu
            Keys.onPressed: e => {
                e.accepted = true;
                if (e.key === Qt.Key_Down || e.key === Qt.Key_Tab) { if (m.qui < 0) m.qui = m.items.length - 1; m.muovi(1); }
                else if (e.key === Qt.Key_Up || e.key === Qt.Key_Backtab) { if (m.qui < 0) m.qui = 0; m.muovi(-1); }
                else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space) m.fai(m.qui);
                else if (e.key === Qt.Key_Escape) m.chiudi();
                else e.accepted = false;
            }
            x: 6; y: 6; width: parent.width - 12
            Repeater {
                model: m.items
                Rectangle {
                    id: it
                    required property var modelData
                    required property int index
                    Accessible.role: Accessible.MenuItem; Accessible.name: modelData ? modelData[0] : ""; Accessible.focused: m.qui === index; Accessible.ignored: !modelData; Accessible.onPressAction: m.fai(index)
                    width: col.width; height: modelData ? 33 : 9; radius: Ui.rS
                    color: modelData && (ma.containsMouse || m.qui === index) ? Ui.hover : "transparent"
                    Rectangle { visible: !it.modelData; anchors.centerIn: parent; width: parent.width - 16; height: 1; color: Ui.line }
                    Ic { visible: !!it.modelData; x: 10; anchors.verticalCenter: parent.verticalCenter; size: 16; name: it.modelData ? it.modelData[1] : ""; color: it.modelData && it.modelData[3] ? Ui.danger : Ui.muted }
                    Text { horizontalAlignment: Text.AlignLeft; visible: !!it.modelData; x: 36; width: parent.width - 44; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: it.modelData ? it.modelData[0] : ""; color: it.modelData && it.modelData[3] ? Ui.danger : Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Medium }
                    MouseArea { id: ma; anchors.fill: parent; enabled: !!it.modelData; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.fai(it.index) }
                }
            }
        }
    }
}
