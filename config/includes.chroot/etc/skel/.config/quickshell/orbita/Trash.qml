import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Cestino: si apre cliccando il cestino nel dock (in basso a destra).
// Elenca quello che è stato buttato, dal più recente; Tr.t("Ripristina") rimette ogni cosa nella cartella
// da cui era stata buttata. «Svuota il cestino» chiede conferma e poi elimina tutto per sempre.
// I dati vengono da orbita-cestino (standard freedesktop, lo stesso cestino di File).
PanelWindow {
    id: win
    required property var shell

    visible: shell.trashOpen
    anchors.bottom: true
    anchors.right: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    margins.right: Theme.screenMargin + 4
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 400
    implicitHeight: panel.height
    color: "transparent"
    WlrLayershell.namespace: "orbita-trash"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    property var items: []
    property bool confirming: false
    onVisibleChanged: { confirming = false; if (visible) reload(); }
    function reload() { lister.running = true; }

    Process {
        id: lister
        command: ["orbita-cestino", "lista"]
        stdout: StdioCollector {
            onStreamFinished: {
                try { win.items = JSON.parse(this.text); } catch (e) { win.items = []; }
                win.shell.trashCount = win.items.length;
            }
        }
    }
    Process {
        id: worker
        onExited: { win.reload(); win.shell.refreshTrash(); }
    }
    function restore(name) { worker.command = ["orbita-cestino", "ripristina", name]; worker.running = true; }
    // svuota: arriva il camion della spazzatura, che svuota il cestino quando lo rovescia nel cassone
    function empty() { confirming = false; win.shell.emptyTrash(); }

    // "da Documenti", "da Scrivania"…
    readonly property string home: Quickshell.env("HOME") || ""
    function from(dir) {
        if (dir === "" ) return "";
        if (dir === home) return Tr.t("dalla cartella Home");
        const n = dir.split("/").pop();
        return Tr.t("da %1", n);
    }
    // "oggi alle 18:30", "ieri alle 9:05", "12 dic"
    function when(iso) {
        if (!iso) return "";
        const d = new Date(iso);
        if (isNaN(d.getTime())) return "";
        const now = new Date();
        const day = 24 * 3600 * 1000;
        const start = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
        const hm = Qt.formatTime(d, "H:mm");
        if (d.getTime() >= start) return Tr.t("oggi alle %1", hm);
        if (d.getTime() >= start - day) return Tr.t("ieri alle %1", hm);
        return Tr.data(d, "d MMM");
    }
    function iconFor(it) {
        if (it.dir) return "folder";
        const ext = (it.mostra.split(".").length > 1 ? it.mostra.split(".").pop() : "").toLowerCase();
        if (["png", "jpg", "jpeg", "gif", "webp", "svg", "heic", "bmp"].indexOf(ext) >= 0) return "image-x-generic";
        if (ext === "pdf") return "application-pdf";
        if (["mp3", "flac", "ogg", "wav", "m4a", "opus"].indexOf(ext) >= 0) return "audio-x-generic";
        if (["mp4", "mkv", "webm", "mov", "avi"].indexOf(ext) >= 0) return "video-x-generic";
        if (["zip", "tar", "gz", "xz", "7z", "rar", "zst"].indexOf(ext) >= 0) return "package-x-generic";
        if (["odt", "doc", "docx", "rtf"].indexOf(ext) >= 0) return "x-office-document";
        if (["ods", "xls", "xlsx", "csv"].indexOf(ext) >= 0) return "x-office-spreadsheet";
        return "text-x-generic";
    }

    Glass {
        id: panel
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        width: parent.width
        height: col.implicitHeight + 32
        radius: Theme.rFinestra
        amount: 0.9
        focus: true
        Keys.onEscapePressed: win.shell.trashOpen = false

        Column {
            id: col
            x: 16; y: 16
            width: parent.width - 32
            spacing: 12

            // ── intestazione ──
            Item {
                width: parent.width
                height: 48
                Image {
                    id: head
                    width: 66; height: 66; anchors.verticalCenterOffset: -5
                    anchors.verticalCenter: parent.verticalCenter
                    source: win.items.length === 0 ? "img/cestino-vuoto.png" : win.items.length < 4 ? "img/cestino-poco.png" : "img/cestino-pieno.png"
                    sourceSize.width: 288; sourceSize.height: 288
                    smooth: true; mipmap: true
                }
                Column {
                    anchors.left: head.right; anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    Text { text: Tr.t("Cestino"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                    Text {
                        text: win.items.length === 0 ? Tr.t("Vuoto") : win.items.length === 1 ? Tr.t("1 elemento") : Tr.t("%1 elementi", win.items.length)
                        color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota
                    }
                }
                Btn {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    text: Tr.t("Apri in File")
                    onClicked: { win.shell.trashOpen = false; Quickshell.execDetached(["orbita-file", win.shell.trashPath + "/files"]); }
                }
            }

            // ── vuoto ──
            Column {
                visible: win.items.length === 0
                width: parent.width
                spacing: 6
                topPadding: 8
                bottomPadding: 12
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                    text: Tr.t("Il cestino è vuoto")
                    color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                    text: Tr.t("Trascina qui file e cartelle per buttarli. Potrai sempre recuperarli finché non svuoti il cestino.")
                    color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; lineHeight: 1.15
                }
            }

            // ── elenco ──
            Rectangle {
                visible: win.items.length > 0
                width: parent.width
                height: Math.min(list.contentHeight, 56 * 6)
                radius: Theme.rL
                color: Theme.alpha(Theme.scnt, 0.85)
                border.width: 1; border.color: Theme.alpha(Theme.space950, 0.9)
                clip: true
                ListView {
                    id: list
                    anchors.fill: parent
                    model: win.items
                    boundsBehavior: Flickable.StopAtBounds
                    interactive: contentHeight > height
                    delegate: Item {
                        id: row
                        required property var modelData
                        required property int index
                        width: list.width
                        height: 56
                        Rectangle {
                            anchors.fill: parent; anchors.margins: 4
                            radius: Theme.rM
                            color: rowMa.containsMouse ? Theme.surface700 : "transparent"
                        }
                        Image {
                            id: ic
                            x: 12
                            anchors.verticalCenter: parent.verticalCenter
                            width: 32; height: 32
                            sourceSize.width: 64; sourceSize.height: 64
                            source: Quickshell.iconPath(win.iconFor(row.modelData), "text-x-generic")
                            smooth: true
                        }
                        Column {
                            anchors.left: ic.right; anchors.leftMargin: 10
                            anchors.right: restoreBtn.left; anchors.rightMargin: 8
                            anchors.verticalCenter: parent.verticalCenter
                            Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideMiddle; text: row.modelData.mostra; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
                            Text { horizontalAlignment: Text.AlignLeft;
                                width: parent.width; elide: Text.ElideRight
                                text: [win.from(row.modelData.cartella), win.when(row.modelData.data)].filter(s => s !== "").join(" · ")
                                color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota
                            }
                        }
                        MouseArea { id: rowMa; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
                        Btn {
                            id: restoreBtn
                            anchors.right: parent.right; anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            text: Tr.t("Ripristina")
                            accent: true
                            onClicked: win.restore(row.modelData.nome)
                        }
                        Rectangle { visible: row.index < win.items.length - 1; x: 54; anchors.bottom: parent.bottom; width: parent.width - 54 - 12; height: 1; color: Theme.alpha(Theme.space950, 0.9) }
                    }
                }
            }

            // ── svuota, con conferma ──
            Item {
                visible: win.items.length > 0
                width: parent.width
                height: Theme.hGrande
                Btn {
                    visible: !win.confirming
                    anchors.fill: parent
                    text: Tr.t("Svuota il cestino")
                    danger: true
                    onClicked: win.confirming = true
                }
                Row {
                    visible: win.confirming
                    anchors.fill: parent
                    spacing: 8
                    Btn { width: (parent.width - 8) * 0.38; height: Theme.hGrande; text: Tr.t("Annulla"); onClicked: win.confirming = false }
                    Btn {
                        width: (parent.width - 8) * 0.62; height: Theme.hGrande
                        text: win.items.length === 1 ? Tr.t("Elimina per sempre 1 elemento") : Tr.t("Elimina per sempre %1 elementi", win.items.length)
                        danger: true
                        onClicked: win.empty()
                    }
                }
            }
            Text {
                visible: win.confirming
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: Tr.t("Non si potranno più recuperare.")
                color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota
            }
        }
    }

    component Btn: Rectangle {
        id: b
        property string text
        property bool danger: false
        property bool accent: false
        signal clicked()
        width: label.implicitWidth + 28
        height: 34
        radius: height / 2
        color: danger ? (bMa.containsMouse ? Qt.darker(Theme.danger, 1.08) : Theme.danger)
             : accent ? (bMa.containsMouse ? Theme.alpha(Theme.accent, 0.22) : Theme.alpha(Theme.accent, 0.12))
             : (bMa.containsMouse ? Theme.surface700 : Theme.space950)
        border.width: danger || accent ? 0 : 1
        border.color: Theme.line
        scale: bMa.pressed ? Theme.premuto : 1
        Behavior on scale { NumberAnimation { duration: Theme.rapido } }
        Text {
            id: label
            anchors.centerIn: parent
            text: b.text
            color: b.danger ? "white" : b.accent ? Theme.accent : Theme.ink
            font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold
        }
        MouseArea { id: bMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    }
}
