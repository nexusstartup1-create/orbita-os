import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland

// Widget della scrivania: orologio, calendario, post-it (fino a sei) e cose da fare. Nient'altro, per scelta.
// Sono oggetti in 3D (img/oggetti, disegnati da strumenti/oggetti3d.py) su una griglia di caselle.
// Ogni widget ha una o più forme (1×1, 2×1, 2×2 caselle) e una grandezza dal 75% al 200%, a quarti di casella;
// la griglia si compone da sola, in ordine di lettura, riempiendo i buchi. 4 colonne, 2 sugli schermi piccoli.
// Ridimensionare: la maniglia nell'angolo, al passaggio del mouse. Tirando verso il quadrato cambia anche forma.
//
// Personalizzare: tieni premuto su un widget (o tasto destro sulla scrivania → "Modifica widget").
// I widget tremano: trascinali per cambiare ordine, "−" li toglie;
// sotto compaiono "Aggiungi widget", il lato (sinistra/destra), chiaro/scuro e "Fine".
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
    readonly property int pad: 40                       // margine per le ombre degli oggetti (24 punti, 48 al 200%)
    readonly property int cell: 132
    readonly property int gap: 12
    readonly property int cols: (screen && screen.width < 1280) ? 2 : 4
    readonly property int quarto: (cell + gap) / 4      // la griglia vera è a quarti di casella
    function lungo(q) { return q * quarto - gap; }
    readonly property int gridW: cols * cell + (cols - 1) * gap
    readonly property int gridH: lungo(Math.max(4, placed.rows))
    readonly property real gridX: side === "destra" ? width - pad - gridW : pad
    readonly property real gridY: pad
    function raggio(w, h) { return Math.max(32, Math.min(w, h) * 0.17); }      // angoli del quadrante: crescono con lui, così le tacche non si incrociano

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
    onGalleryOpenChanged: if (!galleryOpen) pieno = false

    // colori che seguono chiaro/scuro
    readonly property color ink: dark ? "#FFFFFF" : "#131A26"
    readonly property color muted: dark ? Qt.rgba(1, 1, 1, 0.72) : "#4B5668"
    readonly property color carta: "#12245A"           // inchiostro sulla carta: gli oggetti hanno i loro colori, chiaro o scuro

    // i widget (tranne i post-it, di carta) sono blocchi di metallo grafite coi pannelli neri: scritte avorio, un rosso solo per le feste e oggi
    readonly property color avorio: "#F5F1E6"
    readonly property color cenere: "#A3A5AB"          // le scritte piccole
    readonly property color rosso: "#FF6A58"
    readonly property color acceso: "#34363D"          // sotto la mano, e le caselle dove si scrive
    function festa(d) {
        if (Tr.codice !== "it") return d.getDay() === 0 || (d.getDate() === 1 && d.getMonth() === 0) || (d.getDate() === 25 && d.getMonth() === 11);     // fuori dall'Italia: domeniche, Capodanno e Natale      // domeniche, feste nazionali, Pasqua e Pasquetta
        if (d.getDay() === 0 || ["1-1", "6-1", "25-4", "1-5", "2-6", "15-8", "1-11", "8-12", "25-12", "26-12"].indexOf(d.getDate() + "-" + (d.getMonth() + 1)) >= 0) return true;
        const a = d.getFullYear(), g = a % 19, c = Math.floor(a / 100), h = (c - Math.floor(c / 4) - Math.floor((8 * c + 13) / 25) + 19 * g + 15) % 30;
        const i = h - Math.floor(h / 28) * (1 - Math.floor(29 / (h + 1)) * Math.floor((21 - g) / 11)), j = (a + Math.floor(a / 4) + i + 2 - c + Math.floor(c / 4)) % 7, l = i - j;
        const m = 3 + Math.floor((l + 40) / 44), p = new Date(a, m - 1, l + 28 - 31 * Math.floor(m / 4) + 1);      // lunedì dell'Angelo
        return d.getMonth() === p.getMonth() && d.getDate() === p.getDate();
    }

    // catalogo: nome, icona e misure possibili (la prima è quella di partenza)
    readonly property var defs: ({
        ora:        { nome: Tr.t("Ora"),        o: "orologio",      sizes: [[2, 1], [1, 1], [2, 2]] },
        calendario: { nome: Tr.t("Calendario"), o: "calendario_largo", sizes: [[2, 1], [1, 1], [2, 2]] },
        nota:       { nome: Tr.t("Nota"),       o: "foglietto",     sizes: [[2, 1], [2, 2]] },
        dafare:     { nome: Tr.t("Da fare"),    o: "elenco",      sizes: [[2, 1], [2, 2]] }
    })
    // i post-it: il primo è nota.txt, gli altri nota-2.txt … nota-6.txt. Toglierne uno non cancella quello che c'è scritto
    readonly property int maxNote: 6
    readonly property var carte: [
        { o: "", tinta: "#FFE999", tenue: "#8A6A1E" }, { o: "_celeste", tinta: "#9ED0FA", tenue: "#2F5F8F" },
        { o: "_bianco", tinta: "#F6F7FA", tenue: "#66758F" }, { o: "_arancio", tinta: "#FFBE82", tenue: "#8A4B12" }
    ]
    property int scrivi: -1                            // il post-it appena aggiunto: si comincia a scrivere subito
    readonly property var defaultList: ["ora", "calendario", "nota", "dafare"]
    // file salvati dalle versioni vecchie: chi non aveva toccato niente ha la scrivania nuova, gli altri tengono ordine e misure.
    // I widget che non esistono più li salta apply(), in ogni versione
    function converti(o) {
        if (!o || o.v === 4 || !Array.isArray(o.widget)) return o;
        const P = { lato: o.lato, scuro: o.scuro, minuti: o.minuti }, L = o.widget.filter(w => w), chi = L.map(w => w.k).join(","), intatta = L.every(w => !w.t);
        if (o.v === 3) {
            const tolti = ["luna", "focus", "computer", "disco"];
            return intatta && L.filter(w => tolti.indexOf(w.k) < 0).map(w => w.k).join(",") === "ora,nota,calendario,dafare" ? P : Object.assign(P, { widget: L });
        }
        if (intatta && chi === (o.v === 2 ? "musica,ora,calendario,focus,nota,computer,disco" : "ora,cpu,calendario,memoria,disco,nota,sicurezza,focus")) return P;
        const mis = o.v === 2 ? { calendario: [0, 2, 2] } : { ora: [1, 0, 2], calendario: [2, 0], nota: [0, 1] };      // l'ordine delle forme era un altro
        return Object.assign(P, { widget: L.map(w => ({ k: w.k, t: mis[w.k] ? mis[w.k][w.t || 0] || 0 : o.v === 2 ? w.t : 0 })) });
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
        for (const w of list) {
            if (!w || !defs[w.k]) continue;
            const n = w.k === "nota" ? Math.max(0, Math.min(maxNote - 1, Math.round(Number(w.n)) || 0)) : 0;
            if (seen[w.k + n]) continue;
            seen[w.k + n] = true;
            tiles.append({ k: w.k, t: Math.max(0, Number(w.t) || 0), s: Math.max(3, Math.min(8, Math.round(Number(w.s)) || 4)), n: n, c: Math.max(0, Math.round(Number(w.c)) || 0) % carte.length });
        }
        rev++;
    }
    function save() {
        const list = [];
        for (let i = 0; i < tiles.count; i++) { const q = tiles.get(i), w = { k: q.k, t: q.t, s: q.s }; if (q.k === "nota") { w.n = q.n; w.c = q.c; } list.push(w); }
        store.setText(JSON.stringify({ v: 4, lato: side, scuro: darkPick, minuti: shell ? Math.round(shell.focusTotal / 60) : 25, widget: list }, null, 1));
    }
    function changed() { rev++; save(); }
    function togli(i) { tiles.remove(i); changed(); }      // qui e non nel pulsante: tolta la casella, il pulsante non c'è più e il resto non partirebbe
    function has(k) { rev; for (let i = 0; i < tiles.count; i++) if (tiles.get(i).k === k) return true; return false; }

    // un widget in più: in fondo, o subito dopo quello dato. Se non ci sta si prova più piccolo; se no niente
    property bool pieno: false
    function notaLibera() { rev; for (let n = 0; n < maxNote; n++) { let c = false; for (let i = 0; i < tiles.count; i++) if (tiles.get(i).k === "nota" && tiles.get(i).n === n) c = true; if (!c) return n; } return -1; }
    function cartaLibera() { rev; const usate = {}; for (let i = 0; i < tiles.count; i++) if (tiles.get(i).k === "nota") usate[tiles.get(i).c] = true; for (let c = 0; c < carte.length; c++) if (!usate[c]) return c; return Math.max(0, notaLibera()) % carte.length; }      // un colore che non c'è ancora
    function aggiungi(k, dopo, t, s) {
        const n = k === "nota" ? notaLibera() : 0, prima = gridH, i = dopo === undefined ? tiles.count : dopo + 1;
        if (n < 0) return false;
        tiles.insert(i, { k: k, t: t || 0, s: s || 4, n: n, c: k === "nota" ? cartaLibera() : 0 }); rev++;
        const troppo = () => screen && gridH > Math.max(prima, screen.height - 160);      // non oltre il dock
        while (troppo() && tiles.get(i).s > 3) { tiles.setProperty(i, "s", tiles.get(i).s - 1); rev++; }
        pieno = troppo();
        if (pieno) { tiles.remove(i); rev++; return false; }
        changed();
        return true;
    }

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

    readonly property var it: Tr.loc
    readonly property bool live: shown && !(shell !== null && shell.covered)      // non si vedono: non lavorano
    // i secondi servono solo al quadrante con le tacche: senza, ci si sveglia una volta al minuto
    readonly property bool secondi: placed.tiles.some(q => q.w === q.h && tiles.get(q.i) && tiles.get(q.i).k === "ora")
    SystemClock { id: clock; precision: win.secondi ? SystemClock.Seconds : SystemClock.Minutes; enabled: win.live }

    // ════════════════ le caselle ════════════════
    Repeater {
        model: tiles
        delegate: Item {
            id: tile
            required property int index
            required property string k
            required property int t
            required property int s
            required property int n
            required property int c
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
            Behavior on x { enabled: tile.entered && tile.molla && !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.3 } }
            Behavior on y { enabled: tile.entered && tile.molla && !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.3 } }
            Behavior on width { enabled: tile.entered && tile.molla && !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.3 } }
            Behavior on height { enabled: tile.entered && tile.molla && !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.3 } }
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
            Behavior on enterOff { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.2 } }
            transform: Translate { x: tile.dx; y: tile.dy + tile.enterOff }
            opacity: entered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
            ParallelAnimation {
                id: settle
                NumberAnimation { target: tile; property: "dx"; to: 0; duration: Theme.medio; easing.type: Easing.OutCubic }
                NumberAnimation { target: tile; property: "dy"; to: 0; duration: Theme.medio; easing.type: Easing.OutCubic }
            }

            // si alza al passaggio del mouse; trema in modalità modifica
            HoverHandler { id: hov }
            readonly property bool lifted: hov.hovered && !win.editing && !win.ridim
            scale: (entered ? 1 : 0.9) * (ma.dragging ? 1.06 : lifted ? 1.03 : 1)
            Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaCalma; damping: Theme.frenoCalmo; epsilon: 0.002 } }
            SequentialAnimation on rotation {
                running: win.editing && !ma.dragging && !tile.tira && !Theme.fermo
                loops: Animation.Infinite
                NumberAnimation { to: 1.1; duration: 120 + (tile.index % 3) * 15; easing.type: Easing.InOutSine }
                NumberAnimation { to: -1.1; duration: 120 + (tile.index % 3) * 15; easing.type: Easing.InOutSine }
                onRunningChanged: if (!running) tile.rotation = 0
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
                property int n: tile.n
                property int c: tile.c
                property int posto: tile.index
                enabled: !win.editing
                sourceComponent: ({ ora: tile.tacche ? cOra : cPalette, calendario: cCal, nota: cNota, dafare: cFare })[tile.k]
            }

            // comandi della modalità modifica
            Rectangle {   // togli
                x: -7; y: -7
                width: 24; height: 24; radius: height / 2
                color: win.dark ? "#3A4250" : "#E6EBF2"
                border.width: 1; border.color: Qt.rgba(0, 0, 0, 0.12)
                visible: win.editing
                scale: win.editing ? 1 : 0
                Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo } }
                Rectangle { anchors.centerIn: parent; width: 10; height: 2; radius: height / 2; color: win.dark ? "white" : Theme.ink }
                MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: win.togli(tile.index) }
            }
            Rectangle {   // dove andrà a finire
                visible: tile.tira !== null
                x: tile.versoSinistra ? tile.width - width : 0
                width: tile.tira ? win.lungo(tile.tw * tile.tira.s) : 0; height: tile.tira ? win.lungo(tile.th * tile.tira.s) : 0
                radius: Theme.rXl; color: "transparent"; border.width: 2; border.color: Qt.rgba(1, 1, 1, 0.75)
            }
            Item {   // la maniglia: un arco nell'angolo
                id: maniglia
                width: 30; height: 30
                x: tile.versoSinistra ? -8 : tile.width - 22
                y: tile.height - 22
                opacity: win.editing || hov.hovered || presa.containsMouse || tile.tira ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                Canvas {
                    anchors.fill: parent
                    transform: Scale { origin.x: 15; xScale: tile.versoSinistra ? -1 : 1 }
                    onPaint: {
                        const c = getContext("2d"); c.reset(); c.lineCap = "round";
                        for (const [col, w] of [["rgba(18,36,90,0.55)", 7], ["#FFFFFF", 4]]) { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); c.arc(7, 7, 17, 0.12, Math.PI / 2 - 0.12); c.stroke(); }
                    }
                }
                scale: presa.containsMouse || tile.tira ? 1.15 : 1
                Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.005 } }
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
                width: quanto.implicitWidth + 24; height: 32; radius: height / 2; color: "#12245A"
                Text { id: quanto; anchors.centerIn: parent; text: (tile.tira ? tile.tira.s * 25 : 100) + "%"; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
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
        Behavior on opacity { NumberAnimation { duration: Theme.breve } }
        Chip { text: win.galleryOpen ? Tr.t("Chiudi") : Tr.t("+  Aggiungi widget"); on: win.galleryOpen; dark: win.dark; onClicked: win.galleryOpen = !win.galleryOpen }
        Chip { text: win.side === "destra" ? Tr.t("Lato: destra") : Tr.t("Lato: sinistra"); dark: win.dark; onClicked: { win.side = win.side === "destra" ? "sinistra" : "destra"; win.save(); } }
        Chip { text: win.dark ? Tr.t("Scuri") : Tr.t("Chiari"); dark: win.dark; visible: !Theme.dark && win.secondi; onClicked: { win.darkPick = !win.darkPick; win.save(); } }
        Chip { text: Tr.t("Fine"); on: true; dark: win.dark; onClicked: if (win.shell) win.shell.widgetEdit = false }
    }

    // raccolta dei widget da aggiungere
    Rectangle {
        id: gallery
        radius: Theme.radiusLg
        color: win.dark ? "#1B212C" : "#FFFFFF"
        border.width: 1; border.color: win.dark ? Qt.rgba(1, 1, 1, 0.10) : Qt.rgba(0, 0, 0, 0.08)
        x: win.side === "destra" ? win.width - win.pad - width : win.pad
        y: win.screen && bar.y + bar.height + 12 + height > win.screen.height - 90 ? bar.y - 12 - height : bar.y + bar.height + 12      // sotto la barra; se lì c'è il dock, sopra
        width: Math.max(galFlow.implicitWidth, galDice.visible ? galDice.implicitWidth : 0) + 36
        height: (galFlow.visible ? 86 : 0) + (galDice.visible ? 20 : 0) + 28
        visible: win.galleryOpen
        Row {
            id: galFlow
            x: 18; y: 14
            visible: galRip.count > 0
            spacing: 14
            Repeater {
                id: galRip
                model: Object.keys(win.defs).filter(k => k === "nota" ? win.notaLibera() >= 0 : !win.has(k))      // di post-it se ne può sempre aggiungere un altro
                Item {
                    id: gEntry
                    required property string modelData
                    readonly property var d: win.defs[modelData]
                    width: 92; height: 86
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: -4; width: 108; height: 60
                        fillMode: Image.PreserveAspectFit
                        source: "img/oggetti/" + gEntry.d.o + (gEntry.modelData === "nota" ? win.carte[win.cartaLibera()].o : "") + ".png"
                        smooth: true; mipmap: true
                        scale: gma.containsMouse ? 1.1 : 1
                        Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo } }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 62
                        text: gEntry.d.nome
                        color: win.ink
                        font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold
                    }
                    MouseArea {
                        id: gma
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: win.aggiungi(gEntry.modelData)
                    }
                }
            }
        }
        Text {
            id: galDice
            x: 18; y: galFlow.visible ? 102 : 14
            visible: win.pieno || galRip.count === 0
            text: win.pieno ? Tr.t("Non c'è più posto: togli o rimpicciolisci qualcosa.") : Tr.t("Hai già tutti i widget sulla scrivania.")
            color: win.muted
            font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
        }
    }

    // ════════════════ i widget ════════════════
    // ── Ora: quadrante con 60 tacche lungo il bordo e cifre strette. Piccolo: poche tacche e cifre più grandi ──
    // la tacca del secondo attuale è nera, quelle passate schiariscono man mano: una scia che gira
    Component {
        id: cOra
        Item {
            id: dial
            readonly property color tick: win.avorio
            readonly property bool grande: Math.min(width, height) >= 190
            readonly property real misura: Math.min(width, height) / (grande ? 276 : 132)
            readonly property real inset: (grande ? 27 : 20) * misura
            Pezzo { nome: dial.grande ? "quadrante_grande" : "quadrante"; anchors.margins: -24 * dial.misura }
            readonly property real tickLen: grande ? Math.min(width, height) * 0.05 : 7
            Canvas {
                id: ticks
                anchors.fill: parent
                readonly property int quante: dial.grande ? 60 : 12
                property int sec: Math.floor(clock.seconds * quante / 60)      // piccolo: un passo ogni cinque secondi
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
                    const r = Math.max(4, win.raggio(width, height) - m + 1), L = dial.tickLen;
                    c.lineWidth = dial.grande ? Math.min(width, height) * 0.013 : 3;
                    c.lineCap = "round";
                    for (let i = 0; i < quante; i++) {
                        if (!dial.grande && i % 6 === 3) continue;      // le 3 e le 9: lì ci sono le cifre
                        const p = at(i / quante, w, h, r);
                        const age = (sec - i + quante) % quante;      // 0 = adesso, poi via via più vecchie
                        c.strokeStyle = Qt.rgba(tc.r, tc.g, tc.b, 1 - age / quante * 0.85);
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
                thick: dial.grande ? size / 40 : 0
                roundColon: true
                fg: dial.tick
                // grande quanto il quadrante lascia libero dentro le tacche
                readonly property real freeW: dial.width - 2 * (dial.inset + dial.tickLen + (dial.grande ? Math.min(dial.width, dial.height) * 0.045 : 4))
                readonly property real freeH: dial.height - 2 * (dial.inset + dial.tickLen + 6)
                size: Math.max(12, Math.min(freeH * 0.86, freeW / (probe.advanceWidth / 100)))
                // stesso spazio sui quattro lati: sul quadrante largo le cifre si distanziano
                readonly property real ys: Math.max(1, Math.min(dial.grande ? 1.32 : 1.2, freeH * 0.80 / (size * 0.70)))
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

    // ── Calendario: pannelli neri nel metallo e scritte che girano come rulli; uno è per gli insulti (frasi.json) ──
    // Un clic gira il rullo e ne esce un altro. Piccolo: l'insulto sta dietro al numero. Grande: anche il mese intero, si sfoglia e si tocca un giorno.
    // Gli impegni sono quelli detti ad Astro (agenda.json): si legge solo quando cambia
    Component {
        id: cCal
        Item {
            id: cal
            readonly property int tw: parent ? parent.tw : 2
            readonly property int th: parent ? parent.th : 1
            readonly property string oggi: Qt.formatDate(clock.date, "yyyy-MM-dd")
            property string foglio: ""                     // il giorno sui rulli
            property string scelto: ""                     // un altro giorno, toccato nel mese
            property int sposta: 0                         // mesi avanti o indietro
            property bool voltato: false                   // piccolo: si vede la frase
            readonly property bool altrove: scelto !== "" || sposta !== 0
            readonly property date mese: { const d = new Date((foglio || oggi) + "T12:00"); return new Date(d.getFullYear(), d.getMonth() + sposta, 1, 12); }
            property string frase: ""
            property int giri: 0                        // giri di oggi per vederne un altro
            property var tutte: ({ frasi: [], feste: {} })
            property var mie: []
            property var agenda: ({})                      // "2026-12-28" → [{ q, cosa, tutto }]
            // ogni giorno la sua; girando si pesca dall'altra metà, così non si rovina la sorpresa di domani
            function scegli() {
                const ital = Tr.codice === "it", L = (ital ? tutte.frasi : Tr.frasi).concat(mie), d = new Date(oggi + "T12:00");
                if (!L.length) return "";
                const festa = ital && tutte.feste[Qt.formatDate(d, "dd-MM")];
                if (festa && giri === 0) return festa;
                return L[(Math.floor(d.getTime() / 864e5) + (giri ? Math.floor(L.length / 2) + giri : 0)) % L.length];
            }
            function gira(cambia) { cambia(); frase = scegli(); }
            function torna() { scelto = ""; sposta = 0; }
            function tocca() {
                if (altrove) torna();
                else if (tw === 1) gira(() => { if (voltato) giri++; voltato = !voltato; });
                else gira(() => { giri++; });
            }
            function leggi(t) {
                const A = {};
                try {
                    for (const x of JSON.parse(t)) {
                        if (!x || !(x.quando > 0) || !x.cosa) continue;
                        const g = Qt.formatDate(new Date(x.quando * 1000), "yyyy-MM-dd");
                        (A[g] = A[g] || []).push({ q: x.quando * 1000, cosa: String(x.cosa).replace(/\s+/g, " "), tutto: !!x.tutto });
                    }
                } catch (e) {}
                for (const g in A) A[g].sort((a, b) => a.q - b.q);
                agenda = A;
            }
            function riga(x) { return (x.tutto ? "" : Qt.formatTime(new Date(x.q), "HH:mm") + "  ") + x.cosa; }
            function lontano(g) {
                const n = Math.round((new Date(g + "T12:00") - new Date(oggi + "T12:00")) / 864e5);
                return n === 0 ? Tr.t("Oggi") : n === 1 ? Tr.t("Domani") : n === -1 ? Tr.t("Ieri") : n > 0 ? Tr.t("Tra %1 giorni", n) : Tr.t("%1 giorni fa", -n);
            }
            readonly property string prossimo: { const L = (agenda[oggi] || []).filter(x => x.tutto || x.q >= clock.date.getTime() - 60000); return L.length ? riga(L[0]) + (L.length > 1 ? "  +" + (L.length - 1) : "") : ""; }
            readonly property string linguaOra: Tr.codice + Tr.pronta
            onLinguaOraChanged: frase = scegli()
            onOggiChanged: if (foglio !== "" && foglio !== oggi) gira(() => { giri = 0; voltato = false; torna(); foglio = oggi; })
            Component.onCompleted: foglio = oggi
            HoverHandler { id: sopra }
            Timer { interval: 25000; running: (cal.altrove || cal.voltato) && !sopra.hovered; onTriggered: { cal.torna(); cal.voltato = false; } }      // da solo torna a oggi
            FileView { path: Quickshell.shellPath("frasi.json"); onLoaded: { try { cal.tutte = JSON.parse(text()); } catch (e) {} cal.frase = cal.scegli(); } }
            FileView {   // le tue, una per riga
                path: Quickshell.env("HOME") + "/.config/orbita/frasi.txt"; printErrors: false
                onLoaded: { cal.mie = text().split("\n").map(r => r.trim().slice(0, 90)).filter(r => r); cal.frase = cal.scegli(); }
            }
            FileView { path: Quickshell.env("HOME") + "/.config/orbita/agenda.json"; printErrors: false; watchChanges: true; onFileChanged: reload(); onLoaded: cal.leggi(text()); onLoadFailed: cal.agenda = {} }
            Pezzo { nome: cal.th > 1 ? "calendario_grande" : cal.tw > 1 ? "calendario_largo" : "calendario" }

            // i pannelli stanno dove li mette _calendario() in strumenti/oggetti3d.py
            readonly property date d: new Date((scelto || foglio || "2026-01-01") + "T12:00")
            readonly property color tinta: win.festa(d) ? win.rosso : win.avorio
            readonly property var suoi: scelto ? agenda[scelto] || [] : []
            readonly property real fx: 13
            readonly property real fl: tw > 1 ? 92 : 106
            Rullo { x: cal.fx; y: 17; width: cal.fl; height: 15; testo: cal.d.toLocaleString(win.it, "dddd").toUpperCase(); tinta: cal.tinta }
            Rullo { x: cal.fx; y: 36; width: cal.fl; height: 58; cifre: !cal.voltato; testo: cal.voltato ? cal.frase : String(cal.d.getDate()); tinta: cal.voltato ? win.avorio : cal.tinta }
            Rullo { x: cal.fx; y: 98; width: cal.fl; height: 15; testo: cal.voltato && cal.prossimo ? cal.prossimo : win.it.standaloneMonthName(cal.d.getMonth(), Locale.LongFormat).toUpperCase() }
            Rectangle { visible: cal.tw === 1 && !cal.voltato && cal.prossimo !== ""; x: 104; y: 43; width: 7; height: 7; radius: height / 2; color: win.rosso }      // oggi c'è un impegno
            Rullo { visible: cal.tw > 1; x: 110; y: 17; width: 153; height: 15; tinta: win.rosso; testo: (cal.scelto ? cal.lontano(cal.scelto) : Tr.t("Insulto del giorno")).toUpperCase() }
            Rullo {
                visible: cal.tw > 1; x: 110; y: 36; width: 153; height: 58
                testo: !cal.scelto ? cal.frase : cal.suoi.length ? cal.suoi.map(cal.riga).join("\n") : Tr.t("Niente in agenda")
            }
            Rullo { visible: cal.tw > 1; x: 110; y: 98; width: 153; height: 15; testo: cal.prossimo || Tr.t("Niente in agenda"); tinta: cal.prossimo ? win.avorio : win.cenere; pallino: cal.prossimo !== "" }

            Item {      // il mese
                id: gm
                visible: cal.th > 1; x: 20; y: 119; width: 236; height: 137
                readonly property int lead: (new Date(cal.mese.getFullYear(), cal.mese.getMonth(), 1).getDay() + 6) % 7      // lunedì = 0
                readonly property int days: new Date(cal.mese.getFullYear(), cal.mese.getMonth() + 1, 0).getDate()
                readonly property int weeks: Math.ceil((lead + days) / 7)
                readonly property real cw: width / 7
                readonly property real ch: 112 / (weeks + 1)
                Scritta { x: 28; y: 3; width: parent.width - 56; height: 17; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 9; font.pixelSize: 13; font.letterSpacing: 0.6; color: win.avorio; text: (win.it.standaloneMonthName(cal.mese.getMonth(), Locale.LongFormat) + " " + cal.mese.getFullYear()).toUpperCase() }
                Repeater {
                    model: cal.th > 1 ? [-1, 1] : []
                    Rectangle {
                        required property int modelData
                        x: modelData < 0 ? 0 : gm.width - width; y: 3
                        width: 24; height: 17; radius: height / 2
                        color: fre.containsMouse ? "#34363D" : "transparent"
                        Glyph { anchors.centerIn: parent; path: parent.modelData < 0 ? "M15 5l-7 7 7 7" : "M9 5l7 7-7 7"; size: 12; stroke: 3.6; color: win.avorio }
                        MouseArea { id: fre; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cal.sposta += parent.modelData }
                    }
                }
                Grid {
                    y: 21; columns: 7
                    Repeater { model: [1, 2, 3, 4, 5, 6, 0].map(g => Tr.loc.standaloneDayName(g, Locale.NarrowFormat)); Scritta { required property string modelData; required property int index; width: gm.cw; height: gm.ch; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: modelData; color: index === 6 ? win.rosso : win.cenere; font.pixelSize: Theme.tMini } }
                    Repeater {
                        model: cal.th > 1 ? gm.weeks * 7 : 0
                        Item {
                            id: cella
                            required property int index
                            readonly property int n: index - gm.lead + 1
                            readonly property bool vera: n >= 1 && n <= gm.days
                            readonly property date dd: new Date(cal.mese.getFullYear(), cal.mese.getMonth(), n, 12)
                            readonly property string g: vera ? Qt.formatDate(dd, "yyyy-MM-dd") : ""
                            readonly property bool ora: vera && g === cal.oggi
                            width: gm.cw; height: gm.ch
                            Rectangle {      // oggi pieno; il giorno toccato cerchiato
                                anchors.centerIn: parent; width: Math.min(27, parent.width); height: Math.min(18, parent.height); radius: height / 2
                                color: cella.ora ? win.rosso : cm.containsMouse ? "#34363D" : "transparent"; visible: cella.vera
                                border.width: cal.scelto !== "" && cella.g === cal.scelto ? 2 : 0; border.color: win.avorio
                            }
                            Scritta { anchors.centerIn: parent; text: cella.vera ? cella.n : ""; color: cella.ora ? "#17181B" : cella.vera && win.festa(cella.dd) ? win.rosso : win.avorio; font.pixelSize: 13 }
                            Rectangle { visible: cella.vera && !!cal.agenda[cella.g]; x: parent.width / 2 + 9; y: parent.height / 2 - 8; width: 6; height: 6; radius: height / 2; color: cella.ora ? win.avorio : win.rosso; border.width: 1; border.color: "#0C0D0F" }
                            MouseArea { id: cm; anchors.fill: parent; enabled: cella.vera; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cal.scelto = cella.g === cal.oggi ? "" : cella.g; onPressAndHold: if (win.shell) win.shell.widgetEdit = true }
                        }
                    }
                }
            }
        }
    }

    // ── Post-it: foglietto con la puntina, si scrive e si salva da solo. Passandoci sopra: colore e «un altro» ──
    Component {
        id: cNota
        Item {
            id: foglio
            readonly property real fattore: parent && parent.fattore ? parent.fattore : 1
            readonly property int n: parent && parent.n !== undefined ? parent.n : -1
            readonly property int c: parent && parent.c !== undefined ? parent.c : 0
            readonly property var carta: win.carte[c] || win.carte[0]
            Pezzo { nome: (parent.height > 140 ? "foglio" : "foglietto") + foglio.carta.o }
            FileView {
                id: noteFile
                path: foglio.n < 0 ? "" : Quickshell.env("HOME") + "/.config/orbita/nota" + (foglio.n ? "-" + (foglio.n + 1) : "") + ".txt"
                printErrors: false
                watchChanges: true; onFileChanged: reload()        // anche Astro e l'altro schermo scrivono qui
                onLoaded: if (!note.activeFocus && !saveLater.running && note.text !== noteFile.text()) note.text = noteFile.text()
            }
            Timer { id: saveLater; interval: 600; onTriggered: noteFile.setText(note.text) }
            Component.onCompleted: if (win.scrivi === n) { win.scrivi = -1; note.forceActiveFocus(); }
            Flickable {
                id: scorre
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
                        font: note.font; color: note.text ? note.color : foglio.carta.tenue
                    }
                }
                TextArea.flickable: TextArea {
                    id: note
                    wrapMode: TextEdit.Wrap
                    textFormat: TextEdit.PlainText
                    color: "#12245A"
                    font.family: "Breip"; font.pixelSize: Theme.tTestata
                    renderType: foglio.fattore === 1 ? Text.NativeRendering : Text.QtRendering      // i tratti sottili restano interi
                    selectionColor: foglio.c === 3 ? "#7DB8FF" : "#FFB347"
                    selectedTextColor: "#12245A"
                    leftPadding: 8; rightPadding: 8; topPadding: 0; bottomPadding: 0
                    background: null
                    onTextChanged: if (activeFocus) saveLater.restart()
                    onActiveFocusChanged: if (!activeFocus && saveLater.running) { saveLater.stop(); noteFile.setText(text); }
                    Keys.onEscapePressed: focus = false
                }
            }
            Scorri { di: scorre; x: parent.width - 13; color: foglio.carta.tenue }
            HoverHandler { id: qui }
            Row {
                x: parent.width - width - 12; y: 9; spacing: 6
                opacity: qui.hovered && !win.editing && !win.ridim ? 1 : 0; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                Rectangle {   // il colore dopo
                    width: 18; height: 18; radius: height / 2; color: win.carte[(foglio.c + 1) % win.carte.length].tinta
                    border.width: 2; border.color: "#12245A"
                    scale: mc.containsMouse ? 1.15 : 1
                    Accessible.role: Accessible.Button; Accessible.name: Tr.t("Colore")
                    MouseArea { id: mc; anchors.fill: parent; anchors.margins: -3; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { tiles.setProperty(foglio.parent.posto, "c", (foglio.c + 1) % win.carte.length); win.save(); } }
                }
                Rectangle {   // un altro post-it, qui accanto
                    visible: win.notaLibera() >= 0
                    width: 18; height: 18; radius: height / 2; color: "#12245A"
                    scale: mp.containsMouse ? 1.15 : 1
                    Accessible.role: Accessible.Button; Accessible.name: Tr.t("Nuova nota")
                    Glyph { anchors.centerIn: parent; path: "M12 5v14M5 12h14"; size: 11; stroke: 4; color: "white" }
                    MouseArea {
                        id: mp; anchors.fill: parent; anchors.margins: -3; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            const q = tiles.get(foglio.parent.posto);
                            win.scrivi = win.notaLibera();
                            if (!win.aggiungi("nota", foglio.parent.posto, q.t, q.s)) { win.scrivi = -1; if (win.shell) win.shell.widgetEdit = true; win.galleryOpen = true; }      // non ci sta: si apre la modifica, che lo dice
                        }
                    }
                }
            }
        }
    }

    // ── Da fare: si scrive e si preme Invio; un clic spunta e manda in fondo, tenendo premuto si sposta, la × toglie (e si rimette) ──
    Component {
        id: cFare
        Item {
            id: fa
            readonly property bool grande: height > 140
            readonly property int mancano: { let n = 0; rif; for (let i = 0; i < cose.count; i++) if (!cose.get(i).fatto) n++; return n; }
            property int rif: 0
            property var tolta: null                       // l'ultima tolta, per qualche secondo: { testo, fatto, i }
            ListModel { id: cose }
            FileView {
                id: fileFare
                path: Quickshell.env("HOME") + "/.config/orbita/dafare.json"; printErrors: false
                watchChanges: true; onFileChanged: reload()        // anche il comando «dafare» e Astro scrivono qui
                onLoaded: {
                    if (text() === fa.scritto()) return;           // l'ho appena scritto io: niente da rifare
                    try { const L = JSON.parse(text()).filter(v => v && v.testo); cose.clear(); for (const v of L) cose.append({ testo: String(v.testo), fatto: !!v.fatto }); fa.ordina(); } catch (e) {}
                    fa.rif++;
                }
            }
            function scritto() { const L = []; for (let i = 0; i < cose.count; i++) L.push({ testo: cose.get(i).testo, fatto: cose.get(i).fatto }); return JSON.stringify(L, null, 1); }
            function salva() { fileFare.setText(scritto()); rif++; }
            function togli(i) { tolta = { testo: cose.get(i).testo, fatto: cose.get(i).fatto, i: i }; ripensaci.restart(); cose.remove(i); salva(); }
            function ordina() { let f = 0; for (let i = 0; i < cose.count; i++) if (!cose.get(i).fatto) { if (i !== f) cose.move(i, f, 1); f++; } }      // i fatti in fondo
            Timer { id: dopo; interval: 550; onTriggered: { fa.ordina(); fa.salva(); } }      // prima si vede la spunta, poi scende
            Timer { id: ripensaci; interval: 7000; onTriggered: fa.tolta = null }
            Pezzo { nome: fa.grande ? "elenco_grande" : "elenco" }
            Scritta { visible: fa.grande; x: 24; y: 26; text: Tr.t("Da fare"); color: win.avorio; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
            Scritta { id: conto; x: parent.width - width - 24; y: fa.grande ? 28 : riga.y; height: fa.grande ? 18 : riga.height; verticalAlignment: Text.AlignVCenter; text: !cose.count ? "" : fa.mancano ? Tr.t("%1 di %2", cose.count - fa.mancano, cose.count) : Tr.t("Finito!"); color: win.cenere; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
            Item {
                id: riga
                x: 18; y: fa.grande ? 54 : 21; width: parent.width - 36 - (fa.grande ? 0 : conto.implicitWidth + 14); height: 26
                Rectangle { anchors.fill: parent; radius: Theme.rM; color: campo.activeFocus ? "#24262C" : "#1F2126"; border.width: campo.activeFocus ? 2 : 0; border.color: win.avorio }
                Glyph { x: 7; anchors.verticalCenter: parent.verticalCenter; path: "M12 5v14M5 12h14"; size: 14; stroke: 3; color: win.avorio }
                TextField {
                    id: campo
                    anchors.fill: parent; leftPadding: 27; rightPadding: 10; topPadding: 0; bottomPadding: 0
                    verticalAlignment: TextInput.AlignVCenter; background: null; maximumLength: 120
                    placeholderText: Tr.t("Aggiungi una cosa da fare"); placeholderTextColor: win.cenere; color: win.avorio
                    selectionColor: win.avorio; selectedTextColor: "#17181B"
                    font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
                    onAccepted: { const t = text.trim(); if (!t) return; cose.insert(0, { testo: t, fatto: false }); text = ""; fa.salva(); elenco.positionViewAtBeginning(); }
                    Keys.onEscapePressed: focus = false
                }
            }
            ListView {
                id: elenco
                x: 20; y: riga.y + 28; width: parent.width - 40; height: parent.height - y - 18
                clip: true; model: cose; boundsBehavior: Flickable.StopAtBounds
                move: Transition { NumberAnimation { property: "y"; duration: Theme.medio; easing.type: Easing.OutCubic } }
                moveDisplaced: Transition { NumberAnimation { property: "y"; duration: Theme.breve; easing.type: Easing.OutCubic } }
                addDisplaced: Transition { NumberAnimation { property: "y"; duration: Theme.breve; easing.type: Easing.OutCubic } }
                removeDisplaced: Transition { NumberAnimation { property: "y"; duration: Theme.breve; easing.type: Easing.OutCubic } }
                delegate: Item {
                    id: voce
                    required property int index
                    required property string testo
                    required property bool fatto
                    readonly property bool vicino: vm.containsMouse || xm.containsMouse
                    width: ListView.view.width; height: Math.max(23, dice.implicitHeight + 6)
                    z: vm.porta ? 5 : 0
                    Rectangle { x: 28; width: parent.width - 32; height: 1; anchors.bottom: parent.bottom; color: "#26282E"; visible: !vm.porta && voce.index < cose.count - 1 }
                    Rectangle { anchors.fill: parent; anchors.margins: 1; radius: Theme.rS; visible: vm.porta; color: win.acceso; border.width: 2; border.color: win.avorio }
                    Rectangle {
                        id: tondo
                        x: 5; y: 3; width: 17; height: 17; radius: height / 2
                        color: voce.fatto ? win.avorio : vm.containsMouse ? win.acceso : "transparent"; border.width: voce.fatto ? 0 : 2; border.color: vm.containsMouse ? win.avorio : "#7D8088"
                        Behavior on color { ColorAnimation { duration: Theme.breve } }
                        Glyph { anchors.centerIn: parent; path: "M5 13l4 4L19 7"; size: 12; stroke: 4; color: "#17181B"; scale: voce.fatto ? 1 : 0; visible: scale > 0; Behavior on scale { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutBack; easing.overshoot: 3 } } }
                        SequentialAnimation { id: salto; NumberAnimation { target: tondo; property: "scale"; to: 0.75; duration: Theme.rapido } SpringAnimation { target: tondo; property: "scale"; to: 1; spring: 5; damping: 0.22; epsilon: 0.01 } }
                    }
                    Scritta { id: dice; x: 28; y: 3; width: parent.width - 52; wrapMode: Text.Wrap; maximumLineCount: fa.grande ? 3 : 2; elide: Text.ElideRight; textFormat: Text.PlainText; text: voce.testo; color: voce.fatto ? "#8E9098" : win.avorio; font.strikeout: voce.fatto; font.pixelSize: Theme.tVoce; font.weight: voce.fatto ? Font.DemiBold : Font.Bold }
                    MouseArea {
                        id: vm
                        property bool porta: false
                        anchors.fill: parent; hoverEnabled: true; preventStealing: porta; pressAndHoldInterval: 280
                        cursorShape: porta ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                        onClicked: { cose.setProperty(voce.index, "fatto", !voce.fatto); salto.restart(); fa.salva(); dopo.restart(); }
                        onPressAndHold: if (!voce.fatto && !dopo.running) porta = true
                        onPositionChanged: (m) => {
                            if (!porta) return;
                            const y = mapToItem(elenco.contentItem, m.x, m.y).y, j = elenco.indexAt(10, y), v = j < 0 ? null : elenco.itemAtIndex(j);
                            if (!v || j === voce.index || cose.get(j).fatto) return;
                            if (j > voce.index ? y > v.y + v.height - voce.height : y < v.y + voce.height) cose.move(voce.index, j, 1);      // misure diverse: si scambiano solo quando non tornerebbero indietro
                        }
                        onReleased: if (porta) { porta = false; fa.salva(); }
                        onCanceled: porta = false
                    }
                    Item {
                        anchors.right: parent.right; width: 23; height: 23; visible: voce.vicino && !vm.porta
                        Glyph { anchors.centerIn: parent; path: "M6 6l12 12M18 6L6 18"; size: 12; stroke: 3; color: xm.containsMouse ? win.rosso : win.cenere }
                        MouseArea { id: xm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: fa.togli(voce.index) }
                    }
                }
                Scritta { visible: cose.count === 0 && !fa.tolta; width: parent.width; height: parent.height; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; wrapMode: Text.WordWrap; text: Tr.t("Niente da fare. Che vita!"); color: win.cenere; font.pixelSize: Theme.tTesto }
            }
            Rectangle {   // la riga tagliata in fondo sfuma nella carta
                x: elenco.x; y: elenco.y + elenco.height - height; width: elenco.width; height: 16
                visible: !elenco.atYEnd && elenco.contentHeight > elenco.height + 4
                gradient: Gradient { GradientStop { position: 0; color: "#001F2224" } GradientStop { position: 0.75; color: "#1F2224" } }
            }
            Scorri { di: elenco; x: parent.width - 18; color: win.cenere }
            Rectangle {   // appena tolta una: si può rimettere
                visible: fa.tolta !== null
                anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - height - 16
                width: rim.width + 24; height: 26; radius: height / 2; color: rm.containsMouse ? "#FFFFFF" : win.avorio
                Row {
                    id: rim
                    anchors.centerIn: parent; spacing: 7
                    Glyph { anchors.verticalCenter: parent.verticalCenter; path: "M9 6L4 11l5 5M4 11h10a5 5 0 0 1 0 10h-3"; size: 13; stroke: 3; color: "#17181B" }
                    Scritta { anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Rimetti"); color: "#17181B"; font.pixelSize: Theme.tVoce }
                }
                MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const v = fa.tolta; fa.tolta = null; if (!v) return; cose.insert(Math.min(v.i, cose.count), { testo: v.testo, fatto: v.fatto }); fa.ordina(); fa.salva(); } }
            }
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
    // quanto c'è ancora sotto: una linguetta, solo se il testo o l'elenco non ci sta tutto
    component Scorri: Rectangle {
        property Flickable di
        y: di.y + di.visibleArea.yPosition * di.height
        width: 3; height: Math.max(14, di.visibleArea.heightRatio * di.height); radius: width / 2
        opacity: 0.5
        visible: di.contentHeight > di.height + 10
    }
    // una finestra del calendario: se cambia il testo, il rullo gira
    component Rullo: Item {
        id: ru
        property string testo
        property color tinta: win.avorio
        property bool cifre: false
        property bool pallino: false
        property string visto: ""             // quello che si legge ora, coi suoi modi: cambia a metà del giro
        property color vista: win.avorio
        property bool grandi: false
        property real gira: 0
        clip: true
        function mostra() { visto = testo; vista = tinta; grandi = cifre; }
        function cambia() { if (visto === "" || !visible || Theme.fermo) { giro.stop(); gira = 0; mostra(); } else giro.restart(); }
        onTestoChanged: cambia()
        onTintaChanged: if (!giro.running) cambia()
        onCifreChanged: if (!giro.running) cambia()
        onVisibleChanged: if (visible) mostra()
        Component.onCompleted: mostra()
        SequentialAnimation {
            id: giro
            NumberAnimation { target: ru; property: "gira"; to: -1; duration: Theme.breve; easing.type: Easing.InCubic }
            ScriptAction { script: { ru.mostra(); ru.gira = 1; } }
            NumberAnimation { target: ru; property: "gira"; to: 0; duration: Theme.lungo; easing.type: Easing.OutBack; easing.overshoot: 0.8 }
        }
        Item {
            width: parent.width; height: parent.height; y: ru.gira * height
            Cifre { visible: ru.grandi; anchors.fill: parent; text: ru.grandi ? ru.visto : ""; size: 62; color: ru.vista }
            Rectangle { visible: ru.pallino; x: 7; anchors.verticalCenter: parent.verticalCenter; width: 6; height: 6; radius: height / 2; color: win.rosso }
            Scritta {
                visible: !ru.grandi; x: ru.pallino ? 17 : 7; y: riga ? 0 : 4; width: parent.width - x - 7; height: parent.height - 2 * y
                readonly property bool riga: ru.height < 20
                text: ru.grandi ? "" : ru.visto; textFormat: Text.PlainText; wrapMode: riga ? Text.NoWrap : Text.WordWrap; elide: Text.ElideRight
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                fontSizeMode: Text.Fit; minimumPixelSize: 9; font.pixelSize: riga ? 11 : 15; lineHeight: riga ? 1 : 0.95; color: ru.vista
            }
        }
        Rectangle { visible: ru.grandi; y: parent.height / 2 - 0.8; width: parent.width; height: 1.6; color: "#0B0B0D" }      // fra le due palette
    }
    component Scritta: Text {
        property bool ombra: false
        font.family: Theme.fontUi; font.weight: Font.Bold
        style: ombra ? Text.Raised : Text.Normal
        styleColor: "#99200F04"
    }
    // cifre strette, col disegno (non la riga) al centro esatto dell'altezza data
    component Cifre: Text {
        property real size: 40
        property string famiglia: "Bebas Neue"
        property bool ombra: false
        TextMetrics { id: cm; font.family: famiglia; font.pixelSize: 100; font.weight: Font.Bold; text: "0" }
        FontMetrics { id: cf; font: cm.font }
        verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter
        font.family: famiglia; font.pixelSize: size; font.weight: Font.Bold
        renderType: Text.CurveRendering      // ingrandite fino al doppio: curve vere, senza spigoli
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
            NumberAnimation { target: pa; property: "giro"; from: 0; to: 1; duration: 520; easing.type: Easing.InOutCubic }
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
                    Behavior on y { NumberAnimation { duration: Theme.lungo; easing.type: Easing.OutBack; easing.overshoot: 1.1 } }
                    Repeater {
                        model: 10
                        Text {
                            required property int index
                            width: tm.advanceWidth; height: roll.cellH
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            text: index
                            renderType: roll.size > 110 ? Text.CurveRendering : Text.QtRendering      // molto grandi: curve vere, senza spigoli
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
        Behavior on scale { NumberAnimation { duration: Theme.breve } }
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
