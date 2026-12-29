import QtQuick
import "../ui"

// I fogli della cartella, in fondo come linguette
Item {
    id: l
    property var app
    property var menu
    property var ask
    clip: true
    ListView {
        id: lv
        y: 6; width: parent.width; height: 28; orientation: ListView.Horizontal; spacing: 4; model: Uff.nome === "fogli" ? Uff.parti : []; currentIndex: Uff.parte; interactive: contentWidth > width
        delegate: Rectangle {
            id: d
            required property int index
            required property var modelData
            readonly property bool on: index === Uff.parte
            width: t.implicitWidth + 28; height: 28; radius: Ui.rS; color: on ? Ui.alpha(Ui.accent, 0.16) : m.containsMouse ? Ui.hover : "transparent"
            Text { id: t; anchors.centerIn: parent; text: d.modelData.nome; textFormat: Text.PlainText; color: d.on ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
            MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor
                onClicked: e => { Uff.vaiParte(d.index); if (e.button === Qt.RightButton) { const p = m.mapToItem(l.menu, e.x, e.y); l.menu.show(p.x, p.y - 150, [[Ui.t("Rinomina"), "pencil", () => l.rinomina(d.index)], [Ui.t("Duplica"), "copy", () => l.app.uno("Move", { Copy: ["boolean", true], UseCurrentDocument: ["boolean", true], Index: ["long", d.index + 2] })], null, [Ui.t("Elimina"), "trash", () => l.ask.show(Ui.t("Eliminare il foglio «%1»?", d.modelData.nome), "", Ui.t("Elimina"), null, () => l.app.uno("Remove", { Index: ["long", d.index + 1] }), true), true]].filter(x => Uff.parti.length > 1 || x === null || !x[3])); } }
                onDoubleClicked: l.rinomina(d.index) }
        }
        footer: Item { width: 40; height: 28; IconBtn { x: 6; width: Ui.hMini; height: Ui.hMini; radius: Ui.rS; icon: "plus"; onClicked: { let n = Uff.parti.length + 1; while (Uff.parti.some(p => p.nome === Ui.t("Foglio %1", n))) n++; l.app.uno("Insert", { Name: l.app.str(Ui.t("Foglio %1", n)), Index: ["long", Uff.parti.length + 1] }); } } }
    }
    function rinomina(i) { ask.show(Ui.t("Rinomina il foglio"), "", Ui.t("Rinomina"), Uff.parti[i].nome, t => app.uno("Name", { Name: app.str(t), Index: ["long", i + 1] })); }
}
