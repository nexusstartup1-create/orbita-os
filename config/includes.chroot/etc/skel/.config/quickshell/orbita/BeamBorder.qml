import QtQuick
import QtQuick.Shapes

// Bordo luminoso animato (porting di "BorderBeam"): un fascio colorato che gira
// lungo il bordo arrotondato. Dentro ci metti il contenuto (icona + testo).
Item {
    id: b
    property real radius: height / 2
    property real thickness: 1.6
    property color bg: Theme.sc2
    property real amount: Theme.glass
    property int duration: 3100
    property bool running: true
    property bool active: false
    default property alias content: inner.data
    signal clicked()

    // anello: rettangolo arrotondato riempito con gradiente conico rotante
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: -1
            fillGradient: ConicalGradient {
                centerX: b.width / 2
                centerY: b.height / 2
                NumberAnimation on angle {
                    from: 0; to: 360
                    duration: b.duration
                    loops: Animation.Infinite
                    running: b.running
                }
                GradientStop { position: 0.00; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 0.68; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 0.80; color: "#7AD8D0" }
                GradientStop { position: 0.88; color: "#7CB4FF" }
                GradientStop { position: 0.95; color: "#C3A6FF" }
                GradientStop { position: 1.00; color: Qt.rgba(1, 1, 1, 0.10) }
            }
            startX: b.radius; startY: 0
            PathLine { x: b.width - b.radius; y: 0 }
            PathArc { x: b.width; y: b.radius; radiusX: b.radius; radiusY: b.radius }
            PathLine { x: b.width; y: b.height - b.radius }
            PathArc { x: b.width - b.radius; y: b.height; radiusX: b.radius; radiusY: b.radius }
            PathLine { x: b.radius; y: b.height }
            PathArc { x: 0; y: b.height - b.radius; radiusX: b.radius; radiusY: b.radius }
            PathLine { x: 0; y: b.radius }
            PathArc { x: b.radius; y: 0; radiusX: b.radius; radiusY: b.radius }
        }
    }

    // campo interno (la barra vera e propria)
    Rectangle {
        id: field
        anchors.fill: parent
        anchors.margins: b.thickness
        radius: Math.max(0, b.radius - b.thickness)
        color: Theme.alpha(b.bg, 0.6 + b.amount * 0.35)
    }
    Item { id: inner; anchors.fill: field }

    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
}
