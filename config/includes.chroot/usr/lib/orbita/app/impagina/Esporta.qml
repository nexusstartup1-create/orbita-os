import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// Fuori da Impagina: prima si guarda se c'è qualcosa che verrebbe male, poi PDF, immagini o stampante
Rectangle {
    id: e
    anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    property var app
    property string come: "tipografia"
    property bool abb: true
    property bool segni: true
    property int dpi: 150
    property bool lavora: false
    property real punto: 0
    property var esito: null
    readonly property var modi: [["tipografia", "print", Ui.t("Per la tipografia"), Ui.t("PDF con abbondanza e segni di taglio")], ["manda", "doc", Ui.t("Da mandare o leggere"), Ui.t("PDF della misura giusta, senza margini in più")], ["png", "img", Ui.t("Immagini"), Ui.t("Un PNG per pagina, per messaggi e siti")], ["stampa", "print", Ui.t("La mia stampante"), Ui.t("Si apre la stampa di Orbita")]]
    function apri() { esito = null; lavora = false; visible = true; via.tasto.forceActiveFocus(); }
    function vai() { if (lavora) return; esito = null; punto = 0; lavora = true; Imp.esporta(come === "png" ? "png" : come === "stampa" ? "stampa" : "pdf", pag.text, come === "tipografia" && abb, come === "tipografia" && segni, dpi); }
    function chiudi() { if (lavora) Imp.ferma(); visible = false; app.pronta(); }
    Accessible.role: Accessible.Dialog; Accessible.name: tit.text
    Keys.onEscapePressed: chiudi()
    Connections { target: Imp; enabled: e.lavora; function onAvanti(v) { e.punto = v; } function onFatto(r) { e.lavora = false; e.esito = r; if (r.come === "stampa" && !r.male) e.chiudi(); } }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: e.chiudi(); onWheel: {} }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(760, parent.width - 40); height: Math.min(560, parent.height - 40); radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Text { id: tit; x: 26; y: 22; text: Ui.t("Esporta"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 26; font.weight: Font.Bold }
        IconBtn { anchors.right: parent.right; anchors.rightMargin: 18; y: 20; icon: "close"; tip: Ui.t("Chiudi"); onClicked: e.chiudi() }

        Column {
            id: sx
            x: 26; y: 74; width: (parent.width - 72) * 0.54; spacing: 8
            Repeater { model: e.modi
                Rectangle {
                    id: mo
                    required property var modelData
                    readonly property bool on: e.come === modelData[0]
                    width: sx.width; height: 56; radius: 16; color: on ? Ui.alpha(Ui.accent, 0.12) : mm.containsMouse ? Ui.hover : Ui.bg; border.width: on ? 2 : 1; border.color: on ? Ui.accent : Ui.line
                    Segno { x: 16; anchors.verticalCenter: parent.verticalCenter; name: mo.modelData[1]; size: 22; color: mo.on ? Ui.accent : Ui.muted }
                    Text { x: 52; y: 10; width: parent.width - 62; elide: Text.ElideRight; text: mo.modelData[2]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                    Text { x: 52; y: 30; width: parent.width - 62; elide: Text.ElideRight; text: mo.modelData[3]; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                    Tasto { ruolo: Accessible.RadioButton; nome: mo.modelData[2]; spiega: mo.modelData[3]; acceso: mo.on; onPremuto: e.come = mo.modelData[0] }
                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { e.come = mo.modelData[0]; e.esito = null; } }
                } }
            Item { width: 1; height: 2 }
            Row { spacing: 10; Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Pagine"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } Field { id: pag; implicitWidth: 150; hint: Ui.t("Tutte, o 1-3, 7"); onAccepted: e.vai(); onEscaped: e.chiudi() }
                Pick { visible: e.come === "png"; nome: Ui.t("Punti per pollice"); menu: menuE; options: [[96, "96 dpi"], [150, "150 dpi"], [300, "300 dpi"]]; value: e.dpi; onPicked: v => e.dpi = v } }
            Row { visible: e.come === "tipografia"; spacing: 22
                Repeater { model: [["abb", Ui.t("Abbondanza")], ["segni", Ui.t("Segni di taglio")]]
                    Row { id: ro; required property var modelData; spacing: 8; Toggle { nome: ro.modelData[1]; on: e[ro.modelData[0]]; onToggled: v => e[ro.modelData[0]] = v } Text { anchors.verticalCenter: parent.verticalCenter; text: ro.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13 } } } }
            Text { visible: e.come === "tipografia"; width: sx.width; wrapMode: Text.Wrap; text: Ui.t("I colori escono in RGB: il CMYK lo fa la tipografia, e qualche tinta molto accesa può venire più spenta. Chiedi una prova."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
        }

        // quello che verrebbe male
        Rectangle {
            x: sx.x + sx.width + 20; y: 74; width: parent.width - x - 26; height: parent.height - 74 - 88; radius: 18; color: Ui.bg; border.width: 1; border.color: Ui.line
            Text { id: gt; x: 16; y: 14; width: parent.width - 32; wrapMode: Text.Wrap; text: Imp.guai.length === 0 ? Ui.t("Tutto a posto") : Imp.guai.length === 1 ? Ui.t("Una cosa da guardare") : Ui.t("%1 cose da guardare", Imp.guai.length); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
            Column { visible: Imp.guai.length === 0; anchors.centerIn: parent; spacing: 10; Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 54; height: 54; radius: 27; color: "#19B36B"; Ic { anchors.centerIn: parent; name: "check"; size: 28; color: "white" } } Text { width: 190; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Foto definite, testi che ci stanno, niente riquadri vuoti."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
            ListView {
                id: gl
                x: 8; y: 42; width: parent.width - 16; height: parent.height - 50; clip: true; spacing: 4; model: Imp.guai; boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Ui.alpha(Ui.ink, 0.25) } }
                delegate: Rectangle {
                    id: gu
                    required property var modelData
                    readonly property bool grave: modelData.k !== "bordo" && modelData.k !== "fuori"
                    width: gl.width - 4; height: gx.implicitHeight + 34; radius: 12; color: gm.containsMouse ? Ui.hover : "transparent"
                    function vai() { e.chiudi(); Imp.mostraOggetto(modelData.id, modelData.pag); }
                    Rectangle { x: 10; y: 14; width: 9; height: 9; radius: 5; color: gu.grave ? Ui.danger : "#FF9A2E" }
                    Text { x: 28; y: 8; text: gu.modelData.pag < 0 ? Ui.t("Pagina mastro") : Ui.t("Pagina %1", gu.modelData.pag + 1); color: Ui.muted; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold }
                    Text { id: gx; x: 28; y: 24; width: parent.width - 38; wrapMode: Text.Wrap; text: gu.modelData.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13 }
                    Tasto { nome: gu.modelData.testo; onPremuto: gu.vai() }
                    MouseArea { id: gm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: gu.vai() }
                }
            }
        }

        // in fondo: com'è andata, e il pulsante
        Item {
            x: 26; width: parent.width - 52; height: 52; anchors.bottom: parent.bottom; anchors.bottomMargin: 20
            Rectangle { visible: e.lavora; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 260; height: 8; radius: 4; color: Ui.line; Rectangle { width: Math.max(8, parent.width * e.punto); height: 8; radius: 4; color: Ui.accent } }
            Column { visible: !!e.esito; anchors.verticalCenter: parent.verticalCenter; width: parent.width - bottoni.width - 16; spacing: 3
                Text { width: parent.width; elide: Text.ElideRight; text: e.esito ? e.esito.male || Ui.t("Fatto") : ""; color: e.esito && e.esito.male ? Ui.danger : Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                Text { visible: !!(e.esito && e.esito.file); width: parent.width; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: e.esito && e.esito.file ? e.esito.file.replace(Sys.home, "~") : ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
            Row { id: bottoni; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Btn { visible: !!(e.esito && e.esito.file); implicitHeight: 42; text: Ui.t("Mostra nella cartella"); onClicked: Sys.open(Sys.parent(e.esito.file)) }
                Btn { visible: !!(e.esito && e.esito.file); implicitHeight: 42; text: Ui.t("Apri"); onClicked: Sys.open(e.esito.file) }
                Btn { visible: e.lavora; implicitHeight: 42; text: Ui.t("Ferma"); onClicked: Imp.ferma() }
                Btn { id: via; visible: !e.lavora; implicitHeight: 42; main: true; text: e.come === "stampa" ? Ui.t("Stampa") : Ui.t("Esporta"); onClicked: e.vai() } }
        }
    }
    Menu { id: menuE }
}
