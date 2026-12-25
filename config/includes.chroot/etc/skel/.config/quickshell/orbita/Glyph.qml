import QtQuick
import QtQuick.Shapes

// Disegna un simbolo di Icons a qualsiasi dimensione. Quasi tutti sono pieni, con i dettagli ritagliati e
// quello che sta intorno (onde, manico, piedino) in un tono più tenue; frecce, più e croci restano di linee.
Item {
    id: g
    property string path
    property color color: Theme.onsurf
    property real size: 24
    property real stroke: 2          // spessore di quelli a linee
    property real velo: 0.42         // quanto si vede la parte tenue (rimasto dai simboli a linee: sotto 0.4 vale 0.42)
    readonly property var pieno: Icons.pieni[path] || null

    implicitWidth: size
    implicitHeight: size

    onPathChanged: { disegno.active = false; disegno.active = true; }      // uno Shape nascosto non si ridisegna cambiando percorso: si rifà
    Loader {
        id: disegno
        width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24
        sourceComponent: g.pieno ? forme : linee
    }
    Component {
        id: forme
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: g.color; PathSvg { path: g.pieno ? g.pieno[0] : "" } }
            ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: Qt.rgba(g.color.r, g.color.g, g.color.b, g.color.a * Math.max(0.42, g.velo)); PathSvg { path: g.pieno ? g.pieno[1] : "" } }
        }
    }
    Component {
        id: linee
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: g.color; strokeWidth: Math.max(2.2, g.stroke); fillColor: "transparent"
                capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                PathSvg { path: g.path }
            }
        }
    }
}
