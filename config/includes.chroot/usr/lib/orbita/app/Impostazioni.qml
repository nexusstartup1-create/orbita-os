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
        { id: "stampa", name: Ui.t("Stampanti"), og: "f-scritto", k: "stampa stampante stampanti stampare fogli carta inchiostro coda" },
        { id: "schermo", name: Ui.t("Schermo"), og: "monitor", k: "risoluzione luminosità ingrandimento monitor frequenza hertz ruota" },
        null,
        { id: "aspetto", name: Ui.t("Aspetto"), og: "rullo", k: "tema scuro chiaro sfondo foto immagine colore accento widget suoni dock barra riapri app accensione sessione" },
        { id: "blocco", name: Ui.t("Schermata di blocco"), og: "lucchetto", k: "schermata blocco bloccare accesso orario ora orologio data luna grande grandezza sfondo foto password musica batteria personalizza" },
        { id: "modi", name: Ui.t("Modalità"), og: "luna", k: "non disturbare silenzio lavoro riposo cinema gioco notte" },
        { id: "voce", name: "Astro", og: "microfono", k: "astro assistente voce presentazione prompt microfono comandi vocali dettatura parla detta" },
        { id: "accesso", name: Ui.t("Accessibilità"), og: "persona", k: "accessibilità vista contrasto lente ingrandire zoom movimento animazioni lettore schermo voce orca ciechi ipovedenti puntatore grande" },
        { id: "tastiera", name: Ui.t("Tastiera e mouse"), og: "tastiera", k: "lingua layout italiana mac velocità scorrimento trackpad mancino" },
        null,
        { id: "lingua", name: Ui.t("Lingua"), og: "globo", k: "lingua language idioma langue sprache traduzione tastiera" },
        { id: "utente", name: Ui.t("Utente"), og: "chiave", k: "nome password account" },
        { id: "sicurezza", name: Ui.t("Sicurezza"), og: "scudo", k: "sicurezza protezione firewall virus aggiornamenti password docker telefono cifrato ssh scudo" },
        { id: "ora", name: Ui.t("Data e ora"), og: "orologio", k: "fuso orario ora" },
        { id: "cura", name: Ui.t("Qualcosa non va"), og: "officina", k: "problema guasto aiuto ripara non funziona internet audio suono lento spazio pieno disco stampante errore" },
        { id: "computer", name: Ui.t("Questo computer"), og: "chip", k: "ripristino punti tornare indietro versione aggiornamenti backup memoria disco processore informazioni" },
        { id: "crediti", name: Ui.t("Crediti"), og: "bandiera", k: "crediti licenze open source software libero chi" }
    ]
    property string page: "rete"
    property var data_: ({})                       // quello che si sa di ogni pagina
    readonly property var d: data_[page] || null
    function daFare(s) { const n = s.cose.filter(c => c.stato === "bad" || c.stato === "warn").length; return s.voto < 0 ? "" : n === 0 ? Ui.t("Tutto a posto") : n === 1 ? Ui.t("Una cosa da guardare") : Ui.t("%1 cose da guardare", n); }
    property string busy: ""                       // cosa si sta facendo adesso
    property alias menu_: menu                     // le pagine sono componenti: lì dentro "menu" sarebbe la proprietà di Pick, non questo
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
    Timer { interval: win.page === "voce" ? 1000 : 6000; repeat: true; running: win.active && win.busy === "" && ["rete", "bluetooth", "audio", "modi", "voce", "stampa"].includes(win.page) && !keep.visible; onTriggered: Set.load(win.page) }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Shortcut { sequence: "Ctrl+F"; onActivated: q.input.forceActiveFocus() }

    component T: Text { color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; textFormat: Text.PlainText }

    // ── pagine ──
    Item {
        id: side
        width: 264; height: parent.height
        Cielo { x: 10; y: 10; width: parent.width - 20; height: parent.height - 20; radius: Ui.rXl; sdraiato: false; pianeta: win.height > 900 }
        T { x: 28; y: 26; text: Ui.t("Impostazioni"); color: "white"; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
        Field { id: q; x: 20; y: 66; width: parent.width - 40; icon: "search"; hint: Ui.t("Cerca"); onEscaped: text = ""; onAccepted: { const f = win.pages.find(p => p && side.hit(p)); if (f) { win.go(f.id); text = ""; } } }
        function hit(p) { const w = q.text.trim().toLowerCase(); return w === "" || (p.name + " " + p.k).toLowerCase().indexOf(w) >= 0; }
        Flickable { x: 20; y: 114; width: parent.width - 40; height: parent.height - y - 18; contentHeight: elenco.height + 10; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: elenco
            width: parent.width; spacing: 2
            Repeater {
                model: win.pages
                VoceLato {
                    id: pg
                    required property var modelData
                    on: modelData !== null && modelData.id === win.page; oggetto: modelData ? modelData.og : ""; testo: modelData ? modelData.name : ""
                    mano.enabled: !!modelData; onClicked: win.go(modelData.id)
                    visible: modelData ? side.hit(modelData) : q.text === ""
                    width: parent.width; height: modelData ? 38 : 11
                    Rectangle { visible: !pg.modelData; x: 10; y: 5; width: parent.width - 20; height: 1; color: Qt.rgba(1, 1, 1, 0.2) }
                }
            }
        } }
    }

    // ── la pagina scelta ──
    Rectangle { anchors.left: side.right; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.margins: 10; anchors.leftMargin: 0; radius: Ui.rXl; color: Ui.bg; border.width: 1; border.color: Ui.line }
    Flickable {
        id: view
        anchors.left: side.right; anchors.right: parent.right; anchors.rightMargin: 11; y: 11; height: parent.height - 22
        contentHeight: body.implicitHeight + 64; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Scorri { }
        Column {
            id: body
            y: 20; width: Math.min(680, parent.width - 44); anchors.horizontalCenter: parent.horizontalCenter; spacing: 20
            Scena {
                id: scena
                readonly property var pg: win.pages.find(p => p && p.id === win.page) || ({})
                width: parent.width; oggetto: pg.og || ""; titolo: pg.name || ""
                sotto: win.busy !== "" ? win.busy : win.d && win.page === "sicurezza" ? win.daFare(win.d) : win.d && win.page === "cura" ? win.daFare({ voto: 1, cose: win.d.voci }) : win.d && win.page === "computer" ? "Orbita · " + Ui.t("Versione %1", win.d.version) : ""
            }
            Rectangle {
                visible: win.note !== ""; width: parent.width; height: nt.implicitHeight + 24; radius: Ui.rM
                color: Ui.alpha(win.noteBad ? Ui.danger : Ui.accent, 0.13)
                T { id: nt; x: 16; y: 12; width: parent.width - 32; wrapMode: Text.Wrap; text: win.note; font.weight: Font.DemiBold; font.pixelSize: Ui.tVoce }
            }
            Loader { width: parent.width; active: win.d !== null; sourceComponent: ({ rete: rete, bluetooth: bluetooth, audio: audio, schermo: schermo, aspetto: aspetto, blocco: blocco, accesso: accesso, modi: modi, tastiera: tastiera, lingua: lingua, utente: utente, ora: ora, voce: voce, sicurezza: sicurezza, cura: cura, stampa: stampa, crediti: crediti, computer: computer })[win.page] }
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
                    Rectangle { x: 20; anchors.verticalCenter: parent.verticalCenter; width: 52; height: 52; radius: Ui.rL; color: Ui.accent; Ic { anchors.centerIn: parent; name: "globe"; size: 28; color: "white" } }
                    Column { x: 88; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                        T { text: lg.questa[1]; font.family: Ui.display; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
                        T { width: parent.width; elide: Text.ElideRight; text: Ui.data(new Date(), "d MMMM") + " · " + Number(1234567.89).toLocaleString(Ui.loc, "f", 2); color: Ui.muted; font.pixelSize: Ui.tVoce } } }
            }
            Field { id: cl; width: parent.width; implicitHeight: Ui.hGrande; radius: height / 2; icon: "search"; hint: Ui.t("Cerca una lingua") }
            Group {
                note: Ui.t("Le app aperte cambiano subito. Quelle che non fanno parte di Orbita cambiano al prossimo accesso.")
                ListView {
                    id: ll
                    width: parent.width; height: Math.min(contentHeight, Math.max(260, win.height - 380)); clip: true; model: lg.trovate; boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: Scorri { }
                    delegate: Line {
                        required property var modelData
                        required property int index
                        width: ll.width; first: index === 0; press: true; title: modelData[1]; strong: modelData[0] === Sys.lingua
                        onClicked: win.act("scegli", [modelData[0]], Ui.t("Cambio lingua…"))
                        T { anchors.verticalCenter: parent.verticalCenter; text: modelData[6] + (modelData[5] === 2 ? "" : modelData[5] === 1 ? " · partly in English" : " · Interface in English"); color: Ui.subtle; font.pixelSize: Ui.tNota }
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
            property bool altro: false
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
                            if (modelData.firm && !modelData.saved) { rc.open = asking ? "" : modelData.ssid; return; }
                            if (modelData.secure && !modelData.saved) { rc.open = asking ? "" : modelData.ssid; if (asking) pw.input.forceActiveFocus(); return; }
                            win.act("connect", [modelData.ssid, ""], Ui.t("Mi collego…"), modelData.ssid);
                        }
                        function sendFirm() { if (chi.text.trim() === "" || pw2.text === "") return; const a = [modelData.ssid, chi.text.trim(), pw2.text]; pw2.text = ""; rc.open = ""; win.act("azienda", a, Ui.t("Mi collego…"), modelData.ssid); }
                        function send() { if (pw.text.length < 8) return; const t = pw.text; pw.text = ""; rc.open = ""; win.act("connect", [modelData.ssid, t], Ui.t("Mi collego…"), modelData.ssid); }
                        width: parent.width
                        Line {
                            first: net.index === 0; icon: "wifi"; strong: net.modelData.active; press: !net.modelData.active; title: net.modelData.ssid
                            sub: win.target === net.modelData.ssid ? Ui.t("Mi collego…") : net.modelData.active ? Ui.t("Collegato") : net.modelData.saved ? Ui.t("Salvata") : ""
                            onClicked: net.join()
                            Ic { visible: net.modelData.secure; name: "lock"; size: 15; color: Ui.subtle; anchors.verticalCenter: parent.verticalCenter }
                            // tacche del segnale
                            Row { spacing: 2; anchors.verticalCenter: parent.verticalCenter; Repeater { model: 4; Rectangle { required property int index; width: 4; height: 5 + index * 3; radius: width / 2; anchors.bottom: parent ? parent.bottom : undefined; color: net.modelData.signal > index * 25 ? Ui.accent : Ui.line } } }
                            IconBtn { visible: net.modelData.saved; icon: "list"; tip: Ui.t("Altro"); onClicked: { const p = mapToItem(menu, 0, 38); menu.show(p.x - 190, p.y, (net.modelData.active ? [[Ui.t("Scollega"), "close", () => win.act("off", [net.modelData.ssid])]] : [[Ui.t("Collega"), "check", () => net.join()]]).concat([[Ui.t("Dimentica questa rete"), "trash", () => ask.show(Ui.t("Dimenticare «%1»?", net.modelData.ssid), Ui.t("Per tornare a usarla dovrai riscrivere la password."), Ui.t("Dimentica"), null, () => win.act("forget", [net.modelData.ssid]), true), true]])); } }
                        }
                        Column {                 // rete di un'azienda o di una scuola: nome e password della persona
                            visible: net.asking && net.modelData.firm; width: parent.width; spacing: 8; bottomPadding: 14; topPadding: 2
                            Field { id: chi; x: 58; width: parent.width - 74; hint: Ui.t("Il tuo nome utente") }
                            Item { x: 58; width: parent.width - 74; height: 36
                                Field { id: pw2; width: parent.width - 110; hint: Ui.t("La tua password"); input.echoMode: TextInput.Password; onAccepted: net.sendFirm() }
                                Btn { anchors.right: parent.right; text: Ui.t("Collega"); main: true; enabled: chi.text.trim() !== "" && pw2.text !== ""; onClicked: net.sendFirm() } }
                        }
                        Item {
                            visible: net.asking && !net.modelData.firm; width: parent.width; height: visible ? 56 : 0
                            Field { id: pw; x: 54; width: parent.width - 54 - 126; hint: Ui.t("Password della rete"); input.echoMode: TextInput.Password; onAccepted: net.send(); onEscaped: rc.open = "" }
                            Btn { anchors.right: parent.right; anchors.rightMargin: 16; text: Ui.t("Collega"); main: true; enabled: pw.text.length >= 8; onClicked: net.send() }
                        }
                    }
                }
            }
            Row { spacing: 8
                Btn { visible: win.d.wifi && win.d.on; text: Ui.t("Cerca di nuovo"); icon: "refresh"; enabled: win.busy === ""; onClicked: win.act("scan", [], Ui.t("Cerco le reti…")) }
                Btn { text: rc.altro ? Ui.t("Meno opzioni") : Ui.t("Altre opzioni"); icon: "gear"; onClicked: rc.altro = !rc.altro } }
            // una VPN si vede sempre, se c'è
            Group {
                visible: rc.altro || (win.d.vpn || []).length > 0; title: "VPN"; note: rc.altro ? Ui.t("Il file te lo dà chi ti offre la VPN: finisce con .conf o .ovpn.") : ""
                Repeater { model: win.d.vpn || []
                    Line { id: vp; required property var modelData; required property int index; first: index === 0; icon: "vpn"; strong: modelData.on; title: modelData.name; sub: win.target === modelData.uuid ? Ui.t("Un momento…") : modelData.on ? Ui.t("Accesa") : Ui.t("Spenta")
                        IconBtn { icon: "trash"; tip: Ui.t("Togli"); onClicked: ask.show(Ui.t("Togliere «%1»?", vp.modelData.name), "", Ui.t("Togli"), null, () => win.act("vpn-via", [vp.modelData.uuid]), true) }
                        Toggle { on: vp.modelData.on; anchors.verticalCenter: parent.verticalCenter; onToggled: w => win.act("vpn", [vp.modelData.uuid, w], Ui.t("Un momento…"), vp.modelData.uuid) } } }
                Line { visible: rc.altro; height: visible ? 52 : 0; first: !(win.d.vpn || []).length; icon: "plus"; press: true; title: Ui.t("Aggiungi una VPN da un file"); onClicked: scegliVpn.open() }
            }
            Group {
                id: ind
                readonly property var k: win.d.con || ({})
                property bool auto_: true
                visible: rc.altro && !!k.uuid; title: Ui.t("Indirizzo di «%1»", k.name || "")
                function prendi() { auto_ = k.auto !== false; fip.text = k.ip || ""; fgw.text = k.gw || ""; fdns.text = k.dns || ""; }
                onVisibleChanged: if (visible) prendi()
                Line { first: true; icon: "globe"; title: Ui.t("Automatico"); sub: Ui.t("Lo decide il router: quasi sempre va bene così"); Toggle { on: ind.auto_; anchors.verticalCenter: parent.verticalCenter; onToggled: w => ind.auto_ = w } }
                Line { visible: !ind.auto_; height: visible ? 52 : 0; title: Ui.t("Indirizzo"); Field { id: fip; width: 230; hint: "192.168.1.20" } }
                Line { visible: !ind.auto_; height: visible ? 52 : 0; title: Ui.t("Router"); Field { id: fgw; width: 230; hint: "192.168.1.1" } }
                Line { title: "DNS"; Field { id: fdns; width: 230; hint: ind.auto_ ? Ui.t("Automatico") : "1.1.1.1" } }
                Line { title: ""; Btn { main: true; text: Ui.t("Salva"); enabled: win.busy === ""; onClicked: win.act("indirizzo", [ind.k.uuid, ind.auto_, fip.text, fgw.text, fdns.text], Ui.t("Provo…")) } }
            }
            Group {
                visible: rc.altro && win.d.wifi && win.d.on; title: Ui.t("Rete nascosta"); note: Ui.t("Una rete che non mostra il suo nome: scrivilo uguale, maiuscole comprese.")
                Line { first: true; icon: "eye"; title: Ui.t("Nome"); Field { id: nn; width: 230 } }
                Line { icon: "lock"; title: Ui.t("Password"); Field { id: np; width: 230; input.echoMode: TextInput.Password } }
                Line { title: ""; Btn { main: true; text: Ui.t("Collega"); enabled: nn.text.trim() !== "" && win.busy === ""; onClicked: { const a = [nn.text, np.text]; np.text = ""; win.act("nascosta", a, Ui.t("Mi collego…")); } } }
            }
            FileDialog { id: scegliVpn; title: Ui.t("Scegli il file della VPN"); nameFilters: ["VPN (*.conf *.ovpn)"]; onAccepted: win.act("vpn-file", [Sys.path(String(selectedFile))], Ui.t("Un momento…")) }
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
                        IconBtn { icon: "trash"; tip: Ui.t("Togli"); onClicked: ask.show(Ui.t("Togliere «%1»?", bd.modelData.name), Ui.t("Per usarlo di nuovo dovrai abbinarlo da capo."), Ui.t("Togli"), null, () => win.act("remove", [bd.modelData.mac]), true) } } }
            }
            Group {
                visible: win.d.on; title: Ui.t("Nelle vicinanze"); note: Ui.t("Metti cuffie, mouse o tastiera in modalità abbinamento, poi premi Cerca.")
                T { visible: win.d.near.length === 0; x: 18; height: 52; verticalAlignment: Text.AlignVCenter; text: Ui.t("Ancora niente"); color: Ui.muted }
                Repeater { model: win.d.near
                    Line { id: bn; required property var modelData; required property int index; first: index === 0; icon: "bt"; title: modelData.name; sub: win.target === modelData.mac ? Ui.t("Abbino…") : ""
                        Btn { text: Ui.t("Abbina"); enabled: win.busy === ""; onClicked: win.act("pair", [bn.modelData.mac], Ui.t("Abbino…"), bn.modelData.mac) } } }
            }
            Row { visible: win.d.on; spacing: 8
                Btn { text: Ui.t("Cerca"); icon: "search"; main: true; enabled: win.busy === ""; onClicked: win.act("scan", [], Ui.t("Cerco per 9 secondi…")) } }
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
            T { width: 40; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: sg.cur ? Math.round(sg.cur.vol * 100) + "%" : ""; color: Ui.muted; font.pixelSize: Ui.tVoce } }
        Repeater { model: sg.list
            Line { id: sl; required property var modelData; icon: sg.glyph; strong: modelData.on; press: !modelData.on; title: modelData.name; onClicked: win.act("use", [modelData.id]); Ic { visible: sl.modelData.on; name: "check"; color: Ui.accent; size: 20 } } }
    }
    Component {
        id: audio
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Sound { title: Ui.t("Da dove esce il suono"); glyph: "sound"; list: win.d.out }
            Sound { title: Ui.t("Microfono"); glyph: "mic"; list: win.d["in"] }
            Group {
                visible: (win.d.app || []).length > 0; title: Ui.t("Volume di ogni app")
                Repeater { model: win.d.app || []
                    Line { id: va; required property var modelData; required property int index; first: index === 0; title: modelData.name; height: 58
                        IconBtn { icon: va.modelData.mute ? "mute" : "sound"; on: va.modelData.mute; tip: va.modelData.mute ? Ui.t("Riattiva") : Ui.t("Togli il suono"); onClicked: win.act("mute", [va.modelData.id, !va.modelData.mute]) }
                        Bar { width: 250; anchors.verticalCenter: parent.verticalCenter; value: va.modelData.vol; opacity: va.modelData.mute ? 0.45 : 1; onMoved: v => { vq.v = v; if (!vq.running) vq.start(); } onReleased: v => { vq.stop(); win.act("vol", [va.modelData.id, v]); }
                            Timer { id: vq; property real v; interval: 60; onTriggered: Set.act("audio", "vol", [va.modelData.id, v]) } }
                        T { width: 40; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; text: Math.round(va.modelData.vol * 100) + "%"; color: Ui.muted; font.pixelSize: Ui.tVoce } } }
            }
            Group {
                visible: (win.d.schede || []).length > 0; title: Ui.t("Come lavora l'audio"); note: Ui.t("Se da un'uscita non si sente niente, prova un altro modo.")
                Repeater { model: win.d.schede || []
                    Line { id: sk; required property var modelData; required property int index; first: index === 0; title: modelData.name; Pick { menu: win.menu_; value: sk.modelData.ora; options: sk.modelData.modi; onPicked: v => { if (v !== value) win.act("modo", [sk.modelData.id, v]); } } } }
            }
            Btn { text: Ui.t("Prova il suono"); icon: "play"; onClicked: Sys.openWith("orbita-suono", "notifica") }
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
                    Line { first: true; title: Ui.t("Risoluzione"); Pick { menu: win.menu_; blank: sc.modelData.w + " × " + sc.modelData.h; value: sc.modelData.w + "x" + sc.modelData.h; options: sc.modelData.modes.map((m, i) => [m.w + "x" + m.h, m.w + " × " + m.h + (i === 0 ? " " + Ui.t("(migliore)") : "")])
                        onPicked: v => { const m = sc.modelData.modes.find(x => x.w + "x" + x.h === v); if (m && v !== value) sc.set({ w: m.w, h: m.h, hz: m.hz[0], scale: sc.near(m.scales, sc.modelData.scale) }); } } }
                    Line { title: Ui.t("Grandezza di scritte e finestre"); Pick { menu: win.menu_; value: sc.near(sc.mode.scales, sc.modelData.scale); options: sc.mode.scales.map(s => [s, Math.round(s * 100) + "%"]); onPicked: v => { if (v !== value) sc.set({ scale: v }); } } }
                    Line { visible: sc.mode.hz.length > 1; height: visible ? 52 : 0; title: Ui.t("Frequenza"); Pick { menu: win.menu_; value: sc.near(sc.mode.hz, sc.modelData.hz); options: sc.mode.hz.map(z => [z, Math.round(z) + " Hz"]); onPicked: v => { if (v !== value) sc.set({ hz: v }); } } }
                    Line { title: Ui.t("Rotazione"); Pick { menu: win.menu_; value: sc.modelData.turn; options: [[0, Ui.t("Normale")], [1, Ui.t("90 gradi")], [2, Ui.t("Capovolto")], [3, Ui.t("270 gradi")]]; onPicked: v => { if (v !== value) sc.set({ turn: v }); } } }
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
        Rectangle { id: rpm; anchors.fill: parent; radius: Ui.rM; visible: false; layer.enabled: true }
        MultiEffect { anchors.fill: parent; source: rpi; maskEnabled: true; maskSource: rpm; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    }
    component Mini: Item {                          // la scrivania in piccolo, chiara o scura
        id: mn
        property bool night: false
        property bool empty: false
        clip: true
        Rectangle { anchors.fill: parent; radius: Ui.rM; gradient: Gradient { GradientStop { position: 0; color: mn.night ? "#0A1330" : "#EAF2FB" } GradientStop { position: 0.8; color: mn.night ? "#1A3270" : "#C3DBF5" } } }
        Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: Qt.rgba(1, 1, 1, 0.7); strokeWidth: 1.2; fillColor: "transparent"; PathAngleArc { centerX: mn.width / 2; centerY: mn.height * 1.75; radiusX: mn.width * 0.95; radiusY: radiusX; startAngle: -140; sweepAngle: 100 } }
            ShapePath { strokeColor: "transparent"; startX: 0; startY: mn.height * 0.74
                fillGradient: LinearGradient { y1: mn.height * 0.55; y2: mn.height; GradientStop { position: 0; color: mn.night ? "#2B6FE0" : "#4AA8FF" } GradientStop { position: 1; color: mn.night ? "#0B2766" : "#1449C9" } }
                PathArc { x: mn.width; y: mn.height * 0.74; radiusX: mn.width; radiusY: mn.width }
                PathLine { x: mn.width; y: mn.height - 14 } PathArc { x: mn.width - 14; y: mn.height; radiusX: 14; radiusY: 14 }
                PathLine { x: 14; y: mn.height } PathArc { x: 0; y: mn.height - 14; radiusX: 14; radiusY: 14 } } }
        Rectangle { visible: !mn.empty; x: parent.width * 0.16; y: parent.height * 0.2; width: parent.width * 0.42; height: parent.height * 0.38; radius: Ui.rXs; color: mn.night ? "#1E2634" : "white"; Row { x: 6; y: 6; spacing: 3; Repeater { model: ["#FF5D62", "#FFAE34", "#3D86FF"]; Rectangle { required property string modelData; width: 5; height: 5; radius: height / 2; color: modelData } } } }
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
                                Rectangle { width: (body.width - 60) / 3; height: 98; radius: Ui.rL; color: "transparent"; border.width: th.on ? 3 : 0; border.color: Ui.accent
                                    Mini { anchors.fill: parent; anchors.margins: 5; night: th.modelData[0] === "scuro" }
                                    Item { visible: th.modelData[0] === "auto"; x: parent.width / 2; y: 5; width: parent.width / 2 - 5; height: parent.height - 10; clip: true; Mini { x: -parent.width; width: parent.width * 2; height: parent.height; night: true } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ tema: th.modelData[0] }); win.act("tema", [th.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: th.modelData[1]; font.pixelSize: Ui.tVoce; font.weight: th.on ? Font.Bold : Font.Medium } } } } }
            }
            Group { title: Ui.t("Sfondo"); note: Ui.t("Ognuno ha la versione di giorno e quella di notte: cambia insieme al tema.")
                Item { width: parent.width; height: walls.height + 32
                    Grid { id: walls; x: 16; y: 16; columns: 2; spacing: 14
                        Repeater { model: [["orizzonti", Ui.t("Orizzonti")], ["incontro", Ui.t("Incontro")], ["lama", Ui.t("Lama di luce")], ["mia", Ui.t("Una tua foto")]]
                            Column { id: wl; required property var modelData; readonly property string w: String(win.d.sfondo || "orizzonti"); readonly property bool mine: modelData[0] === "mia"; readonly property bool on: mine ? w.startsWith("mia:") : w === modelData[0]; spacing: 8
                                Rectangle { width: (body.width - 46) / 2; height: width * 0.5625; radius: Ui.rL; color: "transparent"; border.width: wl.on ? 3 : 0; border.color: Ui.accent
                                    Item { anchors.fill: parent; anchors.margins: 5
                                        Rectangle { visible: wl.mine && !wl.on; anchors.fill: parent; radius: Ui.rM; color: Ui.hover; Ic { anchors.centerIn: parent; name: "plus"; size: 28; color: Ui.accent } }
                                        RoundPic { anchors.fill: parent; source: wl.mine ? (wl.on ? Sys.url(wl.w.slice(4)) : "") : Sys.url("/usr/share/backgrounds/orbita/" + wl.modelData[0] + (Ui.dark ? "-notte.jpg" : "-giorno.jpg")) } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { if (wl.mine) return wallPick.open(); win.patch({ sfondo: wl.modelData[0] }); win.act("sfondo", [wl.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: wl.modelData[1]; font.pixelSize: Ui.tVoce; font.weight: wl.on ? Font.Bold : Font.Medium } } } } }
            }
            FileDialog { id: wallPick; title: Ui.t("Scegli una foto"); nameFilters: [Ui.t("Immagini (*.jpg *.jpeg *.png *.webp *.JPG *.JPEG *.PNG)")]; onAccepted: win.act("foto", [Sys.path(String(selectedFile))]) }
            Group { title: Ui.t("Cursore")
                Item { width: parent.width; height: curs.height + 32
                    Row { id: curs; x: 16; y: 16; spacing: 14
                        Repeater { model: [["blu", Ui.t("Blu")], ["notte", Ui.t("Notte")], ["bianco", Ui.t("Bianco")]]
                            Column { id: cu; required property var modelData; readonly property bool on: (win.d.cursore || "blu") === modelData[0]; spacing: 9
                                Rectangle { width: (body.width - 60) / 3; height: 98; radius: Ui.rL; color: "transparent"; border.width: cu.on ? 3 : 0; border.color: Ui.accent
                                    Rectangle { anchors.fill: parent; anchors.margins: 5; radius: Ui.rM; color: Ui.hover
                                        Row { anchors.centerIn: parent; spacing: 12; Repeater { model: ["default", "pointer"]; Image { required property string modelData; width: 46; height: 46; sourceSize: Qt.size(138, 138); smooth: true; mipmap: true; source: Sys.url("/usr/share/orbita/cursori/" + cu.modelData[0] + "-" + modelData + ".png") } } } }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ cursore: cu.modelData[0] }); win.act("cursore", [cu.modelData[0]]); } } }
                                T { anchors.horizontalCenter: parent.horizontalCenter; text: cu.modelData[1]; font.pixelSize: Ui.tVoce; font.weight: cu.on ? Font.Bold : Font.Medium } } } } }
                Line { icon: "mouse"; title: Ui.t("Grandezza")
                    Repeater { model: [["24", Ui.t("Normale")], ["32", Ui.t("Grande")], ["48", Ui.t("Enorme")]]
                        Btn { required property var modelData; text: modelData[1]; main: (win.d.misura || "24") === modelData[0]; onClicked: { win.patch({ misura: modelData[0] }); win.act("misura", [modelData[0]]); } } } }
            }
            Group { note: Ui.t("Automatico: chiaro di giorno, scuro dal tramonto all'alba.")
                Line { first: true; icon: "brush"; title: Ui.t("Colore"); sub: Ui.t("Pulsanti, scelte e bordi delle finestre")
                    Repeater { model: [["blu", "#1F7CF0"], ["viola", "#7652F0"], ["verde", "#14995A"], ["arancio", "#EA6A0C"], ["rosa", "#DB3F78"], ["grafite", "#3B4658"]]
                        Rectangle { id: ac; required property var modelData; readonly property bool on: win.d.accento === modelData[0]; width: 28; height: 28; radius: height / 2; color: modelData[1]
                            Ic { visible: ac.on; anchors.centerIn: parent; name: "check"; size: 17; stroke: 2.6; color: "white" }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.patch({ accento: ac.modelData[0] }); win.act("accento", [ac.modelData[0]]); } } } } }
                Line { icon: "sound"; title: Ui.t("Suoni di Orbita"); sub: Ui.t("Notifiche, sblocco, cestino, calcolatrice"); Toggle { on: win.d.suoni; onToggled: w => { win.patch({ suoni: w }); win.act("suoni", [w]); } } }
                Line { icon: "grid"; title: Ui.t("Widget della scrivania"); sub: Ui.t("Aggiungi, sposta o togli"); Btn { text: Ui.t("Modifica"); onClicked: { win.act("widgets"); win.showMinimized(); } } }
                Line { icon: "home"; title: Ui.t("App del dock"); sub: Ui.t("Quali tenere nella barra in basso"); Btn { text: Ui.t("Scegli"); onClicked: { win.act("dockScegli"); win.showMinimized(); } } }
                Line { icon: "undo"; title: Ui.t("Riapri le app all'accensione"); sub: Ui.t("Finestre, cartelle e schede dove le avevi lasciate"); Toggle { on: win.d.riapri; onToggled: w => { win.patch({ riapri: w }); win.act("riapri", [w]); } } }
            }
        }
    }

    // ── schermata di blocco ──
    Component { id: blocco; Blocco { fin: win } }

    // ── accessibilità ──
    Component {
        id: accesso
        Column { spacing: 20
            Group { title: Ui.t("Vista")
                Line { first: true; title: Ui.t("Contrasto alto"); sub: Ui.t("Scritte più scure e bordi più netti"); Toggle { on: win.d.contrasto; onToggled: w => { win.patch({ contrasto: w }); win.act("contrasto", [w]); } } }
                Line { title: Ui.t("Lente"); sub: Ui.t("Ingrandisce tutto e segue il puntatore: Super con + e −, Super 0 per tornare")
                    IconBtn { icon: "minus"; tip: Ui.t("Rimpicciolisci"); enabled: win.d.lente > 1; onClicked: win.act("lente", ["meno"]) } IconBtn { icon: "plus"; tip: Ui.t("Ingrandisci"); onClicked: win.act("lente", ["piu"]) } }
                Line { title: Ui.t("Grandezza del puntatore")
                    Repeater { model: [["24", Ui.t("Normale")], ["32", Ui.t("Grande")], ["48", Ui.t("Enorme")]]
                        Btn { required property var modelData; text: modelData[1]; main: win.d.misura === modelData[0]; onClicked: { win.patch({ misura: modelData[0] }); win.act("misura", [modelData[0]]); } } } }
                Line { title: Ui.t("Grandezza di scritte e finestre"); Btn { text: Ui.t("Schermo"); onClicked: win.go("schermo") } }
            }
            Group { title: Ui.t("Movimento")
                Line { first: true; title: Ui.t("Meno movimento"); sub: Ui.t("Le finestre compaiono subito, senza animazioni"); Toggle { on: win.d.fermo; onToggled: w => { win.patch({ fermo: w }); win.act("fermo", [w]); } } }
            }
            Group { title: Ui.t("Voce"); note: Ui.t("Nelle app di Orbita con Tab passi da un pulsante all'altro, con Spazio lo premi. Il lettore dice il nome di quello su cui sei.")
                Line { first: true; title: Ui.t("Lettore di schermo"); sub: win.d.lettore_ci ? Ui.t("Legge ad alta voce dove sei: Super Alt S per accenderlo e spegnerlo") : Ui.t("Legge ad alta voce dove sei. Si scarica una volta, circa 30 MB")
                    Toggle { on: win.d.lettore; onToggled: w => win.act("lettore", [w], w && !win.d.lettore_ci ? Ui.t("Installo il lettore di schermo…") : "") } }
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
                            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 104; height: 104; radius: Ui.rFinestra; color: "transparent"; border.width: md.on ? 3 : 0; border.color: Ui.accent
                                Mini { anchors.fill: parent; anchors.margins: 5; night: Ui.dark; empty: true }
                                Image { anchors.centerIn: parent; width: 88; height: 88; sourceSize: Qt.size(176, 176); source: Sys.url(win.d.img + "/" + md.modelData[0] + ".png"); scale: mm.containsMouse ? 1.06 : 1; Behavior on scale { NumberAnimation { duration: Ui.breve } } } }
                            T { y: 111; anchors.horizontalCenter: parent.horizontalCenter; text: md.modelData[1]; font.pixelSize: Ui.tVoce; font.weight: md.on ? Font.Bold : Font.Medium }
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
                Line { first: true; icon: "keys"; title: Ui.t("Lingua dei tasti"); Pick { menu: win.menu_; value: win.d.kb_layout + "," + win.d.kb_variant; options: tc.langs; onPicked: v => { const p = v.split(","); win.patch({ kb_layout: p[0], kb_variant: p[1] }); win.act("layout", p); } } }
                Line { title: Ui.t("Prova qui"); Field { width: 260; hint: Ui.t("Scrivi è à ò @ €") } }
                Line { title: Ui.t("Ripetizione dei tasti"); Pick { menu: win.menu_; value: win.d.repeat_rate <= 18 ? 15 : win.d.repeat_rate >= 35 ? 40 : 25; options: [[15, Ui.t("Lenta")], [25, Ui.t("Normale")], [40, Ui.t("Veloce")]]; onPicked: v => tc.set("repeat_rate", v) } } }
            Group { title: Ui.t("Mouse")
                Line { first: true; icon: "mouse"; title: Ui.t("Velocità del puntatore")
                    T { text: Ui.t("Lento"); color: Ui.subtle; font.pixelSize: Ui.tNota; anchors.verticalCenter: parent.verticalCenter }
                    Bar { width: 210; from: -1; to: 1; centered: true; value: win.d.sensitivity; onReleased: v => tc.set("sensitivity", Math.abs(v) < 0.06 ? 0 : Math.round(v * 20) / 20) }
                    T { text: Ui.t("Veloce"); color: Ui.subtle; font.pixelSize: Ui.tNota; anchors.verticalCenter: parent.verticalCenter } }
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
                Rectangle { width: 76; height: 76; radius: height / 2; gradient: Gradient { GradientStop { position: 0; color: "#4AA8FF" } GradientStop { position: 1; color: "#1449C9" } } T { anchors.centerIn: parent; text: win.d.name.substring(0, 1).toUpperCase(); color: "white"; font.pixelSize: Ui.tTestata; font.weight: Font.Bold } }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    T { text: win.d.name; font.pixelSize: Ui.tPagina; font.weight: Font.Bold }
                    T { text: win.d.user + (win.d.admin ? " · " + Ui.t("amministratore") : ""); color: Ui.muted; font.pixelSize: Ui.tVoce } } }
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
                            T { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Ui.tNota; color: Ui.danger; text: p2.text !== "" && p1.text !== p2.text ? Ui.t("Le due password nuove sono diverse") : "" }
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
                        C.ScrollBar.vertical: Scorri { }
                        delegate: Rectangle { id: zi; required property string modelData; width: zl.width; height: 34; radius: Ui.rS; color: zm.containsMouse ? Ui.hover : "transparent"
                            T { x: 12; anchors.verticalCenter: parent.verticalCenter; text: zi.modelData.replace(/_/g, " ").replace("/", ", "); font.pixelSize: Ui.tVoce; font.weight: zi.modelData === win.d.zone ? Font.Bold : Font.Medium }
                            MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { oc.choosing = false; win.act("zone", [zi.modelData], Ui.t("Un momento…")); } } } } }
            }
        }
    }

    // ── voce ──
    component Tasti: Row { property var t: []; spacing: 5; anchors.verticalCenter: parent.verticalCenter
        Repeater { model: parent.t; Rectangle { id: tk; required property string modelData; width: tl.implicitWidth + 18; height: 28; radius: Ui.rS; color: Ui.bg; border.width: 1; border.color: Ui.line; T { id: tl; anchors.centerIn: parent; text: tk.modelData; font.pixelSize: Ui.tNota; font.weight: Font.Bold } } } }
    Component {
        id: voce
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Group {
                visible: !win.d.pronta
                note: Ui.t("La tua voce non si salva e non lascia mai questo computer.")
                Item { width: parent.width; height: 118
                    Column { x: 20; width: parent.width - 40 - vb.width; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                        T { width: parent.width; wrapMode: Text.Wrap; text: win.d.quanto >= 0.97 ? Ui.t("La preparo…") : win.d.quanto >= 0 ? Ui.t("La scarico…") + " " + Math.round(win.d.quanto * 100) + "%" : Ui.t("Parla ad Astro"); font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                        T { visible: win.d.quanto < 0; width: parent.width; wrapMode: Text.Wrap; text: win.d.errore || Ui.t("Si scarica una volta sola, circa 510 MB. Funziona in italiano e in inglese."); color: win.d.errore ? Ui.danger : Ui.muted; font.pixelSize: Ui.tVoce }
                        Item { visible: win.d.quanto >= 0; width: parent.width; height: 14
                            Rectangle { y: 6; width: parent.width; height: 6; radius: height / 2; color: Ui.line; Rectangle { width: parent.width * Math.max(0.02, win.d.quanto); height: 6; radius: height / 2; color: Ui.accent; Behavior on width { NumberAnimation { duration: Ui.lungo } } } } } }
                    Item { id: vb; width: win.d.quanto < 0 ? vbt.width + 16 : 0; height: parent.height; anchors.right: parent.right; anchors.rightMargin: 20
                        Btn { id: vbt; visible: win.d.quanto < 0; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: win.d.errore ? Ui.t("Riprova") : Ui.t("Scarica"); main: true; icon: "down"; onClicked: win.act("installa") } } }
            }
            Group {
                visible: win.d.pronta; note: Ui.t("Tieni premuto e parla. Se dai solo un colpetto ai tasti, ti ascolta finché non smetti di parlare.")
                Line { first: true; height: 62; title: Ui.t("Di' cosa fare"); sub: Ui.t("Anche più cose insieme: «apri Note e scrivi…»"); Tasti { t: [win.d.tasto || "Super", "D"] } Btn { text: Ui.t("Prova"); onClicked: win.act("prova", ["comandi"]) } }
                Line { height: 62; title: Ui.t("Detta un testo"); sub: Ui.t("Scrive dove c'è il cursore, in ogni app"); Tasti { t: [win.d.tasto || "Super", Ui.t("Maiusc"), "D"] } }
            }
            Group {
                id: gl; readonly property var l: win.d.mestiere || ({ chi: "", testo: "", voci: [] })
                title: Ui.t("Il tuo lavoro"); note: Ui.t("Astro regola tono, esempi e priorità, e ti fa da segretario con impegni, scadenze e documenti. Va ai cervelli online insieme alle richieste, se sono accesi.")
                Line { first: true; height: 62; title: Ui.t("Che lavoro fai?"); sub: gl.l.chi === "" ? Ui.t("Non l'hai ancora detto") : gl.l.testo; Pick { menu: win.menu_; options: gl.l.voci; value: gl.l.chi; blank: Ui.t("Scegli"); onPicked: v => win.act("mestiere", [v, gl.l.testo]) } }
                Line { visible: gl.l.chi === "altro"; height: visible ? 58 : 0; title: Ui.t("Scrivi il tuo lavoro"); Field { width: 300; hint: Ui.t("Per esempio: avvocato"); text: gl.l.testo; onAccepted: win.act("mestiere", ["altro", text]) } }
                Line { height: 62; title: Ui.t("Appuntamenti e promemoria"); sub: Ui.t("«Ricordami di chiamare Anna domani alle 9», «Che impegni ho oggi?»") }
            }
            Group {
                id: ga; readonly property var a: win.d.ai || ({ pronta: false, quanto: -1, errore: "" })
                visible: win.d.pronta === true
                note: ga.a.pronta ? Ui.t("Quando la richiesta non è un comando, risponde l'intelligenza. Può sbagliare: controlla le cose importanti.") : Ui.t("È gratis e lavora su questo computer: le domande non vanno in internet. Serve almeno 8 GB di memoria.") + (ga.a.pronta || !go.o.acceso ? "" : " " + Ui.t("Con i cervelli online accesi fa da riserva quando manca internet."))
                Item { visible: !ga.a.pronta; width: parent.width; height: 118
                    Column { x: 20; width: parent.width - 40 - ab.width; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                        T { width: parent.width; wrapMode: Text.Wrap; text: ga.a.quanto >= 0.97 ? Ui.t("La preparo…") : ga.a.quanto >= 0 ? Ui.t("La scarico…") + " " + Math.round(ga.a.quanto * 100) + "%" : Ui.t("Fai domande ad Astro"); font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                        T { visible: ga.a.quanto < 0; width: parent.width; wrapMode: Text.Wrap; text: ga.a.errore || Ui.t("Risponde, scrive testi e capisce le richieste dette a modo tuo. Si scarica una volta sola, circa %1.").replace("%1", "2,8 GB"); color: ga.a.errore ? Ui.danger : Ui.muted; font.pixelSize: Ui.tVoce }
                        Item { visible: ga.a.quanto >= 0; width: parent.width; height: 14
                            Rectangle { y: 6; width: parent.width; height: 6; radius: height / 2; color: Ui.line; Rectangle { width: parent.width * Math.max(0.02, ga.a.quanto); height: 6; radius: height / 2; color: Ui.accent; Behavior on width { NumberAnimation { duration: Ui.lungo } } } } } }
                    Item { id: ab; width: ga.a.quanto < 0 ? abt.width + 16 : 0; height: parent.height; anchors.right: parent.right; anchors.rightMargin: 20
                        Btn { id: abt; visible: ga.a.quanto < 0; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: ga.a.errore ? Ui.t("Riprova") : Ui.t("Scarica"); main: true; icon: "down"; onClicked: win.act("installa-ai") } } }
                Line { visible: ga.a.pronta; first: true; height: 62; title: Ui.t("Fai domande ad Astro"); sub: Ui.t("«Perché il cielo è blu?», «Scrivi al capo che domani arrivo tardi»"); Btn { text: Ui.t("Togli"); onClicked: win.act("togli-ai") } }
            }
            Group {
                id: go; readonly property var o: win.d.online || ({ acceso: false, ci: [] })
                readonly property var servizi: [["groq", "Groq", Ui.t("Gratis: 100 richieste al giorno per modello")], ["sambanova", "SambaNova", Ui.t("Gratis: 20 richieste al giorno per modello")], ["openrouter", "OpenRouter", Ui.t("Gratis: 50 richieste al giorno")], ["cerebras", "Cerebras", Ui.t("Non è gratis: 5 $ di prova per 30 giorni, con una carta")]]
                readonly property var altri: o.ci.filter(k => k === "claude" || k === "altro")
                title: Ui.t("Cervello online")
                note: Ui.t("Astro passa da un servizio all'altro quando uno finisce le richieste, e se manca internet usa il cervello di casa. Quando è acceso, domande, compiti, ricordi, impegni e file che c'entrano e contenuto della finestra in uso vanno al servizio che risponde, che può conservarli. I limiti li decidono loro e possono cambiare.")
                Line { first: true; height: 62; title: Ui.t("Usa i cervelli online"); sub: go.o.acceso ? Ui.t("Collegati: %1").replace("%1", go.o.ci.length) : go.o.ci.length ? Ui.t("Spento") : Ui.t("Aggiungi almeno una chiave, o accendi il cervello di Orbita")
                    Toggle { on: go.o.acceso; enabled: go.o.ci.length > 0; opacity: enabled ? 1 : 0.5; onToggled: v => win.act("online", [v]) } }
                Line { readonly property bool ci: go.o.ci.includes("orbita"); height: 64; title: Ui.t("Cervello di Orbita"); sub: Ui.t("Senza chiave: fino a 25 richieste al giorno, divise fra tutti")
                    Toggle { on: parent.parent.ci; onToggled: v => { if (!v) win.act("online-orbita", [false]); else ask.show(Ui.t("Usare il cervello di Orbita?"), Ui.t("Domande, compiti, ricordi che c'entrano e testo della finestra in uso passano dal servizio di chi fa Orbita, e da lì a Groq o OpenRouter. Il servizio di Orbita non li conserva, chi risponde può farlo. Non mandare cose private. Le richieste gratuite sono poche e possono finire."), Ui.t("Accendi"), null, () => win.act("online-orbita", [true], Ui.t("Controllo…"))); } } }
                Repeater { model: 4
                    Line { id: sv; required property int index; readonly property var voce: go.servizi[index]; readonly property bool ci: go.o.ci.includes(voce[0]); height: 64; title: voce[1]; sub: voce[2]
                        function salva() { if (chi.text.trim() !== "") { win.act("online-chiave", [voce[0], chi.text], Ui.t("Provo la chiave…")); chi.text = ""; } }
                        Ic { visible: sv.ci; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 18; color: Ui.accent }
                        Btn { visible: sv.ci; text: Ui.t("Togli"); onClicked: win.act("online-via", [sv.voce[0]]) }
                        Btn { visible: !sv.ci && chi.text === ""; text: Ui.t("Prendi la chiave"); onClicked: win.act("online-sito", [sv.voce[0]]) }
                        Btn { visible: !sv.ci && chi.text === ""; text: Ui.t("Incolla"); onClicked: { chi.input.forceActiveFocus(); chi.input.paste(); } }
                        Field { id: chi; visible: !sv.ci; width: 130; input.echoMode: TextInput.Password; hint: Ui.t("Chiave"); onAccepted: sv.salva() }
                        Btn { visible: !sv.ci && chi.text !== ""; main: true; text: Ui.t("Salva"); onClicked: sv.salva() } } }
                Repeater { model: go.altri.length
                    Line { id: al; required property int index; height: 62; title: go.altri[index] === "claude" ? "Claude" : Ui.t("Il tuo servizio"); sub: go.altri[index] === "claude" ? Ui.t("A pagamento: Astro lo usa per ultimo") : Ui.t("Aggiunto prima"); Btn { text: Ui.t("Togli"); onClicked: win.act("online-via", [go.altri[al.index]]) } } }
            }
            Group {
                id: gm; readonly property var m: win.d.memoria || ({ acceso: true, fatti: [], quante: 0 })
                title: Ui.t("Memoria")
                note: Ui.t("I ricordi stanno in un file su questo computer. Password, codici e carte non ci entrano. Puoi anche dire «ricordati che…», «cosa sai di me?» o «dimentica…».")
                Line { first: true; height: 62; title: Ui.t("Ricorda quello che ci diciamo e facciamo"); sub: gm.m.acceso ? Ui.t("Conversazioni e compiti ricordati: %1").replace("%1", gm.m.quante) : Ui.t("Spento"); Toggle { on: gm.m.acceso; onToggled: v => win.act("memoria", [v]) } }
                Line { height: 62; title: Ui.t("Il tuo cervello"); sub: Ui.t("Ricordi e pagine di Mente come stelle collegate"); Btn { text: Ui.t("Vedi il cervello"); main: true; onClicked: win.act("cervello") } }
                Line { height: 62; title: Ui.t("Astro può leggere le pagine di Mente"); sub: gm.m.pagine ? Ui.t("I pezzi che c'entrano vanno al cervello che risponde, anche online") : Ui.t("Spento"); Toggle { on: gm.m.pagine === true; onToggled: v => win.act("mente", [v]) } }
                Line { height: 58; title: Ui.t("Aggiungi un ricordo"); Field { id: nr; width: 300; hint: Ui.t("Per esempio: sono vegetariano"); onAccepted: { if (text.trim() !== "") { win.act("ricorda", [text]); text = ""; } } } }
                Repeater { model: gm.m.fatti.length
                    Line { id: fa; required property int index; readonly property var f: gm.m.fatti[index] || ({ id: 0, testo: "" }); height: 48; title: f.testo; IconBtn { icon: "trash"; tip: Ui.t("Dimentica"); onClicked: win.act("dimentica", [fa.f.id]) } } }
                Line { visible: gm.m.fatti.length > 0 || gm.m.quante > 0; height: visible ? 58 : 0; title: ""; Btn { text: Ui.t("Dimentica tutto"); onClicked: ask.show(Ui.t("Dimenticare tutto?"), Ui.t("Spariscono i ricordi e tutte le conversazioni. Non si torna indietro."), Ui.t("Dimentica tutto"), null, () => win.act("dimentica-tutto"), true) } }
            }
            T { x: 4; width: parent.width - 8; wrapMode: Text.Wrap; color: Ui.muted; font.pixelSize: Ui.tVoce; text: Ui.t("Astro può usare le app da solo: chiediglielo a voce con Super+D, o scrivilo nel campo Cerca. Chiede un sì prima di pagare, mandare o pubblicare, cancellare per sempre e cambiare il sistema. Le password le scrivi sempre tu. Esc lo ferma.") }
            Repeater {
                model: [[Ui.t("Da segretario"), [Ui.t("Confronta i preventivi e dimmi chi conviene"), Ui.t("Ricordami di chiamare Anna domani alle 9"), Ui.t("Ho una riunione con Rossi venerdì alle 15"), Ui.t("Che impegni ho questa settimana?")]],
                        [Ui.t("Da solo, nelle app"), [Ui.t("Sposta le foto di Scaricati in una cartella nuova"), Ui.t("Trova la bolletta e aprila"), Ui.t("Vai sul sito della pizzeria e dimmi quanto costa la margherita")]],
                        [Ui.t("Lavori interi"), [Ui.t("Crea una presentazione su Napoleone"), Ui.t("Crea una presentazione di cinque diapositive sui vulcani per bambini"), Ui.t("Scrivi una relazione sulla fotosintesi per la scuola"), Ui.t("Scrivi una lettera di disdetta per la palestra"), Ui.t("Fammi un foglio Excel con la popolazione delle regioni italiane"), Ui.t("Fammi un foglio per le spese di casa"), Ui.t("Calcola in Excel un mutuo di 150 mila euro al 3 per cento in 25 anni"), Ui.t("Fai un prompt su Claude per creare il sito della pizzeria Brandi a Napoli")]],
                        [Ui.t("App e file"), [Ui.t("Apri Scrivi"), Ui.t("Apri la cartella documenti"), Ui.t("Cerca la fattura di novembre"), Ui.t("Cerca su internet ristoranti a Milano")]],
                        [Ui.t("Dentro le app"), [Ui.t("Apri la calcolatrice e fammi due per tre"), Ui.t("Apri Note e scrivi comprare il latte"), Ui.t("Crea una cartella vacanze"), Ui.t("Lancia un comando a caso sul terminale"), Ui.t("Fai una ricerca su Cometa di ricette veloci"), Ui.t("Apri il primo risultato"), Ui.t("Apri Cometa e vai su YouTube"), Ui.t("Metti in grassetto"), Ui.t("Tabella tre per quattro"), Ui.t("Scrivi 25 nella cella B3"), Ui.t("Nuova diapositiva"), Ui.t("Copia"), Ui.t("Salva")]],
                        [Ui.t("Finestre"), [Ui.t("Chiudi la finestra"), Ui.t("Finestra a sinistra"), Ui.t("Schermo intero"), Ui.t("Vai alla scrivania due")]],
                        [Ui.t("Suono e schermo"), [Ui.t("Volume al trenta per cento"), Ui.t("Metti in pausa la musica"), Ui.t("Aumenta la luminosità"), Ui.t("Tema scuro")]],
                        [Ui.t("Tutto il resto"), [Ui.t("Non disturbare"), Ui.t("Timer di dieci minuti"), Ui.t("Fai uno screenshot"), Ui.t("Che ore sono"), Ui.t("Blocca lo schermo"), Ui.t("Spegni il computer")]]]
                Column { id: vf; required property var modelData; width: parent.width; spacing: 8
                    T { x: 4; text: vf.modelData[0]; color: Ui.muted; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
                    Flow { width: parent.width; spacing: 8
                        Repeater { model: vf.modelData[1]
                            Rectangle { id: fr; required property string modelData; width: ft.implicitWidth + 28; height: 36; radius: height / 2; color: Ui.card; border.width: 1; border.color: Ui.line; T { id: ft; anchors.centerIn: parent; text: "«" + fr.modelData + "»"; font.pixelSize: Ui.tVoce } } } } }
            }
            T { x: 4; width: parent.width - 8; wrapMode: Text.Wrap; color: Ui.subtle; font.pixelSize: Ui.tNota; text: Ui.t("Per questi lavori Astro cerca su internet: escono solo le parole da cercare. I testi vengono da Wikipedia e dai siti trovati, le foto da Wikimedia Commons. Ogni riga viene confrontata con la sua fonte, ma rileggi sempre prima di consegnare.") }
            T { x: 4; width: parent.width - 8; wrapMode: Text.Wrap; color: Ui.subtle; font.pixelSize: Ui.tNota; text: Ui.t("Prima di spegnere, riavviare o svuotare il cestino chiede sempre conferma.") }
            Btn { visible: win.d.pronta; text: Ui.t("Togli la voce e libera spazio"); onClicked: win.act("togli") }
        }
    }

    // ── crediti ──
    Component {
        id: crediti
        Column {
            width: parent ? parent.width : 0; spacing: 20
            T { width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.3; color: Ui.muted; text: Ui.t("La scrivania, le app, le icone e i comandi di Orbita li abbiamo fatti noi, con licenza GPL-3.0. Sotto lavorano questi progetti liberi. Grazie a chi li fa.") }
            Repeater {
                model: [[Ui.t("Le fondamenta"), [["Debian 13", Ui.t("La base del sistema"), "DFSG"], ["Linux", Ui.t("Il nucleo"), "GPL-2.0"], ["Hyprland", Ui.t("Muove le finestre"), "BSD-3-Clause"], ["Quickshell", Ui.t("Disegna la scrivania"), "LGPL-3.0"], ["Qt", Ui.t("Disegna le app"), "LGPL-3.0"], ["PipeWire", Ui.t("Suono e microfono"), "MIT"]]],
                        [Ui.t("Dentro le app"), [["LibreOffice", Ui.t("Il motore di Scrivi, Fogli e Presenta"), "MPL-2.0"], ["Qt WebEngine, Chromium", Ui.t("Il motore di Cometa"), "LGPL-3.0 · BSD"], ["Tor", Ui.t("La navigazione anonima di Cometa"), "BSD-3-Clause"], ["NVIDIA Parakeet TDT 0.6B v3", Ui.t("Riconosce la voce"), "CC BY 4.0"], ["sherpa-onnx", Ui.t("Fa girare il riconoscimento sul computer"), "Apache-2.0"], ["Open-Meteo, GeoNames", Ui.t("Meteo"), "CC BY 4.0"], ["Wikipedia, Wikimedia Commons", Ui.t("Testi e foto per le presentazioni"), "CC BY-SA 4.0"], ["OpenStreetMap", Ui.t("Indirizzi e orari delle attività"), "ODbL"], ["Qwen3.5", Ui.t("Risponde alle domande"), "Apache-2.0"], ["llama.cpp", Ui.t("Fa girare le risposte sul computer"), "MIT"]]],
                        [Ui.t("Caratteri e immagini"), [["Manrope, Space Grotesk, Roboto Flex, Bebas Neue", Ui.t("Caratteri"), "SIL OFL 1.1"], ["Roboto Mono", Ui.t("Caratteri"), "Apache-2.0"], ["NASA, ESA, CSA, STScI", Ui.t("Le foto dello spazio in Cometa"), ""]]]]
                Group { id: cg; required property var modelData; title: modelData[0]
                    Repeater { model: cg.modelData[1]; Line { id: cr; required property var modelData; required property int index; first: index === 0; title: modelData[0]; sub: modelData[1]; T { text: cr.modelData[2]; color: Ui.muted; font.pixelSize: Ui.tNota; anchors.verticalCenter: parent.verticalCenter } } } }
            }
            T { x: 4; width: parent.width - 8; wrapMode: Text.Wrap; color: Ui.subtle; font.pixelSize: Ui.tNota; text: Ui.t("Nomi e marchi sono dei loro proprietari, che non sostengono Orbita. L'elenco completo è in THIRD_PARTY.md, insieme al codice.") }
        }
    }

    // ── questo computer ──
    Component {
        id: sicurezza
        Column {
            id: sc
            width: parent ? parent.width : 0; spacing: 20
            // nome del controllo → [simbolo, a posto, da sistemare, perché, pulsante, cosa succede premendo ("" = subito)]
            readonly property var voci: ({
                firewall: ["shield", Ui.t("Firewall acceso"), Ui.t("Firewall spento"), Ui.t("Chi è sulla tua rete può provare a entrare"), Ui.t("Accendi")],
                aggiornamenti: ["down", Ui.t("Nessuna correzione di sicurezza in attesa"), Ui.t("Correzioni di sicurezza da installare"), "", Ui.t("Installa")],
                automatici: ["down", Ui.t("Le correzioni di sicurezza si installano da sole"), Ui.t("Le correzioni di sicurezza non si installano da sole"), "", Ui.t("Accendi")],
                riavvio: ["restart", "", Ui.t("Serve un riavvio per completare gli aggiornamenti"), "", Ui.t("Riavvia"), Ui.t("Salva quello che stai facendo: il computer si riavvia subito.")],
                disco: ["disk", Ui.t("Disco cifrato"), Ui.t("Disco non cifrato"), Ui.t("Chi ha in mano il computer può leggere i file. Si sceglie installando Orbita")],
                apparmor: ["shield", Ui.t("I programmi sono tenuti nei loro limiti"), Ui.t("I programmi non hanno limiti (AppArmor spento)")],
                cartella: ["user", Ui.t("La tua cartella è chiusa agli altri utenti"), Ui.t("Gli altri utenti possono guardare nella tua cartella"), "", Ui.t("Chiudi")],
                chiavi: ["lock", Ui.t("Chiavi SSH protette"), Ui.t("Chiavi SSH poco protette"), Ui.t("Nel terminale, scudo ripara ti guida")],
                ssh: ["globe", Ui.t("Accesso da remoto solo con chiave"), Ui.t("Accesso da remoto acceso, basta la password"), Ui.t("Se non ti serve, spegnilo"), Ui.t("Spegni"), Ui.t("Non potrai più entrare in questo computer con SSH da un altro.")],
                "docker-porte": ["globe", "", Ui.t("Docker apre porte a tutta la rete"), Ui.t("Docker scavalca il firewall: pubblica le porte su 127.0.0.1")],
                porte: ["globe", Ui.t("Programmi in ascolto sulla rete"), Ui.t("Programmi in ascolto sulla rete"), Ui.t("Il firewall ferma chi chiama da fuori")],
                antivirus: ["shield", Ui.t("Antivirus aggiornato"), Ui.t("Elenco dei virus da aggiornare"), "", Ui.t("Aggiorna")],
                docker: ["server", "", Ui.t("Docker funziona senza password"), Ui.t("Un programma qualunque può usarlo per diventare amministratore"), Ui.t("Chiedi la password"), Ui.t("Da quando rientri, Docker si usa con sudo e la password. I tuoi contenitori restano.")],
                wireshark: ["wifi", "", Ui.t("Il traffico di rete si cattura senza password"), Ui.t("Un programma qualunque può leggere quello che passa sulla rete"), Ui.t("Chiedi la password"), Ui.t("Da quando rientri, per catturare il traffico serve la password.")],
                telefono: ["wifi", "", Ui.t("La porta del telefono è aperta, ma il telefono è spento"), "", Ui.t("Chiudi")],
                guardia: ["shield", "", Ui.t("Nessuno controlla se il sistema cambia di nascosto"), Ui.t("Un controllo al giorno, e un avviso se qualcosa cambia"), Ui.t("Accendi")],
                sentinella: ["shield", Ui.t("Nessun cambiamento sospetto nel sistema"), Ui.t("Il sistema è cambiato dall'ultimo controllo"), Ui.t("Scrivi sentinella nel terminale per vedere cosa"), Ui.t("Li riconosco"), Ui.t("Da adesso il sistema com'è ora è quello di riferimento.")]
            })
            component Voce: Line {
                id: vo
                property var c
                property bool male: true
                readonly property var v: sc.voci[c.id] || ["shield", c.id, c.id]
                title: male ? v[2] : v[1]; icon: male ? v[0] : "check"
                sub: c.cosa ? c.cosa : (male || c.id === "porte") && v[3] ? v[3] : ""
                Btn {
                    visible: vo.male && !!vo.v[4]; text: vo.v[4] || ""; main: vo.c.stato === "bad"; enabled: win.busy === ""
                    onClicked: { const id = vo.c.id, fai = () => win.act(id, [], Ui.t("Sistemo…")); if (vo.v[5]) ask.show(vo.v[2], vo.v[5], vo.v[4], null, fai); else fai(); }
                }
            }
            readonly property var male_: win.d.cose.filter(c => c.stato === "bad" || c.stato === "warn").sort((a, b) => (a.stato === "bad" ? 0 : 1) - (b.stato === "bad" ? 0 : 1))
            readonly property var bene_: win.d.cose.filter(c => c.stato === "ok" || c.stato === "info")
            T { visible: win.d.voto < 0; text: Ui.t("Non riesco a controllare la sicurezza."); color: Ui.muted }
            Group { visible: sc.male_.length > 0; title: Ui.t("Da guardare")
                Repeater { model: sc.male_; Voce { required property var modelData; required property int index; c: modelData; first: index === 0 } } }
            Group { visible: sc.bene_.length > 0; title: Ui.t("A posto")
                Repeater { model: sc.bene_; Voce { required property var modelData; required property int index; c: modelData; male: false; first: index === 0 } } }
            Btn { text: Ui.t("Controlla di nuovo"); icon: "refresh"; enabled: win.busy === ""; onClicked: Set.load("sicurezza") }
        }
    }

    // ── qualcosa non va ── cosa trova e cosa ripara lo sa cura.py
    Component {
        id: cura
        Column {
            id: cu
            width: parent ? parent.width : 0; spacing: 20
            readonly property var male_: win.d.voci.filter(v => v.stato === "bad" || v.stato === "warn")
            readonly property var forse_: win.d.voci.filter(v => v.stato === "info")
            readonly property var bene_: win.d.voci.filter(v => v.stato === "ok")
            readonly property var insieme: male_.filter(v => v.fai !== "" && v.apre === "" && !["lento", "disco", "porta", "scrivania"].includes(v.id))
            readonly property var segni: ({ rete: "wifi", wifi: "wifi", nomi: "globe", porta: "globe", spazio: "disk", disco: "disk", stampa: "print", stampaferma: "print", stampacoda: "print", punti: "undo" })
            component Guasto: Line {
                property var v
                icon: v.stato === "ok" ? "check" : cu.segni[v.id] || "gear"; title: v.titolo; sub: v.testo; strong: v.stato === "bad"
                Btn { visible: v.fai !== ""; text: v.fai; main: v.stato === "bad"; enabled: win.busy === ""; onClicked: v.apre !== "" ? win.go(v.apre) : win.act("ripara", [v.id], Ui.t("Sistemo…")) }
            }
            Group { visible: cu.male_.length > 0; title: Ui.t("Da sistemare")
                Repeater { model: cu.male_; Guasto { required property var modelData; required property int index; v: modelData; first: index === 0 } } }
            Btn { visible: cu.insieme.length > 1; main: true; implicitHeight: Ui.hGrande; text: Ui.t("Sistema tutto"); enabled: win.busy === ""; onClicked: win.act("ripara", cu.insieme.map(v => v.id), Ui.t("Sistemo…")) }
            Group { visible: cu.forse_.length > 0; title: Ui.t("Se ti serve")
                Repeater { model: cu.forse_; Guasto { required property var modelData; required property int index; v: modelData; first: index === 0 } } }
            Group { visible: cu.bene_.length > 0; title: Ui.t("A posto")
                Repeater { model: cu.bene_; Guasto { required property var modelData; required property int index; v: modelData; first: index === 0 } } }
            Row { spacing: 8
                Btn { text: Ui.t("Controlla di nuovo"); icon: "refresh"; enabled: win.busy === ""; onClicked: win.act("guarda", [], Ui.t("Controllo…")) }
                Btn { text: Ui.t("Copia il rapporto"); icon: "doc"; enabled: win.busy === ""; onClicked: win.act("rapporto", [], Ui.t("Controllo…")) } }
        }
    }

    // ── stampanti ──
    Component {
        id: stampa
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Group { visible: !win.d.pronta
                Line { first: true; icon: "print"; title: Ui.t("Per stampare manca un componente"); sub: Ui.t("Si installa una volta sola"); Btn { main: true; text: Ui.t("Installa"); enabled: win.busy === ""; onClicked: win.act("installa", [], Ui.t("Installo…")) } } }
            Group { visible: win.d.pronta; title: Ui.t("Le tue stampanti"); note: Ui.t("Orbita trova da sola le stampanti accese sulla tua rete o collegate col cavo. Le più vecchie, senza AirPrint, possono non comparire.")
                T { visible: win.d.stampanti.length === 0; x: 18; height: 52; verticalAlignment: Text.AlignVCenter; text: Ui.t("Nessuna stampante trovata. Accendila e aspetta qualche secondo."); color: Ui.muted }
                Repeater { model: win.d.stampanti
                    Line { id: st; required property var modelData; required property int index
                        first: index === 0; icon: "print"; title: modelData.nome; strong: modelData.scelta; sub: modelData.ferma ? Ui.t("In pausa") : modelData.scelta ? Ui.t("Quella di sempre") : ""
                        Btn { visible: st.modelData.ferma; main: true; text: Ui.t("Fai ripartire"); enabled: win.busy === ""; onClicked: win.act("riparti", [], Ui.t("Sistemo…")) }
                        Btn { visible: !st.modelData.scelta; text: Ui.t("Usa questa"); enabled: win.busy === ""; onClicked: win.act("scegli", [st.modelData.id]) }
                        Btn { visible: !st.modelData.ferma; text: Ui.t("Prova"); enabled: win.busy === ""; onClicked: win.act("prova", [st.modelData.id], Ui.t("Mando…")) } } } }
            Group { visible: win.d.coda.length > 0; title: Ui.t("In attesa")
                Repeater { model: win.d.coda
                    Line { id: cd; required property var modelData; required property int index; first: index === 0; icon: "doc"; title: modelData.nome; sub: Math.max(1, Math.round(modelData.peso / 1000)) + " kB"
                        IconBtn { icon: "close"; tip: Ui.t("Annulla"); onClicked: win.act("annulla", [cd.modelData.id]) } } } }
        }
    }

    Component {
        id: computer
        Column {
            width: parent ? parent.width : 0; spacing: 20
            Row { spacing: 8; Btn { text: Ui.t("Cerca aggiornamenti"); main: true; icon: "down"; onClicked: win.act("aggiornamenti") } Btn { text: Ui.t("Backup"); icon: "disk"; onClicked: win.act("backup") } }
            Group { title: Ui.t("Punti di ripristino"); note: Ui.t("Tutto il sistema com'era in quel momento: programmi, kernel e impostazioni di sistema. I tuoi documenti e le password non si toccano. Se Orbita non parte più, li trovi anche all'accensione premendo Esc.")
                Repeater { model: win.d.punti.punti
                    Line { id: pu; required property var modelData; required property int index
                        readonly property string quando: new Date(modelData.quando * 1000).toLocaleString(Qt.locale(Sys.locale), "d MMMM, HH:mm")
                        first: index === 0; icon: "undo"; title: quando; sub: modelData.motivo + (modelData.versione ? " · Orbita " + modelData.versione : "")
                        Btn { text: Ui.t("Torna qui"); onClicked: ask.show(Ui.t("Tornare a com'era il %1?", pu.quando), Ui.t("Il computer si riavvia. I programmi installati dopo spariscono, i tuoi documenti restano. Puoi sempre cambiare idea: anche il sistema di adesso diventa un punto."), Ui.t("Riavvia e torna"), null, () => win.act("puntoTorna", [pu.modelData.id], Ui.t("Preparo il ritorno…"))) }
                        IconBtn { icon: "trash"; tip: Ui.t("Togli questo punto"); onClicked: win.act("puntoTogli", [pu.modelData.id], Ui.t("Tolgo il punto…")) } } }
                Line { first: win.d.punti.punti.length === 0; title: win.d.punti.punti.length === 0 ? Ui.t("Ancora nessun punto") : Ui.t("Metti da parte il sistema com'è adesso"); sub: win.d.punti.perche || Ui.t("Ne nasce uno da solo prima degli aggiornamenti. Si tengono gli ultimi tre")
                    Btn { text: Ui.t("Crea un punto"); enabled: win.busy === ""; onClicked: win.act("puntoCrea", [], Ui.t("Creo il punto…")) } }
            }
            Group { Repeater { model: win.d.rows; Line { id: rw; required property var modelData; required property int index; first: index === 0; height: 44; title: Ui.t(modelData[0]); T { text: rw.modelData[1]; color: Ui.muted; font.pixelSize: Ui.tVoce; width: Math.min(implicitWidth, 400); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter } } } }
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
        anchors.fill: parent; visible: false; z: 120; color: Ui.velo
        onVisibleChanged: if (!visible) tick.stop(); else tick.start()
        Timer { id: tick; interval: 1000; repeat: true; onTriggered: { keep.secs -= 1; if (keep.secs <= 0) keep.back(); } }
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
        Item { id: keepKeys; Keys.onEscapePressed: keep.back(); Keys.onReturnPressed: keep.hold() }
        Rectangle { anchors.centerIn: parent; width: 380; height: kc.implicitHeight + 44; radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line
            Column { id: kc; x: 22; y: 22; width: parent.width - 44; spacing: 14
                T { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Tenere questo schermo?"); font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                T { width: parent.width; wrapMode: Text.Wrap; color: Ui.muted; text: Ui.t("Se non scegli, torna com'era tra %1 s.", keep.secs) }
                Row { anchors.right: parent.right; spacing: 8; Btn { text: Ui.t("Torna com'era"); onClicked: keep.back() } Btn { text: Ui.t("Tieni"); main: true; onClicked: keep.hold() } } } }
    }
    onClosing: if (keep.visible) Set.act("schermo", "back", keep.old)
    Menu { id: menu }
    Ask { id: ask }
    // abbinando qualcosa: il codice da confrontare, da scrivere qui o da battere sulla tastiera nuova
    Connections { target: Set; function onCodice(t, n) { cod.tipo = t; cod.n = n; if (t === "scrivi") { fc.text = ""; fc.input.forceActiveFocus(); } } }
    Rectangle {
        id: cod
        property string tipo: ""
        property string n: ""
        function dice(r) { Set.rispondi(r); tipo = ""; }
        visible: tipo !== ""; anchors.fill: parent; z: 101; color: Ui.velo
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
        Rectangle {
            anchors.centerIn: parent; width: 400; height: cc.implicitHeight + 48; radius: Ui.rFinestra; color: Ui.card; border.width: 1; border.color: Ui.line
            Column {
                id: cc
                x: 24; y: 22; width: parent.width - 48; spacing: 14
                Og { anchors.horizontalCenter: parent.horizontalCenter; width: 110; height: 110; nome: cod.tipo === "mostra" ? "tastiera" : "bluetooth" }
                T { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; font.pixelSize: Ui.tCapo; font.weight: Font.Bold; text: cod.tipo === "mostra" ? Ui.t("Scrivi questo codice sul dispositivo e premi Invio") : cod.tipo === "uguale" ? Ui.t("Vedi lo stesso numero sul dispositivo?") : Ui.t("Scrivi il codice del dispositivo") }
                T { visible: cod.n !== ""; anchors.horizontalCenter: parent.horizontalCenter; text: cod.n; color: Ui.accent; font.family: Ui.display; font.pixelSize: 44; font.weight: Font.Bold; font.letterSpacing: 5 }
                Field { id: fc; visible: cod.tipo === "scrivi"; width: parent.width; hint: "0000"; onAccepted: cod.dice(text) }
                Row { visible: cod.tipo !== "mostra"; anchors.horizontalCenter: parent.horizontalCenter; spacing: 10; Btn { implicitHeight: Ui.hGrande; text: cod.tipo === "uguale" ? Ui.t("No") : Ui.t("Annulla"); onClicked: cod.dice("") } Btn { implicitHeight: Ui.hGrande; main: true; text: cod.tipo === "uguale" ? Ui.t("Sì, è uguale") : Ui.t("Avanti"); onClicked: cod.dice(cod.tipo === "uguale" ? "si" : fc.text) } }
                Btn { visible: cod.tipo === "mostra"; anchors.horizontalCenter: parent.horizontalCenter; text: Ui.t("Chiudi"); onClicked: cod.tipo = "" }
            }
        }
    }
}
