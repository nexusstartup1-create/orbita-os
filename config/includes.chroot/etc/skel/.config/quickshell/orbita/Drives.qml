import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Chiavette, dischi e schede. Appena se ne collega una si apre da sola e compare questo pannello: la chiavetta si infila nella presa,
// si vede cosa c'è dentro, si apre e si espelle. Resta anche nel dock finché è collegata. Il lavoro lo fa orbita-dischi.
PanelWindow {
    id: win
    required property var shell
    property var list: []                      // [{id, disco, tipo, nome, marca, tot, stato, parti}]
    property string mute: ""                   // un disco USB si sente ma non risponde
    property bool ready: false                 // la prima lista è arrivata: quelli già collegati non fanno comparire niente
    property bool toast: false                 // comparso da solo: dopo un po' se ne va
    property string sel: ""
    property var ghost: null                   // staccata senza espellerla: si dice per qualche secondo
    property var info: ({})                    // id → contenuto
    property var tried: ({})                   // id già aperti da noi
    property string busy: ""                   // "apro" | "espello"
    property string busyId: ""
    property var said: ({})                    // id → avviso
    readonly property bool open: shell.driveOpen || toast
    readonly property var cur: ghost || list.find(d => d.id === sel) || list[0] || null
    readonly property string curId: cur ? cur.id : ""
    readonly property string state_: !cur ? "" : ghost ? "via" : busyId === curId && busy !== "" ? busy : cur.stato
    readonly property bool plugged: state_ !== "via" && state_ !== "espulsa" && state_ !== "lettore"
    readonly property var vols: cur ? cur.parti.filter(v => v.dove !== "") : []
    readonly property real total: vols.reduce((a, v) => a + v.tot, 0)
    readonly property real free: vols.reduce((a, v) => a + v.libero, 0)
    readonly property var kinds: [["foto", Tr.t("Foto"), "#1F7CF0"], ["video", Tr.t("Video"), "#F28A0A"], ["musica", Tr.t("Musica"), "#19B3C6"], ["documenti", Tr.t("Documenti"), "#7CC2FF"], ["altro", Tr.t("Altro"), "#8A9BB5"]]
    readonly property var inside: info[curId] || null

    function size(b) { const g = b / 1e9; return g >= 1000 ? (g / 1000).toFixed(1).replace(".", Tr.loc.decimalPoint) + " TB" : g >= 10 ? Math.round(g) + " GB" : g >= 1 ? g.toFixed(1).replace(".", Tr.loc.decimalPoint) + " GB" : Math.max(b > 0 ? 1 : 0, Math.round(b / 1e6)) + " MB"; }
    function put(o, k, v) { const n = Object.assign({}, o); n[k] = v; return n; }
    function pop(id) { if (shell.covered || shell.driveOpen && sel === id) return; sel = id; toast = true; bye.restart(); }
    function show(id) { if (shell.driveOpen && sel === id) { shell.closeAll(); return; } shell.closeAll(); sel = id; toast = false; shell.driveOpen = true; }
    function hide() { toast = false; if (shell.driveOpen) shell.closeAll(); }
    function openIt() { if (vols.length) { const p = vols[0].dove; hide(); Quickshell.execDetached(["orbita-file", p]); } }

    function take(o) {
        const old = list, now = o.dischi || [];
        mute = o.muta || "";
        const lost = old.find(d => !now.some(n => n.id === d.id));
        for (const d of now) { const o = old.find(x => x.id === d.id); if (o && o.stato !== d.stato && busy === "") said = put(said, d.id, ""); }
        list = now;
        if (!ready) { ready = true; now.forEach(d => { if (d.stato === "chiusa") tried = put(tried, d.id, "zitta"); }); next(); look(); return; }
        if (lost) {
            if (busyId === lost.id) { busy = ""; }
            if (lost.stato === "pronta" && !shell.covered) { ghost = lost; toast = true; bye.restart(); shell.sound("scollega"); }
            else if (sel === lost.id) hide();
        }
        for (const d of now) if (!old.some(n => n.id === d.id)) { if (lost && d.stato === "lettore") continue;          // tolta la scheda, il lettore resta: non serve dirlo
            ghost = null; if (!shell.desktopShown) continue; shell.sound("collega"); pop(d.id); }
        if (now.length === 0 && !ghost) hide();
        next(); look();
    }
    // apre una alla volta quelle nuove; con lo schermo bloccato si aspetta: nessuno deve poter collegare qualcosa e farla aprire
    function next() {
        if (work.running || !shell.desktopShown) return;
        const d = list.find(x => x.stato === "chiusa" && (tried[x.id] === undefined || tried[x.id] === "zitta"));
        if (d) { tried = put(tried, d.id, "fatto"); start("apro", "monta", d); }
    }
    function start(what, cmd, d) { if (work.running) return; said = put(said, d.id, ""); busy = what; busyId = d.id; work.command = ["orbita-dischi", cmd, d.disco]; work.running = true; }
    function look() { if (reader.running) return; const d = list.find(x => x.stato === "pronta" && !info[x.id]); if (d) { reader.of = d.id; reader.command = ["orbita-dischi", "contenuto", d.disco]; reader.running = true; } }
    onInfoChanged: look()
    Connections { target: win.shell; function onDesktopShownChanged() { if (!win.shell.desktopShown) return; const d = win.list.find(x => x.stato === "chiusa" && win.tried[x.id] === undefined); if (d) win.pop(d.id); win.next(); } function onDriveOpenChanged() { if (win.shell.driveOpen) win.toast = false; else win.ghost = null; } }

    Process { id: watcher; running: true; command: ["orbita-dischi", "guarda"]; stdout: SplitParser { onRead: l => { try { win.take(JSON.parse(l)); } catch (e) { console.warn("dischi:", e); } } } onExited: again.restart() }
    Timer { id: again; interval: 8000; onTriggered: watcher.running = true }
    Process {
        id: work
        stdout: StdioCollector { id: workOut }
        onExited: {
            let r = {}; try { r = JSON.parse(workOut.text); } catch (e) { r = { ok: false, msg: Tr.t("Qualcosa è andato storto. Riprova.") }; }
            const id = win.busyId, was = win.busy; win.busy = "";
            win.said = win.put(win.said, id, r.ok ? "" : Tr.t(r.msg || ""));
            if (r.ok && was === "espello") { win.info = win.put(win.info, id, null); win.shell.sound("scollega"); if (win.toast) bye.restart(); }
            win.next();
        }
    }
    Process {
        id: reader
        property string of: ""
        stdout: StdioCollector { id: readOut }
        onExited: { let r = null; try { r = JSON.parse(readOut.text); } catch (e) {} win.info = win.put(win.info, of, r || { byte: {}, quanti: {}, file: 0, tutto: false, foto: [] }); }
    }
    Timer { id: bye; interval: 9000; onTriggered: { if (over.hovered || win.busy !== "") { restart(); return; } win.toast = false; } }
    // si aspetta un po' prima di dirlo: appena collegata è normale che non risponda ancora
    Timer { interval: 5000; running: win.mute !== ""; onTriggered: Quickshell.execDetached(["notify-send", "-a", "Orbita", "-i", "drive-removable-media", Tr.t("Il disco USB non risponde"), win.mute === "riavvia" ? Tr.t("Dopo l'ultimo aggiornamento serve un riavvio per leggere chiavette e dischi.") : Tr.t("Prova a staccarlo e a metterlo in un'altra presa.")]) }

    visible: open || card.x < card.off - 2
    anchors { right: true; bottom: true }
    margins { bottom: Theme.screenMargin * 2 + Theme.barHeight + 2 }
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 440; implicitHeight: 560
    color: "transparent"
    WlrLayershell.namespace: "orbita-dischi"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: shell.driveOpen ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    mask: Region { item: hit }
    Item { id: hit; x: win.open ? card.home : 0; y: card.y; width: win.open ? card.width : 0; height: win.open ? card.height : 0 }

    Glass {
        id: card
        readonly property real home: win.width - width - Theme.screenMargin
        readonly property real off: win.width + 20
        width: 404; height: 178 + body.implicitHeight + 24; radius: Theme.rFinestra; amount: 0.96
        x: win.open ? home : off
        Behavior on x { NumberAnimation { duration: win.open ? 420 : 260; easing.type: win.open ? Easing.OutBack : Easing.InCubic; easing.overshoot: 0.7 } }
        Behavior on height { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
        anchors.bottom: parent.bottom; anchors.bottomMargin: 8
        focus: true
        Keys.onEscapePressed: win.hide()
        HoverHandler { id: over }

        // scena: cielo, orizzonte del pianeta, la presa e la chiavetta che ci entra
        Item {
            id: scene
            x: 8; y: 8; width: parent.width - 16; height: 160
            layer.enabled: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: sceneMask; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
            Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Theme.dark ? "#0A1330" : "#EAF2FB" } GradientStop { position: 1; color: Theme.dark ? "#1A3270" : "#BAD6F7" } } }
            Rectangle { width: 1100; height: 1100; radius: height / 2; x: (parent.width - width) / 2; y: 112; gradient: Gradient { GradientStop { position: 0; color: "#4AA8FF" } GradientStop { position: 0.06; color: "#1F6FF0" } } }
            Loader {
                id: rig
                property bool inn: false
                readonly property string kind: win.cur ? win.cur.tipo : "chiavetta"
                active: win.visible; anchors.fill: parent
                onLoaded: { inn = false; Qt.callLater(() => rig.inn = true); }
                Connections { target: win; function onCurIdChanged() { rig.inn = false; replug.restart(); } }
                Timer { id: replug; interval: 60; onTriggered: rig.inn = true }
                sourceComponent: Item {
                    Image {
                        id: stick
                        readonly property real into: rig.kind === "scheda" ? 34 : 0
                        source: "img/dischi/" + rig.kind + ".png"; width: 288; height: 180; y: -8; smooth: true; mipmap: true
                        x: !rig.inn ? -300 : win.plugged ? -4 + into : -74
                        opacity: win.state_ === "via" ? 0.55 : 1
                        Behavior on x { enabled: rig.inn; NumberAnimation { duration: win.plugged ? 620 : 420; easing.type: win.plugged ? Easing.OutBack : Easing.InOutCubic; easing.overshoot: 0.5 } }
                        Rectangle {        // spia: lampeggia mentre legge o scrive
                            visible: rig.kind !== "scheda" && win.plugged
                            id: led
                            readonly property bool blink: win.busy !== "" && win.busyId === win.curId || reader.running && reader.of === win.curId
                            x: (rig.kind === "disco" ? 124 : 179) - 9; y: (rig.kind === "disco" ? 128 : 94) - 9; width: 18; height: 18; radius: height / 2; color: "#9BE0FF"; opacity: 0
                            SequentialAnimation on opacity { running: led.visible && led.blink && win.open; loops: Animation.Infinite; alwaysRunToEnd: true; NumberAnimation { to: 0.75; duration: 160 } NumberAnimation { to: 0; duration: 240 } }
                        }
                    }
                    Image { source: "img/dischi/presa.png"; width: 288; height: 180; x: 132; y: -8; smooth: true; mipmap: true }
                }
            }
        }
        Item { id: sceneMask; x: scene.x; y: scene.y; width: scene.width; height: scene.height; visible: false; layer.enabled: true; Rectangle { anchors.fill: parent; radius: Theme.rXl } }
        Rectangle {
            anchors.right: parent.right; anchors.rightMargin: 18; y: 18; width: 30; height: 30; radius: height / 2; color: xm.containsMouse ? Theme.accent : Qt.rgba(0.02, 0.06, 0.2, 0.55); opacity: over.hovered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.breve } }
            Glyph { anchors.centerIn: parent; path: Icons.close; color: "white"; size: 14; stroke: 2.3 }
            MouseArea { id: xm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.hide() }
        }

        Column {
            id: body
            x: 22; y: 182; width: parent.width - 44; spacing: 12
            // più dischi insieme: si sceglie quale guardare
            Row {
                visible: win.list.length > 1 && !win.ghost; spacing: 6
                Repeater {
                    model: win.list
                    Rectangle {
                        id: tab
                        required property var modelData
                        readonly property bool on: modelData.id === win.curId
                        width: Math.min(150, tt.implicitWidth + 24); height: 30; radius: height / 2; color: on ? Theme.accent : tm.containsMouse ? Theme.surface700 : Theme.surface800
                        Text { horizontalAlignment: Text.AlignLeft; id: tt; anchors.verticalCenter: parent.verticalCenter; x: 12; width: Math.min(implicitWidth, 126); elide: Text.ElideRight; text: tab.modelData.nome; textFormat: Text.PlainText; color: tab.on ? "white" : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.sel = tab.modelData.id; bye.restart(); } }
                    }
                }
            }
            Column {
                width: parent.width; spacing: 3
                Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: win.cur ? win.cur.nome : ""; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
                Text { horizontalAlignment: Text.AlignLeft;
                    width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce
                    text: !win.cur ? "" : win.state_ === "pronta" ? Tr.t("%1 liberi su %2", win.size(win.free), win.size(win.total)) + (win.vols.every(v => v.sola) ? " · " + Tr.t("solo lettura") : "")
                        : win.state_ === "lettore" ? Tr.t("Vuoto") + (win.cur.marca !== "" ? " · " + win.cur.marca : "")
                        : ({ chiavetta: Tr.t("Chiavetta"), disco: Tr.t("Disco esterno"), scheda: Tr.t("Scheda") })[win.cur.tipo] + " · " + win.size(win.cur.tot) + (win.cur.marca !== "" ? " · " + win.cur.marca : "")
                }
            }
            // spazio: un colore per ogni genere di file
            Rectangle {
                id: bar
                visible: win.state_ === "pronta"; width: parent.width; height: 12; radius: height / 2; color: Theme.surface700
                readonly property real used: Math.max(0, win.total - win.free)
                readonly property var parts: {
                    const o = win.inside; if (!o || win.total <= 0) return [["altro", "", win.total > 0 ? used / win.total : 0, "#8A9BB5"]];
                    const known = win.kinds.map(k => o.byte[k[0]] || 0), rest = Math.max(0, used - known.reduce((a, b) => a + b, 0)); known[4] += rest;
                    return win.kinds.map((k, i) => [k[0], k[1], known[i] / win.total, k[2]]).filter(k => k[2] > 0);
                }
                Row {
                    id: segs
                    x: 2; y: 2; spacing: 2
                    Repeater { model: bar.parts; Rectangle { required property var modelData; height: 8; radius: height / 2; width: Math.max(6, (bar.width - 4 - 2 * bar.parts.length) * Math.min(1, modelData[2]) - 2); color: modelData[3] } }
                }
            }
            Flow {
                visible: bar.visible && !!win.inside && win.inside.file > 0; width: parent.width; spacing: 14
                Repeater {
                    model: win.inside ? win.kinds.filter(k => win.inside.quanti[k[0]] > 0) : []
                    Row { required property var modelData; spacing: 6
                        Rectangle { width: 8; height: 8; radius: height / 2; color: parent.modelData[2]; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: parent.modelData[1] + "  " + (win.inside.tutto ? "" : "> ") + (win.inside.quanti[parent.modelData[0]] || 0); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota } }
                }
            }
            Text { visible: bar.visible && !!win.inside && win.inside.file === 0; text: Tr.t("Non ci sono ancora file."); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
            // le ultime foto
            Row {
                visible: bar.visible && !!win.inside && win.inside.foto.length > 0; spacing: 8
                Repeater {
                    model: win.inside ? win.inside.foto : []
                    Item {
                        id: ph
                        required property string modelData
                        width: 84; height: 62; scale: pm.containsMouse ? 1.04 : 1
                        Behavior on scale { NumberAnimation { duration: Theme.rapido } }
                        RoundImage { anchors.fill: parent; radius: Theme.rS; decode: 252; source: "file://" + ph.modelData.split("/").map(encodeURIComponent).join("/") }
                        MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.hide(); Quickshell.execDetached(["gio", "open", ph.modelData]); } }
                    }
                }
            }
            Text { horizontalAlignment: Text.AlignLeft;
                readonly property string warn: win.said[win.curId] || ""
                visible: text !== ""; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; lineHeight: 1.15
                color: warn !== "" && !win.ghost ? Theme.danger : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: warn !== "" ? Font.DemiBold : Font.Normal
                text: win.state_ === "via" ? Tr.t("Hai staccato senza espellere. La prossima volta premi prima Espelli, così non si perde nessun file.")
                    : win.state_ === "apro" ? Tr.t("Un attimo, guardo cosa c'è dentro.") : win.state_ === "espello" ? Tr.t("Finisco di scrivere, non staccare ancora.")
                    : warn !== "" ? warn
                    : win.state_ === "espulsa" ? Tr.t("Ora si può staccare.")
                    : win.state_ === "protetta" ? Tr.t("C'è una password, e Orbita non sa ancora chiederla.")
                    : win.state_ === "mac" ? Tr.t("È nel formato dei Mac recenti (APFS), che qui non si legge. Su un Mac copia i file su una chiavetta exFAT: va bene per tutti e due.")
                    : win.state_ === "lettore" ? Tr.t("Il lettore funziona, ma non risponde nessuna scheda. Se c'è, toglila e rimettila fino in fondo, oppure provala in un altro lettore.")
                    : win.state_ === "vuota" ? Tr.t("Non trovo file leggibili: è da formattare, oppure usa un formato che non conosco.") : ""
            }
            Row {
                visible: !win.ghost; spacing: 8
                Btn { visible: win.state_ === "pronta"; main: true; text: Tr.t("Apri"); onClicked: win.openIt() }
                Btn { visible: win.state_ === "chiusa" || win.state_ === "espulsa"; main: win.state_ === "chiusa"; text: win.state_ === "chiusa" ? Tr.t("Riprova") : Tr.t("Riapri"); onClicked: win.start("apro", "monta", win.cur) }
                Btn { visible: win.state_ === "pronta" || win.state_ === "espello"; enabled: win.busy === ""; text: win.state_ === "espello" ? Tr.t("Espello…") : Tr.t("Espelli"); onClicked: win.start("espello", "espelli", win.cur) }
            }
        }
    }
}
