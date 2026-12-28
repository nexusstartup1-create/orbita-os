import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower

// Impostazioni rapide e notifiche (Figma "04 Impostazioni rapide e notifiche", Super+N).
// A destra il pannello: in cima il cielo di adesso con l'ora, poi gli oggetti 3D di Orbita, a colori quando sono accesi.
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

    PwObjectTracker { objects: [Pipewire.defaultAudioSink, Pipewire.defaultAudioSource] }
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var source: Pipewire.defaultAudioSource
    readonly property bool micOn: source !== null && source.audio !== null && !source.audio.muted
    readonly property var bat: UPower.displayDevice
    readonly property bool hasBat: bat !== null && bat.isLaptopBattery

    // nome leggibile dell'uscita audio (nella VM PipeWire espone solo "Dummy Output")
    function outputName() {
        if (!win.sink) return "";
        const n = win.sink.description || win.sink.nickname || win.sink.name || "";
        if (n === "" || /dummy/i.test(n)) return Tr.t("Nessuna uscita audio");
        return n.replace(/ Analog Stereo$/, "").replace(/^Built-in Audio/, Tr.t("Altoparlanti"));
    }

    // luminosità con brightnessctl (assente sui computer fissi e nelle VM)
    property real bright: -1
    Process {
        id: brRead
        command: ["sh", "-c", "brightnessctl -m -c backlight 2>/dev/null | head -1 | cut -d, -f4 | tr -d %"]
        stdout: StdioCollector { onStreamFinished: { const v = parseInt(this.text); win.bright = isNaN(v) ? -1 : v / 100; } }
    }
    onVisibleChanged: if (visible) { brRead.running = true; ssidRead.running = true; win.shell.refreshRadios(); }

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
        Keys.onEscapePressed: win.shell.quickOpen = false

        Flickable {
        anchors.fill: parent; anchors.margins: 1
        contentHeight: col.implicitHeight + 32
        interactive: contentHeight > height
        clip: interactive
        boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            x: 15; y: 15
            width: parent.width - 30
            spacing: 8

            Cielo { width: parent.width }

            // ── connessioni: accese diventano blu piene; la freccia porta alle loro impostazioni ──
            Row {
                spacing: 8
                Grande { cosa: "wifi"; title: "Wi-Fi"; sub: !win.shell.wifiOn ? Tr.t("Spento") : (win.ssid !== "" ? win.ssid : Tr.t("Acceso")); on: win.shell.wifiOn
                         onToggled: { Quickshell.execDetached(["nmcli", "radio", "wifi", win.shell.wifiOn ? "off" : "on"]); win.shell.wifiOn = !win.shell.wifiOn; }
                         onDettagli: win.openApp(["orbita-impostazioni", "rete"]) }
                Grande { cosa: "bluetooth"; title: "Bluetooth"; sub: win.shell.btOn ? Tr.t("Acceso") : Tr.t("Spento"); on: win.shell.btOn
                         onToggled: { Quickshell.execDetached(["bluetoothctl", "power", win.shell.btOn ? "off" : "on"]); win.shell.btOn = !win.shell.btOn; }
                         onDettagli: win.openApp(["orbita-impostazioni", "bluetooth"]) }
            }
            // ── il resto: un disco per cosa. Acceso ha l'anello e i colori, spento si ritira ──
            Grid {
                width: parent.width
                columns: 4; rowSpacing: 10; topPadding: 8; bottomPadding: 4
                Disco { title: "Firewall"; cosa: "scudo"; on: win.shell.fwOn; onToggled: win.shell.secToggle("orbita-firewall") }
                Disco { title: win.shell.vpnName !== "off" ? win.shell.vpnName : "VPN"; cosa: "chiave"; on: win.shell.vpnName !== "off"; onToggled: win.shell.secToggle("orbita-vpn") }
                Disco { title: Tr.t("Rete Tor"); cosa: "cipolla"; on: win.shell.torOn; onToggled: win.shell.secToggle("orbita-tor") }
                Disco { title: Tr.t("Microfono"); cosa: "microfono"; on: win.micOn
                        onToggled: { if (win.source && win.source.audio) win.source.audio.muted = !win.source.audio.muted; } }
                Disco { title: win.shell.dnd ? win.shell.modeInfo.name : Tr.t("Non disturbare"); cosa: "campana"; on: win.shell.quiet; onToggled: win.shell.setMode(win.shell.dnd ? "" : "silenzio") }
                // un clic passa al prossimo: automatico → scuro → chiaro
                Disco { title: Theme.themeMode === "auto" ? Tr.t("Segue il sole") : Theme.themeMode === "scuro" ? Tr.t("Scuro") : Tr.t("Chiaro"); cosa: Theme.dark ? "luna" : "sole"; on: true
                        onToggled: Theme.setMode(Theme.themeMode === "auto" ? "scuro" : Theme.themeMode === "scuro" ? "chiaro" : "auto") }
                Disco { title: Tr.t("Suoni"); cosa: "musica"; on: win.shell.soundsOn; onToggled: win.shell.setSounds(!win.shell.soundsOn) }
                Disco { title: Tr.t("Finestre"); cosa: "finestre"; azione: true; onToggled: { win.shell.closeAll(); win.shell.overviewOpen = true; } }
            }

            Slider {
                visible: win.bright >= 0
                label: Tr.t("Luminosità")
                cosa: "sole"
                value: Math.max(0, win.bright)
                onMoved: v => Quickshell.execDetached(["brightnessctl", "s", Math.max(1, Math.round(v * 100)) + "%"])
            }
            Slider {
                visible: win.sink !== null && win.sink.audio !== null
                label: (win.sink && win.sink.audio && win.sink.audio.muted) ? Tr.t("Volume") + " · " + Tr.t("Muto") : Tr.t("Volume")
                dove: win.outputName()
                cosa: "cassa"
                value: (win.sink && win.sink.audio) ? Math.min(1, win.sink.audio.volume) : 0
                onMoved: v => { if (win.sink && win.sink.audio) { win.sink.audio.muted = false; win.sink.audio.volume = v; } }
                onDettagli: win.openApp(["orbita-impostazioni", "audio"])
            }

            // ── dove si va da qui ──
            Grid {
                width: parent.width; topPadding: 6
                columns: 2; spacing: 8
                Via { cosa: "ingranaggio"; title: Tr.t("Impostazioni"); onClicked: win.openApp(["orbita-impostazioni"]) }
                Via { cosa: "razzo"; title: Tr.t("Aggiornamenti"); nuovo: win.shell.updateReady; onClicked: win.shell.openSheet("updates") }
                Via { cosa: "rullo"; title: Tr.t("Personalizza"); onClicked: win.shell.setup() }
                Via { cosa: "disco"; title: Tr.t("Backup"); onClicked: win.shell.openSheet("backup") }
                Via { cosa: "telefono"; title: Tr.t("Telefono"); onClicked: win.shell.openSheet("telefono") }
                Via { cosa: "scatola"; title: Tr.t("Riporta i file"); onClicked: win.shell.openSheet("riporta") }
            }
        }
        }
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
                   SequentialAnimation on rotation { running: win.visible; loops: Animation.Infinite
                       NumberAnimation { to: 9; duration: 420; easing.type: Easing.OutSine } NumberAnimation { to: -7; duration: 640; easing.type: Easing.InOutSine } NumberAnimation { to: 4; duration: 560; easing.type: Easing.InOutSine } NumberAnimation { to: 0; duration: 420; easing.type: Easing.InOutSine } PauseAnimation { duration: 3200 } } }
            Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: nCamp.right; anchors.leftMargin: list.count ? 10 : 16; text: list.count ? Tr.t("Notifiche") : Tr.t("Nessuna notifica"); color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: list.count ? 17 : 19; font.weight: Font.Bold }
            Btn { visible: list.count > 0; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; height: 32; text: Tr.t("Cancella tutto"); onClicked: win.shell.dropNotif(() => true) }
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
                Rectangle { width: parent.width; height: gBody.implicitHeight + 28; radius: 26; color: cardHover.hovered ? Theme.surface800 : Theme.space950; border.width: 1; border.color: Theme.alpha(Theme.line, 0.9); Behavior on color { ColorAnimation { duration: 140 } } }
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
                        Text { horizontalAlignment: Text.AlignLeft; anchors.left: gi.right; anchors.leftMargin: 10; anchors.right: gRight.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: card.modelData.app; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Bold }
                        Row {
                            id: gRight
                            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                            Text { anchors.verticalCenter: parent.verticalCenter; visible: card.modelData.voci.length > 1; text: card.open ? Tr.t("Chiudi") : "+" + (card.modelData.voci.length - 1); color: Theme.accent; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
                            Item {
                                width: 22; height: 22
                                opacity: cardHover.hovered ? 1 : 0.45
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
                                Text { horizontalAlignment: Text.AlignLeft; id: vt; width: parent.width - va.implicitWidth - 8; elide: Text.ElideRight; text: voce.modelData.titolo; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold }
                                Text { id: va; anchors.right: parent.right; text: win.visible ? win.ago(voce.modelData.ora) : ""; color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: 12 }
                            }
                            Text { horizontalAlignment: Text.AlignLeft; visible: text !== ""; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; text: voce.modelData.testo; textFormat: Text.PlainText; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 13; lineHeight: 1.1 }
                            Row {
                                visible: voce.live !== null && voce.live.actions.length > 0
                                topPadding: 6; spacing: 8
                                Repeater {
                                    model: voce.live ? voce.live.actions.slice(0, 2) : []
                                    Btn { required property var modelData; height: 30; accent: true; text: modelData.text || Tr.t("Apri"); onClicked: modelData.invoke() }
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
            width: parent.width; radius: 28; amount: 0.9
            height: win.shell.nightOn ? 100 : 56
            Item {
            x: 14; y: 10; width: parent.width - 30; height: parent.height - 20
            Cosa { x: 0; y: 2; nome: "luna"; size: 32; spento: !win.shell.nightOn }
            Text { x: 42; y: 9; text: Tr.t("Silenzio di notte"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold }
            Rectangle {
                anchors.right: parent.right; y: 5
                width: 46; height: 26; radius: 13
                color: win.shell.nightOn ? Theme.accent : Theme.surface700
                Behavior on color { ColorAnimation { duration: 160 } }
                Rectangle { y: 3; x: win.shell.nightOn ? 23 : 3; width: 20; height: 20; radius: 10; color: "white"; Behavior on x { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } } }
                MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: { win.shell.nightOn = !win.shell.nightOn; win.shell.saveNight(); } }
            }
            Row {
                visible: win.shell.nightOn
                y: 42; x: 4; spacing: 6
                Step { label: "dalle"; mins: win.shell.nightFrom; onStep: d => { win.shell.nightFrom = (win.shell.nightFrom + d + 1440) % 1440; win.shell.saveNight(); } }
                Step { label: "alle"; mins: win.shell.nightTo; onStep: d => { win.shell.nightTo = (win.shell.nightTo + d + 1440) % 1440; win.shell.saveNight(); } }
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
        Text { anchors.verticalCenter: parent.verticalCenter; text: st.label; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 13; rightPadding: 4 }
        Btn { width: 28; height: 28; text: "−"; onClicked: st.step(-30) }
        Text { anchors.verticalCenter: parent.verticalCenter; width: 44; horizontalAlignment: Text.AlignHCenter; text: win.shell.hm(st.mins); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Bold }
        Btn { width: 28; height: 28; text: "+"; onClicked: st.step(30) }
    }

    // ── componenti ──
    // la testata: il cielo di adesso sul pianeta di Orbita, con l'ora
    component Cielo: Item {
        id: ci
        height: 146
        property real t: 0
        NumberAnimation on t { running: win.visible; from: 0; to: 600; duration: 600000; loops: Animation.Infinite }
        Rectangle { id: ciForma; anchors.fill: parent; radius: 24; visible: false; layer.enabled: true }
        Item {
            anchors.fill: parent
            layer.enabled: true; layer.smooth: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: ciForma; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }
            Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Theme.dark ? "#060C26" : "#2F7FF2" } GradientStop { position: 1; color: Theme.dark ? "#1B45AE" : "#9CCBFF" } } }
            Repeater { model: Theme.dark ? 34 : 0
                Rectangle { required property int index; readonly property real a: Math.abs(Math.sin(index * 12.9898 + 1) * 43758.5453) % 1; readonly property real b: Math.abs(Math.sin(index * 78.233 + 1) * 12543.123) % 1
                    x: a * ci.width; y: b * 104; width: index % 9 ? 1.6 : 2.6; height: width; radius: width / 2; color: index % 8 ? "white" : "#FFD3A0"; opacity: (0.3 + 0.5 * ((a * 5 + b) % 1)) * (0.75 + 0.25 * Math.sin(ci.t * 2 + index)) } }
            Repeater { model: 2; Rectangle { required property int index; readonly property real d: 760 + index * 96; width: d; height: d; radius: d / 2; x: ci.width * 0.62 - d / 2; y: 76 - index * 42; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.2) } }
            Repeater { model: Theme.dark ? 0 : 3; Cosa { required property int index; nome: "nuvola"; size: [62, 40, 50][index]; opacity: 0.8; y: [70, 12, 62][index]; x: ci.width * [0.79, 0.56, 0.50][index] + Math.sin(ci.t * [0.10, 0.07, 0.13][index] + index * 2) * 16 } }
            Cosa { nome: Theme.dark ? "luna" : "sole"; size: 74; x: ci.width - 164 + Math.sin(ci.t * 0.5) * 2; y: 48 + Math.sin(ci.t * 0.8) * 3 }
            Rectangle { readonly property real d: 700; width: d; height: d; radius: d / 2; x: ci.width * 0.62 - d / 2; y: 116
                gradient: Gradient { GradientStop { position: 0; color: Theme.dark ? "#4E93FF" : "#4C97FF" } GradientStop { position: 0.1; color: Theme.dark ? "#173FA8" : "#1C5FE0" } }
                Rectangle { anchors.fill: parent; anchors.margins: -5; radius: width / 2; color: "transparent"; border.width: 5; border.color: Qt.rgba(0.7, 0.86, 1, 0.3) } }
        }
        SystemClock { id: ciOra; precision: SystemClock.Minutes }
        Column {
            x: 20; y: 14; spacing: -4
            Text { text: Qt.formatDateTime(ciOra.date, "HH:mm"); color: "white"; font.family: Theme.fontDisplay; font.pixelSize: 54; font.weight: Font.Bold; font.letterSpacing: -1; style: Text.Raised; styleColor: Qt.rgba(0.02, 0.12, 0.4, 0.25) }
            Text { text: Tr.data(ciOra.date, "dddd d MMMM"); color: "white"; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold; style: Text.Raised; styleColor: Qt.rgba(0.02, 0.12, 0.4, 0.25) }
        }
        Text {
            x: 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; visible: win.hasBat
            text: win.hasBat ? Tr.t("Batteria") + " " + Math.round(win.bat.percentage <= 1 ? win.bat.percentage * 100 : win.bat.percentage) + "%" + (win.bat.timeToEmpty > 0 ? " · " + win.fmtTime(win.bat.timeToEmpty) : "") : ""
            color: "white"; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
        }
        Row {
            anchors.right: parent.right; anchors.rightMargin: 12; y: 12; spacing: 8
            Tasto { cosa: "lucchetto"; onClicked: { win.shell.quickOpen = false; win.shell.lock(); } }
            Tasto { cosa: "accensione"; onClicked: { win.shell.quickOpen = false; Quickshell.execDetached(["orbita-powermenu"]); } }
        }
    }
    component Tasto: Rectangle {
        id: ta
        property string cosa
        signal clicked()
        width: 40; height: 40; radius: 20
        color: Qt.rgba(1, 1, 1, taMa.containsMouse ? 1 : 0.88)
        Behavior on color { ColorAnimation { duration: 140 } }
        Cosa { anchors.centerIn: parent; nome: ta.cosa; size: 27; scale: taMa.pressed ? 0.9 : taMa.containsMouse ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutBack } } }
        MouseArea { id: taMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ta.clicked() }
    }

    // Wi-Fi e Bluetooth: accesi sono blu pieni, con l'oggetto su un disco bianco
    component Grande: Rectangle {
        id: gr
        property string cosa
        property string title
        property string sub
        property bool on: false
        signal toggled()
        signal dettagli()
        width: (col.width - 8) / 2; height: 72; radius: 36
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: gr.on ? Theme.accent : Theme.scnt } GradientStop { position: 1; color: gr.on ? Theme.accentSoft : Theme.scnt } }
        scale: grMa.pressed ? 0.97 : 1; Behavior on scale { NumberAnimation { duration: 120 } }
        MouseArea { id: grMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: gr.toggled() }
        Rectangle { x: 7; y: 7; width: 58; height: 58; radius: 29; color: gr.on ? "white" : Theme.space950
            Cosa { anchors.centerIn: parent; nome: gr.cosa; size: 42; spento: !gr.on; scale: grMa.containsMouse ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } } } }
        Column {
            x: 74; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 74 - 32
            Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 11; text: gr.title; color: gr.on ? Theme.inkOnAccent : Theme.ink; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Bold }
            Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: gr.sub; color: gr.on ? Theme.inkOnAccent : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 12 }
        }
        Item {
            anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; width: 24; height: 44
            Rectangle { anchors.centerIn: parent; width: 24; height: 24; radius: 12; color: deMa.containsMouse ? Theme.alpha(gr.on ? "#FFFFFF" : Theme.ink, 0.2) : "transparent" }
            Glyph { anchors.centerIn: parent; path: Icons.chevron; size: 14; stroke: 2.6; color: gr.on ? Theme.inkOnAccent : Theme.inkMuted }
            MouseArea { id: deMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: gr.dettagli() }
        }
    }

    // un disco con l'oggetto e il nome sotto, senza riquadro
    component Disco: Item {
        id: t
        property string title
        property string cosa
        property bool on: false
        property bool azione: false     // non si accende: porta da qualche parte
        signal toggled()
        width: col.width / 4; height: 84
        Rectangle {
            id: tondo
            anchors.horizontalCenter: parent.horizontalCenter; width: 60; height: 60; radius: 30
            color: t.on ? (Theme.dark ? Theme.alpha(Theme.accent, 0.3) : "white") : tileMa.containsMouse ? Theme.surface700 : Theme.scnt
            border.width: t.on ? 3 : 0; border.color: Theme.accent
            Behavior on color { ColorAnimation { duration: 180 } }
            Cosa { anchors.centerIn: parent; nome: t.cosa; size: 38; spento: !t.on && !t.azione; scale: tileMa.pressed ? 0.88 : tileMa.containsMouse ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } } }
        }
        Text { anchors.bottom: parent.bottom; x: 1; width: parent.width - 2; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; text: t.title; color: t.on || t.azione ? Theme.ink : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
        MouseArea { id: tileMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: t.toggled() }
    }
    // le porte verso altri pannelli
    component Via: Rectangle {
        id: vi
        property string cosa
        property string title
        property bool nuovo: false
        signal clicked()
        width: (col.width - 8) / 2; height: 46; radius: 23
        color: viMa.containsMouse ? Theme.surface700 : Theme.alpha(Theme.scnt, 0.7)
        Behavior on color { ColorAnimation { duration: 140 } }
        Cosa { x: 11; anchors.verticalCenter: parent.verticalCenter; nome: vi.cosa; size: 30; scale: viMa.containsMouse ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } } }
        Text { x: 49; width: parent.width - 49 - (vi.nuovo ? 30 : 12); anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; elide: Text.ElideRight; text: vi.title; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold }
        Rectangle { visible: vi.nuovo; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; width: 11; height: 11; radius: 5.5; color: "#FF8A1E" }
        MouseArea { id: viMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vi.clicked() }
    }

    // cursore: l'oggetto 3D è il pomello
    component Slider: Column {
        id: sl
        property string label
        property string dove: ""
        property string cosa: ""
        property real value: 0.5
        signal moved(real v)
        signal dettagli()
        width: col.width
        spacing: 5
        topPadding: 2
        Item {
            width: parent.width; height: 18
            Text { id: slT; x: 4; text: sl.label; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Bold }
            Text { visible: sl.dove !== ""; anchors.right: slF.left; anchors.rightMargin: 3; anchors.baseline: slT.baseline; width: Math.min(implicitWidth, parent.width - slT.width - 40); elide: Text.ElideRight; text: sl.dove; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 12 }
            Glyph { id: slF; visible: sl.dove !== ""; anchors.right: parent.right; anchors.verticalCenter: slT.verticalCenter; path: Icons.chevron; size: 12; stroke: 2.4; color: Theme.inkMuted }
            MouseArea { enabled: sl.dove !== ""; anchors.right: parent.right; width: parent.width / 2; height: parent.height; cursorShape: Qt.PointingHandCursor; onClicked: sl.dettagli() }
        }
        Item {
            id: pista
            width: parent.width
            height: 44
            readonly property real px: 2 + (width - 44) * sl.value
            Rectangle { anchors.fill: parent; radius: 22; color: Theme.scnt }
            Rectangle {
                width: pista.px + 42; height: parent.height; radius: 22
                gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Theme.accent } GradientStop { position: 1; color: Theme.accentSoft } }
                Behavior on width { enabled: !drag.pressed; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
            }
            Text {
                x: sl.value > 0.45 ? 18 : parent.width - width - 18
                anchors.verticalCenter: parent.verticalCenter
                text: Math.round(sl.value * 100) + "%"
                color: sl.value > 0.45 ? "white" : Theme.inkMuted
                font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Bold
            }
            Rectangle {
                x: pista.px; y: 2; width: 40; height: 40; radius: 20; color: "white"
                border.width: 1; border.color: Qt.rgba(0.05, 0.12, 0.3, 0.12)
                Behavior on x { enabled: !drag.pressed; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                Cosa { anchors.centerIn: parent; nome: sl.cosa; size: 30; scale: drag.pressed ? 1.14 : 1; Behavior on scale { NumberAnimation { duration: 140 } } }
            }
            MouseArea {
                id: drag
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                function upd(mx) { const v = Math.max(0, Math.min(1, (mx - 22) / (width - 44))); sl.value = v; sl.moved(v); }
                onPressed: m => upd(m.x)
                onPositionChanged: m => { if (pressed) upd(m.x); }
            }
        }
    }
}
