import QtQuick
import QtQuick.Window
import Orbita 1.0
import "ui"

// Ritocca: ritaglia, evidenzia, disegna, scrivi, nascondi.  orbita-app ritocca FOTO
// I segni li disegna Foglio (foglio.py); qui strumenti, colori e mouse. L'originale non si tocca mai.
Window {
    id: win
    width: 1080; height: 740
    minimumWidth: 660; minimumHeight: 420
    visible: true
    title: Sys.arg.split("/").pop() || Ui.t("Ritocca")
    color: Ui.bg

    property string tool: "freccia"
    property color ink: "#FF7A1A"
    property color other: "#FF7A1A"      // l'evidenziatore parte giallo; agli altri strumenti torna il colore di prima
    property bool marking: false
    property real thick: 1                         // 0.6 sottile, 1 medio, 1.8 grosso
    property bool bad: false
    readonly property real unit: Math.max(2, Math.max(sheet.imgWidth, sheet.imgHeight) / 320) * thick
    readonly property var tools: [["ritaglia", "crop", Ui.t("Ritaglia"), "R"], ["freccia", "arrow", Ui.t("Freccia"), "F"], ["riquadro", "box", Ui.t("Riquadro"), "Q"], ["penna", "pen", Ui.t("Penna"), "P"], ["evidenzia", "marker", Ui.t("Evidenzia"), "E"], ["testo", "text", Ui.t("Testo"), "T"], ["nascondi", "blur", Ui.t("Nascondi"), "N"]]
    function say(t) { toast.text = t; toastT.restart(); }
    function save() { const p = sheet.save(); if (p === "") ask.show(Ui.t("Non riesco a salvare"), Ui.t("Il disco è pieno o la cartella è protetta."), Ui.t("Va bene"), null, () => {}); else say(Ui.t("Salvata come «%1»", p.split("/").pop())); return p !== ""; }
    function copy() { sheet.copy(); say(Ui.t("Copiata")); }
    function mark(pts, t) { return { k: tool, c: String(ink), w: unit, pts: pts, t: t || "" }; }
    function commitText() { if (!tx.visible) return; const t = tx.text; tx.visible = false; tx.text = ""; if (t.trim() !== "") sheet.add({ k: "testo", c: String(ink), w: unit, pts: [tx.at], t: t }); }
    Component.onCompleted: { bad = !sheet.open(Sys.arg); if (!bad) Sys.here(Sys.arg); if (sheet.resumed) say(Ui.t("Ho ripreso i ritocchi lasciati a metà")); }
    onToolChanged: {
        commitText();
        const m = tool === "evidenzia";
        if (m && !marking) { other = ink; ink = "#FFC928"; } else if (!m && marking) ink = other;
        marking = m;
    }
    onClosing: commitText()          // niente domande: i ritocchi restano nella bozza e si ritrovano riaprendo la foto
    Shortcut { sequence: "Ctrl+Z"; onActivated: sheet.undo() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; onActivated: sheet.redo() }
    Shortcut { sequence: "Ctrl+S"; onActivated: win.save() }
    Shortcut { sequence: "Ctrl+C"; enabled: !tx.visible; onActivated: win.copy() }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Repeater { model: win.tools; Item { id: sk; required property var modelData; Shortcut { sequence: sk.modelData[3]; enabled: !tx.visible && !ask.visible; onActivated: win.tool = sk.modelData[0] } } }

    // ── la foto ──
    Item {
        id: room
        onWidthChanged: sheet.fit()
        onHeightChanged: sheet.fit()
        anchors.fill: parent; anchors.topMargin: 64; anchors.bottomMargin: 88; anchors.leftMargin: 28; anchors.rightMargin: 28
        Foglio {
            id: sheet
            property real k: 1
            // tutto insieme e non con dei legami: larghezza e altezza cambiano con lo stesso avviso
            function fit() { k = imgWidth > 0 ? Math.min(room.width / imgWidth, room.height / imgHeight, 2) : 1; width = imgWidth * k; height = imgHeight * k; }
            onChanged: fit()
            anchors.centerIn: parent
            function at(m) { return [Math.max(0, Math.min(width, m.x)) / k + offX, Math.max(0, Math.min(height, m.y)) / k + offY]; }
            MouseArea {
                id: ma
                property var pts: []
                anchors.fill: parent; anchors.margins: -14
                cursorShape: win.tool === "testo" ? Qt.IBeamCursor : Qt.CrossCursor
                function p(m) { return sheet.at(mapToItem(sheet, m.x, m.y)); }
                onPressed: m => {
                    if (win.tool === "testo") { if (tx.visible) { win.commitText(); return; } tx.at = p(m); tx.visible = true; tx.forceActiveFocus(); return; }
                    pts = [p(m)];
                }
                onPositionChanged: m => {
                    if (pts.length === 0) return;
                    if (["penna", "evidenzia"].includes(win.tool)) {
                        const q = p(m), l = pts[pts.length - 1];
                        // l'evidenziatore con Maiusc va dritto
                        if (m.modifiers & Qt.ShiftModifier) pts = [pts[0], [q[0], pts[0][1]]]; else if (Math.hypot(q[0] - l[0], q[1] - l[1]) * sheet.k > 2) pts = pts.concat([q]);
                    } else pts = [pts[0], p(m)];
                    sheet.preview(win.mark(pts));
                }
                onReleased: { if (pts.length > 1) { sheet.add(win.mark(pts)); if (win.tool === "ritaglia") win.tool = "freccia"; } pts = []; }
            }
            // ritaglio: scuro tutto intorno
            Item {
                id: cut
                visible: win.tool === "ritaglia" && ma.pts.length > 1; anchors.fill: parent
                readonly property var a: visible ? ma.pts[0] : [0, 0]
                readonly property var b: visible ? ma.pts[1] : [0, 0]
                readonly property real x0: (Math.min(a[0], b[0]) - sheet.offX) * sheet.k
                readonly property real y0: (Math.min(a[1], b[1]) - sheet.offY) * sheet.k
                readonly property real x1: (Math.max(a[0], b[0]) - sheet.offX) * sheet.k
                readonly property real y1: (Math.max(a[1], b[1]) - sheet.offY) * sheet.k
                component Dim: Rectangle { color: Qt.rgba(0.01, 0.04, 0.14, 0.55) }
                Dim { width: parent.width; height: cut.y0 } Dim { y: cut.y1; width: parent.width; height: parent.height - cut.y1 }
                Dim { y: cut.y0; width: cut.x0; height: cut.y1 - cut.y0 } Dim { x: cut.x1; y: cut.y0; width: parent.width - cut.x1; height: cut.y1 - cut.y0 }
                Rectangle { x: cut.x0; y: cut.y0; width: cut.x1 - cut.x0; height: cut.y1 - cut.y0; color: "transparent"; border.width: 2; border.color: "white" }
                Text { x: cut.x0 + 8; y: cut.y0 + 6; text: Math.round(Math.abs(cut.b[0] - cut.a[0])) + " × " + Math.round(Math.abs(cut.b[1] - cut.a[1])); color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            }
            TextEdit {
                id: tx
                property var at: [0, 0]
                visible: false; x: (at[0] - sheet.offX) * sheet.k; y: (at[1] - sheet.offY) * sheet.k
                color: win.ink; font.family: "Manrope"; font.weight: Font.Bold; font.pixelSize: Math.max(8, Math.round(win.unit * 6 * sheet.k)); selectByMouse: true
                Keys.onEscapePressed: { text = ""; visible = false; }
                Keys.onPressed: e => { if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { win.commitText(); e.accepted = true; } }
                Rectangle { anchors.fill: parent; anchors.margins: -6; z: -1; radius: 8; color: "transparent"; border.width: 1.5; border.color: Ui.accent }
            }
        }
        Text { visible: win.bad; anchors.centerIn: parent; text: Ui.t("Questa foto non si apre."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15 }
    }

    // ── sopra: annulla, copia, salva ──
    Row { x: 20; y: 14; spacing: 4
        IconBtn { icon: "undo"; tip: Ui.t("Annulla"); enabled: sheet.canUndo; onClicked: sheet.undo() }
        IconBtn { icon: "undo"; tip: Ui.t("Ripeti"); enabled: sheet.canRedo; transform: Scale { xScale: -1; origin.x: 18 } onClicked: sheet.redo() } }
    Text { anchors.horizontalCenter: parent.horizontalCenter; y: 22; text: Math.round(sheet.imgWidth) + " × " + Math.round(sheet.imgHeight); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13; visible: !win.bad }
    Row { anchors.right: parent.right; anchors.rightMargin: 20; y: 14; spacing: 8
        Btn { text: Ui.t("Copia"); icon: "copy"; onClicked: { win.commitText(); win.copy(); } }
        Btn { text: Ui.t("Salva"); icon: "save"; main: true; enabled: !win.bad; onClicked: { win.commitText(); win.save(); } } }

    // ── sotto: strumenti, spessore, colori ──
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 18
        width: bar.implicitWidth + 24; height: 54; radius: 27; color: Ui.card; border.width: 1; border.color: Ui.line
        Row {
            id: bar
            anchors.centerIn: parent; spacing: 4
            Repeater { model: win.tools
                IconBtn { id: tb; required property var modelData; icon: modelData[1]; on: win.tool === modelData[0]; onClicked: win.tool = modelData[0]
                    // il nome sta sopra: sotto non c'è posto
                    HoverHandler { id: hh }
                    Rectangle { visible: hh.hovered; anchors.horizontalCenter: parent.horizontalCenter; y: -46; width: tl.implicitWidth + 20; height: 27; radius: 10; color: "#1C2430"; Text { id: tl; anchors.centerIn: parent; text: tb.modelData[2] + "  " + tb.modelData[3]; color: "white"; font.family: Ui.font; font.pixelSize: 12 } } } }
            Rectangle { width: 1; height: 24; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
            Repeater { model: [0.6, 1, 1.8]
                Rectangle { id: th; required property real modelData; width: 30; height: 36; radius: 11; color: win.thick === modelData ? Ui.alpha(Ui.accent, 0.18) : "transparent"
                    Rectangle { anchors.centerIn: parent; width: 5 + th.modelData * 6; height: width; radius: width / 2; color: win.thick === th.modelData ? Ui.accent : Ui.muted }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.thick = th.modelData } } }
            Rectangle { width: 1; height: 24; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
            Repeater { model: ["#FF7A1A", "#1F7CF0", "#EC4C4C", "#19B36B", "#FFC928", "#101828", "#FFFFFF"]
                Item { id: cb; required property string modelData; width: 30; height: 36
                    Rectangle { anchors.centerIn: parent; width: 28; height: 28; radius: 14; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: Qt.colorEqual(win.ink, cb.modelData) }
                    Rectangle { anchors.centerIn: parent; width: 20; height: 20; radius: 10; color: cb.modelData; border.width: 1; border.color: Ui.line }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.ink = cb.modelData } } }
        }
    }
    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 62; width: toast.implicitWidth + 34; height: 36; radius: 18; color: "#1C2430"; opacity: toastT.running ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Text { id: toast; anchors.centerIn: parent; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } Timer { id: toastT; interval: 2600 } }
    Ask { id: ask }
}
