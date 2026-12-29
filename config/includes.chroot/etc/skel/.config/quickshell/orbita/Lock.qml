import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Services.Pam
import Quickshell.Services.Mpris
import Quickshell.Services.UPower
import "Blocco.js" as Blocco

// Schermata di accesso e di blocco: notte sul pianetino 3D di Orbita, che gira col camion sopra (Mondo.qml).
// In alto data e ora con la luna al posto dei due punti, poi l'oblò con l'iniziale e la password;
// in basso stato, musica, Riposo · Riavvia · Spegni. Quando si entra il pianeta scende e si apre la scrivania.
// Orario, sfondo e cosa mostrare si scelgono in Impostazioni → Schermata di blocco (~/.config/orbita/blocco, regole in Blocco.js):
// quello che non torna vale come di fabbrica, e l'accesso con la password c'è sempre.
Scope {
    id: root
    // colori della schermata di blocco: chiari, sopra lo sfondo di notte
    readonly property color lInk: "#F4F7FC"
    readonly property color lMuted: Qt.rgba(0.92, 0.95, 1, 0.68)
    readonly property color lSubtle: Qt.rgba(0.92, 0.95, 1, 0.45)
    readonly property color lAccent: "#6FA8FF"
    property var shell: null
    property alias locked: sessionLock.locked

    // ── le scelte ──
    property var scelte: Blocco.pulisci(null)
    function prendi(t) { const n = Blocco.leggi(t); if (JSON.stringify(n) !== JSON.stringify(scelte)) scelte = n; }
    FileView {
        id: scelteFile
        path: Quickshell.env("HOME") + "/.config/orbita/blocco"
        printErrors: false; watchChanges: true; blockLoading: true
        onFileChanged: reload()
        onLoaded: root.prendi(text())
        onLoadFailed: root.prendi("")
    }
    onLockedChanged: if (locked) scelteFile.reload()        // se prima il file non c'era, nessuno ha avvisato che è nato
    readonly property bool diOrbita: scelte.sfondo === "scrivania" && !Theme.wall.startsWith("mia:")      // gli sfondi di Orbita qui si vedono sempre nella versione di notte
    // la foto al posto del pianetino: "" = pianetino. Una tua sta sempre in ~/.config/orbita, copiata da Impostazioni
    readonly property string foto: scelte.sfondo === "scrivania" ? (diOrbita ? "file:///usr/share/backgrounds/orbita/" + Theme.wall + "-notte.jpg" : Theme.wallImage) : scelte.sfondo.startsWith("mia:") ? "file://" + (Quickshell.env("HOME") + "/.config/orbita/" + scelte.sfondo.slice(4)).split("/").map(encodeURIComponent).join("/") : ""

    readonly property var player: {
        const ps = Mpris.players.values;
        for (let i = 0; i < ps.length; i++) if (ps[i].isPlaying) return ps[i];
        return ps.length > 0 ? ps[0] : null;
    }

    WlSessionLock {
        id: sessionLock

        WlSessionLockSurface {
            id: surface
            color: "#050A18"

            SystemClock { id: clock; precision: SystemClock.Minutes }
            readonly property string user: (root.shell && root.shell.displayName !== "") ? root.shell.displayName : (Quickshell.env("USER") || "utente")
            readonly property var bat: UPower.displayDevice

            PamContext {
                id: pam
                onPamMessage: { if (this.responseRequired) this.respond(pw.text); }
                onCompleted: result => {
                    if (result === PamResult.Success) { pw.text = ""; err.visible = false; apertura.start(); }
                    else { pw.text = ""; err.visible = true; shake.start(); }
                }
            }

            // ── il cielo ──   (mai leggere surface.visible: Quickshell 0.3 cade)
            readonly property real u: Math.max(0.68, Math.min(1.25, height / 1080))      // tutto si misura su questo
            property bool vivo: true                                                      // senza nessuno davanti, dopo un po' il mondo si ferma
            property bool pronta: false        // finché la finestra prende le misure niente animazioni: ora e pianeta sono già al loro posto
            Timer { interval: 300; running: surface.height > 100 && !surface.pronta; onTriggered: surface.pronta = true }
            property bool apre: false
            function sveglia() { vivo = true; riposo.restart(); }
            function entra() { if (!pam.active && !apre) { err.visible = false; pam.start(); } }
            Timer { id: riposo; interval: 90000; running: true; onTriggered: surface.vivo = false }
            Rectangle {
                anchors.fill: parent
                gradient: Gradient { GradientStop { position: 0; color: "#050A1C" } GradientStop { position: 0.45; color: "#0B1A45" } GradientStop { position: 0.8; color: "#1B4099" } }
            }
            // il pianetino; con una foto non si carica nemmeno, ma se la foto manca o è rotta torna lui
            Loader {
                anchors.fill: parent
                active: root.foto === "" || fotoSfondo.status === Image.Error
                sourceComponent: Component { Item {
                Stelle { anchors.fill: parent }
                // ogni tanto una stella cadente
                Rectangle {
                    id: cadente
                    width: 130; height: 2; radius: height / 2; rotation: 24; opacity: 0
                    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: "white" } }
                    SequentialAnimation {
                        running: surface.vivo && !Theme.fermo; loops: Animation.Infinite
                        PauseAnimation { duration: 9000 }
                        ScriptAction { script: { cadente.x = surface.width * (0.08 + Math.random() * 0.6); cadente.y = surface.height * (0.05 + Math.random() * 0.2); } }
                        ParallelAnimation {
                            SequentialAnimation { NumberAnimation { target: cadente; property: "opacity"; to: 0.9; duration: 160 } NumberAnimation { target: cadente; property: "opacity"; to: 0; duration: 540 } }
                            NumberAnimation { target: cadente; property: "x"; to: cadente.x + 330; duration: 700 }
                            NumberAnimation { target: cadente; property: "y"; to: cadente.y + 147; duration: 700 }
                        }
                    }
                }
                // ── il pianetino 3D ──
                Mondo {
                    id: mondo
                    anchors.fill: parent
                    notte: true
                    raggio: Math.max(860 * surface.u, surface.width * 0.45)
                    cima: surface.apre ? surface.height * 1.2 : testata.mis.cima
                    grandezza: 0.62 * surface.u
                    Behavior on cima { enabled: surface.pronta; NumberAnimation { duration: Theme.lungo; easing.type: Easing.InCubic } }
                    NumberAnimation on angolo { from: 346; to: 706; duration: 150000; loops: Animation.Infinite; running: true; paused: !surface.vivo || Theme.fermo }
                }
                } }
            }
            Image {
                id: fotoSfondo
                anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; smooth: true      // mai aspettarla: la password viene prima
                source: root.foto; sourceSize.width: Math.min(3840, Math.max(640, surface.width))
                opacity: status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.medio } }
                Rectangle { anchors.fill: parent; color: "#050A1C"; opacity: root.diOrbita ? 0.3 : 0.6 }      // un velo di notte: le scritte si leggono anche su una foto chiara
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; onPositionChanged: surface.sveglia(); onClicked: pw.forceActiveFocus() }

            // ── ora e accesso ──
            OraBlocco {
                id: testata
                width: parent.width; height: parent.height
                scelte: root.scelte; adesso: clock.date; giorno: Tr.data(clock.date, "dddd d MMMM"); fontUi: Theme.fontUi; gira: surface.vivo && !Theme.fermo
                y: surface.apre ? -60 : 0
                opacity: surface.apre ? 0 : 1
                Behavior on y { enabled: surface.pronta; NumberAnimation { duration: Theme.lungo; easing.type: Easing.InCubic } }
                Behavior on opacity { NumberAnimation { duration: Theme.medio } }
            }

            Column {
                id: login
                readonly property bool sopra: root.foto !== "" || testata.mis.spinto      // sotto c'è una foto o il pianeta: fondi più pieni
                anchors.horizontalCenter: parent.horizontalCenter
                y: testata.mis.accessoY + (surface.apre ? -40 : 0)      // sotto l'orario, comunque grande sia
                spacing: 13 * surface.u
                opacity: surface.apre ? 0 : 1; scale: surface.apre ? 1.06 : 1
                Behavior on opacity { NumberAnimation { duration: Theme.medio } }
                Behavior on scale { NumberAnimation { duration: Theme.medio; easing.type: Easing.InCubic } }
                Behavior on y { enabled: surface.pronta; NumberAnimation { duration: Theme.lungo; easing.type: Easing.InCubic } }
                Item {      // l'oblò del razzo, con l'iniziale; mentre controlla la password la luna gli gira intorno
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 118 * surface.u; height: width
                    Image { anchors.fill: parent; source: "img/mondo/oblo.png"; sourceSize: Qt.size(240, 240); smooth: true; mipmap: true }
                    Text { anchors.centerIn: parent; text: Array.from(surface.user)[0].toUpperCase(); color: "white"; font.family: Theme.fontDisplay; font.pixelSize: Math.round(44 * surface.u); font.weight: Font.Bold }
                    Item {
                        anchors.centerIn: parent; width: parent.width + 34 * surface.u; height: width
                        opacity: pam.active ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                        NumberAnimation on rotation { from: 0; to: 360; duration: 1100; loops: Animation.Infinite; running: pam.active }
                        Image { width: 20 * surface.u; height: width; anchors.horizontalCenter: parent.horizontalCenter; y: -width / 2; source: "img/mondo/lunetta.png"; sourceSize: Qt.size(60, 60) }
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: surface.user; color: root.lInk
                    font.family: Theme.fontDisplay; font.pixelSize: Math.round(25 * surface.u); font.weight: Font.Bold
                }
                Item {
                    width: 340; height: 58
                    Rectangle {
                        id: field
                        width: 340; height: 58; radius: height / 2
                        color: Qt.rgba(0.03, 0.07, 0.2, login.sopra ? 0.82 : pw.activeFocus ? 0.62 : 0.42)
                        border.width: 1.5; border.color: err.visible ? "#FF8A80" : pw.text !== "" ? "#7DB4FF" : Qt.rgba(1, 1, 1, 0.26)
                        Behavior on border.color { ColorAnimation { duration: Theme.breve } }
                        SequentialAnimation {
                            id: shake
                            NumberAnimation { target: field; property: "x"; to: -12; duration: Theme.rapido }
                            NumberAnimation { target: field; property: "x"; to: 12; duration: Theme.rapido }
                            NumberAnimation { target: field; property: "x"; to: -6; duration: Theme.rapido }
                            NumberAnimation { target: field; property: "x"; to: 0; duration: Theme.rapido }
                        }
                        Glyph { x: 21; anchors.verticalCenter: parent.verticalCenter; path: Icons.lock; size: 19; color: root.lMuted }
                        TextField {
                            id: pw
                            x: 46
                            width: parent.width - 46 - 58
                            anchors.verticalCenter: parent.verticalCenter
                            echoMode: TextInput.Password
                            placeholderText: Tr.t("Password")
                            Accessible.role: Accessible.EditableText; Accessible.name: Tr.t("Password"); Accessible.passwordEdit: true
                            placeholderTextColor: root.lMuted
                            color: root.lInk
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.tCapo; font.weight: Font.DemiBold
                            background: null
                            focus: true
                            readOnly: pam.active
                            onTextEdited: { err.visible = false; surface.sveglia(); }
                            Keys.onReturnPressed: surface.entra()
                            Keys.onEnterPressed: surface.entra()
                            Keys.onEscapePressed: text = ""
                            Component.onCompleted: forceActiveFocus()
                        }
                        Rectangle {
                            width: 42; height: 42; radius: height / 2
                            anchors.right: parent.right; anchors.rightMargin: 8
                            anchors.verticalCenter: parent.verticalCenter
                            color: pw.text !== "" || goMa.containsMouse ? "#FF8A1E" : Qt.rgba(1, 1, 1, 0.16)
                            Behavior on color { ColorAnimation { duration: Theme.breve } }
                            scale: goMa.pressed ? 0.92 : 1; Behavior on scale { NumberAnimation { duration: Theme.rapido } }
                            Glyph { anchors.centerIn: parent; path: Icons.arrow; color: "white"; size: 19; stroke: 2.5 }
                            MouseArea { id: goMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: surface.entra() }
                        }
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Tr.t("Password errata, riprova"); opacity: err.visible ? 1 : 0
                    color: "#FFB0A8"
                    font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold
                    Rectangle { z: -1; visible: login.sopra; anchors.fill: parent; anchors.margins: -5; anchors.leftMargin: -14; anchors.rightMargin: -14; radius: height / 2; color: Qt.rgba(0.03, 0.07, 0.2, 0.74) }
                }
                Item { id: err; visible: false; width: 1; height: 1; onVisibleChanged: if (visible) pw.Accessible.announce(Tr.t("Password errata, riprova"), Accessible.Assertive) }
            }

            // ── in basso, sul pianeta: stato, musica, alimentazione ──
            Item {
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 28 }
                height: 48
                opacity: surface.apre ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.breve } }
                Lastra {
                    id: stato
                    readonly property bool hasBat: surface.bat !== null && surface.bat.isLaptopBattery
                    readonly property real carica: hasBat ? (surface.bat.percentage <= 1 ? surface.bat.percentage : surface.bat.percentage / 100) : 0
                    anchors.left: parent.left; width: rigaStato.implicitWidth + 36
                    Row {
                        id: rigaStato
                        anchors.centerIn: parent; spacing: 13
                        Voce { anchors.verticalCenter: parent.verticalCenter; text: Tr.sigla }
                        Glyph { visible: root.shell !== null && root.shell.cavo; anchors.verticalCenter: parent.verticalCenter; path: Icons.cable; size: 18; color: root.lInk }
                        Stato { visible: root.shell !== null && !root.shell.cavo; anchors.verticalCenter: parent.verticalCenter; tipo: "wifi"; livello: root.shell ? root.shell.wifiLivello : 0; spento: root.shell !== null && !root.shell.wifiOn; size: 19; color: root.lInk }
                        Stato { visible: stato.hasBat && root.scelte.batteria; anchors.verticalCenter: parent.verticalCenter; tipo: "batteria"; livello: stato.carica; size: 19; color: root.lInk }
                        Voce { anchors.verticalCenter: parent.verticalCenter; visible: stato.hasBat && root.scelte.batteria; text: Math.round(stato.carica * 100) + "%" }
                    }
                }
                Lastra {
                    visible: root.player !== null && root.scelte.musica
                    anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom
                    width: 330; height: 66; radius: height / 2
                    RoundImage { x: 9; anchors.verticalCenter: parent.verticalCenter; width: 48; height: 48; radius: height / 2; source: root.player ? root.player.trackArtUrl : "" }
                    Column {
                        x: 70; width: parent.width - 70 - 62
                        anchors.verticalCenter: parent.verticalCenter
                        Voce { width: parent.width; elide: Text.ElideRight; horizontalAlignment: Text.AlignLeft; text: root.player ? (root.player.trackTitle || root.player.identity) : ""; font.pixelSize: 15 }
                        Voce { width: parent.width; elide: Text.ElideRight; horizontalAlignment: Text.AlignLeft; text: root.player && root.player.isPlaying ? (root.player.trackArtist || Tr.t("In riproduzione")) : Tr.t("In pausa"); color: root.lMuted; font.pixelSize: Theme.tNota }
                    }
                    Rectangle {
                        width: 42; height: 42; radius: height / 2; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.16)
                        Repeater { model: [root.player !== null && root.player.isPlaying ? Icons.pause : Icons.play]; Glyph { required property string modelData; anchors.centerIn: parent; path: modelData; velo: 1; size: 18; color: "white" } }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (root.player) root.player.togglePlaying() }
                }
                Row {
                    anchors.right: parent.right; spacing: 8
                    Repeater {
                        model: [[Tr.t("Riposo"), ["systemctl", "suspend"], Icons.moon], [Tr.t("Riavvia"), ["systemctl", "reboot"], Icons.restart], [Tr.t("Spegni"), ["systemctl", "poweroff"], Icons.power]]
                        Lastra {
                            id: pwrBtn
                            required property var modelData
                            width: pwrRow.implicitWidth + 32
                            color: pwrMa.containsMouse ? Qt.rgba(0.12, 0.2, 0.5, 0.8) : Qt.rgba(0.03, 0.07, 0.2, 0.74)
                            Row { id: pwrRow; anchors.centerIn: parent; spacing: 9
                                Glyph { anchors.verticalCenter: parent.verticalCenter; path: pwrBtn.modelData[2]; size: 17; color: root.lInk }
                                Voce { anchors.verticalCenter: parent.verticalCenter; text: pwrBtn.modelData[0] } }
                            MouseArea { id: pwrMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Quickshell.execDetached(pwrBtn.modelData[1]) }
                        }
                    }
                }
            }
            // giù il pianeta, e si apre la scrivania
            SequentialAnimation {
                id: apertura
                ScriptAction { script: surface.apre = true }
                PauseAnimation { duration: 420 }
                ScriptAction { script: { sessionLock.locked = false; surface.apre = false; } }
            }
        }
    }

    component Lastra: Rectangle {
        height: 48; radius: height / 2
        color: Qt.rgba(0.03, 0.07, 0.2, 0.74)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.16)
        Behavior on color { ColorAnimation { duration: Theme.breve } }
    }
    component Voce: Text { color: "#F4F7FC"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Bold; textFormat: Text.PlainText }
}
