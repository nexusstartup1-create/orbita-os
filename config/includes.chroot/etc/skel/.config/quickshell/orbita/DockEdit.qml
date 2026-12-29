import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Wayland

// Scegliere le app del dock: un clic la mette, un altro la toglie. L'ordine si cambia trascinando le icone nel dock,
// che resta usabile mentre il pannello è aperto (niente velo).
PanelWindow {
    id: win
    required property var shell
    visible: shell.dockEdit
    anchors.bottom: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight + 6
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 684; implicitHeight: 520
    color: "transparent"
    WlrLayershell.namespace: "orbita-launcher"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    onVisibleChanged: if (visible) { find.text = ""; find.forceActiveFocus(); }

    // prima quelle di Orbita, poi tutte le altre in ordine alfabetico
    readonly property var all: {
        const own = shell.dockDefault.concat(shell.dockIds).filter((x, i, l) => l.indexOf(x) === i).map(shell.dockEntry).filter(x => x), seen = own.map(x => x.id);
        const rest = shell.launcherApps.map(a => shell.dockEntry(shell.dockKey(a.id))).filter(x => x && !seen.includes(x.id)).filter((x, i, l) => l.findIndex(y => y.id === x.id) === i);
        return own.concat(rest).sort((a, b) => a.label.localeCompare(b.label));
    }
    readonly property var list: { const q = find.text.trim().toLowerCase(); return q === "" ? all : all.filter(a => a.label.toLowerCase().includes(q)); }

    Glass {
        id: panel
        anchors.fill: parent; radius: Theme.rFinestra; amount: 1
        Keys.onEscapePressed: win.shell.dockEdit = false
        Text { x: 28; y: 24; text: Tr.t("App del dock"); color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
        Text { x: 28; y: 58; text: Tr.t("Un clic la mette o la toglie. Per spostarle trascinale nel dock."); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
        Row {
            anchors.right: parent.right; anchors.rightMargin: 24; y: 26; spacing: 8
            Btn { text: Tr.t("Come all'inizio"); enabled: JSON.stringify(win.shell.dockIds) !== JSON.stringify(win.shell.dockDefault); onClicked: win.shell.setDock(win.shell.dockDefault) }
            Btn { text: Tr.t("Fatto"); main: true; onClicked: win.shell.dockEdit = false }
        }
        Rectangle {
            x: 24; y: 90; width: parent.width - 48; height: 44; radius: height / 2; color: Theme.alpha(Theme.space950, 0.75); border.width: 1; border.color: Theme.alpha(Theme.line, 0.9)
            Glyph { x: 15; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 18; stroke: 2.2; color: Theme.inkSubtle }
            TextField { id: find; x: 42; width: parent.width - 60; anchors.verticalCenter: parent.verticalCenter; placeholderText: Tr.t("Cerca un'app"); placeholderTextColor: Theme.inkSubtle; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; background: null
                Keys.onEscapePressed: win.shell.dockEdit = false
                Keys.onReturnPressed: if (win.list.length) win.shell.pinApp(win.list[0].id, !win.shell.dockIds.includes(win.list[0].id)) }
        }
        GridView {
            id: grid
            x: 18; y: 148; width: parent.width - 36; height: parent.height - y - 16; clip: true; boundsBehavior: Flickable.StopAtBounds
            cellWidth: width / 6; cellHeight: 118
            model: ScriptModel { values: win.list; objectProp: "id" }
            delegate: Item {
                id: cell
                required property var modelData
                readonly property bool on: win.shell.dockIds.includes(modelData.id)
                width: grid.cellWidth; height: grid.cellHeight
                Rectangle { anchors.fill: parent; anchors.margins: 4; radius: Theme.rXl; color: cell.on ? Theme.alpha(Theme.accent, 0.13) : "transparent"; Behavior on color { ColorAnimation { duration: Theme.breve } } }
                AppIcon { id: ic; anchors.horizontalCenter: parent.horizontalCenter; y: 14; size: 56; iconName: cell.modelData.icon; onClicked: win.shell.pinApp(cell.modelData.id, !cell.on) }
                Rectangle {        // spunta
                    x: ic.x + 42; y: 6; width: 22; height: 22; radius: height / 2; color: Theme.accent; border.width: 2; border.color: "white"; scale: cell.on ? 1 : 0
                    Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.01 } }
                    Glyph { anchors.centerIn: parent; path: "M6 12.5l4 4 8-9"; size: 13; stroke: 3.2; color: "white" }
                }
                Text { y: 76; width: parent.width - 12; x: 6; height: 32; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: 0.95; text: cell.modelData.label; textFormat: Text.PlainText; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.Medium }
            }
            Text { anchors.centerIn: parent; visible: grid.count === 0; text: Tr.t("Nessuna app con questo nome"); color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
        }
    }
}
