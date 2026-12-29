import QtQuick
import QtQuick.Shapes
import "../ui"

// Un attrezzo della barra in basso: il nome compare sopra, perché sotto non c'è posto
Rectangle {
    id: a
    property string icona
    property string nome
    property string lettera: ""
    property bool on: false
    property real lato: 38
    signal clicked()
    readonly property var miei: ({
        mano: "M6 3.500L18.500 12.200 12.800 13.200 10 18.800Z",
        sottolinea: "M7 4v6.5a5 5 0 0 0 10 0V4M5 20h14",
        barra: "M4 12h16M16.2 7.6C15.6 5.700 14 4.700 12 4.700c-2.500 0-4.300 1.300-4.300 3.300M7.600 16c.5 2 2.200 3.300 4.500 3.300 2.600 0 4.500-1.300 4.500-3.500",
        firma: "M3 17c3-1 5.500-10 8-10 2.300 0-1.500 9 .5 9s2.500-4 4-4 .5 3.500 5.500 2.500M3 20.500h18",
        copri: "M5 8.500h14v7H5zM8 12h8M8 10.500h8M8 13.500h8" })
    width: lato; height: 38; radius: 12
    color: on ? Ui.alpha(Ui.accent, 0.18) : ma.containsMouse ? Ui.hover : "transparent"
    Ic { visible: !a.miei[a.icona]; anchors.centerIn: parent; name: a.icona; size: 20; color: a.on ? Ui.accent : Ui.ink }
    Shape {
        visible: !!a.miei[a.icona]; width: 24; height: 24; anchors.centerIn: parent; scale: 20 / 24; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: a.on ? Ui.accent : Ui.ink; strokeWidth: 2.3; fillColor: a.icona === "copri" || a.icona === "mano" ? strokeColor : "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: a.miei[a.icona] || "" } }
    }
    Rectangle { visible: ma.containsMouse; anchors.horizontalCenter: parent.horizontalCenter; y: -40; z: 9; width: tl.implicitWidth + 20; height: 27; radius: 10; color: Ui.dark ? "#0B1019" : "#1C2430"
        Text { id: tl; anchors.centerIn: parent; text: a.nome + (a.lettera !== "" ? "  " + a.lettera : ""); color: "white"; font.family: Ui.font; font.pixelSize: 12 } }
    Tasto { nome: a.nome; ruolo: Accessible.RadioButton; acceso: a.on; onPremuto: a.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: a.clicked() }
}
