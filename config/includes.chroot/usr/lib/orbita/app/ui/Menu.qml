import QtQuick

// Menu del tasto destro:  menu.show(x, y, [[testo, icona, funzione, pericolo], null, …])   null = riga di separazione
Item {
    id: m
    anchors.fill: parent
    visible: false
    z: 90
    property var items: []
    function show(x, y, list) { items = list; box.x = Math.min(x, width - box.width - 8); box.y = Math.min(y, height - box.height - 8); visible = true; }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: m.visible = false; onWheel: m.visible = false }
    Rectangle {
        id: box
        width: 230; height: col.implicitHeight + 12; radius: 15
        color: Ui.card; border.width: 1; border.color: Ui.line
        Column {
            id: col
            x: 6; y: 6; width: parent.width - 12
            Repeater {
                model: m.items
                Rectangle {
                    id: it
                    required property var modelData
                    width: col.width; height: modelData ? 33 : 9; radius: 10
                    color: modelData && ma.containsMouse ? Ui.hover : "transparent"
                    Rectangle { visible: !it.modelData; anchors.centerIn: parent; width: parent.width - 16; height: 1; color: Ui.line }
                    Ic { visible: !!it.modelData; x: 10; anchors.verticalCenter: parent.verticalCenter; size: 16; name: it.modelData ? it.modelData[1] : ""; color: it.modelData && it.modelData[3] ? Ui.danger : Ui.muted }
                    Text { horizontalAlignment: Text.AlignLeft; visible: !!it.modelData; x: 36; width: parent.width - 44; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: it.modelData ? it.modelData[0] : ""; color: it.modelData && it.modelData[3] ? Ui.danger : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium }
                    MouseArea { id: ma; anchors.fill: parent; enabled: !!it.modelData; hoverEnabled: true; onClicked: { m.visible = false; it.modelData[2](); } }
                }
            }
        }
    }
}
