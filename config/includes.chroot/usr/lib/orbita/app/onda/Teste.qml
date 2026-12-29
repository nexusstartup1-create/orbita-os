import QtQuick
import "../ui"

// La testa di ogni traccia: nome, muto, solo, volume e da che parte si sente
Item {
    id: t
    property var tela
    property var menu
    clip: true
    readonly property var tinte: ["#2B74EA", "#D9690B", "#14875A", "#6D4BE0", "#C93A72", "#0C7F96"]
    function lato(v) { return Math.abs(v) < 0.03 ? Ui.t("Centro") : (v < 0 ? Ui.t("Sin.") : Ui.t("Des.")) + " " + Math.round(Math.abs(v) * 100); }
    Repeater {
        model: Ond.elenco.length
        Rectangle {
            id: r
            required property int index
            readonly property var m: Ond.elenco[index] || ({ id: "", nome: "", vol: 0, bil: 0, muto: false, solo: false, tinta: 0 })
            readonly property bool qui: Ond.attiva === index
            readonly property string titolo: m.nome || Ui.t("Traccia %1", index + 1)
            x: 8; width: t.width - 12; y: t.tela.altoRighello + index * t.tela.altoTraccia - t.tela.giu + 2; height: t.tela.altoTraccia - 4; radius: Ui.rM; color: qui ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; onClicked: e => { Ond.attiva = r.index; win.allaTela(); if (e.button === Qt.RightButton) r.altro(); } onWheel: e => { t.tela.giu = t.tela.giu - e.angleDelta.y * 0.6; } }
            function altro() { const q = r.mapToItem(t.menu, r.width - 40, 34); t.menu.show(q.x, q.y, [[Ui.t("Cambia nome"), "pen", () => nm.scrivi()], [Ui.t("Cambia colore"), "brush", () => Ond.traccia(r.m.id, "tinta", r.m.tinta + 1)], [Ui.t("Sposta su"), "up", () => Ond.spostaTraccia(r.m.id, -1)], [Ui.t("Sposta giù"), "down", () => Ond.spostaTraccia(r.m.id, 1)], null, [Ui.t("Elimina la traccia"), "trash", () => Ond.togliTraccia(r.m.id), true]]); }
            Rectangle { x: 10; y: 12; width: 8; height: 20; radius: 4; color: t.tinte[r.m.tinta] }
            TextInput {
                id: nm
                x: 26; y: 11; width: r.width - 26 - 108; height: 22; clip: true; text: r.titolo; readOnly: true; activeFocusOnPress: false; color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold
                Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Nome della traccia")
                function scrivi() { readOnly = false; forceActiveFocus(); selectAll(); }
                function fine(si) { if (readOnly) return; readOnly = true; if (si && text.trim() !== r.titolo) Ond.traccia(r.m.id, "nome", text.trim()); text = Qt.binding(() => r.titolo); cursorPosition = 0; win.allaTela(); }
                onAccepted: fine(true); onActiveFocusChanged: if (!activeFocus) fine(true)
                Keys.onEscapePressed: fine(false)
                MouseArea { anchors.fill: parent; enabled: nm.readOnly; onClicked: { Ond.attiva = r.index; win.allaTela(); } onDoubleClicked: nm.scrivi() }
            }
            Row { anchors.right: parent.right; anchors.rightMargin: 6; y: 7; spacing: 2
                Bott { width: 30; height: 30; icon: r.m.muto ? "volOff" : "vol"; on: r.m.muto; nome: Ui.t("Muto") + ", " + r.titolo; onClicked: Ond.traccia(r.m.id, "muto", !r.m.muto) }
                Bott { width: 30; height: 30; icon: "headset"; on: r.m.solo; nome: Ui.t("Solo questa") + ", " + r.titolo; onClicked: Ond.traccia(r.m.id, "solo", !r.m.solo) }
                Bott { width: 30; height: 30; segno: "altro"; nome: Ui.t("Altro") + ", " + r.titolo; onClicked: r.altro() } }
            Ic { x: 12; y: 45; name: "sound"; size: 15; color: Ui.subtle }
            Cursore { stretto: true; x: 34; y: 38; width: r.width - 34 - 66; nome: Ui.t("Volume") + ", " + r.titolo; scritto: r.m.vol.toFixed(1) + " dB"; from: -36; to: 12; passo: 1; value: Math.max(-36, r.m.vol); onCambia: v => Ond.traccia(r.m.id, "vol", v <= -35.9 ? -60 : Math.abs(v) < 0.6 ? 0 : v) }
            Text { anchors.right: parent.right; anchors.rightMargin: 12; y: 45; text: r.m.vol <= -59 ? "–∞" : (r.m.vol > 0 ? "+" : "") + r.m.vol.toFixed(1).replace(".", Ui.loc.decimalPoint); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
            Segno { x: 11; y: 74; name: "lati"; size: 17; color: Ui.subtle }
            Cursore { stretto: true; centered: true; x: 34; y: 68; width: r.width - 34 - 66; nome: Ui.t("Bilanciamento") + ", " + r.titolo; scritto: t.lato(r.m.bil); from: -1; to: 1; passo: 0.1; value: r.m.bil; onCambia: v => Ond.traccia(r.m.id, "bil", Math.abs(v) < 0.05 ? 0 : v) }
            Text { anchors.right: parent.right; anchors.rightMargin: 12; y: 75; text: t.lato(r.m.bil); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
            Rectangle { x: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: 3; height: 3; radius: 1.5; width: (r.width - 28) * Math.min(1, Math.sqrt(Ond.forti[r.index] || 0)); color: Ui.bene }
        }
    }
    // sopra alle teste, all'altezza del righello
    Rectangle { width: parent.width; height: t.tela.altoRighello; color: Ui.card
        Text { x: 12; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Tracce"); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
        Bott { anchors.right: parent.right; anchors.rightMargin: 6; y: 1; width: 30; height: 30; icon: "plus"; nome: Ui.t("Aggiungi una traccia"); onClicked: { Ond.nuovaTraccia(""); win.allaTela(); } } }
}
