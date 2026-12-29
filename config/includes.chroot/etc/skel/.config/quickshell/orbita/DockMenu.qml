import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

// Menu del tasto destro su un'app (nel dock, nel launcher o tra quelle aperte): apri, chiudi, tieni nel dock.
// shell.dockMenu = { id, label, keys, cmd, open, x, y }   x, y = dove sta l'icona (il menu le compare sopra); id vuoto = solo "Scegli le app"
PanelWindow {
    id: win
    required property var shell
    readonly property var m: shell.dockMenu
    visible: m !== null
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "orbita-quick"        // stesso vetro sfocato dei pannelli
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    readonly property bool pinned: m !== null && shell.dockIds.includes(m.id)
    readonly property var voices: m === null ? [] : [
        ...(m.cmd && m.cmd.length ? [{ k: "apri", text: m.open ? Tr.t("Vai alla finestra") : Tr.t("Apri"), glyph: Icons.open }] : []),
        ...(m.open ? [{ k: "chiudi", text: Tr.t("Chiudi"), glyph: Icons.close }] : []),
        ...(m.id ? [{ k: "fissa", text: pinned ? Tr.t("Togli dal dock") : Tr.t("Tieni nel dock"), glyph: pinned ? Icons.trash : Icons.plus, line: true }] : []),
        { k: "scegli", text: Tr.t("Scegli le app del dock"), glyph: Icons.grid }
    ]
    function pick(k) {
        const o = m; shell.dockMenu = null;
        if (k === "apri") { shell.closeAll(); Quickshell.execDetached(["orbita-apri"].concat(o.keys, ["--"], o.cmd)); }
        else if (k === "chiudi") { for (const t of Hyprland.toplevels.values) { const c = shell.winClass(t); if (c && o.keys.some(x => c.includes(x))) Hyprland.dispatch("closewindow address:0x" + String(t.address).replace(/^0x/, "")); } }
        else if (k === "fissa") shell.pinApp(o.id, !shell.dockIds.includes(o.id));
        else { shell.closeAll(); shell.dockEdit = true; }
    }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; onPressed: win.shell.dockMenu = null }

    Glass {
        id: card
        width: 236; height: col.implicitHeight + 16; radius: Theme.rXl; amount: 0.98
        gradient: null; color: Theme.dark ? Theme.surface800 : Theme.space950; border.color: Theme.dark ? Theme.surface700 : "#B9CBE2"      // pieno e con il bordo: si apre anche sopra il pannello bianco della ricerca
        x: win.m ? Math.max(10, Math.min(win.width - width - 10, win.m.x - 30)) : 0
        y: win.m ? Math.max(10, win.m.y - height - 12) : 0
        focus: true
        Keys.onEscapePressed: win.shell.dockMenu = null
        transformOrigin: Item.BottomLeft
        scale: win.visible ? 1 : 0.9
        Behavior on scale { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent }
        Column {
            id: col
            x: 8; y: 8; width: parent.width - 16
            Text { horizontalAlignment: Text.AlignLeft; visible: win.m !== null && !!win.m.label; width: parent.width - 24; x: 12; height: 28; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; text: win.m ? win.m.label || "" : ""; textFormat: Text.PlainText; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
            Repeater {
                id: rows
                model: win.voices
                Rectangle {
                    id: voice
                    required property var modelData
                    required property int index
                    width: col.width; height: 38; radius: Theme.rM
                    color: vm.containsMouse ? Theme.accent : "transparent"
                    Glyph { x: 12; anchors.verticalCenter: parent.verticalCenter; path: voice.modelData.glyph; size: 17; stroke: 2.1; color: vm.containsMouse ? "white" : Theme.inkMuted }
                    Text { x: 40; anchors.verticalCenter: parent.verticalCenter; text: voice.modelData.text; color: vm.containsMouse ? "white" : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Medium }
                    MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.pick(voice.modelData.k) }
                }
            }
        }
    }
    // dove stanno le voci, per le prove
    readonly property var spots: { if (m === null) return ({}); const o = {}; voices.forEach((v, i) => o[v.k] = [Math.round(card.x + 118), Math.round(card.y + 8 + (m.label ? 28 : 0) + 38 * i + 19)]); return o; }
}
