import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland

// Il cursore di Astro: quando lavora da solo esce dalla goccia, va sulle cose, le preme, e poi ci rientra.
// Non prende né clic né tastiera: il mouse vero resta di chi usa il computer. Il clic lo fa orbita-astro (mani.py), qui si vede soltanto.
PanelWindow {
    id: win
    property bool attivo: false
    property string fa: ""                     // pensa | clic | scrive | fa
    property string testo: ""
    property string passo: ""                  // a che punto è del suo piano: "2/5"
    property bool primo: true                  // nei primi secondi ricorda come fermarlo
    property real px: width / 2
    property real py: -40
    property real curva: 0                     // quanto si scosta dalla linea dritta, a metà strada
    visible: attivo || esce.running
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    mask: Region {}
    WlrLayershell.namespace: "orbita-cursore"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

    onAttivoChanged: {
        if (attivo) { esce.stop(); va.stop(); const w = screen ? screen.width : width, h = screen ? screen.height : height; px = w / 2; py = -40; primo = true; passo = ""; ricorda.restart(); vai(w / 2, Math.min(190, h * 0.2));      /* la finestra può non avere ancora la sua misura */ }
        else { vai(width / 2, -60); esce.restart(); }
    }
    Timer { id: esce; interval: 620 }
    Timer { id: ricorda; interval: 4500; onTriggered: win.primo = false }
    function vai(x, y) {
        va.stop(); const d = Math.hypot(x - px, y - py);
        ax.from = px; ax.to = x; ay.from = py; ay.to = y; ax.duration = ay.duration = ac.duration = Math.max(240, Math.min(560, 200 + d * 0.5)); ac.to = Math.min(70, d * 0.12); va.start();
    }
    function mossa(o) {
        fa = o.fa; if (o.passo) passo = o.passo.length ? o.passo[0] + "/" + o.passo[1] : ""; if (o.fa !== "pensa" || testo === "" || o.testo !== "Penso") testo = o.con ? Tr.t(o.testo, o.con) : Tr.t(o.testo);
        if (o.x !== null && o.x !== undefined) { const s = win.screen; vai(Math.max(8, Math.min(width - 30, o.x - (s ? s.x : 0))), Math.max(8, Math.min(height - 30, o.y - (s ? s.y : 0)))); if (o.fa === "clic") tocca.restart(); }
    }
    Timer { id: tocca; interval: 540; onTriggered: { premi.restart(); onda.restart(); } }
    ParallelAnimation {
        id: va
        NumberAnimation { id: ax; target: win; property: "px"; easing.type: Easing.InOutCubic }
        NumberAnimation { id: ay; target: win; property: "py"; easing.type: Easing.InOutCubic }
        SequentialAnimation { NumberAnimation { id: ac; target: win; property: "curva"; from: 0; duration: 400; easing.type: Easing.OutSine; onDurationChanged: giu.duration = duration / 2 } NumberAnimation { id: giu; target: win; property: "curva"; to: 0; duration: 200; easing.type: Easing.InSine } }
    }
    onCurvaChanged: if (!va.running) curva = 0

    // il cerchio del clic
    Rectangle {
        id: cerchio; property real t: 1
        x: win.px - width / 2; y: win.py - height / 2; width: 12 + 52 * t; height: width; radius: width / 2
        visible: t < 1; color: "transparent"; border.width: 3 * (1 - t) + 1; border.color: Theme.alpha(Theme.accent, 1 - t)
        NumberAnimation on t { id: onda; running: false; from: 0; to: 1; duration: 420; easing.type: Easing.OutCubic }
    }

    Item {
        id: corpo
        x: win.px; y: win.py + win.curva * (va.running ? -1 : 0)
        opacity: win.attivo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: win.attivo ? 160 : 420 } }

        // la freccia, con la punta su 0,0
        Item {
            id: freccia; transformOrigin: Item.TopLeft
            SequentialAnimation { id: premi; NumberAnimation { target: freccia; property: "scale"; to: 0.78; duration: 90; easing.type: Easing.OutQuad } NumberAnimation { target: freccia; property: "scale"; to: 1; duration: 200; easing.type: Easing.OutBack } }
            component Forma: Shape {
                property color tinta; property real bordo: 0
                preferredRendererType: Shape.CurveRenderer
                ShapePath { fillColor: parent ? tinta : tinta; strokeColor: tinta; strokeWidth: bordo; joinStyle: ShapePath.RoundJoin; PathSvg { path: "M3 3 L10.4 27.6 Q11.6 30.6 13.4 27.9 L17.6 20.4 Q18.4 19 19.9 18.4 L27.8 15.4 Q30.8 13.9 27.7 12.6 Z" } }
            }
            Forma { x: 1; y: 3; tinta: "#38061226"; bordo: 7 }
            Forma { tinta: "white"; bordo: 6.5 }
            Forma { tinta: Theme.accent; bordo: 2 }
        }
        // mentre pensa: il pianetino che orbita, come nel logo
        Item {
            x: 16; y: 16; opacity: win.fa === "pensa" ? 1 : 0; visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 200 } }
            property real a: 0
            NumberAnimation on a { from: 0; to: Math.PI * 2; duration: 1500; loops: Animation.Infinite; running: win.visible && win.fa === "pensa" }
            Rectangle { width: 9; height: 9; radius: 4.5; color: "#FF9A3D"; border.width: 1.5; border.color: "white"; x: Math.cos(parent.a) * 27 - 4.5; y: Math.sin(parent.a) * 27 - 4.5 }
        }
        // quello che sta facendo, a parole
        Rectangle {
            id: eti
            readonly property bool sinistra: win.px + 38 + width > win.width - 12
            x: sinistra ? -width - 6 : 34; y: win.py + 64 > win.height ? -38 : 26
            width: Math.min(360, scritta.implicitWidth + 28); height: 34; radius: 17
            color: "#0F1B33"; border.width: 1; border.color: "#33FFFFFF"
            Behavior on width { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            Text { id: scritta; x: 14; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.primo ? Tr.t("Premi Esc per fermarmi") : (win.passo ? win.passo + "  " : "") + win.testo; color: "white"; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold }
        }
    }
}
