import QtQuick
import QtQuick.Dialogs
import "../ui"

// Esporta: PNG a più misure, PDF, o un SVG di una sola parte.  Non sovrascrive mai niente
Rectangle {
    id: e
    anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    property string tipo: "png"
    property string cosa: "tavola"
    property var misure: [1]
    property bool trasparente: false
    property string dove: ""
    function apri() { dove = dove || Tra.cartella(); cosa = Tra.stato.n > 0 && cosa === "scelte" ? "scelte" : cosa === "scelte" ? "tavola" : cosa; nome.text = Tra.nome.replace(/\.svg$/i, "") || Ui.t("Disegno"); visible = true; nome.input.forceActiveFocus(); nome.input.selectAll(); }
    function via() { visible = false; win.allaTela(); }
    function vai() { Tra.esporta({ tipo: tipo, cosa: cosa, misure: misure, trasparente: trasparente, dove: dove, nome: nome.text }); via(); }
    function gira(m) { const i = misure.indexOf(m); misure = i < 0 ? misure.concat([m]).sort((a, b) => a - b) : misure.length > 1 ? misure.filter(x => x !== m) : misure; }
    readonly property var lati: { const s = Tra.stato, t = s.tavola; return cosa === "scelte" ? [s.w || 1, s.h || 1] : [t.w, t.h]; }
    Accessible.role: Accessible.Dialog; Accessible.name: Ui.t("Esporta")
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: e.via(); onWheel: {} }
    FolderDialog { id: cart; title: Ui.t("Scegli la cartella"); onAccepted: e.dove = Sys.path(String(selectedFolder)) }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(460, parent.width - 40); height: col.implicitHeight + 44; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Keys.onEscapePressed: e.via()
        component Et: Text { color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
        Column {
            id: col
            x: 22; y: 22; width: parent.width - 44; spacing: 13
            Text { text: Ui.t("Esporta"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold }
            Field { id: nome; width: parent.width; hint: Ui.t("Nome del file"); onAccepted: e.vai(); onEscaped: e.via() }
            Spicchi { width: parent.width; height: 36; value: e.tipo; onScelto: v => e.tipo = v; voci: [["png", Ui.t("Immagine PNG")], ["pdf", "PDF"], ["svg", "SVG"]] }
            Spicchi { width: parent.width; height: 36; value: e.cosa; onScelto: v => e.cosa = v; voci: [["tavola", Ui.t("Questa tavola")]].concat(Tra.stato.nTavole > 1 ? [["tutte", Ui.t("Tutte le tavole")]] : []).concat(Tra.stato.n > 0 ? [["scelte", Ui.t("Solo le figure scelte")]] : []) }
            Et { visible: e.tipo === "png"; text: Ui.t("Misure (anche più di una)") }
            Flow { visible: e.tipo === "png"; width: parent.width; spacing: 7
                Repeater { model: [1, 2, 3, 4, 32, 64, 128, 256, 512, 1024]
                    Rectangle { id: ch; required property real modelData; readonly property bool on: e.misure.indexOf(modelData) >= 0; readonly property string testo: modelData <= 10 ? modelData + "×" : modelData + " px"; width: ct.implicitWidth + 24; height: 32; radius: 16; color: on ? Ui.accent : cma.containsMouse ? Ui.hover : Ui.bg; border.width: on ? 0 : 1; border.color: Ui.line
                        Text { id: ct; anchors.centerIn: parent; text: ch.testo; color: ch.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                        Tasto { ruolo: Accessible.CheckBox; acceso: ch.on; nome: ch.testo; onPremuto: e.gira(ch.modelData) } MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: e.gira(ch.modelData) } } } }
            Text { visible: e.tipo === "png"; width: parent.width; wrapMode: Text.Wrap; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12
                text: e.misure.map(m => { const k = m <= 10 ? m : m / Math.max(e.lati[0], e.lati[1]); return Math.round(e.lati[0] * k) + " × " + Math.round(e.lati[1] * k); }).join(" · ") }
            Item { visible: e.tipo === "png"; width: parent.width; height: 30; Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Sfondo trasparente"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Medium } Toggle { anchors.right: parent.right; nome: Ui.t("Sfondo trasparente"); on: e.trasparente; onToggled: v => e.trasparente = v } }
            Text { visible: e.tipo === "pdf"; width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Una pagina per tavola, nella misura vera. I testi diventano forme: si stampano uguali ovunque."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
            Item { width: parent.width; height: 36
                Ic { id: ic; anchors.verticalCenter: parent.verticalCenter; name: "folder"; size: 18; color: Ui.muted }
                Text { x: 26; width: parent.width - cb.width - 36; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: e.dove.replace(Sys.home, "~"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
                Btn { id: cb; anchors.right: parent.right; text: Ui.t("Cambia"); onClicked: cart.open() } }
            Row { anchors.right: parent.right; spacing: 8; Btn { text: Ui.t("Annulla"); onClicked: e.via() } Btn { main: true; text: Ui.t("Esporta"); onClicked: e.vai() } }
        }
    }
}
