import QtQuick
import QtQuick.Shapes

// Simbolo (nomi in Ui.i), su griglia 24×24: pieno con i dettagli ritagliati e il contorno in tono tenue; frecce e croci restano di linee
Item {
    id: g
    property string name
    property color color: Ui.ink
    property real size: 20
    property real stroke: 2
    property real velo: 0.42
    readonly property var pieno: Ui.pieni[name] || null
    implicitWidth: size; implicitHeight: size
    onNameChanged: { disegno.active = false; disegno.active = true; }
    Loader { id: disegno; width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24; sourceComponent: g.pieno ? forme : linee }
    Component {
        id: forme
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: g.color; PathSvg { path: g.pieno ? g.pieno[0] : "" } }
            ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: Ui.alpha(g.color, g.color.a * Math.max(0.42, g.velo)); PathSvg { path: g.pieno ? g.pieno[1] : "" } }
        }
    }
    Component {
        id: linee
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: g.color; strokeWidth: Math.max(2.2, g.stroke); fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: Ui.i[g.name] || "" } }
        }
    }
}
