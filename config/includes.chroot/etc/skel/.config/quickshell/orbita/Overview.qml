import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland

// Panoramica (Super+Tab, tre dita verso l'alto): tutte le finestre aperte, dal vivo, a tutto schermo.
// In alto le scrivanie: un clic ci va, e trascinandoci sopra una finestra la si sposta lì.
PanelWindow {
    id: win
    required property var shell

    visible: shell.overviewOpen
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: Theme.dark ? Qt.rgba(0.02, 0.04, 0.09, 0.55) : Qt.rgba(0.81, 0.90, 0.98, 0.5)
    WlrLayershell.namespace: "orbita-overview"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    readonly property int current: Hyprland.focusedWorkspace !== null ? Hyprland.focusedWorkspace.id : 1
    readonly property var wins: {
        const tl = Hyprland.toplevels.values, out = [];
        for (let i = 0; i < tl.length; i++) if (tl[i].workspace && tl[i].workspace.id > 0) out.push(tl[i]);
        return out.sort((a, b) => a.workspace.id - b.workspace.id);
    }
    // scrivanie: quelle in uso più una vuota in fondo, almeno 4
    readonly property int spaces: { let m = 3; for (const w of wins) m = Math.max(m, w.workspace.id); return Math.min(9, Math.max(m + 1, current)); }
    property int sel: 0
    property int hotSpace: 0
    function count(id) { return wins.filter(w => w.workspace.id === id).length; }
    function appOf(t) { const o = t.lastIpcObject; return (t.wayland && t.wayland.appId) || (o && o.class) || ""; }
    function icon(t) { const a = appOf(t); try { const e = DesktopEntries.heuristicLookup(a); if (e && e.icon) return e.icon; } catch (err) {} return a; }
    function addr(t) { return "0x" + String(t.address).replace(/^0x/, ""); }
    function focusWin(t) { win.shell.overviewOpen = false; Hyprland.dispatch("focuswindow address:" + addr(t)); }
    function goTo(id) { win.shell.overviewOpen = false; Hyprland.dispatch("workspace " + id); }
    onVisibleChanged: if (visible) { Hyprland.refreshToplevels(); sel = Math.max(0, wins.findIndex(w => w === Hyprland.activeToplevel)); keys.forceActiveFocus(); }

    MouseArea { anchors.fill: parent; onClicked: win.shell.overviewOpen = false }

    Item {
        id: keys
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: win.shell.overviewOpen = false
        Keys.onPressed: e => {
            const n = win.wins.length, c = grid.cols;
            if (e.key === Qt.Key_Right || e.key === Qt.Key_Tab) win.sel = n ? (win.sel + 1) % n : 0;
            else if (e.key === Qt.Key_Left || e.key === Qt.Key_Backtab) win.sel = n ? (win.sel + n - 1) % n : 0;
            else if (e.key === Qt.Key_Down) win.sel = Math.min(Math.max(0, n - 1), win.sel + c);
            else if (e.key === Qt.Key_Up) win.sel = Math.max(0, win.sel - c);
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { if (n) win.focusWin(win.wins[win.sel]); else win.shell.overviewOpen = false; }
            else if (e.key >= Qt.Key_1 && e.key <= Qt.Key_9) win.goTo(e.key - Qt.Key_0);
            else return;
            e.accepted = true;
        }
    }

    // ── scrivanie ──
    Row {
        id: strip
        y: 28
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 14
        Repeater {
            model: win.spaces
            Rectangle {
                id: sp
                required property int index
                readonly property int ws: index + 1
                width: 148; height: 84; radius: Theme.rXl
                color: win.hotSpace === ws ? Theme.alpha(Theme.accent, 0.35) : ws === win.current ? Theme.alpha(Theme.accent, 0.22) : Theme.alpha(Theme.space950, spMa.containsMouse ? 0.85 : 0.6)
                border.width: ws === win.current || win.hotSpace === ws ? 2 : 1
                border.color: ws === win.current || win.hotSpace === ws ? Theme.accent : Theme.alpha(Theme.line, 0.8)
                Behavior on color { ColorAnimation { duration: Theme.breve } }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 14; spacing: 4
                    Repeater {
                        model: win.wins.filter(w => w.workspace.id === sp.ws).slice(0, 4)
                        Image { required property var modelData; width: 26; height: 26; sourceSize.width: 78; sourceSize.height: 78; source: Quickshell.iconPath(win.icon(modelData), "application-x-executable"); mipmap: true }
                    }
                }
                Text { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 12
                       text: win.count(sp.ws) === 0 && sp.ws === win.spaces ? Tr.t("Nuova scrivania") : Tr.t("Scrivania %1", sp.ws); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
                MouseArea { id: spMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.goTo(sp.ws) }
            }
        }
    }

    // ── finestre ──
    Item {
        id: grid
        anchors.fill: parent
        anchors.topMargin: strip.y + strip.height + 28
        anchors.bottomMargin: Theme.barHeight + 40
        anchors.leftMargin: 48; anchors.rightMargin: 48
        readonly property int n: win.wins.length
        // il numero di colonne che rende le finestre più grandi possibile
        readonly property int cols: {
            let best = 1, area = 0;
            for (let c = 1; c <= Math.max(1, n); c++) { const w = width / c, h = height / Math.ceil(n / c) - 44, k = Math.min(w, h * 1.5); if (k > area) { area = k; best = c; } }
            return best;
        }
        readonly property int rows: Math.max(1, Math.ceil(n / cols))
        readonly property real cw: width / cols
        readonly property real ch: height / rows

        Repeater {
            model: win.visible ? win.wins : []
            Item {
                id: cell
                required property var modelData
                required property int index
                readonly property int row: Math.floor(index / grid.cols)
                readonly property int inRow: row === grid.rows - 1 ? grid.n - row * grid.cols : grid.cols
                readonly property var sz: modelData.lastIpcObject && modelData.lastIpcObject.size ? modelData.lastIpcObject.size : [3, 2]
                readonly property real k: Math.min((grid.cw - 28) / sz[0], (grid.ch - 60) / sz[1], 0.9)
                width: grid.cw; height: grid.ch
                x: (index % grid.cols) * grid.cw + (grid.cols - inRow) * grid.cw / 2
                y: row * grid.ch
                z: ma.drag.active ? 10 : 0
                scale: 0.94; opacity: 0
                Component.onCompleted: { scale = 1; opacity = 1; }
                Behavior on scale { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: Theme.breve } }

                Item {
                    id: card
                    width: cell.sz[0] * cell.k; height: cell.sz[1] * cell.k
                    x: (cell.width - width) / 2; y: (cell.height - 44 - height) / 2
                    scale: ma.drag.active ? 0.45 : ma.containsMouse ? 1.015 : 1
                    opacity: ma.drag.active ? 0.85 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.breve } }
                    Rectangle {
                        anchors.fill: parent; anchors.margins: -5
                        radius: Theme.rXl; color: Theme.alpha(Theme.space950, 0.5)
                        border.width: win.sel === cell.index || ma.containsMouse ? 3 : 1
                        border.color: win.sel === cell.index || ma.containsMouse ? Theme.accent : Theme.alpha(Theme.line, 0.8)
                    }
                    ScreencopyView { id: live; anchors.fill: parent; live: win.visible; captureSource: cell.modelData.wayland || null; paintCursor: false }
                    Image { visible: !live.hasContent; anchors.centerIn: parent; width: 72; height: 72; sourceSize.width: 216; sourceSize.height: 216; source: Quickshell.iconPath(win.icon(cell.modelData), "application-x-executable") }
                    MouseArea {
                        id: ma
                        anchors.fill: parent
                        hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        drag.target: card; drag.threshold: 8
                        onClicked: win.focusWin(cell.modelData)
                        onPositionChanged: m => {
                            if (!drag.active) return;
                            const p = mapToItem(strip, m.x, m.y), c = p.y > -20 && p.y < strip.height + 30 ? Math.floor(p.x / 162) + 1 : 0;
                            win.hotSpace = c >= 1 && c <= win.spaces ? c : 0;
                        }
                        onReleased: {
                            if (win.hotSpace > 0) { Hyprland.dispatch("movetoworkspacesilent " + win.hotSpace + ",address:" + win.addr(cell.modelData)); Hyprland.refreshToplevels(); }
                            win.hotSpace = 0;
                            card.x = Qt.binding(() => (cell.width - card.width) / 2); card.y = Qt.binding(() => (cell.height - 44 - card.height) / 2);
                        }
                    }
                    Btn {
                        visible: ma.containsMouse && !ma.drag.active || clMa.hovered
                        anchors.horizontalCenter: parent.right; anchors.verticalCenter: parent.top
                        width: 30; height: 30; text: "×"
                        HoverHandler { id: clMa }
                        onClicked: { Hyprland.dispatch("closewindow address:" + win.addr(cell.modelData)); Hyprland.refreshToplevels(); }
                    }
                }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: (cell.height - 44 + card.height) / 2 + 14
                    spacing: 8
                    Image { width: 22; height: 22; sourceSize.width: 66; sourceSize.height: 66; source: Quickshell.iconPath(win.icon(cell.modelData), "application-x-executable"); mipmap: true }
                    Text { textFormat: Text.PlainText; horizontalAlignment: Text.AlignLeft; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, cell.width - 90); elide: Text.ElideRight; text: cell.modelData.title || win.appOf(cell.modelData); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
                }
            }
        }
        Text { visible: grid.n === 0; anchors.centerIn: parent; text: Tr.t("Nessuna finestra aperta"); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.DemiBold }
    }
}
