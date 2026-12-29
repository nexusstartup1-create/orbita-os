import QtQuick
import QtQuick.Shapes

// Il luogo della modalità accesa (disegni di strumenti/modi-luoghi.py): ognuno ha il suo momento del giorno e qualcosa di vivo.
// Silenzio: le notifiche in coda alla barriera. Lavoro: la torre cresce col tempo. Cinema: il film va. Riposo: il fuoco. Gioco: i cubi saltano.
// Terreno: arco con il punto più alto a 176 e raggio 900, gli stessi numeri del disegno.
Item {
    id: pl
    required property var shell
    property bool live: false
    readonly property string kind: shell.modeInfo.id
    readonly property bool chiaro: kind === "silenzio" || kind === "lavoro"       // cielo chiaro: scritte scure
    readonly property color ink: chiaro ? "#12245A" : "#FFFFFF"
    readonly property bool timed: shell.mode === "lavoro" || shell.modeUntil > 0
    width: 416; height: 260
    property real t: 0
    NumberAnimation on t { running: pl.live && !Theme.fermo; from: 0; to: 1; duration: 24000; loops: Animation.Infinite }
    function wave(n, f) { return Math.sin((t * n + (f || 0)) * Math.PI * 2); }

    Repeater {      // dissolvenza da un luogo all'altro
        model: pl.shell.modes
        Image {
            required property var modelData
            anchors.fill: parent
            source: pl.live || opacity > 0 ? "img/modi/luogo-" + modelData.id + ".png" : ""
            asynchronous: false; smooth: true
            opacity: pl.kind === modelData.id ? 1 : 0; visible: opacity > 0
            z: pl.kind === modelData.id ? 0 : 1        // quello vecchio svanisce sopra il nuovo
            Behavior on opacity { enabled: pl.live; NumberAnimation { duration: 380; easing.type: Easing.InOutQuad } }
        }
    }
    Item {
        anchors.fill: parent; z: 2
        // ── silenzio: le notifiche aspettano ──
        Repeater {
            model: pl.kind === "silenzio" ? Math.min(4, pl.shell.missed) : 0
            Image {
                required property int index
                property real cade: 0
                source: "img/modi/busta.png"; width: 44; height: 34
                x: 218 + index * 40; y: 160 + index % 2 * 3 - 60 * (1 - cade); opacity: Math.min(1, cade * 2); rotation: [-5, 4, -2, 6][index]
                NumberAnimation on cade { from: 0; to: 1; duration: 520; easing.type: Easing.OutBounce }
            }
        }
        // ── lavoro: un piano ogni settimo del tempo ──
        Item {
            id: torre
            visible: pl.kind === "lavoro"
            readonly property real fatto: (1 - pl.shell.modeFrac) * 7
            readonly property int piani: Math.floor(fatto)
            Repeater {
                model: 7
                Image {
                    required property int index
                    source: "img/modi/piano.png"; width: 70; height: 22; x: 283
                    y: 168 - index * 17 - (index < torre.piani ? 0 : 14); opacity: index < torre.piani ? 1 : 0; visible: opacity > 0
                    Behavior on y { NumberAnimation { duration: 500; easing.type: Easing.OutBounce } }
                    Behavior on opacity { NumberAnimation { duration: 200 } }
                }
            }
            // il prossimo piano, appeso alla gru: scende man mano
            Rectangle { x: 317.4; width: 1.6; y: 54; height: Math.max(0, gancio.y - y + 2); color: "#12245A"; visible: gancio.visible }
            Image { id: gancio; visible: pl.shell.modeFrac > 0 && torre.piani < 7; source: "img/modi/piano.png"; width: 70; height: 22; x: 283 + 0.8 * pl.wave(8)
                y: { const giu = 168 - torre.piani * 17 - 3; return 58 + Math.max(0, giu - 58) * (torre.fatto - torre.piani); } }
        }
        // ── cinema: sullo schermo un pianeta e la sua luna, col conto alla rovescia ──
        Item {
            visible: pl.kind === "cinema"
            x: 247; y: 55; width: 150; height: 90; clip: true
            readonly property real s: pl.t * 24 % 12
            readonly property bool conto: s < 3
            Item {      // 3, 2, 1
                anchors.fill: parent; visible: parent.conto
                Rectangle { anchors.centerIn: parent; width: 150; height: 1; color: "#B9AE8F" }
                Rectangle { anchors.centerIn: parent; width: 1; height: 90; color: "#B9AE8F" }
                Rectangle { anchors.centerIn: parent; width: 66; height: 66; radius: 33; color: "transparent"; border.width: 2; border.color: "#12245A" }
                Rectangle { x: 74; y: 45 - 33; width: 2; height: 33; color: "#FF8A1E"; transformOrigin: Item.Bottom; rotation: parent.parent.s % 1 * 360 }
                Text { anchors.centerIn: parent; text: 3 - Math.floor(parent.parent.s); color: "#12245A"; font.family: "Bebas Neue"; font.pixelSize: 50 }
            }
            Rectangle {
                anchors.fill: parent; radius: 5; visible: !parent.conto; color: "#1B3A9E"; clip: true
                Repeater { model: 14; Rectangle { required property int index; x: (index * 53 % 150 - pl.t * 24 * (3 + index % 3) % 150 + 150) % 150; y: index * 37 % 88; width: 1.6 + index % 2; height: width; radius: width; color: "white"; opacity: 0.8 } }
                readonly property real a: pl.t * 24 * 1.4
                Rectangle { width: 13; height: 13; radius: 6.5; color: "#FFFFFF"; x: 75 + 50 * Math.cos(parent.a) - 6.5; y: 45 + 15 * Math.sin(parent.a) - 6.5; z: Math.sin(parent.a) > 0 ? 2 : 0; scale: 1 + 0.25 * Math.sin(parent.a) }
                Rectangle { z: 1; anchors.centerIn: parent; width: 46; height: 46; radius: 23; gradient: Gradient { GradientStop { position: 0; color: "#FFB45C" } GradientStop { position: 1; color: "#F0700A" } } }
            }
        }
        // ── riposo: il fuoco ──
        Item {
            visible: pl.kind === "riposo"; x: 345; y: 190
            Repeater {      // chiarore: tanti cerchi leggeri, così sfuma
                model: 7
                Rectangle { required property int index; readonly property real r: 10 + index * 7 + (1 + index * 0.4) * pl.wave(31, index * 0.07); x: -r; y: -10 - r; width: r * 2; height: width; radius: r; color: Qt.rgba(1, 0.6, 0.18, 0.055) }
            }
            Repeater {      // fiamme: gocce con la punta in su
                model: [["#FF7A12", 20, 1.5, 37], ["#FFB23A", 13, 1.4, 53], ["#FFF0B8", 6.5, 1.35, 41]]
                Item {
                    required property var modelData
                    required property int index
                    width: 1; height: 1
                    transform: Scale { yScale: modelData[2] * (1 + 0.12 * pl.wave(modelData[3], index * 0.3)) }
                    Rectangle { width: parent.modelData[1]; height: width; x: -width / 2 + 0.8 * pl.wave(parent.modelData[3] - 9, parent.index * 0.2); y: -width; radius: width / 2; topLeftRadius: 1; rotation: 45; color: parent.modelData[0] }
                }
            }
            Repeater { model: 5; Rectangle { required property int index; readonly property real p: (pl.t * 11 + index / 5) % 1; width: 2.4; height: 2.4; radius: 1.2; color: "#FFC069"; x: 9 * Math.sin(p * 5 + index * 2) - 1; y: -20 - 54 * p; opacity: 1 - p } }
        }
        // ── il tempo che resta, sull'orizzonte ──
        // ricreato a ogni apertura: uno Shape cambiato a finestra chiusa non si ridisegna
        Loader { anchors.fill: parent; active: pl.live && pl.timed; sourceComponent: Component {
            Shape {
                id: rim
                readonly property real half: Math.asin(200 / 900) * 180 / Math.PI
                readonly property real from: -90 + half - 2 * half * pl.shell.modeFrac
                preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeColor: Qt.rgba(1, 1, 1, 0.35); strokeWidth: 3; capStyle: ShapePath.RoundCap; fillColor: "transparent"; PathAngleArc { centerX: 208; centerY: 1101; radiusX: 900; radiusY: 900; startAngle: -90 - rim.half; sweepAngle: rim.half * 2 } }
                ShapePath { strokeColor: "white"; strokeWidth: 4; capStyle: ShapePath.RoundCap; fillColor: "transparent"; PathAngleArc { centerX: 208; centerY: 1101; radiusX: 900; radiusY: 900; startAngle: rim.from; sweepAngle: Math.max(0.05, rim.half - 90 - rim.from) } }
                Rectangle { readonly property real a: rim.from * Math.PI / 180; width: 13; height: 13; radius: 6.5; color: "#FF8A1E"; border.width: 2.5; border.color: "white"; x: 208 + 900 * Math.cos(a) - 6.5; y: 1101 + 900 * Math.sin(a) - 6.5 }
            }
        } }
    }
    Rectangle { z: 5; anchors.fill: parent; radius: 22; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, Theme.dark ? 0.14 : 0.3) }
}
