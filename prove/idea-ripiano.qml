// PROPOSTA, non collegata a niente: File si apre su dei ripiani, come una libreria vera.
// Ogni ripiano è un colore pieno, gli oggetti 3D ci stanno appoggiati sopra e più file ci sono più l'oggetto è grande.
import QtQuick
import "../config/includes.chroot/usr/lib/orbita/app/ui"
Window {
    id: win
    width: 1180; height: 760; visible: true; color: Ui.bg; title: "Ripiano"
    readonly property var piani: [
        { scritta: "white", tinta: Ui.dark ? "#123C8F" : "#1F5FE0", cose: [["cartella-doc", "Documenti", "214 file", 1.0], ["cartella-img", "Immagini", "1.302 file", 1.16], ["cartella-music", "Musica", "48 file", 0.86], ["cartella-video", "Video", "12 file", 0.78]] },
        { scritta: Ui.dark ? "white" : "#2A1400", tinta: Ui.dark ? "#A84C08" : "#F58A1F", cose: [["u-scrivi", "Lettera al Comune", "Ieri", 0.82], ["u-fogli", "Spese di casa", "Lunedì", 0.82], ["u-presenta", "Viaggio a Lisbona", "3 marzo", 0.82], ["f-pdf", "Bolletta", "1 marzo", 0.82], ["foto", "Lago", "28 febbraio", 0.82]] }]
    Text { id: tit; x: 44; y: 32; text: "I tuoi file"; color: Ui.ink; font.family: Ui.display; font.pixelSize: 40; font.weight: Font.Bold }
    Field { anchors.right: parent.right; anchors.rightMargin: 44; y: 36; width: 300; implicitHeight: Ui.hGrande; hint: "Cerca" }
    Column {
        x: 44; y: 112; width: win.width - 88; spacing: 30
        Repeater {
            model: win.piani
            Item {
                id: p
                required property var modelData
                width: parent.width; height: (win.height - 172) / 2
                Rectangle { y: parent.height * 0.36; width: parent.width; height: parent.height - y; radius: Ui.rFinestra; color: p.modelData.tinta }
                Row {
                    x: 26; width: parent.width - 52; height: parent.height
                    Repeater {
                        model: p.modelData.cose
                        Item {
                            id: c
                            required property var modelData
                            width: parent.width / p.modelData.cose.length; height: parent.height
                            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 92; width: og.width * 0.66; height: 12; radius: height / 2; color: Qt.rgba(0, 0, 0, 0.2) }
                            Og { id: og; nome: c.modelData[0]; su: sopra.hovered; width: Math.min(190, p.height * 0.66) * c.modelData[3]; height: width; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 84 - height }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 66; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: c.modelData[1]; color: p.modelData.scritta; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 40; text: c.modelData[2]; color: p.modelData.scritta; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
                            HoverHandler { id: sopra; cursorShape: Qt.PointingHandCursor }
                        }
                    }
                }
            }
        }
    }
}
