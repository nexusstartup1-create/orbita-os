import QtQuick
import "../ui"

// In basso: ascoltare, registrare, l'ora del cursore, i livelli e quanto si vede da vicino
Foglio {
    id: c
    property var tela
    signal registra()
    height: 76
    function tempo(p) { const m = Math.round(p / 48), z = (v, n) => String(v).padStart(n, "0"), o = Math.floor(m / 3600000); return (o ? o + ":" : "") + z(Math.floor(m / 60000) % 60, 2) + ":" + z(Math.floor(m / 1000) % 60, 2) + "," + z(m % 1000, 3); }
    Row {
        x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Bott { anchors.verticalCenter: parent.verticalCenter; icon: "prev"; nome: Ui.t("Torna all'inizio"); tasti: Ui.t("Inizio"); enabled: !Ond.registra; onClicked: { Ond.vaiA(0); c.tela.mostra(); win.allaTela(); } }
        Rectangle { id: su; width: 52; height: 52; radius: height / 2; color: Ui.accent; opacity: Ond.registra ? 0.45 : 1; scale: sma.pressed ? Ui.premuto : 1; Behavior on scale { NumberAnimation { duration: Ui.rapido } }
            Ic { anchors.centerIn: parent; name: Ond.inAscolto ? "pause" : "play"; size: 26; color: "white" }
            Fumetto { testo: (Ond.inAscolto ? Ui.t("Ferma") : Ui.t("Ascolta")) + "  " + Ui.t("Spazio"); sopra: sma.containsMouse; sotto: -84 }
            Tasto { enabled: !Ond.registra; chiaro: true; nome: Ond.inAscolto ? Ui.t("Ferma") : Ui.t("Ascolta"); onPremuto: Ond.suona() }
            MouseArea { id: sma; anchors.fill: parent; enabled: !Ond.registra; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Ond.suona(); win.allaTela(); } } }
        Rectangle { width: 52; height: 52; radius: height / 2; color: Ond.registra ? Ui.danger : rma.containsMouse ? Ui.hover : Ui.bg; border.width: Ond.registra ? 0 : 1; border.color: Ui.line; scale: rma.pressed ? Ui.premuto : 1
            Segno { visible: !Ond.registra; anchors.centerIn: parent; name: "tondo"; size: 28; color: Ui.danger }
            Rectangle { visible: Ond.registra; anchors.centerIn: parent; width: 17; height: 17; radius: 4; color: "white" }
            Fumetto { testo: Ond.registra ? Ui.t("Ferma la registrazione") : Ui.t("Registra") + "  R"; sopra: rma.containsMouse; sotto: -84 }
            Tasto { nome: Ond.registra ? Ui.t("Ferma la registrazione") : Ui.t("Registra"); chiaro: Ond.registra; onPremuto: c.registra() }
            MouseArea { id: rma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.registra() } }
        Bott { anchors.verticalCenter: parent.verticalCenter; segno: "giro"; on: Ond.ripete; nome: Ui.t("Ripeti in tondo"); tasti: "L"; onClicked: { Ond.ripete = !Ond.ripete; win.allaTela(); } }
        Column { anchors.verticalCenter: parent.verticalCenter; leftPadding: 10; width: 178
            Text { text: c.tempo(Ond.punto); color: Ond.registra ? Ui.danger : Ui.ink; font.family: Ui.mono; font.pixelSize: Ui.tTestata - 3; font.weight: Font.Bold; Accessible.role: Accessible.StaticText; Accessible.name: Ui.t("Posizione") + " " + text }
            Text { text: Ond.registra ? Ui.t("Sto registrando") : Ond.stato.zona.length ? Ui.t("Scelti %1", c.tempo(Ond.stato.zona[1] - Ond.stato.zona[0])) : Ui.t("su %1", c.tempo(Ond.stato.durata)); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold } }
    }
    Row {
        anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 14
        Livello { anchors.verticalCenter: parent.verticalCenter; width: Math.min(250, c.width - 760) ; visible: width > 120 }
        Row { anchors.verticalCenter: parent.verticalCenter; spacing: 6; Ic { name: "sound"; size: 17; color: Ui.subtle; anchors.verticalCenter: parent.verticalCenter }
            Cursore { stretto: true; width: 104; nome: Ui.t("Volume d'ascolto"); scritto: Math.round(Ond.volume * 100) + "%"; base: 0.8; value: Ond.volume; onCambia: v => Ond.volume = v } }
        Rectangle { width: 1; height: 30; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
        Row { anchors.verticalCenter: parent.verticalCenter
            Bott { icon: "minus"; nome: Ui.t("Rimpicciolisci"); tasti: "Ctrl −"; onClicked: c.tela.ingrandisci(1 / 1.6) }
            Bott { icon: "fit"; nome: Ui.t("Tutto nella finestra"); tasti: "Ctrl 0"; onClicked: c.tela.adatta() }
            Bott { icon: "plus"; nome: Ui.t("Ingrandisci"); tasti: "Ctrl +"; onClicked: c.tela.ingrandisci(1.6) } }
    }
}
