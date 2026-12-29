import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Effects

// Pagina "nuova scheda": tutto in asse al centro (ora, ricerca, i tuoi siti su una lastra di vetro, da dove riprendere),
// la protezione in una riga sola, e ogni tanto una cometa attraversa il cielo.
Item {
    id: nt
    property bool privat: false
    signal open(string url)

    readonly property var tones: ["#1F7CF0", "#7652F0", "#14995A", "#EA6A0C", "#DB3F78", "#26B5C0", "#3B4658"]
    function colorFor(s) {
        let h = 0;
        for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 997;
        return tones[h % tones.length];
    }
    // stime come quelle di Brave: ~45 KB e ~50 ms risparmiati per ogni richiesta bloccata
    function bytes(n) {
        const kb = n * 45;
        return kb < 1024 ? [Math.round(kb), "KB"] : kb < 1048576 ? [(kb / 1024).toFixed(kb < 10240 ? 1 : 0), "MB"] : [(kb / 1048576).toFixed(1), "GB"];
    }
    function timeSaved(n) {
        const s = n * 0.05;
        return s < 60 ? [Math.round(s), "s"] : s < 3600 ? [Math.round(s / 60), "min"] : s < 86400 ? [(s / 3600).toFixed(1), "ore"] : [(s / 86400).toFixed(1), "giorni"];
    }

    readonly property var cfg: cometa.ntp
    property var recent: []
    function look() { recent = privat ? [] : cometa.recent(4); frostTimer.restart(); }
    Component.onCompleted: look()
    readonly property string hello: { const h = now.getHours(); return h < 5 ? "Buonanotte" : h < 13 ? "Buongiorno" : h < 18 ? "Buon pomeriggio" : "Buonasera"; }

    // il vetro smerigliato ricalcola cosa c'è sotto quando la pagina cambia misura
    property int frostRev: 0
    Timer { id: frostTimer; interval: 80; onTriggered: nt.frostRev++ }
    onWidthChanged: frostTimer.restart()
    onHeightChanged: frostTimer.restart()

    property date now: new Date()
    Timer { interval: 1000; running: nt.visible; repeat: true; onTriggered: nt.now = new Date() }

    // foto NASA: una diversa a ogni nuova scheda
    readonly property bool nasa: (cfg.sfondo || "nasa") === "nasa" && cometa.photos.length > 0
    property int photoIdx: Math.floor(Math.random() * Math.max(1, cometa.photos.length))
    readonly property var photo: nasa ? cometa.photos[photoIdx % cometa.photos.length] : null
    onVisibleChanged: {
        if (!visible) return;
        look();
        if (nasa && cometa.photos.length > 1) photoIdx = (photoIdx + 1 + Math.floor(Math.random() * (cometa.photos.length - 1))) % cometa.photos.length;
    }
    // ── sfondo (raggruppato: il vetro smerigliato lo sfoca) ──
    Item {
        id: bgGroup
        anchors.fill: parent
        // ── sfondo ──
        Rectangle {
            id: backdrop
            anchors.fill: parent
            readonly property var c: nt.privat ? ["#120E24", "#07060F"] : (P.backdrops[nt.cfg.sfondo] || P.backdrops.orbita)
            gradient: Gradient {
                orientation: Gradient.Vertical
                GradientStop { position: 0; color: backdrop.c[0] }
                GradientStop { position: backdrop.c.length > 2 ? 0.55 : 1; color: backdrop.c[1] }
                GradientStop { position: 1; color: backdrop.c[backdrop.c.length - 1] }
            }
        }
        Image {
            id: wall
            anchors.fill: parent
            visible: !nt.privat && status === Image.Ready
            source: nt.privat ? "" : nt.photo ? nt.photo.url : cometa.wallpaper
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            sourceSize.width: 2560
            onStatusChanged: if (status === Image.Error) console.warn("Cometa: sfondo non caricato", source)
        }
        // velo scuro in alto e in basso, per leggere bene il testo bianco (solo sulle foto)
        Rectangle {
            anchors.fill: parent
            visible: wall.visible
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(0.02, 0.04, 0.1, 0.62) }
                GradientStop { position: 0.4; color: Qt.rgba(0.02, 0.04, 0.1, 0.34) }
                GradientStop { position: 0.75; color: Qt.rgba(0.02, 0.04, 0.1, 0.30) }
                GradientStop { position: 1.0; color: Qt.rgba(0.02, 0.04, 0.1, 0.55) }
            }
        }
        // privata: un alone viola
        Rectangle {
            visible: nt.privat
            width: nt.width * 0.8; height: width; radius: width / 2
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -nt.height * 0.15
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(0.46, 0.32, 0.94, 0.22) }
                GradientStop { position: 0.6; color: Qt.rgba(0.46, 0.32, 0.94, 0) }
            }
        }

    }

    // ── una cometa attraversa il cielo, poi sparisce per un po' (si disegna solo mentre passa) ──
    Timer { id: sky; interval: 2200; repeat: true; running: nt.visible && !nt.privat; onTriggered: { interval = 28000 + Math.random() * 20000; comet.active = true; } }
    Loader {
        id: comet
        active: false; anchors.fill: parent
        sourceComponent: Item {
            id: sk
            property real t: 0
            readonly property real y0: nt.height * (0.05 + Math.random() * 0.16)
            NumberAnimation on t { from: 0; to: 1; duration: 2600; easing.type: Easing.InOutSine; onFinished: comet.active = false }
            Item {
                x: nt.width * (1.05 - 1.25 * sk.t); y: sk.y0 + nt.height * 0.2 * sk.t
                rotation: -Math.atan2(nt.height * 0.2, nt.width * 1.25) * 180 / Math.PI
                opacity: Math.min(1, 6 * sk.t, 6 * (1 - sk.t))
                Rectangle { y: -1.5; width: 230; height: 3; radius: height / 2; gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#FFFFFF" } GradientStop { position: 0.2; color: Qt.rgba(1, 0.72, 0.36, 0.85) } GradientStop { position: 1; color: Qt.rgba(0.35, 0.65, 1, 0) } } }
                Rectangle { x: -9; y: -9; width: 18; height: 18; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.18) }
                Rectangle { x: -4; y: -4; width: 8; height: 8; radius: height / 2; color: "white" }
            }
        }
    }

    // ── centro: ricerca e preferiti ──
    Column {
        id: col
        width: Math.min(660, nt.width - 64)
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(28, (nt.height - height) * (nt.privat ? 0.42 : 0.40))
        spacing: 26
        onYChanged: frostTimer.restart()
        onHeightChanged: frostTimer.restart()

        Column {
            visible: nt.privat
            width: parent.width
            spacing: 12
            Rectangle {
                width: 76; height: 76; radius: P.rFinestra
                anchors.horizontalCenter: parent.horizontalCenter
                color: Qt.rgba(0.46, 0.32, 0.94, 0.22)
                border.width: 1; border.color: Qt.rgba(0.72, 0.62, 1, 0.3)
                Ic { anchors.centerIn: parent; d: P.mask; size: 40; stroke: 1.8; color: "#CDBEFF" }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Finestra privata"
                font.family: P.display; font.pixelSize: P.tTestata; font.weight: Font.DemiBold
                color: "white"
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                lineHeight: 1.3
                text: "Cometa non salva cronologia, cookie né dati dei moduli. Tutto sparisce quando chiudi le schede private. Il tuo fornitore di internet vede comunque i siti che visiti."
                font.family: P.ui; font.pixelSize: P.tTesto
                color: Qt.rgba(1, 1, 1, 0.66)
            }
        }

        // ora e saluto
        Column {
            visible: !nt.privat && nt.cfg.orologio !== false
            width: parent.width; spacing: -4
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(nt.now, "HH:mm")
                font.family: P.display; font.pixelSize: nt.height < 640 ? 76 : 108; font.weight: Font.Medium; font.letterSpacing: -4
                color: "white"
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: nt.hello + "  ·  " + nt.now.toLocaleDateString(Qt.locale("it_IT"), "dddd d MMMM")
                font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold
                color: Qt.rgba(1, 1, 1, 0.86)
            }
        }

        // ricerca
        Item {
            width: parent.width; height: 56
            Glass { anchors.fill: parent; radius: P.rFinestra; tint: field.activeFocus ? 0.18 : sma.containsMouse ? 0.14 : 0.11 }
            MouseArea { id: sma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
            Ic { x: 22; anchors.verticalCenter: parent.verticalCenter; d: P.search; size: 19; color: "white" }
            TextField {
                id: field
                anchors.fill: parent
                leftPadding: 54; rightPadding: 22
                background: null
                font.family: P.ui; font.pixelSize: P.tCapo
                color: "white"
                placeholderText: "Cerca con " + ({ duckduckgo: "DuckDuckGo", startpage: "Startpage", google: "Google", brave: "Brave" }[cometa.searchEngine] || "DuckDuckGo") + " o scrivi un indirizzo"
                placeholderTextColor: Qt.rgba(1, 1, 1, 0.72)
                selectionColor: P.alpha(P.accent, 0.3)
                onAccepted: { const u = cometa.toUrl(text); text = ""; nt.open(u); }
            }
        }

        // siti preferiti
        Item {
            visible: !nt.privat && nt.cfg.siti !== false && cometa.favorites.length > 0
            anchors.horizontalCenter: parent.horizontalCenter
            width: sites.cols * 96 + (sites.cols - 1) * 8 + 32; height: sites.height + 30
            Glass { anchors.fill: parent; radius: P.rFinestra; tint: 0.10 }
        Flow {
            id: sites
            x: 16; y: 18
            width: cols * 96 + (cols - 1) * 8
            spacing: 8
            readonly property int cols: Math.max(1, Math.min(6, Math.floor((nt.width - 96) / 104), cometa.favorites.length))
            Repeater {
                model: cometa.favorites.slice(0, 12)
                Item {
                    id: tile
                    required property var modelData
                    width: 96; height: 94
                    Item {
                        id: sq
                        width: 60; height: 60
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: tma.containsMouse ? -2 : 1
                        Behavior on y { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
                        readonly property var ic: siteIcons.get(tile.modelData.url, siteIcons.rev)
                        // ombra morbida sotto il riquadro
                        Rectangle {
                            anchors.fill: parent; anchors.topMargin: 3; anchors.bottomMargin: -3
                            radius: P.rL; color: Qt.rgba(0, 0, 0, tma.containsMouse ? 0.32 : 0.22)
                        }
                        Rectangle {
                            id: plate
                            anchors.fill: parent
                            radius: P.rM
                            color: "white"
                            // icona piccola (favicon) al centro del riquadro bianco
                            Image {
                                anchors.centerIn: parent
                                width: 36; height: 36
                                visible: !!sq.ic.src && !sq.ic.full
                                source: visible ? sq.ic.src : ""
                                sourceSize: Qt.size(72, 72)
                                smooth: true; mipmap: true
                            }
                            // nessuna icona: l'iniziale, nel colore del sito
                            Text {
                                anchors.centerIn: parent
                                visible: !sq.ic.src
                                text: (tile.modelData.title || "?").charAt(0).toUpperCase()
                                font.family: P.display; font.pixelSize: P.tTestata; font.weight: Font.Bold
                                color: nt.colorFor(tile.modelData.url)
                            }
                        }
                        // icona "piena" (apple-touch-icon): occupa tutto il riquadro, con gli angoli tondi
                        Image {
                            id: fullIc
                            anchors.fill: parent
                            visible: false
                            source: sq.ic.full ? sq.ic.src : ""
                            sourceSize: Qt.size(136, 136)
                            smooth: true; mipmap: true
                        }
                        Rectangle { id: icMask; anchors.fill: parent; radius: P.rM; visible: false; layer.enabled: true; layer.smooth: true }
                        MultiEffect {
                            anchors.fill: parent
                            visible: !!sq.ic.full
                            source: fullIc
                            maskEnabled: true
                            maskSource: icMask
                            maskThresholdMin: 0.5
                            maskSpreadAtMin: 1.0
                        }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 70
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        text: tile.modelData.title
                        font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.DemiBold
                        color: "white"
                    }
                    MouseArea {
                        id: tma
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: nt.open(tile.modelData.url)
                    }
                }
            }
        }
        }

        // riprendi da dove eri: gli ultimi siti visti
        Column {
            visible: !nt.privat && nt.cfg.recenti !== false && nt.recent.length > 0 && nt.height > 580
            width: parent.width; spacing: 10
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Riprendi"; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: Qt.rgba(1, 1, 1, 0.7) }
            Row {
                id: rr
                anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
                Repeater {
                    model: nt.recent
                    Rectangle {
                        id: rc
                        required property var modelData
                        readonly property var ic: siteIcons.get(modelData.url, siteIcons.rev)
                        width: Math.min(200, (col.width - 30) / nt.recent.length); height: 48; radius: P.rM
                        color: Qt.rgba(0.03, 0.07, 0.17, rma.containsMouse ? 0.62 : 0.42)
                        border.width: 1; border.color: Qt.rgba(1, 1, 1, rma.containsMouse ? 0.3 : 0.14)
                        Behavior on color { ColorAnimation { duration: P.breve } }
                        Rectangle {
                            x: 10; anchors.verticalCenter: parent.verticalCenter; width: 28; height: 28; radius: P.rS; color: "white"
                            Image { id: rim; anchors.centerIn: parent; width: 18; height: 18; sourceSize: Qt.size(36, 36); source: rc.ic.src || ""; smooth: true; mipmap: true; visible: status === Image.Ready }
                            Text { anchors.centerIn: parent; visible: !rim.visible; text: rc.modelData.host.charAt(0).toUpperCase(); font.family: P.display; font.pixelSize: P.tCapo; font.weight: Font.Bold; color: nt.colorFor(rc.modelData.host) }
                        }
                        Column {
                            x: 48; width: parent.width - 58; anchors.verticalCenter: parent.verticalCenter
                            Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: rc.modelData.title; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: "white" }
                            Text { width: parent.width; elide: Text.ElideRight; text: rc.modelData.host; font.family: P.ui; font.pixelSize: P.tMini; font.weight: Font.Medium; color: Qt.rgba(1, 1, 1, 0.7) }
                        }
                        MouseArea { id: rma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: nt.open(rc.modelData.url) }
                    }
                }
            }
        }
    }

    // in basso a sinistra: di che foto si tratta
    Column {
        visible: !nt.privat && nt.photo !== null
        x: 36
        anchors.bottom: shieldLine.top; anchors.bottomMargin: 8
        spacing: 2
        Text {
            text: nt.photo ? nt.photo.titolo : ""
            font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Bold
            color: "white"
        }
        Text {
            text: nt.photo ? "Foto: " + nt.photo.crediti : ""
            font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Medium
            color: Qt.rgba(1, 1, 1, 0.7)
        }
    }
    // in basso a sinistra: stato della protezione
    Row {
        id: shieldLine
        visible: !nt.privat
        x: 36
        anchors.bottom: parent.bottom; anchors.bottomMargin: 26
        spacing: 8
        Ic { anchors.verticalCenter: parent.verticalCenter; d: P.shieldFill; filled: true; size: 15; color: cometa.blockTrackers ? P.shieldTone : Qt.rgba(1, 1, 1, 0.5) }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            readonly property var b: nt.bytes(cometa.blockedTotal)
            readonly property var t: nt.timeSaved(cometa.blockedTotal)
            text: (cometa.blockTrackers ? "Protezione attiva" : "Protezione spenta") + (nt.cfg.statistiche !== false && cometa.blockedTotal > 0 ? "  ·  " + cometa.blockedTotal.toLocaleString(Qt.locale("it_IT"), "f", 0) + " tracker fermati  ·  " + b[0] + " " + b[1] + (Number(t[0]) === 0 ? "" : " e " + t[0] + " " + t[1]) + " risparmiati" : "")
            font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.DemiBold
            color: Qt.rgba(1, 1, 1, 0.78)
        }
    }

    // ── Personalizza (in basso a destra) ──
    Rectangle {
        id: custBtn
        visible: !nt.privat
        anchors.right: parent.right; anchors.rightMargin: 28
        anchors.bottom: parent.bottom; anchors.bottomMargin: 20
        height: 36; radius: height / 2
        width: custRow.implicitWidth + 28
        color: Qt.rgba(0, 0, 0, cbma.containsMouse || cust.opened ? 0.45 : 0.3)
        Row {
            id: custRow
            anchors.centerIn: parent
            spacing: 8
            Ic { anchors.verticalCenter: parent.verticalCenter; d: P.sliders; size: 16; color: "white" }
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Personalizza"; font.family: P.ui; font.pixelSize: P.tVoce; font.weight: Font.Bold; color: "white" }
        }
        MouseArea { id: cbma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cust.open() }
    }

    Popup {
        id: cust
        parent: custBtn
        x: custBtn.width - width
        y: -height - 12
        width: 380
        padding: 20
        background: Rectangle {
            radius: P.rXl; color: P.card; border.width: 1; border.color: P.line
            Rectangle { z: -1; anchors.fill: parent; anchors.topMargin: 10; anchors.margins: -4; radius: P.rFinestra; color: Qt.rgba(0.02, 0.05, 0.12, 0.22) }
        }
        contentItem: Column {
            spacing: 14
            Text { text: "Personalizza la nuova scheda"; font.family: P.display; font.pixelSize: P.tTitolo; font.weight: Font.DemiBold; color: P.ink }
            Text { text: "Sfondo"; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: P.subtle }
            Grid {
                columns: 4
                spacing: 8
                Repeater {
                    model: [["nasa", "Foto NASA"], ["orbita", "Orbita"], ["aurora", "Aurora"], ["oceano", "Oceano"], ["alba", "Alba"], ["notte", "Notte"], ["mia", "Tua foto"]]
                    Item {
                        required property var modelData
                        readonly property bool sel: nt.cfg.sfondo === modelData[0]
                        width: 80; height: 76
                        Rectangle {
                            id: thumb
                            width: parent.width; height: 54; radius: P.rS
                            clip: true
                            border.width: parent.sel ? 2.5 : 1
                            border.color: parent.sel ? P.accent : P.line
                            readonly property var c: P.backdrops[parent.modelData[0]] || ["#3B4658", "#1B2330"]
                            gradient: Gradient {
                                GradientStop { position: 0; color: thumb.c[0] }
                                GradientStop { position: 1; color: thumb.c[thumb.c.length - 1] }
                            }
                            Image {
                                anchors.fill: parent; anchors.margins: thumb.border.width
                                visible: parent.parent.modelData[0] === "orbita" && status === Image.Ready
                                source: parent.parent.modelData[0] === "orbita" ? cometa.defaultWallpaper : ""
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 240
                                asynchronous: true
                            }
                            Ic { anchors.centerIn: parent; visible: parent.parent.modelData[0] === "mia"; d: P.image; size: 22; color: "white" }
                            Image {
                                anchors.fill: parent; anchors.margins: thumb.border.width
                                visible: parent.parent.modelData[0] === "nasa" && status === Image.Ready
                                source: parent.parent.modelData[0] === "nasa" && cometa.photos.length ? cometa.photos[0].url : ""
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 200
                                asynchronous: true
                            }
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: 58
                            text: parent.modelData[1]
                            font.family: P.ui; font.pixelSize: P.tNota; font.weight: parent.sel ? Font.Bold : Font.Medium
                            color: parent.sel ? P.accent : P.muted
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: parent.modelData[0] === "mia" ? picker.open() : cometa.setNtp("sfondo", parent.modelData[0])
                        }
                    }
                }
            }
            Rectangle { width: parent.width; height: 1; color: P.line }
            Repeater {
                model: [["statistiche", "Statistiche della protezione"], ["orologio", "Orologio e data"], ["siti", "Siti preferiti"], ["recenti", "Riprendi da dove eri"]]
                Item {
                    required property var modelData
                    width: cust.availableWidth; height: 38
                    Text { anchors.verticalCenter: parent.verticalCenter; text: parent.modelData[1]; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Medium; color: P.ink }
                    Rectangle {
                        id: sw
                        readonly property bool on: nt.cfg[parent.modelData[0]] !== false
                        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        width: 44; height: 26; radius: height / 2
                        color: on ? P.accent : P.alpha(P.ink, 0.16)
                        Behavior on color { ColorAnimation { duration: P.breve } }
                        Rectangle {
                            width: 20; height: 20; radius: height / 2; y: 3
                            x: sw.on ? sw.width - 23 : 3
                            color: "white"
                            Behavior on x { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
                        }
                    }
                    MouseArea {
                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                        onClicked: cometa.setNtp(parent.modelData[0], !sw.on)
                    }
                }
            }
        }
    }

    FileDialog {
        id: picker
        title: "Scegli un'immagine per lo sfondo"
        nameFilters: ["Immagini (*.png *.jpg *.jpeg *.webp)"]
        onAccepted: cometa.setWallpaperFile(selectedFile.toString())
    }

    // vetro liquido: lo sfondo dietro si piega verso i bordi come in una lente (shaders/vetro.frag)
    component Glass: Item {
        id: gl
        property real radius: P.rFinestra
        property real tint: 0.08
        readonly property real pad: 28
        Rectangle {   // ombra appena sotto il vetro
            anchors.fill: parent; anchors.topMargin: 6; anchors.bottomMargin: -6; anchors.leftMargin: 4; anchors.rightMargin: 4
            radius: gl.radius
            color: Qt.rgba(0, 0, 0, 0.16)
        }
        ShaderEffectSource {
            id: gsrc
            visible: false
            sourceItem: bgGroup
            live: true
            width: gl.width + 2 * gl.pad; height: gl.height + 2 * gl.pad
            sourceRect: {
                nt.frostRev; gl.width; gl.height;
                const p = gl.mapToItem(bgGroup, 0, 0);
                return Qt.rect(p.x - gl.pad, p.y - gl.pad, gl.width + 2 * gl.pad, gl.height + 2 * gl.pad);
            }
        }
        ShaderEffect {
            id: fx
            anchors.fill: parent
            property var src: gsrc
            property size size: Qt.size(width, height)
            property real radius: gl.radius
            property real bezel: Math.min(height / 2, 24)
            property real strength: 22
            property real frost: 2.6
            property real tint: gl.tint
            property real pad: gl.pad
            fragmentShader: Qt.resolvedUrl("../shaders/vetro.frag.qsb")
            Behavior on tint { NumberAnimation { duration: P.breve } }
        }
        Rectangle {   // se lo shader non parte: vetro semplice
            anchors.fill: parent; radius: gl.radius
            visible: fx.status === ShaderEffect.Error
            color: Qt.rgba(1, 1, 1, 0.22); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.4)
        }
    }

}
