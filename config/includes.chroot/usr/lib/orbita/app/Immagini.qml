import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Window
import "ui"

// Immagini: la griglia delle foto e, con un clic, la foto grande su fondo scuro.
Window {
    id: win
    width: 1080; height: 720
    minimumWidth: 480; minimumHeight: 340
    visible: true
    title: big ? path.split("/").pop() : Ui.t("Immagini")
    color: big ? "#0A0E16" : Ui.side

    property string dir: ""
    property var pics: []
    property int at: -1
    readonly property bool big: at >= 0
    readonly property string path: big && at < pics.length ? pics[at] : ""
    property int turn: 0
    onPathChanged: Sys.here(path || dir)
    onDirChanged: Sys.here(path || dir)
    property real zoom: 1
    readonly property bool wide: turn % 180 !== 0

    property real larga: Number(Sys.recall("immagini-larga")) || 210     // quanto sono grandi nella griglia
    property var dati: ({})                 // per ogni foto: quando e quanto è larga rispetto all'altezza
    function load(d) { dir = d; pics = Sys.pictures(d); Sys.album(d); }
    Connections { target: Sys; function onAlbumReady(d, l) { if (d !== win.dir) return; const m = {}; for (const f of l) m[f.path] = f; win.dati = m; } }
    function giorno(t) {
        const d = new Date(t * 1000), n = new Date(), g = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), k = Math.round((g(n) - g(d)) / 864e5);
        if (k <= 0) return Ui.t("Oggi"); if (k === 1) return Ui.t("Ieri"); if (k < 7) return Ui.t("Questa settimana");
        const m = Ui.loc.standaloneMonthName(d.getMonth()); return m.charAt(0).toUpperCase() + m.slice(1) + (d.getFullYear() === n.getFullYear() ? "" : " " + d.getFullYear());
    }
    // il mosaico: file di foto intere, larghe da bordo a bordo; la prima fila è più alta
    readonly property var righe: {
        const W = Math.max(200, g.width - 12), out = []; let fila = [], somma = 0, ora = null, prima = true;
        const chiudi = piena => {
            if (!fila.length) return;
            const alta = larga * (prima ? 1.55 : 0.92), h = Math.round(piena ? Math.min(W / somma, alta * 1.5) : Math.min(alta, W / somma)), giusta = piena && W / somma <= alta * 1.5; let x = 0;
            const foto = fila.map((f, i) => { const w = giusta && i === fila.length - 1 ? Math.floor(W) - x : Math.floor(h * f.k); x += w; return { i: f.i, p: f.p, w: w }; });
            out.push({ h: h, foto: foto }); fila = []; somma = 0; prima = false;
        };
        pics.forEach((p, i) => {
            const f = dati[p], q = f ? giorno(f.time) : null;
            if (q !== null && q !== ora) { chiudi(false); ora = q; out.push({ h: out.length ? 58 : 38, giorno: q }); }
            const k = Math.max(0.55, Math.min(2.6, f ? f.k : 1.5)); fila.push({ i: i, p: p, k: k }); somma += k;
            if (W / somma <= larga * (prima ? 1.55 : 0.92)) chiudi(true);
        });
        chiudi(false); return out;
    }
    function show(i) { if (!pics.length) { at = -1; return; } at = (i + pics.length) % pics.length; reset(); }
    function reset() { turn = 0; zoom = 1; box.x = Qt.binding(() => 0); box.y = Qt.binding(() => 0); }
    function scaleBy(k, x, y) {
        const z = Math.max(1, Math.min(12, zoom * k)); if (z === zoom) return;
        const r = z / zoom, cx = x - stage.width / 2, cy = y - stage.height / 2;
        const nx = z === 1 ? 0 : cx - (cx - box.x) * r, ny = z === 1 ? 0 : cy - (cy - box.y) * r;
        zoom = z; box.x = nx; box.y = ny;
    }
    // a voce
    function voce(cosa, d) {
        if (cosa === "tutte") { at = -1; return ""; }
        if (!pics.length) return null;
        if (cosa === "avanti") { show(at + 1); return ""; }
        if (cosa === "indietro") { show(big ? at - 1 : pics.length - 1); return ""; }
        if (!big) return null;
        if (cosa === "ruota") turn += 90; else if (cosa === "piu") scaleBy(1.5, stage.width / 2, stage.height / 2); else if (cosa === "meno") scaleBy(1 / 1.5, stage.width / 2, stage.height / 2); else return null;
        return "";
    }
    function trash() {
        const p = path;
        ask.show(Ui.t("Spostare nel cestino?"), p.split("/").pop(), Ui.t("Sposta"), null, () => { Sys.trash([p]); const i = at; pics = pics.filter(x => x !== p); if (!pics.length) at = -1; else show(Math.min(i, pics.length - 1)); }, true);
    }
    Component.onCompleted: {
        if (Sys.arg === "") return load(Sys.picturesDir());
        if (Sys.isDir(Sys.arg)) return load(Sys.arg);
        load(Sys.parent(Sys.arg)); let i = pics.indexOf(Sys.arg);
        if (i < 0) { pics = [Sys.arg].concat(pics); i = 0; }
        show(i);
    }
    Item {
        id: keys
        focus: true
        Keys.onPressed: e => {
            e.accepted = true;
            if (e.modifiers & Qt.ControlModifier && (e.key === Qt.Key_Q || e.key === Qt.Key_W)) Qt.quit();
            else if (!win.big) e.accepted = false;
            else if (e.key === Qt.Key_Left) win.show(win.at - 1); else if (e.key === Qt.Key_Right || e.key === Qt.Key_Space) win.show(win.at + 1);
            else if (e.key === Qt.Key_Escape) { if (win.visibility === Window.FullScreen) win.showNormal(); else win.at = -1; }
            else if (e.key === Qt.Key_F || e.key === Qt.Key_F11) full.clicked();
            else if (e.key === Qt.Key_R) win.turn += 90;
            else if (e.text === "+") win.scaleBy(1.3, stage.width / 2, stage.height / 2); else if (e.text === "-") win.scaleBy(1 / 1.3, stage.width / 2, stage.height / 2);
            else if (e.key === Qt.Key_Delete) win.trash();
            else e.accepted = false;
        }
    }

    // ── griglia ──
    Item {
        anchors.fill: parent
        visible: !win.big
        Foglio { id: fo; anchors.fill: parent; anchors.margins: 8 }
        Text { id: h; x: 32; y: 28; text: win.dir === Sys.picturesDir() ? Ui.t("Immagini") : win.dir.split("/").pop(); textFormat: Text.PlainText; color: Ui.ink; font.family: Ui.display; font.pixelSize: 30; font.weight: Font.Bold }
        Text { anchors.left: h.right; anchors.leftMargin: 12; anchors.baseline: h.baseline; text: win.pics.length === 1 ? Ui.t("1 foto") : Ui.t("%1 foto", win.pics.length); visible: win.pics.length > 0; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 14 }
        Row { anchors.right: parent.right; anchors.rightMargin: 26; y: 27; spacing: 12
            Ic { visible: win.pics.length > 0 && win.width > 640; anchors.verticalCenter: parent.verticalCenter; name: "img"; size: 16; color: Ui.subtle }
            Bar { visible: win.pics.length > 0 && win.width > 640; anchors.verticalCenter: parent.verticalCenter; width: 120; from: 130; to: 380; value: win.larga; onMoved: v => win.larga = v; onReleased: v => Sys.remember("immagini-larga", String(Math.round(v))) }
            IconBtn { icon: "folder"; tip: Ui.t("Apri la cartella"); onClicked: Sys.open(win.dir) } }
        ListView {
            id: g
            anchors.fill: parent; anchors.topMargin: 84; anchors.leftMargin: 26; anchors.rightMargin: 22; anchors.bottomMargin: 10; clip: true
            model: win.visible ? win.righe : []; cacheBuffer: 900; bottomMargin: 14; reuseItems: false
            C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 7; radius: 4; color: Ui.alpha(Ui.ink, 0.25) } }
            delegate: Item {
                id: riga
                required property var modelData
                width: g.width - 12; height: modelData.h
                Text { visible: !!riga.modelData.giorno; x: 6; anchors.bottom: parent.bottom; anchors.bottomMargin: 9; text: riga.modelData.giorno || ""; color: Ui.ink; font.family: Ui.display; font.pixelSize: 19; font.weight: Font.Bold }
                Row {
                    Repeater {
                        model: riga.modelData.foto || []
                        Item {
                            id: t
                            required property var modelData
                            width: modelData.w; height: riga.height
                            Item {
                                anchors.fill: parent; anchors.margins: 5; clip: true
                                Rectangle { anchors.fill: parent; radius: 18; color: Ui.hover }
                                Image { anchors.fill: parent; source: Sys.url(t.modelData.p); sourceSize.height: Math.ceil(riga.height / 120) * 160; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; autoTransform: true; opacity: status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 220 } }
                                    scale: tm.containsMouse ? 1.04 : 1; Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } }
                                Tondo { raggio: 18 }
                                Rectangle { anchors.fill: parent; radius: 18; color: "transparent"; border.width: 1; border.color: Ui.alpha(Ui.ink, 0.07) }
                                MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.show(t.modelData.i) }
                            }
                        }
                    }
                }
            }
        }
        Column {
            visible: win.pics.length === 0; anchors.centerIn: parent; spacing: 12
            Og { anchors.horizontalCenter: parent.horizontalCenter; nome: "macchina"; width: 190; height: 190 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: Ui.t("Qui non ci sono ancora foto"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
        }
    }

    // ── foto grande ──
    Item {
        id: stage
        anchors.fill: parent
        visible: win.big; clip: true
        // lo sfondo prende i colori della foto (una miniatura di pochi punti, tirata grande)
        Image { anchors.fill: parent; anchors.margins: -60; source: win.path !== "" ? Sys.url(win.path) : ""; sourceSize: Qt.size(12, 8); fillMode: Image.Stretch; smooth: true; asynchronous: true; cache: false; opacity: 0.42 }
        Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Qt.rgba(0.03, 0.05, 0.1, 0.35) } GradientStop { position: 1; color: Qt.rgba(0.03, 0.05, 0.1, 0.8) } } }
        Item {
            id: box
            width: stage.width; height: stage.height
            Item {
                anchors.centerIn: parent
                width: win.wide ? stage.height : stage.width; height: win.wide ? stage.width : stage.height
                rotation: win.turn; scale: win.zoom
                Behavior on rotation { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                AnimatedImage { id: ph; anchors.fill: parent; anchors.margins: win.zoom > 1 || win.visibility === Window.FullScreen ? 0 : 26; anchors.bottomMargin: win.zoom > 1 || win.wide || win.visibility === Window.FullScreen ? anchors.margins : 150; source: win.path !== "" ? Sys.url(win.path) : ""; fillMode: Image.PreserveAspectFit; asynchronous: true; cache: false; mipmap: true; autoTransform: true }
            }
        }
        Text { visible: ph.status === Image.Error; anchors.centerIn: parent; text: Ui.t("Questa immagine non si apre"); color: "#AEB9CB"; font.family: Ui.font; font.pixelSize: 15 }
        MouseArea {
            anchors.fill: parent; hoverEnabled: true
            property point last
            onPressed: m => last = Qt.point(m.x, m.y)
            onPositionChanged: m => { idle.restart(); if (pressed && win.zoom > 1) { box.x += m.x - last.x; box.y += m.y - last.y; last = Qt.point(m.x, m.y); } }
            onDoubleClicked: m => { if (win.zoom > 1) win.scaleBy(0.001, m.x, m.y); else win.scaleBy(2.5, m.x, m.y); }
            onWheel: w => win.scaleBy(Math.pow(1.0016, w.angleDelta.y || w.pixelDelta.y * 3), w.x, w.y)
        }
        Timer { id: idle; interval: 2600; running: win.big }
        HoverHandler { id: hov; target: pill }
        component Dark: IconBtn { ink: "white"; over: Qt.rgba(1, 1, 1, 0.16) }
        Dark { visible: win.pics.length > 1 && idle.running; x: 14; anchors.verticalCenter: parent.verticalCenter; width: 44; height: 44; radius: 22; color: Qt.rgba(0, 0, 0, 0.4); icon: "left"; onClicked: win.show(win.at - 1) }
        Dark { visible: win.pics.length > 1 && idle.running; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; width: 44; height: 44; radius: 22; color: Qt.rgba(0, 0, 0, 0.4); icon: "right"; onClicked: win.show(win.at + 1) }
        ListView {
            id: striscia
            visible: win.pics.length > 1; opacity: pill.opacity; orientation: ListView.Horizontal; spacing: 6; clip: true
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: pill.top; anchors.bottomMargin: 12; width: Math.min(contentWidth, parent.width - 120); height: 58
            model: win.big ? win.pics : []; currentIndex: win.at; highlightMoveDuration: 220; preferredHighlightBegin: width / 2 - 29; preferredHighlightEnd: width / 2 + 29; highlightRangeMode: ListView.ApplyRange
            delegate: Item {
                id: mi
                required property string modelData
                required property int index
                width: 58; height: 58; opacity: index === win.at ? 1 : mm.containsMouse ? 0.85 : 0.5; Behavior on opacity { NumberAnimation { duration: 160 } }
                Image { anchors.fill: parent; anchors.margins: 3; source: Sys.url(mi.modelData); sourceSize.height: 110; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; autoTransform: true }
                Rectangle { visible: mi.index === win.at; anchors.fill: parent; color: "transparent"; radius: 5; border.width: 2; border.color: "white" }
                MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: idle.restart(); onClicked: { idle.restart(); win.show(mi.index); } }
            }
        }
        Rectangle {
            id: pill
            opacity: idle.running || ph2.hovered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 250 } }
            HoverHandler { id: ph2 }
            anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 18
            width: r.implicitWidth + 16; height: 50; radius: 25; color: Qt.rgba(0.09, 0.12, 0.18, 0.92); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14)
            Row {
                id: r
                anchors.centerIn: parent; spacing: 2
                Dark { icon: "grid"; tip: ""; onClicked: win.at = -1 }
                Text { anchors.verticalCenter: parent.verticalCenter; leftPadding: 10; rightPadding: 12; text: Ui.t("%1 di %2", win.at + 1, win.pics.length) + "  ·  " + Sys.about(win.path); color: "#C9D3E2"; font.family: Ui.font; font.pixelSize: 13 }
                Dark { icon: "minus"; enabled: win.zoom > 1; onClicked: win.scaleBy(1 / 1.4, stage.width / 2, stage.height / 2) }
                Dark { icon: "plus"; onClicked: win.scaleBy(1.4, stage.width / 2, stage.height / 2) }
                Dark { icon: "rotate"; onClicked: win.turn += 90 }
                Dark { id: full; icon: "fit"; onClicked: win.visibility === Window.FullScreen ? win.showNormal() : win.showFullScreen() }
                Dark { icon: "trash"; onClicked: win.trash() }
            }
        }
    }
    Ask { id: ask; onVisibleChanged: if (!visible) keys.forceActiveFocus() }
}
