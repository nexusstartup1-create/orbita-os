import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Appunti (Super+Maiusc+V): le ultime cose copiate. Frecce e Invio per incollare, si scrive per cercare, la puntina le tiene anche dopo lo spegnimento.
// I dati li tiene orbita-appunti; qui si guardano e si scelgono.
PanelWindow {
    id: win
    required property var shell
    visible: shell.clipOpen
    anchors.bottom: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight + 6
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 480; implicitHeight: 540
    color: "transparent"
    WlrLayershell.namespace: "orbita-appunti"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    property var items: []
    property bool sure: false
    readonly property var found: { const w = q.text.trim().toLowerCase(); const l = w === "" ? items : items.filter(i => (i.mostra + " " + (i.tipo === "immagine" ? "immagine foto" : i.tipo)).toLowerCase().includes(w)); return l.filter(i => i.fisso).concat(l.filter(i => !i.fisso)); }
    onVisibleChanged: if (visible) { q.text = ""; sure = false; list.currentIndex = 0; lister.running = true; q.forceActiveFocus(); }
    Process { id: lister; command: ["orbita-appunti", "lista"]; stdout: StdioCollector { onStreamFinished: { try { win.items = JSON.parse(this.text); } catch (e) { win.items = []; } win.shell.clipCount = win.items.length; } } }
    Process { id: worker; onExited: lister.running = true }
    function run(a) { if (worker.running) return; worker.command = ["orbita-appunti"].concat(a); worker.running = true; }
    function use(it) { if (!it) return; shell.closeAll(); Quickshell.execDetached(["orbita-appunti", "usa", it.id, "incolla"]); }
    function ago(t) { const m = Math.floor((Date.now() / 1000 - t) / 60); return m < 1 ? Tr.t("adesso") : m < 60 ? Tr.t("%1 min fa", m) : m < 1440 ? Tr.t("%1 h fa", Math.floor(m / 60)) : Tr.data(new Date(t * 1000), "d MMM"); }
    function hex(t) { return /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(t.trim()) ? t.trim() : ""; }

    Glass {
        id: panel
        anchors.fill: parent; radius: Theme.rFinestra; amount: 0.95
        Text { x: 22; y: 18; text: Tr.t("Appunti"); color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
        Btn { anchors.right: parent.right; anchors.rightMargin: 16; y: 15; visible: win.items.some(i => !i.fisso); danger: win.sure; text: win.sure ? Tr.t("Sicuro?") : Tr.t("Svuota"); onClicked: if (win.sure) { win.sure = false; win.run(["svuota"]); } else win.sure = true }
        Rectangle {
            x: 16; y: 60; width: parent.width - 32; height: 40; radius: height / 2; color: Theme.space950; border.width: 1; border.color: Theme.line
            Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 16; color: Theme.inkSubtle }
            TextInput {
                id: q
                anchors.fill: parent; anchors.leftMargin: 40; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter; clip: true
                color: Theme.ink; selectionColor: Theme.accent; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
                onTextChanged: list.currentIndex = 0
                Keys.onEscapePressed: win.shell.closeAll()
                Keys.onDownPressed: list.incrementCurrentIndex()
                Keys.onUpPressed: list.decrementCurrentIndex()
                Keys.onReturnPressed: win.use(win.found[list.currentIndex])
                Keys.onEnterPressed: win.use(win.found[list.currentIndex])
                Keys.onDeletePressed: e => { const it = win.found[list.currentIndex]; if (it && text === "") win.run(["togli", it.id]); else e.accepted = false; }
                Text { visible: q.text === ""; anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Cerca tra le cose copiate"); color: Theme.inkSubtle; font: q.font }
            }
        }
        ListView {
            id: list
            x: 10; y: 110; width: parent.width - 20; height: parent.height - 110 - 42; clip: true; spacing: 4
            model: win.found; boundsBehavior: Flickable.StopAtBounds; highlightMoveDuration: 90
            delegate: Rectangle {
                id: it
                required property var modelData
                required property int index
                readonly property bool cur: ListView.isCurrentItem
                readonly property bool pic: modelData.tipo === "immagine"
                readonly property string hex: modelData.tipo === "testo" ? win.hex(modelData.mostra) : ""
                width: list.width; height: pic ? 112 : Math.min(3, tx.lineCount) * 19 + 38; radius: Theme.rL
                color: cur ? Theme.alpha(Theme.accent, 0.15) : im.containsMouse ? Theme.alpha(Theme.accent, 0.07) : "transparent"
                border.width: cur ? 1.5 : 0; border.color: Theme.alpha(Theme.accent, 0.6)
                MouseArea { id: im; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onPositionChanged: list.currentIndex = it.index; onClicked: win.use(it.modelData) }
                Rectangle { visible: it.hex !== ""; x: 14; y: 12; width: 26; height: 26; radius: Theme.rS; color: it.hex || "transparent"; border.width: 1; border.color: Theme.line }
                Glyph { visible: it.modelData.tipo === "file"; x: 15; y: 12; size: 19; path: Icons.doc; color: Theme.accent }
                Image { visible: it.pic; x: 12; y: 10; height: 72; width: Math.min(300, implicitWidth * 72 / Math.max(1, implicitHeight)); fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.height: 144; source: it.pic ? "file://" + it.modelData.dati : "" }
                Text { horizontalAlignment: Text.AlignLeft; id: tx; visible: !it.pic; x: it.hex !== "" || it.modelData.tipo === "file" ? 50 : 16; y: 10; width: parent.width - x - 84; text: it.modelData.mostra; textFormat: Text.PlainText; wrapMode: Text.WrapAtWordBoundaryOrAnywhere; maximumLineCount: 3; elide: Text.ElideRight; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; lineHeight: 19; lineHeightMode: Text.FixedHeight }
                Text { x: tx.visible ? tx.x : 14; anchors.bottom: parent.bottom; anchors.bottomMargin: 7; text: win.ago(it.modelData.ora) + (it.modelData.lungo > 400 ? " · " + Tr.t("%1 caratteri", it.modelData.lungo) : ""); color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: Theme.tMini }
                Row { anchors.right: parent.right; anchors.rightMargin: 10; y: 8; spacing: 2
                    Repeater { model: [["fissa", "M9 4h6l-1 6 4 4H6l4-4zM12 14v6"], ["togli", Icons.close]]
                        Rectangle { id: ab; required property var modelData; readonly property bool pinned: modelData[0] === "fissa" && it.modelData.fisso; width: 32; height: 32; radius: Theme.rS; visible: pinned || it.cur; color: am.containsMouse ? Theme.alpha(Theme.accent, 0.18) : "transparent"
                            Glyph { anchors.centerIn: parent; path: ab.modelData[1]; size: 16; color: ab.pinned ? Theme.accent : Theme.inkMuted }
                            MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.run([ab.modelData[0], it.modelData.id]) } } } }
            }
        }
        Column { visible: win.found.length === 0; anchors.centerIn: parent; spacing: 6
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: win.items.length === 0 ? Tr.t("Ancora niente") : Tr.t("Non trovo niente"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
            Text { visible: win.items.length === 0; text: Tr.t("Quello che copi compare qui"); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; text: Tr.t("Invio incolla · la puntina lo tiene · il resto sparisce spegnendo"); color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: Theme.tMini }
    }
}
