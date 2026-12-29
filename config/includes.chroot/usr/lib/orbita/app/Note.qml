import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Window
import "ui"

// Note: a sinistra l'elenco, a destra il foglio. Si salva da sola; ogni nota è un file di testo in Documenti/Note.
// Aprendo un file di testo qualsiasi lavora su quello, senza elenco.
Window {
    id: win
    width: 1040; height: 700
    minimumWidth: 460; minimumHeight: 320
    visible: true
    title: single ? path.split("/").pop() : Ui.t("Note")
    color: Ui.side

    readonly property bool single: Sys.arg !== ""
    property string path: ""
    property var notes: []
    property bool dirty: false
    property bool filling: false
    property bool locked: false
    property string why: ""

    function save() { if (dirty && !locked && path !== "") { if (Sys.save(path, ed.text)) dirty = false; } late.stop(); }
    function refresh() { notes = Sys.notes(); }
    function open(p) {
        save(); if (dirty) return;             // non si è potuto salvare: non buttare via il testo
        const r = Sys.load(p); path = p; filling = true; if (single) Sys.here(p); else Sys.remember("note", p);
        why = r.ok ? "" : Ui.t(r.why); locked = !r.ok || !r.write; ed.text = r.ok ? r.text : ""; filling = false; dirty = false;
        ed.cursorPosition = 0; if (r.ok) ed.forceActiveFocus();
    }
    function create() { save(); const p = Sys.newNote(); refresh(); open(p); }
    function drop() {
        const p = path, n = notes.find(x => x.path === p);
        ask.show(Ui.t("Spostare la nota nel cestino?"), n ? n.title : "", Ui.t("Sposta"), null, () => { dirty = false; late.stop(); Sys.trash([p]); refresh(); notes = notes.filter(x => x.path !== p); if (notes.length) open(notes[0].path); else { path = ""; ed.text = ""; } }, true);
    }
    // a voce
    function voce(cosa, d) {
        if (cosa === "nota") {
            if (single) return null;
            create(); if (d === "") return "";
            ed.insert(0, d.charAt(0).toUpperCase() + d.slice(1)); ed.cursorPosition = ed.length; save(); refresh(); return "";
        }
        if (cosa === "scrivi") { if (path === "") { if (single) return null; create(); } if (locked) return null; const i = ed.cursorPosition, c = i > 0 ? ed.text[i - 1] : "\n"; ed.insert(i, (/\s/.test(c) ? "" : " ") + d); ed.forceActiveFocus(); return ""; }
        if (cosa === "elenco" && path !== "" && !locked) { elenco(); return ""; }
        return null;
    }
    // mette o toglie il trattino davanti alle righe scelte
    function elenco() {
        const t = ed.text, a = t.lastIndexOf("\n", ed.selectionStart - 1) + 1; let b = t.indexOf("\n", ed.selectionEnd); if (b < 0) b = t.length;
        const r = t.slice(a, b).split("\n"), via = r.every(x => /^\s*[-•*] /.test(x)), n = r.map(x => via ? x.replace(/^(\s*)[-•*] /, "$1") : x.trim() === "" && r.length > 1 ? x : "- " + x).join("\n");
        ed.remove(a, b); ed.insert(a, n); ed.cursorPosition = a + n.length; ed.forceActiveFocus();
    }
    function giorno(t) { const d = new Date(t * 1000), n = new Date(), g = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), k = Math.round((g(n) - g(d)) / 864e5); return k <= 0 ? Ui.t("Oggi") : k === 1 ? Ui.t("Ieri") : k < 7 ? Ui.t("Questa settimana") : Ui.t("Prima"); }
    readonly property var nota: notes.find(n => n.path === path) || null
    function when(t) { const d = new Date(t * 1000), n = new Date(); return d.toDateString() === n.toDateString() ? Qt.formatTime(d, "HH:mm") : Ui.data(d, "d MMM"); }
    onClosing: e => { save(); if (dirty) e.accepted = false; }
    Component.onCompleted: { if (single) open(Sys.arg); else { refresh(); if (notes.length) { const last = Sys.recall("note"); open(notes.some(n => n.path === last) ? last : notes[0].path); } } }
    Timer { id: late; interval: 700; onTriggered: { win.save(); if (!win.single) win.refresh(); } }
    Connections { target: Sys; function onFinished(t) { if (t !== "") avviso.mostra(Ui.t(t)); } }
    Shortcut { sequence: "Ctrl+N"; onActivated: if (!win.single) win.create() }
    Shortcut { sequence: "Ctrl+S"; onActivated: win.save() }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }

    Rectangle {
        id: side
        visible: !win.single; width: win.single ? 0 : 316; height: parent.height; color: "transparent"
        Cielo { x: 10; y: 10; width: parent.width - 20; height: parent.height - 20; radius: Ui.rXl; sdraiato: false; pianeta: false }
        Og { x: 24; y: 21; width: 46; height: 46; nome: "taccuino" }
        Text { x: 78; y: 28; text: Ui.t("Note"); color: "white"; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
        IconBtn { anchors.right: parent.right; anchors.rightMargin: 26; y: 27; radius: Ui.rL; color: "white"; icon: "plus"; tip: Ui.t("Nuova nota"); ink: Ui.dark ? Ui.t1 : Ui.accent; onClicked: win.create() }
        Field { id: q; x: 22; y: 80; width: parent.width - 44; icon: "search"; hint: Ui.t("Cerca nelle note"); onEscaped: text = "" }
        ListView {
            id: lv
            x: 22; y: 126; width: parent.width - 38; height: parent.height - y - 18; clip: true; spacing: 8; bottomMargin: 10
            model: { const w = q.text.trim().toLowerCase(); return w === "" ? win.notes : win.notes.filter(n => n.text.indexOf(w) >= 0); }
            // il giorno compare sopra la prima nota di ogni gruppo
            function capo(i) { const m = model; return i === 0 || win.giorno(m[i].time) !== win.giorno(m[i - 1].time); }
            C.ScrollBar.vertical: Scorri { tinta: "white" }
            delegate: Item {
                id: n
                required property var modelData
                required property int index
                readonly property bool on: modelData.path === win.path
                readonly property bool capo: lv.capo(index)
                width: lv.width; height: corpo.height + corpo.y
                Text { visible: n.capo; x: 8; y: n.index ? 14 : 6; text: win.giorno(n.modelData.time); color: Qt.rgba(1, 1, 1, 0.88); font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
                Rectangle {
                    id: corpo
                    y: n.capo ? (n.index ? 38 : 30) : 0; width: parent.width - 8; height: sotto.y + sotto.height + 16; radius: Ui.rXl
                    color: n.on ? "white" : Qt.rgba(1, 1, 1, nm.containsMouse ? 0.24 : 0.14)
                    Behavior on color { ColorAnimation { duration: Ui.breve } }
                    Text { horizontalAlignment: Text.AlignLeft; x: 18; y: 14; width: parent.width - 88; elide: Text.ElideRight; textFormat: Text.PlainText; text: n.modelData.title; color: n.on ? "#131A26" : "white"; font.family: Ui.font; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                    Text { anchors.right: parent.right; anchors.rightMargin: 18; y: 17; text: win.when(n.modelData.time); color: n.on ? "#5A6579" : Qt.rgba(1, 1, 1, 0.8); font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                    Text { id: sotto; horizontalAlignment: Text.AlignLeft; x: 18; y: 40; width: parent.width - 36; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: 2; lineHeight: 1.1; textFormat: Text.PlainText; text: n.modelData.body || Ui.t("Ancora vuota"); color: n.on ? "#4B5668" : Qt.rgba(1, 1, 1, 0.88); font.family: Ui.font; font.pixelSize: Ui.tVoce }
                    MouseArea { id: nm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (!n.on) win.open(n.modelData.path) }
                }
            }
        }
    }
    // il foglio: carta con il filo del quaderno, appoggiata sullo sfondo
    Rectangle { visible: carta.visible; anchors.fill: carta; anchors.topMargin: 6; anchors.bottomMargin: -4; anchors.leftMargin: 5; anchors.rightMargin: 5; radius: Ui.rFinestra; color: Ui.ombra }
    Rectangle {
        id: carta
        visible: win.path !== ""; anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 10; anchors.leftMargin: win.single ? 10 : 0
        radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line
    }
    Item {
        anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 13
        visible: win.path !== ""
        C.ScrollView {
            id: sv
            anchors.fill: parent; anchors.bottomMargin: 2; clip: true
            contentWidth: availableWidth
            C.TextArea {
                id: ed
                leftPadding: Math.max(48, (sv.width - 640) / 2); rightPadding: leftPadding; topPadding: win.single ? 36 : 74; bottomPadding: 100
                wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; selectByMouse: true; readOnly: win.locked
                color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; placeholderText: Ui.t("Scrivi qui…"); placeholderTextColor: Ui.subtle
                font.family: win.single ? Ui.mono : Ui.font; font.pixelSize: win.single ? 14 : 17
                // in un elenco, a capo continua l'elenco; un punto lasciato vuoto lo chiude
                Keys.onReturnPressed: e => {
                    const p = cursorPosition, i = text.lastIndexOf("\n", p - 1) + 1, r = text.slice(i, p), m = r.match(/^(\s*[-•*] )(.*)$/);
                    if (win.single || win.locked || !m || selectedText !== "" || e.modifiers & Qt.ShiftModifier) { e.accepted = false; return; }
                    if (m[2].trim() === "") remove(i, p); else insert(p, "\n" + m[1]);
                }
                background: null
                Destro { campo: ed }
                // la prima riga di una nota è il suo titolo (grande): lo fa Sys, il file resta testo semplice
                Component.onCompleted: if (!win.single) Sys.titolo(ed.textDocument)
                Text { visible: !win.single && win.nota !== null; x: ed.leftPadding; y: 42; text: win.nota ? Ui.data(new Date(win.nota.time * 1000), "d MMMM") + ", " + Qt.formatTime(new Date(win.nota.time * 1000), "HH:mm") : ""; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
                onTextChanged: if (!win.filling) { win.dirty = true; late.restart(); }
            }
        }
        Text { visible: win.why !== ""; anchors.centerIn: parent; text: win.why; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tTesto }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 18; width: strum.implicitWidth + 18; height: 48; radius: height / 2
            color: Ui.dark ? "#2A3446" : "#FFFFFF"; border.width: 1; border.color: Ui.line
            Rectangle { z: -1; x: 3; y: 6; width: parent.width - 6; height: parent.height; radius: Ui.rXl; color: Ui.ombra }
            MouseArea { anchors.fill: parent; hoverEnabled: true }
            Row { id: strum; anchors.centerIn: parent; spacing: 4
                Text { anchors.verticalCenter: parent.verticalCenter; leftPadding: 12; rightPadding: 10; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold
            text: { const w = ed.text.trim(); const k = w === "" ? 0 : w.split(/\s+/).length; return (k === 1 ? Ui.t("1 parola") : Ui.t("%1 parole", k)) + (" · " + (win.locked ? Ui.t("solo lettura") : win.dirty ? Ui.t("salvo…") : Ui.t("salvata"))); } }
                IconBtn { visible: !win.locked && !win.single; radius: Ui.rL; icon: "list"; onClicked: win.elenco() }
                IconBtn { visible: !win.locked; radius: Ui.rL; icon: "undo"; onClicked: { win.save(); vers.list = Sys.versions(win.path); vers.at = 0; vers.visible = true; vers.forceActiveFocus(); } }
                IconBtn { visible: !win.single; radius: Ui.rL; icon: "trash"; onClicked: win.drop() } }
        }
    }
    Column {
        visible: win.path === ""; spacing: 14
        x: side.width + (win.width - side.width - width) / 2; anchors.verticalCenter: parent.verticalCenter
        Og { anchors.horizontalCenter: parent.horizontalCenter; nome: "taccuino"; width: 210; height: 210 }
        Btn { anchors.horizontalCenter: parent.horizontalCenter; implicitHeight: Ui.hGrande; text: Ui.t("Scrivi la prima nota"); main: true; onClicked: win.create() }
    }
    // ── versioni di prima: a sinistra quando, a destra com'era ──
    Rectangle {
        id: vers
        property var list: []
        property int at: 0
        readonly property var cur: list.length > at ? list[at] : null
        visible: false; anchors.fill: parent; color: Ui.bg; z: 5
        function day(t) { const d = new Date(t * 1000), n = new Date(), y = new Date(n.getTime() - 864e5); return (d.toDateString() === n.toDateString() ? Ui.t("Oggi") : d.toDateString() === y.toDateString() ? Ui.t("Ieri") : Ui.data(d, "d MMMM")) + ", " + Qt.formatTime(d, "HH:mm"); }
        Keys.onEscapePressed: visible = false
        MouseArea { anchors.fill: parent }
        Text { x: 24; y: 20; text: Ui.t("Versioni di prima"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
        Row { anchors.right: parent.right; anchors.rightMargin: 20; y: 16; spacing: 8
            Btn { text: Ui.t("Chiudi"); onClicked: vers.visible = false }
            Btn { text: Ui.t("Rimetti questa"); main: true; enabled: vers.cur !== null; onClicked: { ed.text = vers.cur.text; win.dirty = true; win.save(); vers.visible = false; ed.forceActiveFocus(); } } }
        Text { visible: vers.list.length === 0; anchors.centerIn: parent; width: 360; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Ancora nessuna. Mentre scrivi, ogni tanto metto da parte com'era il testo: lo ritrovi qui per 90 giorni."); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tTesto }
        ListView {
            id: vl
            visible: vers.list.length > 0; x: 14; y: 72; width: 260; height: parent.height - 86; clip: true; spacing: 3; model: vers.list
            delegate: Rectangle {
                id: vv
                required property var modelData
                required property int index
                width: vl.width; height: 58; radius: Ui.rM; color: vers.at === index ? Ui.card : vm.containsMouse ? Ui.hover : "transparent"; border.width: vers.at === index ? 1 : 0; border.color: Ui.line
                Text { x: 14; y: 10; text: vers.day(vv.modelData.id); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
                Text { horizontalAlignment: Text.AlignLeft; x: 14; y: 31; width: parent.width - 28; elide: Text.ElideRight; textFormat: Text.PlainText; text: vv.modelData.line; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota }
                MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vers.at = vv.index }
            }
        }
        C.ScrollView {
            visible: vers.list.length > 0; x: 290; y: 72; width: parent.width - 306; height: parent.height - 86; contentWidth: availableWidth; clip: true
            C.TextArea { readOnly: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; text: vers.cur ? vers.cur.text : ""; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; padding: 20; background: Rectangle { radius: Ui.rL; color: Ui.card; border.width: 1; border.color: Ui.line } }
        }
    }
    Ask { id: ask }
    Avviso { id: avviso; anchors.bottomMargin: 78 }
}
