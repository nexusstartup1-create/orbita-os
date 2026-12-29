import QtQuick
import QtQuick.Shapes

// Barra di avanzamento ondulata (Material 3 Expressive)
Item {
    id: w
    property real value: 0
    property bool playing: true
    property color color: "white"
    property color track: Qt.rgba(1, 1, 1, 0.22)
    property real phase: 0

    NumberAnimation on phase { from: 0; to: Math.PI * 2; duration: 1200; loops: Animation.Infinite; running: w.playing && !Theme.fermo }

    function wave(len) {
        let d = "M0 " + (height / 2);
        const steps = Math.max(2, Math.floor(len / 2));
        for (let i = 1; i <= steps; i++) {
            const x = len * i / steps;
            d += " L" + x.toFixed(1) + " " + (height / 2 + 2.6 * Math.sin(x / 14 * Math.PI * 2 - phase)).toFixed(1);
        }
        return d;
    }

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: w.track; strokeWidth: 3.2; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            startX: w.width * w.value + 6; startY: w.height / 2
            PathLine { x: w.width; y: w.height / 2 }
        }
        ShapePath {
            strokeColor: w.color; strokeWidth: 3.2; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            PathSvg { path: w.wave(w.width * w.value) }
        }
    }
}
