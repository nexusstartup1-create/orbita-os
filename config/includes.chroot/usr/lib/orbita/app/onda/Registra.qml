import QtQuick
import "../ui"
import "../traccia"

// Prima di registrare: da dove, uno o due canali, e se arriva qualcosa
Finestrella {
    id: r
    titolo: Ui.t("Registra")
    property var menu
    property var ingressi: []
    property bool ascolta: true
    function mostra() { ingressi = Ond.ingressi(); apri(); if (ingressi.length) Ond.provaMicrofono(); }
    function chiudi() { Ond.chiudi_prova(); via(); }
    function parti() { visible = false; win.allaTela(); Ond.incidi(ascolta); }
    Keys.onEscapePressed: chiudi()
    Keys.onReturnPressed: if (ingressi.length) parti()
    component Riga: Item { property alias testo: rt.text; default property alias dentro: rd.data; width: parent.width; height: Ui.hNormale
        Text { id: rt; anchors.verticalCenter: parent.verticalCenter; width: parent.width - rd.width - 12; elide: Text.ElideRight; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
        Row { id: rd; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter } }
    Vuoto { visible: r.ingressi.length === 0; anchors.horizontalCenter: parent.horizontalCenter; oggetto: "microfono"; grande: 130; titolo: Ui.t("Nessun microfono"); sotto: Ui.t("Collega un microfono o delle cuffie con il microfono, poi riprova. Se c'è già, guarda in Impostazioni › Audio che sia acceso.")
        Btn { text: Ui.t("Apri le impostazioni"); onClicked: Sys.openWith("orbita-impostazioni", "audio") }
        Btn { main: true; icon: "refresh"; text: Ui.t("Riprova"); onClicked: r.mostra() } }
    Column { visible: r.ingressi.length > 0; width: parent.width; spacing: 12
        Riga { testo: Ui.t("Ingresso"); Pick { nome: Ui.t("Ingresso"); menu: r.menu; options: r.ingressi; value: Ond.ingresso || (r.ingressi.length ? r.ingressi[0][0] : ""); onPicked: v => Ond.ingresso = v } }
        Riga { testo: Ui.t("Canali"); Spicchi { width: 200; value: Ond.canali; onScelto: v => Ond.canali = v; voci: [[1, Ui.t("Una voce")], [2, Ui.t("Stereo")]] } }
        Riga { testo: Ui.t("Ascolta intanto le altre tracce"); Toggle { nome: Ui.t("Ascolta intanto le altre tracce"); on: r.ascolta; onToggled: v => r.ascolta = v } }
        Text { visible: r.ascolta; width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Usa le cuffie, o il microfono sentirà anche le casse."); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota }
        Rectangle { width: parent.width; height: 74; radius: Ui.rM; color: Ui.bg
            Text { x: 16; y: 12; text: Ond.livello[0] > -3 ? Ui.t("Troppo forte: allontanati un po'") : Ond.livello[0] > -45 ? Ui.t("Ti sento bene") : Ui.t("Prova a parlare"); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
            Livello { uno: true; x: 16; y: 36; width: parent.width - 28 } } }
    Row { anchors.right: parent.right; spacing: 8
        Btn { text: Ui.t("Annulla"); onClicked: r.chiudi() }
        Btn { visible: r.ingressi.length > 0; danger: true; icon: "mic"; text: Ui.t("Registra adesso"); onClicked: r.parti() } }
}
