import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland

// Widget della scrivania: oggetti in 3D (img/oggetti, disegnati da strumenti/oggetti3d.py) su una griglia di caselle.
// Ogni widget ha una o più forme (1×1, 2×1, 2×2 caselle) e una grandezza dal 75% al 200%, a quarti di casella;
// la griglia si compone da sola, in ordine di lettura, riempiendo i buchi. 4 colonne, 2 sugli schermi piccoli.
// Ridimensionare: la maniglia nell'angolo, al passaggio del mouse. Tirando verso il quadrato cambia anche forma.
//
// Personalizzare: tieni premuto su un widget (o tasto destro sulla scrivania → "Modifica widget").
// I widget tremano: trascinali per cambiare ordine, "−" li toglie;
// sotto compaiono "Aggiungi widget", il lato (sinistra/destra), chiaro/scuro e Tr.t("Fine").
// Tutto si salva in ~/.config/orbita/widget.json.
PanelWindow {
    id: win
    property var shell: null
    anchors.top: true
    anchors.left: side !== "destra"
    anchors.right: side === "destra"
    margins.top: 40 - pad
    margins.left: 40 - pad
    margins.right: 40 - pad
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: (editing ? Math.max(gridW, 470) : gridW) + pad * 2 + agio
    implicitHeight: gridH + pad * 2 + (editing ? 14 + bar.height + (galleryOpen ? 12 + gallery.height : 0) : 0) + (ridim ? 440 : 0)
    // spazio per ridimensionare: a sinistra solo mentre si tira; a destra sempre, perché allargarsi lì sposterebbe tutto sotto il mouse
    property bool ridim: false
    readonly property int agio: ridim || side === "destra" ? 300 : 0
    color: "transparent"
    WlrLayershell.namespace: "orbita-widgets"
    WlrLayershell.layer: WlrLayer.Bottom
    // chi ha appena scritto in un widget e apre un'app vuole scrivere lì: all'apertura di una finestra la tastiera si cede
    property bool cede: false
    property string nuova: ""
    WlrLayershell.keyboardFocus: cede ? WlrKeyboardFocus.None : WlrKeyboardFocus.OnDemand
    Connections {
        target: Hyprland
        function onRawEvent(e) {
            if (e.name !== "openwindow" || !everything.Window.active) return;
            win.nuova = e.data.split(",")[0]; win.cede = true; riprendi.restart();
        }
    }
    Timer { id: riprendi; interval: 120; onTriggered: { Hyprland.dispatch("focuswindow address:0x" + win.nuova); win.cede = false; } }
    mask: Region { item: everything }
    Item {     // le ombre non rubano i clic alle icone della scrivania lì accanto
        id: everything
        anchors.fill: parent
        anchors.margins: win.editing ? 0 : win.pad - 8
        anchors.leftMargin: (win.editing ? 0 : win.pad - 8) + (win.side === "destra" && !win.ridim ? win.agio : 0)
    }

    // ── misure della griglia ──
    readonly property int pad: 26                       // margine per le ombre degli oggetti
    readonly property int cell: 132
    readonly property int gap: 12
    readonly property int cols: (screen && screen.width < 1280) ? 2 : 4
    readonly property int quarto: (cell + gap) / 4      // la griglia vera è a quarti di casella
    function lungo(q) { return q * quarto - gap; }
    readonly property int gridW: cols * cell + (cols - 1) * gap
    readonly property int gridH: lungo(Math.max(4, placed.rows))
    readonly property real gridX: side === "destra" ? width - pad - gridW : pad
    readonly property real gridY: pad
    readonly property int tileRadius: 32              // angoli delle caselle, belli tondi come le icone dell'iPhone

    // la scrivania lascia libere le caselle sotto la griglia
    readonly property rect myRect: Qt.rect(side === "destra" ? (screen ? screen.width : 1920) - 40 - gridW : 40, 40, gridW, gridH)
    onMyRectChanged: if (shell) shell.widgetRect = myRect
    onShellChanged: if (shell) { shell.widgetRect = myRect; rimettiMinuti(); }
    property int minutiSalvati: 0
    function rimettiMinuti() { if (shell && minutiSalvati && !shell.focusRun && shell.focusLeft === shell.focusTotal) { shell.focusTotal = minutiSalvati * 60; shell.focusLeft = shell.focusTotal; } }

    // ── stato: lato, tema, elenco dei widget ──
    property string side: "sinistra"
    property bool darkPick: false                      // scelti scuri a mano; col tema scuro lo sono comunque
    readonly property bool dark: darkPick || Theme.dark
    readonly property bool editing: shell !== null && shell.widgetEdit
    readonly property bool shown: shell === null || shell.desktopShown
    property bool galleryOpen: false
    onEditingChanged: if (!editing) galleryOpen = false

    // colori che seguono chiaro/scuro
    readonly property color ink: dark ? "#FFFFFF" : "#131A26"
    readonly property color muted: dark ? Qt.rgba(1, 1, 1, 0.72) : "#4B5668"
    readonly property color subtle: dark ? Qt.rgba(1, 1, 1, 0.5) : "#7C8799"
    readonly property color carta: "#12245A"           // inchiostro sulla carta: gli oggetti hanno i loro colori, chiaro o scuro

    readonly property color rosso: "#CF1420"           // il calendario: rosso, bianco e nero
    readonly property color nero: "#17171A"
    function festa(d) {
        if (Tr.codice !== "it") return d.getDay() === 0 || (d.getDate() === 1 && d.getMonth() === 0) || (d.getDate() === 25 && d.getMonth() === 11);     // fuori dall'Italia: domeniche, Capodanno e Natale      // domeniche, feste nazionali, Pasqua e Pasquetta
        if (d.getDay() === 0 || ["1-1", "6-1", "25-4", "1-5", "2-6", "15-8", "1-11", "8-12", "25-12", "26-12"].indexOf(d.getDate() + "-" + (d.getMonth() + 1)) >= 0) return true;
        const a = d.getFullYear(), g = a % 19, c = Math.floor(a / 100), h = (c - Math.floor(c / 4) - Math.floor((8 * c + 13) / 25) + 19 * g + 15) % 30;
        const i = h - Math.floor(h / 28) * (1 - Math.floor(29 / (h + 1)) * Math.floor((21 - g) / 11)), j = (a + Math.floor(a / 4) + i + 2 - c + Math.floor(c / 4)) % 7, l = i - j;
        const m = 3 + Math.floor((l + 40) / 44), p = new Date(a, m - 1, l + 28 - 31 * Math.floor(m / 4) + 1);      // lunedì dell'Angelo
        return d.getMonth() === p.getMonth() && d.getDate() === p.getDate();
    }

    // catalogo: nome, icona, colore e misure possibili (la prima è quella di partenza)
    readonly property var defs: ({
        ora:        { nome: Tr.t("Ora"),        o: "orologio",   sizes: [[2, 1], [1, 1], [2, 2]] },
        calendario: { nome: Tr.t("Calendario"), o: "strappo_largo", sizes: [[2, 1], [1, 1], [2, 2]] },
        luna:       { nome: Tr.t("Luna"),       o: "luna",       sizes: [[1, 1]] },
        focus:      { nome: Tr.t("Timer"),      o: "timer",      sizes: [[1, 1]] },
        nota:       { nome: Tr.t("Nota"),       o: "foglietto",  sizes: [[2, 1], [2, 2]] },
        dafare:     { nome: Tr.t("Da fare"),    o: "cartella",   sizes: [[2, 1], [2, 2]] },
        computer:   { nome: Tr.t("Computer"),   o: "monitor",    sizes: [[1, 1]] },
        disco:      { nome: Tr.t("Disco"),      o: "dischetto",  sizes: [[1, 1]] },
        sicurezza:  { nome: Tr.t("Sicurezza"),  o: "lucchetto",  sizes: [[1, 1]] },
        rete:       { nome: Tr.t("Rete"),       o: "router",     sizes: [[1, 1]] }
    })
    readonly property var defaultList: ["ora", "calendario", "nota", "dafare"]
    readonly property var tolti: ["luna", "focus", "computer", "disco"]      // non più sulla scrivania di partenza: restano in "Aggiungi widget"
    // widget salvati prima della 0.8 (caselle di vetro): chi non li aveva toccati ha la scrivania nuova,
    // gli altri tengono il loro ordine e le loro misure
    function converti(o) {
        if (!o || o.v === 4 || !Array.isArray(o.widget)) return o;
        const n = vecchie(o);      // fino alla 0.9.43 c'erano anche luna, timer, computer e disco: via una volta sola, chi li riaggiunge li tiene
        if (!n.widget) return n;
        const L = n.widget.filter(w => w && tolti.indexOf(w.k) < 0);
        if (L.map(w => w.k).join(",") === "ora,nota,calendario,dafare" && L.every(w => !w.t)) return { lato: n.lato, scuro: n.scuro, minuti: n.minuti };
        return { lato: n.lato, scuro: n.scuro, minuti: n.minuti, widget: L };
    }
    function vecchie(o) {
        if (o.v === 3 || !Array.isArray(o.widget)) return o;
        if (o.v === 2) {      // prima del calendario a strappo: la scrivania mai cambiata prende quella nuova
            if (o.widget.map(w => w && w.k).join(",") === "musica,ora,calendario,focus,nota,computer,disco" && o.widget.every(w => !w.t)) return { lato: o.lato, scuro: o.scuro };
            return { lato: o.lato, scuro: o.scuro, widget: o.widget.filter(w => w).map(w => ({ k: w.k, t: w.k === "calendario" && w.t ? 2 : w.t })) };
        }
        const vecchi = "ora,cpu,calendario,memoria,disco,nota,sicurezza,focus";
        if (o.widget.map(w => w && w.k).join(",") === vecchi && o.widget.every(w => !w.t)) return { lato: o.lato, scuro: o.scuro };
        const mis = { ora: [1, 0, 2], calendario: [2, 0], nota: [0, 1] };
        return { lato: o.lato, scuro: o.scuro, widget: o.widget.filter(w => w).map(w => ({ k: w.k === "cpu" || w.k === "memoria" ? "computer" : w.k, t: (mis[w.k] || [])[w.t || 0] || 0 })) };
    }

    ListModel { id: tiles }
    property int rev: 0
    property bool loaded: false

    // posiziona i widget: il primo posto libero in ordine di lettura dove la casella ci sta
    readonly property var placed: {
        rev;
        const C = cols * 4, occ = {}, out = [];
        let maxR = 0;
        for (let i = 0; i < tiles.count; i++) {
            const it = tiles.get(i), d = defs[it.k];
            const sz = d.sizes[Math.min(it.t, d.sizes.length - 1)];
            const g = Math.min(it.s, Math.floor(C / sz[0])), w = sz[0] * g, h = sz[1] * g;
            let done = false;
            for (let r = 0; !done && r < 240; r++)
                for (let c = 0; c <= C - w && !done; c++) {
                    let free = true;
                    for (let dy = 0; dy < h && free; dy++)
                        for (let dx = 0; dx < w && free; dx++)
                            if (occ[(c + dx) + "," + (r + dy)]) free = false;
                    if (!free) continue;
                    for (let dy = 0; dy < h; dy++) for (let dx = 0; dx < w; dx++) occ[(c + dx) + "," + (r + dy)] = true;
                    out.push({ i: i, c: c, r: r, w: w, h: h });
                    maxR = Math.max(maxR, r + h);
                    done = true;
                }
        }
        return { tiles: out, rows: maxR };
    }

    FileView {
        id: store
        path: Quickshell.env("HOME") + "/.config/orbita/widget.json"
        printErrors: false
        onLoaded: { try { win.apply(win.converti(JSON.parse(text()))); } catch (e) { win.apply(null); } }
        onLoadFailed: win.apply(null)
    }
    Timer { interval: 600; running: true; onTriggered: if (!win.loaded) win.apply(null) }
    function apply(o) {
        if (loaded && o === null) return;
        loaded = true;
        side = (o && o.lato === "destra") ? "destra" : "sinistra";
        darkPick = !!(o && o.scuro);
        minutiSalvati = o && o.minuti >= 5 && o.minuti <= 90 ? Math.round(o.minuti) : 25;
        rimettiMinuti();
        tiles.clear();
        const list = (o && Array.isArray(o.widget)) ? o.widget : defaultList.map(k => ({ k: k, t: 0 }));
        const seen = {};
        for (const w of list) if (w && defs[w.k] && !seen[w.k]) { seen[w.k] = true; tiles.append({ k: w.k, t: Math.max(0, Number(w.t) || 0), s: Math.max(3, Math.min(8, Math.round(Number(w.s)) || 4)) }); }
        rev++;
    }
    function save() {
        const list = [];
        for (let i = 0; i < tiles.count; i++) list.push({ k: tiles.get(i).k, t: tiles.get(i).t, s: tiles.get(i).s });
        store.setText(JSON.stringify({ v: 4, lato: side, scuro: darkPick, minuti: shell ? Math.round(shell.focusTotal / 60) : 25, widget: list }, null, 1));
    }
    function changed() { rev++; save(); }
    function has(k) { rev; for (let i = 0; i < tiles.count; i++) if (tiles.get(i).k === k) return true; return false; }

    // rilascio dopo un trascinamento: il widget prende il posto di quello sotto il suo centro
    function drop(i, cx, cy) {
        const tc = Math.floor((cx - gridX) / quarto), tr = Math.floor((cy - gridY) / quarto);
        const T = placed.tiles.slice().sort((a, b) => a.r - b.r || a.c - b.c);
        let j = -1;
        for (const q of T) if (q.i !== i && tc >= q.c && tc < q.c + q.w && tr >= q.r && tr < q.r + q.h) { j = q.i; break; }
        if (j < 0) {
            j = tiles.count - 1;
            for (const q of T) if (q.i !== i && (q.r > tr || (q.r === tr && q.c > tc))) { j = q.i > i ? q.i - 1 : q.i; break; }
        }
        if (j !== i && j >= 0) { tiles.move(i, j, 1); changed(); }
    }

    // la forma e la grandezza più vicine a un riquadro di w×h punti; t: la forma di adesso, che a parità resta
    function vicina(k, t, w, h) {
        let m = null;
        defs[k].sizes.forEach((sz, i) => {
            const bw = lungo(sz[0] * 4), bh = lungo(sz[1] * 4), max = Math.min(8, Math.floor(cols * 4 / sz[0])) / 4;
            const g = Math.max(0.75, Math.min(max, (w * bw + h * bh) / (bw * bw + bh * bh)));
            const d = Math.hypot(w - bw * g, h - bh * g) - (i === t ? 14 : 0);
            if (!m || d < m.d) m = { d: d, t: i, g: g, s: Math.round(g * 4), w: bw * g, h: bh * g };
        });
        return m;
    }
    function misura(i, t, s) {
        const prima = Math.min(s, tiles.get(i).s);
        tiles.setProperty(i, "t", t); tiles.setProperty(i, "s", s); rev++;
        while (screen && gridH > screen.height - 160 && tiles.get(i).s > prima) { tiles.setProperty(i, "s", tiles.get(i).s - 1); rev++; }      // non oltre il dock
        changed();
    }

    function apri(...c) { Quickshell.execDetached(c); }
    function cap(s) { return s.length ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
    readonly property var it: Tr.loc
    SystemClock { id: clock; precision: SystemClock.Seconds; enabled: win.live }

    // ── dati: processore, memoria, disco ──
    readonly property bool fwOn: win.shell !== null && win.shell.fwOn

    property real cpu: 0
    property real mem: 0
    property var storia: []                            // processore: una misura ogni 3 secondi
    property real disk: 0
    property int diskFreeGb: 0
    property int diskTotGb: 0
    property var lastCpu: null
    function spazio(g) { return g >= 1000 ? (g / 1024).toFixed(1).replace(".0", "").replace(".", Tr.loc.decimalPoint) + " TB" : g + " GB"; }
    Process {
        id: sys
        command: ["sh", "-c", "head -1 /proc/stat; grep -E '^(MemTotal|MemAvailable):' /proc/meminfo; df -Pk / | tail -1"]
        stdout: StdioCollector {
            onStreamFinished: {
                const L = this.text.trim().split("\n");
                if (L.length < 4) return;
                const c = L[0].trim().split(/\s+/).slice(1).map(Number);
                const idle = c[3] + (c[4] || 0), tot = c.reduce((a, b) => a + b, 0);
                if (win.lastCpu) {
                    const dt = tot - win.lastCpu[1], di = idle - win.lastCpu[0];
                    if (dt > 0) { win.cpu = Math.max(0, Math.min(1, 1 - di / dt)); win.storia = win.storia.concat([win.cpu]).slice(-40); }
                }
                win.lastCpu = [idle, tot];
                const mt = Number(L[1].split(/\s+/)[1]), ma = Number(L[2].split(/\s+/)[1]);
                if (mt > 0) win.mem = 1 - ma / mt;
                const d = L[3].trim().split(/\s+/);
                const dSize = Number(d[1]), dUsed = Number(d[2]);
                if (dSize > 0) { win.disk = dUsed / dSize; win.diskFreeGb = Math.round((dSize - dUsed) / 1048576); win.diskTotGb = Math.round(dSize / 1048576); }
            }
        }
    }
    readonly property bool live: shown && !(shell !== null && shell.covered)      // non si vedono: non lavorano
    Timer { interval: 3000; running: win.live && (win.has("computer") || win.has("disco")); repeat: true; triggeredOnStart: true; onTriggered: sys.running = true }

    // ── dati: rete (velocità e connessione) ──
    property real rxRate: 0
    property real txRate: 0
    property var lastNet: null
    property string netName: ""
    property string netKind: ""
    function speed(b) { return b >= 1048576 ? (b / 1048576).toFixed(1).replace(".", Tr.loc.decimalPoint) + " MB/s" : Math.round(b / 1024) + " KB/s"; }
    Process {
        id: net
        command: ["sh", "-c", "cat /proc/net/dev; echo ==; LC_ALL=C nmcli -t -f TYPE,STATE,CONNECTION dev 2>/dev/null | grep ':connected:' | head -1"]
        stdout: StdioCollector {
            onStreamFinished: {
                const parts = this.text.split("==");
                let rx = 0, tx = 0;
                for (const l of parts[0].split("\n")) {
                    const m = l.match(/^\s*([^:\s]+):\s*(.*)$/);
                    if (!m || m[1] === "lo") continue;
                    const f = m[2].trim().split(/\s+/).map(Number);
                    rx += f[0] || 0; tx += f[8] || 0;
                }
                const now = Date.now();
                if (win.lastNet) {
                    const dt = (now - win.lastNet[2]) / 1000;
                    if (dt > 0) {
                        win.rxRate = Math.max(0, (rx - win.lastNet[0]) / dt);
                        win.txRate = Math.max(0, (tx - win.lastNet[1]) / dt);
                    }
                }
                win.lastNet = [rx, tx, now];
                const c = (parts[1] || "").trim().split(":");
                win.netKind = c[0] || "";
                win.netName = c[0] === "wifi" ? c.slice(2).join(":") : c[0] === "ethernet" ? Tr.t("Via cavo") : c[0] ? c.slice(2).join(":") : Tr.t("Non connesso");
            }
        }
    }
    Timer { interval: 3000; running: win.live && win.has("rete"); repeat: true; triggeredOnStart: true; onTriggered: net.running = true }

    function tempo(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }

    // ════════════════ le caselle ════════════════
    Repeater {
        model: tiles
        delegate: Item {
            id: tile
            required property int index
            required property string k
            required property int t
            required property int s
            readonly property var d: win.defs[k]
            readonly property bool tacche: k === "ora" && tw === th      // quadrato: il quadrante con le tacche
            readonly property var p: win.placed.tiles[index] || ({ c: 0, r: 0, w: 4, h: 4 })
            property var tira: null                           // mentre si ridimensiona: forma e misure del momento (win.vicina)
            property bool molla: true
            readonly property var forma: d.sizes[tira ? tira.t : Math.min(t, d.sizes.length - 1)]
            readonly property int tw: forma[0]
            readonly property int th: forma[1]
            readonly property real homeW: win.lungo(p.w)
            readonly property real homeH: win.lungo(p.h)
            readonly property real homeX: win.gridX + p.c * win.quarto
            readonly property real homeY: win.gridY + p.r * win.quarto
            readonly property bool versoSinistra: win.side === "destra"      // attaccati al bordo destro si cresce dall'altra parte
            x: homeX + (tira && versoSinistra ? homeW - tira.w : 0); y: homeY
            width: tira ? tira.w : homeW
            height: tira ? tira.h : homeH
            Behavior on x { enabled: tile.entered && tile.molla; SpringAnimation { spring: 3; damping: 0.32; epsilon: 0.3 } }
            Behavior on y { enabled: tile.entered && tile.molla; SpringAnimation { spring: 3; damping: 0.32; epsilon: 0.3 } }
            Behavior on width { enabled: tile.entered && tile.molla; SpringAnimation { spring: 3; damping: 0.32; epsilon: 0.3 } }
            Behavior on height { enabled: tile.entered && tile.molla; SpringAnimation { spring: 3; damping: 0.32; epsilon: 0.3 } }
            z: ma.dragging || tira ? 10 : 0

            // spostamento durante il trascinamento e all'entrata
            property real dx: 0
            property real dy: 0
            property bool entered: false
            Timer { id: enterTimer; interval: 550 + tile.index * 70; running: win.shown; onTriggered: tile.entered = true }
            Connections {
                target: win
                function onShownChanged() { if (!win.shown) tile.entered = false; else enterTimer.restart(); }
            }
            property real enterOff: entered ? 0 : 22
            Behavior on enterOff { SpringAnimation { spring: 2.6; damping: 0.28; epsilon: 0.2 } }
            transform: Translate { x: tile.dx; y: tile.dy + tile.enterOff }
            opacity: entered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
            ParallelAnimation {
                id: settle
                NumberAnimation { target: tile; property: "dx"; to: 0; duration: 320; easing.type: Easing.OutCubic }
                NumberAnimation { target: tile; property: "dy"; to: 0; duration: 320; easing.type: Easing.OutCubic }
            }

            // si alza al passaggio del mouse; trema in modalità modifica
            HoverHandler { id: hov }
            readonly property bool lifted: hov.hovered && !win.editing && !win.ridim
            scale: (entered ? 1 : 0.9) * (ma.dragging ? 1.06 : lifted ? 1.03 : 1)
            Behavior on scale { SpringAnimation { spring: 3.5; damping: 0.3; epsilon: 0.002 } }
            SequentialAnimation on rotation {
                running: win.editing && !ma.dragging && !tile.tira
                loops: Animation.Infinite
                NumberAnimation { to: 1.1; duration: 120 + (tile.index % 3) * 15; easing.type: Easing.InOutSine }
                NumberAnimation { to: -1.1; duration: 120 + (tile.index % 3) * 15; easing.type: Easing.InOutSine }
                onRunningChanged: if (!running) tile.rotation = 0
            }

            Rectangle {   // quadrante dell'orologio: bianco pieno (nero col tema scuro)
                anchors.fill: parent
                visible: tile.tacche
                radius: win.tileRadius * Math.min(1.5, tile.width / (tile.tw * win.cell))
                color: win.dark ? "#0B0D12" : "#FFFFFF"
                border.width: 1
                border.color: win.dark ? Qt.rgba(1, 1, 1, 0.10) : Qt.rgba(0, 0, 0, 0.10)
                Behavior on color { ColorAnimation { duration: 300 } }
            }
            // tenere premuto: modalità modifica; in modifica: trascinare
            MouseArea {
                id: ma
                anchors.fill: parent
                pressAndHoldInterval: 450
                cursorShape: win.editing ? (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor) : carico.item && carico.item.tocca ? Qt.PointingHandCursor : Qt.ArrowCursor
                property point start
                property bool dragging: false
                onClicked: if (!win.editing && carico.item && carico.item.tocca) carico.item.tocca()
                onPressAndHold: if (!win.editing && win.shell) win.shell.widgetEdit = true
                onPressed: (m) => { start = mapToItem(win.contentItem, m.x, m.y); dragging = false; settle.stop(); }
                onPositionChanged: (m) => {
                    if (!win.editing || !pressed) return;
                    const q = mapToItem(win.contentItem, m.x, m.y);
                    const ddx = q.x - start.x - tile.dx, ddy = q.y - start.y - tile.dy;
                    if (!dragging && Math.hypot(q.x - start.x, q.y - start.y) > 6) dragging = true;
                    if (dragging) { tile.dx += ddx; tile.dy += ddy; }
                }
                onReleased: {
                    if (dragging) win.drop(tile.index, tile.homeX + tile.dx + tile.width / 2, tile.homeY + tile.dy + tile.height / 2);
                    dragging = false;
                    settle.restart();
                }
            }

            // contenuto del widget
            Loader {
                id: carico
                anchors.centerIn: parent
                // il quadrante si disegna a ogni misura; gli oggetti sono fatti per la misura di partenza e si ingrandiscono interi
                readonly property real fattore: tile.tacche ? 1 : Math.min(tile.width / win.lungo(tile.tw * 4), tile.height / win.lungo(tile.th * 4))
                width: tile.tacche ? tile.width : win.lungo(tile.tw * 4)
                height: tile.tacche ? tile.height : win.lungo(tile.th * 4)
                scale: fattore
                property int tw: tile.tw
                property int th: tile.th
                enabled: !win.editing
                sourceComponent: ({ ora: tile.tacche ? cOra : cPalette, calendario: cCal, computer: cComputer, nota: cNota, disco: cDisco,
                                    sicurezza: cSic, focus: cFocus, rete: cRete, luna: cLuna, dafare: cFare })[tile.k]
            }

            // comandi della modalità modifica
            Rectangle {   // togli
                x: -7; y: -7
                width: 24; height: 24; radius: 12
                color: win.dark ? "#3A4250" : "#E6EBF2"
                border.width: 1; border.color: Qt.rgba(0, 0, 0, 0.12)
                visible: win.editing
                scale: win.editing ? 1 : 0
                Behavior on scale { SpringAnimation { spring: 4; damping: 0.3 } }
                Rectangle { anchors.centerIn: parent; width: 10; height: 2; radius: 1; color: win.dark ? "white" : Theme.ink }
                MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: { tiles.remove(tile.index); win.changed(); } }
            }
            Rectangle {   // dove andrà a finire
                visible: tile.tira !== null
                x: tile.versoSinistra ? tile.width - width : 0
                width: tile.tira ? win.lungo(tile.tw * tile.tira.s) : 0; height: tile.tira ? win.lungo(tile.th * tile.tira.s) : 0
                radius: 24; color: "transparent"; border.width: 2; border.color: Qt.rgba(1, 1, 1, 0.75)
            }
            Item {   // la maniglia: un arco nell'angolo
                id: maniglia
                width: 30; height: 30
                x: tile.versoSinistra ? -8 : tile.width - 22
                y: tile.height - 22
                opacity: win.editing || hov.hovered || presa.containsMouse || tile.tira ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 140 } }
                Canvas {
                    anchors.fill: parent
                    transform: Scale { origin.x: 15; xScale: tile.versoSinistra ? -1 : 1 }
                    onPaint: {
                        const c = getContext("2d"); c.reset(); c.lineCap = "round";
                        for (const [col, w] of [["rgba(18,36,90,0.55)", 7], ["#FFFFFF", 4]]) { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); c.arc(7, 7, 17, 0.12, Math.PI / 2 - 0.12); c.stroke(); }
                    }
                }
                scale: presa.containsMouse || tile.tira ? 1.15 : 1
                Behavior on scale { SpringAnimation { spring: 4; damping: 0.3; epsilon: 0.005 } }
            }
            MouseArea {
                id: presa
                x: maniglia.x; y: maniglia.y; width: 30; height: 30
                enabled: tile.entered; hoverEnabled: true; preventStealing: true
                cursorShape: tile.versoSinistra ? Qt.SizeBDiagCursor : Qt.SizeFDiagCursor
                property point inizio
                property bool mossa: false
                function qui(m) { const q = mapToItem(win.contentItem, m.x, m.y); return Qt.point(tile.versoSinistra ? win.width - q.x : q.x, q.y); }
                function fine(tieni) {
                    const v = tile.tira;
                    tile.molla = true; tile.tira = null; win.ridim = false;
                    if (v && tieni) win.misura(tile.index, v.t, v.s);
                }
                onPressed: (m) => { inizio = qui(m); mossa = false; }
                onPositionChanged: (m) => {
                    if (!pressed) return;
                    const q = qui(m), a = q.x - inizio.x, b = q.y - inizio.y;
                    if (!mossa && Math.hypot(a, b) < 4) return;
                    if (!mossa) { mossa = true; win.ridim = true; tile.molla = false; }
                    tile.tira = win.vicina(tile.k, tile.tira ? tile.tira.t : tile.t, tile.homeW + a, tile.homeH + b);
                }
                onReleased: fine(true)
                onCanceled: fine(false)
            }
            Rectangle {   // quanto è grande
                visible: tile.tira !== null
                anchors.centerIn: parent
                width: quanto.implicitWidth + 24; height: 32; radius: 16; color: "#12245A"
                Text { id: quanto; anchors.centerIn: parent; text: (tile.tira ? tile.tira.s * 25 : 100) + "%"; color: "white"; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Bold }
            }
        }
    }

    // ════════════════ barra della modalità modifica ════════════════
    Row {
        id: bar
        x: side === "destra" ? win.width - win.pad - width : win.pad
        y: win.gridY + win.gridH + 14
        spacing: 8
        visible: win.editing
        opacity: win.editing ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        Chip { text: win.galleryOpen ? Tr.t("Chiudi") : Tr.t("+  Aggiungi widget"); on: win.galleryOpen; dark: win.dark; onClicked: win.galleryOpen = !win.galleryOpen }
        Chip { text: win.side === "destra" ? Tr.t("Lato: destra") : Tr.t("Lato: sinistra"); dark: win.dark; onClicked: { win.side = win.side === "destra" ? "sinistra" : "destra"; win.save(); } }
        Chip { text: win.dark ? Tr.t("Scuri") : Tr.t("Chiari"); dark: win.dark; visible: !Theme.dark && win.placed.tiles.some(q => tiles.get(q.i).k === "ora" && q.w === q.h); onClicked: { win.darkPick = !win.darkPick; win.save(); } }
        Chip { text: Tr.t("Fine"); on: true; dark: win.dark; onClicked: if (win.shell) win.shell.widgetEdit = false }
    }

    // raccolta dei widget da aggiungere
    Glass {
        id: gallery
        variant: win.dark ? "dark" : "light"
        radius: Theme.radiusLg
        x: win.pad + (win.side === "destra" ? win.agio : 0)
        y: bar.y + bar.height + 12
        width: win.width - win.pad * 2 - win.agio
        height: galFlow.implicitHeight + 28
        visible: win.galleryOpen
        Rectangle { anchors.fill: parent; radius: Theme.radiusLg; color: "#0A0F1A"; opacity: win.dark ? 0.55 : 0 }
        Flow {
            id: galFlow
            x: 14; y: 14
            width: parent.width - 28
            spacing: 10
            Repeater {
                model: Object.keys(win.defs).filter(k => { win.rev; return !win.has(k); })
                Item {
                    id: gEntry
                    required property string modelData
                    readonly property var d: win.defs[modelData]
                    width: 92; height: 86
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: -6; width: 92; height: 68
                        fillMode: Image.PreserveAspectFit
                        source: "img/oggetti/" + gEntry.d.o + ".png"
                        smooth: true; mipmap: true
                        scale: gma.containsMouse ? 1.1 : 1
                        Behavior on scale { SpringAnimation { spring: 4; damping: 0.3 } }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 60
                        text: parent.d.nome
                        color: win.ink
                        font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.Bold
                    }
                    MouseArea {
                        id: gma
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: { tiles.append({ k: parent.modelData, t: 0, s: 4 }); win.changed(); }
                    }
                }
            }
            Text {
                visible: Object.keys(win.defs).every(k => { win.rev; return win.has(k); })
                text: Tr.t("Hai già tutti i widget sulla scrivania.")
                color: win.muted
                font.family: Theme.fontUi; font.pixelSize: 13
            }
        }
    }

    // ════════════════ i widget ════════════════
    // ── Ora: quadrante con 60 tacche lungo il bordo e cifre strette ──
    // la tacca del secondo attuale è nera, quelle passate schiariscono man mano: una scia che gira
    Component {
        id: cOra
        Item {
            id: dial
            readonly property color tick: win.dark ? "#FFFFFF" : "#000000"
            readonly property real inset: 9
            readonly property real tickLen: Math.max(6, Math.min(width, height) * 0.05)
            Canvas {
                id: ticks
                anchors.fill: parent
                property int sec: clock.seconds
                property color tc: dial.tick
                onSecChanged: requestPaint()
                onTcChanged: requestPaint()
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                // punto e direzione (verso l'esterno) a una frazione f del contorno arrotondato, da ore 12 in senso orario
                function at(f, w, h, r) {
                    const sw = w - 2 * r, sh = h - 2 * r, arc = Math.PI * r / 2;
                    const segs = [sw / 2, arc, sh, arc, sw, arc, sh, arc, sw / 2];
                    const tot = segs.reduce((a, b) => a + b, 0);
                    let d = f * tot, i = 0;
                    while (i < segs.length - 1 && d > segs[i]) { d -= segs[i]; i++; }
                    const corner = (cx, cy, a0) => { const a = a0 + d / r; return [cx + r * Math.cos(a), cy + r * Math.sin(a), Math.cos(a), Math.sin(a)]; };
                    switch (i) {
                    case 0: return [w / 2 + d, 0, 0, -1];
                    case 1: return corner(w - r, r, -Math.PI / 2);
                    case 2: return [w, r + d, 1, 0];
                    case 3: return corner(w - r, h - r, 0);
                    case 4: return [w - r - d, h, 0, 1];
                    case 5: return corner(r, h - r, Math.PI / 2);
                    case 6: return [0, h - r - d, -1, 0];
                    case 7: return corner(r, r, Math.PI);
                    default: return [r + d, 0, 0, -1];
                    }
                }
                onPaint: {
                    const c = getContext("2d"); c.reset();
                    const m = dial.inset, w = width - 2 * m, h = height - 2 * m;
                    const r = Math.max(4, win.tileRadius - m + 1), L = dial.tickLen;
                    c.lineWidth = Math.max(1.8, Math.min(width, height) * 0.013);
                    c.lineCap = "round";
                    for (let i = 0; i < 60; i++) {
                        const p = at(i / 60, w, h, r);
                        const age = (sec - i + 60) % 60;            // 0 = adesso, 59 = un minuto fa
                        c.strokeStyle = Qt.rgba(tc.r, tc.g, tc.b, 1 - age / 60 * 0.88);
                        c.beginPath();
                        c.moveTo(m + p[0] - p[2] * 0.5, m + p[1] - p[3] * 0.5);
                        c.lineTo(m + p[0] - p[2] * L, m + p[1] - p[3] * L);
                        c.stroke();
                    }
                }
            }
            // larghezza vera di "00:00" a 100 px, per far stare le cifre nel quadrante
            TextMetrics { id: probe; font.family: "Bebas Neue"; font.pixelSize: 100; font.weight: Font.Bold; text: "00:00" }
            Roll {
                id: clockRoll
                anchors.centerIn: parent
                text: Qt.formatDateTime(clock.date, "HH:mm")
                // cifre alte e strette, ispessite con un contorno dello stesso colore; i due punti sono tondi
                family: "Bebas Neue"
                weight: Font.Bold
                thick: Math.max(1, size / 40)
                roundColon: true
                fg: dial.tick
                // grande quanto il quadrante lascia libero dentro le tacche
                readonly property real freeW: dial.width - 2 * (dial.inset + dial.tickLen + 12)
                readonly property real freeH: dial.height - 2 * (dial.inset + dial.tickLen + 6)
                size: Math.max(12, Math.min(freeH * 0.86, freeW / (probe.advanceWidth / 100)))
                // stesso spazio sui quattro lati: sul quadrante largo le cifre si distanziano
                readonly property real ys: Math.max(1, Math.min(1.32, freeH * 0.80 / (size * 0.70)))
                tight: size * 0.015
                // il disegno delle cifre al centro esatto del quadrante: stesso spazio sopra e sotto
                anchors.verticalCenterOffset: -glyphDy * ys
                // cifre alte e strette come sul quadrante dell'iPhone: allungate in verticale fin dove c'è spazio
                transform: Scale {
                    origin.x: clockRoll.width / 2; origin.y: clockRoll.height / 2
                    yScale: clockRoll.ys
                }
            }
        }
    }

    // ── Orologio a palette: quando cambia una cifra la metà di sopra cade davvero ──
    Component {
        id: cPalette
        Item {
            Pezzo { nome: "orologio" }
            Repeater {
                model: 4
                Paletta {
                    required property int index
                    x: [18, 75, 147, 204][index]; y: 24
                    ch: Qt.formatDateTime(clock.date, "HHmm").charAt(index)
                }
            }
        }
    }

    // ── Calendario a strappo: ogni giorno la sua frase stupida (frasi.json); un clic strappa il foglio ──
    Component {
        id: cCal
        Item {
            id: cal
            readonly property int tw: parent ? parent.tw : 2
            readonly property int th: parent ? parent.th : 1
            readonly property string oggi: Qt.formatDate(clock.date, "yyyy-MM-dd")
            property string frase: ""
            property int strappi: 0                        // fogli strappati oggi per vederne un'altra
            property var tutte: ({ frasi: [], feste: {} })
            property var mie: []
            // ogni giorno la sua; strappando si pesca dall'altra metà del blocco, così non si rovina la sorpresa di domani
            function scegli() {
                const ital = Tr.codice === "it", L = (ital ? tutte.frasi : Tr.frasi).concat(mie), d = new Date(oggi + "T12:00");
                if (!L.length) return "";
                const festa = ital && tutte.feste[Qt.formatDate(d, "dd-MM")];
                if (festa && strappi === 0) return festa;
                return L[(Math.floor(d.getTime() / 864e5) + (strappi ? Math.floor(L.length / 2) + strappi : 0)) % L.length];
            }
            function strappa() { volo.stop(); vola.giorno = pag.giorno; vola.frase = pag.frase; frase = scegli(); pag.giorno = oggi; volo.start(); }
            function tocca() { strappi++; strappa(); }
            readonly property string linguaOra: Tr.codice + Tr.pronta
            onLinguaOraChanged: frase = scegli()
            onOggiChanged: if (pag.giorno !== "" && pag.giorno !== oggi) { strappi = 0; strappa(); }
            FileView { path: Quickshell.shellPath("frasi.json"); onLoaded: { try { cal.tutte = JSON.parse(text()); } catch (e) {} cal.frase = cal.scegli(); } }
            FileView {   // le tue, una per riga
                path: Quickshell.env("HOME") + "/.config/orbita/frasi.txt"; printErrors: false
                onLoaded: { cal.mie = text().split("\n").map(r => r.trim().slice(0, 90)).filter(r => r); cal.frase = cal.scegli(); }
            }
            Pezzo { nome: cal.th > 1 ? "strappo_grande" : cal.tw > 1 ? "strappo_largo" : "strappo" }
            Pagina { id: pag; tw: cal.tw; th: cal.th; giorno: cal.oggi; frase: cal.frase }
            Pagina {     // il foglio strappato che cade
                id: vola
                tw: cal.tw; th: cal.th; visible: volo.running
                Canvas {      // foglio strappato: il bordo di sopra è tutto irregolare
                    z: -1; anchors.fill: parent
                    onWidthChanged: requestPaint()
                    onPaint: {
                        const c = getContext("2d"); c.reset(); c.fillStyle = "#FBFBFB"; c.strokeStyle = "#C9C9CC"; c.lineWidth = 1;
                        c.beginPath(); c.moveTo(0.5, 4);
                        for (let x = 4, i = 0; x < width - 2; x += 3 + (i * 7) % 5, i++) c.lineTo(x, 1 + (i * 13) % 6);
                        c.lineTo(width - 0.5, 4); c.lineTo(width - 0.5, height - 0.5); c.lineTo(0.5, height - 0.5); c.closePath(); c.fill(); c.stroke();
                    }
                }
                transformOrigin: Item.TopLeft
                ParallelAnimation {
                    id: volo
                    NumberAnimation { target: vola; property: "rotation"; from: 0; to: 24; duration: 750; easing.type: Easing.InQuad }
                    NumberAnimation { target: vola; property: "cade"; from: 0; to: 120; duration: 750; easing.type: Easing.InQuad }
                    SequentialAnimation { PropertyAction { target: vola; property: "opacity"; value: 1 } PauseAnimation { duration: 380 } NumberAnimation { target: vola; property: "opacity"; to: 0; duration: 370 } }
                }
            }
            Scritta {
                y: 5; width: parent.width; height: 22; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: (win.it.standaloneMonthName(clock.date.getMonth(), cal.tw > 1 || cal.th > 1 ? Locale.LongFormat : Locale.ShortFormat) + (cal.th > 1 ? " " + clock.date.getFullYear() : "")).replace(".", "").toUpperCase()
                color: "white"; font.pixelSize: 13; font.weight: Font.ExtraBold; font.letterSpacing: 1.5
            }
        }
    }

    // ── Computer: vecchio monitor con processore e memoria ──
    Component {
        id: cComputer
        Item {
            function tocca() { win.apri("orbita-impostazioni", "computer"); }
            Pezzo { nome: "monitor" }
            Fosforo { x: 25; y: 32; color: win.cpu > 0.88 ? "#FF9A2E" : "#7DB8FF"; text: "CPU" + String(Math.round(win.cpu * 100)).padStart(8) + "%" }
            Canvas {      // oscilloscopio: il processore negli ultimi due minuti
                x: 25; y: 46; width: 82; height: 26
                property var serie: win.storia
                onSerieChanged: requestPaint()
                onPaint: {
                    const c = getContext("2d"), n = 40, L = serie, px = i => width - (L.length - 1 - i) * width / (n - 1), py = v => height - 2 - v * (height - 4);
                    c.reset(); c.strokeStyle = "#1D3470"; c.lineWidth = 1; c.beginPath();
                    for (let y = 0.5; y < height; y += 8.33) { c.moveTo(0, y); c.lineTo(width, y); }
                    for (let x = 0.5; x < width + 1; x += 16.2) { c.moveTo(x, 0); c.lineTo(x, height); }
                    c.stroke();
                    if (L.length < 2) return;
                    c.beginPath(); c.moveTo(px(0), height); for (let i = 0; i < L.length; i++) c.lineTo(px(i), py(L[i])); c.lineTo(width, height); c.closePath(); c.fillStyle = Qt.rgba(0.49, 0.72, 1, 0.22); c.fill();
                    c.beginPath(); for (let i = 0; i < L.length; i++) c.lineTo(px(i), py(L[i])); c.strokeStyle = "#7DB8FF"; c.lineWidth = 1.8; c.lineJoin = "round"; c.stroke();
                }
            }
            Fosforo { x: 25; y: 75; color: win.mem > 0.88 ? "#FF9A2E" : "#7DB8FF"; text: "RAM" + String(Math.round(win.mem * 100)).padStart(8) + "%" }
            Rectangle { x: 25; y: 89; width: 82; height: 4; color: "#1D3470"; Rectangle { height: 4; width: parent.width * win.mem; color: win.mem > 0.88 ? "#FF9A2E" : "#7DB8FF"; Behavior on width { NumberAnimation { duration: 400 } } } }
        }
    }

    // ── Nota: foglietto con la puntina, si scrive e si salva da sola ──
    Component {
        id: cNota
        Item {
            id: foglio
            readonly property real fattore: parent && parent.fattore ? parent.fattore : 1
            Pezzo { nome: parent.height > 140 ? "foglio" : "foglietto" }
            FileView {
                id: noteFile
                path: Quickshell.env("HOME") + "/.config/orbita/nota.txt"
                printErrors: false
                onLoaded: if (!note.activeFocus) note.text = noteFile.text()
            }
            Timer { id: saveLater; interval: 600; onTriggered: noteFile.setText(note.text) }
            Flickable {
                x: 14; y: 27
                width: parent.width - 28; height: parent.height - 27 - 12
                contentHeight: note.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                // Seconda passata di penna: tratto più pieno (il grassetto simulato lascia buchi).
                // Il suggerimento lo scrivo tutto qui, in due passate: quello della casella non va a capo
                Repeater {
                    model: note.text ? 1 : 2
                    Text {
                        required property int index
                        horizontalAlignment: Text.AlignLeft
                        x: index ? 8 : 8.7; width: note.width - 16
                        text: note.text || Tr.t("Scrivi un promemoria")
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        font: note.font; color: note.text ? note.color : "#8A6A1E"
                    }
                }
                TextArea.flickable: TextArea {
                    id: note
                    wrapMode: TextEdit.Wrap
                    color: "#12245A"
                    font.family: "Breip"; font.pixelSize: 28
                    renderType: foglio.fattore === 1 ? Text.NativeRendering : Text.QtRendering      // i tratti sottili restano interi
                    selectionColor: "#FFB347"
                    selectedTextColor: "#12245A"
                    leftPadding: 8; rightPadding: 8; topPadding: 0; bottomPadding: 0
                    background: null
                    onTextChanged: if (activeFocus) saveLater.restart()
                    Keys.onEscapePressed: focus = false
                }
            }
        }
    }

    // ── Disco: dischetto con l'etichetta ──
    Component {
        id: cDisco
        Item {
            function tocca() { win.apri("orbita-file"); }
            Pezzo { nome: "dischetto" }
            Scritta { x: 26; y: 64; text: win.spazio(win.diskFreeGb); color: win.carta; font.pixelSize: 20; font.weight: Font.ExtraBold }
            Scritta { x: 26; y: 89; text: Tr.t("liberi su %1", win.spazio(win.diskTotGb)); color: "#5B6B88"; font.pixelSize: 11 }
            Rectangle {
                x: 26; y: 108; width: 80; height: 7; radius: 3.5
                color: "#D5E0F0"
                Rectangle {
                    width: Math.max(7, parent.width * win.disk); height: parent.height; radius: 3.5
                    color: win.disk > 0.9 ? "#FF8A1E" : "#2468EE"
                    Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                }
            }
        }
    }

    // ── Sicurezza: il lucchetto si apre se il firewall è spento ──
    Component {
        id: cSic
        Item {
            Pezzo { nome: win.fwOn ? "lucchetto" : "lucchetto_aperto" }
            Scritta { x: 22; y: 72; width: 88; horizontalAlignment: Text.AlignHCenter; text: win.fwOn ? Tr.t("Protetto") : Tr.t("Aperto"); color: win.fwOn ? "white" : "#FFB057"; font.pixelSize: 15; font.weight: Font.ExtraBold }
            Scritta { x: 22; y: 93; width: 88; horizontalAlignment: Text.AlignHCenter; text: win.fwOn ? Tr.t("firewall attivo") : Tr.t("firewall spento"); color: "#9DB9EE"; font.pixelSize: 11 }
        }
    }

    // ── Timer: 25 minuti con Non disturbare. La luna arancione fa un giro intero attorno al pianeta ──
    Component {
        id: cFocus
        Item {
            id: fo
            readonly property int remain: win.shell ? win.shell.focusLeft : 1500
            readonly property int total: win.shell ? win.shell.focusTotal : 1500
            readonly property bool run: win.shell !== null && win.shell.focusRun
            property real giro: total > 0 ? 1 - remain / total : 0
            Behavior on giro { NumberAnimation { duration: 600; easing.type: Easing.InOutQuad } }
            function tocca() { if (win.shell) win.shell.focusToggle(); }
            Pezzo { nome: "timer" }
            Canvas {
                anchors.fill: parent
                property real g: fo.giro
                onGChanged: requestPaint()
                onPaint: { const c = getContext("2d"); c.reset(); if (g <= 0.001) return; c.strokeStyle = "#FF8A1E"; c.lineWidth = 6; c.lineCap = "round"; c.beginPath(); c.arc(66, 66, 51.5, -Math.PI / 2, -Math.PI / 2 + g * 2 * Math.PI); c.stroke(); }
            }
            Item { width: 16; height: 16; x: 58 + 51.5 * Math.sin(fo.giro * 2 * Math.PI); y: 58 - 51.5 * Math.cos(fo.giro * 2 * Math.PI); Pezzo { nome: "luna_arancio" } }
            Cifre { anchors.horizontalCenter: parent.horizontalCenter; y: 46; height: 30; text: win.tempo(fo.remain); size: 31; color: "white" }
            Scritta { y: 78; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: fo.run ? Tr.t("in corso") : fo.remain < fo.total ? Tr.t("in pausa") : Tr.t("avvia"); color: "#D6E6FF"; font.pixelSize: 10 }
            HoverHandler { id: fh }
            readonly property bool fermo: !run && remain === total
            function minuti(d) { if (fermo && win.shell) { const t = Math.max(5, Math.min(90, Math.round(total / 60) + d)) * 60; win.shell.focusTotal = t; win.shell.focusLeft = t; win.save(); } }
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton; enabled: fo.fermo && !win.editing; onWheel: (w) => fo.minuti(w.angleDelta.y > 0 ? 5 : -5) }
            Repeater {      // più o meno minuti: compaiono a timer fermo
                model: [-5, 5]
                Rectangle {
                    required property int modelData
                    x: modelData < 0 ? 0 : fo.width - width; y: fo.height - height
                    width: 28; height: 28; radius: 14; color: pmm.containsMouse ? "#FF8A1E" : "#12245A"
                    opacity: fh.hovered && fo.fermo && !win.editing ? 1 : 0; visible: opacity > 0
                    Behavior on opacity { NumberAnimation { duration: 140 } }
                    Glyph { anchors.centerIn: parent; path: parent.modelData < 0 ? "M5 12h14" : "M12 5v14M5 12h14"; size: 14; stroke: 3; color: "white" }
                    MouseArea { id: pmm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: fo.minuti(parent.modelData) }
                }
            }
            Rectangle {   // azzera: compare solo a timer cominciato
                anchors.right: parent.right; y: 0
                width: 26; height: 26; radius: 13
                color: "#12245A"
                opacity: fh.hovered && fo.remain !== fo.total ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 140 } }
                Text { anchors.centerIn: parent; text: "↺"; color: "white"; font.pixelSize: 15; font.weight: Font.Bold }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (win.shell) win.shell.focusReset() }
            }
        }
    }

    // ── Luna: la fase vera di stasera, calcolata dalla data (niente Internet) ──
    Component {
        id: cLuna
        Item {
            id: lu
            readonly property real mese: 29.530588853
            readonly property real eta: { const g = (new Date(Qt.formatDateTime(clock.date, "yyyy-MM-ddTHH:00:00")).getTime() - Date.UTC(2000, 0, 6, 18, 14)) / 864e5; return ((g % mese) + mese) % mese; }
            readonly property real f: eta / mese           // 0 nuova, 0.5 piena
            readonly property string nome: f < 0.034 || f > 0.966 ? Tr.t("Luna nuova") : f < 0.216 ? Tr.t("Falce crescente") : f < 0.284 ? Tr.t("Primo quarto") : f < 0.466 ? Tr.t("Gibbosa crescente") : f < 0.534 ? Tr.t("Luna piena") : f < 0.716 ? Tr.t("Gibbosa calante") : f < 0.784 ? Tr.t("Ultimo quarto") : Tr.t("Falce calante")
            readonly property string poi: {
                const piena = f < 0.466 || f >= 0.534, manca = ((piena ? 0.5 : 1) - f + 1) % 1 * mese;
                return (piena ? "○ " : "● ") + Tr.data(new Date(clock.date.getTime() + manca * 864e5), "d MMM").replace(".", "");
            }
            Pezzo { nome: "luna" }
            Canvas {     // l'ombra: tante passate un po' spostate, così il bordo è morbido
                x: 30; y: 13; width: 72; height: 72
                property real f: lu.f
                onFChanged: requestPaint()
                onPaint: {
                    const c = getContext("2d"); c.reset(); c.translate(36, 36);
                    const R = 31.7, cresce = f < 0.5, n = 10;
                    c.fillStyle = Qt.rgba(0.035, 0.075, 0.2, 0.22);
                    for (let i = 0; i < n; i++) {
                        const t = Math.max(-1, Math.min(1, Math.cos(2 * Math.PI * f) + (i - n / 2) * 0.022));
                        if (t <= -0.995) continue;
                        c.beginPath();
                        for (let k = 0; k <= 40; k++) { const a = -Math.PI / 2 + Math.PI * k / 40; c.lineTo((cresce ? -1 : 1) * R * Math.cos(a), R * Math.sin(a)); }
                        for (let k = 40; k >= 0; k--) { const a = -Math.PI / 2 + Math.PI * k / 40; c.lineTo((cresce ? 1 : -1) * t * R * Math.cos(a), R * Math.sin(a)); }
                        c.fill();
                    }
                }
            }
            Scritta { x: 17; y: 85; width: 98; horizontalAlignment: Text.AlignHCenter; text: lu.nome; color: "white"; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 9; font.pixelSize: 12; font.weight: Font.ExtraBold }
            Scritta { y: 100; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: lu.poi; color: "#9DB9EE"; font.pixelSize: 11 }
        }
    }

    // ── Da fare: si scrive e si preme Invio, un clic spunta, la × toglie ──
    Component {
        id: cFare
        Item {
            id: fa
            readonly property bool grande: height > 140
            readonly property int mancano: { let n = 0; rif; for (let i = 0; i < cose.count; i++) if (!cose.get(i).fatto) n++; return n; }
            property int rif: 0
            ListModel { id: cose }
            FileView {
                id: fileFare
                path: Quickshell.env("HOME") + "/.config/orbita/dafare.json"; printErrors: false
                watchChanges: true; onFileChanged: reload()        // anche il comando «dafare» scrive qui
                onLoaded: { try { const L = JSON.parse(text()); cose.clear(); for (const v of L) cose.append({ testo: String(v.testo || ""), fatto: !!v.fatto }); } catch (e) {} fa.rif++; }
            }
            function salva() { const L = []; for (let i = 0; i < cose.count; i++) L.push({ testo: cose.get(i).testo, fatto: cose.get(i).fatto }); fileFare.setText(JSON.stringify(L, null, 1)); rif++; }
            Pezzo { nome: fa.grande ? "cartellina" : "cartella" }
            Scritta { visible: fa.grande; x: 24; y: 27; text: Tr.t("Da fare"); color: win.carta; font.pixelSize: 17; font.weight: Font.ExtraBold }
            Scritta { y: 1; width: parent.width; height: 18; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: !cose.count ? Tr.t("Da fare") : fa.mancano ? Tr.t("%1 di %2", cose.count - fa.mancano, cose.count) : Tr.t("Finito!"); color: win.carta; font.pixelSize: 11; font.weight: Font.ExtraBold }
            Item {
                id: riga
                x: 20; y: fa.grande ? 54 : 22; width: parent.width - 40; height: 26
                Rectangle { anchors.fill: parent; radius: 13; color: campo.activeFocus ? "#DCE8FA" : "#E6EDF7" }
                Glyph { x: 7; anchors.verticalCenter: parent.verticalCenter; path: "M12 5v14M5 12h14"; size: 14; stroke: 3; color: "#2468EE" }
                TextField {
                    id: campo
                    anchors.fill: parent; leftPadding: 27; rightPadding: 10; topPadding: 0; bottomPadding: 0
                    verticalAlignment: TextInput.AlignVCenter; background: null; maximumLength: 120
                    placeholderText: Tr.t("Aggiungi una cosa da fare"); placeholderTextColor: "#6B7B98"; color: win.carta
                    selectionColor: "#2468EE"; selectedTextColor: "white"
                    font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold
                    onAccepted: { const t = text.trim(); if (!t) return; cose.insert(0, { testo: t, fatto: false }); text = ""; fa.salva(); }
                    Keys.onEscapePressed: focus = false
                }
            }
            ListView {
                x: 20; y: riga.y + 30; width: parent.width - 40; height: parent.height - y - 13
                clip: true; model: cose; boundsBehavior: Flickable.StopAtBounds
                delegate: Item {
                    id: voce
                    required property int index
                    required property string testo
                    required property bool fatto
                    width: ListView.view.width; height: 24
                    Rectangle { x: 4; width: parent.width - 8; height: 1; anchors.bottom: parent.bottom; color: "#DDE6F2" }
                    Rectangle {
                        x: 5; anchors.verticalCenter: parent.verticalCenter; width: 16; height: 16; radius: 8
                        color: voce.fatto ? "#2468EE" : "transparent"; border.width: voce.fatto ? 0 : 1.8; border.color: "#8FA3C4"
                        Behavior on color { ColorAnimation { duration: 150 } }
                        Glyph { anchors.centerIn: parent; visible: voce.fatto; path: "M5 13l4 4L19 7"; size: 11; stroke: 4; color: "white" }
                    }
                    Scritta { x: 28; width: parent.width - (vm.containsMouse || xm.containsMouse ? 52 : 32); anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: voce.testo; color: voce.fatto ? "#8494B0" : win.carta; font.strikeout: voce.fatto; font.pixelSize: 13 }
                    MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { cose.setProperty(voce.index, "fatto", !voce.fatto); fa.salva(); } }
                    Item {
                        anchors.right: parent.right; width: 23; height: 23; visible: vm.containsMouse || xm.containsMouse
                        Glyph { anchors.centerIn: parent; path: "M6 6l12 12M18 6L6 18"; size: 12; stroke: 3; color: xm.containsMouse ? "#E5620A" : "#5B6B88" }
                        MouseArea { id: xm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { cose.remove(voce.index); fa.salva(); } }
                    }
                }
                Scritta { visible: cose.count === 0; x: 8; y: 4; text: Tr.t("Niente da fare. Che vita!"); color: "#6B7B98"; font.pixelSize: 12 }
            }
        }
    }

    // ── Rete: router col suo schermino ──
    Component {
        id: cRete
        Item {
            function tocca() { win.apri("orbita-impostazioni", "rete"); }
            Pezzo { nome: "router" }
            Scritta { x: 21; y: 63; width: 90; elide: Text.ElideRight; text: win.netName || "…"; color: "white"; font.pixelSize: 12; font.weight: Font.ExtraBold }
            Scritta { x: 21; y: 78; text: "↓ " + win.speed(win.rxRate); color: "#7DB8FF"; font.pixelSize: 11 }
            Scritta { x: 21; y: 91; text: "↑ " + win.speed(win.txRate); color: "#FFB057"; font.pixelSize: 11 }
        }
    }

    // ════════════════ pezzi riutilizzati ════════════════
    // oggetto in 3D (strumenti/oggetti3d.py): il disegno ha 24 px di margine per l'ombra
    component Pezzo: Image {
        property string nome
        anchors.fill: parent
        anchors.margins: -24
        source: "img/oggetti/" + nome + ".png"
        smooth: true; mipmap: true; asynchronous: true
    }
    // un foglio del calendario: giorno e frase (e il mese intero, in quello grande)
    component Pagina: Item {
        id: pg
        property int tw: 2
        property int th: 1
        property string giorno
        property string frase
        property real cade: 0
        readonly property date d: new Date((giorno || "2026-01-01") + "T12:00")
        readonly property bool festivo: win.festa(d)
        x: 10; y: 33 + cade
        width: tw * win.cell + (tw - 1) * win.gap - 20; height: th * win.cell + (th - 1) * win.gap - 45
        Scritta { visible: pg.tw === 1; y: 2; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Tr.data(pg.d, "dddd d"); color: pg.festivo ? win.rosso : "#66666B"; font.pixelSize: 12; font.weight: Font.ExtraBold }
        Item {
            visible: pg.tw > 1; width: 82; height: 88
            Cifre { width: parent.width; y: 5; height: 56; text: pg.d.getDate(); size: 66; color: pg.festivo ? win.rosso : win.nero }
            Scritta { y: 66; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: pg.d.toLocaleString(win.it, "dddd"); color: pg.festivo ? win.rosso : "#66666B"; font.pixelSize: 12 }
            Rectangle { x: 82; y: 12; width: 1; height: 66; color: "#D6D6D9" }
        }
        Scritta {
            x: pg.tw > 1 ? 94 : 6; y: pg.tw > 1 ? 4 : 18
            width: parent.width - x - (pg.tw > 1 ? 10 : 6); height: (pg.tw > 1 ? 88 : pg.height) - y - (pg.tw > 1 ? 4 : 2)
            text: pg.frase; textFormat: Text.PlainText; wrapMode: Text.WordWrap; elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter; horizontalAlignment: pg.tw > 1 ? Text.AlignLeft : Text.AlignHCenter
            fontSizeMode: Text.Fit; minimumPixelSize: 9; font.pixelSize: pg.tw > 1 ? 17 : 13; font.weight: Font.ExtraBold; lineHeight: 0.95; color: win.nero
        }
        Grid {
            id: gm
            visible: pg.th > 1
            readonly property int lead: (new Date(pg.d.getFullYear(), pg.d.getMonth(), 1).getDay() + 6) % 7      // lunedì = 0
            readonly property int days: new Date(pg.d.getFullYear(), pg.d.getMonth() + 1, 0).getDate()
            readonly property int weeks: Math.ceil((lead + days) / 7)
            readonly property real cw: (pg.width - 16) / 7
            readonly property real ch: (pg.height - 98 - 6) / (weeks + 1)
            x: 8; y: 98; columns: 7
            Repeater { model: [1, 2, 3, 4, 5, 6, 0].map(g => Tr.loc.standaloneDayName(g, Locale.NarrowFormat)); Scritta { required property string modelData; required property int index; width: gm.cw; height: gm.ch; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: modelData; color: index === 6 ? win.rosso : "#66666B"; font.pixelSize: 10 } }
            Repeater {
                model: pg.th > 1 ? gm.weeks * 7 : 0
                Item {
                    id: cella
                    required property int index
                    readonly property int n: index - gm.lead + 1
                    readonly property bool ora: n === pg.d.getDate()
                    width: gm.cw; height: gm.ch
                    Rectangle { anchors.centerIn: parent; width: Math.min(26, parent.width); height: Math.min(20, parent.height); radius: height / 2; color: win.rosso; visible: cella.ora }
                    Scritta { anchors.centerIn: parent; text: cella.n >= 1 && cella.n <= gm.days ? cella.n : ""; color: cella.ora ? "white" : cella.n >= 1 && cella.n <= gm.days && win.festa(new Date(pg.d.getFullYear(), pg.d.getMonth(), cella.n)) ? win.rosso : win.nero; font.pixelSize: 12; font.weight: cella.ora ? Font.ExtraBold : Font.DemiBold }
                }
            }
        }
        Rectangle { visible: pg.th > 1; x: 12; y: 92; width: pg.width - 24; height: 1; color: "#D6D6D9" }
    }
    component Scritta: Text {
        property bool ombra: false
        font.family: Theme.fontUi; font.weight: Font.Bold
        style: ombra ? Text.Raised : Text.Normal
        styleColor: "#99200F04"
    }
    component Fosforo: Text { color: "#7DB8FF"; font.family: "Roboto Mono"; font.pixelSize: 11; font.weight: Font.Bold; lineHeightMode: Text.FixedHeight; lineHeight: 13 }
    // cifre strette, col disegno (non la riga) al centro esatto dell'altezza data
    component Cifre: Text {
        property real size: 40
        property bool ombra: false
        TextMetrics { id: cm; font.family: "Bebas Neue"; font.pixelSize: 100; font.weight: Font.Bold; text: "0" }
        FontMetrics { id: cf; font: cm.font }
        verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter
        font.family: "Bebas Neue"; font.pixelSize: size; font.weight: Font.Bold
        transform: Translate { y: -((cf.ascent - cf.descent) / 2 + cm.tightBoundingRect.y + cm.tightBoundingRect.height / 2) * size / 100 }
        style: ombra ? Text.Raised : Text.Normal
        styleColor: "#99400800"
    }
    component Meta: Item {
        property bool sopra: true
        property string ch
        property bool foglia: false
        y: sopra ? 0 : 42; width: 54; height: 42
        clip: true
        Item {
            y: parent.sopra ? 0 : -42; width: 54; height: 84
            Image { visible: parent.parent.foglia; x: -24; y: -24; width: 102; height: 132; source: "img/oggetti/paletta.png"; smooth: true; mipmap: true }
            Cifre { width: 54; height: 84; text: parent.parent.ch; size: 86; color: "#F5F1E6" }
        }
    }
    component Paletta: Item {
        id: pa
        property string ch: "0"
        property string ora: "0"
        property string prima: "0"
        property real giro: 1
        width: 54; height: 84
        Component.onCompleted: { ora = ch; prima = ch; }
        onChChanged: if (ora !== ch && giro === 1) { prima = ora; ora = ch; cade.restart(); }
        SequentialAnimation {
            id: cade
            NumberAnimation { target: pa; property: "giro"; from: 0; to: 1; duration: 520; easing.type: Easing.InOutQuad }
            ScriptAction { script: { pa.prima = pa.ora; if (pa.ora !== pa.ch) { pa.ora = pa.ch; cade.restart(); } } }
        }
        Pezzo { nome: "paletta" }
        Meta { ch: pa.ora }
        Meta { sopra: false; ch: pa.prima }
        Meta {   // la metà che cade: prima quella di sopra, poi arriva quella di sotto
            visible: pa.giro < 1
            foglia: true
            sopra: pa.giro < 0.5
            ch: sopra ? pa.prima : pa.ora
            transform: Rotation { origin.y: pa.giro < 0.5 ? 42 : 0; axis { x: 1; y: 0; z: 0 } angle: pa.giro < 0.5 ? -180 * pa.giro : 180 * (1 - pa.giro) }
        }
        Rectangle { y: 41; width: 54; height: 2; color: "#0B0B0D" }
    }
    // numeri che scorrono: ogni cifra è una colonna 0-9 che rotola fino al valore nuovo
    component Roll: Row {
        id: roll
        property string text: ""
        property real size: 32
        property color fg: Theme.ink
        property real tight: 0
        property string family: Theme.fontDisplay
        property int weight: Font.Bold
        property var axes: ({})
        property real thick: 0          // ispessisce le cifre (contorno dello stesso colore)
        property bool roundColon: false // ":" disegnato come due pallini
        spacing: tight
        TextMetrics { id: tm; font.family: roll.family; font.pixelSize: roll.size; font.weight: roll.weight; font.variableAxes: roll.axes; text: "0" }
        readonly property real cellH: Math.ceil(roll.size * 1.18)
        FontMetrics { id: fm; font: tm.font }
        // di quanto il centro disegnato di "0" sta sotto (+) o sopra (−) il centro della riga
        readonly property real glyphDy: (fm.ascent - fm.descent) / 2 + tm.tightBoundingRect.y + tm.tightBoundingRect.height / 2
        Repeater {
            model: roll.text.length
            Item {
                required property int index
                readonly property string ch: roll.text.charAt(index)
                readonly property bool digit: ch >= "0" && ch <= "9"
                readonly property bool dots: roll.roundColon && ch === ":"
                width: digit ? tm.advanceWidth : dots ? roll.size * 0.22 : other.implicitWidth
                height: roll.cellH
                clip: true
                // due punti tondi, centrati sulle cifre: uno sopra e uno sotto
                Rectangle {
                    visible: parent.dots
                    width: roll.size * 0.15; height: width; radius: width / 2
                    color: roll.fg
                    x: (roll.size * 0.22 - width) / 2
                    y: roll.cellH / 2 + roll.glyphDy - roll.size * 0.12 - height / 2
                }
                Rectangle {
                    visible: parent.dots
                    width: roll.size * 0.15; height: width; radius: width / 2
                    color: roll.fg
                    x: (roll.size * 0.22 - width) / 2
                    y: roll.cellH / 2 + roll.glyphDy + roll.size * 0.12 - height / 2
                }
                Text {
                    id: other
                    visible: !parent.digit && !parent.dots
                    height: roll.cellH; verticalAlignment: Text.AlignVCenter
                    text: parent.ch
                    color: roll.fg
                    font.family: roll.family; font.pixelSize: roll.size; font.weight: roll.weight; font.variableAxes: roll.axes
                }
                Column {
                    visible: parent.digit
                    y: parent.digit ? -Number(parent.ch) * roll.cellH : 0
                    Behavior on y { NumberAnimation { duration: 420; easing.type: Easing.OutBack; easing.overshoot: 1.1 } }
                    Repeater {
                        model: 10
                        Text {
                            required property int index
                            width: tm.advanceWidth; height: roll.cellH
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            text: index
                            color: roll.fg
                            style: roll.thick > 0 ? Text.Outline : Text.Normal
                            styleColor: roll.fg
                            font.family: roll.family; font.pixelSize: roll.size; font.weight: roll.weight; font.variableAxes: roll.axes
                        }
                    }
                }
            }
        }
    }

    component Chip: Rectangle {
        id: chip
        property string text
        property bool on: false
        property bool small: false
        property bool dark: false
        signal clicked()
        height: small ? 28 : 36
        width: chipTxt.implicitWidth + (small ? 22 : 30)
        radius: height / 2
        color: on ? Theme.p : (dark ? Qt.rgba(0.15, 0.18, 0.24, 0.85) : Qt.rgba(1, 1, 1, 0.85))
        border.width: on ? 0 : 1
        border.color: dark ? Qt.rgba(1, 1, 1, 0.12) : Theme.line
        scale: chipMa.pressed ? 0.95 : chipMa.containsMouse ? 1.03 : 1
        Behavior on scale { NumberAnimation { duration: 120 } }
        Text {
            id: chipTxt
            anchors.centerIn: parent
            text: chip.text
            color: chip.on ? "white" : (chip.dark ? "white" : Theme.ink)
            font.family: Theme.fontUi; font.pixelSize: chip.small ? 12 : 13; font.weight: Font.Bold
        }
        MouseArea { id: chipMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: chip.clicked() }
    }
}
