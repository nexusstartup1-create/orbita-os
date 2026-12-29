import QtQuick
import QtQuick.Shapes

// Il mezzo di una modalità, vivo: la barriera lampeggia, l'escavatore fuma, il camper dorme, il proiettore proietta, il cabinato gioca.
// Tutto dipende da un solo orologio (t), che gira soltanto mentre lo si guarda. Le posizioni sono quelle del disegno (320×320, base a 304).
Item {
    id: sc
    property string kind: ""
    property bool running: false
    property real t: 0
    readonly property real k: width / 320
    NumberAnimation on t { running: sc.running && !Theme.fermo; from: 0; to: 1; duration: 24000; loops: Animation.Infinite }
    function wave(n, f) { return Math.sin((t * n + (f || 0)) * Math.PI * 2); }
    function rnd(i, k) { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); }

    component Glow: Rectangle {
        property real r: 20
        property real cx
        property real cy
        x: cx * sc.k - r; y: cy * sc.k - r; width: r * 2; height: r * 2; radius: r
        color: Qt.rgba(1, 0.68, 0.15, 0.22)
        Rectangle { anchors.centerIn: parent; width: parent.r * 1.2; height: width; radius: width / 2; color: Qt.rgba(1, 0.75, 0.25, 0.4) }
    }
    // ombra a terra
    Rectangle { x: 26 * sc.k; y: 288 * sc.k; width: 268 * sc.k; height: 26 * sc.k; radius: height / 2; color: Qt.rgba(0.02, 0.08, 0.28, 0.28) }
    // fumo dello scarico
    Repeater {
        model: sc.kind === "lavoro" ? 5 : 0
        Rectangle { required property int index; readonly property real p: (sc.t * 10 + index / 5) % 1
            width: (12 + 34 * p) * sc.k; height: width; radius: width / 2; x: (66 - 34 * p) * sc.k - width / 2; y: (118 - 92 * p) * sc.k - height / 2; color: "#FFFFFF"; opacity: 0.42 * (1 - p) * Math.min(1, p * 6) }
    }
    // fascio di luce del proiettore
    // ricreato a ogni apertura: uno Shape cambiato a finestra chiusa non si ridisegna
    Loader { anchors.fill: parent; active: sc.running && sc.kind === "cinema"; sourceComponent: Component {
        Shape {
            opacity: 0.8 + 0.12 * sc.wave(90) + 0.08 * sc.wave(37)
            ShapePath {
                strokeColor: "transparent"
                fillGradient: LinearGradient { x1: 282 * sc.k; y1: 0; x2: 600 * sc.k; y2: 0
                    GradientStop { position: 0; color: Qt.rgba(1, 0.86, 0.5, 0.6) } GradientStop { position: 1; color: Qt.rgba(1, 0.86, 0.5, 0) } }
                startX: 282 * sc.k; startY: 152 * sc.k
                PathLine { x: 540 * sc.k; y: 4 * sc.k }
                PathLine { x: 540 * sc.k; y: 200 * sc.k }
                PathLine { x: 282 * sc.k; y: 206 * sc.k }
            }
        }
    } }
    Image {
        width: parent.width; height: width
        // motore acceso: trema appena; il camper respira piano
        y: sc.kind === "lavoro" ? 0.7 * sc.wave(170) : sc.kind === "riposo" ? 0.8 * sc.wave(6) : 0
        source: sc.kind !== "" ? "img/modi/" + sc.kind + ".png" : ""
        sourceSize: Qt.size(Math.round(width * 2), Math.round(width * 2))
    }
    Glow { visible: sc.kind === "silenzio" && sc.wave(20) > 0; cx: 157; cy: 166; r: 26 * sc.k }
    Glow { visible: sc.kind === "silenzio" && sc.wave(20) <= 0; cx: 263; cy: 166; r: 26 * sc.k }
    Glow { visible: sc.kind === "lavoro"; cx: 139; cy: 78; r: 28 * sc.k; opacity: 0.5 + 0.5 * sc.wave(24) }
    Repeater { model: sc.kind === "riposo" ? [[45, 176], [177, 174]] : []; Glow { required property var modelData; cx: modelData[0]; cy: modelData[1]; r: 38 * sc.k; opacity: 0.55 + 0.2 * sc.wave(4) } }
    // zzz
    Repeater {
        model: sc.kind === "riposo" ? 3 : 0
        Text { required property int index; readonly property real p: (sc.t * 6 + index / 3) % 1
            text: "z"; color: "white"; font.family: Theme.fontDisplay; font.weight: Font.Bold; font.pixelSize: Math.max(1, Math.round((22 + 26 * p) * sc.k)); x: (232 + 44 * p + 8 * Math.sin(p * 9)) * sc.k; y: (52 - 74 * p) * sc.k; opacity: Math.sin(p * Math.PI) }
    }
    // pixel che escono dal gioco
    Repeater {
        model: sc.kind === "gioco" ? 12 : 0
        Rectangle { required property int index; readonly property real p: (sc.t * (4 + index % 3) + sc.rnd(index, 2)) % 1; readonly property real a: sc.rnd(index, 1) - 0.5
            width: (9 + 9 * sc.rnd(index, 3)) * sc.k; height: width; x: (155 + a * (90 + 330 * p)) * sc.k; y: (150 - 190 * p) * sc.k; opacity: Math.sin(p * Math.PI) * 0.95
            color: ["#FF8A1E", "#4DB4FF", "#FFFFFF", "#FFC23A"][index % 4] }
    }
}
