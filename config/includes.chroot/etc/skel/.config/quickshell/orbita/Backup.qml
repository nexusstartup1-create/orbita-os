import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io

// Backup: scegli un disco esterno, poi una copia al giorno parte da sola (orbita-backup, timer utente).
// "Ripristina un file" cerca nelle copie, anche fra le versioni vecchie, e non sovrascrive mai niente.
Sheet {
    id: bk
    which: "backup"
    title: Tr.t("Backup")
    icon: "orbita-backup"
    sub: !st.scelto ? Tr.t("Una copia dei tuoi file su un disco esterno")
       : st.ultima ? Tr.t("Ultima copia: %1", when(st.ultima)) : Tr.t("Nessuna copia ancora")

    property var st: ({ dischi: [], lavoro: {} })
    property var hits: null
    property string restored: ""
    property bool choosing: false
    readonly property bool busy: (st.lavoro || {}).fase === "copio"
    function refresh() { if (!reader.running) reader.running = true; }
    onVisibleChanged: if (visible) { hits = null; restored = ""; find.text = ""; choosing = false; refresh(); }
    function when(t) {
        const d = new Date(t * 1000), now = new Date(), hm = Qt.formatTime(d, "H:mm");
        const s = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
        return d.getTime() >= s ? Tr.t("oggi alle %1", hm) : d.getTime() >= s - 86400000 ? Tr.t("ieri alle %1", hm) : Tr.data(d, "d MMMM");
    }
    Process { id: reader; command: ["orbita-backup", "stato"]; stdout: StdioCollector { onStreamFinished: { try { bk.st = JSON.parse(this.text); } catch (e) {} } } }
    Process { id: act; onExited: bk.refresh() }
    Process { id: finder; stdout: StdioCollector { onStreamFinished: { try { bk.hits = JSON.parse(this.text); } catch (e) { bk.hits = []; } } } }
    Process { id: restorer; stdout: StdioCollector { onStreamFinished: { bk.restored = this.text.trim(); } } }
    Timer { interval: 1000; repeat: true; running: bk.visible; onTriggered: bk.refresh() }

    // ── scelta del disco ──
    Column {
        visible: !bk.st.scelto || bk.choosing
        width: parent.width
        spacing: 8
        Text { horizontalAlignment: Text.AlignLeft;
            width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.15
            text: (bk.st.dischi || []).length ? Tr.t("Su quale disco? I file che ci sono già sopra non vengono toccati.") : Tr.t("Collega un disco USB: comparirà qui.")
            color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
        }
        Repeater {
            model: bk.st.dischi || []
            Rectangle {
                id: disk
                required property var modelData
                width: parent.width; height: 56; radius: Theme.rL
                color: dMa.containsMouse ? Theme.surface700 : Theme.alpha(Theme.space950, 0.7)
                border.width: 1; border.color: Theme.line
                Glyph { x: 16; anchors.verticalCenter: parent.verticalCenter; path: Icons.disk; size: 20; color: Theme.accent }
                Text { horizontalAlignment: Text.AlignLeft; x: 50; width: parent.width - 130; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: disk.modelData.nome; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
                Text { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; text: disk.modelData.gb + " GB"; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
                MouseArea { id: dMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { bk.choosing = false; act.command = ["orbita-backup", "scegli", disk.modelData.uuid]; act.running = true; } }
            }
        }
    }
    // ── copia ──
    Column {
        visible: !!bk.st.scelto && !bk.choosing
        width: parent.width
        spacing: 12
        Text { horizontalAlignment: Text.AlignLeft;
            width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.15
            text: bk.busy ? Tr.t("Copio i tuoi file su «%1»… %2", bk.st.scelto, (bk.st.lavoro.perc || 0) + "%")
                : (bk.st.lavoro || {}).fase === "errore" ? Tr.t(bk.st.lavoro.testo || "")
                : bk.st.collegato ? Tr.t("Una copia al giorno, da sola, su «%1». I file cambiati o cancellati restano recuperabili per 90 giorni.", bk.st.scelto)
                : Tr.t("Il disco «%1» non è collegato. Quando lo ricolleghi la copia riparte da sola.", bk.st.scelto)
            color: (bk.st.lavoro || {}).fase === "errore" ? Theme.danger : Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
        }
        Rectangle {
            visible: bk.busy
            width: parent.width; height: 8; radius: height / 2; color: Theme.scnt
            Rectangle { height: 8; radius: height / 2; color: Theme.accent; width: Math.max(8, parent.width * ((bk.st.lavoro || {}).perc || 0) / 100) }
        }
        Row {
            spacing: 8
            Btn { text: Tr.t("Copia adesso"); main: true; enabled: !!bk.st.collegato && !bk.busy; onClicked: { Quickshell.execDetached(["orbita-backup", "adesso"]); } }
            Btn { text: Tr.t("Cambia disco"); enabled: !bk.busy; onClicked: bk.choosing = true }
        }
        // ── ripristino ──
        Rectangle {
            visible: !!bk.st.collegato && bk.st.ultima > 0
            width: parent.width; height: 42; radius: height / 2
            color: Theme.alpha(Theme.space950, 0.8); border.width: 1; border.color: find.activeFocus ? Theme.accent : Theme.line
            Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 17; color: Theme.inkSubtle }
            TextField {
                id: find
                x: 38; width: parent.width - 50; anchors.verticalCenter: parent.verticalCenter
                placeholderText: Tr.t("Ripristina un file: scrivi il nome"); placeholderTextColor: Theme.inkSubtle
                color: Theme.ink; background: null; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
                onTextChanged: { bk.restored = ""; later.restart(); }
                Keys.onEscapePressed: bk.shell.closeAll()
                Timer { id: later; interval: 350; onTriggered: { if (find.text.trim().length < 2) { bk.hits = null; return; } finder.running = false; finder.command = ["orbita-backup", "cerca", find.text]; finder.running = true; } }
            }
        }
        Text { horizontalAlignment: Text.AlignLeft; visible: bk.restored !== ""; width: parent.width; wrapMode: Text.WrapAnywhere; text: Tr.t("Rimesso in %1", bk.restored.replace(Quickshell.env("HOME"), "Home")); color: Theme.success; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
        Text { visible: bk.hits !== null && bk.hits.length === 0; text: Tr.t("Nessun file con questo nome nelle copie."); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
        ListView {
            visible: bk.hits !== null && bk.hits.length > 0
            width: parent.width; height: Math.min(contentHeight, 52 * 5); clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: bk.hits || []
            delegate: Item {
                id: hit
                required property var modelData
                width: ListView.view.width; height: 52
                Column {
                    x: 4; width: parent.width - 110; anchors.verticalCenter: parent.verticalCenter
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideMiddle; text: hit.modelData.nome; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
                    Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideMiddle; text: (hit.modelData.quando === "adesso" ? Tr.t("ultima copia") : Tr.t("prima del %1", hit.modelData.quando.substring(8, 10) + "/" + hit.modelData.quando.substring(5, 7))) + " · " + hit.modelData.dove; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
                }
                Btn { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; accent: true; text: Tr.t("Ripristina"); onClicked: { restorer.command = ["orbita-backup", "ripristina", hit.modelData.percorso]; restorer.running = true; } }
            }
        }
    }
    // ── una copia vecchia, o un altro computer ──
    Rectangle { width: parent.width; height: 1; color: Theme.line }
    Btn { text: Tr.t("Riporta i file da un altro computer"); accent: true; onClicked: bk.shell.openSheet("riporta") }
}
