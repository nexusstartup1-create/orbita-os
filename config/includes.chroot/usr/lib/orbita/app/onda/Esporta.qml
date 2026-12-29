import QtQuick
import QtQuick.Dialogs
import "../ui"
import "../traccia"

// Esporta: un file che si apre ovunque.  Non sovrascrive mai niente
Finestrella {
    id: e
    titolo: Ui.t("Esporta")
    property var menu
    property string tipo: "mp3"
    property string q: "192"
    property int hz: 48000
    property bool podcast: false
    property bool zona: false
    property string dove: ""
    function mostra() { dove = dove || Ond.cartella(); nome.text = Ond.nome || Ui.t("Audio"); zona = Ond.stato.zona.length > 0; apri(); nome.input.forceActiveFocus(); nome.input.selectAll(); }
    function fai() { Ond.esporta({ tipo: tipo, q: q, hz: hz, podcast: podcast, zona: zona, dove: dove, nome: nome.text }); via(); }
    readonly property var note: ({ mp3: Ui.t("Piccolo, si apre ovunque"), wav: Ui.t("Pieno, per lavorarci ancora"), flac: Ui.t("Pieno ma più leggero"), ogg: Ui.t("Piccolo e libero") })
    component Riga: Item { property alias testo: rt.text; default property alias dentro: rd.data; width: parent.width; height: Ui.hNormale
        Text { id: rt; anchors.verticalCenter: parent.verticalCenter; width: parent.width - rd.width - 12; elide: Text.ElideRight; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
        Row { id: rd; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter } }
    FolderDialog { id: dir; onAccepted: e.dove = Sys.path(String(selectedFolder)) }
    Field { id: nome; width: parent.width; hint: Ui.t("Nome"); onAccepted: e.fai(); onEscaped: e.via() }
    Column { width: parent.width; spacing: 6
        Spicchi { width: parent.width; height: 38; value: e.tipo; onScelto: v => { e.tipo = v; e.q = v === "wav" || v === "flac" ? "24" : "192"; } voci: [["mp3", "MP3"], ["wav", "WAV"], ["flac", "FLAC"], ["ogg", "OGG"]] }
        Text { width: parent.width; text: e.note[e.tipo]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota } }
    Column { width: parent.width; spacing: 10
        Riga { testo: Ui.t("Qualità"); Spicchi { width: 230; value: e.q; onScelto: v => e.q = v; voci: e.tipo === "wav" || e.tipo === "flac" ? [["16", "16 bit"], ["24", "24 bit"]] : [["128", Ui.t("Leggera")], ["192", Ui.t("Buona")], ["320", Ui.t("Ottima")]] } }
        Riga { testo: Ui.t("Campioni al secondo"); Spicchi { width: 230; value: e.hz; onScelto: v => e.hz = v; voci: [[48000, "48000"], [44100, "44100 (CD)"]] } }
        Riga { testo: Ui.t("Volume da podcast (-16 LUFS)"); Toggle { nome: Ui.t("Volume da podcast (-16 LUFS)"); on: e.podcast; onToggled: v => e.podcast = v } }
        Riga { visible: Ond.stato.zona.length > 0; testo: Ui.t("Solo il tratto scelto"); Toggle { nome: Ui.t("Solo il tratto scelto"); on: e.zona; onToggled: v => e.zona = v } }
        Riga { testo: e.dove.split("/").pop() || "/"; Btn { icon: "folder"; text: Ui.t("Cambia cartella"); onClicked: { dir.currentFolder = "file://" + e.dove.split("/").map(encodeURIComponent).join("/"); dir.open(); } } } }
    Row { anchors.right: parent.right; spacing: 8; Btn { text: Ui.t("Annulla"); onClicked: e.via() } Btn { main: true; text: Ui.t("Esporta"); onClicked: e.fai() } }
}
