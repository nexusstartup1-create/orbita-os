import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// La pagina iniziale: un modello, una pagina bianca della misura giusta, oppure quello che si stava facendo
Item {
    id: h
    property var app
    property var rec: []
    readonly property int colonne: Math.max(3, Math.min(5, Math.floor(col.width / 176)))
    readonly property real largo: Math.floor((col.width - (colonne - 1) * 22) / colonne)
    function quando(t) { const d = new Date(t * 1000), n = new Date(), g = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), k = Math.round((g(n) - g(d)) / 864e5); return k <= 0 ? Ui.t("Oggi") + ", " + Qt.formatTime(d, "HH:mm") : k === 1 ? Ui.t("Ieri") : Ui.data(d, "d MMM"); }
    Component.onCompleted: Imp.recenti()
    onVisibleChanged: if (visible) Imp.recenti()
    Connections { target: Imp; function onRecentiPronti(l) { h.rec = l; } }
    Rectangle { anchors.fill: parent; color: Ui.bg }
    Flickable {
        id: fl
        anchors.fill: parent; contentHeight: col.y + col.implicitHeight + 60; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }
        Cielo {
            id: cielo
            x: 10; y: 10; width: parent.width - 20; height: Math.max(196, Math.min(240, h.height * 0.3)); radius: 24
            Column {
                x: col.x - 10; anchors.verticalCenter: parent.verticalCenter; spacing: 6; width: parent.width * 0.58
                Text { text: Ui.t("Impagina"); color: "white"; font.family: Ui.display; font.pixelSize: 54; font.weight: Font.Bold }
                Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Volantini, locandine, riviste, menu e biglietti, pronti da stampare."); color: "white"; font.family: Ui.font; font.pixelSize: 16; font.weight: Font.DemiBold }
                Item { width: 1; height: 8 }
                Btn { bianco: true; implicitHeight: 40; icon: "folder"; text: Ui.t("Apri un documento"); onClicked: h.app.sfoglia() }
            }
        }
        Og { nome: "impagina"; width: cielo.height * 1.02; height: width; x: Math.min(cielo.width * 0.8 - width / 2, col.x + col.width - width); y: cielo.height * 0.1 }

        Column {
            id: col
            width: Math.min(1100, h.width - 72); x: (h.width - width) / 2; y: cielo.height + 36; spacing: 32
            component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: 21; font.weight: Font.Bold; Accessible.role: Accessible.Heading; Accessible.name: text }
            component Carta: Item {
                id: ca
                property string foto
                property string testo
                property string sotto: ""
                property real alta: h.largo * 1.16
                signal clicked()
                width: h.largo; height: alta + (sotto !== "" ? 50 : 32)
                Rectangle { width: parent.width; height: ca.alta; radius: 18; color: cm.containsMouse ? Ui.hover : Ui.side; border.width: 1; border.color: Ui.line
                    Item { anchors.fill: parent; anchors.margins: 14
                        Image { id: im; anchors.centerIn: parent; anchors.verticalCenterOffset: cm.containsMouse ? -3 : 0; Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
                            readonly property real k: Math.min(parent.width / Math.max(1, implicitWidth), parent.height / Math.max(1, implicitHeight)); width: implicitWidth * k; height: implicitHeight * k; source: ca.foto; mipmap: true; asynchronous: true
                            Rectangle { z: -1; anchors.fill: parent; anchors.margins: -1; anchors.topMargin: 3; anchors.bottomMargin: -4; radius: 3; color: Qt.rgba(0, 0.05, 0.18, 0.16); visible: im.status === Image.Ready } }
                        Og { visible: ca.foto === ""; anchors.centerIn: parent; width: 84; height: 84; nome: "impagina" } }
                    Tasto { nome: ca.testo; spiega: ca.sotto; onPremuto: ca.clicked() } }
                Text { y: ca.alta + 9; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: ca.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                Text { y: ca.alta + 29; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: ca.sotto; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ca.clicked() }
            }
            Column { width: parent.width; spacing: 14; visible: h.rec.length > 0 && !fl.primaVolta
                Titolo { text: Ui.t("Riprendi") }
                Flow { width: parent.width; spacing: 22; Repeater { model: h.rec.slice(0, h.colonne); Carta { required property var modelData; foto: modelData.foto; testo: modelData.nome; sotto: h.quando(modelData.tempo); onClicked: h.app.apri(modelData.percorso) } } } }
            Column { width: parent.width; spacing: 14
                Titolo { text: Ui.t("Comincia da un modello") }
                Flow { width: parent.width; spacing: 22; Repeater { model: Imp.modelli; Carta { required property var modelData; foto: modelData.foto; testo: modelData.nome; onClicked: h.app.modello(modelData.id) } } } }
            Column { width: parent.width; spacing: 14
                Titolo { text: Ui.t("Oppure da una pagina bianca") }
                Flow { width: parent.width; spacing: 12
                    Repeater { model: h.app.formati
                        Rectangle {
                            id: fo
                            required property string modelData
                            readonly property var m: Imp.formati[modelData] || [210, 260]
                            width: 128; height: 128; radius: 18; color: fm.containsMouse ? Ui.hover : Ui.side; border.width: 1; border.color: Ui.line
                            Rectangle { readonly property real k: 50 / Math.max(fo.m[0], fo.m[1]); width: fo.m[0] * k; height: fo.m[1] * k; anchors.horizontalCenter: parent.horizontalCenter; y: 16 + (50 - height) / 2; radius: 4; color: fo.modelData === "misura" ? "transparent" : Ui.dark ? "#DCE6F4" : "white"; border.width: 2; border.color: Ui.accent; Ic { visible: fo.modelData === "misura"; anchors.centerIn: parent; name: "plus"; size: 18; color: Ui.accent } }
                            Text { y: 78; width: parent.width - 12; x: 6; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: h.app.nomeFormato(fo.modelData); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                            Text { y: 98; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: fo.modelData === "misura" ? Ui.t("La scegli tu") : fo.m[0] + " × " + fo.m[1] + " mm"; color: Ui.muted; font.family: Ui.font; font.pixelSize: 11 }
                            Tasto { nome: h.app.nomeFormato(fo.modelData); onPremuto: h.app.bianca(fo.modelData) }
                            MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: h.app.bianca(fo.modelData) } } } } }
        }
        readonly property bool primaVolta: false
    }
}
