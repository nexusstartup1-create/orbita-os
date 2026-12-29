import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland

// Pannello delle modalità, sopra il pulsante nel dock. Un oggetto per modalità: un clic la accende, un altro la spegne.
// Quella accesa apre il suo luogo (ModePlace.qml), con il tempo che resta, la durata e cosa deve fare (si sceglie modalità per modalità).
PanelWindow {
    id: win
    required property var shell
    visible: shell.modesOpen
    anchors { bottom: true; right: true }
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    // sopra il pulsante; il posto si decide all'apertura: il pulsante cambia larghezza e il pannello non deve inseguirlo
    margins.right: spot
    property int spot: Theme.screenMargin + 12
    onVisibleChanged: if (visible) {
        const w = screen ? screen.width : 1440, m = shell.dockMap.modo;
        if (m) spot = Math.max(Theme.screenMargin + 12, Math.min(w - implicitWidth - 12, w - m[0] - implicitWidth / 2));
    }
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 440
    implicitHeight: 800
    color: "transparent"
    WlrLayershell.namespace: "orbita-modi"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    mask: Region { item: panel }
    Item { focus: true; Keys.onEscapePressed: win.shell.closeAll() }

    readonly property bool on: shell.mode !== ""
    readonly property bool pause: !on && shell.pauseLeft > 0
    readonly property color tint: Theme.accent
    // dove stanno i pulsanti sullo schermo, per le prove automatiche
    function where() {
        const m = {}, ox = (screen ? screen.width : 1440) - margins.right - width, oy = (screen ? screen.height : 900) - margins.bottom - height;
        const add = (k, it) => { const p = it.mapToItem(null, it.width / 2, it.height / 2); m[k] = [Math.round(ox + p.x), Math.round(oy + p.y)]; };
        for (let i = 0; i < objs.count; i++) add(objs.itemAt(i).modelData.id, objs.itemAt(i));
        for (let i = 0; i < opts.count; i++) add(opts.itemAt(i).modelData.k, opts.itemAt(i));
        add("notte", nightSwitch); add("spegni", off); add("piu", fromTime.more); add("ora", hour); add("sola", extraSwitch);
        return m;
    }
    Component.onCompleted: shell.modesMap = where

    component Label: Text { color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
    component Tap: MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor }
    component Durata: Rectangle {      // sul terreno blu: bianca quella scelta
        id: chip
        property string text
        property bool on: false
        signal clicked()
        width: ct.implicitWidth + 26; height: 32; radius: height / 2
        color: on ? "#FFFFFF" : Qt.rgba(1, 1, 1, cm.containsMouse ? 0.3 : 0.17)
        Behavior on color { ColorAnimation { duration: Theme.breve } }
        Label { id: ct; anchors.centerIn: parent; text: chip.text; color: chip.on ? "#12245A" : "white"; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
        Tap { id: cm; onClicked: chip.clicked() }
    }
    // ora modificabile: − e +, oppure la rotella, a passi di un quarto d'ora
    component Clock: Rectangle {
        id: ck
        property string text
        property int value
        property alias more: plus
        signal moved(int v)
        function step(d) { moved((value + d * 15 + 1440) % 1440); }
        width: 198; height: 40; radius: Theme.rM
        color: Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, 0.07)
        Label { x: 14; anchors.verticalCenter: parent.verticalCenter; text: ck.text; color: Theme.inkMuted; font.weight: Font.Medium }
        WheelHandler { onWheel: e => ck.step(e.angleDelta.y > 0 ? 1 : -1) }
        Row {
            anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
            Step { path: "M6 12h12"; onStep: ck.step(-1) }
            Label { width: 48; horizontalAlignment: Text.AlignHCenter; anchors.verticalCenter: parent.verticalCenter; text: win.shell.hm(ck.value); font.pixelSize: Theme.tTesto; font.weight: Font.Bold; font.features: { "tnum": 1 } }
            Step { id: plus; path: Icons.plus; onStep: ck.step(1) }
        }
    }
    component Step: Rectangle {
        id: st
        property string path
        signal step()
        width: 28; height: 28; radius: height / 2
        color: Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, sm.pressed ? 0.24 : sm.containsMouse ? 0.14 : 0)
        Glyph { anchors.centerIn: parent; path: st.path; size: 16; stroke: 2.4; color: Theme.ink }
        Tap { id: sm; onPressed: { st.step(); rep.interval = 420; rep.restart(); } onReleased: rep.stop(); onCanceled: rep.stop() }
        Timer { id: rep; repeat: true; onTriggered: { interval = 90; st.step(); } }
    }
    component Switch: Rectangle {
        id: sw
        property bool on: false
        signal clicked()
        width: 46; height: 28; radius: height / 2
        color: on ? Theme.accent : Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, 0.2)
        Behavior on color { ColorAnimation { duration: Theme.breve } }
        Rectangle { y: 3; x: sw.on ? 21 : 3; width: 22; height: 22; radius: height / 2; color: "white"; Behavior on x { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } } }
        Tap { onClicked: sw.clicked() }
    }

    Glass {
        id: panel
        amount: 1
        anchors.bottom: parent.bottom
        width: parent.width
        height: col.implicitHeight + 24
        radius: Theme.rFinestra
        // schermi bassi: tutto il pannello un po' più piccolo, invece di tagliarlo
        readonly property real posto: (win.screen ? win.screen.height : 900) - win.margins.bottom - 12
        transformOrigin: Item.BottomRight
        scale: Math.min(1, posto / height)
        MouseArea { anchors.fill: parent }             // un clic tra un pulsante e l'altro non deve fare niente
        Column {
            id: col
            x: 12; y: 12
            width: parent.width - 24
            spacing: 8

            Item {
                width: parent.width; height: 32
                Label { x: 8; anchors.verticalCenter: parent.verticalCenter; text: win.pause ? Tr.t("Pausa, ancora %1", win.shell.pauseText) : Tr.t("Modalità"); font.features: { "tnum": 1 }; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                Rectangle {
                    id: off
                    anchors.right: parent.right; anchors.rightMargin: 2; anchors.verticalCenter: parent.verticalCenter
                    opacity: win.on || win.pause ? 1 : 0; visible: opacity > 0
                    Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                    width: offText.implicitWidth + 26; height: 30; radius: height / 2
                    color: Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, offMa.containsMouse ? 0.16 : 0.08)
                    Label { id: offText; anchors.centerIn: parent; text: win.pause ? Tr.t("Basta così") : Tr.t("Disattiva") }
                    Tap { id: offMa; onClicked: { win.shell.pauseLeft = 0; win.shell.setMode(""); } }
                }
            }

            // ── palco: la modalità accesa ──
            Item {
                id: stage
                // la riga in fondo: cosa può fare da sola (non tutte ce l'hanno)
                readonly property var extra: ({ lavoro: ["ciclo", Tr.t("Pausa di 5 minuti, poi riparte")], cinema: ["auto", Tr.t("Si accende con un video a tutto schermo")], gioco: ["auto", Tr.t("Si accende con un gioco a tutto schermo")] })[win.shell.modeInfo.id] || null
                width: parent.width
                height: win.on ? 260 + 8 + 94 + (extra ? 48 : 0) : 0
                visible: height > 0
                clip: true
                Behavior on height { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
                ModePlace {
                    id: land
                    shell: win.shell
                    live: win.visible && win.on
                    ModeScene {
                        id: scene
                        z: 3
                        // il proiettore guarda lo schermo; gli altri stanno a sinistra, appoggiati al terreno
                        x: 26; y: 200 - height * 304 / 320; width: 132; height: 132
                        kind: win.on ? win.shell.modeInfo.id : ""
                        running: win.visible && win.on
                        onKindChanged: if (kind !== "") drive.restart()
                        NumberAnimation { id: drive; target: scene; property: "x"; from: -150; to: 26; duration: 620; easing.type: Easing.OutBack; easing.overshoot: 0.9 }
                    }
                    Label { z: 4; x: 18; y: 13; text: win.shell.modeInfo.name; color: land.ink; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
                    Label { z: 4; x: 18; y: 41; width: 215; elide: Text.ElideRight; color: Theme.alpha(land.ink, 0.86); font.features: { "tnum": 1 }
                        text: win.shell.mode === "lavoro" ? Tr.t("Ancora %1", Math.floor(win.shell.focusLeft / 60) + ":" + String(win.shell.focusLeft % 60).padStart(2, "0"))
                            : win.shell.modeUntil > 0 ? Tr.t("Fino alle %1, ancora %2", Qt.formatTime(new Date(win.shell.modeUntil), "HH:mm"), win.shell.modeLeftText) : win.shell.autoOn === win.shell.mode && win.on ? Tr.t("Si spegne quando hai finito")
                            : win.shell.mode === "silenzio" && win.shell.missed > 0 ? (win.shell.missed === 1 ? Tr.t("Una notifica in attesa") : Tr.t("%1 notifiche in attesa", win.shell.missed)) : Tr.t("Accesa finché non la spegni") }
                    Row {
                        z: 4; anchors.horizontalCenter: parent.horizontalCenter; y: 216; spacing: 6
                        Repeater {
                            model: win.shell.mode === "lavoro" ? (win.shell.focusTotal % 60 === 0 && [25, 50, 90].indexOf(win.shell.focusTotal / 60) < 0 ? [25, 50, 90, win.shell.focusTotal / 60] : [25, 50, 90]) : []
                            Durata { required property int modelData; text: Tr.t("%1 min", modelData); on: win.shell.focusTotal === modelData * 60; onClicked: { win.shell.focusTotal = modelData * 60; win.shell.focusLeft = modelData * 60; } }
                        }
                        Durata { visible: win.shell.mode !== "lavoro"; text: Tr.t("Sempre"); on: win.shell.modeUntil === 0; onClicked: win.shell.setMode(win.shell.mode, 0) }
                        Durata { id: hour; visible: win.shell.mode !== "lavoro"; text: Tr.t("1 ora"); on: win.shell.modeSpan === 60; onClicked: win.shell.setMode(win.shell.mode, Date.now() + 3600000) }
                        Durata { visible: win.shell.mode !== "lavoro" && win.shell.mode !== "riposo" && win.shell.mode !== "silenzio"; text: Tr.t("2 ore"); on: win.shell.modeSpan === 120; onClicked: win.shell.setMode(win.shell.mode, Date.now() + 7200000) }
                        Durata { visible: win.shell.mode === "riposo" || win.shell.mode === "silenzio"; text: Tr.t("Domattina"); on: win.shell.modeUntil > 0 && win.shell.modeSpan !== 60; onClicked: win.shell.setMode(win.shell.mode, win.shell.morning()) }
                    }
                }
                // cosa fa questa modalità: ogni pulsante si accende e si spegne
                Grid {
                    y: 268; columns: 3; spacing: 6
                    Repeater {
                        id: opts
                        model: win.shell.modeChoices
                        Rectangle {
                            id: op
                            required property var modelData
                            readonly property bool dead: modelData.k === "urgenti" && !win.shell.modeOpt(win.shell.modeInfo.id, "zitte")
                            readonly property bool lit: !dead && win.shell.modeOpt(win.shell.modeInfo.id, modelData.k)
                            width: (stage.width - 12) / 3; height: 44; radius: Theme.rM
                            opacity: dead ? 0.4 : 1
                            color: lit ? Theme.alpha(win.tint, om.containsMouse ? 0.24 : Theme.dark ? 0.2 : 0.13) : Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, om.containsMouse ? 0.12 : 0.06)
                            scale: om.pressed ? Theme.premuto : 1
                            Behavior on scale { NumberAnimation { duration: Theme.rapido } }
                            Behavior on color { ColorAnimation { duration: Theme.breve } }
                            Rectangle {
                                x: 7; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 30; radius: Theme.rS
                                color: op.lit ? win.tint : Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, 0.1)
                                Behavior on color { ColorAnimation { duration: Theme.breve } }
                                Glyph { anchors.centerIn: parent; path: op.modelData.glyph; size: 17; stroke: 2.2; color: op.lit ? "white" : Theme.inkMuted }
                            }
                            Label { x: 44; width: parent.width - 48; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: op.modelData.name; font.pixelSize: Theme.tNota; font.weight: op.lit ? Font.Bold : Font.DemiBold; color: op.lit ? Theme.ink : Theme.inkMuted }
                            Tap { id: om; enabled: !op.dead; onClicked: win.shell.setModeOpt(win.shell.mode, op.modelData.k, !win.shell.modeOpt(win.shell.mode, op.modelData.k)) }
                        }
                    }
                }
                Rectangle {
                    visible: stage.extra !== null
                    y: 368; width: parent.width; height: 42; radius: Theme.rM
                    color: Theme.alpha(Theme.dark ? "#FFFFFF" : Theme.ink, 0.06)
                    Label { x: 14; anchors.verticalCenter: parent.verticalCenter; text: stage.extra ? stage.extra[1] : "" }
                    Switch { id: extraSwitch; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                        on: stage.extra !== null && win.shell.modeOpt(win.shell.modeInfo.id, stage.extra[0]); onClicked: win.shell.setModeOpt(win.shell.mode, stage.extra[0], !on) }
                }
            }

            // ── le cartoline: una per modalità, ognuna col suo luogo ──
            Row {
                spacing: (col.width - 5 * 78) / 4
                Repeater {
                    id: objs
                    model: win.shell.modes
                    Item {
                        id: ob
                        required property var modelData
                        readonly property bool on: win.shell.mode === modelData.id
                        width: 78; height: 114
                        Rectangle { anchors.fill: carta; anchors.margins: -4; radius: Theme.rXl; color: "transparent"; border.width: 2.5; border.color: win.tint; opacity: ob.on ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.breve } } }
                        Item {
                            id: carta
                            y: 3; width: 78; height: 108
                            scale: obm.pressed ? 0.95 : ob.on ? 0.96 : 1
                            Behavior on scale { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutBack } }
                            Image { anchors.fill: parent; source: "img/modi/carta-" + ob.modelData.id + ".png"; smooth: true; mipmap: true }
                            Image { anchors.horizontalCenter: parent.horizontalCenter; y: obm.containsMouse && !ob.on ? 19 : 24; width: 64; height: 64; sourceSize: Qt.size(128, 128); source: "img/modi/" + ob.modelData.id + ".png"
                                Behavior on y { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutBack } } }
                            Label { anchors.horizontalCenter: parent.horizontalCenter; y: 87; text: ob.modelData.short; color: "white"; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
                        }
                        Tap { id: obm; onClicked: win.shell.setMode(ob.on ? "" : ob.modelData.id) }
                    }
                }
            }

            Rectangle { width: parent.width - 16; x: 8; height: 1; color: Theme.line }

            // ── di notte, da solo ──
            Item {
                width: parent.width; height: 42
                Label { x: 8; y: 3; text: Tr.t("Silenzio di notte") }
                Label { x: 8; y: 21; font.pixelSize: Theme.tNota; font.weight: Font.Medium; color: Theme.inkMuted; text: win.shell.nightOn ? (win.shell.nightNow ? Tr.t("Acceso adesso, fino alle %1", win.shell.hm(win.shell.nightTo)) : Tr.t("Si accende alle %1", win.shell.hm(win.shell.nightFrom))) : Tr.t("Si accende e si spegne da solo") }
                Switch { id: nightSwitch; anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; on: win.shell.nightOn; onClicked: { win.shell.nightOn = !win.shell.nightOn; win.shell.saveNight(); } }
            }
            Item {
                id: hours
                width: parent.width; height: win.shell.nightOn ? 92 : 0
                visible: height > 0
                clip: true
                Behavior on height { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
                Clock { id: fromTime; x: 6; text: Tr.t("Dalle"); value: win.shell.nightFrom; onMoved: v => { win.shell.nightFrom = v; win.shell.saveNight(); } }
                Clock { x: 212; text: Tr.t("Alle"); value: win.shell.nightTo; onMoved: v => { win.shell.nightTo = v; win.shell.saveNight(); } }
                Label { x: 8; y: 58; text: Tr.t("Anche la luce calda"); font.weight: Font.Medium }
                Switch { anchors.right: parent.right; anchors.rightMargin: 6; y: 53; on: win.shell.nightWarm; onClicked: { win.shell.nightWarm = !win.shell.nightWarm; win.shell.saveNight(); } }
            }
        }
    }
}
