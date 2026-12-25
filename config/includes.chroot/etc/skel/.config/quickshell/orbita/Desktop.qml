import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Scrivania di Orbita: cartelle e file della cartella Scrivania (xdg DESKTOP), come su Mac.
//  · le icone stanno su una griglia; la posizione di ognuna resta salvata in ~/.config/orbita/scrivania.json
//  · trascinandone una compare la griglia: nitida attorno all'icona, sempre più sfumata lontano,
//    e la casella dove cadrà si accende in blu. Al rilascio l'icona "atterra" con una molla.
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
        const taken = {}, out = {}, names = [];
        for (let i = 0; i < files.count; i++) names.push(files.get(i, "fileName"));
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

    // casella libera più vicina a un punto (per il trascinamento)
    function nearestFree(px, py, self) {
        const occupied = {};
        for (const n in slots) if (n !== self) occupied[key(slots[n][0], slots[n][1])] = true;
        let best = null, bestD = 1e12;
        for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
            if (occupied[key(c, r)] || blocked(c, r)) continue;
            const dx = cellX(c) + cellW / 2 - px, dy = cellY(r) + cellH / 2 - py, d = dx * dx + dy * dy;
            if (d < bestD) { bestD = d; best = [c, r]; }
        }
        return best || [0, 0];
    }

    // ── stato dell'interazione ──
    property string selected: ""
    property string renaming: ""
    property string pendingRename: ""
    property string dragName: ""
    property real dragCX: 0            // centro dell'icona trascinata
    property real dragCY: 0
    readonly property bool dragging: dragName !== ""

    // Hyprland non manda i movimenti del mouse alla scrivania (livello "Bottom") mentre un tasto è
    // premuto: arriva solo l'ultimo, insieme al rilascio. Finché un'icona è premuta leggiamo quindi
    // la posizione del puntatore direttamente da Hyprland (circa 60 volte al secondo).
    property var pressTile: null
    Process {
        running: desk.pressTile !== null
        command: ["sh", "-c", "while hyprctl cursorpos; do sleep 0.016; done"]
        stdout: SplitParser {
            onRead: l => {
                const p = l.split(",");
                if (p.length < 2 || desk.pressTile === null) return;
                const sx = desk.screen ? desk.screen.x : 0, sy = desk.screen ? desk.screen.y : 0;
                desk.pressTile.dragTo(Number(p[0]) - sx, Number(p[1]) - sy - desk.margins.top);
            }
        }
    }
    readonly property var target: dragging ? nearestFree(dragCX, dragCY, dragName) : [-1, -1]

    function path(n) { return desk.dir + "/" + n; }
    function open(n) { Quickshell.execDetached(["xdg-open", path(n)]); }
    function trash(n) { Quickshell.execDetached(["gio", "trash", "--", path(n)]); if (selected === n) selected = ""; }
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
        selected = to;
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

    // solo per le prove automatiche: ORBITA_DESKTOP_DEMO="nome,x,y" simula un trascinamento
    Timer {
        running: (Quickshell.env("ORBITA_DESKTOP_DEMO") || "") !== ""
        interval: 1500
        onTriggered: {
            const p = String(Quickshell.env("ORBITA_DESKTOP_DEMO")).split(",");
            desk.dragCX = Number(p[1]); desk.dragCY = Number(p[2]); desk.dragName = p[0];
        }
    }

    // ── sfondo cliccabile: deseleziona, menu col tasto destro ──
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPressed: m => {
            menu.close();
            if (desk.renaming !== "") desk.renaming = "";
            desk.selected = "";
            if (m.button === Qt.RightButton) {
                const c = Math.floor((m.x - desk.offX) / desk.cellW), r = Math.floor((m.y - desk.offY) / desk.cellH);
                menu.show(m.x, m.y, "", Math.max(0, Math.min(desk.cols - 1, c)), Math.max(0, Math.min(desk.rows - 1, r)));
            }
        }
    }

    // ── griglia sfumata: compare solo durante il trascinamento ──
    Item {
        anchors.fill: parent
        opacity: desk.dragging ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

        // alone morbido che segue l'icona: illumina la zona dove sta passando
        Shape {
            x: desk.dragCX - 300; y: desk.dragCY - 300
            width: 600; height: 600
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: 300; centerY: 300; centerRadius: 300
                    focalX: 300; focalY: 300
                    GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.55) }
                    GradientStop { position: 0.45; color: Qt.rgba(1, 1, 1, 0.22) }
                    GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0.0) }
                }
                PathAngleArc { centerX: 300; centerY: 300; radiusX: 300; radiusY: 300; startAngle: 0; sweepAngle: 360 }
            }
        }

        Repeater {
            model: desk.cols * desk.rows
            Rectangle {
                id: cell
                required property int index
                readonly property int c: index % desk.cols
                readonly property int r: Math.floor(index / desk.cols)
                readonly property bool isTarget: c === desk.target[0] && r === desk.target[1]
                readonly property real dist: Math.hypot(desk.cellX(c) + desk.cellW / 2 - desk.dragCX, desk.cellY(r) + desk.cellH / 2 - desk.dragCY)
                // vicino all'icona nitida, lontano quasi invisibile
                readonly property real near: Math.pow(Math.max(0, 1 - dist / 340), 1.8)
                visible: !desk.blocked(c, r)
                x: desk.cellX(c) + 6; y: desk.cellY(r) + 6
                width: desk.cellW - 12; height: desk.cellH - 12
                radius: 20
                color: isTarget ? Theme.alpha(Theme.accent, 0.16) : Qt.rgba(1, 1, 1, 0.42 * near)
                border.width: isTarget ? 2 : 1
                border.color: isTarget ? Theme.alpha(Theme.accent, 0.85) : Theme.alpha(Theme.accent, 0.05 + 0.40 * near)
                scale: isTarget ? 1.0 : 0.94 + 0.06 * near
                Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: 120 } }
                // puntino al centro: "qui si appoggia"
                Rectangle {
                    anchors.centerIn: parent
                    width: cell.isTarget ? 8 : 4; height: width; radius: width / 2
                    color: cell.isTarget ? Theme.accent : Theme.alpha(Theme.ink, 0.25 * cell.near)
                    Behavior on width { NumberAnimation { duration: 140 } }
                }
            }
        }
    }

    // ── icone ──
    Repeater {
        model: files
        Item {
            id: tile
            required property string fileName
            required property bool fileIsDir
            readonly property var slot: desk.slots[fileName] || [0, 0]
            readonly property bool isDrag: desk.dragName === fileName
            readonly property bool isSel: desk.selected === fileName
            property real grabX: 0
            property real grabY: 0
            property bool moved: false
            // px, py: posizione del puntatore nella finestra della scrivania
            function dragTo(px, py) {
                const sx = tile.x + tile.grabX, sy = tile.y + tile.grabY;   // dove è stata premuta
                if (!tile.moved && Math.abs(px - sx) + Math.abs(py - sy) < 6) return;
                tile.moved = true;
                desk.dragCX = px - tile.grabX + tile.width / 2;
                desk.dragCY = py - tile.grabY + tile.height / 2;
                desk.dragName = tile.fileName;
                // sopra il cestino del dock? (coordinate dello schermo: la scrivania parte sotto l'isola)
                if (desk.shell) desk.shell.trashHover = desk.shell.trashHit(px, py + desk.margins.top);
            }

            width: desk.cellW
            height: desk.cellH
            z: isDrag ? 10 : 1
            x: isDrag ? desk.dragCX - width / 2 : desk.cellX(slot[0])
            y: isDrag ? desk.dragCY - height / 2 : desk.cellY(slot[1])
            // atterraggio con una molla quando si rilascia (e quando cambia casella)
            Behavior on x { enabled: !tile.isDrag; SpringAnimation { spring: 3.2; damping: 0.28; epsilon: 0.3 } }
            Behavior on y { enabled: !tile.isDrag; SpringAnimation { spring: 3.2; damping: 0.28; epsilon: 0.3 } }
            scale: isDrag ? 1.1 : ma.pressed ? 0.95 : 1
            Behavior on scale { SpringAnimation { spring: 5; damping: 0.35; epsilon: 0.005 } }

            // comparsa morbida per i nuovi elementi
            opacity: 0
            Component.onCompleted: opacity = 1
            Behavior on opacity { NumberAnimation { duration: 260 } }

            // sfondo di selezione / passaggio
            Rectangle {
                anchors.fill: parent
                anchors.margins: 4
                radius: 18
                color: tile.isSel ? Theme.alpha(Theme.accent, 0.14) : ma.containsMouse && !desk.dragging ? Qt.rgba(1, 1, 1, 0.35) : "transparent"
                border.width: tile.isSel ? 1 : 0
                border.color: Theme.alpha(Theme.accent, 0.45)
                Behavior on color { ColorAnimation { duration: 120 } }
            }

            Image {
                id: ico
                anchors.horizontalCenter: parent.horizontalCenter
                y: 10
                width: 56; height: 56
                sourceSize.width: 112; sourceSize.height: 112
                smooth: true; mipmap: true
                source: Quickshell.iconPath(desk.iconFor(tile.fileIsDir, tile.fileName), "text-x-generic")
                layer.enabled: true
                layer.effect: MultiEffect {
                    shadowEnabled: true
                    shadowColor: Qt.rgba(0, 0.03, 0.12, tile.isDrag ? 0.45 : 0.22)
                    shadowVerticalOffset: tile.isDrag ? 8 : 3
                    shadowBlur: tile.isDrag ? 0.9 : 0.5
                }
            }

            // nome: pillola chiara leggibile sia sul cielo sia sul pianeta
            Rectangle {
                visible: desk.renaming !== tile.fileName
                anchors.horizontalCenter: parent.horizontalCenter
                y: 70
                width: Math.min(parent.width - 8, label.implicitWidth + 14)
                height: label.implicitHeight + 4
                radius: 8
                color: tile.isSel ? Theme.accent : Theme.alpha(Theme.space950, 0.76)
                Text {
                    id: label
                    anchors.centerIn: parent
                    width: Math.min(desk.cellW - 22, implicitWidth)
                    text: tile.fileName
                    color: tile.isSel ? "white" : Theme.ink
                    font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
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
                width: parent.width - 4; height: 26; radius: 8
                color: "white"
                border.width: 2; border.color: Theme.accent
                TextInput {
                    id: edit
                    anchors.fill: parent; anchors.margins: 4
                    text: tile.fileName
                    color: Theme.ink
                    font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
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
                    desk.selected = tile.fileName;
                    tile.grabX = m.x; tile.grabY = m.y; tile.moved = false;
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
                onCanceled: { desk.pressTile = null; desk.dragName = ""; if (desk.shell) desk.shell.trashHover = false; }
                onReleased: {
                    desk.pressTile = null;
                    if (!desk.dragging) return;
                    // lasciata sul cestino: si butta (si recupera dal cestino)
                    if (desk.shell && desk.shell.trashHover) {
                        desk.shell.trashHover = false;
                        desk.dragName = "";
                        desk.shell.throwAway([desk.path(tile.fileName)]);
                        if (desk.selected === tile.fileName) desk.selected = "";
                        return;
                    }
                    const t = desk.target, l = desk.layout;
                    l[tile.fileName] = [t[0], t[1]];
                    desk.layout = l;
                    const s = desk.slots; s[tile.fileName] = [t[0], t[1]]; desk.slots = s;
                    desk.dragName = "";
                    desk.save();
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
            const t = desk.nearestFree(d.x, d.y, "");
            desk.dragName = "";
            const l = desk.layout;
            for (const u of d.urls) {
                const src = decodeURIComponent(String(u).replace("file://", ""));
                const n = src.split("/").pop();
                if (src.startsWith(desk.dir + "/")) continue;
                l[n] = [t[0], t[1]];
                Quickshell.execDetached(["mv", "-n", "--", src, desk.dir + "/"]);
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
            else if (a === "trash") desk.trash(item);
        }
        visible: false
        opacity: 0
        scale: 0.96
        transformOrigin: Item.TopLeft
        Behavior on opacity { NumberAnimation { duration: 120 } }
        Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
        z: 100
        width: 232
        height: menuCol.implicitHeight + 12
        radius: 16
        amount: 1.0

        Column {
            id: menuCol
            x: 6; y: 6
            width: parent.width - 12
            Repeater {
                model: menu.entries
                Rectangle {
                    required property var modelData
                    width: menuCol.width; height: 36; radius: 10
                    color: rowMa.containsMouse ? (modelData.danger ? Theme.alpha(Theme.danger, 0.12) : Theme.pc) : "transparent"
                    Glyph { x: 10; anchors.verticalCenter: parent.verticalCenter; path: parent.modelData.g; size: 16; stroke: 2; color: parent.modelData.danger ? Theme.danger : Theme.ink }
                    Text {
                        x: 36; anchors.verticalCenter: parent.verticalCenter
                        text: parent.modelData.t
                        color: parent.modelData.danger ? Theme.danger : Theme.ink
                        font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold
                    }
                    MouseArea { id: rowMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.act(parent.modelData.a) }
                }
            }
        }
    }
}
