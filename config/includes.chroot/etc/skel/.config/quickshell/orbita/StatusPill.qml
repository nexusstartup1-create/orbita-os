import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.UPower
import Quickshell.Services.Pipewire

// Pillola in basso a destra: rete, volume, batteria, ora. Apre le impostazioni rapide.
PanelWindow {
    id: win
    required property var shell

    anchors.bottom: true
    anchors.right: true
    margins.bottom: 14
    margins.right: 20
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: row.implicitWidth + 36
    implicitHeight: 58
    color: "transparent"
    WlrLayershell.namespace: "orbita-status"

    SystemClock { id: clock; precision: SystemClock.Minutes }
    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }

    readonly property var bat: UPower.displayDevice
    readonly property bool hasBat: bat !== null && bat.isLaptopBattery
    readonly property bool muted: Pipewire.defaultAudioSink !== null && Pipewire.defaultAudioSink.audio !== null && Pipewire.defaultAudioSink.audio.muted

    Glass {
        anchors.fill: parent
        radius: win.shell.quickOpen ? 18 : 29
        tint: win.shell.quickOpen ? Theme.pc : Theme.sc2

        Row {
            id: row
            anchors.centerIn: parent
            spacing: 12
            Glyph { path: win.shell.wifiOn ? Icons.wifi : Icons.wifiOff; size: 17; stroke: 2.2; anchors.verticalCenter: parent.verticalCenter }
            Glyph { path: win.muted ? Icons.volOff : Icons.vol; size: 17; stroke: 2.2; anchors.verticalCenter: parent.verticalCenter }
            Text { visible: win.hasBat; text: win.hasBat ? Math.round(win.bat.percentage <= 1 ? win.bat.percentage * 100 : win.bat.percentage) + "%" : ""; color: Theme.onsurf; font.family: Theme.font; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            Rectangle {
                visible: win.shell.notifCount > 0
                width: 8; height: 8; radius: height / 2
                color: Theme.p
                anchors.verticalCenter: parent.verticalCenter
            }
            Text { text: Qt.formatDateTime(clock.date, "HH:mm"); color: Theme.onsurf; font.family: Theme.mono; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        }

        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.shell.toggle("quick") }
    }
}
