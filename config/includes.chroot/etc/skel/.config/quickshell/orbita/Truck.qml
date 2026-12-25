import QtQuick
import Quickshell
import Quickshell.Wayland
import "Camion.js" as Camion

// Il camion della spazzatura: quando si svuota il cestino arriva da sinistra correndo sopra il dock,
// si ferma davanti al cassonetto, lo aggancia con le forche, lo solleva sopra la cabina e lo rovescia
// nel cassone (è lì che il cestino si svuota davvero), lo rimette a posto e riparte verso destra.
// È un modello 3D (strumenti/camion3d.py, Blender): qui si scelgono i fotogrammi in /usr/share/orbita/camion:
//   v = ruote che girano · r = le braccia scendono · p/e = su e giù col cassonetto pieno/vuoto · s = si rovescia
// Non prende clic: si vede soltanto.
PanelWindow {
    id: win
    required property var shell
    anchors { bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    implicitHeight: 360
    color: "transparent"
    WlrLayershell.namespace: "orbita-camion"
    WlrLayershell.layer: WlrLayer.Overlay
    mask: Region {}
    visible: shell.truckRunning

    readonly property var m: Camion.M
    // ── dove sono strada e cassonetto, in coordinate di questa finestra ──
    readonly property real top0: (screen ? screen.height : 1080) - height
    readonly property rect tr: shell.trashRect
    readonly property real binX: tr.x + tr.width / 2
    readonly property real binY: tr.y + tr.height - 22 - top0
    readonly property real stopX: binX - m.bin[0]
    readonly property real y0: binY - m.bin[1]                       // con il cassonetto al suo posto, le ruote toccano il bordo del dock
    readonly property real roadY: y0 + m.road

    property real tx: -m.w         // posizione del camion
    property string phase: "v"
    property real f: 0             // fotogramma della fase
    property real pitch: 0         // beccheggio: frenata in avanti, partenza indietro
    property real sag: 0           // sospensioni: quanto pesa davanti (+) o dietro (−)
    property real dust: 0          // 0 → 1: polvere alle ruote quando frena
    property bool moving: false
    property real smokeT: 0
    property real freno: 0         // luci rosse dietro
    property real caduta: 0        // 0 → 1: le cartacce dal cassonetto al cassone
    property real volo: 0          // 0 → 1: il foglio che scappa e plana sulla strada; 1 → 2: il camion riparte e se lo tira dietro
    property real scia: 0          // 0 → 1: polvere della partenza
    property real pulito: 0        // 0 → 1: stelline sul cassonetto rimesso a posto
    NumberAnimation on smokeT { from: 0; to: 1; duration: 1500; loops: Animation.Infinite; running: win.visible }
    readonly property real bob: moving ? 0.9 * Math.sin(tx / 9) : 0
    readonly property string frame: { const n = Math.min(Math.round(f), ({ v: 9, r: 17, s: 19 })[phase] ?? m.np - 1); return "file:///usr/share/orbita/camion/" + phase + (n < 10 ? "0" : "") + n + ".png"; }

    Connections {
        target: win.shell
        function onTruckRunningChanged() { if (win.shell.truckRunning) run.restart(); }
    }

    component Frames: NumberAnimation { target: win; property: "f"; duration: 1000 }
    SequentialAnimation {
        id: run
        ScriptAction { script: { win.tx = -win.m.w; win.phase = "v"; win.f = 0; win.dust = 0; win.pitch = 0; win.sag = 0; win.freno = 0; win.caduta = 0; win.volo = 0; win.scia = 0; win.pulito = 0; } }
        PauseAnimation { duration: 120 }
        // arriva e frena: il muso si abbassa, poi molleggia; un po' di polvere alle ruote
        ScriptAction { script: win.moving = true }
        ParallelAnimation {
            NumberAnimation { target: win; property: "tx"; to: win.stopX; duration: 2300; easing.type: Easing.OutCubic }
            SequentialAnimation { PauseAnimation { duration: 900 } NumberAnimation { target: win; property: "freno"; to: 1; duration: 160 } }
        }
        ScriptAction { script: win.moving = false }
        ParallelAnimation {
            NumberAnimation { target: win; property: "dust"; from: 0; to: 1; duration: 700; easing.type: Easing.OutQuad }
            SequentialAnimation {
                NumberAnimation { target: win; property: "pitch"; to: 2.6; duration: 150; easing.type: Easing.OutQuad }
                NumberAnimation { target: win; property: "pitch"; to: -1.3; duration: 230; easing.type: Easing.InOutQuad }
                NumberAnimation { target: win; property: "pitch"; to: 0; duration: 420; easing.type: Easing.OutElastic; easing.amplitude: 1.2; easing.period: 0.5 }
            }
        }
        // abbassa le forche e aggancia il cassonetto
        ScriptAction { script: { win.freno = 0; win.f = 0; win.phase = "r"; } }
        Frames { from: 0; to: 17; duration: 700; easing.type: Easing.InOutQuad }
        ScriptAction { script: { win.f = 0; win.phase = "p"; win.shell.binHeld = true; } }
        PauseAnimation { duration: 180 }
        // lo solleva sopra la cabina, fino al cassone
        ParallelAnimation {
            Frames { from: 0; to: win.m.np - 1; duration: 1800; easing.type: Easing.InOutCubic }
            SequentialAnimation {       // il peso davanti schiaccia le sospensioni, poi passa dietro
                NumberAnimation { target: win; property: "sag"; to: 2.2; duration: 500; easing.type: Easing.OutQuad }
                NumberAnimation { target: win; property: "sag"; to: -1.4; duration: 1300; easing.type: Easing.InOutQuad }
            }
        }
        // scossone: i sacchi cadono e il cestino si svuota davvero
        ScriptAction { script: { win.f = 0; win.phase = "s"; win.shell.trashDumpNow(); } }
        ParallelAnimation {
            Frames { from: 0; to: 19; duration: 1050 }
            NumberAnimation { target: win; property: "caduta"; from: 0; to: 1; duration: 1250 }
            ScriptAction { script: plana.restart() }
            SequentialAnimation {       // i sacchi cadono nel cassone: tre colpetti
                loops: 3
                NumberAnimation { target: win; property: "sag"; to: -3; duration: 130; easing.type: Easing.OutQuad }
                NumberAnimation { target: win; property: "sag"; to: -0.8; duration: 220; easing.type: Easing.OutBack }
            }
        }
        PauseAnimation { duration: 160 }
        // lo rimette giù al suo posto
        ScriptAction { script: { win.f = win.m.np - 1; win.phase = "e"; } }
        ParallelAnimation {
            Frames { from: win.m.np - 1; to: 0; duration: 1600; easing.type: Easing.InOutCubic }
            NumberAnimation { target: win; property: "sag"; to: 0; duration: 1500; easing.type: Easing.InOutQuad }
        }
        ScriptAction { script: { brilla.restart(); win.shell.binHeld = false; win.f = 17; win.phase = "r"; } }
        Frames { from: 17; to: 0; duration: 650; easing.type: Easing.InOutQuad }
        ScriptAction { script: win.phase = "v" }
        PauseAnimation { duration: 200 }
        // riparte: si siede un attimo indietro
        ScriptAction { script: win.moving = true }
        ParallelAnimation {
            NumberAnimation { target: win; property: "tx"; to: win.width + 20; duration: 1700; easing.type: Easing.InCubic }
            NumberAnimation { target: win; property: "scia"; from: 0; to: 1; duration: 1500 }
            NumberAnimation { target: win; property: "volo"; from: 1; to: 2; duration: 1700; easing.type: Easing.InQuad }
            SequentialAnimation {       // s'impenna un attimo
                NumberAnimation { target: win; property: "pitch"; to: -3.2; duration: 300; easing.type: Easing.OutQuad }
                NumberAnimation { target: win; property: "pitch"; to: 0; duration: 620; easing.type: Easing.OutBack; easing.overshoot: 3 }
            }
        }
        ScriptAction { script: { win.moving = false; win.shell.truckRunning = false; } }
    }

    NumberAnimation { id: plana; target: win; property: "volo"; from: 0; to: 1; duration: 2700; easing.type: Easing.OutSine }
    NumberAnimation { id: brilla; target: win; property: "pulito"; from: 0; to: 1; duration: 900 }

    // ── ombra sul dock ──
    Repeater {
        model: 4
        Rectangle {
            required property int index
            x: win.tx + win.m.sinistra - 4 + index * 5; y: win.roadY - 8 + index * 1.5
            width: win.m.destra - win.m.sinistra + 8 - index * 10; height: 13 - index * 3; radius: height / 2
            color: "black"; opacity: 0.13
        }
    }

    // ── fumo dallo scarico: sbuffi morbidi che salgono, si gonfiano e svaniscono ──
    Repeater {
        model: 7
        Item {
            id: puff
            required property int index
            readonly property real k: (win.smokeT + index / 7) % 1
            readonly property real sz: 7 + k * 24
            x: win.tx + win.m.nero[0] - k * (win.moving ? 46 : 9) + 4 * Math.sin(index * 2 + k * 5)
            y: win.y0 + win.m.nero[1] + win.bob - 3 - k * 42
            opacity: (1 - k) * Math.min(1, k * 8) * (win.moving ? 0.5 : 0.3)
            Rectangle { width: puff.sz; height: width; radius: width / 2; x: -width / 2; y: -width / 2; color: "#C9D1DC"; opacity: 0.5 }
            Rectangle { width: puff.sz * 0.7; height: width; radius: width / 2; x: -width / 2; y: -width / 2 - 1; color: "#EEF2F7"; opacity: 0.7 }
        }
    }

    // ── fari: di sera illuminano la strada davanti ──
    Canvas {
        visible: Theme.dark
        x: win.tx + win.m.fari[0][0]; y: win.y0 + win.bob + win.m.fari[0][1] - 40
        width: 210; height: 120
        onPaint: {
            const c = getContext("2d"), g = c.createLinearGradient(0, 0, width, 0); c.reset();
            g.addColorStop(0, "rgba(255,240,200,0.42)"); g.addColorStop(1, "rgba(255,240,200,0)");
            c.fillStyle = g; c.beginPath(); c.moveTo(0, 34); c.lineTo(width, 14); c.lineTo(width, height); c.lineTo(0, 47); c.fill();
        }
    }
    // ── il camion ──
    Item {
        x: win.tx; y: win.y0 + win.bob
        width: win.m.w; height: win.m.h
        transform: Rotation { origin.x: (win.m.sinistra + win.m.destra) / 2; origin.y: win.m.road; angle: win.pitch + win.sag * 0.35 }
        // in marcia: i dieci fotogrammi delle ruote restano caricati, se ne accende uno per volta
        Loader {
            active: win.visible
            anchors.fill: parent
            sourceComponent: Item {
                visible: win.phase === "v"
                readonly property int n: ((Math.round(win.tx / win.m.passo * 10) % 10) + 10) % 10
                Repeater {
                    model: 10
                    Image { required property int index; anchors.fill: parent; source: "file:///usr/share/orbita/camion/v0" + index + ".png"; visible: parent.n === index; cache: false; smooth: true; mipmap: true }
                }
            }
        }
        Image { anchors.fill: parent; visible: win.phase !== "v"; source: win.visible && win.phase !== "v" ? win.frame : ""; cache: false; smooth: true; mipmap: true }
        // lampeggianti: si accendono uno per volta
        Repeater {
            model: win.m.lampi
            Item {
                id: lampo
                required property var modelData
                required property int index
                x: modelData[0]; y: modelData[1]
                opacity: Math.pow(Math.max(0, Math.sin((win.smokeT * 2 + index) * Math.PI)), 2)
                Repeater {
                    model: [[44, 0.10], [28, 0.20], [16, 0.42], [8, 0.8]]
                    Rectangle { required property var modelData; width: modelData[0]; height: width; radius: width / 2; x: -width / 2; y: -width / 2; color: modelData[0] < 10 ? "#FFF3C8" : "#FFB020"; opacity: modelData[1] }
                }
            }
        }
    }

    // ── luci dello stop ──
    Repeater {
        model: [[46, 0.12], [26, 0.25], [12, 0.75]]
        Rectangle { required property var modelData; width: modelData[0]; height: width; radius: width / 2; x: win.tx + win.m.sinistra - 9 - width / 2; y: win.y0 + win.bob + 196 - height / 2; color: modelData[0] < 14 ? "#FFB0A0" : "#FF3B2E"; opacity: win.freno * modelData[1] }
    }

    // ── le cartacce: cadono dal cassonetto rovesciato dentro il cassone, ognuna col suo giro ──
    Repeater {
        model: [["#F4F6FA", 9, 9, 5], ["#FFFFFF", 12, 8, 1], ["#2F7BF5", 6, 11, 3], ["#F4C542", 9, 5, 3], ["#FFFFFF", 8, 8, 4], ["#3AB98A", 7, 5, 3], ["#D9E2EF", 13, 9, 1], ["#FF8A1E", 6, 10, 3], ["#F4F6FA", 10, 10, 5], ["#B98754", 10, 8, 1], ["#FFFFFF", 7, 10, 1]]
        Rectangle {
            id: pezzo
            required property var modelData
            required property int index
            readonly property real k: Math.max(0, Math.min(1, (win.caduta * 1.6 - index * 0.055) / 1))
            readonly property real h: Math.sin(index * 4.7)          // da che parte va
            width: modelData[1]; height: modelData[2]; radius: modelData[3]; color: modelData[0]; border.width: 0.5; border.color: "#40203050"
            x: win.tx + 96 + h * 9 + k * (12 + h * 26) - width / 2
            y: win.y0 + 84 - Math.sin(Math.min(1, k * 2.4) * Math.PI) * 5 + k * k * 52
            rotation: k * (240 + index * 70) * (index % 2 ? 1 : -1)
            visible: k > 0 && k < 1
            opacity: k > 0.9 ? (1 - k) * 10 : 1
        }
    }
    // ── un foglio scappa: plana sulla strada e quando il camion riparte gli corre dietro ──
    Rectangle {
        id: foglio
        readonly property real k: Math.min(1, win.volo)
        readonly property real c: Math.max(0, win.volo - 1)
        readonly property real x0: win.stopX + 92
        visible: win.volo > 0 && win.volo < 2 && win.shell.truckRunning
        width: 15; height: 11; radius: 1.5; color: "white"; border.width: 0.7; border.color: "#9FB2CF"
        x: x0 - 118 * k + 17 * Math.sin(k * 11) * (1 - k * 0.6) + c * c * (win.width - x0 + 260)
        y: win.y0 + 74 + (win.roadY - win.y0 - 86) * k * k - Math.abs(Math.sin(c * 15)) * 34 * Math.min(1, c * 5)
        transform: Scale { origin.x: 7; origin.y: 5; yScale: 0.35 + 0.65 * Math.abs(Math.cos(win.volo * 8)) }
        rotation: 26 * Math.sin(k * 11 + 0.8) * (1 - k * 0.7) + c * 900
        Column { x: 3; y: 3; spacing: 1.6; Repeater { model: 3; Rectangle { required property int index; width: index === 2 ? 5 : 9; height: 1; color: "#7DA6E8" } } }
    }
    // ── stelline: il cassonetto è pulito ──
    Repeater {
        model: 6
        Item {
            id: stella
            required property int index
            readonly property real a: index / 6 * 2 * Math.PI + 0.4
            readonly property real k: Math.max(0, Math.min(1, win.pulito * 1.3 - index * 0.05))
            x: win.binX + Math.cos(a) * (18 + k * 26); y: win.binY - 26 + Math.sin(a) * (14 + k * 22)
            visible: k > 0 && k < 1; opacity: Math.sin(k * Math.PI); scale: 0.5 + Math.sin(k * Math.PI) * (index % 2 ? 0.6 : 1); rotation: k * 90
            Rectangle { anchors.centerIn: parent; width: 14; height: 3; radius: 1.5; color: "#FFE9A8" }
            Rectangle { anchors.centerIn: parent; width: 3; height: 14; radius: 1.5; color: "#FFE9A8" }
            Rectangle { anchors.centerIn: parent; width: 5; height: 5; radius: 2.5; color: "white" }
        }
    }
    // ── polvere della partenza: resta lì dove le ruote hanno spinto ──
    Repeater {
        model: 12
        Rectangle {
            required property int index
            readonly property real k: Math.max(0, Math.min(1, win.scia * 1.5 - index * 0.04))
            readonly property real sz: 6 + k * (16 + index % 4 * 6)
            width: sz; height: sz; radius: sz / 2; color: index % 3 ? "#E3E9F1" : "#CBD5E2"
            x: win.stopX + win.m.sinistra + 12 + index * 9 - k * (26 + index % 3 * 14) - sz / 2
            y: win.roadY - 5 - k * (10 + index % 5 * 6) - sz / 2
            opacity: k > 0 && k < 1 ? (1 - k) * 0.55 : 0
        }
    }

    // ── polvere alle ruote quando frena ──
    Repeater {
        model: 9
        Rectangle {
            required property int index
            readonly property real sz: 5 + win.dust * (12 + index % 3 * 5)
            width: sz; height: sz; radius: sz / 2
            color: "#DDE4ED"
            x: win.tx + win.m.sinistra + 12 + index * (win.m.destra - win.m.sinistra - 20) / 8 + win.dust * (index % 2 ? 16 : -8) - sz / 2
            y: win.roadY - 5 - win.dust * (8 + index % 4 * 3) - sz / 2
            opacity: win.dust > 0 && win.dust < 1 ? (1 - win.dust) * 0.5 : 0
        }
    }
}
