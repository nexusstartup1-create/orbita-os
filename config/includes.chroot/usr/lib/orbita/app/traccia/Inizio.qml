import QtQuick
import Orbita.Traccia 1.0
import "../ui"

// Si comincia da un modello, da una misura o da dove si era rimasti
Rectangle {
    id: i
    color: Ui.bg; z: 60
    property var lavori: []
    property bool puoTornare: false
    function carica() { lavori = Tra.lavori(); }
    onVisibleChanged: if (visible) carica()
    Component.onCompleted: carica()
    signal apriFile()
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: {} }
    readonly property var modelli: [["marchio", Ui.t("Marchio")], ["icona", Ui.t("Icona")], ["volantino", Ui.t("Volantino")], ["biglietto", Ui.t("Biglietto da visita")], ["post", Ui.t("Immagine quadrata")], ["etichetta", Ui.t("Etichetta")]]
    readonly property var vuoti: [[Ui.t("Quadrato"), "1080 × 1080", 1080, 1080, "px"], [Ui.t("Foglio A4"), "210 × 297 mm", 793.7008, 1122.5197, "mm"], [Ui.t("Foglio A5"), "148 × 210 mm", 559.3701, 793.7008, "mm"], [Ui.t("Icona"), "512 × 512", 512, 512, "px"], [Ui.t("Schermo"), "1920 × 1080", 1920, 1080, "px"]]
    component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: 19; font.weight: Font.Bold }
    Flickable {
        anchors.fill: parent; contentHeight: col.implicitHeight + 60; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            width: Math.min(1120, i.width - 56); anchors.horizontalCenter: parent.horizontalCenter; y: 24; spacing: 22
            Scena { width: parent.width; height: 176; oggetto: "tavolozza"; grande: 160; titolo: Ui.t("Traccia"); sotto: Ui.t("Marchi, icone e volantini che restano nitidi a ogni misura.")
                Item { width: 1; height: 8 }
                Row { spacing: 8; Btn { bianco: true; implicitHeight: 40; icon: "open"; text: Ui.t("Apri un SVG"); onClicked: i.apriFile() } Btn { visible: i.puoTornare; bianco: true; implicitHeight: 40; text: Ui.t("Torna al disegno"); onClicked: Tra.schermataIniziale = false } } }
            // da riprendere
            Column { visible: i.lavori.length > 0; width: parent.width; spacing: 12
                Titolo { text: Ui.t("Riprendi") }
                Flow { width: parent.width; spacing: 14
                    Repeater { model: i.lavori.slice(0, 10)
                        Item { id: la; required property var modelData; width: (col.width - 56) / 5; height: width * 0.72 + 44
                            Rectangle { id: qf; width: parent.width; height: parent.height - 44; radius: 18; color: Ui.dark ? "#10151E" : "#DDE5F0"; border.width: 1; border.color: lma.containsMouse ? Ui.accent : Ui.line
                                Image { anchors.fill: parent; anchors.margins: 12; source: la.modelData.foto ? "file://" + la.modelData.foto.split("/").map(encodeURIComponent).join("/") : ""; fillMode: Image.PreserveAspectFit; mipmap: true; asynchronous: true; cache: false }
                                Ic { visible: !la.modelData.foto; anchors.centerIn: parent; name: "img"; size: 34; color: Ui.subtle } }
                            Text { anchors.top: qf.bottom; anchors.topMargin: 7; x: 4; width: parent.width - 8; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: la.modelData.nome || Ui.t("Senza titolo"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                            Text { anchors.top: qf.bottom; anchors.topMargin: 25; x: 4; text: (la.modelData.bozza ? Ui.t("Non salvato") + " · " : "") + Ui.data(new Date(la.modelData.quando * 1000), "d MMM"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                            Tasto { radius: 18; nome: Ui.t("Riprendi") + " " + (la.modelData.nome || Ui.t("Senza titolo")); onPremuto: Tra.apri(la.modelData.path) }
                            MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Tra.apri(la.modelData.path) }
                            IconBtn { anchors.right: qf.right; anchors.top: qf.top; anchors.margins: 6; width: 28; height: 28; radius: 14; color: Ui.card; icon: "close"; visible: lma.containsMouse || hh.hovered; tip: Ui.t("Togli dall'elenco"); onClicked: la.modelData.bozza ? win.chiedi(Ui.t("Buttare questa bozza?"), Ui.t("Quello che non hai salvato in un file non si potrà recuperare."), Ui.t("Butta"), () => { Tra.scordalo(la.modelData.path); i.carica(); }) : (Tra.scordalo(la.modelData.path), i.carica()); HoverHandler { id: hh } } } } } }
            // modelli
            Column { width: parent.width; spacing: 12
                Titolo { text: Ui.t("Parti da un modello") }
                Row { id: ri; spacing: 16; readonly property real tot: 1 + 1 + 0.7047 + 1.545 + 1 + 1.4; readonly property real alt: Math.floor((col.width - 5 * 16) / tot)
                    Repeater { model: i.modelli
                        Item { id: mm; required property var modelData; width: ri.alt * mi.proporzione; height: ri.alt + 30
                            Rectangle { z: 1; width: parent.width + 4; height: ri.alt + 4; x: -2; y: -2; radius: 16; color: "transparent"; border.width: mma.containsMouse || mta.activeFocus ? 3 : 0; border.color: Ui.accent }
                            Miniatura { id: mi; width: parent.width; height: ri.alt; modello: mm.modelData[0] }
                            Text { y: ri.alt + 9; x: 2; width: parent.width; elide: Text.ElideRight; text: mm.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                            Tasto { id: mta; radius: 14; nome: Ui.t("Modello") + ", " + mm.modelData[1]; onPremuto: Tra.modello(mm.modelData[0], mm.modelData[1]) }
                            MouseArea { id: mma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Tra.modello(mm.modelData[0], mm.modelData[1]) } } } } }
            // vuoti
            Column { width: parent.width; spacing: 12
            Titolo { text: Ui.t("Comincia da un foglio vuoto") }
            Flow { width: parent.width; spacing: 10
                Repeater { model: i.vuoti
                    Rectangle { id: vu; required property var modelData; width: (col.width - 40) / 5; height: 78; radius: 18; color: vma.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
                        Rectangle { id: fo; readonly property real k: 40 / Math.max(vu.modelData[2], vu.modelData[3]); x: 16 + (40 - width) / 2; anchors.verticalCenter: parent.verticalCenter; width: vu.modelData[2] * k; height: vu.modelData[3] * k; radius: 5; color: Ui.alpha(Ui.accent, 0.14); border.width: 2; border.color: Ui.accent; Ic { anchors.centerIn: parent; name: "plus"; size: 13; color: Ui.accent } }
                        Column { x: 68; width: parent.width - 74; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                            Text { width: parent.width; elide: Text.ElideRight; text: vu.modelData[0]; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold } Text { width: parent.width; elide: Text.ElideRight; text: vu.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } }
                        Tasto { nome: Ui.t("Disegno vuoto") + ", " + vu.modelData[0]; onPremuto: Tra.nuovo(vu.modelData[2], vu.modelData[3], vu.modelData[4]) }
                        MouseArea { id: vma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Tra.nuovo(vu.modelData[2], vu.modelData[3], vu.modelData[4]) } } } } }
        }
    }
}
