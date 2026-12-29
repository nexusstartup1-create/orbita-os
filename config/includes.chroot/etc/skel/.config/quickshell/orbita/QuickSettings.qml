import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower

// Impostazioni rapide e notifiche (Figma "04 Impostazioni rapide e notifiche", Super+N).
// A destra il pannello, dalle cose che si toccano di più a quelle che si toccano meno: volume e luminosità, chiaro o scuro,
// connessioni, interruttori, porte verso il resto. Acceso vuol dire sempre la stessa cosa: riquadro pieno del colore d'accento.
// A sinistra le notifiche, carte libere: quelle della stessa app stanno impilate.
PanelWindow {
    id: win
    required property var shell
    required property var server

    visible: shell.quickOpen
    anchors.bottom: true
    anchors.right: true
    // sopra la barra: margine + altezza barra + margine (Figma: 84 px dal fondo)
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    margins.right: Theme.screenMargin + 12
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 400 + 16 + 356
    implicitHeight: panel.height
    color: "transparent"
    WlrLayershell.namespace: "orbita-quick"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    mask: Region { item: panel; Region { item: notifs } }
    readonly property real maxH: (screen ? screen.height : 900) - margins.bottom - 24     // su schermi bassi il pannello scorre

    readonly property bool basso: maxH < 700     // schermi da 768 in giù: testata bassa
    readonly property bool stretto: maxH < 646   // da 720 in giù: tutto un filo più raccolto, così non serve scorrere

    // ── audio ──
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var source: Pipewire.defaultAudioSource
    PwObjectTracker { objects: [win.sink, win.source] }
    readonly property bool sinkOk: sink !== null && sink.audio !== null
    readonly property bool sourceOk: source !== null && source.audio !== null
    readonly property bool muto: sinkOk && (sink.audio.muted || sink.audio.volume < 0.005)
    readonly property bool micOn: sourceOk && !source.audio.muted
    // le liste servono solo quando si guardano
    readonly property var uscite: visible && scegliAudio ? Pipewire.nodes.values.filter(n => n.audio && n.isSink && !n.isStream) : []
    readonly property var ingressi: visible && scegliAudio ? Pipewire.nodes.values.filter(n => n.audio && !n.isSink && !n.isStream) : []
    property bool scegliAudio: false
    readonly property var bat: UPower.displayDevice
    readonly property bool hasBat: bat !== null && bat.isLaptopBattery

    // nome leggibile di casse e microfoni (nella VM PipeWire espone solo "Dummy Output")
    function nomeAudio(n, uscita) {
        const t = n ? n.description || n.nickname || n.name || "" : "";
        if (t === "" || /dummy/i.test(t)) return uscita ? Tr.t("Nessuna uscita audio") : Tr.t("Nessun microfono");
        if (/hdmi|displayport/i.test(t)) return Tr.t("Schermo") + " (" + (/hdmi/i.test(t) ? "HDMI" : "DisplayPort") + ")" + (t.match(/ \d+$/) || [""])[0];
        return t.replace(/ (Analog|Digital) Stereo$/, "").replace(/^Built-in Audio/, uscita ? Tr.t("Altoparlanti") : Tr.t("Microfono"));
    }
    function cosaAudio(n, uscita) {
        const t = (n.description + " " + n.nickname + " " + n.name).toLowerCase();
        return /head(phone|set)|cuffi|earbud|buds|airpods|bluez/.test(t) ? "cuffie" : !uscita ? "microfono" : /hdmi|displayport/.test(t) ? "monitor" : "cassa";
    }
    function volume(v) { if (!sinkOk) return; if (v > 0) sink.audio.muted = false; sink.audio.volume = v; }

    // luminosità con brightnessctl (assente sui computer fissi e nelle VM)
    property real bright: -1
    Process {
        id: brRead
        command: ["sh", "-c", "brightnessctl -m -c backlight 2>/dev/null | head -1 | cut -d, -f4 | tr -d %"]
        stdout: StdioCollector { onStreamFinished: { const v = parseInt(this.text); win.bright = isNaN(v) ? -1 : v / 100; } }
    }
    // mentre si trascina parte un comando alla volta, e l'ultimo valore non si perde
    property int brVoluta: -1
    function luce(v) { bright = v; brVoluta = Math.max(1, Math.round(v * 100)); if (!brWrite.running) brScrivi(); }
    function brScrivi() { if (brVoluta < 0) return; brWrite.command = ["brightnessctl", "-q", "-c", "backlight", "s", brVoluta + "%"]; brVoluta = -1; brWrite.running = true; }
    Process { id: brWrite; onExited: win.brScrivi() }

    function arrivato(o) { tastiera = true; flick.mostra(o); }     // col mouse il fuoco non si sposta: se arriva, è stato Tab
    property bool tastiera: false      // l'anello intorno a dove si è compare solo a chi usa la tastiera
    onVisibleChanged: {
        if (!visible) return;
        scegliAudio = false; flick.contentY = 0;
        brRead.running = true; ssidRead.running = true; win.shell.refreshRadios();
        cielo.saluta(); suona.restart();
        (win.sinkOk ? volSl : panel).forceActiveFocus();      // appena aperto, le frecce regolano già il volume
        tastiera = false;
    }
    // dove stanno le cose e come stanno, per le prove automatiche: qs -c orbita ipc call pannello stato
    property var posti: ({})
    IpcHandler {
        target: "pannello"
        function stato(): string {
            const d = {}, w = win.screen ? win.screen.width : 0, h = win.screen ? win.screen.height : 0;
            for (const k in win.posti) { const o = win.posti[k]; if (!o || !o.visible) continue; const q = o.mapToItem(win.contentItem, o.width / 2, o.height / 2); d[k] = [Math.round(w - win.margins.right - win.width + q.x), Math.round(h - win.margins.bottom - win.height + q.y), Math.round(o.width)]; }
            return JSON.stringify({ dove: d, volume: win.sinkOk ? Math.round(win.sink.audio.volume * 100) : -1, volumeVisto: Math.round(volSl.v * 100), muto: win.sinkOk && win.sink.audio.muted, uscita: win.nomeAudio(win.sink, true), microfono: win.nomeAudio(win.source, false), micOn: win.micOn,
                luce: Math.round(win.bright * 100), scegli: win.scegliAudio, alto: Math.round(panel.height), contenuto: Math.round(col.implicitHeight + 32), massimo: win.maxH });
        }
    }

    // nome della rete Wi-Fi a cui sei collegato
    property string ssid: ""
    Process {
        id: ssidRead
        command: ["sh", "-c", "LC_ALL=C nmcli -t -f active,ssid dev wifi 2>/dev/null | sed -n 's/^yes://p' | head -1"]
        stdout: StdioCollector { onStreamFinished: win.ssid = this.text.trim() }
    }
    function openApp(cmd) { win.shell.quickOpen = false; Quickshell.execDetached(cmd); }

    function fmtTime(s) {
        if (!(s > 0)) return "";
        const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60);
        return h > 0 ? Tr.t("%1 h %2 min", h, m) : Tr.t("%1 min", m);
    }

    // ── pannello ──
    Glass {
        id: panel
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        width: 400
        height: Math.min(win.maxH, col.implicitHeight + 32)
        radius: 34
        amount: 0.9
        focus: true
        Keys.onEscapePressed: { if (win.scegliAudio) win.scegliAudio = false; else win.shell.quickOpen = false; }
        HoverHandler { onHoveredChanged: if (hovered) win.tastiera = false }

        Flickable {
        id: flick
        anchors.fill: parent; anchors.margins: 1; anchors.topMargin: 15; anchors.bottomMargin: 15      // scorrendo non esce dagli angoli tondi
        contentHeight: col.implicitHeight + 2
        interactive: contentHeight > height + 1
        clip: interactive
        boundsBehavior: Flickable.StopAtBounds
        // con la tastiera si arriva anche a quello che è rimasto fuori
        function mostra(o) { if (!interactive) return; let p = o; while (p && p !== col) p = p.parent; if (!p) return; const y = o.mapToItem(col, 0, 0).y + col.y; if (y < contentY + 8) contentY = Math.max(0, y - 14); else if (y + o.height > contentY + height - 8) contentY = Math.min(contentHeight - height, y + o.height - height + 14); }
        Column {
            id: col
            x: 15
            width: parent.width - 30
            spacing: win.stretto ? 8 : 10

            Cielo { id: cielo; width: parent.width }

            // ── volume ──
            Column {
                width: parent.width; spacing: 6
                Item {
                    width: parent.width; height: 28
                    Text { x: 4; anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Volume"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Bold }
                    // da dove esce il suono: si sceglie qui, senza aprire un'altra finestra
                    Premi {
                        id: doveBtn
                        anchors.right: parent.right; height: 28; radius: height / 2; width: Math.min(parent.width - 110, doveT.implicitWidth + 40)
                        color: win.scegliAudio ? win.pieno : sopra ? Theme.surface700 : Theme.scnt
                        nome: Tr.t("Da dove esce il suono") + ": " + doveT.text
                        onClicked: win.scegliAudio = !win.scegliAudio
                        Component.onCompleted: win.posti.scegli = this
                        Text { id: doveT; x: 13; width: parent.width - 40; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.nomeAudio(win.sink, true); color: win.scegliAudio ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                        Glyph { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; path: Icons.chevron; size: 12; stroke: 2.6; rotation: win.scegliAudio ? -90 : 90; color: win.scegliAudio ? Theme.inkOnAccent : Theme.inkMuted }
                    }
                }
                M3Slider {
                    id: volSl
                    width: parent.width; enabled: win.sinkOk
                    nome: Tr.t("Volume"); cosa: !win.sinkOk || win.muto ? "b-vol-no" : v < 0.34 ? "b-vol-0" : v < 0.67 ? "b-vol-1" : "b-vol-2"
                    premibile: true; muto: win.muto; rotella: !flick.moving; anello: win.tastiera
                    value: win.sinkOk ? win.sink.audio.volume : 0
                    onMoved: v => win.volume(v)
                    onPremuto: { if (win.sink.audio.volume < 0.005) win.volume(0.3); else win.sink.audio.muted = !win.sink.audio.muted; }
                    onActiveFocusChanged: if (activeFocus && !premuta) win.arrivato(this)
                    Component.onCompleted: win.posti.volume = this
                }
            }

            // Sotto: le impostazioni, oppure la scelta di casse e microfono al loro posto. Il pannello non cambia altezza,
            // così il volume non scappa da sotto il mouse.
            Item {
                width: parent.width
                height: Math.max(sotto.implicitHeight, win.scegliAudio ? audioCol.implicitHeight : 0)
                Column {
                    id: sotto
                    width: parent.width; spacing: col.spacing
                    visible: !win.scegliAudio

                    Column {
                        visible: win.bright >= 0
                        width: parent.width; spacing: 6
                        Text { visible: !win.basso; x: 4; text: Tr.t("Luminosità"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Bold }
                        M3Slider {
                            width: parent.width
                            nome: Tr.t("Luminosità"); cosa: "sole"; minimo: 0.01; rotella: !flick.moving; anello: win.tastiera
                            value: Math.max(0, win.bright)
                            onMoved: v => win.luce(v)
                            onActiveFocusChanged: if (activeFocus && !premuta) win.arrivato(this)
                            Component.onCompleted: win.posti.luce = this
                        }
                    }
                    // ── chiaro, scuro o automatico: tutti e tre in vista ──
                    Rectangle {
                        width: parent.width; height: 50; radius: height / 2; color: Theme.scnt
                        Row {
                            x: 4; y: 4
                            Tema { modo: "chiaro"; title: Tr.t("Chiaro"); cosa: "sole" }
                            Tema { modo: "scuro"; title: Tr.t("Scuro"); cosa: "luna" }
                            Tema { modo: "auto"; title: Tr.t("Automatico"); cosa: "orologio" }
                        }
                    }
                    // ── connessioni; la freccia porta alle loro impostazioni ──
                    Row {
                        spacing: 8
                        Grande { cosa: "wifi"; title: "Wi-Fi"; sub: !win.shell.wifiOn ? Tr.t("Spento") : (win.ssid !== "" ? win.ssid : Tr.t("Acceso")); on: win.shell.wifiOn
                                 onClicked: { Quickshell.execDetached(["nmcli", "radio", "wifi", win.shell.wifiOn ? "off" : "on"]); win.shell.wifiOn = !win.shell.wifiOn; }
                                 onDettagli: win.openApp(["orbita-impostazioni", "rete"]) }
                        Grande { cosa: "bluetooth"; title: "Bluetooth"; sub: win.shell.btOn ? Tr.t("Acceso") : Tr.t("Spento"); on: win.shell.btOn
                                 onClicked: { Quickshell.execDetached(["bluetoothctl", "power", win.shell.btOn ? "off" : "on"]); win.shell.btOn = !win.shell.btOn; }
                                 onDettagli: win.openApp(["orbita-impostazioni", "bluetooth"]) }
                    }
                    // ── interruttori ──
                    Grid {
                        columns: 3; spacing: 8
                        Interruttore { id: iMic; title: Tr.t("Microfono"); cosa: "microfono"; on: win.micOn; enabled: win.sourceOk; onClicked: win.source.audio.muted = !win.source.audio.muted }
                        Interruttore { title: Tr.t("Non disturbare"); cosa: "campana"; on: win.shell.quiet; sub: win.shell.dnd ? win.shell.modeInfo.name : win.shell.quiet ? Tr.t("Silenzio di notte") : ""; onClicked: win.shell.setMode(win.shell.dnd ? "" : "silenzio") }
                        Interruttore { title: Tr.t("Suoni"); cosa: "musica"; on: win.shell.soundsOn; onClicked: win.shell.setSounds(!win.shell.soundsOn) }
                        Interruttore { title: "Firewall"; cosa: "scudo"; on: win.shell.fwOn; onClicked: win.shell.secToggle("orbita-firewall") }
                        Interruttore { title: "VPN"; cosa: "chiave"; on: win.shell.vpnName !== "off"; sub: on ? win.shell.vpnName : ""; onClicked: win.shell.secToggle("orbita-vpn") }
                        Interruttore { title: Tr.t("Rete Tor"); cosa: "cipolla"; on: win.shell.torOn; onClicked: win.shell.secToggle("orbita-tor") }
                    }
                    // ── dove si va da qui ──
                    Grid {
                        columns: 3; rowSpacing: 2; columnSpacing: 8
                        Via { cosa: "finestre"; title: Tr.t("Finestre"); onClicked: { win.shell.closeAll(); win.shell.overviewOpen = true; } }
                        Via { cosa: "rullo"; title: Tr.t("Personalizza"); onClicked: win.shell.setup() }
                        Via { cosa: "razzo"; title: Tr.t("Aggiornamenti"); nuovo: win.shell.updateReady; onClicked: win.shell.openSheet("updates") }
                        Via { cosa: "telefono"; title: Tr.t("Telefono"); onClicked: win.shell.openSheet("telefono") }
                        Via { cosa: "disco"; title: Tr.t("Backup"); onClicked: win.shell.openSheet("backup") }
                        Via { cosa: "scatola"; title: Tr.t("Riporta i file"); onClicked: win.shell.openSheet("riporta") }
                    }
                }
                Column {
                    id: audioCol
                    width: parent.width; spacing: 6
                    visible: win.scegliAudio
                    Titolo { text: Tr.t("Da dove esce il suono") }
                    Repeater { model: win.uscite; Scelta { required property var modelData; required property int index; nodo: modelData; uscita: true; scelto: modelData === win.sink; onClicked: Pipewire.preferredDefaultAudioSink = modelData; Component.onCompleted: win.posti["uscita" + index] = this } }
                    Vuoto { visible: win.uscite.length === 0; text: Tr.t("Nessuna uscita audio") }
                    Titolo { text: Tr.t("Microfono"); topPadding: 8 }
                    Repeater { model: win.ingressi; Scelta { required property var modelData; required property int index; nodo: modelData; uscita: false; scelto: modelData === win.source; onClicked: Pipewire.preferredDefaultAudioSource = modelData; Component.onCompleted: win.posti["ingresso" + index] = this } }
                    Vuoto { visible: win.ingressi.length === 0; text: Tr.t("Nessun microfono") }
                    M3Slider {
                        visible: win.sourceOk
                        width: parent.width
                        nome: Tr.t("Microfono"); cosa: "microfono"; premibile: true; muto: win.sourceOk && win.source.audio.muted; rotella: !flick.moving; anello: win.tastiera
                        value: win.sourceOk ? win.source.audio.volume : 0
                        onMoved: v => { if (v > 0) win.source.audio.muted = false; win.source.audio.volume = v; }
                        onPremuto: win.source.audio.muted = !win.source.audio.muted
                        onActiveFocusChanged: if (activeFocus && !premuta) win.arrivato(this)
                        Component.onCompleted: win.posti.livelloMic = this
                    }
                    Item { width: 1; height: 2 }
                    Premi {
                        width: parent.width; height: 44; radius: height / 2; color: sopra ? Theme.surface700 : Theme.scnt
                        nome: Tr.t("Altre impostazioni"); onClicked: win.openApp(["orbita-impostazioni", "audio"])
                        Component.onCompleted: win.posti.altreAudio = this
                        Cosa { x: 12; anchors.verticalCenter: parent.verticalCenter; nome: "ingranaggio"; size: 28 }
                        Text { x: 50; anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Altre impostazioni"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
                        Glyph { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; path: Icons.chevron; size: 13; stroke: 2.4; color: Theme.inkMuted }
                    }
                }
            }
        }
        }
        // su schermi bassi: quanto manca da vedere
        Rectangle { visible: flick.interactive; anchors.right: parent.right; anchors.rightMargin: 5; width: 4; radius: width / 2; color: Theme.alpha(Theme.ink, 0.28)
            height: Math.max(30, flick.height * flick.visibleArea.heightRatio - 44); y: 22 + (panel.height - 44 - height) * (flick.contentY / Math.max(1, flick.contentHeight - flick.height)) }
    }

    // ── centro notifiche: storico raggruppato per app, e "di notte" in silenzio ──
    readonly property var groups: {
        const g = [], at = {};
        for (const e of win.shell.notifLog) { if (at[e.app] === undefined) { at[e.app] = g.length; g.push({ app: e.app, icona: e.icona, voci: [] }); } g[at[e.app]].voci.push(e); }
        return g;
    }
    property string openGroup: ""
    function ago(t) {
        const d = new Date(t), now = new Date(), m = Math.floor((now - d) / 60000);
        if (m < 1) return Tr.t("adesso");
        if (m < 60) return Tr.t("%1 min fa", m);
        return d.toDateString() === now.toDateString() ? Qt.formatTime(d, "H:mm") : Tr.data(d, "d MMM");
    }
    // Le notifiche non stanno in un riquadro: sono carte appoggiate sulla scrivania, dalla più recente
    Item {
        id: notifs
        anchors.right: panel.left
        anchors.rightMargin: 16
        anchors.bottom: parent.bottom
        width: 356
        height: Math.min(panel.height, nHead.height + 10 + (list.count ? list.contentHeight + 10 : 0) + night.height)
        Glass {
            id: nHead
            width: parent.width; height: list.count ? 56 : 96; radius: list.count ? 28 : 30; amount: 0.9
            Cosa { id: nCamp; x: list.count ? 14 : 18; anchors.verticalCenter: parent.verticalCenter; nome: "campana"; size: list.count ? 34 : 68; transformOrigin: Item.Top
                   // un rintocco quando si apre, poi sta ferma
                   SequentialAnimation { id: suona; NumberAnimation { target: nCamp; property: "rotation"; to: 9; duration: Theme.medio; easing.type: Easing.OutCubic } NumberAnimation { target: nCamp; property: "rotation"; to: -7; duration: Theme.lungo; easing.type: Easing.InOutSine } NumberAnimation { target: nCamp; property: "rotation"; to: 4; duration: Theme.lungo; easing.type: Easing.InOutSine } NumberAnimation { target: nCamp; property: "rotation"; to: 0; duration: Theme.medio; easing.type: Easing.InOutSine } } }
            Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: nCamp.right; anchors.leftMargin: list.count ? 10 : 16; text: list.count ? Tr.t("Notifiche") : Tr.t("Nessuna notifica"); color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: list.count ? 17 : 19; font.weight: Font.Bold }
            Bottone { visible: list.count > 0; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; height: 32; text: Tr.t("Cancella tutto"); onClicked: win.shell.dropNotif(() => true) }
        }
        ListView {
            id: list
            anchors.top: nHead.bottom; anchors.topMargin: 10
            anchors.bottom: night.top; anchors.bottomMargin: 10
            width: parent.width
            clip: true; spacing: 10
            boundsBehavior: Flickable.StopAtBounds
            model: win.groups
            delegate: Rectangle {
                id: card
                required property var modelData
                readonly property bool open: win.openGroup === modelData.app
                readonly property var shown: open ? modelData.voci : modelData.voci.slice(0, 1)
                readonly property int sotto: open ? 0 : Math.min(2, modelData.voci.length - 1)      // le altre si vedono spuntare da dietro
                width: ListView.view.width
                height: gBody.implicitHeight + 28 + sotto * 8
                color: "transparent"
                Repeater { model: card.sotto; Rectangle { required property int index; z: -1 - index; x: 14 * (index + 1); width: card.width - 28 * (index + 1); height: 50; y: card.height - height - 8 * (card.sotto - 1 - index); radius: 24; color: Theme.dark ? Qt.darker(Theme.space950, 1.18 + index * 0.18) : Qt.darker(Theme.space950, 1.05 + index * 0.05); border.width: 1; border.color: Theme.line } }
                Rectangle { width: parent.width; height: gBody.implicitHeight + 28; radius: 26; color: cardHover.hovered ? Theme.surface800 : Theme.space950; border.width: 1; border.color: Theme.alpha(Theme.line, 0.9); Behavior on color { ColorAnimation { duration: Theme.breve } } }
                HoverHandler { id: cardHover }
                MouseArea { anchors.fill: parent; enabled: card.modelData.voci.length > 1; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.openGroup = card.open ? "" : card.modelData.app }
                Column {
                    id: gBody
                    x: 14; y: 14
                    width: parent.width - 28
                    spacing: 8
                    Item {
                        width: parent.width; height: 42
                        AppIcon { id: gi; size: 42; fill: Theme.accent; glyph: Icons.bell; iconName: card.modelData.icona }
                        Text { horizontalAlignment: Text.AlignLeft; anchors.left: gi.right; anchors.leftMargin: 10; anchors.right: gRight.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: card.modelData.app; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold }
                        Row {
                            id: gRight
                            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                            Text { anchors.verticalCenter: parent.verticalCenter; visible: card.modelData.voci.length > 1; text: card.open ? Tr.t("Chiudi") : "+" + (card.modelData.voci.length - 1); color: Theme.accent; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                            Item {
                                width: 22; height: 22
                                opacity: cardHover.hovered ? 1 : 0.7
                                Accessible.role: Accessible.Button; Accessible.name: Tr.t("Cancella tutto") + ", " + card.modelData.app; Accessible.onPressAction: win.shell.dropNotif(e => e.app === card.modelData.app)
                                Glyph { anchors.centerIn: parent; path: Icons.close; size: 13; stroke: 2.2; color: Theme.inkMuted }
                                MouseArea { anchors.fill: parent; anchors.margins: -5; cursorShape: Qt.PointingHandCursor; onClicked: { const a = card.modelData.app; win.shell.dropNotif(e => e.app === a); } }
                            }
                        }
                    }
                    Repeater {
                        model: card.shown
                        Column {
                            id: voce
                            required property var modelData
                            readonly property var live: win.shell.liveNotif(modelData.id)
                            width: gBody.width
                            spacing: 1
                            Item {
                                width: parent.width; height: vt.implicitHeight
                                Text { horizontalAlignment: Text.AlignLeft; id: vt; width: parent.width - va.implicitWidth - 8; elide: Text.ElideRight; text: voce.modelData.titolo; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
                                Text { id: va; anchors.right: parent.right; text: win.visible ? win.ago(voce.modelData.ora) : ""; color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
                            }
                            Text { horizontalAlignment: Text.AlignLeft; visible: text !== ""; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; text: voce.modelData.testo; textFormat: Text.PlainText; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; lineHeight: 1.1 }
                            Row {
                                visible: voce.live !== null && voce.live.actions.length > 0
                                topPadding: 6; spacing: 8
                                Repeater {
                                    model: voce.live ? voce.live.actions.slice(0, 2) : []
                                    Bottone { required property var modelData; height: 30; accent: true; text: modelData.text || Tr.t("Apri"); onClicked: modelData.invoke() }
                                }
                            }
                        }
                    }
                }
            }
        }
        // di notte: silenzio da solo, nella fascia scelta
        Glass {
            id: night
            anchors.bottom: parent.bottom
            width: parent.width; radius: Theme.rFinestra; amount: 0.9
            height: win.shell.nightOn ? 100 : 56
            Item {
            x: 14; y: 10; width: parent.width - 30; height: parent.height - 20
            Cosa { x: 0; y: 2; nome: "luna"; size: 32; spento: !win.shell.nightOn }
            Text { x: 42; y: 9; text: Tr.t("Silenzio di notte"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
            Premi {
                anchors.right: parent.right; y: 5
                width: 46; height: 26; radius: height / 2
                nome: Tr.t("Silenzio di notte"); Accessible.checkable: true; Accessible.checked: win.shell.nightOn
                color: win.shell.nightOn ? win.pieno : Theme.dark ? Theme.surface700 : "#A9B6C8"
                onClicked: { win.shell.nightOn = !win.shell.nightOn; win.shell.saveNight(); }
                Component.onCompleted: win.posti.notte = this
                Rectangle { y: 3; x: win.shell.nightOn ? 23 : 3; width: 20; height: 20; radius: height / 2; color: "white"; Behavior on x { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } } }
            }
            Row {
                visible: win.shell.nightOn
                y: 42; x: 4; spacing: 6
                Step { label: Tr.t("Dalle"); mins: win.shell.nightFrom; onStep: d => { win.shell.nightFrom = (win.shell.nightFrom + d + 1440) % 1440; win.shell.saveNight(); } }
                Step { label: Tr.t("Alle"); mins: win.shell.nightTo; onStep: d => { win.shell.nightTo = (win.shell.nightTo + d + 1440) % 1440; win.shell.saveNight(); } }
            }
            }
        }
    }
    component Step: Row {
        id: st
        property string label
        property int mins
        signal step(int d)
        spacing: 2
        Text { anchors.verticalCenter: parent.verticalCenter; text: st.label; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; rightPadding: 4 }
        Bottone { width: 28; height: 28; text: "−"; Accessible.name: st.label + " −"; onClicked: st.step(-30) }
        Text { anchors.verticalCenter: parent.verticalCenter; width: 44; horizontalAlignment: Text.AlignHCenter; text: win.shell.hm(st.mins); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold }
        Bottone { width: 28; height: 28; text: "+"; Accessible.name: st.label + " +"; onClicked: st.step(30) }
    }

    // ── componenti ──
    readonly property color pieno: Qt.darker(Theme.accent, 1.12)     // acceso: un filo più scuro dell'accento, così il bianco sopra si legge

    // tutto quello che si preme: mouse, Tab con Spazio o Invio, nome per il lettore di schermo
    component Premi: Rectangle {
        id: pr
        property string nome
        readonly property bool sopra: prMa.containsMouse
        readonly property bool giu: prMa.pressed
        signal clicked()
        activeFocusOnTab: enabled
        Accessible.role: Accessible.Button; Accessible.name: nome; Accessible.focusable: true; Accessible.onPressAction: clicked()
        Keys.onPressed: e => { if (e.key === Qt.Key_Space || e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { e.accepted = true; if (!e.isAutoRepeat) pr.clicked(); } }
        onActiveFocusChanged: if (activeFocus) win.arrivato(pr)
        Behavior on color { ColorAnimation { duration: Theme.breve } }
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: pr.radius + 3; color: "transparent"; border.width: 2; border.color: Theme.ink; visible: pr.activeFocus && win.tastiera }
        MouseArea { id: prMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pr.clicked() }
    }
    component Bottone: Btn {
        id: bo
        activeFocusOnTab: visible
        onActiveFocusChanged: if (activeFocus) win.tastiera = true
        Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: clicked()
        Keys.onPressed: e => { if (e.key === Qt.Key_Space || e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { e.accepted = true; bo.clicked(); } }
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: bo.radius + 3; color: "transparent"; border.width: 2; border.color: Theme.ink; visible: bo.activeFocus && win.tastiera }
    }
    component Titolo: Text { x: 4; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Bold }
    component Vuoto: Text { x: 4; height: 34; verticalAlignment: Text.AlignVCenter; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }

    // la testata: il cielo di adesso sul pianeta di Orbita, con l'ora. Si assesta quando si apre, poi sta fermo
    component Cielo: Item {
        id: ci
        height: win.stretto ? 56 : win.basso ? 60 : 100
        property real t: 0
        function saluta() { arriva.restart(); }
        NumberAnimation on t { id: arriva; running: false; from: -1; to: 0; duration: 1400; easing.type: Easing.OutCubic }
        Rectangle { id: ciForma; anchors.fill: parent; radius: 24; visible: false; layer.enabled: true }
        Item {
            anchors.fill: parent
            layer.enabled: true; layer.smooth: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: ciForma; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }
            Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Theme.dark ? "#060C26" : "#1F6FE4" } GradientStop { position: 1; color: Theme.dark ? "#1B45AE" : "#5BA3FB" } } }
            Repeater { model: Theme.dark ? 26 : 0
                Rectangle { required property int index; readonly property real a: Math.abs(Math.sin(index * 12.9898 + 1) * 43758.5453) % 1; readonly property real b: Math.abs(Math.sin(index * 78.233 + 1) * 12543.123) % 1
                    x: a * ci.width; y: b * ci.height * 0.8; width: index % 9 ? 1.6 : 2.6; height: width; radius: width / 2; color: index % 8 ? "white" : "#FFD3A0"; opacity: 0.3 + 0.5 * ((a * 5 + b) % 1) } }
            Rectangle { readonly property real d: 700; width: d; height: d; radius: d / 2; x: ci.width * 0.6 - d / 2; y: ci.height - 22
                gradient: Gradient { GradientStop { position: 0; color: Theme.dark ? "#4E93FF" : "#3D8BFA" } GradientStop { position: 0.1; color: Theme.dark ? "#173FA8" : "#1C5FE0" } }
                Rectangle { anchors.fill: parent; anchors.margins: -5; radius: width / 2; color: "transparent"; border.width: 5; border.color: Qt.rgba(0.7, 0.86, 1, 0.3) } }
            Cosa { visible: !win.basso; nome: Theme.dark ? "luna" : "sole"; size: 44; x: ci.width * 0.6 - 22; y: ci.height - 50 - ci.t * 34 }
            Cosa { visible: !win.basso && !Theme.dark; nome: "nuvola"; size: 40; opacity: 0.9; x: ci.width * 0.82 + ci.t * 40; y: ci.height - 44 }
        }
        SystemClock { id: ciOra; precision: SystemClock.Minutes }
        Text { x: 18; y: win.stretto ? 3 : win.basso ? 5 : 8; text: Qt.formatDateTime(ciOra.date, "HH:mm"); color: "white"; font.family: Theme.fontDisplay; font.pixelSize: win.basso ? 27 : 37; font.weight: Font.Bold; font.letterSpacing: -1 }
        Column {
            x: 19; y: win.stretto ? 33 : win.basso ? 36 : 54
            Text { visible: !win.basso || !win.hasBat; text: Tr.data(ciOra.date, win.basso ? "ddd d MMM" : "dddd d MMMM"); color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
            Text { visible: win.hasBat; text: win.basso ? Tr.t("Batteria") + " " + win.pila + "%" : win.testoBatteria; color: "white"; font.family: Theme.fontUi; font.pixelSize: win.basso ? 13 : 12; font.weight: Font.DemiBold }
        }
        Row {
            anchors.right: parent.right; anchors.rightMargin: 10; y: win.stretto ? 8 : 10; spacing: 8
            Premi {
                height: 40; radius: height / 2; width: Math.min(150, ciImp.implicitWidth + 52); nome: Tr.t("Impostazioni"); color: sopra ? "#FFFFFF" : "#EDF3FC"
                onClicked: win.openApp(["orbita-impostazioni"]); Component.onCompleted: win.posti.impostazioni = this
                Cosa { x: 7; anchors.verticalCenter: parent.verticalCenter; nome: "ingranaggio"; size: 28 }
                Text { id: ciImp; x: 39; width: parent.width - 49; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: Tr.t("Impostazioni"); color: "#131A26"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold }
            }
            Tasto { cosa: "lucchetto"; nome: Tr.t("Blocca lo schermo"); onClicked: { win.shell.quickOpen = false; win.shell.lock(); } Component.onCompleted: win.posti.blocca = this }
            Tasto { cosa: "accensione"; nome: Tr.t("Spegni o riavvia"); onClicked: { win.shell.quickOpen = false; Quickshell.execDetached(["orbita-powermenu"]); } Component.onCompleted: win.posti.spegni = this }
        }
    }
    readonly property int pila: hasBat ? Math.round(bat.percentage <= 1 ? bat.percentage * 100 : bat.percentage) : 0
    readonly property string testoBatteria: hasBat ? Tr.t("Batteria") + " " + pila + "%" + (bat.timeToEmpty > 0 ? " · " + fmtTime(bat.timeToEmpty) : "") : ""
    component Tasto: Premi {
        id: ta
        property string cosa
        width: 40; height: 40; radius: height / 2
        color: sopra ? "#FFFFFF" : "#EDF3FC"
        Cosa { anchors.centerIn: parent; nome: ta.cosa; size: 27; scale: ta.giu ? 0.9 : 1 }
    }

    // un terzo della scelta chiaro / scuro / automatico
    component Tema: Premi {
        id: te
        property string modo
        property string title
        property string cosa
        readonly property bool on: Theme.themeMode === modo
        width: (col.width - 8) / 3; height: 42; radius: height / 2
        color: on ? win.pieno : sopra ? Theme.surface700 : Theme.scnt
        nome: title; Accessible.role: Accessible.RadioButton; Accessible.checkable: true; Accessible.checked: on
        onClicked: if (!on) Theme.setMode(modo)
        Component.onCompleted: win.posti["tema-" + modo] = this
        Rectangle { x: 4; y: 4; width: 34; height: 34; radius: height / 2; color: te.on ? "white" : "transparent"
            Cosa { anchors.centerIn: parent; nome: te.cosa; size: 27 } }
        Text { x: 43; width: parent.width - 48; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; text: te.title; color: te.on ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold }
    }

    // Wi-Fi e Bluetooth
    component Grande: Premi {
        id: gr
        property string cosa
        property string title
        property string sub
        property bool on: false
        signal dettagli()
        width: (col.width - 8) / 2; height: 62; radius: 24
        color: on ? win.pieno : sopra ? Theme.surface700 : Theme.scnt
        nome: title + ", " + sub; Accessible.checkable: true; Accessible.checked: on
        Component.onCompleted: win.posti[cosa] = this
        Rectangle { x: 8; y: 8; width: 46; height: 46; radius: height / 2; color: gr.on ? "white" : Theme.space950
            Cosa { anchors.centerIn: parent; nome: gr.cosa; size: 35; spento: !gr.on; scale: gr.giu ? 0.9 : 1 } }
        Column {
            x: 62; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 62 - 36
            Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 11; text: gr.title; color: gr.on ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Bold }
            Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: gr.sub; color: gr.on ? Theme.inkOnAccent : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
        }
        Premi {
            anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 44; radius: width / 2
            color: sopra ? Theme.alpha(gr.on ? "#FFFFFF" : Theme.ink, 0.18) : "transparent"
            nome: gr.title + ", " + Tr.t("Altre impostazioni"); onClicked: gr.dettagli()
            Component.onCompleted: win.posti[gr.cosa + "Dettagli"] = this
            Glyph { anchors.centerIn: parent; path: Icons.chevron; size: 14; stroke: 2.6; color: gr.on ? Theme.inkOnAccent : Theme.inkMuted }
        }
    }

    // un interruttore: oggetto, stato a parole e nome. Pieno = acceso, grigio = spento
    component Interruttore: Premi {
        id: t
        property string title
        property string cosa
        property bool on: false
        property string sub: ""         // al posto di "Acceso", quando c'è qualcosa di più preciso da dire
        readonly property string stato: on ? sub || Tr.t("Acceso") : Tr.t("Spento")
        width: (col.width - 16) / 3; height: win.stretto ? 64 : 70; radius: 20
        opacity: enabled ? 1 : 0.55
        color: on ? win.pieno : sopra ? Theme.surface700 : Theme.scnt
        nome: title + ", " + stato; Accessible.checkable: true; Accessible.checked: on
        Component.onCompleted: win.posti[cosa] = this
        Rectangle { x: 8; y: 7; width: 36; height: 36; radius: height / 2; color: t.on ? "white" : Theme.space950
            Cosa { anchors.centerIn: parent; nome: t.cosa; size: 27; spento: !t.on; scale: t.giu ? 0.88 : 1 } }
        Text { x: 50; y: 7; width: parent.width - 56; height: 36; verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignLeft; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: 0.95; textFormat: Text.PlainText; text: t.stato; color: t.on ? Theme.inkOnAccent : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.Medium }
        Text { x: 11; width: parent.width - 18; anchors.bottom: parent.bottom; anchors.bottomMargin: win.stretto ? 4 : 7; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; text: t.title; color: t.on ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold }
    }

    // le porte verso altri pannelli: senza riquadro, così non sembrano interruttori
    component Via: Premi {
        id: vi
        property string cosa
        property string title
        property bool nuovo: false
        width: (col.width - 16) / 3; height: win.stretto ? 51 : 56; radius: Theme.rL
        color: sopra ? Theme.surface700 : "transparent"
        nome: title
        Component.onCompleted: win.posti[cosa] = this
        Cosa { id: viC; anchors.horizontalCenter: parent.horizontalCenter; y: win.stretto ? 2 : 4; nome: vi.cosa; size: 31; scale: vi.giu ? 0.9 : 1 }
        Rectangle { visible: vi.nuovo; x: viC.x + 25; y: 3; width: 12; height: 12; radius: height / 2; color: Theme.danger; border.width: 2; border.color: Theme.space950 }
        Text { x: 4; width: parent.width - 8; anchors.bottom: parent.bottom; anchors.bottomMargin: 4; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; text: vi.title; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
    }

    // una cassa o un microfono tra cui scegliere
    component Scelta: Premi {
        id: sc
        property var nodo
        property bool uscita: true
        property bool scelto: false
        width: col.width; height: 46; radius: height / 2
        color: scelto ? win.pieno : sopra ? Theme.surface700 : Theme.scnt
        nome: win.nomeAudio(nodo, uscita); Accessible.role: Accessible.RadioButton; Accessible.checkable: true; Accessible.checked: scelto
        Rectangle { x: 5; y: 5; width: 36; height: 36; radius: height / 2; color: sc.scelto ? "white" : Theme.space950
            Cosa { anchors.centerIn: parent; nome: win.cosaAudio(sc.nodo, sc.uscita); size: 27 } }
        Text { x: 51; width: parent.width - 51 - 40; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; textFormat: Text.PlainText; text: sc.nome; color: sc.scelto ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
        Glyph { visible: sc.scelto; anchors.right: parent.right; anchors.rightMargin: 15; anchors.verticalCenter: parent.verticalCenter; path: Icons.check; size: 16; stroke: 2.8; color: Theme.inkOnAccent }
    }
}
