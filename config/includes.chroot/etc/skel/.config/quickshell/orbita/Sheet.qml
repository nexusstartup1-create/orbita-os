import QtQuick
import Quickshell
import Quickshell.Wayland

// Pannello in basso a destra, sopra il dock (Aggiornamenti, Backup): icona, titolo, contenuto.
PanelWindow {
    id: win
    required property var shell
    property string which                     // nome del pannello in shell.sheet
    property string title
    property string sub
    property string icon                      // icona del tema
    default property alias content: body.data
    readonly property real inner: panel.width - 40

    visible: shell.sheet === which
    anchors.bottom: true
    anchors.right: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    margins.right: Theme.screenMargin + 12
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 420
    implicitHeight: panel.height
    color: "transparent"
    WlrLayershell.namespace: "orbita-quick"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    Glass {
        id: panel
        anchors.bottom: parent.bottom
        width: parent.width
        height: col.implicitHeight + 40
        radius: Theme.rFinestra
        amount: 0.95
        focus: true
        Keys.onEscapePressed: win.shell.closeAll()
        Column {
            id: col
            x: 20; y: 20
            width: win.inner
            spacing: 16
            Row {
                spacing: 14
                Image { width: 48; height: 48; sourceSize.width: 144; sourceSize.height: 144; source: Quickshell.iconPath(win.icon, "application-x-executable"); smooth: true; mipmap: true }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 1
                    Text { text: win.title; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTitolo; font.weight: Font.Bold }
                    Text { horizontalAlignment: Text.AlignLeft; width: win.inner - 62; wrapMode: Text.Wrap; text: win.sub; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
                }
            }
            Column { id: body; width: parent.width; spacing: 12 }
        }
    }
}
