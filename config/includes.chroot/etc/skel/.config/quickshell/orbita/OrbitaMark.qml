import QtQuick
import QtQuick.Shapes

// Logo di Orbita: una O aperta (l'orbita), il pianeta al centro e la luna nell'apertura.
// Stesse misure di strumenti/logo.py, su una griglia di 200. Con flat: true è tutto di un colore solo.
Item {
    id: m
    property real size: 28
    property color color: Theme.inkOnShell      // l'orbita
    property bool flat: false
    implicitWidth: size
    implicitHeight: size

    Shape {
        width: 200; height: 200
        anchors.centerIn: parent
        scale: m.size / 172
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: "transparent"; strokeColor: m.color; strokeWidth: 19; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: 100; centerY: 100; radiusX: 70; radiusY: 70; startAngle: -15; sweepAngle: 300 }
        }
        ShapePath {
            strokeColor: "transparent"
            fillGradient: LinearGradient {
                x1: 84; y1: 66; x2: 116; y2: 134
                GradientStop { position: 0; color: m.flat ? m.color : "#7CC8FF" }
                GradientStop { position: 0.5; color: m.flat ? m.color : "#3D92FF" }
                GradientStop { position: 1; color: m.flat ? m.color : "#1F6FF0" }
            }
            PathAngleArc { centerX: 100; centerY: 100; radiusX: 35; radiusY: 35; startAngle: 0; sweepAngle: 360 }
        }
        ShapePath {
            strokeColor: "transparent"; fillColor: m.flat ? m.color : "#FF9A2E"
            PathAngleArc { centerX: 149.5; centerY: 50.5; radiusX: 16; radiusY: 16; startAngle: 0; sweepAngle: 360 }
        }
    }
}
