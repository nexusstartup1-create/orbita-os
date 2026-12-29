import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Il cursore di Astro: quando lavora da solo esce dal notch, va sulle cose, le preme, e poi ci rientra.
// Ha la stessa sagoma del cursore di Orbita (strumenti/cursore.py), più grande, con la faccia in ombra blu notte e sotto un cartellino che dice che cosa fa.
// Non prende né clic né tastiera: il mouse vero resta di chi usa il computer. Il clic lo fa orbita-astro (mani.py), qui si vede soltanto.
PanelWindow {
    id: win
    property bool attivo: false
    property string fa: ""                     // pensa | clic | scrive | fa
    property string testo: ""
    property string passo: ""                  // a che punto è del suo piano: "2/5"
    property bool primo: true                  // nei primi secondi ricorda come fermarlo
    property real px: largo / 2                // dov'è la punta
    property real py: -40
    property real mx: largo / 2                // dove sta andando: di qui si decide da che parte girarsi
    property real my: -40
    property bool fermo: false                 // Impostazioni → Accessibilità → Meno movimento
    readonly property real largo: screen ? screen.width : width        // la finestra può non avere ancora la sua misura
    readonly property real alto: screen ? screen.height : height
    visible: attivo || esce.running
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    mask: Region {}
    WlrLayershell.namespace: "orbita-cursore"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

    onAttivoChanged: {
        if (attivo) {
            meno.reload(); primo = true; passo = ""; ricorda.restart();
            if (!esce.running) { va.stop(); via = null; px = largo / 2; py = -40; }      // se stava ancora rientrando, riparte da dov'è
            esce.stop(); vai(largo / 2, Math.min(190, alto * 0.2));
        } else { tocca.stop(); esce.restart(); vai(largo / 2, -60); }
    }
    Timer { id: esce; interval: 620 }
    Timer { id: ricorda; interval: 5000; onTriggered: win.primo = false }
    FileView { id: meno; path: Quickshell.env("HOME") + "/.config/orbita/meno-movimento"; printErrors: false; onLoaded: win.fermo = true; onLoadFailed: win.fermo = false }

    // ── il movimento ── parte e arriva da fermo, senza strappi; se il bersaglio cambia in corsa riparte con la velocità che ha già.
    // Una curva sola per tutto il viaggio (quinto grado: posizione, velocità e accelerazione continue), con un piccolo arco di lato.
    property var via: null
    NumberAnimation { id: va; target: win; property: "strada"; from: 0; to: 1 }
    property real strada: 1
    onStradaChanged: if (via) { const p = dove(via, strada); px = p[0]; py = p[1]; }
    function dove(v, s) {
        const f = c => c[0] + s * (c[1] + s * (c[2] + s * (c[3] + s * (c[4] + s * c[5])))), a = 64 * Math.pow(s * (1 - s), 3);
        return [f(v.x) + v.ax * a, f(v.y) + v.ay * a];
    }
    function vai(x, y) {
        const d = Math.hypot(x - px, y - py), T = Math.max(240, Math.min(520, 230 + d * 0.32)); let vx = 0, vy = 0, ux = 0, uy = 0;
        if (va.running && via) {
            const h = 0.002, s = Math.max(h, Math.min(1 - h, strada)), a = dove(via, s - h), b = dove(via, s), c = dove(via, s + h), k = T / via.T;      // velocità e accelerazione di adesso, nel tempo del viaggio nuovo
            vx = (c[0] - a[0]) / (2 * h) * k; vy = (c[1] - a[1]) / (2 * h) * k; ux = (c[0] - 2 * b[0] + a[0]) / (h * h) * k * k; uy = (c[1] - 2 * b[1] + a[1]) / (h * h) * k * k;
        }
        va.stop(); mx = x; my = y;
        if (fermo) { via = null; px = x; py = y; return; }
        if (d < 1 && !vx && !vy) { via = null; px = x; py = y; return; }
        const q = (p, z, v, u) => { const e = z - p; return [p, v, u / 2, 10 * e - 6 * v - 1.5 * u, -15 * e + 8 * v + 1.5 * u, 6 * e - 3 * v - 0.5 * u]; };
        const b = d > 60 ? Math.min(46, d * 0.09) / d * (x < px ? -1 : 1) : 0;                // l'arco passa sempre un po' più in alto della linea dritta
        via = { T: T, x: q(px, x, vx, ux), y: q(py, y, vy, uy), ax: (y - py) * b, ay: -(x - px) * b };
        va.duration = T; va.start();
    }
    function mossa(o) {
        tocca.stop(); fa = o.fa;
        if (o.passo) passo = o.passo.length ? o.passo[0] + "/" + o.passo[1] : "";
        if (o.fa !== "pensa" || testo === "" || o.testo !== "Penso") testo = o.con ? Tr.t(o.testo, o.con) : Tr.t(o.testo);
        if (o.x !== null && o.x !== undefined) {
            const s = win.screen; vai(Math.max(2, Math.min(largo - 3, o.x - (s ? s.x : 0))), Math.max(2, Math.min(alto - 3, o.y - (s ? s.y : 0))));
            if (o.fa === "clic") tocca.restart();
        }
    }
    Timer { id: tocca; interval: 550; onTriggered: premi.restart() }            // il clic vero arriva 620 ms dopo l'annuncio: a quel punto la freccia è giù

    // il cerchio del clic: blu con un filo bianco attorno, così si vede su tutto
    Item {
        id: cerchio
        property real t: 1
        readonly property real r: win.fermo ? 17 : 7 + 21 * t
        x: win.px; y: win.py; visible: t < 1; opacity: win.fermo ? 1 : 1 - t * t
        Rectangle { x: -width / 2; y: -width / 2; width: cerchio.r * 2 + 3; height: width; radius: width / 2; color: "transparent"; border.width: 6; border.color: "#D9FFFFFF" }
        Rectangle { x: -width / 2; y: -width / 2; width: cerchio.r * 2; height: width; radius: width / 2; color: "transparent"; border.width: 3; border.color: Theme.accent }
        NumberAnimation on t { id: onda; running: false; from: 0; to: 1; duration: 440; easing.type: Easing.OutCubic }
    }
    SequentialAnimation {
        id: premi
        NumberAnimation { target: freccia; property: "scale"; to: win.fermo ? 1 : 0.8; duration: 80; easing.type: Easing.OutQuad }
        ScriptAction { script: onda.restart() }
        NumberAnimation { target: freccia; property: "scale"; to: 1; duration: 220; easing.type: Easing.OutCubic }
    }

    Item {
        id: corpo
        x: win.px; y: win.py
        opacity: win.attivo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: win.attivo ? 160 : 420 } }
        // in fondo e a destra si gira, così la punta tocca il bersaglio e il resto rimane nello schermo
        readonly property bool aDestra: win.mx > win.largo - 34
        readonly property bool inFondo: win.my > win.alto - 38
        property real giro: aDestra ? (inFondo ? 180 : 90) : inFondo ? -90 : 0
        Behavior on giro { enabled: !win.fermo; NumberAnimation { duration: 300; easing.type: Easing.InOutCubic } }

        component Sagoma: Shape {
            property real bordo: 0
            property color tinta
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                fillColor: tinta; strokeColor: tinta; strokeWidth: bordo; joinStyle: ShapePath.RoundJoin
                PathSvg { path: "M4.914 5.906 C4.471 4.228 5.147 3.684 6.691 4.474 L17.672 10.091 C20.107 11.336 19.977 12.520 17.328 13.204 L13.314 14.241 C12.933 14.340 12.618 14.627 12.485 14.997 L11.036 19.028 C10.084 21.677 9.060 21.632 8.343 18.910 Z" }
            }
        }
        // la freccia, con la punta su 0,0. I percorsi li scrive «strumenti/cursore.py sagoma»
        Item {
            id: freccia
            transformOrigin: Item.TopLeft
            Item { y: 2; rotation: corpo.giro; transformOrigin: Item.TopLeft                                   // l'ombra resta sotto anche quando si gira
                Item { scale: 1.5; transformOrigin: Item.TopLeft; Sagoma { x: -4.7; y: -3.9; tinta: "#1C06102C"; bordo: 5.6 } Sagoma { x: -4.7; y: -3.9; tinta: "#2606102C"; bordo: 4.2 } } }
            Item { rotation: corpo.giro; transformOrigin: Item.TopLeft
                Item { scale: 1.5; transformOrigin: Item.TopLeft
                    Sagoma { x: -4.7; y: -3.9; tinta: "#660B1F4D"; bordo: 3.9 }
                    Sagoma { x: -4.7; y: -3.9; tinta: "white"; bordo: 2.9 }
                    Sagoma { x: -4.7; y: -3.9; tinta: Theme.accentSoft }
                    Shape { x: -4.7; y: -3.9; preferredRendererType: Shape.CurveRenderer
                        ShapePath { fillColor: "#12306F"; strokeWidth: -1
                            PathSvg { path: "M12.806 14.517 C12.664 14.648 12.552 14.812 12.485 14.997 L11.036 19.028 C10.084 21.677 9.060 21.632 8.343 18.910 L4.914 5.906 C4.692 5.067 4.751 4.511 5.057 4.264 Z" } } }
                }
            }
        }

        // ── il cartellino ── sotto la freccia, mai sul bersaglio; vicino ai bordi scorre di lato, in fondo passa sopra
        Rectangle {
            id: eti
            readonly property bool sopra: win.my > win.alto - 36 - height - 12
            readonly property real tanto: Math.min(360, Math.max(scritta.implicitWidth + (punto.visible ? punto.width + 8 : 0), win.primo ? aiuto.implicitWidth : 0)) + 34 + 16
            property real giu: sopra ? -height - (corpo.inFondo ? 38 : 14) : 36
            Behavior on giu { enabled: !win.fermo; NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
            x: Math.max(12, Math.min(win.largo - 12 - width, win.px + 12)) - win.px; y: giu
            width: tanto; height: win.primo ? 50 : 32; radius: 16
            visible: win.testo !== "" || win.primo
            color: Theme.dark ? "#1A2B52" : "#10204A"; border.width: Theme.alto ? 2 : 1; border.color: Theme.alto ? "white" : "#40FFFFFF"
            Behavior on width { enabled: !win.fermo; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            Behavior on height { enabled: !win.fermo; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

            // che cosa sta facendo, in un segno: il logo con la luna che gira (pensa) o ferma (clic), il cursore del testo (scrive), due punte (fa)
            Item {
                id: icona
                x: 9; y: 7; width: 18; height: 18
                property int battito: 0
                Timer { interval: win.fa === "pensa" ? 40 : 480; repeat: true; running: win.attivo && !win.fermo && win.fa !== "clic" && win.fa !== ""; onTriggered: icona.battito++ }       // a scatti piccoli e radi: lo schermo non si ridisegna sessanta volte al secondo
                Item {
                    anchors.fill: parent; visible: win.fa !== "scrive" && win.fa !== "fa"
                    Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: "white" }
                    Item { anchors.fill: parent; rotation: win.fa === "pensa" ? icona.battito * 9 % 360 : 0
                        Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                            ShapePath { fillColor: "transparent"; strokeColor: "#7CBFFF"; strokeWidth: 2; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: 9; centerY: 9; radiusX: 7.5; radiusY: 7.5; startAngle: -9; sweepAngle: 288 } } }
                        Rectangle { x: 9 + 7.5 * 0.707 - 2.25; y: 9 - 7.5 * 0.707 - 2.25; width: 4.5; height: 4.5; radius: 2.25; color: "white" }
                    }
                }
                Item {
                    anchors.fill: parent; visible: win.fa === "scrive"
                    Rectangle { x: 0; y: 2; width: 18; height: 14; radius: 4; color: "transparent"; border.width: 2; border.color: "#7CBFFF" }
                    Rectangle { x: 5; y: 5.5; width: 2; height: 7; radius: 1; color: "white"; opacity: icona.battito % 2 ? 0 : 1 }
                }
                Repeater { model: 2
                    Shape { required property int index; x: 2 + index * 6; width: 8; height: 18; visible: win.fa === "fa"; opacity: win.fermo || icona.battito % 2 === index ? 1 : 0.45; preferredRendererType: Shape.CurveRenderer
                        ShapePath { fillColor: "transparent"; strokeColor: index ? "white" : "#7CBFFF"; strokeWidth: 2.4; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: "M1.5 4.5 L6 9 L1.5 13.5" } } } }
            }
            Item {
                x: 34; width: parent.width - 34 - 14; height: parent.height; clip: true
                Text { id: punto; visible: win.passo !== ""; y: 16 - height / 2; textFormat: Text.PlainText; text: win.passo; color: "#9CCBFF"; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Bold }
                Text { id: scritta; x: punto.visible ? punto.width + 8 : 0; width: eti.tanto - 48 - x; y: 16 - height / 2; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.testo || Tr.t("Penso"); color: "white"; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { id: aiuto; y: 34 - height / 2; opacity: win.primo ? 1 : 0; visible: opacity > 0; width: eti.tanto - 48; elide: Text.ElideRight; textFormat: Text.PlainText; text: Tr.t("Premi Esc per fermarmi"); color: "#C3D8F5"; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.Medium
                    Behavior on opacity { NumberAnimation { duration: 140 } } }
            }
        }
    }
}
