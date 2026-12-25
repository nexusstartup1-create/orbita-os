import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

// La scena degli aggiornamenti, grande quanto la finestra. A terra: la base di lancio su un pianeta piccolo, col numero della versione nel cielo.
// Quando si installa il razzo resta in primo piano ed è il mondo a scorrere: la base, le nuvole, il satellite, il gigante, gli asteroidi, il pianeta nuovo.
//   fase: "fermo" (hai l'ultima) · "cerca" · "pronto" (c'è una versione) · "volo" · "guasto" (server spento, errore)
Item {
    id: v
    property string fase: "fermo"
    property real passo: 0                    // 0–1, solo in volo
    property int tappe: 6
    property bool attiva: visible
    property string scritta                   // il numero gigante
    readonly property bool vola: fase === "volo"
    property real t: 0
    NumberAnimation on t { running: v.attiva; from: 0; to: 3600; duration: 3600000; loops: Animation.Infinite }
    property real q: vola ? passo : 0         // quanta strada è fatta: scorre morbida da una tappa all'altra
    Behavior on q { NumberAnimation { duration: 2600; easing.type: Easing.InOutSine } }
    property real motori: vola ? 1 : 0        // accesi già a terra, mentre si aspetta la password
    Behavior on motori { NumberAnimation { duration: 700 } }
    function liscio(x, a, b) { const k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); }
    function fascia(x, a, b, c, d) { return liscio(x, a, b) * (1 - liscio(x, c, d)); }
    function mesc(a, b, k) { return Qt.rgba(a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k, 1); }
    function caso(n) { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
    readonly property real su: liscio(q, 0.0, 0.17)            // il decollo
    readonly property real alto: liscio(q, 0.08, 0.42)         // dall'aria allo spazio
    readonly property real cx: width * 0.485
    readonly property real scala: Math.max(1080, width * 1.08) / 1800
    readonly property real suolo: height - 208 * scala         // dove poggia il razzo

    Rectangle { id: forma; anchors.fill: parent; radius: 32; visible: false; layer.enabled: true }
    Item {
        anchors.fill: parent
        layer.enabled: true; layer.smooth: true
        layer.effect: MultiEffect { maskEnabled: true; maskSource: forma; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }

        // il cielo: l'ora blu prima dell'alba, poi il buio
        Rectangle { anchors.fill: parent; gradient: Gradient {
            GradientStop { position: 0; color: v.mesc(Qt.color("#060B26"), Qt.color("#02040F"), v.alto) }
            GradientStop { position: 0.42; color: v.mesc(Qt.color("#12308F"), Qt.color("#060B24"), v.alto) }
            GradientStop { position: 0.68; color: v.mesc(Qt.color("#3F7BF0"), Qt.color("#0A1440"), v.alto) }
            GradientStop { position: 0.84; color: v.mesc(Qt.color("#FFC08C"), Qt.color("#101E5C"), v.alto) } } }
        // stelle: in viaggio cadono verso il basso, sempre più lunghe
        Repeater {
            model: 110
            Rectangle {
                required property int index
                readonly property real k: v.caso(index * 3 + 2)
                readonly property real yy: (v.caso(index * 3 + 1) + v.t * v.motori * v.su * (0.05 + 0.22 * k)) % 1
                x: v.caso(index * 3) * v.width; y: yy * (v.height + 60) - 40
                width: index % 13 === 0 ? 2.8 : 1.7; height: width + v.su * v.motori * k * 26; radius: width / 2
                color: index % 8 === 0 ? "#FFD3A0" : "white"
                opacity: (0.20 + 0.65 * v.caso(index * 3 + 5)) * (0.75 + 0.25 * Math.sin(v.t * (1 + k * 2) + index)) * Math.max(v.alto, 1 - Math.min(1, y / (v.height * 0.62)))
            }
        }
        Repeater { model: 3; Rectangle { required property int index; readonly property real d: 1500 + index * 230; width: d; height: d; radius: d / 2; x: v.cx - d / 2; y: v.suolo - 80 - index * 96 + v.su * 900; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14 - index * 0.03) } }

        // ── quello che si incontra per strada ──
        Cosa { nome: "gigante"; size: 330; visible: opacity > 0; opacity: v.fascia(v.q, 0.34, 0.44, 0.66, 0.80); x: v.width * 0.74 - 165 + Math.sin(v.t * 0.3) * 6; y: v.height * (0.36 + (v.q - 0.50) * 2.2) - 165 + Math.sin(v.t * 0.5) * 5 }
        Cosa { nome: "satellite"; size: 150; visible: opacity > 0; opacity: v.fascia(v.q, 0.20, 0.27, 0.42, 0.50); x: v.width * 0.76 - 75 + Math.sin(v.t * 0.35) * 14; y: v.height * (0.30 + (v.q - 0.333) * 3.4) - 75; rotation: Math.sin(v.t * 0.4) * 9 }
        Repeater {
            model: 7
            Cosa { required property int index; readonly property real k: v.caso(index + 40)
                   nome: "asteroide"; size: 34 + 62 * k; visible: opacity > 0; opacity: v.fascia(v.q, 0.54, 0.64, 0.74, 0.86); rotation: v.t * (14 + 26 * k) * (index % 2 ? 1 : -1) + index * 50
                   x: v.width * (0.30 + 0.68 * ((index * 0.381 + 0.1) % 1)); y: ((v.caso(index + 60) + v.t * (0.05 + 0.09 * k)) % 1) * (v.height + 200) - 120 }
        }
        // il pianeta nuovo: prima un punto, poi riempie il cielo
        Item {
            readonly property real k: v.liscio(v.q, 0.62, 1.0)
            readonly property real d: 60 + 400 * k * k
            visible: opacity > 0; opacity: v.liscio(v.q, 0.60, 0.70)
            x: v.width * (0.88 - 0.06 * k) - d / 2; y: v.height * (0.12 + 0.20 * k) - d / 2 + Math.sin(v.t * 0.8) * 4; width: d; height: d
            Repeater { model: 3; Rectangle { required property int index; anchors.centerIn: parent; width: parent.d * (0.92 + index * 0.16) + 6 * Math.sin(v.t * 1.4 + index); height: width; radius: width / 2; color: Qt.rgba(0.35, 0.62, 1, 0.13 - index * 0.035) } }
            Cosa { nome: "meta"; size: parent.d }
        }

        // ── il numero, scritto nel cielo ──
        Text {
            id: num
            x: 42; y: v.height * 0.105
            text: v.scritta
            font.family: Theme.fontDisplay; font.weight: Font.Bold; font.pixelSize: Math.round(Math.min(168, v.width * 0.187)); font.letterSpacing: -5
            color: "white"; opacity: 0.97
            layer.enabled: true; layer.smooth: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: sfuma; maskThresholdMin: 0.0; maskSpreadAtMin: 1.0 }
        }
        Item { id: sfuma; width: num.width; height: num.height; visible: false; layer.enabled: true
               Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0.25; color: "white" } GradientStop { position: 0.95; color: Qt.rgba(1, 1, 1, 0.30) } } } }

        // ── la base di lancio ──
        Rectangle { visible: v.su < 1; readonly property real d: 700; width: d; height: d * 0.36; radius: height / 2; x: v.cx - d / 2; y: v.suolo - 70 + v.su * 900; color: Qt.rgba(1, 0.75, 0.5, 0.10) }
        Item {
            id: terra
            visible: v.su < 1; width: parent.width; height: parent.height; y: v.su * 900
            Image { source: "file:///usr/lib/orbita/app/ui/3d/base.png"; width: 1800 * v.scala; height: sourceSize.width > 0 ? width * sourceSize.height / sourceSize.width : 0; x: v.cx - width / 2; anchors.bottom: parent.bottom; smooth: true; mipmap: true; asynchronous: true }
            // la luce in cima alla torre
            Rectangle { x: v.cx - 259 * v.scala - width / 2; y: v.height - 604 * v.scala - height / 2; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 0.55, 0.15, 0.5); opacity: Math.max(0, Math.sin(v.t * 2.4)) }
            Cosa { visible: v.fase === "fermo"; nome: "bandiera"; size: 96; x: v.cx + 112; y: v.suolo - 76 }
            Cosa { visible: v.fase === "guasto"; nome: "presa"; size: 104; x: v.cx + 112; y: v.suolo - 76 }
            Cosa { visible: v.fase === "cerca"; nome: "lente"; size: 100; x: v.cx + 104 + Math.cos(v.t * 2.2) * 20; y: v.suolo - 150 + Math.sin(v.t * 2.2) * 15 }
        }
        // il vapore: un filo prima di partire, un'onda bianca che si allarga al decollo
        Repeater {
            model: 18
            Cosa {
                required property int index
                readonly property real k: (v.t * (0.22 + 0.5 * v.motori) + index / 18) % 1
                readonly property int lato: index % 2 ? 1 : -1
                nome: "nuvola"; size: 26 + k * (38 + 110 * v.motori)
                visible: opacity > 0 && (v.vola || (v.fase === "pronto" && index % 3 === 0)); opacity: (1 - k) * (0.5 + 0.45 * v.motori) * (1 - v.liscio(v.q, 0.10, 0.19)) * Math.min(1, k * 8)
                x: v.cx + lato * (20 + k * (60 + 260 * v.motori) * (0.5 + 0.5 * v.caso(index))) - size / 2
                y: v.suolo + 6 - size / 2 - k * 30 * v.caso(index + 9) + v.su * 900
            }
        }
        // l'ombra scura sotto alle scritte
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 190; opacity: 0.55 + 0.45 * v.motori; gradient: Gradient { GradientStop { position: 0; color: Qt.rgba(0.02, 0.06, 0.26, 0) } GradientStop { position: 1; color: Qt.rgba(0.02, 0.06, 0.26, 0.62) } } }

        // nuvole lontane, dietro al razzo
        Repeater { model: 5; delegate: nube; }
        // ── il razzo ──
        Item {
            id: razzo
            readonly property real lato: 262 + 14 * v.su
            readonly property real trema: v.motori * (1 - 0.6 * v.alto)
            width: lato; height: lato
            x: v.cx + (v.width * 0.565 - v.cx) * v.su - lato / 2 + trema * Math.sin(v.t * 41) * 1.5 + v.alto * Math.sin(v.t * 0.7) * 9
            y: (v.suolo - 122) * (1 - v.su) + (v.height * 0.49) * v.su - lato / 2 + trema * Math.sin(v.t * 53) * 1.1 + v.alto * Math.sin(v.t * 0.9) * 7
            rotation: 17 * v.liscio(v.q, 0.10, 0.34) + v.alto * Math.sin(v.t * 0.6) * 2.4
            Repeater { model: 18; Rectangle { required property int index; readonly property real d: razzo.lato * (0.2 + index * 0.055); x: razzo.lato / 2 - d / 2; y: razzo.lato * 1.08 - d / 2; width: d; height: d; radius: d / 2; opacity: v.motori * (0.022 + 0.006 * Math.sin(v.t * 37)); color: "#FFA04A" } }
            Loader {
                active: v.attiva && v.motori > 0.02
                x: razzo.lato / 2; y: razzo.lato * 0.86
                sourceComponent: Item {
                    scale: razzo.lato / 112 * v.motori * (0.62 + 0.5 * v.su) * (1 + 0.12 * Math.sin(v.t * 47) + 0.07 * Math.sin(v.t * 83)); transformOrigin: Item.TopLeft
                    component Lingua: Shape { id: li; property real l: 40; property real w: 13; property color c; preferredRendererType: Shape.CurveRenderer
                        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: li.c; PathSvg { path: "M" + -li.w + " 0C" + -li.w * 1.35 + " " + li.l * 0.42 + " " + -li.w * 0.3 + " " + li.l * 0.7 + " 0 " + li.l + "C" + li.w * 0.3 + " " + li.l * 0.7 + " " + li.w * 1.35 + " " + li.l * 0.42 + " " + li.w + " 0Z" } } }
                    Lingua { l: 58; w: 13; c: "#FF7A18" } Lingua { l: 41; w: 9; c: "#FFB52E" } Lingua { l: 24; w: 5; c: "#FFF3CF" }
                }
            }
            Cosa { anchors.fill: parent; size: razzo.lato; nome: "razzo-dritto" }
        }
        // nuvole vicine: passano davanti
        Repeater { model: [11, 12, 13, 14]; delegate: nube }
        Component {
            id: nube
            Cosa {
                required property var modelData
                required property int index
                readonly property bool davanti: modelData > 10
                readonly property real k: v.caso(modelData + 70)
                nome: "nuvola"; size: davanti ? 210 + 120 * k : 90 + 80 * k; visible: opacity > 0; opacity: (davanti ? 0.92 : 0.6) * v.fascia(v.q, 0.05, 0.12, 0.24, 0.33)
                x: v.width * (davanti ? [0.62, 0.84, 0.44, 0.99][index] : 0.12 + 0.2 * index) - size / 2; y: ((v.caso(modelData + 90) + v.t * (davanti ? 0.42 : 0.20) * (0.8 + 0.4 * k)) % 1) * (v.height + size * 2) - size * 1.5
            }
        }

        // ── la rotta, in fondo: una tappa per ogni passo dell'installazione ──
        Item {
            x: 50; width: parent.width - 100; height: 40; y: parent.height - 58; opacity: v.motori
            Rectangle { y: 18; width: parent.width; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.20) }
            Rectangle { y: 18; width: parent.width * v.q; height: 4; radius: 2; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF7A18" } GradientStop { position: 1; color: "#FFC46B" } } }
            Repeater {
                model: v.tappe + 1
                Rectangle {
                    required property int index
                    readonly property real k: index / v.tappe
                    readonly property bool fatto: v.q >= k - 0.01
                    x: parent.width * k - width / 2; y: 20 - height / 2; width: fatto ? 20 : 12; height: width; radius: width / 2
                    Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
                    color: fatto ? "#FF8A1E" : "#1B2C6E"; border.width: 2; border.color: fatto ? "#FFE0BC" : Qt.rgba(1, 1, 1, 0.45)
                    Glyph { visible: parent.fatto; anchors.centerIn: parent; path: "M5 13l4 4L19 7"; size: 11; stroke: 4; color: "white" }
                }
            }
        }
    }
    Rectangle { anchors.fill: parent; radius: 32; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.2) }
}
