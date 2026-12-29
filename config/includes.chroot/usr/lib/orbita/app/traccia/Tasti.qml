import QtQuick
import "../ui"

// Le scorciatoie, tutte in una finestrella (F1)
Rectangle {
    id: t
    anchors.fill: parent; visible: false; z: 85; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    function apri() { visible = true; fuoco.forceActiveFocus(); }
    function via() { visible = false; win.allaTela(); }
    Accessible.role: Accessible.Dialog; Accessible.name: Ui.t("Scorciatoie")
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: t.via(); onWheel: {} }
    Item { id: fuoco; Keys.onPressed: e => { e.accepted = true; t.via(); } }
    readonly property var voci: win.arnesi.map(a => [a[2], a[3]]).concat([[Ui.t("Sposta di 1, di 10"), "← → · Maiusc"], [Ui.t("Figura prima o dopo"), "Pag↑ Pag↓"], [Ui.t("Sposta la vista"), Ui.t("Spazio")], [Ui.t("Ingrandisci"), "Ctrl + ⊕ ⊖"], [Ui.t("Tutto nella finestra"), "Ctrl 0"], [Ui.t("Duplica"), "Ctrl D · Alt"], [Ui.t("Raggruppa"), "Ctrl G"], [Ui.t("Separa il gruppo"), "Ctrl Maiusc G"], [Ui.t("Porta avanti o indietro"), "Ctrl ] ["], [Ui.t("Senza agganci"), "Ctrl"], [Ui.t("Stesse proporzioni"), "Maiusc"], [Ui.t("Dal centro"), "Alt"], [Ui.t("Esporta"), "Ctrl E"], [Ui.t("Salva"), "Ctrl S"]])
    Rectangle {
        anchors.centerIn: parent; width: Math.min(620, parent.width - 40); height: gr.implicitHeight + 88; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
        Text { x: 24; y: 20; text: Ui.t("Scorciatoie"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold }
        Grid { id: gr; x: 24; y: 62; width: parent.width - 48; columns: 2; columnSpacing: 30; rowSpacing: 5
            Repeater { model: t.voci
                Item { id: v; required property var modelData; width: (gr.width - 30) / 2; height: 24
                    Text { width: parent.width - ks.width - 8; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: v.modelData[0]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13 }
                    Rectangle { id: ks; anchors.right: parent.right; width: kt.implicitWidth + 16; height: 22; radius: 7; color: Ui.bg; border.width: 1; border.color: Ui.line; Text { id: kt; anchors.centerIn: parent; text: v.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold } } } } }
    }
}
