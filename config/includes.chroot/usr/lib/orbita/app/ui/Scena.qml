import QtQuick
import QtQuick.Shapes

// La testata delle app: il cielo di Orbita, un'orbita, l'orizzonte del pianeta e un oggetto 3D appoggiato sopra
Rectangle {
    id: s
    property string oggetto: ""
    property string titolo: ""
    property string sotto: ""
    property real grande: height * 0.86            // l'oggetto
    property real terra: height * 0.2              // quanto è alto il pianeta ai lati
    default property alias dentro: col.data
    height: 156; radius: 24
    gradient: Gradient { GradientStop { position: 0; color: Ui.dark ? "#0E1A42" : "#EAF3FD" } GradientStop { position: 0.85; color: Ui.dark ? "#1C3576" : "#C2DCF8" } }
    Shape {
        id: h
        anchors.fill: parent; clip: true; preferredRendererType: Shape.CurveRenderer
        readonly property real y0: height - s.terra
        ShapePath { strokeColor: Qt.rgba(1, 1, 1, Ui.dark ? 0.2 : 0.8); strokeWidth: 1.5; fillColor: "transparent"; startX: h.width * 0.34; startY: h.height; PathArc { x: h.width; y: h.height * 0.14; radiusX: h.width * 0.8; radiusY: h.width * 0.8 } }
        ShapePath {
            strokeColor: "transparent"; startX: 0; startY: h.y0
            fillGradient: LinearGradient { y1: h.y0 - 24; y2: h.height; GradientStop { position: 0; color: Ui.dark ? "#2B6FE0" : "#5AB0FF" } GradientStop { position: 1; color: Ui.dark ? "#123A94" : "#2468EE" } }
            PathArc { x: h.width; y: h.y0; radiusX: h.width * 3; radiusY: h.width * 3 }
            PathLine { x: h.width; y: h.height - s.radius } PathArc { x: h.width - s.radius; y: h.height; radiusX: s.radius; radiusY: s.radius }
            PathLine { x: s.radius; y: h.height } PathArc { x: 0; y: h.height - s.radius; radiusX: s.radius; radiusY: s.radius }
        }
    }
    Rectangle {                                 // il pianetino, proprio sulla linea
        readonly property real r: h.width * 0.8
        readonly property point c: { const x1 = h.width * 0.34, y1 = h.height, dx = h.width - x1, dy = h.height * 0.14 - y1, d = Math.hypot(dx, dy), k = Math.sqrt(Math.max(0, r * r - d * d / 4)); return Qt.point(x1 + dx / 2 - dy / d * k, y1 + dy / 2 + dx / d * k); }
        readonly property real px: h.width * 0.6
        width: 13; height: 13; radius: 7; color: "#FF9A2E"; x: px - 6.5; y: c.y - Math.sqrt(Math.max(0, r * r - (px - c.x) * (px - c.x))) - 6.5
    }
    Og { nome: s.oggetto; width: s.grande; height: width; anchors.right: parent.right; anchors.rightMargin: 30; anchors.bottom: parent.bottom; anchors.bottomMargin: s.terra * 0.42 }
    Column {
        id: col
        x: 28; width: parent.width - s.grande - 76; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: -s.terra * 0.5; spacing: 5
        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; text: s.titolo; visible: text !== ""; elide: Text.ElideRight; textFormat: Text.PlainText; color: Ui.ink; font.family: Ui.display; font.pixelSize: 31; font.weight: Font.Bold }
        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; text: s.sotto; visible: text !== ""; elide: Text.ElideRight; textFormat: Text.PlainText; color: Ui.muted; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
    }
}
