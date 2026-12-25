import QtQuick
import Quickshell
import Quickshell.Wayland

// Quando una modalità si accende da fuori dal pannello: un'onda parte dal dock e il suo mezzo si presenta al centro.
PanelWindow {
    id: win
    required property var shell
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "orbita-genie"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}
    visible: anim.running && !shell.modesOpen
    property var info: shell.modes[0]
    property real p: 0                                 // 0 → 1
    function play(m) { info = m; anim.restart(); }
    NumberAnimation { id: anim; target: win; property: "p"; from: 0; to: 1; duration: 1500 }
    readonly property real spread: 1 - Math.pow(1 - Math.min(1, p / 0.6), 3)
    readonly property real out: p < 0.62 ? 1 : 1 - (p - 0.62) / 0.38
    readonly property real pop: { const q = Math.min(1, Math.max(0, (p - 0.08) / 0.26)), c = 1.9; return 1 + (c + 1) * Math.pow(q - 1, 3) + c * Math.pow(q - 1, 2); }

    Rectangle {
        readonly property var from: win.shell.dockMap.modo || [win.width / 2, win.height]
        readonly property real r: win.spread * Math.hypot(win.width, win.height)
        x: from[0] - r; y: from[1] - r; width: r * 2; height: r * 2; radius: r
        color: Theme.alpha(Theme.accent, 0.34 * win.out)
        border.width: 3; border.color: Theme.alpha(Qt.lighter(Theme.accent, 1.4), 0.7 * (1 - win.spread))
    }
    Item {
        anchors.centerIn: parent
        width: 250; height: 250
        opacity: Math.min(1, win.p * 9) * win.out
        scale: 0.6 + 0.4 * win.pop
        Image { anchors.fill: parent; source: win.visible ? "img/modi/quadro-" + win.info.id + ".png" : ""; smooth: true }
        ModeScene { x: 37 - 90 * (1 - win.spread); y: 28; width: 176; height: 176; kind: win.info.id; running: win.visible }
        Text { anchors.horizontalCenter: parent.horizontalCenter; y: 207; text: win.info.name; color: "white"; font.family: Theme.fontUi; font.pixelSize: 21; font.weight: Font.Bold }
    }
}
