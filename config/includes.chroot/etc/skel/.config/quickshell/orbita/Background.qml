import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland

// Sfondo animato di Orbita: lo stesso disegno di docs/wallpaper/orbita.svg (cielo, due orbite,
// pianeta, tutti con centro in (720, 1860) su una tela 1440×900), ridisegnato dal vivo perché la
// luna giri davvero sull'orbita interna (r = 1500). Si adatta allo schermo come "fill": riempie e
// ritaglia al centro. Entrando nel desktop il pianeta sale, le orbite si allargano e la luna arriva.
PanelWindow {
    id: win
    property var shell: null
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: Theme.dark ? "#070D1C" : "#E3EDF8"
    WlrLayershell.namespace: "orbita-sfondo"
    WlrLayershell.layer: WlrLayer.Background
    mask: Region {}

    // tela 1440×900 → schermo
    readonly property real s: Math.max(width / 1440, height / 900)
    readonly property real ox: (width - 1440 * s) / 2
    readonly property real oy: (height - 900 * s) / 2
    function px(x) { return ox + x * s; }
    function py(y) { return oy + y * s; }

    // ── entrata ──
    readonly property bool shown: shell === null || shell.desktopShown
    property real intro: 0                      // 0 → 1 all'entrata
    onShownChanged: if (shown) introAnim.restart(); else { introAnim.stop(); intro = 0; }
    Component.onCompleted: if (shown) introAnim.restart()
    NumberAnimation { id: introAnim; target: win; property: "intro"; from: 0; to: 1; duration: 1600; easing.type: Easing.OutCubic }

    // ── luna: angolo sull'orbita interna; percorre l'arco visibile e ricompare dall'altra parte ──
    readonly property real cx: 720
    readonly property real cy: 1860
    readonly property real span: 0.56            // metà dell'arco visibile, in radianti
    // parte da dove la disegna lo sfondo originale (a sinistra, a ≈ -0.45) e fa un giro dell'arco in 3 minuti
    // Per non far lavorare la scheda video a vuoto la luna non si ridisegna a ogni fotogramma ma a passi
    // di un pixel circa (5 al secondo), e si ferma quando una finestra copre lo schermo o c'è il blocco.
    property real t: 0
    readonly property bool covered: shell !== null && shell.covered
    // sfondo a immagine scelto in Impostazioni: quando è pronto copre il disegno, che si ferma. Se il file manca resta il disegno.
    property int face: 0                        // quale delle due immagini si vede: si dissolvono l'una nell'altra
    readonly property bool pictured: Theme.wallImage !== "" && picture.shown
    // il disegno c'è solo se serve: scelto, o se l'immagine manca. Così all'accensione non lampeggia prima della foto
    property bool drawn: false
    function dress() {
        if (Theme.wallImage === "") { drawn = true; picture.shown = false; return; }
        const next = face === 0 ? pic1 : pic0;
        next.source = Theme.wallImage;
        if (next.status === Image.Ready) turn(next);
    }
    function turn(p) { if (String(p.source) !== Theme.wallImage) return; face = p === pic0 ? 0 : 1; picture.shown = true; }
    Connections { target: Theme; function onWallImageChanged() { win.dress(); } }
    Timer { interval: 1; running: true; onTriggered: win.dress() }
    // ogni passo rifà anche la sfocatura della barra: 5 al secondo, e nessuno se non c'è nessuno al computer
    IdleMonitor { id: away; timeout: 90 }
    Timer {
        interval: 200; repeat: true
        running: win.visible && win.shown && !win.covered && !win.pictured && !away.isIdle
        onTriggered: win.t = (win.t + 0.2 / 300) % 1
    }
    // notte: 0 = giorno, 1 = notte; passa piano dall'uno all'altra
    property real night: Theme.dark ? 1 : 0
    Behavior on night { NumberAnimation { duration: 2500; easing.type: Easing.InOutQuad } }
    readonly property bool still: intro >= 1 && (night === 0 || night === 1)
    function mix(a, b) { const x = Qt.color(a), y = Qt.color(b), n = win.night; return Qt.rgba(x.r + (y.r - x.r) * n, x.g + (y.g - x.g) * n, x.b + (y.b - x.b) * n, x.a + (y.a - x.a) * n); }
    readonly property real a: ((t + 0.275) % 1) * 2 - 1    // -1 … 1 lungo l'arco
    // all'entrata la luna arriva scivolando sull'orbita fino alla sua posizione
    readonly property real moonAngle: -Math.PI / 2 + span * a - (1 - intro) * 0.35

    // centro della luna: sempre esattamente sulla linea dell'orbita interna, anche mentre si allarga all'entrata
    readonly property real moonR: (1300 + (1500 - 1300) * intro) * s
    readonly property real moonD: 22 * s
    readonly property real moonX: px(cx) + moonR * Math.cos(moonAngle)
    readonly property real moonY: py(cy) + moonR * Math.sin(moonAngle)
    PanelWindow {
        id: moon
        screen: win.screen
        // un riquadro fermo con la luna che ci cammina dentro: spostare la finestra a ogni passo farebbe
        // ricomporre tutto lo schermo 10 volte al secondo. Si sposta solo quando la luna arriva al bordo.
        readonly property int box: Math.ceil(win.moonD) + 180
        readonly property real gap: win.moonD / 2 + 3
        property int wx: -99999
        property int wy: -99999
        function follow() {
            const x = win.moonX, y = win.moonY;
            if (x - gap >= wx && x + gap <= wx + box && y - gap >= wy && y + gap <= wy + box) return;
            wx = Math.floor(x - gap - 2);                         // va da sinistra a destra: tutto lo spazio davanti
            wy = Math.floor(y - (win.a < 0 ? box - gap - 2 : gap + 2));  // prima sale, poi scende
        }
        Connections { target: win; function onMoonXChanged() { moon.follow(); } function onMoonYChanged() { moon.follow(); } }
        Component.onCompleted: follow()
        visible: win.drawn && !win.pictured && win.shown && win.intro >= 1 && wx > -box && wx < win.width
        anchors { top: true; left: true }
        margins { left: moon.wx; top: moon.wy }
        implicitWidth: box; implicitHeight: box
        exclusionMode: ExclusionMode.Ignore
        color: "transparent"
        mask: Region {}
        WlrLayershell.namespace: "orbita-luna"
        WlrLayershell.layer: WlrLayer.Background
        MoonDot { size: win.moonD; x: win.moonX - moon.wx - width / 2; y: win.moonY - moon.wy - height / 2 }
    }

    Item {
        id: scene
        anchors.fill: parent
        visible: win.drawn
        // leggero zoom indietro all'entrata
        scale: 1.06 - 0.06 * win.intro
        opacity: 0.35 + 0.65 * Math.min(1, win.intro * 2)

        // cielo, stelle e orbite: fermi, quindi restano in memoria come una sola immagine
        Item {
        anchors.fill: parent
        layer.enabled: win.still
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: win.mix("#F1F6FC", "#050A18") }
                GradientStop { position: 1.0; color: win.mix("#D3E4F5", "#10214A") }
            }
        }

        // stelle: solo di notte, sempre le stesse (posizioni ricavate dal numero)
        Repeater {
            model: win.night > 0 ? 110 : 0
            Rectangle {
                required property int index
                function h(k) { const v = Math.sin((index + 1) * k) * 43758.5453; return v - Math.floor(v); }
                readonly property real d: (h(12.9898) < 0.12 ? 2.4 : h(12.9898) < 0.45 ? 1.6 : 1.0) * Math.max(1, win.s)
                width: d; height: d; radius: d / 2
                x: h(78.233) * win.width
                y: h(37.719) * win.py(610)
                color: h(4.1414) < 0.2 ? "#BCD4FF" : "white"
                opacity: win.night * (0.25 + 0.65 * h(93.989))
            }
        }

        // orbite: si allargano dal pianeta all'entrata (curve vere, lisce anche con raggi enormi)
        Repeater {
            model: [[1700, 0.75], [1500, 1.0]]
            Shape {
                id: orbit
                required property var modelData
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                readonly property real r: (1300 + (modelData[0] - 1300) * win.intro) * win.s
                ShapePath {
                    fillColor: "transparent"
                    strokeColor: Qt.rgba(1, 1, 1, orbit.modelData[1] * (1 - 0.68 * win.night) * Math.min(1, win.intro * 1.5))
                    strokeWidth: Math.max(1, 1.5 * win.s)
                    PathAngleArc { centerX: win.px(win.cx); centerY: win.py(win.cy); radiusX: orbit.r; radiusY: orbit.r; startAngle: 0; sweepAngle: 360 }
                }
            }
        }

        }

        // luna, solo durante l'entrata: poi continua in una finestrella tutta sua (qui sopra), così a ogni
        // passo si ridisegnano pochi pixel e non lo schermo intero. L'orbita sta sempre sopra il pianeta.
        // (Loader e non "visible": anche da nascosta, muovendosi, farebbe ridisegnare tutto lo sfondo)
        Loader {
            active: win.intro < 1
            sourceComponent: MoonDot {
                size: win.moonD
                x: win.moonX - width / 2
                y: win.moonY - height / 2
                opacity: Math.min(1, win.intro * 1.4)
            }
        }

        // pianeta: sale dal basso all'entrata
        Shape {
            id: planet
            anchors.fill: parent
            layer.enabled: win.still
            preferredRendererType: Shape.CurveRenderer
            readonly property real lift: (1 - win.intro) * 140 * win.s
            readonly property real yTop: win.py(560) + lift
            readonly property real yBot: win.py(900) + lift
            ShapePath {
                strokeColor: win.mix("#FFFFFF", "#8FB8FF")
                strokeWidth: Math.max(1, 1.5 * win.s)
                // stessa sfumatura dello SVG: dal bordo (y 560) al fondo dello schermo (y 900)
                fillGradient: LinearGradient {
                    x1: 0; y1: planet.yTop
                    x2: 0; y2: planet.yBot
                    GradientStop { position: 0.0; color: win.mix("#4AA8FF", "#2B6FE0") }
                    GradientStop { position: 0.35; color: win.mix("#1F6FF0", "#123F9E") }
                    GradientStop { position: 0.7; color: win.mix("#1449C9", "#0B2766") }
                    GradientStop { position: 1.0; color: win.mix("#0D2F8F", "#061437") }
                }
                PathAngleArc { centerX: win.px(win.cx); centerY: win.py(win.cy) + planet.lift; radiusX: 1300 * win.s; radiusY: 1300 * win.s; startAngle: 0; sweepAngle: 360 }
            }
        }
    }

    Item {
        id: picture
        property bool shown: false
        anchors.fill: parent
        opacity: shown ? 0.35 + 0.65 * Math.min(1, win.intro * 2) : 0; visible: opacity > 0
        scale: 1.06 - 0.06 * win.intro
        Behavior on opacity { enabled: win.intro >= 1; NumberAnimation { duration: 700; easing.type: Easing.InOutQuad } }
        component Pic: Image { anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; sourceSize.width: Math.min(3840, win.width * (win.screen ? win.screen.devicePixelRatio : 1)); onStatusChanged: if (status === Image.Ready) win.turn(this); else if (status === Image.Error && String(source) === Theme.wallImage) { win.drawn = true; picture.shown = false; } }
        Pic { id: pic0 }
        Pic { id: pic1; opacity: win.face === 1 ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 900; easing.type: Easing.InOutQuad } } }
    }

    component MoonDot: Rectangle {
        property real size
        width: size; height: size; radius: size / 2
        color: win.mix("#1F6FF0", "#DCE7FF")
        border.width: Math.max(1.5, 2 * win.s)
        border.color: win.mix("#FFFFFF", "#F4F8FF")
        antialiasing: true
    }
}
