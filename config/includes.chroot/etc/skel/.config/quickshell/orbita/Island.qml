import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.Mpris

// Dynamic island: pillola nera che scende dall'alto solo per notifiche e musica e si allarga con un rimbalzo
PanelWindow {
    id: win
    required property var shell

    anchors.top: true
    // l'isola compare solo per notifiche e musica: non toglie spazio alle finestre, ci passa sopra
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 560
    readonly property bool tacca: Tacca.su(win.screen)          // sui MacBook l'isola esce dal notch
    readonly property real nh: Tacca.alta(win.screen)
    implicitHeight: 220 + nh
    color: "transparent"
    WlrLayershell.namespace: "orbita-island"
    WlrLayershell.layer: WlrLayer.Overlay
    mask: Region { item: pill }

    readonly property var player: {
        const ps = Mpris.players.values;
        for (let i = 0; i < ps.length; i++) if (ps[i].isPlaying) return ps[i];
        return ps.length > 0 ? ps[0] : null;
    }
    property bool expanded: false
    readonly property var notif: shell.lastNotif
    // a riposo l'isola non c'è: scende dall'alto solo per una notifica o quando c'è musica
    readonly property string mode: notif ? "notif"
        : (expanded && player) ? "media"
        : (player && player.isPlaying) ? "mini" : "idle"
    readonly property bool shown: mode !== "idle" && !shell.parlando
    onModeChanged: if (mode === "idle") expanded = false
    property bool hover: false
    readonly property var sizes: ({ idle: [120, 32, 16], mini: [200, 32, 16], media: [400, 148, 38], notif: [400, 66, 33] })

    // aggiorna la posizione del brano una volta al secondo
    Timer {
        running: win.player !== null && win.player.isPlaying
        interval: 1000; repeat: true
        onTriggered: win.player.positionChanged()
    }

    // ombra morbida sotto l'isola, così si stacca dallo sfondo chiaro
    Rectangle {
        id: shadowSrc
        x: pill.x; y: pill.y; width: pill.width; height: pill.height
        radius: pill.radius
        color: "black"
        visible: false
        layer.enabled: true
    }
    MultiEffect {
        source: shadowSrc
        x: pill.x; y: pill.y; width: pill.width; height: pill.height
        opacity: pill.opacity * 0.9
        shadowEnabled: true
        shadowColor: Qt.rgba(0, 0, 0, 0.45)
        shadowBlur: 0.9
        shadowVerticalOffset: 6
        shadowScale: 1.0
    }

    // la parte accanto al notch, se lo schermo arriva fin lassù
    Rectangle { visible: win.nh > 0; x: pill.x; y: 0; width: pill.width; height: win.nh; color: "#000000"; opacity: pill.opacity }
    Rectangle {
        id: pill
        anchors.horizontalCenter: parent.horizontalCenter
        // sbuca dall'alto con un rimbalzo, risale e sparisce quando non serve più
        y: win.tacca ? (win.shown ? win.nh : win.nh - height - 2) : win.shown ? 8 : -height - 20
        topLeftRadius: win.tacca ? 0 : radius; topRightRadius: topLeftRadius
        opacity: win.shown ? 1 : 0
        Behavior on y { enabled: !Theme.fermo; SpringAnimation { spring: 3.4; damping: win.tacca ? 0.6 : 0.3; epsilon: 0.3 } }
        Behavior on opacity { NumberAnimation { duration: win.shown ? 160 : 320; easing.type: Easing.OutCubic } }
        // larghezza: parte da una goccia piccola e si apre poco dopo essere scesa
        property bool open: false
        Timer { id: openDelay; interval: 140; onTriggered: pill.open = true }
        Connections {
            target: win
            function onShownChanged() { if (win.shown) openDelay.restart(); else { openDelay.stop(); pill.open = false; } }
        }
        Component.onCompleted: pill.open = win.shown
        width: pill.open ? win.sizes[win.mode][0] : 110
        height: pill.open ? win.sizes[win.mode][1] : 34
        radius: pill.open ? win.sizes[win.mode][2] : 17
        // pillola nera, come la Dynamic Island: niente effetti, solo un filo di bordo
        color: "#000000"
        border.width: win.tacca ? 0 : 1
        border.color: Qt.rgba(1, 1, 1, 0.08)
        clip: true
        Behavior on width { enabled: !Theme.fermo; SpringAnimation { spring: 4; damping: 0.3; epsilon: 0.3 } }
        Behavior on height { enabled: !Theme.fermo; SpringAnimation { spring: 4; damping: 0.3; epsilon: 0.3 } }
        Behavior on radius { enabled: !Theme.fermo; SpringAnimation { spring: 4; damping: 0.3; epsilon: 0.3 } }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            hoverEnabled: true
            onEntered: win.hover = true
            onExited: win.hover = false
            onClicked: {
                win.hover = false;
                if (win.mode === "notif") { win.shell.lastNotif = null; return; }
                if (win.mode === "idle") return;
                win.expanded = !win.expanded;
            }
        }

        // ── compatta: copertina a sinistra, onda a destra ──
        IslandLayer {
            active: win.mode === "mini"
            RoundImage { x: 6; anchors.verticalCenter: parent.verticalCenter; width: 19; height: 19; radius: Theme.rXs; source: win.player ? win.player.trackArtUrl : "" }
            Bars { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; playing: win.player !== null && win.player.isPlaying; barHeight: 13 }
        }

        // ── espansa: lettore musicale ──
        IslandLayer {
            active: win.mode === "media"
            Item {
                anchors.fill: parent
                anchors.margins: 16
                Row {
                    id: head
                    width: parent.width
                    spacing: 14
                    RoundImage { width: 48; height: 48; radius: Theme.rS; source: win.player ? win.player.trackArtUrl : "" }
                    Column {
                        width: parent.width - 48 - 14 - 46
                        anchors.verticalCenter: parent.verticalCenter
                        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: win.player ? (win.player.trackTitle || Tr.t("Brano")) : ""; color: "white"; font.family: Theme.font; font.pixelSize: Theme.tTesto; font.weight: Font.Bold }
                        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: win.player ? (win.player.trackArtist || win.player.identity) : ""; color: Qt.rgba(1, 1, 1, 0.6); font.family: Theme.font; font.pixelSize: Theme.tNota }
                    }
                    Bars { anchors.verticalCenter: parent.verticalCenter; playing: win.player !== null && win.player.isPlaying; barHeight: 20 }
                }
                Row {
                    id: prog
                    anchors.top: head.bottom
                    anchors.topMargin: 10
                    width: parent.width
                    spacing: 10
                    readonly property real frac: (win.player && win.player.length > 0) ? Math.min(1, win.player.position / win.player.length) : 0
                    function fmt(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }
                    Text { text: prog.fmt(win.player ? win.player.position : 0); color: Qt.rgba(1, 1, 1, 0.55); font.family: Theme.mono; font.pixelSize: Theme.tMini; anchors.verticalCenter: parent.verticalCenter }
                    WavyProgress { width: parent.width - 100; height: 14; value: prog.frac; playing: win.player !== null && win.player.isPlaying; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: "-" + prog.fmt(win.player ? win.player.length - win.player.position : 0); color: Qt.rgba(1, 1, 1, 0.55); font.family: Theme.mono; font.pixelSize: Theme.tMini; anchors.verticalCenter: parent.verticalCenter }
                }
                Row {
                    anchors.top: prog.bottom
                    anchors.topMargin: 8
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 36
                    IconTap { glyph: Icons.prev; onTapped: if (win.player) win.player.previous() }
                    IconTap { glyph: (win.player && win.player.isPlaying) ? "M7 4h3v16H7zM14 4h3v16h-3z" : "M7 4l13 8-13 8z"; size: 26; onTapped: if (win.player) win.player.togglePlaying() }
                    IconTap { glyph: Icons.next; onTapped: if (win.player) win.player.next() }
                }
            }
        }

        // ── notifica ──
        IslandLayer {
            active: win.mode === "notif"
            Row {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 12
                NotifIcon { id: nicon; anchors.verticalCenter: parent.verticalCenter; notif: win.notif }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - nicon.width - 12 - (act.visible ? act.width + 12 : 0)
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: win.notif ? Tr.t(win.notif.appName) : ""; color: Qt.rgba(1, 1, 1, 0.6); font.family: Theme.font; font.pixelSize: Theme.tVoce }
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; text: win.notif ? (Tr.t(win.notif.summary) + (win.notif.body ? " · " + Tr.t(win.notif.body) : "")) : ""; color: "white"; font.family: Theme.font; font.pixelSize: Theme.tTesto; font.weight: Font.Bold; textFormat: Text.PlainText }
                }
                Pill {
                    id: act
                    anchors.verticalCenter: parent.verticalCenter
                    visible: win.notif !== null && win.notif.actions.length > 0
                    h: 32
                    text: visible ? win.notif.actions[0].text : ""
                    bg: Theme.p; fg: Theme.onp
                    onClicked: { win.notif.actions[0].invoke(); win.shell.lastNotif = null; }
                }
            }
        }
    }

    // componenti interni
    // icona della notifica: quella dell'app se c'è, altrimenti una campanella su un quadrato
    // arrotondato blu con riflesso; all'arrivo la campanella oscilla come se suonasse
    component NotifIcon: Item {
        id: ni
        property var notif: null
        readonly property string appIcon: (notif && notif.appIcon) ? notif.appIcon : ""
        readonly property string iconSrc: appIcon === "" ? "" : (appIcon.startsWith("/") || appIcon.startsWith("file:") ? appIcon : Quickshell.iconPath(appIcon, true))
        width: 42; height: 42
        onNotifChanged: if (notif) { pop.restart(); ring.restart(); }
        Rectangle {
            id: tile
            anchors.fill: parent
            radius: Theme.rS
            visible: !appImg.visible
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#6AA8FF" }
                GradientStop { position: 0.55; color: "#2F6BFF" }
                GradientStop { position: 1.0; color: "#1F45D6" }
            }
            Rectangle {   // riflesso in alto
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                anchors.margins: 1
                height: parent.height * 0.5
                radius: Theme.rS
                gradient: Gradient {
                    GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.35) }
                    GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0) }
                }
            }
            Item {
                id: bellBox
                anchors.centerIn: parent
                width: 24; height: 24
                transformOrigin: Item.Top
                Glyph { anchors.centerIn: parent; path: Icons.bell; color: "white"; size: 24; stroke: 2.2 }
            }
            Rectangle {   // pallino rosso
                width: 11; height: 11; radius: height / 2
                color: "#FF3B30"
                border.width: 2; border.color: "#000000"
                x: parent.width - 9; y: -2
            }
        }
        Image {
            id: appImg
            anchors.fill: parent
            source: ni.iconSrc
            sourceSize: Qt.size(84, 84)
            visible: status === Image.Ready && ni.iconSrc !== ""
            smooth: true; mipmap: true
        }
        SequentialAnimation {
            id: pop
            NumberAnimation { target: ni; property: "scale"; from: 0.4; to: 1.12; duration: Theme.medio; easing.type: Easing.OutBack }
            NumberAnimation { target: ni; property: "scale"; to: 1.0; duration: Theme.breve; easing.type: Easing.OutCubic }
        }
        SequentialAnimation {
            id: ring
            PauseAnimation { duration: 220 }
            NumberAnimation { target: bellBox; property: "rotation"; to: 18; duration: Theme.rapido; easing.type: Easing.OutCubic }
            NumberAnimation { target: bellBox; property: "rotation"; to: -16; duration: Theme.breve; easing.type: Easing.InOutSine }
            NumberAnimation { target: bellBox; property: "rotation"; to: 12; duration: Theme.rapido; easing.type: Easing.InOutSine }
            NumberAnimation { target: bellBox; property: "rotation"; to: -8; duration: Theme.rapido; easing.type: Easing.InOutSine }
            NumberAnimation { target: bellBox; property: "rotation"; to: 4; duration: Theme.rapido; easing.type: Easing.InOutSine }
            NumberAnimation { target: bellBox; property: "rotation"; to: 0; duration: Theme.rapido; easing.type: Easing.OutCubic }
        }
    }
    component IslandLayer: Item {
        id: layerItem
        property bool active: false
        anchors.fill: parent
        opacity: layerItem.active ? 1 : 0
        scale: layerItem.active ? 1 : 0.88
        visible: opacity > 0.01
        Behavior on opacity { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
        Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: 4; damping: 0.32; epsilon: 0.005 } }
    }
    component IconTap: Item {
        id: tap
        property string glyph
        property real size: 20
        signal tapped()
        width: size; height: size
        Glyph { anchors.centerIn: parent; path: tap.glyph; color: "white"; size: tap.size; stroke: 2.2 }
        MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: tap.tapped() }
    }
    component Bars: Row {
        id: bars
        property bool playing: false
        property real barHeight: 16
        spacing: 2.5
        height: bars.barHeight
        Repeater {
            model: [0.5, 1.0, 0.7, 0.9, 0.55]
            Rectangle {
                required property var modelData
                required property int index
                width: 3; radius: width / 2
                color: Theme.p
                anchors.verticalCenter: parent.verticalCenter
                height: bars.barHeight * modelData
                SequentialAnimation on height {
                    running: bars.playing
                    loops: Animation.Infinite
                    NumberAnimation { to: bars.barHeight * 0.35; duration: 300 + index * 70; easing.type: Easing.InOutSine }
                    NumberAnimation { to: bars.barHeight * modelData; duration: 300 + index * 70; easing.type: Easing.InOutSine }
                }
            }
        }
    }
}
