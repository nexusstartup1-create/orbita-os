import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Services.UPower
import Quickshell.Services.Pipewire

// Barra delle applicazioni (docs/design-system.md, sezione 7).
// Una sola barra in vetro scuro, larga tutto lo schermo:
// meteo · app fissate · barra di ricerca al centro · vassoio (modalità, stato, ora) · finestre ridotte, dischi e cestino.
PanelWindow {
    id: win
    required property var shell

    anchors.bottom: true
    anchors.left: true
    anchors.right: true
    margins.bottom: Theme.screenMargin
    margins.left: Theme.screenMargin
    margins.right: Theme.screenMargin
    exclusiveZone: Theme.barHeight
    implicitHeight: Theme.barHeight + 44   // spazio sopra per i nomi e le icone ingrandite
    color: "transparent"
    WlrLayershell.namespace: "orbita-shelf"
    // la zona cliccabile segue la posizione finale del dock, non quella animata: il Region non si accorge
    // dei transform, e con l'entrata dal basso restava fuori schermo (dock visibile ma morto ai clic)
    mask: Region { item: barHit }
    Item { id: barHit; x: bar.x; y: bar.y; width: bar.width; height: bar.height }

    SystemClock { id: clock; precision: SystemClock.Minutes }
    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }
    readonly property var bat: UPower.displayDevice
    readonly property bool hasBat: bat !== null && bat.isLaptopBattery
    readonly property bool muted: Pipewire.defaultAudioSink !== null && Pipewire.defaultAudioSink.audio !== null && Pipewire.defaultAudioSink.audio.muted

    // app fissate: le sceglie l'utente (shell.dockIds, DockEdit.qml)
    readonly property var pinned: shell.dockApps
    // quelle aperte ma non fissate: restano in coda finché hanno una finestra
    readonly property var guests: {
        const out = [], tl = Hyprland.toplevels.values;
        for (let i = 0; i < tl.length; i++) {
            const app = shell.winApp(tl[i]), c = app.toLowerCase();
            if (c === "" || (tl[i].workspace && tl[i].workspace.name === "special:ridotte") || out.some(g => g.keys[0] === c) || pinned.some(p => p.keys.some(k => c.includes(k)))) continue;
            let e = null; try { e = DesktopEntries.heuristicLookup(app); } catch (err) {}
            const d = e ? shell.dockEntry(shell.dockKey(e.id)) : null;
            out.push({ id: d ? d.id : "", label: d ? d.label : app, icon: d ? d.icon : app, keys: [c], cmd: d ? d.cmd : [] });
        }
        return out;
    }
    // tante app: prima si stringono le icone, poi la barra di ricerca resta solo una lente; il dock non si accavalla mai allo stato
    function passoCon(ricerca) { return (bar.width - rightRow.width - 28 - 32 - ricerca - 13 - meteo.width - 20) / Math.max(1, pinned.length + guests.length); }
    readonly property bool pieno: passoCon(120) < 32
    readonly property real step: Math.max(20, Math.min(50, passoCon(cerca.minimo)))
    readonly property int gap: step < 32 ? 3 : 6
    readonly property real slotW: step - gap

    // trascinare un'icona: le altre le fanno posto; molto in alto = fuori dal dock
    property int dragI: -1
    property real dragDX: 0
    property real dragDY: 0
    readonly property bool dragOut: dragI >= 0 && dragDY < -52
    readonly property int dragTo: dragI < 0 ? -1 : Math.max(0, Math.min(pinned.length - 1, dragI + Math.round(dragDX / step)))
    function shiftOf(i) {
        if (dragI < 0 || i === dragI) return 0;
        if (dragOut) return i > dragI ? -step : 0;
        return i > dragI && i <= dragTo ? -step : i < dragI && i >= dragTo ? step : 0;
    }
    function dragEnd() {
        const id = dragI >= 0 && dragI < pinned.length ? pinned[dragI].id : "", before = dragTo >= 0 && dragTo < pinned.length ? pinned[dragTo].id : "", out = dragOut, to = dragTo, from = dragI;
        dragI = -1; dragDX = 0; dragDY = 0;
        if (id === "") return;
        if (out) { shell.pinApp(id, false); shell.sound("scollega"); return; }
        if (to === from) return;
        const l = shell.dockIds.filter(x => x !== id), at = l.indexOf(before);      // le app disinstallate restano nell'elenco: si conta da quella accanto
        l.splice(at + (to > from ? 1 : 0), 0, id); shell.setDock(l);
    }
    function menuFor(a, item) { const r = onScreen(item); shell.dockMenu = Object.assign({}, a, { open: isOpen(a.keys), x: r.x, y: r.y }); }

    // classi delle finestre aperte e di quella in primo piano
    readonly property var openClasses: {
        const out = [];
        const tl = Hyprland.toplevels.values;
        for (let i = 0; i < tl.length; i++) {
            const c = shell.winClass(tl[i]);
            if (c !== "") out.push(c);
        }
        return out;
    }
    readonly property string activeClass: {
        const t = Hyprland.activeToplevel;
        return t ? shell.winClass(t) : "";
    }
    function isOpen(keys) { return openClasses.some(c => keys.some(k => c.includes(k))); }

    // finestre ridotte a icona (pulsante giallo): stanno accanto al cestino, come su macOS
    readonly property var minimized: {
        const out = [];
        const tl = Hyprland.toplevels.values;
        for (let i = 0; i < tl.length; i++)
            if (tl[i].workspace && tl[i].workspace.name === "special:ridotte") out.push(tl[i]);
        return out;
    }
    function appIcon(tl) {
        const o = tl.lastIpcObject;
        const app = (tl.wayland && tl.wayland.appId) || (o && o.class) || "";
        try { const e = DesktopEntries.heuristicLookup(app); if (e && e.icon) return e.icon; } catch (err) {}
        return app;
    }
    // tante finestre ridotte si stringono anche loro, invece di spingere via il resto
    readonly property real ridottaW: Math.max(26, Math.min(48, bar.width * 0.16 / Math.max(1, minimized.length) - 6))
    // riquadro di un elemento del dock in coordinate dello schermo
    function onScreen(item) {
        const p = item.mapToItem(null, 0, 0);
        const top = (win.screen ? win.screen.height : 0) - Theme.screenMargin - win.height;
        return Qt.rect(Theme.screenMargin + p.x, top + p.y, item.width, item.height);
    }
    function publish() {
        if (!trashSlot.visible) return;
        const r = onScreen(trashSlot);
        if (win.shell.trashRect !== r) win.shell.trashRect = r;
        const m = { meteo: onScreen(meteo), cerca: onScreen(cerca), stato: onScreen(status), modo: onScreen(modeBtn), registra: onScreen(recBtn), cestino: r };
        for (let i = 0; i < driveSlots.count; i++) if (driveSlots.itemAt(i)) m["disco" + i] = onScreen(driveSlots.itemAt(i));
        for (let i = 0; i < apps.count; i++) if (apps.itemAt(i)) m[apps.itemAt(i).modelData.label] = onScreen(apps.itemAt(i));
        const j = {}; for (const k in m) j[k] = [Math.round(m[k].x + m[k].width / 2), Math.round(m[k].y + m[k].height / 2)];
        win.shell.dockMap = j;
        let dischi = 0; for (let i = 0; i < driveSlots.count; i++) if (driveSlots.itemAt(i)) dischi += driveSlots.itemAt(i).width + fine.spacing;
        win.shell.minTarget = Qt.point(r.x - dischi - fine.spacing - 48, r.y);      // l'ultima ridotta sta prima dei dischi
    }
    Timer { interval: 1500; running: win.shown; repeat: true; triggeredOnStart: true; onTriggered: win.publish() }
    function isActive(keys) { return activeClass !== "" && keys.some(k => activeClass.includes(k)); }

    // ingrandimento sotto il mouse, come un dock (-9999 = mouse fuori)
    property real dockX: -9999
    function magScale(cx) {
        if (win.dockX < -9000)
            return 1.0;
        const d = Math.abs(cx - win.dockX);
        const eff = 90;
        if (d > eff)
            return 1.0;
        return 1.0 + (1 + Math.cos(d / eff * Math.PI)) / 2 * 0.3;
    }

    // entrata nel desktop: il dock sale dal basso poco dopo lo sfondo
    readonly property bool shown: !win.shell || win.shell.desktopShown
    property real rise: 1
    onShownChanged: if (shown) riseAnim.restart(); else { riseAnim.stop(); rise = 0; }
    Component.onCompleted: { if (shown) { rise = 0; riseAnim.restart(); } }
    SequentialAnimation {
        id: riseAnim
        PauseAnimation { duration: 350 }
        NumberAnimation { target: win; property: "rise"; from: 0; to: 1; duration: 700; easing.type: Easing.OutBack; easing.overshoot: 1.2 }
    }

    // il nome che compare sopra quando ci si passa col mouse
    component Nome: Rectangle {
        property alias text: nomeT.text
        width: nomeT.implicitWidth + 20; height: 26; radius: height / 2
        color: Qt.rgba(0.08, 0.1, 0.16, 0.9)
        Text { id: nomeT; anchors.centerIn: parent; textFormat: Text.PlainText; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
    }

    component Slot: Item {
        id: slot
        required property var modelData
        property int place: -1
        property bool pinned: false
        readonly property bool held: pinned && win.dragI === place
        width: win.slotW; height: 44
        z: held ? 2 : 0
        anchors.verticalCenter: parent ? parent.verticalCenter : undefined
        property real shift: pinned ? win.shiftOf(place) : win.dragOut ? -win.step : 0
        Behavior on shift { enabled: win.dragI >= 0; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
        transform: Translate { x: slot.held ? win.dragDX : slot.shift; y: slot.held ? Math.max(-34, Math.min(0, win.dragDY)) : 0 }
        opacity: held && win.dragOut ? 0.45 : 1
        // riquadro di vetro dietro l'app in primo piano
        Rectangle {
            anchors.fill: parent; radius: Theme.rS
            visible: win.isActive(slot.modelData.keys) && !slot.held
            color: Qt.rgba(1, 1, 1, 0.16); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.3)
        }
        AppIcon {
            id: face
            anchors.centerIn: parent
            size: win.slotW - 4; artSize: 40
            onDark: true
            movable: slot.pinned
            label: win.dragI >= 0 ? "" : slot.modelData.label
            iconName: slot.modelData.icon
            running: win.isOpen(slot.modelData.keys) && !slot.held
            dotColor: Theme.inkOnShell
            transformOrigin: Item.Bottom
            scale: slot.held ? 1.12 : win.dragI >= 0 ? 1 : win.magScale(slot.mapToItem(track, slot.width / 2, 0).x)
            onDragged: (x, y) => { if (win.dragI < 0) { win.dockX = -9999; win.dragI = slot.place; } win.dragDX = x - dragFrom.x; win.dragDY = y - dragFrom.y; }
            onDropped: win.dragEnd()
            onMenu: { win.dockX = -9999; win.menuFor(slot.modelData, slot); }
            onClicked: { win.dockX = -9999; Quickshell.execDetached(["orbita-apri"].concat(slot.modelData.keys, ["--"], slot.modelData.cmd)); }   // riporta su la finestra se è ridotta o già aperta
        }
        Rectangle {
            visible: slot.held && win.dragOut
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.top; anchors.bottomMargin: -14
            width: 58; height: 24; radius: height / 2; color: Theme.danger
            Text { anchors.centerIn: parent; text: Tr.t("Togli"); color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
        }
    }

    Glass {
        id: bar
        variant: "dark"
        transform: Translate { y: (1 - win.rise) * (Theme.barHeight + 40) }
        opacity: Math.min(1, win.rise * 1.5)
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: Theme.barHeight
        radius: Theme.barRadius

        // ── sinistra: il meteo ── si muove sotto il mouse e per qualche secondo quando cambia; fermo non consuma
        Rectangle {
            id: meteo
            readonly property var m: win.shell.meteoOra
            readonly property bool stretto: (win.pinned.length + win.guests.length) * 38 > bar.width - rightRow.width - 320      // tante app: resta solo l'icona
            x: 8; width: stretto ? 48 : mRow.implicitWidth + 16; height: 48; radius: Theme.rM
            anchors.verticalCenter: parent.verticalCenter
            color: win.shell.sheet === "meteo" ? Qt.rgba(1, 1, 1, 0.2) : meteoMa.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
            Behavior on color { ColorAnimation { duration: Theme.breve } }
            Timer { id: mossa; interval: 8000 }
            Connections { target: meteo.m; function onTipoChanged() { mossa.restart(); } }
            Row {
                id: mRow
                x: 3; anchors.verticalCenter: parent.verticalCenter; spacing: 7
                MeteoIcona { size: 44; tipo: meteo.m.tipo; viva: !win.shell.covered && (meteoMa.containsMouse || mossa.running) }
                Column {
                    visible: !meteo.stretto; anchors.verticalCenter: parent.verticalCenter
                    Text { text: meteo.m.testo; color: Theme.inkOnShell; font.family: Theme.fontUi; font.pixelSize: meteo.m.ok ? 17 : 14; font.weight: Font.Bold; horizontalAlignment: Text.AlignLeft }
                    Text { visible: meteo.m.ok; width: Math.min(implicitWidth, 92); elide: Text.ElideRight; text: meteo.m.dati.citta || ""; color: Theme.inkOnShellMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignLeft }
                }
            }
            MouseArea { id: meteoMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (win.shell.sheet === "meteo") win.shell.closeAll(); else win.shell.openSheet("meteo") }
        }
        Rectangle { id: meteoRiga; x: meteo.x + meteo.width + 7; width: 1; height: 24; color: Qt.rgba(1, 1, 1, 0.24); anchors.verticalCenter: parent.verticalCenter }

        // ── le app ──
        Row {
            id: left
            anchors.left: meteoRiga.right
            anchors.leftMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            spacing: win.gap

            Repeater {
                id: apps
                model: ScriptModel { values: win.pinned; objectProp: "id" }
                Slot { required property int index; place: index; pinned: true }
            }
            Rectangle { visible: win.guests.length > 0 && win.pinned.length > 0; width: 1; height: 24; color: Qt.rgba(1, 1, 1, 0.3); anchors.verticalCenter: parent.verticalCenter }
            Repeater {
                id: others
                model: ScriptModel { values: win.guests; objectProp: "label" }
                Slot {}
            }
        }

        // tasto destro nel vuoto: si scelgono le app
        MouseArea { anchors.fill: parent; z: -1; acceptedButtons: Qt.RightButton; onClicked: m => win.shell.dockMenu = { id: "", label: "", keys: [], cmd: [], open: false, x: Theme.screenMargin + m.x, y: (win.screen ? win.screen.height : 900) - Theme.screenMargin - Theme.barHeight } }

        // segue il mouse per l'ingrandimento, senza rubare i clic
        MouseArea {
            id: track
            anchors.fill: left
            acceptedButtons: Qt.NoButton
            hoverEnabled: true
            onPositionChanged: mouse => win.dockX = mouse.x
            onExited: win.dockX = -9999
        }

        // ── centro: la barra di ricerca, apre il launcher ──
        // sta in mezzo allo schermo: se le app si avvicinano prima si stringe, e solo alla fine si sposta
        Rectangle {
            id: cerca
            readonly property int minimo: win.pieno ? 44 : 120
            readonly property bool aperta: win.shell.launcherOpen
            readonly property real da: left.x + left.width + 16
            readonly property real a: rightRow.x - 16
            readonly property real centrata: 2 * Math.min(bar.width / 2 - da, a - bar.width / 2)      // quanto può essere larga restando in mezzo
            width: Math.max(minimo, Math.min(280, centrata >= minimo ? centrata : a - da))
            x: Math.max(da, Math.min(a - width, (bar.width - width) / 2))
            height: 40; radius: height / 2
            anchors.verticalCenter: parent.verticalCenter
            color: aperta ? Theme.accent : Qt.rgba(1, 1, 1, cercaMa.containsMouse ? 0.2 : 0.12)
            border.width: 1; border.color: Qt.rgba(1, 1, 1, cercaMa.containsMouse || aperta ? 0.45 : 0.26)
            Behavior on color { ColorAnimation { duration: Theme.breve } }
            Behavior on x { enabled: win.rise === 1; NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
            Glyph { x: cerca.width < 90 ? (cerca.width - 18) / 2 : 14; anchors.verticalCenter: parent.verticalCenter; path: cerca.aperta ? Icons.close : Icons.search; size: 18; stroke: 2.4; color: Theme.inkOnShell }
            Text {
                visible: cerca.width >= 90
                x: 42; width: parent.width - x - 14; anchors.verticalCenter: parent.verticalCenter
                text: cerca.aperta ? Tr.t("Chiudi") : Tr.t("Cerca"); elide: Text.ElideRight; horizontalAlignment: Text.AlignLeft
                color: cerca.aperta ? Theme.inkOnShell : Theme.inkOnShellMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold
            }
            MouseArea { id: cercaMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.shell.toggle("launcher") }
        }

        // ── destra ── un vassoio solo con registrazione, modalità, stato e ora; poi finestre ridotte, dischi e cestino
        Row {
            id: rightRow
            anchors.right: parent.right
            anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            spacing: 12

            Rectangle {
                id: vassoio
                width: vRow.width + 8; height: 48; radius: Theme.rM
                anchors.verticalCenter: parent.verticalCenter
                color: Qt.rgba(0.03, 0.08, 0.2, 0.36)
                Row {
                    id: vRow
                    x: 4; anchors.verticalCenter: parent.verticalCenter
                    spacing: 2

                    // si sta registrando lo schermo: un clic ferma
                    Rectangle {
                        id: recBtn
                        visible: win.shell.recording
                        property int secs: 0
                        onVisibleChanged: secs = 0
                        width: recRow.implicitWidth + 24; height: 40; radius: Theme.rS; anchors.verticalCenter: parent.verticalCenter
                        color: recMa.containsMouse ? Qt.darker(Theme.danger, 1.1) : Theme.danger
                        Timer { interval: 1000; repeat: true; running: recBtn.visible; onTriggered: recBtn.secs += 1 }
                        Row { id: recRow; anchors.centerIn: parent; spacing: 8
                            Rectangle { width: 11; height: 11; radius: 3; color: "white"; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: Tr.t("Ferma") + "  " + Math.floor(recBtn.secs / 60) + ":" + String(recBtn.secs % 60).padStart(2, "0"); color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Bold; font.features: { "tnum": 1 } anchors.verticalCenter: parent.verticalCenter } }
                        MouseArea { id: recMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Quickshell.execDetached(["orbita-screenshot", "ferma"]) }
                    }
                    // modalità: accesa mostra il suo oggetto e quanto manca (la pillola si svuota); spenta è solo una luna.
                    // Clic: scegli dal pannello (Modes.qml). Tasto destro: accende e spegne al volo l'ultima usata.
                    Rectangle {
                        id: modeBtn
                        readonly property bool on: win.shell.mode !== ""
                        readonly property bool pause: !on && win.shell.pauseLeft > 0
                        readonly property bool lit: on || pause || win.shell.nightNow
                        readonly property color tint: Theme.accent
                        height: 40
                        width: lit ? modeRow.implicitWidth + (on ? 20 : 26) : 40
                        radius: Theme.rS
                        anchors.verticalCenter: parent.verticalCenter
                        color: lit ? Theme.alpha(tint, 0.5) : win.shell.modesOpen ? Qt.rgba(1, 1, 1, 0.22) : modeMa.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : "transparent"
                        border.width: lit ? 1 : 0
                        border.color: Qt.rgba(1, 1, 1, 0.4)
                        Behavior on color { ColorAnimation { duration: Theme.breve } }
                        Behavior on width { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
                        clip: true
                        Rectangle {
                            visible: modeBtn.lit
                            x: 1; y: 1; height: 38; radius: Theme.rS
                            width: Math.max(34, (parent.width - 2) * (modeBtn.on ? win.shell.modeFrac : modeBtn.pause ? win.shell.pauseLeft / 300 : 1))
                            opacity: modeMa.containsMouse ? 0.88 : 1
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: modeBtn.tint }
                                GradientStop { position: 1; color: Theme.accentSoft }
                            }
                        }
                        Row {
                            id: modeRow
                            x: modeBtn.on ? 5 : (modeBtn.width - width) / 2
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 6
                            Image { visible: modeBtn.on; width: 32; height: 32; sourceSize: Qt.size(64, 64); source: modeBtn.on ? "img/modi/" + win.shell.mode + ".png" : ""; anchors.verticalCenter: parent.verticalCenter }
                            Cosa { visible: !modeBtn.on; nome: "b-luna"; size: 23; anchors.verticalCenter: parent.verticalCenter }
                            Text { visible: modeBtn.lit; text: modeBtn.pause ? Tr.t("Pausa") + " " + Tr.t("%1 min", Math.ceil(win.shell.pauseLeft / 60)) : !modeBtn.on ? Tr.t("Notte") : win.shell.mode === "lavoro" || win.shell.modeUntil > 0 ? win.shell.modeLeftText : win.shell.modeInfo.short; color: Theme.inkOnShell; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                        }
                        MouseArea { id: modeMa; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor
                            onClicked: m => { if (m.button === Qt.RightButton) win.shell.setMode(win.shell.mode !== "" ? "" : win.shell.lastMode); else { win.publish(); win.shell.toggle("modes"); } } }
                    }

                    // stato e ora: un pulsante solo, apre le impostazioni rapide con le notifiche (Super+N)
                    Rectangle {
                        id: status
                        height: 40
                        width: statusRow.implicitWidth + 20
                        radius: Theme.rS
                        anchors.verticalCenter: parent.verticalCenter
                        color: win.shell.quickOpen ? Qt.rgba(1, 1, 1, 0.22) : statusMa.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.breve } }
                        Row {
                            id: statusRow
                            anchors.centerIn: parent
                            spacing: 12
                            Cosa { visible: win.shell.cavo; nome: "b-cavo"; size: 25; anchors.verticalCenter: parent.verticalCenter }
                            Cosa { visible: !win.shell.cavo; nome: "b-wifi-" + (!win.shell.wifiOn ? "no" : win.shell.wifiLivello > 0.66 ? 3 : win.shell.wifiLivello > 0.33 ? 2 : win.shell.wifiLivello > 0.05 ? 1 : 0); size: 25; anchors.verticalCenter: parent.verticalCenter }
                            Cosa { readonly property real vol: Pipewire.defaultAudioSink && Pipewire.defaultAudioSink.audio ? Pipewire.defaultAudioSink.audio.volume : 0; nome: "b-vol-" + (win.muted ? "no" : vol > 0.5 ? 2 : vol > 0.02 ? 1 : 0); size: 25; anchors.verticalCenter: parent.verticalCenter }
                            Text {
                                visible: win.hasBat
                                text: win.hasBat ? Math.round(win.bat.percentage <= 1 ? win.bat.percentage * 100 : win.bat.percentage) + "%" : ""
                                color: Theme.inkOnShell; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Stato { visible: win.hasBat; tipo: "batteria"; livello: win.hasBat ? (win.bat.percentage <= 1 ? win.bat.percentage : win.bat.percentage / 100) : 0; carica: win.hasBat && !UPower.onBattery; color: Theme.inkOnShell; size: 18; anchors.verticalCenter: parent.verticalCenter }
                            Item {      // campanella: compare solo se c'è qualcosa da leggere, e dondola quando arriva
                                id: camp
                                readonly property int quante: win.shell.notifCount
                                visible: quante > 0 || win.shell.updateReady
                                width: quante > 0 ? 31 : 25; height: 25; anchors.verticalCenter: parent.verticalCenter
                                property int prima: 0
                                onQuanteChanged: { if (quante > prima) dondola.restart(); prima = quante; }
                                Cosa { id: campIco; nome: camp.quante > 0 ? "b-campana" : "b-nuovo"; size: 25; transformOrigin: Item.Top }
                                SequentialAnimation { id: dondola
                                    NumberAnimation { target: campIco; property: "rotation"; to: 22; duration: Theme.rapido } NumberAnimation { target: campIco; property: "rotation"; to: -18; duration: Theme.breve } NumberAnimation { target: campIco; property: "rotation"; to: 12; duration: Theme.breve } NumberAnimation { target: campIco; property: "rotation"; to: -6; duration: Theme.breve } NumberAnimation { target: campIco; property: "rotation"; to: 0; duration: Theme.breve } }
                                Rectangle { visible: camp.quante > 0; x: 13; y: -5; height: 18; width: Math.max(18, nCamp.implicitWidth + 9); radius: height / 2; color: Theme.danger; border.width: 1.5; border.color: "white"
                                    Text { id: nCamp; anchors.centerIn: parent; text: camp.quante > 99 ? "99+" : camp.quante; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tMini; font.weight: Font.Bold } }
                            }
                            Column {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: -2
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDateTime(clock.date, "HH:mm"); color: Theme.inkOnShell; font.family: Theme.fontDisplay; font.pixelSize: Theme.tTitolo; font.weight: Font.Bold; font.features: { "tnum": 1 } }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: Tr.data(clock.date, "ddd d MMM"); color: Qt.rgba(1, 1, 1, 0.88); font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                            }
                        }
                        MouseArea { id: statusMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.shell.toggle("quick")
                            onWheel: w => { const s = Pipewire.defaultAudioSink; if (s && s.audio) { s.audio.muted = false; s.audio.volume = Math.max(0, Math.min(1, s.audio.volume + (w.angleDelta.y > 0 ? 0.05 : -0.05))); } } }
                    }
                }
                Nome { visible: modeMa.containsMouse && !win.shell.modesOpen; text: Tr.t("Modalità"); x: vRow.x + modeBtn.x + (modeBtn.width - width) / 2; y: -10 - height }
                Nome { visible: statusMa.containsMouse && !win.shell.quickOpen; text: Tr.data(clock.date, "dddd d MMMM"); x: vRow.x + status.x + (status.width - width) / 2; y: -10 - height }
            }

            // ── finestre ridotte e cestino, all'estrema destra ──
            Row {
                id: fine
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6

                Repeater {
                    model: win.minimized
                    Item {
                        id: mslot
                        required property var modelData
                        readonly property string key: String(modelData.address).replace(/^0x/, "")
                        readonly property var pic: win.shell.minShots[key]
                        width: win.ridottaW; height: 44
                        // entra con un piccolo rimbalzo quando la finestra arriva
                        scale: 0.3
                        Component.onCompleted: scale = 1
                        Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.005 } }

                        Rectangle {
                            id: thumb
                            visible: mslot.pic !== undefined
                            anchors.centerIn: parent
                            readonly property real ratio: mslot.pic ? Math.max(0.6, Math.min(1.6, pimg.implicitWidth / Math.max(1, pimg.implicitHeight))) : 1.4
                            readonly property real lato: mslot.width - 4
                            width: ratio >= 1 ? lato : Math.min(40, lato) * ratio
                            height: ratio >= 1 ? lato / ratio : Math.min(40, lato)
                            radius: Theme.rXs
                            color: "white"
                            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.55)
                            transformOrigin: Item.Bottom
                            scale: mma.containsMouse ? 1.12 : 1
                            Behavior on scale { NumberAnimation { duration: Theme.breve } }
                            Image {
                                id: pimg
                                anchors.fill: parent; anchors.margins: 1
                                source: mslot.pic ? mslot.pic.url : ""
                                smooth: true; mipmap: true; cache: false
                            }
                        }
                        // l'icona dell'app: piccola sulla miniatura, grande se la miniatura non c'è
                        AppIcon {
                            size: thumb.visible ? Math.min(20, mslot.width * 0.5) : Math.min(38, mslot.width - 4)
                            anchors.right: thumb.visible ? thumb.right : undefined
                            anchors.bottom: thumb.visible ? thumb.bottom : undefined
                            anchors.centerIn: thumb.visible ? undefined : parent
                            anchors.rightMargin: -3; anchors.bottomMargin: -4
                            onDark: true
                            iconName: win.appIcon(mslot.modelData)
                        }
                        MouseArea {
                            id: mma
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: win.shell.restore(mslot.key, win.onScreen(thumb.visible ? thumb : mslot))
                        }
                        Nome {
                            visible: mma.containsMouse
                            // le ridotte stanno vicino al bordo: un titolo lungo non esce dallo schermo
                            readonly property real aDestra: mma.containsMouse ? win.width - mslot.mapToItem(null, 0, 0).x - width : 0
                            x: Math.min((parent.width - width) / 2, aDestra)
                            anchors.bottom: parent.top; anchors.bottomMargin: 10
                            text: { const o = mslot.modelData.lastIpcObject; const t = (o && o.title) || mslot.modelData.title || ""; return t.length > 40 ? t.substring(0, 39) + "…" : t; }
                        }
                    }
                }

                // chiavette e dischi collegati: un clic apre il pannello
                Repeater {
                    id: driveSlots
                    model: win.shell.drives.slice(0, 3)
                    Item {
                        id: ds
                        required property var modelData
                        readonly property bool on: win.shell.driveOpen && win.shell.driveSel === modelData.id
                        width: modelData.tipo === "chiavetta" ? 48 : 62; height: 44      // disco e scheda col cavo sono larghi
                        Image {
                            id: di
                            anchors.centerIn: parent; anchors.verticalCenterOffset: -1; width: 66; height: 41; source: "img/dischi/" + ds.modelData.tipo + ".png"; sourceSize.width: 264; smooth: true; mipmap: true
                            rotation: ds.modelData.tipo === "chiavetta" ? -38 : 0; opacity: ds.modelData.stato === "espulsa" || ds.modelData.stato === "lettore" ? 0.5 : 1
                            scale: 0
                            Component.onCompleted: scale = Qt.binding(() => (dma.containsMouse ? 1.12 : 1) * (dma.pressed ? 0.92 : 1))
                            Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.005 } }
                        }
                        Rectangle { visible: ds.on; width: 10; height: 3; radius: height / 2; color: Theme.inkOnShell; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: -5 }
                        MouseArea { id: dma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.shell.showDrive(ds.modelData.id) }
                        Rectangle {
                            visible: dma.containsMouse && !ds.on
                            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.top; anchors.bottomMargin: 10
                            width: dtip.width + 20; height: 26; radius: height / 2; color: Qt.rgba(0.08, 0.1, 0.16, 0.9)
                            Text { horizontalAlignment: Text.AlignLeft; id: dtip; anchors.centerIn: parent; width: Math.min(implicitWidth, 90); elide: Text.ElideRight; text: ds.modelData.nome; textFormat: Text.PlainText; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                        }
                    }
                }

                // cestino: vuoto o pieno; ci si trascinano sopra file e cartelle; un clic lo apre
                Item {
                    id: trashSlot
                    width: 48; height: 44
                    readonly property bool full: win.shell.trashCount > 0
                    readonly property bool hot: drop.containsDrag || win.shell.trashHover
                    readonly property int count: win.shell.trashCount
                    property int before: 0
                    onCountChanged: { if (count > before) wobble.restart(); before = count; }

                    Rectangle {   // alone quando ci si trascina sopra qualcosa
                        anchors.centerIn: parent
                        width: 52; height: 52; radius: Theme.rM
                        color: Qt.rgba(1, 1, 1, trashSlot.hot ? 0.2 : win.shell.trashOpen ? 0.14 : 0)
                        border.width: trashSlot.hot ? 1 : 0
                        border.color: Qt.rgba(1, 1, 1, 0.45)
                        Behavior on color { ColorAnimation { duration: Theme.breve } }
                    }
                    Image {
                        id: bin
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: -8   // l'immagine ha un margine intorno: il cassonetto è alto 45, come quello sulle forche
                        width: 84; height: 84        // 68 il cassonetto, il resto è posto per il coperchio aperto
                        source: trashSlot.hot ? "img/cestino-aperto.png" : trashSlot.full ? (win.shell.trashCount < 4 ? "img/cestino-poco.png" : "img/cestino-pieno.png") : "img/cestino-vuoto.png"
                        opacity: win.shell.binHeld ? 0 : 1   // il camion l'ha preso con le forche
                        sourceSize.width: 336; sourceSize.height: 336
                        smooth: true; mipmap: true
                        transformOrigin: Item.Bottom
                        scale: (trashSlot.hot ? 1.24 : tma.containsMouse ? 1.1 : 1) * (tma.pressed ? 0.92 : 1)
                        Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.005 } }
                    }
                    // il camion sta arrivando: il cassonetto trema
                    SequentialAnimation {
                        running: win.shell.truckRunning; onStopped: if (!wobble.running) bin.rotation = 0
                        PauseAnimation { duration: 350 }
                        SequentialAnimation {
                            loops: 9
                            NumberAnimation { target: bin; property: "rotation"; to: 1.6; duration: 36 }
                            NumberAnimation { target: bin; property: "rotation"; to: -1.6; duration: 72 }
                            NumberAnimation { target: bin; property: "rotation"; to: 0; duration: 36 }
                        }
                    }
                    // il camion l'ha rimesso giù: un saltello sulle ruote
                    Connections { target: win.shell; function onBinHeldChanged() { if (!win.shell.binHeld) hop.restart(); } }
                    SequentialAnimation {
                        id: hop
                        NumberAnimation { target: bin; property: "anchors.bottomMargin"; to: 0; duration: Theme.rapido; easing.type: Easing.OutCubic }
                        NumberAnimation { target: bin; property: "anchors.bottomMargin"; to: -8; duration: Theme.medio; easing.type: Easing.OutBounce }
                    }
                    // quando ci finisce dentro qualcosa il cestino oscilla un attimo
                    SequentialAnimation {
                        id: wobble
                        NumberAnimation { target: bin; property: "rotation"; to: -7; duration: Theme.rapido; easing.type: Easing.OutCubic }
                        NumberAnimation { target: bin; property: "rotation"; to: 5; duration: Theme.breve; easing.type: Easing.InOutCubic }
                        NumberAnimation { target: bin; property: "rotation"; to: -2; duration: Theme.rapido; easing.type: Easing.InOutCubic }
                        NumberAnimation { target: bin; property: "rotation"; to: 0; duration: Theme.rapido; easing.type: Easing.OutCubic }
                    }
                    Rectangle {
                        visible: win.shell.trashOpen
                        width: 10; height: 3; radius: height / 2
                        color: Theme.inkOnShell
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: -5
                    }
                    MouseArea {
                        id: tma
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: win.shell.toggle("trash")
                    }
                    DropArea {
                        id: drop
                        anchors.fill: parent
                        anchors.margins: -8
                        keys: ["text/uri-list"]
                        onDropped: d => {
                            win.shell.throwAway(d.urls.map(u => String(u)));
                            wobble.restart();
                            d.accept(Qt.MoveAction);
                        }
                    }
                    Rectangle {
                        visible: tma.containsMouse && !win.shell.trashOpen && !win.shell.truckRunning
                        // il cestino è l'ultimo a destra: l'etichetta si allinea al suo bordo, così non esce dallo schermo
                        x: Math.min((parent.width - width) / 2, parent.width + 6 - width)
                        anchors.bottom: parent.top; anchors.bottomMargin: 10
                        width: ttip.implicitWidth + 20; height: 26; radius: height / 2
                        color: Qt.rgba(0.08, 0.1, 0.16, 0.9)
                        Text {
                            id: ttip
                            anchors.centerIn: parent
                            text: Tr.t("Cestino") + (win.shell.trashCount === 0 ? "" : " · " + (win.shell.trashCount === 1 ? Tr.t("1 elemento") : Tr.t("%1 elementi", win.shell.trashCount)))
                            color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold
                        }
                    }
                }
            }
        }
    }
}
