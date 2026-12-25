import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Dialogs
import QtQuick.Effects
import QtQuick.Shapes
import QtQuick.Window
import "ui"

// Impostazioni di Orbita: a sinistra le pagine, a destra le scelte. Ogni cambio vale subito.
// Legge e cambia le cose vere "Set" (sistema.py); qui c'è solo quello che si vede.   orbita-impostazioni [pagina]
Window {
    id: win
    width: 1040; height: 740
    minimumWidth: 720; minimumHeight: 460
    visible: true
    title: Ui.t("Impostazioni")
    color: Ui.side

    readonly property var pages: [
        { id: "rete", name: Ui.t("Rete e Wi-Fi"), og: "wifi", k: "wifi internet rete cavo password ip" },
        { id: "bluetooth", name: "Bluetooth", og: "cuffie", k: "cuffie mouse tastiera abbina" },
        { id: "audio", name: Ui.t("Audio"), og: "cassa", k: "volume casse microfono cuffie suoni" },
        { id: "schermo", name: Ui.t("Schermo"), og: "monitor", k: "risoluzione luminosità ingrandimento monitor frequenza hertz ruota" },
        null,
        { id: "aspetto", name: Ui.t("Aspetto"), og: "rullo", k: "tema scuro chiaro sfondo foto immagine colore accento widget suoni dock barra riapri app accensione sessione" },
        { id: "modi", name: Ui.t("Modalità"), og: "luna", k: "non disturbare silenzio lavoro riposo cinema gioco notte" },
        { id: "tastiera", name: Ui.t("Tastiera e mouse"), og: "tastiera", k: "lingua layout italiana mac velocità scorrimento trackpad mancino" },
        null,
        { id: "lingua", name: Ui.t("Lingua"), og: "globo", k: "lingua language idioma langue sprache traduzione tastiera" },
        { id: "utente", name: Ui.t("Utente"), og: "persona", k: "nome password account" },
        { id: "ora", name: Ui.t("Data e ora"), og: "orologio", k: "fuso orario ora" },
        { id: "computer", name: Ui.t("Questo computer"), og: "chip", k: "versione aggiornamenti backup memoria disco processore informazioni" }
    ]
    property string page: "rete"
    property var data_: ({})                       // quello che si sa di ogni pagina
    readonly property var d: data_[page] || null
    property string busy: ""                       // cosa si sta facendo adesso
    property string target: ""                     // su quale riga
    property string note: ""
    property bool noteBad: false
    function go(id) { if (!pages.some(p => p && p.id === id)) return; page = id; note = ""; view.contentY = 0; Set.load(id); }
    function act(what, args, label, row) { busy = label || ""; target = row || ""; note = ""; Set.act(page, what, args || []); }
    function patch(o) { const c = Object.assign({}, data_); c[page] = Object.assign({}, c[page], o); data_ = c; }
    Component.onCompleted: go(pages.some(p => p && p.id === Sys.arg) ? Sys.arg : "rete")
    Connections {
        target: Set
        function onAsked(p) { win.go(p); win.requestActivate(); }
        function onLoaded(p, o) { const c = Object.assign({}, win.data_); c[p] = o; win.data_ = c; }
        function onDone(p, what, msg) {
            win.busy = ""; win.target = "";
            if (p !== win.page) return;
            win.noteBad = !msg.startsWith("ok:"); win.note = msg.replace(/^ok:/, "");
            if (what === "try" && msg === "") keep.start_();
        }
    }
    // le pagine che cambiano da sole si rileggono ogni tanto, solo se si guardano
    Timer { interval: 6000; repeat: true; running: win.active && win.busy === "" && ["rete", "bluetooth", "audio", "modi"].includes(win.page) && !keep.visible; onTriggered: Set.load(win.page) }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Shortcut { sequence: "Ctrl+F"; onActivated: q.input.forceActiveFocus() }

    component T: Text { color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; textFormat: Text.PlainText }

    // ── pagine ──
    Rectangle {
        id: side
        width: 256; height: parent.height; color: "transparent"
        T { x: 20; y: 18; text: Ui.t("Impostazioni"); font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
        Field { id: q; x: 12; y: 58; width: parent.width - 24; icon: "search"; hint: Ui.t("Cerca"); onEscaped: text = ""; onAccepted: { const f = win.pages.find(p => p && side.hit(p)); if (f) { win.go(f.id); text = ""; } } }
        function hit(p) { const w = q.text.trim().toLowerCase(); return w === "" || (p.name + " " + p.k).toLowerCase().indexOf(w) >= 0; }
        Column {
            x: 10; y: 108; width: parent.width - 20; spacing: 2
            Repeater {
                model: win.pages
                Rectangle {
                    id: pg
                    required property var modelData
                    readonly property bool on: modelData !== null && modelData.id === win.page
                    visible: modelData ? side.hit(modelData) : q.text === ""
                    width: parent.width; height: modelData ? 44 : 11; radius: 14
                    color: on ? Ui.card : modelData && pm.containsMouse ? Ui.hover : "transparent"
                    Rectangle { visible: !pg.modelData; x: 10; y: 5; width: parent.width - 20; height: 1; color: Ui.line }
                    Og { visible: !!pg.modelData; x: 8; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; nome: pg.modelData ? pg.modelData.og : ""; su: pm.containsMouse || pg.on }
                    T { visible: !!pg.modelData; x: 50; width: parent.width - 58; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: pg.modelData ? pg.modelData.name : ""; font.weight: pg.on ? Font.Bold : Font.DemiBold }
                    MouseArea { id: pm; anchors.fill: parent; enabled: !!pg.modelData; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.go(pg.modelData.id) }
                }
            }
        }
    }

    // ── la pagina scelta ──
    Rectangle { anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 8; anchors.leftMargin: 0; radius: 20; color: Ui.bg; border.width: 1; border.color: Ui.line }
    Flickable {
        id: view
        anchors.left: side.right; anchors.right: parent.right; anchors.rightMargin: 9; y: 9; height: parent.height - 18
        contentHeight: body.implicitHeight + 64; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }
        Column {
            id: body
            y: 20; width: Math.min(680, parent.width - 44); anchors.horizontalCenter: parent.horizontalCenter; spacing: 20
            Scena {
                id: scena
                readonly property var pg: win.pages.find(p => p && p.id === win.page) || ({})
                width: parent.width; oggetto: pg.og || ""; titolo: pg.name || ""
                sotto: win.busy !== "" ? win.busy : win.d && win.page === "computer" ? "Orbita · " + Ui.t("Versione %1", win.d.version) : ""
            }
            Rectangle {
                visible: win.note !== ""; width: parent.width; height: nt.implicitHeight + 24; radius: 14
                color: Ui.alpha(win.noteBad ? Ui.danger : Ui.accent, 0.13)
                T { id: nt; x: 16; y: 12; width: parent.width - 32; wrapMode: Text.Wrap; text: win.note; font.weight: Font.DemiBold; font.pixelSize: 13 }
            }
            Loader { width: parent.width; active: win.d !== null; sourceComponent: ({ rete: rete, bluetooth: bluetooth, audio: audio, schermo: schermo, aspetto: aspetto, modi: modi, tastiera: tastiera, lingua: lingua, utente: utente, ora: ora, computer: computer })[win.page] }
            T { visible: win.d === null; text: Ui.t("Un momento…"); color: Ui.muted }
        }
    }

    // ── lingua ──
    Component {
        id: lingua
        Column {
            id: lg
            width: parent ? parent.width : 0; spacing: 16
            readonly property string w: cl.text.trim().toLowerCase()
            readonly property var trovate: { const L = Sys.lingue.filter(l => w === "" || (l[1] + " " + l[6]).toLowerCase().indexOf(w) >= 0 || l[0] === w); return L.filter(l => l[5] > 0).concat(L.filter(l => !l[5])); }
            readonly property var questa: Sys.lingue.find(l => l[0] === Sys.lingua) || ["it", "Italiano", "", "it", "", 2, "Italian"]
            Group {
                Item { width: parent.width; height: 92
                    Rectangle { x: 20; anchors.verticalCenter: parent.verticalCenter; width: 52; height: 52; radius: 17; color: Ui.accent; Ic { anchors.centerIn: parent; name: "globe"; size: 28; color: "white" } }
                    Column { x: 88; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                        T { text: lg.questa[1]; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold }
                        T { width: parent.width; elide: Text.ElideRight; text: Ui.data(new Date(), "d MMMM") + " · " + Number(1234567.89).toLocaleString(Ui.loc, "f", 2); color: Ui.muted; font.pixelSize: 13 } } }
            }
            Field { id: cl; width: parent.width; implicitHeight: 42; radius: 21; icon: "search"; hint: Ui.t("Cerca una lingua") }
            Group {
                note: Ui.t("Le app aperte cambiano subito. Quelle che non fanno parte di Orbita cambiano al prossimo accesso.")
                ListView {
                    id: ll
                    width: parent.width; height: Math.min(contentHeight, Math.max(260, win.height - 380)); clip: true; model: lg.trovate; boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }
                    delegate: Line {
                        required property var modelData
                        required property int index
                        width: ll.width; first: index === 0; press: true; title: modelData[1]; strong: modelData[0] === Sys.lingua
                        onClicked: win.act("scegli", [modelData[0]], Ui.t("Cambio lingua…"))
                        T { anchors.verticalCenter: parent.verticalCenter; text: modelData[6] + (modelData[5] === 2 ? "" : modelData[5] === 1 ? " · partly in English" : " · Interface in English"); color: Ui.subtle; font.pixelSize: 12 }
                        Ic { visible: strong; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 18; stroke: 2.6; color: Ui.accent }
                    }
                }
            }
        }
    }

    // ── rete ──
    Component {
        id: rete
        Column {
            id: rc
            property string open: ""               // la rete di cui si sta scrivendo la password
            width: parent ? parent.width : 0; spacing: 20
            Group {
                Line { first: true; visible: win.d.wired !== ""; height: visible ? 62 : 0; icon: "cable"; strong: true; title: Ui.t("Cavo di rete"); sub: Ui.t("Collegato") + (win.d.ip ? " · " + Ui.t("indirizzo %1", win.d.ip) : "") }
                Line { first: win.d.wired === ""; icon: "wifi"; strong: win.d.wifi && win.d.on; title: "Wi-Fi"; sub: !win.d.wifi ? Ui.t("Questo computer non ha una scheda Wi-Fi") : !win.d.on ? Ui.t("Spento") : (win.d.nets.find(n => n.active) || { ssid: Ui.t("Non collegato") }).ssid + (win.d.ip && win.d.nets.some(n => n.active) && !win.d.wired ? " · " + Ui.t("indirizzo %1", win.d.ip) : "")
                    Toggle { enabled: win.d.wifi; on: win.d.wifi && win.d.on; onToggled: w => { win.patch({ on: w }); win.act("radio", [w], w ? Ui.t("Accendo…") : Ui.t("Spengo…")); } } }
            }
            Group {
                visible: win.d.wifi && win.d.on; title: Ui.t("Reti vicine")
                T { visible: win.d.nets.length === 0; x: 18; height: 52; verticalAlignment: Text.AlignVCenter; text: Ui.t("Nessuna rete trovata"); color: Ui.muted }
                Repeater {
                    model: win.d.nets
                    Column {
                        id: net
                        required property var modelData
                        required property int index
                        readonly property bool asking: rc.open === modelData.ssid
                        function join() {
                            if (modelData.active) return;
                            if (modelData.firm && !modelData.saved) { Sys.openWith("nm-connection-editor", ""); return; }
                            if (modelData.secure && !modelData.saved) { rc.open = asking ? "" : modelData.ssid; if (asking) pw.input.forceActiveFocus(); return; }
                            win.act("connect", [modelData.ssid, ""], Ui.t("Mi collego…"), modelData.ssid);
                        }
                        function send() { if (pw.text.length < 8) return; const t = pw.text; pw.text = ""; rc.open = ""; win.act("connect", [modelData.ssid, t], Ui.t("Mi collego…"), modelData.ssid); }
                        width: parent.width
                        Line {
                            first: net.index === 0; icon: "wifi"; strong: net.modelData.active; press: !net.modelData.active; title: net.modelData.ssid
                            sub: win.target === net.modelData.ssid ? Ui.t("Mi collego…") : net.modelData.active ? Ui.t("Collegato") : net.modelData.saved ? Ui.t("Salvata") : ""
                            onClicked: net.join()
                            Ic { visible: net.modelData.secure; name: "lock"; size: 15; color: Ui.subtle; anchors.verticalCenter: parent.verticalCenter }
                            // tacche del segnale
                            Row { spacing: 2; anchors.verticalCenter: parent.verticalCenter; Repeater { model: 4; Rectangle { required property int index; width: 4; height: 5 + index * 3; radius: 2; anchors.bottom: parent ? parent.bottom : undefined; color: net.modelData.signal > index * 25 ? Ui.accent : Ui.line } } }
                            IconBtn { visible: net.modelData.saved; icon: "list"; tip: Ui.t("Altro"); onClicked: { const p = mapToItem(menu, 0, 38); menu.show(p.x - 190, p.y, (net.modelData.active ? [[Ui.t("Scollega"), "close", () => win.act("off", [net.modelData.ssid])]] : [[Ui.t("Collega"), "check", () => net.join()]]).concat([[Ui.t("Dimentica questa rete"), "trash", () => ask.show(Ui.t("Dimenticare «%1»?", net.modelData.ssid), Ui.t("Per tornare a usarla dovrai riscrivere la password."), Ui.t("Dimentica"), null, () => win.act("forget", [net.modelData.ssid]), true), true]])); } }
                        }
                        Item {
                            visible: net.asking; width: parent.width; height: visible ? 56 : 0
                            Field { id: pw; x: 54; width: parent.width - 54 - 126; hint: Ui.t("Password della rete"); input.echoMode: TextInput.Password; onAccepted: net.send(); onEscaped: rc.open = "" }
                            Btn { anchors.right: parent.right; anchors.rightMargin: 16; text: Ui.t("Collega"); main: true; enabled: pw.text.length >= 8; onClicked: net.send() }
                        }
                    }
                }
            }
            Row { spacing: 8
                Btn { visible: win.d.wifi && win.d.on; text: Ui.t("Cerca di nuovo"); icon: "refresh"; enabled: win.busy === ""; onClicked: win.act("scan", [], Ui.t("Cerco le reti…")) }
                Btn { text: Ui.t("Opzioni avanzate"); onClicked: Sys.openWith("nm-connection-editor", "") } }
        }
    }

    // ── Bluetooth ──
    Component {
        id: bluetooth
        Column {
            width: parent ? parent.width : 0; spacing: 20
            function pic(i) { return /headset|headphone|audio/.test(i) ? "headset" : /mouse|tablet/.test(i) ? "mouse" : /keyboard/.test(i) ? "keys" : "bt"; }
            id: bc
            Group { Line { first: true; icon: "bt"; strong: win.d.on; title: "Bluetooth"; sub: !win.d.has ? Ui.t("Questo computer non ha il Bluetooth") : win.d.on ? Ui.t("Acceso") : Ui.t("Spento")
                Toggle { enabled: win.d.has; on: win.d.on; onToggled: w => { win.patch({ on: w }); win.act("power", [w], w ? Ui.t("Accendo…") : Ui.t("Spengo…")); } } } }
            Group {
                visible: win.d.on && win.d.mine.length > 0; title: Ui.t("I tuoi dispositivi")
                Repeater { model: win.d.mine
                    Line { id: bd; required property var modelData; required property int index; first: index === 0; icon: bc.pic(modelData.icon); strong: modelData.live; title: modelData.name
                        sub: win.target === modelData.mac ? Ui.t("Un momento…") : (modelData.live ? Ui.t("Collegato") : Ui.t("Non collegato")) + (modelData.battery >= 0 ? " · " + Ui.t("batteria %1", modelData.battery + "%") : "")
                        Btn { text: bd.modelData.live ? Ui.t("Scollega") : Ui.t("Collega"); enabled: win.busy === ""; onClicked: win.act(bd.modelData.live ? "disconnect" : "connect", [bd.modelData.mac], Ui.t("Un momento…"), bd.modelData.mac) }
                        IconBtn { icon: "trash"; tip: Ui.t("Rimuovi"); onClicked: ask.show(Ui.t("Rimuovere «%1»?", bd.modelData.name), Ui.t("Per usarlo di nuovo dovrai abbinarlo da capo."), Ui.t("Rimuovi"), null, () => win.act("remove", [bd.modelData.mac]), true) } } }
            }
            Group {
                visible: win.d.on; title: Ui.t("Nelle vicinanze"); note: Ui.t("Metti cuffie, mouse o tastiera in modalità abbinamento, poi premi Cerca.")
                T { visible: win.d.near.length === 0; x: 18; height: 52; verticalAlignment: Text.AlignVCenter; text: Ui.t("Ancora niente"); color: Ui.muted }
                Repeater { model: win.d.near
                    Line { id: bn; required property var modelData; required property int index; first: index === 0; icon: "bt"; title: modelData.name; sub: win.target === modelData.mac ? Ui.t("Abbino…") : ""
                        Btn { text: Ui.t("Abbina"); enabled: win.busy === ""; onClicked: win.act("pair", [bn.modelData.mac], Ui.t("Abbino…"), bn.modelData.mac) } } }
            }
            Row { visible: win.d.on; spacing: 8
                Btn { text: Ui.t("Cerca"); icon: "search"; main: true; enabled: win.busy === ""; onClicked: win.act("scan", [], Ui.t("Cerco per 9 secondi…")) }
                Btn { text: Ui.t("Altri modi"); onClicked: Sys.openWith("blueman-manager", "") } }
        }
    }

    // ── audio ──
    component Sound: Group {
        id: sg
        property var list: []
        property string glyph
        readonly property var cur: list.find(x => x.on) || null
        T { visible: sg.list.length === 0; x: 18; height: 52; verticalAlignment: Text.AlignVCenter; text: Ui.t("Niente di collegato"); color: Ui.muted }
        Line { visible: sg.cur !== null; height: visible ? 58 : 0; first: true; title: Ui.t("Volume")
            IconBtn { icon: sg.cur && sg.cur.mute ? "mute" : sg.glyph; tip: sg.cur && sg.cur.mute ? Ui.t("Riattiva") : Ui.t("Togli il suono"); on: !!sg.cur && sg.cur.mute; onClicked: win.act("mute", [sg.cur.id, !sg.cur.mute]) }
            Bar { width: 250; anchors.verticalCenter: parent.verticalCenter; value: sg.cur ? sg.cur.vol : 0; opacity: sg.cur && sg.cur.mute ? 0.45 : 1; onMoved: v => { vt.v = v; if (!vt.running) vt.start(); } onReleased: v => { vt.stop(); win.act("vol", [sg.cur.id, v]); if (sg.glyph === "sound") Sys.openWith("orbita-suono", "volume"); }
                Timer { id: vt; property real v; interval: 60; onTriggered: Set.act("audio", "vol", [sg.cur.id, v]) } }
            T { width: 40; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: sg.cur ? Math.round(sg.cur.vol * 100) + "%" : ""; color: Ui.muted; font.pixelSize: 13 } }
        Repeater { model: sg.list
            Line { id: sl; required property var modelData; icon: sg.glyph; strong: modelData.on; press: !modelData.on; title: modelData.name; onClicked: win.act("use", [modelData.id]); Ic { visible: sl.modelData.on; name: "check"; color: Ui.accent; size: 20 } } }
    }
    Component {
        id: audio
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Sound { title: Ui.t("Da dove esce il suono"); glyph: "sound"; list: win.d.out }
            Sound { title: Ui.t("Microfono"); glyph: "mic"; list: win.d["in"] }
            Row { spacing: 8
                Btn { text: Ui.t("Prova il suono"); icon: "play"; onClicked: Sys.openWith("orbita-suono", "notifica") }
                Btn { text: Ui.t("Volume di ogni app"); onClicked: Sys.openWith("pavucontrol", "") } }
        }
    }

    // ── schermo ──
    Component {
        id: schermo
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Group { visible: win.d.light >= 0; Line { first: true; icon: "sun"; title: Ui.t("Luminosità"); Bar { width: 260; from: 0.02; value: win.d.light; onMoved: v => { lt.v = v; if (!lt.running) lt.start(); } Timer { id: lt; property real v; interval: 60; onTriggered: Set.act("schermo", "light", [v]) } } } }
            Repeater {
                model: win.d.screens
                Group {
                    id: sc
                    required property var modelData
                    readonly property var now: ({ w: modelData.w, h: modelData.h, hz: modelData.hz, scale: modelData.scale, turn: modelData.turn })
                    readonly property var mode: modelData.modes.find(m => m.w === modelData.w && m.h === modelData.h) || modelData.modes[0]
                    function set(o) { const n = Object.assign({}, now, o); keep.old = [modelData.id, now]; keep.neu = [modelData.id, n]; win.act("try", [modelData.id, n], Ui.t("Provo…")); }
                    function near(l, v) { return l.reduce((a, b) => Math.abs(b - v) < Math.abs(a - v) ? b : a, l[0]); }
                    title: modelData.name
                    note: Ui.t("Lo spazio di lavoro è di %1 punti.", Math.round(modelData.w / modelData.scale) + " × " + Math.round(modelData.h / modelData.scale))
                    Line { first: true; title: Ui.t("Risoluzione"); Pick { menu: menu; blank: sc.modelData.w + " × " + sc.modelData.h; value: sc.modelData.w + "x" + sc.modelData.h; options: sc.modelData.modes.map((m, i) => [m.w + "x" + m.h, m.w + " × " + m.h + (i === 0 ? " " + Ui.t("(migliore)") : "")])
                        onPicked: v => { const m = sc.modelData.modes.find(x => x.w + "x" + x.h === v); if (m && v !== value) sc.set({ w: m.w, h: m.h, hz: m.hz[0], scale: sc.near(m.scales, sc.modelData.scale) }); } } }
                    Line { title: Ui.t("Grandezza di scritte e finestre"); Pick { menu: menu; value: sc.near(sc.mode.scales, sc.modelData.scale); options: sc.mode.scales.map(s => [s, Math.round(s * 100) + "%"]); onPicked: v => { if (v !== value) sc.set({ scale: v }); } } }
                    Line { visible: sc.mode.hz.length > 1; height: visible ? 52 : 0; title: Ui.t("Frequenza"); Pick { menu: menu; value: sc.near(sc.mode.hz, sc.modelData.hz); options: sc.mode.hz.map(z => [z, Math.round(z) + " Hz"]); onPicked: v => { if (v !== value) sc.set({ hz: v }); } } }
                    Line { title: Ui.t("Rotazione"); Pick { menu: menu; value: sc.modelData.turn; options: [[0, Ui.t("Normale")], [1, Ui.t("90 gradi")], [2, Ui.t("Capovolto")], [3, Ui.t("270 gradi")]]; onPicked: v => { if (v !== value) sc.set({ turn: v }); } } }
                }
            }
        }
    }

    // ── aspetto ──
    component RoundPic: Item {                      // immagine che riempie, con gli angoli tondi
        id: rp
        property alias source: rpi.source
        visible: String(source) !== ""
        Image { id: rpi; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 480; visible: false; layer.enabled: true }
        Rectangle { id: rpm; anchors.fill: parent; radius: 14; visible: false; layer.enabled: true }
        MultiEffect { anchors.fill: parent; source: rpi; maskEnabled: true; maskSource: rpm; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    }
    component Mini: Item {                          // la scrivania in piccolo, chiara o scura
        id: mn
        property bool night: false
        property bool empty: false
        clip: true
        Rectangle { anchors.fill: parent; radius: 14; gradient: Gradient { GradientStop { position: 0; color: mn.night ? "#0A1330" : "#EAF2FB" } GradientStop { position: 0.8; color: mn.night ? "#1A3270" : "#C3DBF5" } } }
        Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: Qt.rgba(1, 1, 1, 0.7); strokeWidth: 1.2; fillColor: "transparent"; PathAngleArc { centerX: mn.width / 2; centerY: mn.height * 1.75; radiusX: mn.width * 0.95; radiusY: radiusX; startAngle: -140; sweepAngle: 100 } }
            ShapePath { strokeColor: "transparent"; startX: 0; startY: mn.height * 0.74
                fillGradient: LinearGradient { y1: mn.height * 0.55; y2: mn.height; GradientStop { position: 0; color: mn.night ? "#2B6FE0" : "#4AA8FF" } GradientStop { position: 1; color: mn.night ? "#0B2766" : "#1449C9" } }
                PathArc { x: mn.width; y: mn.height * 0.74; radiusX: mn.width; radiusY: mn.width }
                PathLine { x: mn.width; y: mn.height - 14 } PathArc { x: mn.width - 14; y: mn.height; radiusX: 14; radiusY: 14 }
                PathLine { x: 14; y: mn.height } PathArc { x: 0; y: mn.height - 14; radiusX: 14; radiusY: 14 } } }
        Rectangle { visible: !mn.empty; x: parent.width * 0.16; y: parent.height * 0.2; width: parent.width * 0.42; height: parent.height * 0.38; radius: 7; color: mn.night ? "#1E2634" : "white"; Row { x: 6; y: 6; spacing: 3; Repeater { model: ["#FF5D62", "#FFAE34", "#3D86FF"]; Rectangle { required property string modelData; width: 5; height: 5; radius: 3; color: modelData } } } }
    }
    Component {
        id: aspetto
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Group {
                title: Ui.t("Tema")
                Item { width: parent.width; height: 158
                    Row { x: 16; y: 16; spacing: 14
                        Repeater { model: [["auto", Ui.t("Automatico")], ["chiaro", Ui.t("Chiaro")], ["scuro", Ui.t("Scuro")]]
                            Column { id: th; required property var modelData; readonly property bool on: win.d.tema === modelData[0]; spacing: 9
                                Rectangle { width: (body.width - 60) / 3; height: 98; radius: 18; color: "transparent"; border.width: th.on ? 3 : 0; border.color: Ui.accent
                                    Mini { anchors.fill: parent; anchors.margins: 5; night: th.modelData[0] === "scuro" }
                                    Item { visible: th.modelData[0] === "auto"; x: parent.width / 2; y: 5; width: parent.width / 2 - 5; height: parent.height - 10; clip: true; Mini { x: -parent.width; width: parent.width * 2; height: parent.height; night: true } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ tema: th.modelData[0] }); win.act("tema", [th.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: th.modelData[1]; font.pixelSize: 13; font.weight: th.on ? Font.Bold : Font.Medium } } } } }
            }
            Group { title: Ui.t("Sfondo"); note: Ui.t("Ognuno ha la versione di giorno e quella di notte: cambia insieme al tema.")
                Item { width: parent.width; height: walls.height + 32
                    Grid { id: walls; x: 16; y: 16; columns: 3; spacing: 14
                        Repeater { model: [["orbita", Ui.t("Orbita animata")], ["segno", Ui.t("Logo")], ["orbite", Ui.t("Orbite")], ["anelli", Ui.t("Anelli")], ["alba", Ui.t("Alba")], ["mia", Ui.t("Una tua foto")]]
                            Column { id: wl; required property var modelData; readonly property string w: String(win.d.sfondo || "orbita"); readonly property bool mine: modelData[0] === "mia"; readonly property bool on: mine ? w.startsWith("mia:") : w === modelData[0]; spacing: 8
                                Rectangle { width: (body.width - 60) / 3; height: width * 0.6; radius: 18; color: "transparent"; border.width: wl.on ? 3 : 0; border.color: Ui.accent
                                    Item { anchors.fill: parent; anchors.margins: 5
                                        Mini { anchors.fill: parent; visible: wl.modelData[0] === "orbita"; night: Ui.dark; empty: true }
                                        Rectangle { visible: wl.mine && !wl.on; anchors.fill: parent; radius: 14; color: Ui.hover; Ic { anchors.centerIn: parent; name: "plus"; size: 28; color: Ui.accent } }
                                        RoundPic { anchors.fill: parent; source: wl.mine ? (wl.on ? Sys.url(wl.w.slice(4)) : "") : wl.modelData[0] === "orbita" ? "" : Sys.url("/usr/share/backgrounds/orbita/" + wl.modelData[0] + (Ui.dark ? "-notte.jpg" : "-giorno.jpg")) } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { if (wl.mine) return wallPick.open(); win.patch({ sfondo: wl.modelData[0] }); win.act("sfondo", [wl.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: wl.modelData[1]; font.pixelSize: 13; font.weight: wl.on ? Font.Bold : Font.Medium } } } } }
            }
            FileDialog { id: wallPick; title: Ui.t("Scegli una foto"); nameFilters: [Ui.t("Immagini (*.jpg *.jpeg *.png *.webp *.JPG *.JPEG *.PNG)")]; onAccepted: win.act("foto", [Sys.path(String(selectedFile))]) }
            Group { title: Ui.t("Cursore")
                Item { width: parent.width; height: curs.height + 32
                    Row { id: curs; x: 16; y: 16; spacing: 14
                        Repeater { model: [["blu", Ui.t("Blu")], ["notte", Ui.t("Notte")], ["bianco", Ui.t("Bianco")]]
                            Column { id: cu; required property var modelData; readonly property bool on: (win.d.cursore || "blu") === modelData[0]; spacing: 9
                                Rectangle { width: (body.width - 60) / 3; height: 98; radius: 18; color: "transparent"; border.width: cu.on ? 3 : 0; border.color: Ui.accent
                                    Rectangle { anchors.fill: parent; anchors.margins: 5; radius: 14; color: Ui.hover
                                        Row { anchors.centerIn: parent; spacing: 12; Repeater { model: ["default", "pointer"]; Image { required property string modelData; width: 46; height: 46; sourceSize: Qt.size(138, 138); smooth: true; mipmap: true; source: Sys.url("/usr/share/orbita/cursori/" + cu.modelData[0] + "-" + modelData + ".png") } } } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ cursore: cu.modelData[0] }); win.act("cursore", [cu.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: cu.modelData[1]; font.pixelSize: 13; font.weight: cu.on ? Font.Bold : Font.Medium } } } } }
                Line { icon: "mouse"; title: Ui.t("Grandezza")
                    Repeater { model: [["24", Ui.t("Normale")], ["32", Ui.t("Grande")], ["48", Ui.t("Enorme")]]
                        Btn { required property var modelData; text: modelData[1]; main: (win.d.misura || "24") === modelData[0]; onClicked: { win.patch({ misura: modelData[0] }); win.act("misura", [modelData[0]]); } } } }
            }
            Group { note: Ui.t("Automatico: chiaro di giorno, scuro dal tramonto all'alba.")
                Line { first: true; icon: "brush"; title: Ui.t("Colore"); sub: Ui.t("Pulsanti, scelte e bordi delle finestre")
                    Repeater { model: [["blu", "#1F7CF0"], ["viola", "#7652F0"], ["verde", "#14995A"], ["arancio", "#EA6A0C"], ["rosa", "#DB3F78"], ["grafite", "#3B4658"]]
                        Rectangle { id: ac; required property var modelData; readonly property bool on: win.d.accento === modelData[0]; width: 28; height: 28; radius: 14; color: modelData[1]
                            Ic { visible: ac.on; anchors.centerIn: parent; name: "check"; size: 17; stroke: 2.6; color: "white" }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ accento: ac.modelData[0] }); win.act("accento", [ac.modelData[0]]); } } } } }
                Line { icon: "sound"; title: Ui.t("Suoni di Orbita"); sub: Ui.t("Notifiche, sblocco, cestino, calcolatrice"); Toggle { on: win.d.suoni; onToggled: w => { win.patch({ suoni: w }); win.act("suoni", [w]); } } }
                Line { icon: "grid"; title: Ui.t("Widget della scrivania"); sub: Ui.t("Aggiungi, sposta o togli"); Btn { text: Ui.t("Modifica"); onClicked: { win.act("widgets"); win.showMinimized(); } } }
                Line { icon: "home"; title: Ui.t("App del dock"); sub: Ui.t("Quali tenere nella barra in basso"); Btn { text: Ui.t("Scegli"); onClicked: { win.act("dockScegli"); win.showMinimized(); } } }
                Line { icon: "undo"; title: Ui.t("Riapri le app all'accensione"); sub: Ui.t("Finestre, cartelle e schede dove le avevi lasciate"); Toggle { on: win.d.riapri; onToggled: w => { win.patch({ riapri: w }); win.act("riapri", [w]); } } }
            }
        }
    }

    // ── modalità ──
    Component {
        id: modi
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Group {
                Item { width: parent.width; height: 160
                    Row { x: 12; y: 14; Repeater { model: [["silenzio", Ui.t("Silenzio")], ["lavoro", Ui.t("Lavoro")], ["riposo", Ui.t("Riposo")], ["cinema", Ui.t("Cinema")], ["gioco", Ui.t("Gioco")]]
                        Item { id: md; required property var modelData; readonly property bool on: win.d.modo === modelData[0]; width: (body.width - 24) / 5; height: 132
                            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 104; height: 104; radius: 26; color: "transparent"; border.width: md.on ? 3 : 0; border.color: Ui.accent
                                Mini { anchors.fill: parent; anchors.margins: 5; night: Ui.dark; empty: true }
                                Image { anchors.centerIn: parent; width: 88; height: 88; sourceSize: Qt.size(176, 176); source: Sys.url(win.d.img + "/" + md.modelData[0] + ".png"); scale: mm.containsMouse ? 1.06 : 1; Behavior on scale { NumberAnimation { duration: 140 } } } }
                            T { y: 111; anchors.horizontalCenter: parent.horizontalCenter; text: md.modelData[1]; font.pixelSize: 13; font.weight: md.on ? Font.Bold : Font.Medium }
                            MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const m = md.on ? "" : md.modelData[0]; win.patch({ modo: m }); win.act("set", [m]); } } } } } }
            }
            Group { Line { first: true; icon: "gear"; title: Ui.t("Cosa fa ogni modalità"); sub: Ui.t("Avvisi, tema, luce calda, durata e silenzio di notte"); Btn { text: Ui.t("Apri il pannello"); onClicked: win.act("panel") } } }
        }
    }

    // ── tastiera e mouse ──
    Component {
        id: tastiera
        Column {
            id: tc
            readonly property var langs: [["it,", Ui.t("Italiana")], ["it,mac", Ui.t("Italiana (Mac)")], ["us,", Ui.t("Inglese (Stati Uniti)")], ["us,intl", Ui.t("Inglese internazionale")], ["us,mac", Ui.t("Inglese (Mac)")], ["gb,", Ui.t("Inglese (Regno Unito)")], ["fr,", Ui.t("Francese")], ["de,", Ui.t("Tedesca")], ["es,", Ui.t("Spagnola")], ["pt,", Ui.t("Portoghese")], ["ch,", Ui.t("Svizzera")], ["ro,", Ui.t("Rumena")], ["al,", Ui.t("Albanese")]]
            function set(k, v) { win.patch({ [k]: v }); win.act(k, [v]); }
            width: parent ? parent.width : 0; spacing: 20
            Group { title: Ui.t("Tastiera")
                Line { first: true; icon: "keys"; title: Ui.t("Lingua dei tasti"); Pick { menu: menu; value: win.d.kb_layout + "," + win.d.kb_variant; options: tc.langs; onPicked: v => { const p = v.split(","); win.patch({ kb_layout: p[0], kb_variant: p[1] }); win.act("layout", p); } } }
                Line { title: Ui.t("Prova qui"); Field { width: 260; hint: Ui.t("Scrivi è à ò @ €") } }
                Line { title: Ui.t("Ripetizione dei tasti"); Pick { menu: menu; value: win.d.repeat_rate <= 18 ? 15 : win.d.repeat_rate >= 35 ? 40 : 25; options: [[15, Ui.t("Lenta")], [25, Ui.t("Normale")], [40, Ui.t("Veloce")]]; onPicked: v => tc.set("repeat_rate", v) } } }
            Group { title: Ui.t("Mouse")
                Line { first: true; icon: "mouse"; title: Ui.t("Velocità del puntatore")
                    T { text: Ui.t("Lento"); color: Ui.subtle; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter }
                    Bar { width: 210; from: -1; to: 1; centered: true; value: win.d.sensitivity; onReleased: v => tc.set("sensitivity", Math.abs(v) < 0.06 ? 0 : Math.round(v * 20) / 20) }
                    T { text: Ui.t("Veloce"); color: Ui.subtle; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter } }
                Line { title: Ui.t("Scorrimento naturale"); sub: Ui.t("La pagina segue il dito, come sul telefono"); Toggle { on: win.d.natural_scroll > 0; onToggled: w => tc.set("natural_scroll", w ? 1 : 0) } }
                Line { title: Ui.t("Per mancini"); sub: Ui.t("Scambia il tasto sinistro e il destro"); Toggle { on: win.d.left_handed > 0; onToggled: w => tc.set("left_handed", w ? 1 : 0) } } }
            Group { visible: win.d.touchpad; title: Ui.t("Trackpad")
                Line { first: true; title: Ui.t("Scorrimento naturale"); Toggle { on: win.d["touchpad:natural_scroll"] > 0; onToggled: w => tc.set("touchpad:natural_scroll", w ? 1 : 0) } }
                Line { title: Ui.t("Tocca per fare clic"); Toggle { on: win.d["touchpad:tap-to-click"] > 0; onToggled: w => tc.set("touchpad:tap-to-click", w ? 1 : 0) } } }
        }
    }

    // ── utente ──
    Component {
        id: utente
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Row { spacing: 18
                Rectangle { width: 76; height: 76; radius: 38; gradient: Gradient { GradientStop { position: 0; color: "#4AA8FF" } GradientStop { position: 1; color: "#1449C9" } } T { anchors.centerIn: parent; text: win.d.name.substring(0, 1).toUpperCase(); color: "white"; font.pixelSize: 32; font.weight: Font.Bold } }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    T { text: win.d.name; font.pixelSize: 20; font.weight: Font.Bold }
                    T { text: win.d.user + (win.d.admin ? " · " + Ui.t("amministratore") : ""); color: Ui.muted; font.pixelSize: 13 } } }
            Group { Line { first: true; icon: "user"; title: Ui.t("Come ti chiami"); sub: Ui.t("Orbita ti saluta con questo nome")
                Field { id: nm; width: 190; text: win.d.name; onAccepted: win.act("name", [text]) }
                Btn { text: Ui.t("Salva"); main: true; enabled: nm.text.trim() !== "" && nm.text.trim() !== win.d.name; onClicked: win.act("name", [nm.text]) } } }
            Group { title: Ui.t("Cambia password"); note: Ui.t("È quella che scrivi per sbloccare lo schermo e per installare le cose.")
                Item { width: parent.width; height: 196
                    Column { x: 18; y: 16; spacing: 10; width: parent.width - 36
                        Field { id: p0; width: parent.width; hint: Ui.t("Password attuale"); input.echoMode: TextInput.Password; onAccepted: p1.input.forceActiveFocus() }
                        Field { id: p1; width: parent.width; hint: Ui.t("Password nuova"); input.echoMode: TextInput.Password; onAccepted: p2.input.forceActiveFocus() }
                        Field { id: p2; width: parent.width; hint: Ui.t("Ripeti la password nuova"); input.echoMode: TextInput.Password; onAccepted: if (ok.enabled) ok.clicked() }
                        Item { width: parent.width; height: 36
                            T { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: 12; color: Ui.danger; text: p2.text !== "" && p1.text !== p2.text ? Ui.t("Le due password nuove sono diverse") : "" }
                            Btn { id: ok; anchors.right: parent.right; text: Ui.t("Cambia"); main: true; enabled: p0.text !== "" && p1.text !== "" && p1.text === p2.text && win.busy === ""; onClicked: { const a = [p0.text, p1.text]; p0.text = p1.text = p2.text = ""; win.act("password", a, Ui.t("Cambio la password…")); } } } } } }
        }
    }

    // ── data e ora ──
    Component {
        id: ora
        Column {
            id: oc
            property date now: new Date()
            property bool choosing: false
            Timer { interval: 1000; repeat: true; running: true; onTriggered: oc.now = new Date() }
            width: parent ? parent.width : 0; spacing: 20
            Column { spacing: 2
                T { text: Qt.formatTime(oc.now, "HH:mm"); font.family: Ui.display; font.pixelSize: 54; font.weight: Font.Bold }
                T { text: oc.now.toLocaleDateString(Ui.loc, Locale.LongFormat); color: Ui.muted } }
            Group {
                Line { first: true; icon: "clock"; title: Ui.t("Ora automatica"); sub: Ui.t("La prende da internet"); Toggle { enabled: win.d.can; on: win.d.ntp; onToggled: w => win.act("ntp", [w], Ui.t("Un momento…")) } }
                Line { icon: "home"; title: Ui.t("Fuso orario"); sub: win.d.zone.replace(/_/g, " ").replace("/", ", "); Btn { text: oc.choosing ? Ui.t("Chiudi") : Ui.t("Cambia"); onClicked: { oc.choosing = !oc.choosing; if (oc.choosing) zq.input.forceActiveFocus(); } } }
                Column { visible: oc.choosing; width: parent.width; bottomPadding: 12; spacing: 8
                    Field { id: zq; x: 18; width: parent.width - 36; icon: "search"; hint: Ui.t("Città in inglese, per esempio Rome"); onEscaped: oc.choosing = false }
                    ListView { id: zl; x: 10; width: parent.width - 20; height: 220; clip: true; model: win.d.zones.filter(z => z.toLowerCase().replace(/_/g, " ").includes(zq.text.trim().toLowerCase()))
                        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }
                        delegate: Rectangle { id: zi; required property string modelData; width: zl.width; height: 34; radius: 10; color: zm.containsMouse ? Ui.hover : "transparent"
                            T { x: 12; anchors.verticalCenter: parent.verticalCenter; text: zi.modelData.replace(/_/g, " ").replace("/", ", "); font.pixelSize: 13; font.weight: zi.modelData === win.d.zone ? Font.Bold : Font.Medium }
                            MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; onClicked: { oc.choosing = false; win.act("zone", [zi.modelData], Ui.t("Un momento…")); } } } } }
            }
        }
    }

    // ── questo computer ──
    Component {
        id: computer
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Row { spacing: 8; Btn { text: Ui.t("Cerca aggiornamenti"); main: true; icon: "down"; onClicked: win.act("aggiornamenti") } Btn { text: Ui.t("Backup"); icon: "disk"; onClicked: win.act("backup") } }
            Group { Repeater { model: win.d.rows; Line { id: rw; required property var modelData; required property int index; first: index === 0; height: 44; title: Ui.t(modelData[0]); T { text: rw.modelData[1]; color: Ui.muted; font.pixelSize: 13; width: Math.min(implicitWidth, 400); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter } } } }
        }
    }

    // lo schermo nuovo si tiene solo se si conferma: se non si vede niente, dopo 15 secondi torna com'era
    Rectangle {
        id: keep
        property var old
        property var neu
        property int secs: 15
        function start_() { secs = 15; visible = true; keepKeys.forceActiveFocus(); }
        function back() { if (!visible) return; visible = false; win.act("back", old, Ui.t("Rimetto com'era…")); }
        function hold() { visible = false; win.act("keep", neu); }
        anchors.fill: parent; visible: false; z: 120; color: Qt.rgba(0.01, 0.03, 0.09, 0.5)
        onVisibleChanged: if (!visible) tick.stop(); else tick.start()
        Timer { id: tick; interval: 1000; repeat: true; onTriggered: { keep.secs -= 1; if (keep.secs <= 0) keep.back(); } }
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
        Item { id: keepKeys; Keys.onEscapePressed: keep.back(); Keys.onReturnPressed: keep.hold() }
        Rectangle { anchors.centerIn: parent; width: 380; height: kc.implicitHeight + 44; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
            Column { id: kc; x: 22; y: 22; width: parent.width - 44; spacing: 14
                T { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Tenere questo schermo?"); font.pixelSize: 17; font.weight: Font.Bold }
                T { width: parent.width; wrapMode: Text.Wrap; color: Ui.muted; text: Ui.t("Se non scegli, torna com'era tra %1 s.", keep.secs) }
                Row { anchors.right: parent.right; spacing: 8; Btn { text: Ui.t("Torna com'era"); onClicked: keep.back() } Btn { text: Ui.t("Tieni"); main: true; onClicked: keep.hold() } } } }
    }
    onClosing: if (keep.visible) Set.act("schermo", "back", keep.old)
    Menu { id: menu }
    Ask { id: ask }
}
