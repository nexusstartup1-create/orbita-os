import QtQuick
import QtQuick.Shapes
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Scrivania di Orbita: cartelle e file della cartella Scrivania (xdg DESKTOP), come su Mac.
//  · le icone stanno su una griglia; la posizione di ognuna resta salvata in ~/.config/orbita/scrivania.json
//  · un'icona presa si solleva (ombra più larga, un poco più grande, si piega con la velocità); si vede appena
//    il posto dove cadrà, chi lo occupa si scosta, le cartelle si aprono un poco. Esc la riporta dov'era.
//  · trascinando dallo sfondo si scelgono più icone, che poi si muovono insieme
//  · doppio clic apre, tasto destro apre il menu (nuova cartella, rinomina, cestino…)
//  · i file trascinati da File (Thunar) sulla scrivania vengono spostati qui
PanelWindow {
    id: desk
    property var shell: null

    anchors { top: true; bottom: true; left: true; right: true }
    margins.top: 40                                   // sotto l'isola
    margins.bottom: Theme.barHeight + Theme.screenMargin * 2
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "orbita-desktop"
    WlrLayershell.layer: WlrLayer.Bottom
    WlrLayershell.keyboardFocus: renaming !== "" ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    // ── griglia ──
    readonly property int cellW: 104
    readonly property int cellH: 112
    readonly property int pad: 20
    readonly property int cols: Math.max(1, Math.floor((width - pad * 2) / cellW))
    readonly property int rows: Math.max(1, Math.floor((height - pad * 2) / cellH))
    readonly property real offX: pad + ((width - pad * 2) - cols * cellW) / 2
    readonly property real offY: pad
    function cellX(c) { return offX + c * cellW; }
    function cellY(r) { return offY + r * cellH; }
    // le caselle sotto la griglia dei widget restano libere (shell.widgetRect: dove sta, in coordinate dello schermo)
    function blocked(c, r) {
        const R = desk.shell ? desk.shell.widgetRect : Qt.rect(40, 40, 564, 420);
        const x = cellX(c), y = cellY(r) + desk.margins.top;
        return x + cellW > R.x - 12 && x < R.x + R.width + 12 && y < R.y + R.height + 12;
    }
    Connections {
        target: desk.shell
        function onWidgetRectChanged() { desk.arrange(); }
    }

    // ── cartella Scrivania ──
    property string dir: ""            // si riempie appena xdg-user-dir risponde
    Process {
        running: true
        command: ["sh", "-c", "d=$(xdg-user-dir DESKTOP 2>/dev/null); [ -n \"$d\" ] && [ \"$d\" != \"$HOME\" ] || d=\"$HOME/Scrivania\"; mkdir -p \"$d\" \"$HOME/.config/orbita\"; echo \"$d\""]
        stdout: StdioCollector { onStreamFinished: { const d = this.text.trim(); if (d !== "") desk.dir = d; } }
    }
    FolderListModel {
        id: files
        folder: desk.dir === "" ? "" : "file://" + desk.dir
        showDirsFirst: true
        showHidden: false
        showDotAndDotDot: false
        sortField: FolderListModel.Name
        onCountChanged: desk.arrange()
        onStatusChanged: if (status === FolderListModel.Ready) desk.arrange()
    }

    // ── posizioni salvate ──
    property var layout: ({})          // nome → [colonna, riga] scelti dall'utente
    property var slots: ({})           // nome → [colonna, riga] effettivi (salvati + assegnati)
    FileView {
        id: store
        path: Quickshell.env("HOME") + "/.config/orbita/scrivania.json"
        blockLoading: true
        onLoaded: { try { desk.layout = JSON.parse(text()) || {}; } catch (e) { desk.layout = {}; } desk.arrange(); }
    }
    function save() { store.setText(JSON.stringify(layout)); }
    function key(c, r) { return c + "," + r; }

    // assegna una casella a ogni elemento: prima quelle salvate, poi le libere dall'alto a destra
    function arrange() {
        const taken = {}, out = {}, names = [], dirs = {};
        for (let i = 0; i < files.count; i++) { const n = files.get(i, "fileName"); names.push(n); if (files.get(i, "fileIsDir")) dirs[n] = true; }
        cartelle = dirs;
        for (const n of names) {
            const p = layout[n];
            if (p && p[0] < cols && p[1] < rows && !taken[key(p[0], p[1])] && !blocked(p[0], p[1])) {
                out[n] = p; taken[key(p[0], p[1])] = true;
            }
        }
        for (const n of names) {
            if (out[n]) continue;
            let done = false;
            for (let c = cols - 1; c >= 0 && !done; c--)
                for (let r = 0; r < rows && !done; r++)
                    if (!taken[key(c, r)] && !blocked(c, r)) { out[n] = [c, r]; taken[key(c, r)] = true; done = true; }
            if (!done) out[n] = [0, 0];
        }
        slots = out;
        if (pendingRename !== "" && out[pendingRename]) { renaming = pendingRename; pendingRename = ""; }
    }
    onColsChanged: arrange()
    onRowsChanged: arrange()

    // casella libera più vicina a un punto; via: nomi da non contare, prese: caselle già promesse
    function nearestFree(px, py, via, prese) {
        const occupied = Object.assign({}, prese || {});
        for (const n in slots) if (via.indexOf(n) < 0) occupied[key(slots[n][0], slots[n][1])] = true;
        let best = null, bestD = 1e12;
        for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
            if (occupied[key(c, r)] || blocked(c, r)) continue;
            const dx = cellX(c) + cellW / 2 - px, dy = cellY(r) + cellH / 2 - py, d = dx * dx + dy * dy;
            if (d < bestD) { bestD = d; best = [c, r]; }
        }
        return best || [0, 0];
    }

    // ── stato dell'interazione ──
    property var scelti: []            // nomi selezionati
    property string renaming: ""
    property string pendingRename: ""
    property var cartelle: ({})        // nome → true per le cartelle
    property var viste: ({})           // nomi già comparsi: quando la cartella cambia le icone si rifanno tutte, ma solo le nuove sfumano
    property string dragName: ""       // l'icona presa ("\u0000drop" = file che arrivano da una finestra)
    property var insieme: []           // tutte quelle che si muovono, quella presa per prima
    property var partenza: ({})        // nome → [x, y] del centro quando sono state prese
    property real dragCX: 0            // centro dell'icona trascinata
    property real dragCY: 0
    property real scartoX: 0           // i pochi pixel fra la presa e la mano: si riassorbono subito
    property real scartoY: 0
    readonly property bool dragging: dragName !== ""
    readonly property bool sulCestino: shell !== null && shell.trashHover
    function scelto(n) { return scelti.indexOf(n) >= 0; }

    // «Meno movimento» (Impostazioni › Accessibilità) lascia un segno in ~/.config/orbita
    FolderListModel { id: segnoFermo; folder: "file://" + Quickshell.env("HOME") + "/.config/orbita"; nameFilters: ["meno-movimento"]; showDirs: false }
    readonly property bool fermo: segnoFermo.count > 0

    // Hyprland non manda i movimenti del mouse alla scrivania (livello "Bottom") mentre un tasto è
    // premuto: arriva solo l'ultimo, insieme al rilascio. Finché qualcosa è premuto chiediamo quindi
    // la posizione a Hyprland, sulla sua porta: senza lanciare un programma per volta sta al passo dello schermo.
    property var pressTile: null
    property bool lazo: false          // si sta tirando il riquadro di selezione dallo sfondo
    Process {
        running: desk.pressTile !== null || desk.lazo
        command: ["python3", "-Ic", `
import os, socket, subprocess, time
p = "%s/hypr/%s/.socket.sock" % (os.environ.get("XDG_RUNTIME_DIR", ""), os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", ""))
def dove():
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(0.2); s.connect(p); s.sendall(b"/cursorpos"); return s.recv(64).decode()
    except OSError:
        return subprocess.run(["hyprctl", "cursorpos"], capture_output=True, text=True).stdout
prima = ""
while True:
    ora = dove().strip()
    if ora != prima: print(ora, flush=True); prima = ora
    time.sleep(0.007)
`]
        stdout: SplitParser {
            onRead: l => {
                const p = l.split(",");
                if (p.length < 2) return;
                const x = Number(p[0]) - (desk.screen ? desk.screen.x : 0), y = Number(p[1]) - (desk.screen ? desk.screen.y : 0) - desk.margins.top;
                if (desk.pressTile !== null) desk.pressTile.dragTo(x, y);
                else if (desk.lazo) riquadro.fino(x, y);
            }
        }
    }
    // Esc mentre si trascina. La scrivania non ha la tastiera, e chiederla adesso farebbe lasciare il mouse a Hyprland:
    // il tasto si prende in prestito finché dura il movimento e si ridà alla fine, anche se la shell si ferma (stdin chiuso).
    Process {
        running: desk.dragging && desk.pressTile !== null
        stdinEnabled: true
        command: ["sh", "-c", "trap 'hyprctl keyword unbind ,Escape >/dev/null 2>&1' EXIT; trap exit TERM INT HUP; hyprctl keyword bind ',Escape,exec,qs -c orbita ipc call scrivania annulla' >/dev/null 2>&1; read -r _"]
    }
    IpcHandler {
        target: "scrivania"
        function annulla(): void { desk.annulla(); }
        function stato(): string {
            return JSON.stringify({ caselle: desk.slots, scelti: desk.scelti, presa: desk.dragName, insieme: desk.insieme, posti: desk.posti, sopra: desk.cartellaSotto, scostata: desk.scostata, fermo: desk.fermo,
                griglia: [desk.offX, desk.offY + desk.margins.top, desk.cellW, desk.cellH, desk.cols, desk.rows] });
        }
    }

    // ── dove cadrà ──
    // la cartella su cui si sta: ci si entra
    readonly property string cartellaSotto: {
        if (!dragging || sulCestino) return "";
        for (const n in cartelle) {
            const s = slots[n];
            if (!s || insieme.indexOf(n) >= 0 || n === scostata) continue;
            if (Math.abs(cellX(s[0]) + cellW / 2 - dragCX) < 34 && Math.abs(cellY(s[1]) + cellH / 2 - dragCY) < 38) return n;
        }
        return "";
    }
    // chi occupa la casella sotto la mano si scosta, ma solo se ci si ferma un attimo: passando non si muove niente
    readonly property string sotto: {
        if (!dragging || sulCestino || insieme.length !== 1 || cartellaSotto !== "") return "";
        const c = Math.floor((dragCX - offX) / cellW), r = Math.floor((dragCY - offY) / cellH);
        for (const n in slots) if (n !== dragName && slots[n][0] === c && slots[n][1] === r) return n;
        return "";
    }
    property string scostata: ""
    property var scostataIn: [0, 0]
    onSottoChanged: { attesa.stop(); if (sotto !== scostata) scostata = ""; if (sotto !== "" && scostata === "") attesa.start(); }
    Timer {
        id: attesa
        interval: 160
        onTriggered: {
            const s = desk.slots[desk.sotto]; if (!s) return;
            const prese = {}; prese[desk.key(s[0], s[1])] = true;
            desk.scostataIn = desk.nearestFree(desk.cellX(s[0]) + desk.cellW / 2, desk.cellY(s[1]) + desk.cellH / 2, [desk.dragName, desk.sotto], prese);
            desk.scostata = desk.sotto;
        }
    }
    // le caselle d'arrivo, una per ogni icona che si muove (nello stesso ordine)
    property var posti: []
    readonly property var postiOra: {
        if (!dragging || sulCestino || cartellaSotto !== "") return [];
        if (scostata !== "" && slots[scostata]) return [slots[scostata]];
        const out = [], prese = {}, capo = partenza[dragName];
        for (const n of (insieme.length ? insieme : [dragName])) {
            const p = partenza[n] && capo ? partenza[n] : [0, 0], q = partenza[n] && capo ? capo : [0, 0];
            const t = nearestFree(dragCX + p[0] - q[0], dragCY + p[1] - q[1], insieme, prese);
            prese[key(t[0], t[1])] = true; out.push(t);
        }
        return out;
    }
    onPostiOraChanged: if (JSON.stringify(postiOra) !== JSON.stringify(posti)) posti = postiOra;     // cambia solo quando cambia casella

    // ── inclinazione: pende dalla parte opposta al movimento, come un foglio tenuto con due dita ──
    property real piega: 0
    property real velocita: 0
    property real primaX: 0
    FrameAnimation {
        running: !desk.fermo && ((desk.dragging && desk.insieme.length > 0) || desk.piega !== 0)
        onRunningChanged: { desk.primaX = desk.dragCX; desk.velocita = 0; }
        onTriggered: {
            const dt = Math.min(0.05, Math.max(0.001, frameTime));
            const v = desk.dragging ? (desk.dragCX - desk.primaX) / dt : 0; desk.primaX = desk.dragCX;
            desk.velocita += (v - desk.velocita) * (1 - Math.exp(-dt / 0.06));
            const verso = desk.dragging ? Math.max(-7, Math.min(7, desk.velocita * 0.006)) : 0;
            const p = desk.piega + (verso - desk.piega) * (1 - Math.exp(-dt / 0.07));
            desk.piega = !desk.dragging && Math.abs(p) < 0.05 ? 0 : p;
        }
    }
    NumberAnimation { id: scartoVia; target: desk; properties: "scartoX,scartoY"; to: 0; duration: Theme.rapido; easing.type: Easing.OutCubic }

    // ── presa, rilascio, ritorno ──
    function prendi(tile, px, py) {
        const nomi = [tile.fileName].concat(scelti.filter(n => n !== tile.fileName && slots[n])), da = {};
        for (const n of nomi) da[n] = [cellX(slots[n][0]) + cellW / 2, cellY(slots[n][1]) + cellH / 2];
        partenza = da; insieme = nomi;
        dragCX = px - tile.grabX + cellW / 2; dragCY = py - tile.grabY + cellH / 2;
        scartoX = fermo ? 0 : tile.x + cellW / 2 - dragCX; scartoY = fermo ? 0 : tile.y + cellH / 2 - dragCY;
        dragName = tile.fileName;
        if (!fermo) scartoVia.restart();
    }
    function molla() {                 // finito, comunque sia andata: le icone tornano alla loro casella con la molla
        attesa.stop();
        dragName = ""; insieme = []; scostata = "";
        if (shell) shell.trashHover = false;
    }
    function annulla() { if (!dragging || insieme.length === 0) return; pressTile = null; molla(); }
    // escono di scena rimpicciolendo verso un punto; se dopo un attimo ci sono ancora (nome già preso, cestino pieno) ritornano
    property var inUscita: ({})        // nome → [x, y] del centro
    function esci(nomi, x, y) { const u = Object.assign({}, inUscita); for (const n of nomi) u[n] = [x, y]; inUscita = u; ritorna.restart(); }
    Timer { id: ritorna; interval: 1500; onTriggered: desk.inUscita = ({}) }
    function lascia() {
        const nomi = insieme, dentro = cartellaSotto, dove = posti;
        if (sulCestino) {              // sul cestino: si buttano (si recuperano dal cestino)
            esci(nomi, dragCX, dragCY); molla(); scelti = [];
            shell.throwAway(nomi.map(path));
            return;
        }
        if (dentro !== "") {
            const s = slots[dentro];
            trama.onda(cellX(s[0]) + cellW / 2, cellY(s[1]) + 38, true);
            esci(nomi, cellX(s[0]) + cellW / 2, cellY(s[1]) + cellH / 2); molla(); scelti = [];
            Quickshell.execDetached(["mv", "-n", "--"].concat(nomi.map(path), [path(dentro) + "/"]));
            return;
        }
        const s = Object.assign({}, slots), l = Object.assign({}, layout);
        if (scostata !== "") { s[scostata] = scostataIn; l[scostata] = scostataIn; }
        for (let i = 0; i < nomi.length && i < dove.length; i++) { s[nomi[i]] = dove[i]; l[nomi[i]] = dove[i]; }
        // anche le altre si ricordano dove sono: il posto lasciato libero non deve attirarne nessuna
        for (const n in s) if (!l[n]) l[n] = s[n];
        slots = s; layout = l;
        if (dove.length) trama.onda(cellX(dove[0][0]) + cellW / 2, cellY(dove[0][1]) + 38, false);
        molla();
        save();
    }

    function path(n) { return desk.dir + "/" + n; }
    function open(n) { Quickshell.execDetached(["xdg-open", path(n)]); }
    function trash(n) { Quickshell.execDetached(["gio", "trash", "--", path(n)]); scelti = scelti.filter(x => x !== n); }
    function uniqueName(base, ext) {
        const names = {};
        for (let i = 0; i < files.count; i++) names[files.get(i, "fileName")] = true;
        let n = base + ext, k = 2;
        while (names[n]) { n = base + " " + k + ext; k++; }
        return n;
    }
    function newFolder(c, r) {
        const n = uniqueName(Tr.t("Nuova cartella"), "");
        if (c >= 0) { const l = layout; l[n] = [c, r]; layout = l; save(); }
        pendingRename = n;
        Quickshell.execDetached(["mkdir", "-p", "--", path(n)]);
    }
    function newDoc(c, r) {
        const n = uniqueName(Tr.t("Nuovo documento"), ".txt");
        if (c >= 0) { const l = layout; l[n] = [c, r]; layout = l; save(); }
        pendingRename = n;
        Quickshell.execDetached(["touch", "--", path(n)]);
    }
    function rename(from, to) {
        renaming = "";
        to = to.trim().replace(/\//g, "-");
        if (to === "" || to === from) return;
        const l = layout;
        if (l[from]) { l[to] = l[from]; delete l[from]; } else if (slots[from]) { l[to] = slots[from]; }
        layout = l; save();
        scelti = [to];
        Quickshell.execDetached(["mv", "-n", "--", path(from), path(to)]);
    }
    function iconFor(isDir, name) {
        if (isDir) {
            const special = { "Scaricati": "folder-download", "Documenti": "folder-documents", "Immagini": "folder-pictures",
                              "Musica": "folder-music", "Video": "folder-videos", "progetti": "folder-development" };
            return special[name] || "folder";
        }
        const ext = name.indexOf(".") > 0 ? name.split(".").pop().toLowerCase() : "";
        const map = { pdf: "application-pdf", png: "image-x-generic", jpg: "image-x-generic", jpeg: "image-x-generic",
                      gif: "image-x-generic", webp: "image-x-generic", svg: "image-svg+xml", txt: "text-x-generic",
                      md: "text-markdown", mp3: "audio-x-generic", wav: "audio-x-generic", flac: "audio-x-generic",
                      mp4: "video-x-generic", mkv: "video-x-generic", mov: "video-x-generic", zip: "application-zip",
                      gz: "application-x-compressed-tar", tar: "application-x-tar", sh: "text-x-script",
                      py: "text-x-python", js: "text-x-javascript", html: "text-html", json: "application-json",
                      doc: "x-office-document", docx: "x-office-document", odt: "x-office-document",
                      xls: "x-office-spreadsheet", xlsx: "x-office-spreadsheet", ods: "x-office-spreadsheet",
                      ppt: "x-office-presentation", pptx: "x-office-presentation", odp: "x-office-presentation",
                      iso: "application-x-cd-image", deb: "application-x-deb", desktop: "application-x-executable" };
        return map[ext] || "text-x-generic";
    }

    // ── sfondo cliccabile: deseleziona, riquadro di selezione, menu col tasto destro ──
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPressed: m => {
            menu.close();
            if (desk.renaming !== "") desk.renaming = "";
            desk.scelti = [];
            if (m.button === Qt.LeftButton) { riquadro.x0 = riquadro.x1 = m.x; riquadro.y0 = riquadro.y1 = m.y; desk.lazo = true; }
            if (m.button === Qt.RightButton) {
                const c = Math.floor((m.x - desk.offX) / desk.cellW), r = Math.floor((m.y - desk.offY) / desk.cellH);
                menu.show(m.x, m.y, "", Math.max(0, Math.min(desk.cols - 1, c)), Math.max(0, Math.min(desk.rows - 1, r)));
            }
        }
        onPositionChanged: m => { if (desk.lazo) riquadro.fino(m.x, m.y); }
        onReleased: desk.lazo = false
        onCanceled: desk.lazo = false
    }
    Rectangle {
        id: riquadro
        property real x0: 0
        property real y0: 0
        property real x1: 0
        property real y1: 0
        function fino(px, py) {
            x1 = px; y1 = py;
            const presi = [];
            for (const n in desk.slots) {          // conta l'icona, non tutta la casella
                const ix = desk.cellX(desk.slots[n][0]) + 24, iy = desk.cellY(desk.slots[n][1]) + 10;
                if (ix < x + width && ix + 56 > x && iy < y + height && iy + 74 > y) presi.push(n);
            }
            if (presi.join("/") !== desk.scelti.join("/")) desk.scelti = presi;
        }
        visible: desk.lazo && width + height > 6
        x: Math.min(x0, x1); y: Math.min(y0, y1)
        width: Math.abs(x1 - x0); height: Math.abs(y1 - y0)
        radius: Theme.rXs
        color: Theme.alpha(Theme.accent, 0.10)
        border.width: 1; border.color: Theme.alpha(Theme.accent, 0.55)
    }

    // ── la trama: puntini che affiorano attorno alla mano e si aprono al suo passaggio; quando l'icona si posa parte un'onda ──
    // Si ridisegna solo un riquadro attorno alla mano, e solo se qualcosa si è mosso
    Canvas {
        id: trama
        readonly property int lato: 680
        readonly property int raggio: 250
        readonly property int passoX: desk.cellW / 4         // quattro puntini per casella: la trama segue la griglia
        readonly property int passoY: desk.cellH / 4
        property real mx: 0                // dove sta la trama: insegue la mano con un filo di ritardo
        property real my: 0
        property real viva: 0              // 0 = non si vede, 1 = piena
        property real verso: 1             // 1 = i puntini si scostano, -1 = vanno verso la cartella
        property real tempo: -1            // secondi dall'inizio dell'onda, -1 = ferma
        property real ox: 0                // da dove parte l'onda
        property real oy: 0
        property bool dentro: false        // entrando in una cartella l'onda si chiude invece di aprirsi
        readonly property real durata: 0.75
        readonly property bool attiva: !desk.fermo && (desk.dragging || viva > 0 || tempo >= 0)
        width: lato; height: lato
        x: Math.round(mx - lato / 2); y: Math.round(my - lato / 2)
        visible: attiva
        function onda(px, py, chiude) { if (desk.fermo) return; ox = px; oy = py; dentro = chiude; tempo = 0; }
        FrameAnimation {
            running: trama.attiva
            onTriggered: {
                const t = trama, dt = Math.min(0.05, Math.max(0.001, frameTime)), c = desk.cartellaSotto !== "" ? desk.slots[desk.cartellaSotto] : null;
                const px = c ? desk.cellX(c[0]) + desk.cellW / 2 : desk.dragCX, py = c ? desk.cellY(c[1]) + 38 : desk.dragCY - 14;
                if (desk.dragging && t.viva === 0) { t.mx = px; t.my = py; }
                const k = 1 - Math.exp(-dt / 0.075), prima = [t.mx, t.my, t.viva, t.verso];
                if (desk.dragging) { t.mx += (px - t.mx) * k; t.my += (py - t.my) * k; }
                const v = !desk.dragging ? 0 : desk.sulCestino ? 0.25 : 1;
                t.viva += (v - t.viva) * (1 - Math.exp(-dt / 0.11)); if (v === 0 && t.viva < 0.01) t.viva = 0;
                t.verso += ((c ? -1 : 1) - t.verso) * k;
                if (t.tempo >= 0) { t.tempo += dt; if (t.tempo > t.durata) t.tempo = -1; }
                if (t.tempo >= 0 || Math.abs(t.mx - prima[0]) + Math.abs(t.my - prima[1]) > 0.1 || Math.abs(t.viva - prima[2]) + Math.abs(t.verso - prima[3]) > 0.002) t.requestPaint();
            }
        }
        onPaint: {
            const c = getContext("2d"); c.reset();
            const X = x, Y = y, R = raggio, u = tempo >= 0 ? tempo / durata : -1, spinta = u < 0 ? 0 : Math.pow(1 - u, 1.4) * Math.min(1, u * 9);
            const fronte = u < 0 ? 0 : 30 + 270 * (dentro ? Math.pow(1 - u, 2) : 1 - Math.pow(1 - u, 2));
            const bordo = Theme.dark ? "#0B1E4A" : "#1F63D6", punti = [];      // bianchi con un filo di blu attorno: si leggono su ogni sfondo
            const x0 = desk.offX + passoX / 2, y0 = desk.offY + passoY / 2;
            for (let i = Math.ceil((X - x0) / passoX); x0 + i * passoX < X + lato; i++) for (let j = Math.ceil((Y - y0) / passoY); y0 + j * passoY < Y + lato; j++) {
                let px = x0 + i * passoX, py = y0 + j * passoY, a = 0, g = 1.3;
                const dx = px - mx, dy = py - my, d = Math.sqrt(dx * dx + dy * dy) || 1;
                if (d < R && viva > 0) {
                    const f = 1 - d / R, l = f * f * (3 - 2 * f) * viva, s = 15 * verso * viva * Math.exp(-(d - 62) * (d - 62) / 3600);
                    a = 0.95 * l; g += 1.7 * l; px += dx / d * s; py += dy / d * s;
                }
                if (spinta > 0) {
                    const wx = x0 + i * passoX - ox, wy = y0 + j * passoY - oy, w = Math.sqrt(wx * wx + wy * wy) || 1, h = spinta * Math.exp(-(w - fronte) * (w - fronte) / 1700);
                    a += h; g += 2.4 * h; px += wx / w * 8 * h * (dentro ? -1 : 1); py += wy / w * 8 * h * (dentro ? -1 : 1);
                }
                if (a < 0.015) continue;
                punti.push([px - X, py - Y, g, Math.min(1, a)]);
            }
            c.fillStyle = bordo; for (const p of punti) { c.globalAlpha = p[3] * 0.5; c.beginPath(); c.arc(p[0], p[1], p[2] + 0.9, 0, 6.2832); c.fill(); }
            c.fillStyle = "#FFFFFF"; for (const p of punti) { c.globalAlpha = p[3]; c.beginPath(); c.arc(p[0], p[1], p[2], 0, 6.2832); c.fill(); }
        }
    }

    // ── il posto d'arrivo: un'impronta per icona, che scivola da una casella all'altra e quando l'icona si posa si allarga e svanisce ──
    property var impronte: []          // le ultime caselle d'arrivo: restano mentre l'impronta svanisce
    onPostiChanged: if (posti.length) impronte = posti
    Repeater {
        model: desk.impronte.length
        Rectangle {
            id: orma
            required property int index
            readonly property var p: desk.impronte[index] || [0, 0]
            readonly property bool qui: index < desk.posti.length
            x: desk.cellX(p[0]) + 12; y: desk.cellY(p[1]) + 4
            width: desk.cellW - 24; height: 68
            radius: Theme.rL
            color: Qt.rgba(1, 1, 1, Theme.dark ? 0.12 : 0.30)
            border.width: 2; border.color: Qt.rgba(1, 1, 1, Theme.dark ? 0.55 : 0.90)
            Rectangle { anchors.fill: parent; anchors.margins: -1; radius: parent.radius + 1; color: Theme.alpha(Theme.accent, 0.08); border.width: 1; border.color: Theme.alpha(Theme.accent, 0.45) }
            property bool nata: false
            Component.onCompleted: nata = true
            opacity: nata && qui ? 1 : 0; visible: opacity > 0
            scale: desk.fermo || (nata && qui) ? 1 : desk.dragging ? 0.86 : 1.14
            Behavior on opacity { enabled: !desk.fermo; NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
            Behavior on scale { enabled: !desk.fermo; NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
            // se non si vedeva compare già al suo posto; altrimenti ci scivola
            Behavior on x { enabled: !desk.fermo && orma.opacity > 0.05; SpringAnimation { spring: 5; damping: 0.5; epsilon: 0.2 } }
            Behavior on y { enabled: !desk.fermo && orma.opacity > 0.05; SpringAnimation { spring: 5; damping: 0.5; epsilon: 0.2 } }
        }
    }

    // ── icone ──
    Repeater {
        model: files
        Item {
            id: tile
            required property string fileName
            required property bool fileIsDir
            readonly property var slot: desk.scostata === fileName ? desk.scostataIn : desk.slots[fileName] || [0, 0]
            readonly property var esce: desk.inUscita[fileName] || null
            readonly property bool isDrag: desk.insieme.indexOf(fileName) >= 0
            readonly property bool isSel: desk.scelto(fileName)
            readonly property bool accoglie: desk.cartellaSotto === fileName
            readonly property bool verso: isDrag && (desk.sulCestino || desk.cartellaSotto !== "")   // sta per entrare da qualche parte
            property real grabX: 0
            property real grabY: 0
            property bool moved: false
            property real premutaX: 0
            property real premutaY: 0
            // px, py: posizione del puntatore nella finestra della scrivania
            function dragTo(px, py) {
                if (desk.pressTile !== tile) return;               // annullata con Esc: il tasto è ancora giù ma non si muove più
                if (!tile.moved) {
                    if (Math.abs(px - premutaX) + Math.abs(py - premutaY) < 6) return;
                    tile.moved = true;
                    desk.prendi(tile, px, py);
                }
                desk.dragCX = px - tile.grabX + desk.cellW / 2;
                desk.dragCY = py - tile.grabY + desk.cellH / 2;
                // sopra il cestino del dock? (coordinate dello schermo: la scrivania parte sotto l'isola)
                if (desk.shell) desk.shell.trashHover = desk.shell.trashHit(px, py + desk.margins.top);
            }
            Component.onDestruction: if (desk && desk.pressTile === tile) { desk.pressTile = null; desk.molla(); }

            // quanto dista dalle altre che si muovono con lei: insieme restano nella stessa disposizione
            readonly property var mio: desk.partenza[fileName] || [0, 0]
            readonly property var capo: desk.partenza[desk.dragName] || mio
            readonly property real versoX: isDrag ? desk.dragCX + desk.scartoX + mio[0] - capo[0] - width / 2 : esce ? esce[0] - width / 2 : desk.cellX(slot[0])
            readonly property real versoY: isDrag ? desk.dragCY + desk.scartoY + mio[1] - capo[1] - height / 2 : esce ? esce[1] - height / 2 : desk.cellY(slot[1])
            property bool pronta: false        // la prima casella si prende senza volare dall'angolo
            readonly property bool sistemata: desk.slots[fileName] !== undefined
            onSistemataChanged: if (sistemata) Qt.callLater(() => { if (tile) tile.pronta = true; })

            width: desk.cellW
            height: desk.cellH
            // sopra le altre finché non si è posata
            z: isDrag ? (desk.dragName === fileName ? 11 : 10) : Math.abs(x - versoX) + Math.abs(y - versoY) > 1 ? 5 : 1
            x: versoX
            y: versoY
            // in mano segue il cursore senza ritardo; lasciata (o scostata) arriva con una molla che si assesta appena
            Behavior on x { enabled: tile.pronta && !tile.isDrag && !desk.fermo; SpringAnimation { spring: 4; damping: 0.38; epsilon: 0.2 } }
            Behavior on y { enabled: tile.pronta && !tile.isDrag && !desk.fermo; SpringAnimation { spring: 4; damping: 0.38; epsilon: 0.2 } }
            // sollevata: 0 = posata, 1 = in mano
            property real alta: isDrag ? 1 : 0
            Behavior on alta { enabled: !desk.fermo; SpringAnimation { spring: 5; damping: 0.42; epsilon: 0.004 } }
            // sopra una cartella resta sospesa più in alto e senza nome, così la si vede aprirsi
            property real entra: isDrag && desk.cartellaSotto !== "" ? 1 : 0
            Behavior on entra { enabled: !desk.fermo; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
            transform: Translate { y: -24 * tile.entra }
            scale: esce ? 0.2 : verso ? 0.78 : isDrag ? 1.08 : ma.pressed ? 0.96 : 1
            Behavior on scale { enabled: !desk.fermo; SpringAnimation { spring: 5; damping: 0.42; epsilon: 0.004 } }
            rotation: desk.fermo ? 0 : desk.piega * Math.max(0, Math.min(1, alta))

            // comparsa morbida per i nuovi elementi
            property bool nata: desk.viste[fileName] === true
            opacity: esce || !nata ? 0 : verso ? 0.88 : 1
            Component.onCompleted: { nata = true; desk.viste[fileName] = true; if (sistemata) Qt.callLater(() => { if (tile) tile.pronta = true; }); }
            Behavior on opacity { NumberAnimation { duration: desk.fermo ? 0 : 200 } }

            // sfondo di selezione / passaggio
            Rectangle {
                anchors.fill: parent
                anchors.margins: 4
                radius: Theme.rL
                opacity: 1 - Math.max(0, Math.min(1, tile.alta))       // in mano resta solo l'oggetto
                color: tile.isSel ? Theme.alpha(Theme.accent, 0.14) : ma.containsMouse && !desk.dragging && !desk.lazo ? Qt.rgba(1, 1, 1, 0.35) : Qt.rgba(1, 1, 1, 0)
                border.width: tile.isSel ? 1 : 0
                border.color: Theme.alpha(Theme.accent, 0.45)
                Behavior on color { ColorAnimation { duration: Theme.breve } }
            }

            // ombra a terra: una sfumatura già pronta, niente sfocature. Sollevando l'icona si allontana, si allarga e si schiarisce
            Shape {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 50 + 30 * tile.alta
                width: 64; height: 20
                scale: 1 + 0.75 * tile.alta
                opacity: (1 - 0.2 * tile.alta) * (1 - tile.entra)
                ShapePath {
                    strokeWidth: -1
                    fillGradient: RadialGradient {
                        centerX: 32; centerY: 32; centerRadius: 32; focalX: 32; focalY: 32
                        GradientStop { position: 0; color: Qt.rgba(0, 0.05, 0.18, 0.42) }
                        GradientStop { position: 0.55; color: Qt.rgba(0, 0.05, 0.18, 0.20) }
                        GradientStop { position: 1; color: Qt.rgba(0, 0.05, 0.18, 0) }
                    }
                    PathAngleArc { centerX: 32; centerY: 32; radiusX: 32; radiusY: 32; startAngle: 0; sweepAngle: 360 }
                }
                transform: Scale { yScale: 20 / 64 }
            }

            Image {
                id: ico
                anchors.horizontalCenter: parent.horizontalCenter
                y: 10 - 4 * tile.alta
                width: 56; height: 56
                sourceSize.width: 112; sourceSize.height: 112
                smooth: true; mipmap: true
                source: Quickshell.iconPath(desk.iconFor(tile.fileIsDir, tile.fileName), "text-x-generic")
            }

            // la cartella che accoglie si apre un poco: il foglio sale e il davanti si abbassa
            Loader {
                property real aperta: tile.accoglie ? 1 : 0
                Behavior on aperta { enabled: !desk.fermo; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
                active: aperta > 0
                anchors.fill: ico
                sourceComponent: Item {
                    id: apre
                    readonly property real q: parent.aperta
                    readonly property real alto: 56 * 21 / 64      // nel disegno il davanti va da 21 a 58 su 64
                    Rectangle { x: 7; y: 14 - 7 * apre.q; width: 42; height: 34; radius: 3; color: "#F3F6FB"; border.width: 1; border.color: Qt.rgba(0.05, 0.12, 0.3, 0.14) }
                    Item {
                        y: apre.alto; width: 56; height: 56 * 58 / 64 - y
                        clip: true
                        transform: Scale { origin.x: 28; origin.y: 56 * 37 / 64; xScale: 1 + 0.07 * apre.q; yScale: 1 - 0.24 * apre.q }
                        Image { y: -apre.alto; width: 56; height: 56; sourceSize: ico.sourceSize; source: ico.source; smooth: true; mipmap: true }
                    }
                }
            }

            // nome: pillola chiara leggibile sia sul cielo sia sul pianeta
            Rectangle {
                visible: desk.renaming !== tile.fileName
                opacity: 1 - tile.entra
                anchors.horizontalCenter: parent.horizontalCenter
                y: 70
                width: Math.min(parent.width - 8, label.implicitWidth + 14)
                height: label.implicitHeight + 4
                radius: Theme.rS
                color: tile.isSel ? Theme.accent : Theme.alpha(Theme.space950, 0.76)
                Text {
                    id: label
                    anchors.centerIn: parent
                    width: Math.min(desk.cellW - 22, implicitWidth)
                    text: tile.fileName
                    color: tile.isSel ? "white" : Theme.ink
                    font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideMiddle
                }
            }
            // rinomina sul posto
            Rectangle {
                visible: desk.renaming === tile.fileName
                anchors.horizontalCenter: parent.horizontalCenter
                y: 68
                width: parent.width - 4; height: 26; radius: Theme.rS
                color: "white"
                border.width: 2; border.color: Theme.accent
                TextInput {
                    id: edit
                    anchors.fill: parent; anchors.margins: 4
                    text: tile.fileName
                    color: Theme.ink
                    font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold
                    horizontalAlignment: TextInput.AlignHCenter
                    clip: true
                    selectByMouse: true
                    onVisibleChanged: if (visible) {
                        forceActiveFocus();
                        const dot = tile.fileIsDir ? -1 : text.lastIndexOf(".");
                        select(0, dot > 0 ? dot : text.length);
                    }
                    onAccepted: desk.rename(tile.fileName, text)
                    Keys.onEscapePressed: desk.renaming = ""
                }
            }

            MouseArea {
                id: ma
                anchors.fill: parent
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: desk.dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                onPressed: m => {
                    menu.close();
                    if (desk.renaming !== "" && desk.renaming !== tile.fileName) desk.renaming = "";
                    if (!tile.isSel) desk.scelti = [tile.fileName];
                    const g = mapToItem(null, m.x, m.y);
                    tile.premutaX = g.x; tile.premutaY = g.y; tile.grabX = g.x - tile.x; tile.grabY = g.y - tile.y; tile.moved = false;
                    if (m.button === Qt.LeftButton) desk.pressTile = tile;
                    if (m.button === Qt.RightButton) {
                        const p = mapToItem(null, m.x, m.y);
                        menu.show(p.x, p.y, tile.fileName, -1, -1);
                    }
                }
                onPositionChanged: m => {
                    if (!pressed || pressedButtons !== Qt.LeftButton) return;
                    const p = mapToItem(null, m.x, m.y);
                    tile.dragTo(p.x, p.y);
                }
                onCanceled: { desk.pressTile = null; desk.molla(); }
                onReleased: m => {
                    const mia = desk.pressTile === tile;
                    desk.pressTile = null;
                    if (mia && tile.moved && desk.dragging) desk.lascia();
                    else if (m.button === Qt.LeftButton && !tile.moved) desk.scelti = [tile.fileName];
                }
                onDoubleClicked: m => { if (m.button === Qt.LeftButton) desk.open(tile.fileName); }
            }
        }
    }

    // file trascinati da File (Thunar) sulla scrivania: vengono spostati qui, nella casella del rilascio
    DropArea {
        anchors.fill: parent
        keys: ["text/uri-list"]
        onPositionChanged: d => { desk.dragCX = d.x; desk.dragCY = d.y; if (desk.dragName === "") desk.dragName = "\u0000drop"; }
        onExited: if (desk.dragName === "\u0000drop") desk.dragName = ""
        onDropped: d => {
            const dentro = desk.cartellaSotto, prese = {}, qui = dentro !== "" ? desk.slots[dentro] : desk.posti[0];
            if (qui) trama.onda(desk.cellX(qui[0]) + desk.cellW / 2, desk.cellY(qui[1]) + 38, dentro !== "");
            desk.dragName = "";
            const l = Object.assign({}, desk.layout);
            for (const u of d.urls) {
                const src = decodeURIComponent(String(u).replace("file://", ""));
                const n = src.split("/").pop();
                if (src.startsWith(desk.dir + "/")) continue;
                if (dentro === "") { const t = desk.nearestFree(d.x, d.y, [], prese); prese[desk.key(t[0], t[1])] = true; l[n] = t; }
                Quickshell.execDetached(["mv", "-n", "--", src, (dentro === "" ? desk.dir : desk.path(dentro)) + "/"]);
            }
            desk.layout = l; desk.save();
            d.accept(Qt.MoveAction);
        }
    }

    // ── menu col tasto destro (vetro chiaro) ──
    Glass {
        id: menu
        property string item: ""
        property int c: -1
        property int r: -1
        readonly property var entries: item === ""
            ? [ { t: Tr.t("Nuova cartella"), g: Icons.folderPlus, a: "folder" },
                { t: Tr.t("Nuovo documento"), g: Icons.doc, a: "doc" },
                { t: Tr.t("Apri Scrivania in File"), g: Icons.folder, a: "files" },
                { t: Tr.t("Apri il terminale qui"), g: Icons.term, a: "term" },
                { t: Tr.t("Riordina le icone"), g: Icons.sort, a: "sort" },
                { t: Tr.t("Modifica widget"), g: Icons.grid, a: "widgets" } ]
            : [ { t: Tr.t("Apri"), g: Icons.open, a: "open" },
                { t: Tr.t("Rinomina"), g: Icons.pencil, a: "rename" },
                { t: Tr.t("Sposta nel cestino"), g: Icons.trash, a: "trash", danger: true } ]
        function show(x, y, it, c, r) {
            item = it; menu.c = c; menu.r = r;
            menu.x = Math.min(x, desk.width - width - 8);
            menu.y = Math.min(y, desk.height - height - 8);
            visible = true; opacity = 1; scale = 1;
        }
        function close() { visible = false; opacity = 0; scale = 0.96; }
        function act(a) {
            close();
            if (a === "folder") desk.newFolder(c, r);
            else if (a === "doc") desk.newDoc(c, r);
            else if (a === "files") Quickshell.execDetached(["orbita-file", desk.dir]);
            else if (a === "term") Quickshell.execDetached(["sh", "-c", "cd \"$1\" && exec orbita-terminal", "sh", desk.dir]);
            else if (a === "widgets") { if (desk.shell) desk.shell.widgetEdit = true; }
            else if (a === "sort") { desk.layout = ({}); desk.save(); desk.arrange(); }
            else if (a === "open") desk.open(item);
            else if (a === "rename") desk.renaming = item;
            else if (a === "trash") for (const n of desk.scelto(item) ? desk.scelti.slice() : [item]) desk.trash(n);
        }
        visible: false
        opacity: 0
        scale: 0.96
        transformOrigin: Item.TopLeft
        Behavior on opacity { NumberAnimation { duration: Theme.breve } }
        Behavior on scale { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
        z: 100
        width: 232
        height: menuCol.implicitHeight + 12
        radius: Theme.rM
        amount: 1.0

        Column {
            id: menuCol
            x: 6; y: 6
            width: parent.width - 12
            Repeater {
                model: menu.entries
                Rectangle {
                    required property var modelData
                    width: menuCol.width; height: 36; radius: Theme.rS
                    color: rowMa.containsMouse ? (modelData.danger ? Theme.alpha(Theme.danger, 0.12) : Theme.pc) : "transparent"
                    Glyph { x: 10; anchors.verticalCenter: parent.verticalCenter; path: parent.modelData.g; size: 16; stroke: 2; color: parent.modelData.danger ? Theme.danger : Theme.ink }
                    Text {
                        x: 36; anchors.verticalCenter: parent.verticalCenter
                        text: parent.modelData.t
                        color: parent.modelData.danger ? Theme.danger : Theme.ink
                        font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
                    }
                    MouseArea { id: rowMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.act(parent.modelData.a) }
                }
            }
        }
    }
}
