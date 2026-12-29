import QtQuick

// Una riga della colonna colorata: oggetto 3D, nome e, se serve, un numero
Rectangle {
    id: v
    property string oggetto
    property string testo
    property string conto: ""
    property bool on: false
    property bool sopra: false             // qualcosa trascinato sopra
    signal clicked(var m)
    property alias mano: ma
    height: 40; radius: Ui.rM
    color: on ? "white" : sopra ? Qt.rgba(1, 1, 1, 0.34) : ma.containsMouse ? Qt.rgba(1, 1, 1, 0.16) : "transparent"
    Behavior on color { ColorAnimation { duration: Ui.rapido } }
    Og { x: 9; width: 28; height: 28; anchors.verticalCenter: parent.verticalCenter; nome: v.oggetto; su: ma.containsMouse }
    Text { x: 46; width: parent.width - 46 - (c.visible ? c.width + 14 : 10); anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: v.testo; color: v.on ? (Ui.dark ? Ui.t1 : Ui.accent) : "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: v.on ? Font.Bold : Font.DemiBold }
    Rectangle { id: c; visible: v.conto !== ""; anchors.right: parent.right; anchors.rightMargin: 9; anchors.verticalCenter: parent.verticalCenter; width: Math.max(22, n.implicitWidth + 13); height: 22; radius: height / 2; color: v.on ? Ui.alpha(Ui.accent, 0.15) : Qt.rgba(1, 1, 1, 0.24); Text { id: n; anchors.centerIn: parent; text: v.conto; color: v.on ? Ui.t1 : "white"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold } }
    Tasto { chiaro: true; ruolo: Accessible.PageTab; nome: v.testo + (v.conto !== "" ? ", " + v.conto : ""); acceso: v.on; onPremuto: v.clicked({ button: Qt.LeftButton, modifiers: 0, x: 20, y: 20 }) }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor; onClicked: m => v.clicked(m) }
}
