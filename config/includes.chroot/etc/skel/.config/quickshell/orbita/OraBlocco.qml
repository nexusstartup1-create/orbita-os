import QtQuick
import "Blocco.js" as Blocco

// Data e ora della schermata di blocco, grandi quanto lo schermo le tiene. La disegnano la schermata vera (Lock.qml)
// e l'anteprima di Impostazioni, che la carica da qui: niente cose di Quickshell in questo file.
Item {
    id: ob
    property var scelte: Blocco.pulisci(null)
    property date adesso: new Date()
    property string giorno: ""
    property string fontUi: "Manrope"
    property bool gira: true                      // la luna
    readonly property var mis: Blocco.misure(width > 0 ? width : 1920, height > 0 ? height : 1080, scelte)
    readonly property var tipo: Blocco.CIFRE[scelte.cifre]
    readonly property real n: mis.u * mis.k       // tutto quello che cresce con l'orario
    // dove stanno le cifre, per chi le deve prendere con il mouse
    readonly property rect riquadro: Qt.rect(testata.x + riga.x, testata.y + riga.y, riga.width, riga.height)
    readonly property real margine: Math.round(width * 0.05)
    function meta(w) { return Math.floor((Math.floor(w) + 1) / 2); }      // al centro su punti interi, come le ancore: le scritte restano nitide

    Column {
        id: testata
        x: ob.scelte.posto === "sinistra" ? ob.margine : ob.scelte.posto === "destra" ? ob.width - width - ob.margine : ob.meta(ob.width) - ob.meta(width)
        y: ob.mis.su
        Text {
            visible: ob.scelte.data
            x: ob.scelte.posto === "sinistra" ? 6 * ob.n : ob.scelte.posto === "destra" ? parent.width - width - 6 * ob.n : ob.meta(parent.width) - ob.meta(width)
            text: ob.giorno; textFormat: Text.PlainText
            color: "#F4F7FC"; opacity: 0.86
            font.family: ob.fontUi; font.pixelSize: Math.max(1, ob.mis.data); font.weight: Font.Bold
        }
        Row {
            id: riga
            x: ob.scelte.posto === "sinistra" ? 0 : ob.scelte.posto === "destra" ? parent.width - width : ob.meta(parent.width) - ob.meta(width)
            layoutDirection: Qt.LeftToRight; spacing: 13 * ob.n
            Cifre { text: Qt.formatDateTime(ob.adesso, "HH") }
            Image {      // al posto dei due punti c'è la luna arancione
                visible: ob.scelte.luna
                width: 46 * ob.n; height: width; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: ob.tipo.giu * ob.n
                source: "img/mondo/lunetta.png"; sourceSize: ob.mis.k > 1.3 ? Qt.size(240, 240) : Qt.size(120, 120); smooth: true; mipmap: true
                NumberAnimation on rotation { from: 0; to: 360; duration: 40000; loops: Animation.Infinite; running: true; paused: !ob.gira }
            }
            Column {     // senza luna, due punti tondi
                visible: !ob.scelte.luna
                width: 46 * ob.n; spacing: 28 * ob.n; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: ob.tipo.giu * ob.n
                Repeater { model: 2; Rectangle { x: (46 * ob.n - width) / 2; width: (ob.scelte.cifre === "sottili" ? 14 : 22) * ob.n; height: width; radius: width / 2; color: "#F4F7FC" } }
            }
            Cifre { text: Qt.formatDateTime(ob.adesso, "mm"); color: Blocco.MINUTI[ob.scelte.colore] }
        }
    }

    component Cifre: Text { rightPadding: 6 * ob.n; color: "#F4F7FC"; font.family: ob.tipo.font; font.pixelSize: ob.mis.px; font.weight: ob.tipo.peso; font.letterSpacing: ob.tipo.spazio * ob.n; height: ob.mis.alta; verticalAlignment: Text.AlignVCenter
        renderType: ob.mis.px > 260 ? Text.CurveRendering : Text.QtRendering }      // da molto grandi, i contorni veri: altrimenti le curve si vedono a spigoli
}
