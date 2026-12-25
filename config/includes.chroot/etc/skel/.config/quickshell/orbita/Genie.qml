import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland

// Riduci a icona (tastino ambra: il plugin delle barre manda l'evento "orbitariduci"; senza plugin, orbita-riduci → ipc "riduci"):
// la finestra viene fotografata, si rimpicciolisce e scende nel dock, accanto al cestino.
// Cliccandola nel dock fa il percorso inverso e torna al suo posto.
// Le finestre ridotte stanno nello spazio speciale "ridotte" di Hyprland.
PanelWindow {
    id: win
    required property var shell

    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "orbita-genie"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}          // non prende mai i clic
    visible: phase !== "" || snapping      // resta (invisibile) finché la miniatura non è pronta

    property string phase: ""      // "" · "pronta" · "foto" · "giu" · "su"
    property string addr: ""       // indirizzo Hyprland (0x…) della finestra in movimento
    property rect from: Qt.rect(0, 0, 0, 0)

    function norm(a) { return String(a || "").replace(/^0x/, ""); }
    function findTl(a) {
        const t = Hyprland.toplevels.values;
        for (let i = 0; i < t.length; i++) if (norm(t[i].address) === norm(a)) return t[i];
        return null;
    }
    readonly property real sx: win.screen ? win.screen.x : 0
    readonly property real sy: win.screen ? win.screen.y : 0

    function hide(a) { Hyprland.dispatch("movetoworkspacesilent special:ridotte,address:0x" + norm(a)); }

    // il clic nel tastino arriva da qui, senza processi in mezzo:  indirizzo,x,y,larghezza,altezza
    Connections {
        target: Hyprland
        function onRawEvent(e) {
            if (e.name === "orbitalascia") { if (win.phase === "pronta") win.phase = ""; return; }
            if (e.name !== "orbitariduci" && e.name !== "orbitapronta") return;
            const p = String(e.data).split(",");
            if (p.length !== 5) return;
            const info = { address: "0x" + p[0], at: [+p[1], +p[2]], size: [+p[3], +p[4]] };
            if (e.name === "orbitariduci") win.lower(info); else win.ready(info);
        }
    }
    // il mouse è sul tastino: la foto si fa adesso, di nascosto, e al clic la finestra parte senza aspettare
    function ready(info) {
        if (win.phase !== "") return;
        const tl = findTl(info.address);
        if (!tl || !tl.wayland) return;
        snapped = false;
        win.addr = info.address;
        win.from = Qt.rect(info.at[0] - sx, info.at[1] - sy, info.size[0], info.size[1]);
        ghost.x = info.at[0] - sx; ghost.y = info.at[1] - sy; ghost.width = info.size[0]; ghost.height = info.size[1]; ghost.opacity = 0.004;   // a zero non verrebbe disegnata, e la foto non arriverebbe
        photo.visible = false;
        shot.captureSource = tl.wayland;
        win.phase = "pronta";
        shot.captureFrame();
    }
    // un clic non si perde mai: quello che si stava muovendo arriva subito a destinazione
    function settle() {
        if (win.phase === "foto") { noPhoto.stop(); hide(win.addr); }
        else if (win.phase === "giu") down.stop();
        else if (win.phase === "su") { if (up.running) { up.stop(); bringBack(); } fadeOut.stop(); photo.visible = false; }
        win.phase = "";
    }

    // ── giù nel dock ──
    function minimize(json) {
        let info = null;
        try { info = JSON.parse(json); } catch (e) {}
        if (info && info.address) lower(info);
    }
    function lower(info) {
        const done = win.phase === "pronta" && norm(win.addr) === norm(info.address) && shot.hasContent;
        if (win.phase !== "") settle();
        win.addr = info.address;
        win.from = Qt.rect(info.at[0] - sx, info.at[1] - sy, info.size[0], info.size[1]);
        const r = Object.assign({}, win.shell.minRects); r[norm(info.address)] = { x: from.x, y: from.y, width: from.width, height: from.height };   // una copia: win.from cambia con la prossima finestra
        win.shell.minRects = r;
        ghost.x = from.x; ghost.y = from.y; ghost.width = from.width; ghost.height = from.height; ghost.opacity = 1;
        photo.visible = false;
        if (done) { fly(); return; }
        snapped = false;
        const tl = findTl(info.address);
        shot.captureSource = tl && tl.wayland ? tl.wayland : null;
        if (shot.captureSource === null) { hide(info.address); return; }
        win.phase = "foto";
        shot.captureFrame();
        noPhoto.restart();
    }
    Timer {   // appena aperta, la superficie può perdere la prima richiesta: si riprova finché la foto c'è
        interval: 25; repeat: true
        running: (win.phase === "pronta" || win.phase === "foto") && !shot.hasContent
        onTriggered: shot.captureFrame()
    }
    Timer {   // se la foto non arriva, la finestra va via senza animazione
        id: noPhoto
        interval: 140
        onTriggered: if (win.phase === "foto") { win.hide(win.addr); win.phase = ""; }
    }
    // la miniatura per il dock, in un file della sessione (cartella privata, in memoria): l'immagine tenuta da Qt sparisce dopo poco
    property bool snapped: false
    property bool snapping: false
    function snap() {
        const key = norm(win.addr), file = Quickshell.env("XDG_RUNTIME_DIR") + "/orbita-ridotta-" + key + ".png";
        const k = Math.min(1, 720 / Math.max(1, from.width));
        snapping = true; snapEnd.restart();
        shot.grabToImage(res => {
            snapping = false;
            if (norm(win.addr) !== key || !res.saveToFile(file)) return;
            snapped = true;
            const m = Object.assign({}, win.shell.minShots); m[key] = { url: "file://" + file }; win.shell.minShots = m;
        }, Qt.size(Math.round(from.width * k), Math.round(from.height * k)));
    }
    Timer { id: snapEnd; interval: 600; onTriggered: win.snapping = false }
    function fly() {
        noPhoto.stop();
        win.phase = "giu";
        if (!snapped) snap();
        hide(win.addr);
        const t = win.shell.minTarget;
        const w = 40, h = Math.max(24, Math.min(40, 40 * from.height / Math.max(1, from.width)));
        toX.to = t.x >= 0 ? t.x + 4 : from.x + from.width / 2;
        toY.to = t.y >= 0 ? t.y + (44 - h) / 2 : win.height;
        toW.to = w; toH.to = h;
        down.start();
    }
    ParallelAnimation {
        id: down
        NumberAnimation { id: toX; target: ghost; property: "x"; duration: 230; easing.type: Easing.InOutCubic }
        NumberAnimation { id: toY; target: ghost; property: "y"; duration: 230; easing.type: Easing.InQuad }
        NumberAnimation { id: toW; target: ghost; property: "width"; duration: 230; easing.type: Easing.OutCubic }
        NumberAnimation { id: toH; target: ghost; property: "height"; duration: 230; easing.type: Easing.InOutCubic }
        SequentialAnimation {
            PauseAnimation { duration: 170 }
            NumberAnimation { target: ghost; property: "opacity"; to: 0; duration: 60 }
        }
        onFinished: win.phase = ""
    }

    // ── su dal dock (clic sulla miniatura): from = riquadro della miniatura sullo schermo ──
    function restore(a, slot) {
        if (win.phase !== "") settle();
        const key = norm(a);
        const back = win.shell.minRects[key];
        const pic = win.shell.minShots[key];
        win.addr = "0x" + key;
        if (!back || !pic) { bringBack(); return; }
        photo.source = pic.url;
        photo.visible = true;
        ghost.x = slot.x; ghost.y = slot.y; ghost.width = slot.width; ghost.height = slot.height; ghost.opacity = 1;
        upX.to = back.x; upY.to = back.y; upW.to = back.width; upH.to = back.height;
        win.phase = "su";
        up.start();
    }
    function bringBack() {
        const ws = Hyprland.focusedWorkspace ? Hyprland.focusedWorkspace.id : 1;
        Hyprland.dispatch("movetoworkspace " + ws + ",address:" + win.addr);
        Hyprland.dispatch("focuswindow address:" + win.addr);
        const m = Object.assign({}, win.shell.minShots); delete m[norm(win.addr)]; win.shell.minShots = m;
    }
    ParallelAnimation {
        id: up
        NumberAnimation { id: upX; target: ghost; property: "x"; duration: 200; easing.type: Easing.InOutCubic }
        NumberAnimation { id: upY; target: ghost; property: "y"; duration: 200; easing.type: Easing.OutCubic }
        NumberAnimation { id: upW; target: ghost; property: "width"; duration: 200; easing.type: Easing.InOutCubic }
        NumberAnimation { id: upH; target: ghost; property: "height"; duration: 200; easing.type: Easing.InOutCubic }
        onFinished: { win.bringBack(); fadeOut.start(); }
    }
    SequentialAnimation {
        id: fadeOut
        PauseAnimation { duration: 40 }   // la finestra vera compare sotto la foto
        NumberAnimation { target: ghost; property: "opacity"; to: 0; duration: 70 }
        ScriptAction { script: { photo.visible = false; win.phase = ""; } }
    }

    Item {
        id: ghost
        ScreencopyView {
            id: shot
            // misura fissa, e si rimpicciolisce con una scala: così la miniatura viene giusta anche a volo iniziato
            width: win.from.width; height: win.from.height
            transform: Scale { xScale: ghost.width / Math.max(1, win.from.width); yScale: ghost.height / Math.max(1, win.from.height) }
            visible: !photo.visible
            live: false
            onHasContentChanged: {
                if (hasContent && win.phase === "foto") win.fly();
                else if (hasContent && win.phase === "pronta") win.snap();
            }
        }
        Image {
            id: photo
            anchors.fill: parent
            visible: false
            smooth: true; cache: false
            fillMode: Image.Stretch
        }
    }
}
