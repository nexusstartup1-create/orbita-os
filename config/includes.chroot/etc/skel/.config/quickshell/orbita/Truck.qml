import QtQuick
import Quickshell
import Quickshell.Wayland
import "Camion.js" as Camion

// Il camion della spazzatura: quando si svuota il cestino arriva da sinistra correndo sopra il dock,
// si ferma davanti al cassonetto, lo aggancia con le forche, lo solleva sopra la cabina e lo rovescia
// nel cassone (è lì che il cestino si svuota davvero), lo rimette a posto e riparte verso destra.
// È un modello 3D (strumenti/camion3d.py, Blender): dondolii, scossoni e rifiuti che cadono sono calcolati lì, 60 fotogrammi al secondo,
// e qui scorrono a velocità vera, uno dopo l'altro (/usr/share/orbita/camion):
//   v = ruote che girano · r = le braccia scendono (e all'indietro risalgono) · p = su e si rovescia · e = giù, vuoto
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
    // ── la pellicola: r, poi p, poi e, poi r all'indietro. −1 = in marcia (fotogrammi v)
    readonly property int inizioP: m.nr
    readonly property int inizioE: inizioP + m.np
    readonly property int inizioR: inizioE + m.ne
    readonly property int quanti: inizioR + m.nr
    property real f: -1
    readonly property int ora: f < 0 ? -1 : Math.min(quanti - 1, Math.floor(f))
    property int mostra: -1        // quello che si vede davvero: se il disco è in ritardo si tiene l'ultimo pronto
    readonly property string phase: mostra < 0 ? "v" : mostra < inizioP || mostra >= inizioR ? "r" : mostra < inizioE ? "p" : "e"
    onPhaseChanged: { if (shell.truckRunning) shell.binHeld = phase === "p" || phase === "e"; if (phase === "p") scintilla.restart(); }
    function file(n) {
        const [c, k] = n < inizioP ? ["r", n] : n < inizioE ? ["p", n - inizioP] : n < inizioR ? ["e", n - inizioE] : ["r", quanti - 1 - n];
        return "file:///usr/share/orbita/camion/" + c + String(k).padStart(3, "0") + ".png";
    }
    function scegli() {            // il più recente già pronto
        if (ora < 0) { mostra = -1; return; }
        let b = -1;
        for (let i = 0; i < rullo.count; i++) { const q = rullo.itemAt(i); if (q && q.pronto && q.n <= ora && q.n > b) b = q.n; }
        if (b >= 0) mostra = b;
    }
    onOraChanged: scegli()

    property real pitch: 0         // beccheggio: frenata in avanti, partenza indietro
    property real sag: 0           // sospensioni: quanto pesa davanti (+) o dietro (−)
    property real dust: 0          // 0 → 1: polvere alle ruote quando frena
    property bool moving: false
    property bool slitta: false    // le ruote sono bloccate
    property real smokeT: 0
    property real freno: 0         // luci rosse dietro
    property real volo: 0          // 0 → 1: il foglio che scappa e plana sulla strada; 1 → 2: il camion riparte e se lo tira dietro
    property real tonfo: 0         // 0 → 1: la nuvoletta che esce dal cassone quando ci cadono i rifiuti
    property real rutto: 0         // 0 → 1: lo sbuffo dallo scarico quando il compattatore schiaccia
    property real scintille: 0     // 0 → 1: le forche agganciano
    property real scia: 0          // 0 → 1: polvere della partenza
    property real pulito: 0        // 0 → 1: stelline sul cassonetto rimesso a posto
    NumberAnimation on smokeT { from: 0; to: 1; duration: 1500; loops: Animation.Infinite; running: win.visible }
    readonly property real bob: moving ? 0.9 * Math.sin(tx / 9) : 0
    Connections {
        target: win.shell
        function onTruckRunningChanged() { if (win.shell.truckRunning) run.restart(); }
    }

    component Va: NumberAnimation { target: win }
    component Peso: NumberAnimation { target: win; property: "sag" }
    readonly property real fot: 1000 / m.fps
    SequentialAnimation {
        id: run
        ScriptAction { script: { win.tx = -win.m.w; win.f = -1; win.mostra = -1; win.slitta = false; win.dust = win.pitch = win.sag = win.freno = win.volo = win.scia = win.pulito = win.tonfo = win.rutto = win.scintille = 0; } }
        PauseAnimation { duration: 80 }
        // arriva veloce e inchioda: il muso si tuffa, va lungo di un soffio, poi rincula e si siede
        ScriptAction { script: win.moving = true }
        ParallelAnimation {
            Va { property: "tx"; to: win.stopX + 8; duration: 1500; easing.type: Easing.OutQuad }
            SequentialAnimation {
                PauseAnimation { duration: 820 }
                ScriptAction { script: win.slitta = true }
                ParallelAnimation {
                    Va { property: "freno"; to: 1; duration: 90 }
                    Va { property: "pitch"; to: 3.4; duration: 620; easing.type: Easing.OutCubic }
                    Va { property: "dust"; from: 0; to: 1; duration: 1100; easing.type: Easing.OutQuad }
                    SequentialAnimation {
                        PauseAnimation { duration: 680 }
                        ParallelAnimation {
                            Va { property: "tx"; to: win.stopX; duration: 420; easing.type: Easing.InOutSine }
                            SequentialAnimation {
                                Va { property: "pitch"; to: -1.7; duration: 260; easing.type: Easing.InOutSine }
                                Va { property: "pitch"; to: 0.6; duration: 220; easing.type: Easing.InOutSine }
                                Va { property: "pitch"; to: 0; duration: 180; easing.type: Easing.InOutSine }
                            }
                        }
                    }
                }
            }
        }
        ScriptAction { script: { win.moving = false; win.slitta = false; } }
        // la pellicola scorre dritta, a velocità vera: tutto il resto le va a tempo
        ParallelAnimation {
            Va { property: "f"; from: 0; to: win.quanti; duration: win.quanti * win.fot }
            Va { property: "freno"; to: 0; duration: 400 }
            SequentialAnimation {
                PauseAnimation { duration: win.inizioP * win.fot }
                ParallelAnimation {
                    SequentialAnimation {       // il peso davanti schiaccia le sospensioni, poi passa dietro
                        PauseAnimation { duration: 300 }
                        Peso { to: 5; duration: 260; easing.type: Easing.OutQuad }
                        Peso { to: -2.5; duration: 640; easing.type: Easing.InOutSine }
                        Peso { to: 0.8; duration: 200; easing.type: Easing.InOutSine }
                        Peso { to: 0; duration: 120; easing.type: Easing.InOutSine }
                    }
                    SequentialAnimation {       // tre scossoni: al primo il cestino si svuota davvero
                        PauseAnimation { duration: win.m.scosse[0] * 1000 }
                        ScriptAction { script: { win.shell.trashDumpNow(); plana.restart(); } }
                        SequentialAnimation {
                            loops: 3
                            Peso { to: -5; duration: 90; easing.type: Easing.OutQuad }
                            Peso { to: 1; duration: 150; easing.type: Easing.InOutSine }
                        }
                        Peso { to: 0; duration: 240; easing.type: Easing.OutBack }
                    }
                    SequentialAnimation { PauseAnimation { duration: win.m.scosse[1] * 1000 + 150 } Va { property: "tonfo"; from: 0; to: 1; duration: 1300; easing.type: Easing.OutQuad } }
                    SequentialAnimation { PauseAnimation { duration: win.m.np * win.fot + 420 } Va { property: "rutto"; from: 0; to: 1; duration: 1200; easing.type: Easing.OutQuad } }
                    // giù: frena, e il coperchio sbatte
                    SequentialAnimation {
                        PauseAnimation { duration: (win.m.np + win.m.botto * win.m.fps) * win.fot }
                        ParallelAnimation {
                            SequentialAnimation {
                                Peso { to: 4; duration: 110; easing.type: Easing.OutQuad }
                                Peso { to: -1.5; duration: 220; easing.type: Easing.InOutSine }
                                Peso { to: 0; duration: 260; easing.type: Easing.InOutSine }
                            }
                        }
                    }
                    SequentialAnimation { PauseAnimation { duration: (win.m.np + win.m.ne) * win.fot } ScriptAction { script: brilla.restart() } }
                }
            }
        }
        ScriptAction { script: win.f = -1 }
        // riparte: si carica all'indietro, poi s'impenna e scappa
        ParallelAnimation {
            Va { property: "tx"; to: win.stopX - 9; duration: 240; easing.type: Easing.InOutSine }
            Va { property: "pitch"; to: 1.4; duration: 240; easing.type: Easing.InOutSine }
        }
        ScriptAction { script: win.moving = true }
        ParallelAnimation {
            Va { property: "tx"; to: win.width + 20; duration: 1450; easing.type: Easing.InQuad }
            Va { property: "scia"; from: 0; to: 1; duration: 1450 }
            Va { property: "volo"; from: 1; to: 2; duration: 1450; easing.type: Easing.InQuad }
            SequentialAnimation {
                Va { property: "pitch"; to: -6; duration: 260; easing.type: Easing.OutCubic }
                Va { property: "pitch"; to: 1.4; duration: 460; easing.type: Easing.InOutSine }
                Va { property: "pitch"; to: 0; duration: 300; easing.type: Easing.InOutSine }
            }
        }
        ScriptAction { script: { win.moving = false; win.shell.binHeld = false; win.shell.truckRunning = false; } }
    }

    NumberAnimation { id: plana; target: win; property: "volo"; from: 0; to: 1; duration: 2700; easing.type: Easing.OutSine }
    NumberAnimation { id: brilla; target: win; property: "pulito"; from: 0; to: 1; duration: 900 }
    NumberAnimation { id: scintilla; target: win; property: "scintille"; from: 0; to: 1; duration: 420 }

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
        // quando frena ruota sulle ruote davanti, quando s'impenna su quelle dietro; il peso invece lo fa dondolare al centro
        transform: [
            Rotation { origin.x: win.m.sinistra + (win.m.destra - win.m.sinistra) * (win.pitch > 0 ? 0.77 : 0.22); origin.y: win.m.road; angle: win.pitch },
            Rotation { origin.x: (win.m.sinistra + win.m.destra) / 2; origin.y: win.m.road - 14; angle: win.sag * 0.35 }
        ]
        // in marcia: i dieci fotogrammi delle ruote restano caricati, se ne accende uno per volta
        Loader {
            active: win.visible
            anchors.fill: parent
            sourceComponent: Item {
                visible: win.phase === "v"
                property int fermo: 0
                readonly property int gira: ((Math.round(win.tx / win.m.passo * 10) % 10) + 10) % 10
                readonly property int n: win.slitta ? fermo : gira
                Connections { target: win; function onSlittaChanged() { if (win.slitta) fermo = gira; } }
                Repeater {
                    model: 10
                    Image { required property int index; anchors.fill: parent; source: "file:///usr/share/orbita/camion/v0" + index + ".png"; visible: parent.n === index; cache: false; smooth: true; mipmap: true }
                }
            }
        }
        // il rullo: dodici fotogrammi per volta, caricati in anticipo e in disparte, così nessuno fa aspettare lo schermo
        Repeater {
            id: rullo
            model: win.visible ? 12 : 0
            Image {
                required property int index
                readonly property int da: Math.max(0, win.ora - 2)
                readonly property int n: da + ((index - da) % 12 + 12) % 12
                readonly property bool pronto: status === Image.Ready
                onProntoChanged: if (pronto) win.scegli()
                anchors.fill: parent; visible: win.mostra === n
                source: n < win.quanti ? win.file(n) : ""
                asynchronous: true; cache: false; smooth: true; mipmap: true
            }
        }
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

    // ── la nuvoletta dal cassone, e lo sbuffo dallo scarico quando il compattatore schiaccia ──
    component Nuvola: Repeater {
        id: nuvola
        property real k: 0
        property real cx: 0
        property real cy: 0
        property real largo: 60
        property real alto: 34
        property color tinta: "#E3E9F1"
        model: 9
        Rectangle {
            required property int index
            readonly property real k: Math.max(0, Math.min(1, nuvola.k * 1.35 - index % 3 * 0.1))
            readonly property real sz: 6 + k * (16 + index % 4 * 5)
            width: sz; height: sz; radius: sz / 2; color: nuvola.tinta
            x: nuvola.cx + (index / 8 - 0.5) * nuvola.largo * (0.45 + k * 0.55) - sz / 2
            y: nuvola.cy - k * nuvola.alto * (0.6 + index % 4 * 0.2) - sz / 2
            visible: k > 0 && k < 1; opacity: (1 - k) * Math.min(1, k * 7) * 0.5
        }
    }
    Nuvola { k: win.tonfo; cx: win.tx + win.m.cassone[0]; cy: win.y0 + win.m.cassone[1]; largo: 96 }
    Nuvola { k: win.rutto; cx: win.tx + win.m.nero[0]; cy: win.y0 + win.m.nero[1] - 2; largo: 22; alto: 62; tinta: "#8D97A6" }
    // ── scintille: le forche agganciano ──
    Repeater {
        model: 9
        Rectangle {
            required property int index
            readonly property real a: -2.9 + index * 0.33
            readonly property real k: win.scintille
            width: 7 * (1 - k * 0.6); height: 2; radius: 1; color: index % 2 ? "#FFE9A8" : "#FFB020"
            x: win.binX - 20 + Math.cos(a) * k * (26 + index % 3 * 9); y: win.binY - 24 + Math.sin(a) * k * (24 + index % 3 * 8) + k * k * 22
            rotation: a * 57.3; visible: k > 0 && k < 1; opacity: 1 - k * k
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
