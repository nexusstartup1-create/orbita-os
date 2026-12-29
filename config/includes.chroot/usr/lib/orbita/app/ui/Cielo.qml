import QtQuick

// Il cielo di Orbita: il colore dell'app che sfuma, orbite sottili e il pianetino. Sta sui lati e nelle testate
Rectangle {
    id: c
    property bool sdraiato: width > height
    property real cx: sdraiato ? width * 0.78 : width * 0.9          // il centro delle orbite
    property real cy: sdraiato ? height * 1.3 : height * 1.02
    property real passo: sdraiato ? height * 0.42 : width * 0.55
    property bool pianeta: true
    clip: true
    property color c1: Ui.t1
    property color c2: Ui.t2
    gradient: Gradient { orientation: c.sdraiato ? Gradient.Horizontal : Gradient.Vertical; GradientStop { position: 0; color: c.sdraiato ? c.c1 : c.c2 } GradientStop { position: 1; color: c.sdraiato ? c.c2 : c.c1 } }
    Repeater { model: 3; Rectangle { required property int index; readonly property real r: c.passo * (1 + index * 0.75); width: r * 2; height: r * 2; radius: r; x: c.cx - r; y: c.cy - r; antialiasing: true; color: "transparent"; border.width: 1.2; border.color: Qt.rgba(1, 1, 1, 0.17) } }
    Rectangle { visible: c.pianeta; readonly property real r: c.passo * 1.75; width: 11; height: 11; radius: height / 2; color: Ui.famiglia === "arancio" ? "#FFE2B8" : Ui.soleChiaro; x: c.cx + r * Math.cos(-2.25) - 5.5; y: c.cy + r * Math.sin(-2.25) - 5.5 }
}
