import QtQuick
import "../ui"

// Pulsante che sta sulla testata colorata: chiaro e trasparente, oppure pieno per la cosa principale
Rectangle {
    id: b
    property string icon: ""
    property string text: ""
    property string tip: ""
    property bool pieno: false
    property bool on: false
    property bool specchio: false
    readonly property color tinta: pieno || on ? (Ui.dark ? Ui.fam.t1 : Ui.accent) : "white"
    signal clicked()
    implicitWidth: text === "" ? 36 : r.implicitWidth + 28; implicitHeight: Ui.hNormale; radius: text === "" ? Ui.rS : height / 2
    opacity: enabled ? 1 : 0.45
    color: pieno || on ? (ma.containsMouse ? Ui.sopraBianco : "white") : Qt.rgba(1, 1, 1, ma.containsMouse ? 0.26 : text === "" ? 0 : 0.15)
    scale: ma.pressed ? Ui.premuto : 1
    Behavior on scale { NumberAnimation { duration: Ui.rapido } } Behavior on color { ColorAnimation { duration: Ui.rapido } }
    Row { id: r; anchors.centerIn: parent; spacing: 8
        Segno { visible: b.icon !== ""; anchors.verticalCenter: parent.verticalCenter; name: b.icon; size: b.text === "" ? 19 : 17; color: b.tinta; transform: Scale { xScale: b.specchio ? -1 : 1; origin.x: 9.5 } }
        Text { visible: b.text !== ""; anchors.verticalCenter: parent.verticalCenter; text: b.text; color: b.tinta; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold } }
    Fumetto { testo: b.tip; sopra: ma.containsMouse; sotto: 7 }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
