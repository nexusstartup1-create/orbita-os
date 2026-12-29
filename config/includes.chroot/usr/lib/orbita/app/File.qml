import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Window
import "ui"

// File: le cartelle del computer. Griglia o elenco, trascina per spostare, tasto destro per il resto.
Window {
    id: win
    width: 1080; height: 700
    minimumWidth: 560; minimumHeight: 380
    visible: true
    title: cwd === Sys.home ? "Home" : name(cwd)
    color: Ui.side

    property string cwd: Sys.home
    property var back: []
    property var fwd: []
    property var all: []
    property var items: []
    property var sel: []            // percorsi scelti
    property int anchor: -1
    property bool grid: true
    property bool hidden: false
    property string order: "name"
    property var disks: []
    property string words: ""
    property string pending: ""     // da scegliere appena compare (cartella nuova, file rinominato)
    readonly property bool inTrash: cwd.endsWith("/Trash/files")
    readonly property bool casa: cwd === Sys.home && words === "" && !hidden        // la pagina iniziale: posti, recenti, il resto
    property var recenti: []
    property var spazio: Sys.space()
    readonly property var oggetti: ({ home: "casa", desk: "monitor", doc: "fogli", down: "scarica", img: "foto", music: "musica", video: "ciak", trash: "cestino", disk: "chiavetta" })
    property bool scorsa: false             // finché non si scorre, la pagina iniziale resta in cima anche quando arrivano i recenti
    onCwdChanged: scorsa = false
    onCasaChanged: if (casa) Sys.recent()

    function name(p) { return p === "/" ? Ui.t("Computer") : p.endsWith("/Trash/files") ? Ui.t("Cestino") : p.replace(/\/$/, "").split("/").pop(); }
    function go(p, keep) {
        if (!p) return;
        if (!keep && p !== cwd) { back = back.concat([cwd]); fwd = []; }
        cwd = p; Sys.here(p); sel = []; anchor = -1; search.text = ""; words = ""; reload();
        view.positionViewAtBeginning(); keys.forceActiveFocus();
    }
    function reload() { if (words !== "") Sys.find(cwd, words); else { Sys.stopFind(); Sys.list(cwd, hidden); } }
    function goBack() { if (!back.length) return; fwd = fwd.concat([cwd]); const p = back[back.length - 1]; back = back.slice(0, -1); go(p, true); }
    function goFwd() { if (!fwd.length) return; back = back.concat([cwd]); const p = fwd[fwd.length - 1]; fwd = fwd.slice(0, -1); go(p, true); }
    function sort() {
        const f = { name: (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" }), time: (a, b) => b.time - a.time, size: (a, b) => b.size - a.size, kind: (a, b) => a.kind.localeCompare(b.kind) }[order];
        items = all.filter(i => !casa || !segni[i.path]).sort((a, b) => (b.dir - a.dir) || f(a, b) || a.name.localeCompare(b.name));
        const have = new Set(items.map(i => i.path));
        if (pending !== "" && have.has(pending)) { sel = [pending]; anchor = items.findIndex(i => i.path === pending); view.positionViewAtIndex(anchor, GridView.Contain); pending = ""; }
        else sel = sel.filter(p => have.has(p));
    }
    onOrderChanged: sort()
    onHiddenChanged: reload()
    function pick(i, mods) {
        const p = items[i].path;
        if (mods & Qt.ShiftModifier && anchor >= 0) { const a = Math.min(anchor, i), b = Math.max(anchor, i); sel = items.slice(a, b + 1).map(x => x.path); return; }
        if (mods & Qt.ControlModifier) sel = sel.indexOf(p) >= 0 ? sel.filter(x => x !== p) : sel.concat([p]); else sel = [p];
        anchor = i;
    }
    function open(it) { if (it.dir) go(it.path); else Sys.open(it.path); }
    function bytes(n) { if (n < 1000) return n + " byte"; const u = ["kB", "MB", "GB", "TB"]; let i = -1; do { n /= 1000; i++; } while (n >= 1000 && i < 3); return n.toFixed(n < 10 ? 1 : 0).replace(".", Ui.loc.decimalPoint) + " " + u[i]; }
    function when(t) { const d = new Date(t * 1000), n = new Date(); const day = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); const g = Math.round((day(n) - day(d)) / 864e5); return (g === 0 ? Ui.t("Oggi") : g === 1 ? Ui.t("Ieri") : d.toLocaleDateString(Ui.loc, Locale.ShortFormat)) + ", " + Qt.formatTime(d, "HH:mm"); }
    function newFolder() { ask.show(Ui.t("Nuova cartella"), "", Ui.t("Crea"), Ui.t("Nuova cartella"), n => { const p = Sys.mkdir(cwd, n); if (p) { pending = p; reload(); } }); }
    function rename() { if (sel.length === 1) { const p = sel[0]; ask.show(Ui.t("Rinomina"), "", Ui.t("Rinomina"), name(p), n => { const q = Sys.rename(p, n); if (q) { pending = q; reload(); } }); } }
    // a voce
    function voce(cosa, d) {
        const chiaro = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
        if (cosa === "cartella") { if (inTrash) return null; const p = Sys.mkdir(cwd, d === "" ? Ui.t("Nuova cartella") : d.charAt(0).toUpperCase() + d.slice(1)); if (!p) return null; pending = p; reload(); return ""; }
        if (cosa === "indietro") { if (!back.length) return null; goBack(); return ""; }
        if (cosa === "avanti") { if (!fwd.length) return null; goFwd(); return ""; }
        if (cosa === "su") { go(Sys.parent(cwd)); return ""; }
        if (cosa === "nascosti") { hidden = !hidden; return ""; }
        if (cosa === "ordina" && ["name", "time", "size"].includes(d)) { order = d; return ""; }
        if (cosa === "vista") { grid = !grid; return ""; }
        if (cosa === "cerca") { search.text = d; return ""; }
        if (cosa === "apri") {
            const n = chiaro(d), senza = x => chiaro(x.dir ? x.name : x.name.replace(/\.[^.]+$/, "")), l = items.filter(x => senza(x) === n || chiaro(x.name) === n), m = l.length ? l : items.filter(x => n.length > 2 && senza(x).startsWith(n));
            if (m.length !== 1) return null; open(m[0]); return "";
        }
        return null;
    }
    function trash() {
        if (!sel.length || inTrash) return;
        const s = sel; Sys.trash(s); sel = []; reload();
    }
    function svuota() { ask.show(Ui.t("Svuotare il cestino?"), Ui.t("Quello che c'è dentro non si potrà più recuperare."), Ui.t("Svuota"), null, () => { sel = []; Sys.emptyTrash(); }, true); }
    function menuFor(x, y, it) {
        const zip = it && /\.(zip|7z|rar|tgz|tar(\.\w+)?)$/i.test(it.name), one = sel.length === 1;
        const L = [];
        if (it) {
            if (one) L.push([Ui.t("Apri"), "open", () => open(it)]);
            if (one) L.push([Ui.t("Anteprima"), "eye", () => occhio.apri(it)]);
            if (one && it.pic) L.push([Ui.t("Guarda con Immagini"), "img", () => Sys.openWith("orbita-immagini", it.path)]);
            if (one && !it.dir && !inTrash && /\.pdf$/i.test(it.name)) L.push([Ui.t("Apri con Leggio"), "pencil", () => Sys.openWith("orbita-leggio", it.path)]);
            if (one && !it.dir && !inTrash && /\.svg$/i.test(it.name)) L.push([Ui.t("Modifica con Traccia"), "pencil", () => Sys.openWith("orbita-traccia", it.path)]);
            if (one && !it.dir && !inTrash && /\.(wav|mp3|flac|ogg|oga|opus|m4a|aac|aiff?)$/i.test(it.name)) L.push([Ui.t("Modifica con Onda"), "music", () => Sys.openWith("orbita-onda", it.path)]);
            if (one && !it.dir) L.push([Ui.t("Apri con Note"), "pencil", () => Sys.openWith("orbita-note", it.path)]);
            if (one && !it.dir && !inTrash && /\.(pdf|png|jpe?g|webp|heic|gif|bmp|svg|tiff?|txt|md|od[tsp]|docx?|xlsx?|pptx?|rtf|csv)$/i.test(it.name)) L.push([Ui.t("Stampa…"), "print", () => Sys.openWith("orbita-stampa", it.path)]);
            if (zip && one) L.push([Ui.t("Estrai qui"), "folder", () => Sys.extract(it.path)]);
            L.push(null, [Ui.t("Copia"), "doc", () => Sys.copyFiles(sel, false)], [Ui.t("Taglia"), "minus", () => Sys.copyFiles(sel, true)]);
            if (!inTrash && !it.dir) L.push([Ui.t("Manda al telefono"), "up", () => sel.forEach(p => Sys.openWith("orbita-telefono", p))]);
            if (one) L.push([Ui.t("Rinomina"), "pencil", rename]);
            if (!inTrash) L.push(null, [Ui.t("Sposta nel cestino"), "trash", trash, true]);
        } else {
            if (inTrash) { if (items.length) menu.show(x, y, [[Ui.t("Svuota il cestino"), "trash", svuota, true]]); return; }
            L.push([Ui.t("Nuova cartella"), "folderPlus", newFolder]);
            if (Sys.canPaste()) L.push([Ui.t("Incolla"), "doc", () => Sys.pasteFiles(cwd)]);
            L.push(null, [hidden ? Ui.t("Nascondi i file nascosti") : Ui.t("Mostra i file nascosti"), "eye", () => hidden = !hidden], [Ui.t("Copia il percorso"), "list", () => Sys.copy(cwd)]);
        }
        menu.show(x, y, L);
    }

    Connections {
        target: Sys
        function onListed(l) { win.all = l; win.sort(); if (win.casa) { Sys.recent(); view.positionViewAtBeginning(); } }
        function onRecentReady(l) { win.recenti = l; }
        function onDirChanged() { win.reload(); }
        function onFinished(t) { if (t !== "") { toast.mostra(Ui.t(t)); } win.disks = Sys.disks(); win.spazio = Sys.space(); }
    }
    Timer { interval: 4000; running: win.active; repeat: true; triggeredOnStart: true; onTriggered: win.disks = Sys.disks() }
    Component.onCompleted: go(Sys.arg !== "" ? (Sys.isDir(Sys.arg) ? Sys.arg : Sys.parent(Sys.arg)) : Sys.home, true)

    Item {
        id: keys
        anchors.fill: parent
        focus: true
        Keys.onPressed: e => {
            const c = e.modifiers & Qt.ControlModifier, a = e.modifiers & Qt.AltModifier; e.accepted = true;
            const move = d => { const i = Math.max(0, Math.min(win.items.length - 1, (win.anchor < 0 ? -d : win.anchor) + d)); if (win.items.length) { win.sel = [win.items[i].path]; win.anchor = i; view.positionViewAtIndex(i, GridView.Contain); } };
            const cols = win.grid ? Math.max(1, Math.floor(view.width / view.cellWidth)) : 1;
            if (c && e.key === Qt.Key_C) Sys.copyFiles(win.sel, false);
            else if (c && e.key === Qt.Key_X) Sys.copyFiles(win.sel, true);
            else if (c && e.key === Qt.Key_V) Sys.pasteFiles(win.cwd);
            else if (c && e.key === Qt.Key_A) win.sel = win.items.map(i => i.path);
            else if (c && e.key === Qt.Key_F) search.input.forceActiveFocus();
            else if (c && e.key === Qt.Key_H) win.hidden = !win.hidden;
            else if (c && e.key === Qt.Key_N) win.newFolder();
            else if (c && (e.key === Qt.Key_Q || e.key === Qt.Key_W)) Qt.quit();
            else if (e.key === Qt.Key_Backspace || (a && e.key === Qt.Key_Up)) win.go(Sys.parent(win.cwd));
            else if (a && e.key === Qt.Key_Left) win.goBack();
            else if (a && e.key === Qt.Key_Right) win.goFwd();
            else if (e.key === Qt.Key_F2) win.rename();
            else if (e.key === Qt.Key_F5) win.reload();
            else if (e.key === Qt.Key_Delete) win.trash();
            else if (e.key === Qt.Key_Space) { const l = win.items.filter(i => win.sel.indexOf(i.path) >= 0); if (l.length) occhio.apri(l[0]); }
            else if (e.key === Qt.Key_Escape) win.sel = [];
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { const l = win.items.filter(i => win.sel.indexOf(i.path) >= 0); if (l.length === 1) win.open(l[0]); else l.filter(i => !i.dir).forEach(i => Sys.open(i.path)); }
            else if (e.key === Qt.Key_Left) move(-1); else if (e.key === Qt.Key_Right) move(1);
            else if (e.key === Qt.Key_Up) move(-cols); else if (e.key === Qt.Key_Down) move(cols);
            else e.accepted = false;
        }
    }

    // ── posti ──
    Rectangle {
        id: side
        width: 232; height: parent.height; color: "transparent"
        component Place: Rectangle {
            id: pl
            property var d
            readonly property bool here: d.path !== "" && win.cwd === d.path
            width: side.width - 24; height: 40; radius: Ui.rM
            color: here ? Ui.scelta : drop.containsDrag ? Ui.alpha(Ui.accent, 0.28) : pm.containsMouse ? Ui.hover : "transparent"
            Og { x: 9; anchors.verticalCenter: parent.verticalCenter; nome: win.oggetti[pl.d.icon] || "disco"; width: 28; height: 28; su: pm.containsMouse || drop.containsDrag }
            Text { horizontalAlignment: Text.AlignLeft; x: 46; width: parent.width - (pl.d.dev ? 79 : 55); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: pl.d.dev ? pl.d.name : Ui.t(pl.d.name); textFormat: Text.PlainText; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: pl.here ? Font.Bold : Font.Medium }
            Tasto { ruolo: Accessible.PageTab; nome: pl.d.dev ? pl.d.name : Ui.t(pl.d.name); acceso: pl.here; onPremuto: win.go(pl.d.path !== "" ? pl.d.path : Sys.mount(pl.d.dev)) }
            MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(pl.d.path !== "" ? pl.d.path : Sys.mount(pl.d.dev)) }
            IconBtn { visible: !!pl.d.dev && pl.d.path !== ""; width: Ui.hMini; height: Ui.hMini; anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; icon: "up"; tip: Ui.t("Espelli"); ink: Ui.muted; onClicked: { if (win.cwd.startsWith(pl.d.path)) win.go(Sys.home); Sys.eject(pl.d.dev); } }
            DropArea { id: drop; anchors.fill: parent; enabled: pl.d.path !== ""; onDropped: e => { const l = e.urls.map(String); if (pl.d.icon === "trash") Sys.trash(win.dragging.length ? win.dragging : l); else Sys.transfer(l, pl.d.path, !(e.modifiers & Qt.ControlModifier) && !pl.d.dev); e.accept(); } }
        }
        Column {
            x: 12; y: 16; spacing: 3
            Repeater { model: win.posti; Place { required property var modelData; d: modelData } }
            Text { visible: win.disks.length > 0; text: Ui.t("Dischi"); topPadding: 16; bottomPadding: 6; leftPadding: 11; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
            Repeater { model: win.disks; Place { required property var modelData; d: modelData } }
        }
        // quanto spazio resta
        Rectangle {
            visible: win.height > 560 + win.disks.length * 45; x: 12; width: parent.width - 24; height: 74; radius: Ui.rL; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; color: Ui.alpha(Ui.card, Ui.dark ? 0.6 : 0.75)
            Og { nome: "disco"; width: 44; height: 44; x: 10; anchors.verticalCenter: parent.verticalCenter }
            Text { horizontalAlignment: Text.AlignLeft; x: 62; y: 17; width: parent.width - 74; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 9; text: Ui.t("%1 liberi su %2", win.bytes(win.spazio[0]), win.bytes(win.spazio[1])); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
            Rectangle { x: 62; y: 44; width: parent.width - 76; height: 8; radius: height / 2; color: Ui.line
                Rectangle { height: 8; radius: height / 2; width: Math.max(8, parent.width * (1 - win.spazio[0] / Math.max(1, win.spazio[1]))); color: win.spazio[0] < win.spazio[1] * 0.08 ? Ui.danger : Ui.accent } }
        }
    }

    readonly property var posti: Sys.places()
    readonly property var segni: { const o = {}; for (const p of posti) o[p.path] = p.icon; return o; }
    Foglio { anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: Ui.margine; anchors.leftMargin: 0 }

    // ── barra ──
    Item {
        id: bar
        anchors.left: side.right; anchors.right: parent.right; anchors.rightMargin: Ui.margine; y: Ui.margine; height: 66
        Row {
            id: nav
            x: 12; anchors.verticalCenter: parent.verticalCenter
            IconBtn { icon: "left"; tip: Ui.t("Indietro"); enabled: win.back.length > 0; onClicked: win.goBack() }
            IconBtn { icon: "right"; tip: Ui.t("Avanti"); enabled: win.fwd.length > 0; onClicked: win.goFwd() }
        }
        Row {
            id: crumbs
            anchors.left: nav.right; anchors.leftMargin: 8; anchors.right: tools.left; anchors.verticalCenter: parent.verticalCenter; clip: true; height: 34
            readonly property var parts: {
                if (win.inTrash) return [{ n: Ui.t("Cestino"), p: win.cwd }];
                const home = win.cwd === Sys.home || win.cwd.startsWith(Sys.home + "/"), base = home ? Sys.home : "";
                const out = [{ n: home ? "Home" : Ui.t("Computer"), p: base || "/" }]; let p = base;
                for (const s of win.cwd.slice(base.length).split("/")) if (s) { p += "/" + s; out.push({ n: s, p: p }); }
                return out.slice(-3).map(x => { const q = win.posti.find(y => y.path === x.p); return { n: q ? Ui.t(q.name) : x.n, p: x.p, s: q ? q.icon : "" }; });
            }
            Repeater {
                model: crumbs.parts
                Row {
                    id: cr
                    required property var modelData
                    required property int index
                    height: 34
                    Ic { visible: cr.index > 0; name: "right"; size: 13; color: Ui.subtle; anchors.verticalCenter: parent.verticalCenter }
                    Rectangle {
                        width: Math.min(ct.implicitWidth, 200) + 16; height: 34; radius: Ui.rS; color: cm.containsMouse ? Ui.hover : "transparent"
                        Text { horizontalAlignment: Text.AlignLeft; id: ct; x: 8; width: parent.width - 16; elide: Text.ElideMiddle; anchors.verticalCenter: parent.verticalCenter; text: cr.modelData.s && cr.modelData.s !== "home" ? Ui.t(cr.modelData.n) : cr.modelData.n; textFormat: Text.PlainText; color: cr.index === crumbs.parts.length - 1 ? Ui.ink : Ui.muted; font.family: cr.index === crumbs.parts.length - 1 ? Ui.display : Ui.font; font.pixelSize: cr.index === crumbs.parts.length - 1 ? 23 : 15; font.weight: cr.index === crumbs.parts.length - 1 ? Font.Bold : Font.Medium }
                        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(cr.modelData.p) }
                    }
                }
            }
        }
        Row {
            id: tools
            anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            Field { id: search; width: Math.min(210, win.width * 0.2); icon: "search"; hint: Ui.t("Cerca"); onTextChanged: wait.restart(); onEscaped: { text = ""; keys.forceActiveFocus(); } }
            Timer { id: wait; interval: 350; onTriggered: if (win.words !== search.text.trim()) { win.words = search.text.trim(); win.reload(); } }
            IconBtn { icon: "folderPlus"; tip: Ui.t("Nuova cartella"); enabled: !win.inTrash; onClicked: win.newFolder() }
            IconBtn { icon: win.grid ? "list" : "grid"; tip: win.grid ? Ui.t("Elenco") : Ui.t("Griglia"); onClicked: win.grid = !win.grid }
        }
    }

    // ── pagina iniziale ──
    Component {
        id: inizio
        Column {
            id: ini
            onHeightChanged: if (!win.scorsa) Qt.callLater(view.positionViewAtBeginning)
            width: view.width; topPadding: 2; bottomPadding: 6; spacing: 16
            readonly property int col: width > 720 ? 3 : 2
            Grid {
                x: 6; columns: ini.col; spacing: 12
                Repeater {
                    model: win.posti.filter(p => p.icon !== "home" && p.icon !== "trash")
                    Rectangle {
                        id: po
                        required property var modelData
                        required property int index
                        readonly property int quanti: { win.all; return Sys.count(modelData.path); }
                        width: (ini.width - 22 - (ini.col - 1) * 12) / ini.col; height: 124; radius: Ui.rXl
                        color: Ui.tessera(index)
                        border.width: pod.containsDrag ? 2 : 0; border.color: Ui.accent
                        Og { nome: "cartella-" + po.modelData.icon; width: 128; height: 128; anchors.right: parent.right; anchors.rightMargin: 8; anchors.bottom: parent.bottom; anchors.bottomMargin: -2; su: pom.containsMouse || pod.containsDrag }
                        Text { horizontalAlignment: Text.AlignLeft; x: 20; y: 22; width: parent.width - 146; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 13; text: Ui.t(po.modelData.name); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
                        Text { horizontalAlignment: Text.AlignLeft; x: 20; y: 50; width: parent.width - 150; elide: Text.ElideRight; text: po.quanti === 0 ? Ui.t("Vuoto") : po.quanti === 1 ? Ui.t("1 elemento") : Ui.t("%1 elementi", po.quanti); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Medium }
                        MouseArea { id: pom; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(po.modelData.path) }
                        DropArea { id: pod; anchors.fill: parent; onDropped: e => { Sys.transfer(e.urls.map(String), po.modelData.path, !(e.modifiers & Qt.ControlModifier)); e.accept(); } }
                    }
                }
            }
            Text { visible: win.recenti.length > 0; x: 10; topPadding: 6; text: Ui.t("Di recente"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
            Grid {
                x: 6; columns: ini.col; columnSpacing: 12; rowSpacing: 8; visible: win.recenti.length > 0
                Repeater {
                    model: win.recenti.slice(0, 6)
                    Rectangle {
                        id: re
                        required property var modelData
                        width: (ini.width - 22 - (ini.col - 1) * 12) / ini.col; height: 68; radius: Ui.rL; color: rem.containsMouse ? Ui.hover : Ui.dark ? "#242D3D" : Ui.bg; border.width: 1; border.color: Ui.line
                        FileIcon { visible: !re.modelData.pic; x: 8; anchors.verticalCenter: parent.verticalCenter; width: 52; height: 52; nome: re.modelData.name; icona: re.modelData.icon }
                        Item { visible: re.modelData.pic; x: 12; width: 44; height: 44; anchors.verticalCenter: parent.verticalCenter; clip: true
                            Image { anchors.fill: parent; source: re.modelData.pic ? Sys.url(re.modelData.path) : ""; sourceSize.width: 140; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false }
                            Tondo { raggio: Ui.rS; sfondo: re.color } }
                        Text { horizontalAlignment: Text.AlignLeft; x: 68; y: 15; width: parent.width - 82; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: re.modelData.name; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
                        Text { horizontalAlignment: Text.AlignLeft; x: 68; y: 36; width: parent.width - 82; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.when(re.modelData.time); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota }
                        MouseArea { id: rem; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: m => { if (m.button === Qt.LeftButton) return Sys.open(re.modelData.path); const p = mapToItem(null, m.x, m.y); menu.show(p.x, p.y, [[Ui.t("Apri"), "open", () => Sys.open(re.modelData.path)], [Ui.t("Anteprima"), "eye", () => occhio.apri(re.modelData)], [Ui.t("Cartella in File"), "folder", () => win.go(Sys.parent(re.modelData.path))]]); } }
                    }
                }
            }
            Text { visible: win.items.length > 0; x: 10; topPadding: 6; text: Ui.t("Altro"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
        }
    }
    Component {
        id: sopraCestino
        Item {
            width: view.width; height: 122
            Rectangle {
                x: 6; width: parent.width - 12; height: 108; radius: Ui.rXl; color: Ui.dark ? Ui.alpha("#6D8CFF", 0.13) : "#E6EEFC"
                Og { nome: "cestino-pieno"; width: 96; height: 96; x: 16; anchors.verticalCenter: parent.verticalCenter }
                Text { horizontalAlignment: Text.AlignLeft; x: 128; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 300; elide: Text.ElideRight; text: win.all.length === 1 ? Ui.t("1 elemento") : Ui.t("%1 elementi", win.all.length); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
                Btn { anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; danger: true; text: Ui.t("Svuota il cestino"); onClicked: win.svuota() }
            }
        }
    }

    // ── contenuto ──
    property var dragging: []
    Item {
        id: area
        anchors.left: side.right; anchors.right: parent.right; anchors.rightMargin: 9; anchors.top: bar.bottom; anchors.bottom: foot.top
        MouseArea {
            anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.BackButton | Qt.ForwardButton
            onPressed: m => { keys.forceActiveFocus(); if (m.button === Qt.BackButton) win.goBack(); else if (m.button === Qt.ForwardButton) win.goFwd(); else { win.sel = []; if (m.button === Qt.RightButton) { const p = mapToItem(null, m.x, m.y); win.menuFor(p.x, p.y, null); } } }
        }
        DropArea { anchors.fill: parent; enabled: !win.inTrash; onDropped: e => { Sys.transfer(e.urls.map(String), win.cwd, !(e.modifiers & Qt.ControlModifier)); e.accept(); } }
        Row {
            id: heads
            visible: !win.grid && !win.casa; x: 26; height: visible ? 30 : 0; width: parent.width - 52
            Repeater {
                model: [[Ui.t("Nome"), "name", 0.46], [Ui.t("Tipo"), "kind", 0.22], [Ui.t("Dimensione"), "size", 0.12], [Ui.t("Modificato"), "time", 0.2]]
                Text { required property var modelData; width: heads.width * modelData[2]; height: 30; leftPadding: modelData[1] === "name" ? 42 : 0; verticalAlignment: Text.AlignVCenter; text: modelData[0]; color: win.order === modelData[1] ? Ui.accent : Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold; MouseArea { anchors.fill: parent; onClicked: win.order = parent.modelData[1] } }
            }
        }
        GridView {
            id: view
            anchors.fill: parent; anchors.topMargin: heads.height; anchors.leftMargin: 14; anchors.rightMargin: 14
            clip: true
            cellWidth: win.grid ? Math.floor(width / Math.max(1, Math.floor(width / 142))) : width
            cellHeight: win.grid ? 158 : 46
            model: win.items
            boundsBehavior: Flickable.StopAtBounds
            interactive: false
            C.ScrollBar.vertical: Scorri { id: sb; }
            WheelHandler { onWheel: e => { win.scorsa = true; view.contentY = Math.max(view.originY, Math.min(view.originY + Math.max(0, view.contentHeight - view.height), view.contentY - (e.pixelDelta.y || e.angleDelta.y * 0.8))); } }
            header: win.casa ? inizio : win.inTrash && win.items.length ? sopraCestino : null
            delegate: Item {
                id: cell
                required property var modelData
                required property int index
                width: view.cellWidth; height: view.cellHeight
                readonly property bool on: win.sel.indexOf(modelData.path) >= 0
                readonly property string nome: modelData.dir && win.segni[modelData.path] ? Ui.t(modelData.name) : modelData.name
                Rectangle {
                    id: tile
                    anchors.fill: parent; anchors.margins: win.grid ? 3 : 1; radius: win.grid ? 20 : 12
                    color: into.containsDrag ? Ui.alpha(Ui.accent, 0.3) : cell.on ? Ui.alpha(Ui.accent, Ui.dark ? 0.32 : 0.16) : cm2.containsMouse ? Ui.hover : "transparent"
                }
                Item {
                    id: pic
                    width: win.grid ? 98 : 34; height: width
                    x: win.grid ? (parent.width - width) / 2 : 12; y: win.grid ? 8 : 6
                    scale: win.grid && cm2.containsMouse && !cm2.pressed ? 1.05 : 1; transformOrigin: Item.Bottom; Behavior on scale { NumberAnimation { duration: Ui.breve; easing.type: Easing.OutCubic } }
                    FileIcon { visible: !cell.modelData.pic; anchors.fill: parent; nome: cell.modelData.name; icona: cell.modelData.icon; cartella: cell.modelData.dir; segno: cell.modelData.dir && win.segni[cell.modelData.path] || "" }
                    Image {
                        id: im
                        anchors.fill: parent; anchors.margins: win.grid ? 8 : 2
                        source: cell.modelData.pic ? Sys.url(cell.modelData.path) : ""
                        sourceSize: Qt.size(200, 0); fillMode: Image.PreserveAspectFit; asynchronous: true; cache: false; smooth: true; mipmap: true
                    }
                    Rectangle { visible: cell.modelData.pic && im.status === Image.Ready; z: -1; anchors.centerIn: parent; width: im.paintedWidth + (win.grid ? 10 : 4); height: im.paintedHeight + (win.grid ? 10 : 4); radius: win.grid ? 7 : 4; color: Ui.dark ? "#E9EFF8" : "white"; border.width: 1; border.color: Ui.alpha("#12245A", 0.16)
                        Rectangle { z: -1; x: 2; y: 4; width: parent.width - 4; height: parent.height; radius: Ui.rS; color: Ui.alpha("#12245A", 0.12) } }
                    Ic { visible: im.status === Image.Error; anchors.centerIn: parent; name: "img"; size: parent.width * 0.7; color: Ui.subtle }
                }
                Text {
                    visible: win.grid; x: 9; y: 111; width: parent.width - 18; height: 38
                    text: cell.nome; wrapMode: Text.Wrap; elide: Text.ElideRight; maximumLineCount: 2; horizontalAlignment: Text.AlignHCenter; textFormat: Text.PlainText
                    color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Medium
                }
                Row {
                    visible: !win.grid; x: 12; width: heads.width; height: parent.height
                    component Cell: Text { horizontalAlignment: Text.AlignLeft; height: parent.height; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; textFormat: Text.PlainText; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; rightPadding: 12 }
                    Cell { width: heads.width * 0.46; leftPadding: 42; text: cell.nome; color: Ui.ink; font.weight: Font.Medium }
                    Cell { width: heads.width * 0.22; text: cell.modelData.kind }
                    Cell { width: heads.width * 0.12; text: cell.modelData.dir ? "" : win.bytes(cell.modelData.size) }
                    Cell { width: heads.width * 0.2; text: win.when(cell.modelData.time) }
                }
                Drag.dragType: Drag.Automatic
                Drag.supportedActions: Qt.CopyAction | Qt.MoveAction
                Drag.mimeData: ({ "text/uri-list": win.dragging.map(p => Sys.url(p)).join("\r\n") })
                Drag.onDragFinished: { win.dragging = []; win.reload(); }
                DropArea { id: into; anchors.fill: parent; enabled: cell.modelData.dir && win.dragging.indexOf(cell.modelData.path) < 0; onDropped: e => { Sys.transfer(e.urls.map(String), cell.modelData.path, !(e.modifiers & Qt.ControlModifier)); e.accept(); } }
                MouseArea {
                    id: cm2
                    anchors.fill: tile; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                    property point from
                    onPressed: m => {
                        keys.forceActiveFocus(); from = Qt.point(m.x, m.y);
                        if (!cell.on || m.modifiers) win.pick(cell.index, m.modifiers);
                        if (m.button === Qt.RightButton) { const p = mapToItem(null, m.x, m.y); win.menuFor(p.x, p.y, cell.modelData); }
                    }
                    onClicked: m => { if (m.button === Qt.LeftButton && !m.modifiers) win.pick(cell.index, 0); }
                    onDoubleClicked: m => { if (m.button === Qt.LeftButton) win.open(cell.modelData); }
                    onPositionChanged: m => {
                        if (!(m.buttons & Qt.LeftButton) || win.dragging.length || Math.hypot(m.x - from.x, m.y - from.y) < 9) return;
                        win.dragging = win.sel.slice();
                        pic.grabToImage(r => { cell.Drag.imageSource = r.url; cell.Drag.hotSpot = Qt.point(20, 20); cell.Drag.startDrag(Qt.MoveAction); });
                    }
                }
            }
        }
        Vuoto {
            visible: win.items.length === 0 && !win.casa; anchors.centerIn: parent
            oggetto: win.words !== "" ? "lente" : win.inTrash ? "cestino" : "cartella" + (win.segni[win.cwd] ? "-" + win.segni[win.cwd] : "")
            titolo: win.words !== "" ? Ui.t("Nessun file con questo nome") : win.inTrash ? Ui.t("Il cestino è vuoto") : Ui.t("Cartella vuota")
        }
    }
    Item {
        id: foot
        anchors.left: side.right; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; height: 32
        Text {
            anchors.verticalCenter: parent.verticalCenter; x: 24; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota
            text: {
                if (Sys.busy !== "") return Sys.busy;
                const l = win.items.filter(i => win.sel.indexOf(i.path) >= 0), n = l.length;
                if (!n) return win.all.length === 1 ? Ui.t("1 elemento") : Ui.t("%1 elementi", win.all.length);
                const s = l.reduce((a, i) => a + i.size, 0);
                return (n === 1 ? Ui.t("1 scelto") : Ui.t("%1 scelti", n)) + (s ? " · " + win.bytes(s) : "");
            }
        }
    }
    Avviso { id: toast; anchors.horizontalCenter: area.horizontalCenter; anchors.bottomMargin: 46 }
    // ── anteprima: barra spaziatrice, frecce per passare agli altri ──
    Rectangle {
        id: occhio
        property var f: null
        property string testo: ""
        readonly property bool scritto: f && !f.dir && !f.pic && f.size < 300000 && ["testo", "codice"].indexOf(oi.tipo) >= 0
        function apri(it) { f = it; testo = scritto ? (Sys.load(it.path).text || "").slice(0, 6000) : ""; visible = true; ok_.forceActiveFocus(); }
        function passa(d) { const i = win.items.findIndex(x => x.path === f.path), n = win.items[i + d]; if (i < 0 || !n) return; win.sel = [n.path]; win.anchor = i + d; apri(n); }
        anchors.fill: parent; visible: false; z: 90; color: Ui.velo
        onVisibleChanged: if (!visible) keys.forceActiveFocus()
        MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: occhio.visible = false; onWheel: {} }
        Item { id: ok_
            Keys.onPressed: e => { e.accepted = true; if (e.key === Qt.Key_Space || e.key === Qt.Key_Escape) occhio.visible = false; else if (e.key === Qt.Key_Left || e.key === Qt.Key_Up) occhio.passa(-1); else if (e.key === Qt.Key_Right || e.key === Qt.Key_Down) occhio.passa(1); else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) apriBtn.clicked(); } }
        Rectangle {
            anchors.centerIn: parent; width: Math.min(720, parent.width - 70); height: Math.min(560, parent.height - 60); radius: Ui.rFinestra; color: Ui.card; border.width: 1; border.color: Ui.line
            scale: occhio.visible ? 1 : 0.94; Behavior on scale { NumberAnimation { duration: Ui.breve; easing.type: Easing.OutCubic } }
            MouseArea { anchors.fill: parent }
            Rectangle {
                id: quadro
                x: 14; y: 14; width: parent.width - 28; height: parent.height - 104; radius: Ui.rXl; color: Ui.dark ? "#141B28" : "#EDF4FD"
                Image { visible: !!occhio.f && occhio.f.pic; anchors.fill: parent; anchors.margins: 14; source: visible ? Sys.url(occhio.f.path) : ""; sourceSize.width: 1400; fillMode: Image.PreserveAspectFit; asynchronous: true; cache: false; mipmap: true; autoTransform: true }
                FileIcon { id: oi; visible: !!occhio.f && !occhio.f.pic && !occhio.testo; anchors.centerIn: parent; width: 240; height: 240; nome: occhio.f ? occhio.f.name : ""; icona: occhio.f ? occhio.f.icon : ""; cartella: !!occhio.f && occhio.f.dir; segno: occhio.f && win.segni[occhio.f.path] || "" }
                Text { horizontalAlignment: Text.AlignLeft; visible: occhio.testo !== ""; anchors.fill: parent; anchors.margins: 26; clip: true; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: occhio.testo; color: Ui.ink; font.family: oi.tipo === "codice" ? Ui.mono : Ui.font; font.pixelSize: oi.tipo === "codice" ? 13 : 15; lineHeight: 1.25 }
            }
            Text { horizontalAlignment: Text.AlignLeft; x: 28; y: parent.height - 72; width: parent.width - 170; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: occhio.f ? occhio.f.name : ""; color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
            Text { horizontalAlignment: Text.AlignLeft; x: 28; y: parent.height - 42; width: parent.width - 170; elide: Text.ElideRight; textFormat: Text.PlainText; text: !occhio.f ? "" : occhio.f.kind + (occhio.f.dir ? "" : " · " + win.bytes(occhio.f.size)) + " · " + win.when(occhio.f.time); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce }
            Btn { id: apriBtn; anchors.right: parent.right; anchors.rightMargin: 24; anchors.bottom: parent.bottom; anchors.bottomMargin: 26; implicitHeight: Ui.hGrande; main: true; text: Ui.t("Apri"); onClicked: { occhio.visible = false; win.open(occhio.f); } }
        }
    }
    Menu { id: menu }
    Ask { id: ask; onVisibleChanged: if (!visible) keys.forceActiveFocus() }
}
