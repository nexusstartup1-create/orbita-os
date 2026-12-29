import QtQuick
import QtMultimedia
import "../ui"

// Esportare: per che cosa serve, come verrà, dove finisce. Mentre lavora si vede quanto manca e si può annullare
Rectangle {
    id: p
    property var win
    property string che: "web"
    property var i: ({})
    property string cartella: ""
    readonly property var u: Mnt.fuori
    readonly property bool finito: u.esito !== "" && !u.va
    visible: false; anchors.fill: parent; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.55)
    readonly property var modi: [["web", Ui.t("Per il web"), Ui.t("Va bene quasi ovunque: messaggi, siti, posta"), "globe"], ["telefono", Ui.t("In piedi, per il telefono"), Ui.t("Riempie lo schermo del telefono"), "video"], ["leggero", Ui.t("Leggero"), Ui.t("Pesa poco: si manda in fretta"), "arrow"], ["piena", Ui.t("Piena qualità"), Ui.t("Da tenere: il migliore, ma pesa di più"), "stella"], ["webm", "WebM", Ui.t("Formato libero, ci mette di più"), "code"], ["suono", Ui.t("Solo il suono"), Ui.t("Senza immagini"), "music"]]
    function apri() { if (!u.va) Mnt.scordaUscita(); visible = true; guarda(); keys.forceActiveFocus(); }
    function guarda() { i = Mnt.preparaUscita(che, cartella); }
    onCheChanged: if (visible) guarda()
    function peso(b) { return b > 1e9 ? (b / 1e9).toLocaleString(Ui.loc, "f", 1) + " GB" : Math.max(1, Math.round(b / 1e6)) + " MB"; }
    Accessible.role: Accessible.Dialog; Accessible.name: Ui.t("Esporta il video")
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    Item { id: keys; Keys.onEscapePressed: p.visible = false }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(840, parent.width - 48); height: Math.min(560, parent.height - 36); radius: 26; color: Ui.bg; border.width: 1; border.color: Ui.line
        Text { x: 26; y: 20; text: Ui.t("Esporta il video"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
        IconBtn { anchors.right: parent.right; anchors.rightMargin: 16; y: 14; icon: "close"; tip: Ui.t("Chiudi"); onClicked: p.visible = false }
        // come verrà
        Rectangle {
            id: sch
            x: 26; y: 66; width: parent.width * 0.5 - 40; height: parent.height - 66 - 124; radius: 18; color: "#0B1020"; clip: true
            VideoOutput { id: vo; anchors.fill: parent; anchors.margins: 10; fillMode: VideoOutput.PreserveAspectFit; visible: p.i.video === true; Component.onCompleted: Mnt.schermoUscita(vo.videoSink) }
            Og { visible: p.i.video === false; anchors.centerIn: parent; width: 120; height: 120; nome: "musica" }
        }
        Flickable {
            x: sch.x + sch.width + 22; y: 66; width: parent.width - x - 22; height: sch.height; contentHeight: mo.height; clip: true; boundsBehavior: Flickable.StopAtBounds
            enabled: !p.u.va; opacity: enabled ? 1 : 0.5
            Column { id: mo; width: parent.width; spacing: 6
                Repeater { model: p.modi
                    Rectangle { id: r; required property var modelData; readonly property bool on: p.che === modelData[0]; width: mo.width; height: 54; radius: 15; color: on ? Ui.accent : rm.containsMouse ? Ui.hover : Ui.card; border.width: on ? 0 : 1; border.color: Ui.line
                        Ic { x: 16; anchors.verticalCenter: parent.verticalCenter; name: r.modelData[3]; size: 21; color: r.on ? "white" : Ui.accent }
                        Column { x: 50; width: parent.width - 62; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                            Text { width: parent.width; elide: Text.ElideRight; text: r.modelData[1]; color: r.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                            Text { width: parent.width; elide: Text.ElideRight; text: r.modelData[2]; color: r.on ? "white" : Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                        Tasto { ruolo: Accessible.RadioButton; nome: r.modelData[1]; spiega: r.modelData[2]; acceso: r.on; onPremuto: p.che = r.modelData[0] }
                        MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { p.che = r.modelData[0]; if (p.finito) { Mnt.scordaUscita(); p.guarda(); } } } } } }
        }
        // sotto: dove, o a che punto è
        Item {
            x: 26; y: parent.height - 106; width: parent.width - 52; height: 88
            Column { visible: !p.u.va && !p.finito; width: parent.width - es.width - 24; anchors.verticalCenter: parent.verticalCenter; spacing: 5
                Text { width: parent.width; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: p.i.file || ""; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Text { width: parent.width; wrapMode: Text.Wrap; color: p.i.manca || p.i.ci_sta === false ? Ui.danger : Ui.muted; font.family: Ui.font; font.pixelSize: 12
                    text: p.i.manca ? Ui.t("Manca qualche file: prima ritrovali.") : p.i.ci_sta === false ? Ui.t("Sul disco non c'è posto: servono circa %1.", p.peso(p.i.peso)) : (p.i.video ? p.i.w + " × " + p.i.h + "  ·  " : "") + Ui.t("circa %1 al massimo", p.peso(p.i.peso || 0)) }
                Btn { text: Ui.t("Cambia cartella"); implicitHeight: 30; onClicked: p.win.scegliCartella(f => { p.cartella = f; p.guarda(); }) } }
            Btn { id: es; visible: !p.u.va && !p.finito; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; implicitHeight: 44; main: true; icon: "save"; text: Ui.t("Esporta"); enabled: !p.i.manca && p.i.ci_sta !== false; onClicked: Mnt.esporta(p.che, p.i.file) }
            Item { visible: p.u.va; anchors.fill: parent
                Text { y: 12; text: Math.floor(p.u.k * 100) + "%"; color: Ui.ink; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold }
                Text { x: 74; y: 20; text: p.u.resta < 0 ? Ui.t("Sto preparando…") : p.u.resta < 60 ? Ui.t("Meno di un minuto") : Ui.t("Circa %1 minuti", Math.ceil(p.u.resta / 60)); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Rectangle { y: 54; width: parent.width - 130; height: 10; radius: 5; color: Ui.dark ? "#3A465B" : "#D5DEEA"; Rectangle { height: 10; radius: 5; width: Math.max(10, parent.width * p.u.k); color: Ui.accent; Behavior on width { NumberAnimation { duration: 200 } } }
                    Accessible.role: Accessible.ProgressBar; Accessible.name: Math.floor(p.u.k * 100) + "%" }
                Btn { anchors.right: parent.right; y: 40; text: Ui.t("Annulla"); onClicked: Mnt.annullaUscita() } }
            Row { visible: p.finito; anchors.verticalCenter: parent.verticalCenter; spacing: 14; width: parent.width
                Rectangle { width: 46; height: 46; radius: 16; anchors.verticalCenter: parent.verticalCenter; color: p.u.file !== "" ? "#19A35C" : Ui.danger; Ic { anchors.centerIn: parent; name: p.u.file !== "" ? "check" : "close"; size: 24; color: "white" } }
                Column { width: parent.width - 60 - az.width - 20; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    Text { width: parent.width; elide: Text.ElideRight; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.Bold; text: p.u.file !== "" ? Ui.t("Il video è pronto") : p.u.esito === "annullato" ? Ui.t("Annullato") : p.u.esito === "spazio" ? Ui.t("Il disco è pieno") : Ui.t("Non è riuscito") }
                    Text { width: parent.width; elide: Text.ElideMiddle; maximumLineCount: 2; wrapMode: Text.WrapAnywhere; textFormat: Text.PlainText; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; text: p.u.file !== "" ? p.u.file + (p.u.esito !== "fatto" ? "\n" + Ui.t("Un file era rovinato in qualche punto: lì l'immagine resta ferma.") : "") : p.u.esito.startsWith("guasto:") ? p.u.esito.slice(7) : Ui.t("Non è rimasto niente a metà.") } }
                Row { id: az; spacing: 8; anchors.verticalCenter: parent.verticalCenter
                    Btn { visible: p.u.file !== ""; text: Ui.t("Cartella"); icon: "folder"; onClicked: p.win.mostraFile(p.u.file) }
                    Btn { visible: p.u.file !== ""; main: true; text: Ui.t("Guarda"); icon: "play"; onClicked: Mnt.mostra(p.u.file) }
                    Btn { visible: p.u.file === ""; main: true; text: Ui.t("Riprova"); onClicked: { Mnt.scordaUscita(); p.guarda(); } } } }
        }
    }
}
