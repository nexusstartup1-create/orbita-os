import QtQuick
import QtQuick.Shapes

// Un simbolo a tratto (percorso SVG su griglia 24x24), come Glyph di Orbita
Item {
    id: g
    property string d
    property color color: "#131A26"
    property real size: 18
    property real stroke: 1.9
    property bool filled: false

    implicitWidth: size
    implicitHeight: size
    width: size
    height: size

    Shape {
        width: 24
        height: 24
        anchors.centerIn: parent
        scale: g.size / 24
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: g.filled ? "transparent" : g.color
            strokeWidth: g.stroke
            fillColor: g.filled ? g.color : "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: g.d }
        }
    }
}
