import QtQuick
import QtQuick.Shapes
import "../ui"

// Il cielo dell'app: il suo colore, due orbite sottili e il pianetino
Rectangle {
    id: t
    property real giro: 0.72               // dove sta il centro delle orbite, da sinistra
    property real raggio: height * 2.4
    property real anello: 0.62             // su quale orbita gira il pianetino, e a che punto
    property real angolo: -2.45
    clip: true
    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Ui.fam.t1 } GradientStop { position: 1; color: Ui.fam.t2 } }
    Repeater {
        model: 3
        Rectangle {
            id: o
            required property int index
            readonly property real r: t.raggio * (0.62 + index * 0.42)
            width: r * 2; height: r * 2; radius: r; x: t.width * t.giro - r; y: t.height * 0.95 - r * 0.62; antialiasing: true
            color: Qt.rgba(1, 1, 1, 0.035); border.width: 1.2; border.color: Qt.rgba(1, 1, 1, 0.16)
        }
    }
    Rectangle { visible: t.width > 1130 || t.height > 100; readonly property real r: t.raggio * t.anello; readonly property real a: t.angolo; width: Math.max(7, t.height * 0.075); height: width; radius: width / 2; color: Ui.famiglia === "arancio" ? "#FFE2B8" : "#FFA53D"; x: t.width * t.giro + r * Math.cos(a) - width / 2; y: t.height * 0.95 + r * 0.38 + r * Math.sin(a) - width / 2 }
}
