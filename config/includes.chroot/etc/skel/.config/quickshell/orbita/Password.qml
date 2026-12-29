import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Services.Polkit

// Richiesta della password quando un'app vuole fare qualcosa da amministratore (aggiornamenti, dischi, installazioni).
// La password va solo a polkit e il campo si svuota subito. Se la shell non parte c'è di riserva hyprpolkitagent.
Scope {
    id: root
    required property var shell
    property bool ready: false
    readonly property var flow: agent.item ? agent.item.flow : null
    readonly property bool open: agent.item !== null && agent.item.isActive && flow !== null
    onOpenChanged: if (open) shell.closeAll()

    // può essercene uno solo per volta: prima si ferma quello di riserva
    Process { running: true; command: ["sh", "-c", "systemctl --user stop hyprpolkitagent 2>/dev/null; true"]; onExited: root.ready = true }
    Loader { id: agent; active: root.ready; sourceComponent: PolkitAgent { path: "/org/orbita/PolicyKit1/AuthenticationAgent" } }

    LazyLoader {
        active: root.open
        PanelWindow {
            id: win
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            color: Qt.rgba(0.01, 0.03, 0.09, Theme.dark ? 0.55 : 0.32)
            WlrLayershell.namespace: "orbita-password"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            property bool waiting: false
            property bool wrong: false
            function send() {
                if (waiting || pw.text === "" || !root.flow || !root.flow.isResponseRequired) return;
                waiting = true; wrong = false;
                const t = pw.text; pw.text = "";
                root.flow.submit(t);
            }
            function cancel() { pw.text = ""; if (root.flow) root.flow.cancelAuthenticationRequest(); }
            Connections {
                target: root.flow
                function onAuthenticationFailed() { win.waiting = false; win.wrong = true; shake.restart(); pw.forceActiveFocus(); }
            }

            Glass {
                id: box
                anchors.centerIn: parent
                width: 400
                height: col.implicitHeight + 48
                radius: Theme.rFinestra
                amount: 0.97
                scale: 0.96
                opacity: 0
                Component.onCompleted: { scale = 1; opacity = 1; pw.forceActiveFocus(); }
                Behavior on scale { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                Column {
                    id: col
                    x: 24; y: 24
                    width: parent.width - 48
                    spacing: 16
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 56; height: 56; radius: height / 2; color: Theme.accent
                        Text { anchors.centerIn: parent; text: (Quickshell.env("USER") || "?").substring(0, 1).toUpperCase(); color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
                    }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Tr.t("Serve la tua password"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTitolo; font.weight: Font.Bold }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 5; elide: Text.ElideRight; textFormat: Text.PlainText; text: root.flow ? root.flow.message : ""; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
                    Rectangle {
                        id: field
                        width: parent.width; height: 46; radius: height / 2
                        color: Theme.space950
                        border.width: pw.activeFocus ? 2 : 1
                        border.color: win.wrong ? Theme.danger : pw.activeFocus ? Theme.accent : Theme.line
                        SequentialAnimation {
                            id: shake
                            NumberAnimation { target: field; property: "x"; to: -10; duration: Theme.rapido }
                            NumberAnimation { target: field; property: "x"; to: 10; duration: Theme.rapido }
                            NumberAnimation { target: field; property: "x"; to: 0; duration: Theme.rapido }
                        }
                        TextInput {
                            id: pw
                            anchors.fill: parent
                            anchors.leftMargin: 20; anchors.rightMargin: 20
                            verticalAlignment: TextInput.AlignVCenter
                            clip: true
                            echoMode: root.flow && root.flow.responseVisible ? TextInput.Normal : TextInput.Password
                            enabled: !win.waiting
                            color: Theme.ink; selectionColor: Theme.accent
                            font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
                            onTextChanged: if (text !== "") win.wrong = false
                            onAccepted: win.send()
                            Keys.onEscapePressed: win.cancel()
                        }
                        Text { visible: pw.text === ""; x: 20; anchors.verticalCenter: parent.verticalCenter; text: win.waiting ? Tr.t("Controllo…") : win.wrong ? Tr.t("Password sbagliata, riprova") : Tr.t("Password"); color: win.wrong ? Theme.danger : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
                    }
                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 10
                        Btn { text: Tr.t("Annulla"); width: 130; height: Theme.hGrande; onClicked: win.cancel() }
                        Btn { text: Tr.t("Continua"); main: true; width: 130; height: Theme.hGrande; enabled: pw.text !== "" && !win.waiting; onClicked: win.send() }
                    }
                }
            }
        }
    }
}
