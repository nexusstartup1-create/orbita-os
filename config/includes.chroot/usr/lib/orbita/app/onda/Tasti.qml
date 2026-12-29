import QtQuick
import "../ui"

// Le scorciatoie, tutte in una finestrella (F1)
Finestrella {
    id: t
    titolo: Ui.t("Scorciatoie"); larga: 660
    Keys.onPressed: e => { e.accepted = true; via(); }
    readonly property string mai: Ui.t("Maiusc")
    readonly property var voci: [[Ui.t("Ascolta o ferma"), Ui.t("Spazio")], [Ui.t("Registra"), "R"], [Ui.t("Dividi nel cursore"), "S"], [Ui.t("Elimina"), Ui.t("Canc")], [Ui.t("Elimina e accosta"), mai + " " + Ui.t("Canc")], [Ui.t("Incrocia con il vicino"), "X"], [Ui.t("Ripeti in tondo"), "L"], [Ui.t("Muto"), "M"], [Ui.t("Solo questa"), "O"], [Ui.t("Sposta il cursore"), "← →"], [Ui.t("Bordo prima o dopo"), "[ ]"], [Ui.t("Pezzo prima o dopo"), "Ctrl ← →"], [Ui.t("Traccia sopra o sotto"), "↑ ↓"], [Ui.t("Sposta il pezzo"), "Alt ← →"], [Ui.t("Taglia, copia, incolla"), "Ctrl X C V"], [Ui.t("Duplica"), "Ctrl D"], [Ui.t("Annulla, ripeti"), "Ctrl Z · " + mai + " Z"], [Ui.t("Ingrandisci"), "Ctrl + −"], [Ui.t("Vai alla selezione"), "Ctrl 2"], [Ui.t("Tutto nella finestra"), "Ctrl 0"], [Ui.t("Metti un audio"), "Ctrl I"], [Ui.t("Salva"), "Ctrl S"], [Ui.t("Esporta"), "Ctrl E"], [Ui.t("Senza calamita"), "Alt + " + Ui.t("trascina")]]
    Grid { id: gr; width: parent.width; columns: 2; columnSpacing: 30; rowSpacing: 5
        Repeater { model: t.voci
            Item { id: v; required property var modelData; width: (gr.width - 30) / 2; height: 24
                Text { width: parent.width - ks.width - 8; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: v.modelData[0]; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce }
                Rectangle { id: ks; anchors.right: parent.right; width: kt.implicitWidth + 16; height: 22; radius: Ui.rXs; color: Ui.bg; border.width: 1; border.color: Ui.line; Text { id: kt; anchors.centerIn: parent; text: v.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Bold } } } } }
    Btn { anchors.right: parent.right; main: true; text: Ui.t("Chiudi"); onClicked: t.via() }
}
