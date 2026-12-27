import QtQuick
import QtQuick.Shapes
import "../ui"

// La figurina di un tipo di grafico
Item {
    id: d
    property string tipo
    readonly property var alt: [0.5, 0.95, 0.68]
    readonly property var tinte: ["#7AB8FF", "#1F7CF0", "#FF8A2A"]
    Repeater { model: d.tipo === "colonne" || d.tipo === "barre" ? 3 : 0
        Rectangle { required property int index; readonly property bool c: d.tipo === "colonne"; radius: 3; color: d.tinte[index]
            width: c ? 10 : d.width * d.alt[index]; height: c ? d.height * d.alt[index] : 8; x: c ? index * 16 : 0; y: c ? d.height - height : index * 13 } }
    Shape { visible: d.tipo === "linee" || d.tipo === "area"; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; fillColor: d.tipo === "area" ? "#7AB8FF" : "transparent"; PathSvg { path: "M1 24L14 13L27 19L41 4V33H1Z" } }
        ShapePath { strokeColor: "#1F7CF0"; strokeWidth: 3; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: "M1 24L14 13L27 19L41 4" } } }
    Shape { visible: d.tipo === "torta" || d.tipo === "anello"; width: 34; height: 34; anchors.centerIn: parent; preferredRendererType: Shape.CurveRenderer
        component Fetta: ShapePath { property real da; property real di; property bool anello: d.tipo === "anello"; strokeColor: anello ? fillPiena : "transparent"; property color fillPiena; strokeWidth: anello ? 9 : 0; fillColor: anello ? "transparent" : fillPiena; capStyle: ShapePath.FlatCap
            startX: anello ? 17 + 12 * Math.cos(da * Math.PI / 180) : 17; startY: anello ? 17 + 12 * Math.sin(da * Math.PI / 180) : 17
            PathAngleArc { centerX: 17; centerY: 17; radiusX: d.tipo === "anello" ? 12 : 17; radiusY: radiusX; startAngle: da; sweepAngle: di; moveToStart: d.tipo === "anello" } }
        Fetta { da: -90; di: 170; fillPiena: "#1F7CF0" } Fetta { da: 80; di: 110; fillPiena: "#7AB8FF" } Fetta { da: 190; di: 80; fillPiena: "#FF8A2A" } }
}
