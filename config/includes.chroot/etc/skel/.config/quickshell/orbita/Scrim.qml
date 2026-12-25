import QtQuick
import Quickshell
import Quickshell.Wayland

// Velo chiaro (cielo) dietro launcher, panoramica e impostazioni rapide: un clic fuori li chiude
PanelWindow {
    id: win
    required property var shell
    visible: shell.launcherOpen || shell.quickOpen || shell.trashOpen || shell.modesOpen || shell.clipOpen || shell.captureOpen || shell.driveOpen || shell.sheet !== ""
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: Theme.dark ? Qt.rgba(0.02, 0.04, 0.09, 0.5) : Qt.rgba(0.81, 0.90, 0.98, 0.45)
    WlrLayershell.namespace: "orbita-scrim"
    WlrLayershell.layer: WlrLayer.Top
    MouseArea { anchors.fill: parent; onClicked: win.shell.closeAll() }
}
