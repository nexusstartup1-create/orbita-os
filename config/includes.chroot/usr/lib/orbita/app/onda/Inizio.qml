import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// Si comincia registrando, aprendo un audio, da dove si era rimasti o da un modello
Rectangle {
    id: i
    color: Ui.bg; z: 60
    property var lavori: []
    property bool puoTornare: false
    signal apriFile()
    signal registra()
    function carica() { lavori = Ond.lavori(); }
    onVisibleChanged: if (visible) carica()
    Component.onCompleted: carica()
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: {} }
    readonly property var modelli: [["voce", Ui.t("Una voce"), Ui.t("Un appunto, una lettura, un messaggio"), "microfono", [Ui.t("Voce")]], ["podcast", Ui.t("Podcast a due"), Ui.t("Due voci, una per parte, e la musica sotto"), "cuffie", [Ui.t("Voce 1"), Ui.t("Voce 2"), Ui.t("Musica")]], ["canzone", Ui.t("Canzone"), Ui.t("Voce, due strumenti e una base"), "musica", [Ui.t("Voce"), Ui.t("Strumento 1"), Ui.t("Strumento 2"), Ui.t("Base musicale")]], ["vuoto", Ui.t("Vuoto"), Ui.t("Due tracce, poi fai tu"), "cartella-music", []]]
    component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
    Flickable {
        anchors.fill: parent; contentHeight: col.implicitHeight + 56; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Scorri {}
        Column {
            id: col
            width: Math.min(1080, i.width - 56); anchors.horizontalCenter: parent.horizontalCenter; y: 24; spacing: 26
            Scena { width: parent.width; height: 196; oggetto: "onda"; grande: 176; titolo: "Onda"; sotto: Ui.t("Registra, taglia e ripulisci la voce e la musica.")
                Item { width: 1; height: 10 }
                Row { spacing: 8
                    Btn { bianco: true; implicitHeight: Ui.hGrande; icon: "mic"; text: Ui.t("Registra"); onClicked: i.registra() }
                    Btn { bianco: true; implicitHeight: Ui.hGrande; icon: "open"; text: Ui.t("Apri un audio"); onClicked: i.apriFile() }
                    Btn { visible: i.puoTornare; bianco: true; implicitHeight: Ui.hGrande; text: Ui.t("Torna al nastro"); onClicked: Ond.schermataIniziale = false } } }
            Column { visible: i.lavori.length > 0; width: parent.width; spacing: 12
                Titolo { text: Ui.t("Riprendi") }
                Flow { width: parent.width; spacing: 14
                    Repeater { model: i.lavori.slice(0, 8)
                        Rectangle { id: la; required property var modelData; required property int index; width: (col.width - 42) / 4; height: 138; radius: Ui.rL; color: lma.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
                            Item { x: 16; y: 16; width: parent.width - 32; height: 56
                                Repeater { model: la.modelData.mini.length ? la.modelData.mini : 24
                                    Rectangle { required property var modelData; required property int index; readonly property int n: la.modelData.mini.length || 24; readonly property real v: la.modelData.mini.length ? modelData : 0; width: Math.max(2, parent.width / n - 2); height: Math.max(3, 56 * v); radius: width / 2; x: index * parent.width / n; y: (56 - height) / 2; color: ["#2B74EA", "#D9690B", "#14875A", "#6D4BE0"][la.index % 4] } } }
                            Text { x: 16; y: 84; width: parent.width - 32; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: la.modelData.nome || Ui.t("Senza titolo"); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
                            Text { x: 16; y: 106; width: parent.width - 32; elide: Text.ElideRight; text: win.dura(la.modelData.durata) + " · " + (la.modelData.bozza ? Ui.t("Non salvato") : Ui.data(new Date(la.modelData.quando * 1000), "d MMM")); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota }
                            Tasto { nome: Ui.t("Riprendi") + " " + (la.modelData.nome || Ui.t("Senza titolo")); onPremuto: Ond.apri(la.modelData.path) }
                            MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Ond.apri(la.modelData.path) }
                            IconBtn { anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 6; width: Ui.hMini; height: Ui.hMini; radius: height / 2; color: Ui.card; icon: "close"; visible: lma.containsMouse || hh.hovered; tip: la.modelData.bozza ? Ui.t("Elimina") : Ui.t("Togli dall'elenco"); onClicked: la.modelData.bozza ? win.chiedi(Ui.t("Eliminare questo lavoro?"), Ui.t("Quello che non hai salvato in un file, registrazioni comprese, non si potrà recuperare."), Ui.t("Elimina"), () => { Ond.scordalo(la.modelData.path); i.carica(); }) : (Ond.scordalo(la.modelData.path), i.carica()); HoverHandler { id: hh } } } } } }
            Column { width: parent.width; spacing: 12
                Titolo { text: Ui.t("Comincia da qui") }
                Row { spacing: 14
                    Repeater { model: i.modelli
                        Rectangle { id: mo; required property var modelData; width: (col.width - 42) / 4; height: 178; radius: Ui.rL; color: mma.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
                            Og { x: 14; y: 12; width: 84; height: 84; nome: mo.modelData[3]; su: mma.containsMouse }
                            Text { x: 16; y: 104; width: parent.width - 32; elide: Text.ElideRight; text: mo.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                            Text { x: 16; y: 128; width: parent.width - 28; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; text: mo.modelData[2]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota }
                            Tasto { nome: mo.modelData[1]; spiega: mo.modelData[2]; onPremuto: Ond.modello(mo.modelData[0], "", mo.modelData[4]) }
                            MouseArea { id: mma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Ond.modello(mo.modelData[0], "", mo.modelData[4]) } } } } }
        }
    }
}
