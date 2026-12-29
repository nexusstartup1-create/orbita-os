import QtQuick
import Quickshell
import Quickshell.Wayland

// Barra di cattura (Super+Maiusc+C, o "Cattura" nel launcher): foto di una zona, di una finestra, dello schermo, oppure un video.
// Si chiude prima di scattare, così non si vede nella foto.
PanelWindow {
    id: win
    required property var shell
    visible: shell.captureOpen
    anchors.bottom: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight + 14
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: bar.width; implicitHeight: bar.height
    color: "transparent"
    WlrLayershell.namespace: "orbita-cattura"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    property bool sound: true
    property var rects: ({})
    function shoot(args) { shell.closeAll(); Quickshell.execDetached(["sh", "-c", "sleep 0.45; exec orbita-screenshot \"$@\"", "sh"].concat(args)); }
    readonly property var kinds: [
        { id: "zona", name: Tr.t("Zona"), key: "1", glyph: "M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4", args: ["zona"] },
        { id: "finestra", name: Tr.t("Finestra"), key: "2", glyph: "M3 5h18v14H3zM3 9h18", args: ["finestra"] },
        { id: "schermo", name: Tr.t("Schermo"), key: "3", glyph: "M3 4h18v12H3zM9 20h6M12 16v4", args: ["full"] },
        null,
        { id: "videozona", name: Tr.t("Video zona"), key: "4", glyph: "M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z", args: ["video", "zona"] },
        { id: "video", name: Tr.t("Video"), key: "5", glyph: "M3 6h12v12H3zM15 10l6-3v10l-6-3", args: ["video"] }
    ]
    function pick(k) { shoot(k.args[0] === "video" && sound ? k.args.concat(["audio"]) : k.args); }
    Glass {
        id: bar
        width: row.implicitWidth + 28; height: 92; radius: Theme.rFinestra; amount: 0.9
        focus: true
        Keys.onEscapePressed: win.shell.closeAll()
        Keys.onPressed: e => { const k = win.kinds.find(x => x && x.key === e.text); if (k) win.pick(k); }
        Row {
            id: row
            anchors.centerIn: parent; spacing: 4
            Repeater {
                model: win.kinds
                Item {
                    id: kb
                    required property var modelData
                    width: modelData ? 82 : 17; height: 72
                    Rectangle { visible: !kb.modelData; anchors.centerIn: parent; width: 1; height: 44; color: Theme.line }
                    Rectangle { visible: !!kb.modelData; anchors.fill: parent; radius: Theme.rXl; color: km.containsMouse ? Theme.alpha(Theme.accent, 0.16) : "transparent" }
                    Glyph { visible: !!kb.modelData; anchors.horizontalCenter: parent.horizontalCenter; y: 12; size: 26; path: kb.modelData ? kb.modelData.glyph : ""; color: kb.modelData && kb.modelData.id.startsWith("video") ? Theme.danger : Theme.accent }
                    Text { visible: !!kb.modelData; anchors.horizontalCenter: parent.horizontalCenter; y: 46; text: kb.modelData ? kb.modelData.name : ""; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                    MouseArea { id: km; anchors.fill: parent; enabled: !!kb.modelData; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.pick(kb.modelData) }
                }
            }
            Item {
                width: 74; height: 72
                Rectangle { anchors.fill: parent; radius: Theme.rXl; color: sm.containsMouse ? Theme.alpha(Theme.accent, 0.16) : "transparent" }
                Glyph { anchors.horizontalCenter: parent.horizontalCenter; y: 12; size: 26; path: win.sound ? Icons.vol : Icons.volOff; color: win.sound ? Theme.accent : Theme.inkSubtle }
                Text { anchors.horizontalCenter: parent.horizontalCenter; y: 46; text: win.sound ? Tr.t("Con audio") : Tr.t("Muto"); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
                MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.sound = !win.sound }
            }
        }
    }
}
