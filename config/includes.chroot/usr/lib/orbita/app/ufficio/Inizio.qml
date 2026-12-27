import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// La pagina iniziale: il cielo dell'app con il suo oggetto, poi si parte da un modello oppure si riprende da dove si era
Item {
    id: h
    property var app
    signal sfoglia()
    readonly property var mod: Uff.modelli()
    readonly property var rec: Uff.recenti()
    readonly property var frasi: ({ scrivi: Ui.t("Lettere, relazioni, tesi. Si aprono anche in Word."), fogli: Ui.t("Conti, elenchi, grafici. Si aprono anche in Excel."), presenta: Ui.t("Idee da mostrare a tutti. Si aprono anche in PowerPoint.") })
    readonly property real rap: Uff.nome === "scrivi" ? 1.34 : Uff.nome === "fogli" ? 0.72 : 0.5625
    readonly property int colonne: Uff.nome === "scrivi" ? (width > 1000 ? 6 : 5) : (width > 1000 ? 5 : 3)
    readonly property real largo: Math.floor((col.width - (colonne - 1) * 22) / colonne)
    function quando(t) { const d = new Date(t * 1000), n = new Date(), g = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), k = Math.round((g(n) - g(d)) / 864e5); return k <= 0 ? Ui.t("Oggi") + ", " + Qt.formatTime(d, "HH:mm") : k === 1 ? Ui.t("Ieri") : Ui.data(d, "d MMM"); }
    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Ui.fam.v1 } GradientStop { position: 0.8; color: Ui.fam.v2 } } }
    Flickable {
        id: fl
        anchors.fill: parent; contentHeight: col.y + col.implicitHeight + 70; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Ui.alpha(Ui.ink, 0.22) } }

        Testata {
            id: cielo
            width: parent.width; height: Math.max(230, Math.min(290, h.height * 0.34)); giro: 0.78; raggio: height * 0.92; anello: 1.46; angolo: -2.2
            Column {
                x: col.x; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: -4; spacing: 8
                Text { text: h.app.nomi[Uff.nome]; color: "white"; font.family: Ui.display; font.pixelSize: 60; font.weight: Font.Bold }
                Text { text: h.frasi[Uff.nome]; color: Qt.rgba(1, 1, 1, 0.92); font.family: Ui.font; font.pixelSize: 16; font.weight: Font.DemiBold }
                Item { width: 1; height: 8 }
                Bianco { pieno: true; height: 42; radius: 14; text: Ui.t("Apri un file"); icon: "folder"; onClicked: h.sfoglia() }
            }
        }
        // l'oggetto esce un po' dal cielo
        Og {
            nome: "u-" + Uff.nome; width: cielo.height * 1.1; height: width; x: Math.min(cielo.width * 0.78 - width / 2, col.x + col.width - width); y: cielo.height * 0.08
            transform: Translate { id: su; y: 14 }
            NumberAnimation { target: su; property: "y"; from: 26; to: 0; duration: 620; easing.type: Easing.OutCubic; running: true }
        }

        Column {
            id: col
            width: Math.min(1180, h.width - 96); x: (h.width - width) / 2; y: cielo.height + 34; spacing: 36
            Rectangle { visible: !Uff.c_e; width: parent.width; height: 84; radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line
                Text { x: 24; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 48; wrapMode: Text.Wrap; text: Ui.t("Manca il motore dei documenti. Collega il computer a internet e fai gli aggiornamenti."); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold } }
            component Titolo: Text { color: Ui.ink; font.family: Ui.display; font.pixelSize: 22; font.weight: Font.Bold }
            component Foglio: Item {
                id: fo
                property string foto
                property string testo
                property string sotto
                property bool vuoto: false
                signal clicked(var m)
                width: h.largo; height: h.largo * h.rap + (sotto !== "" ? 54 : 38)
                Item {
                    id: carta
                    width: parent.width; height: width * h.rap; y: fm.containsMouse ? -6 : 0; Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                    Repeater { model: 11; Rectangle { required property int index; anchors.fill: parent; anchors.margins: -index * 1.7; anchors.topMargin: (fm.containsMouse ? 12 : 7) - index * 1.7; anchors.bottomMargin: (fm.containsMouse ? -12 : -7) - index * 1.7; radius: 14 + index * 1.7; color: Ui.dark ? Qt.rgba(0, 0, 0, 0.05) : Ui.alpha(Ui.fam.t1, 0.015) } }
                    Rectangle { anchors.fill: parent; radius: 14; color: "white"; visible: !fo.vuoto }
                    Image { visible: source != "" && status === Image.Ready; anchors.fill: parent; anchors.margins: 6; source: fo.foto; fillMode: Image.PreserveAspectCrop; verticalAlignment: Image.AlignTop; horizontalAlignment: Image.AlignLeft; mipmap: true; asynchronous: true }
                    Rectangle { visible: fo.vuoto; anchors.fill: parent; radius: 14; clip: true; gradient: Gradient { GradientStop { position: 0; color: Ui.fam.t2 } GradientStop { position: 1; color: Ui.fam.t1 } }
                        Rectangle { anchors.centerIn: parent; width: 58; height: 58; radius: 20; color: Qt.rgba(1, 1, 1, 0.18); scale: fm.containsMouse ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } } Ic { anchors.centerIn: parent; name: "plus"; size: 30; color: "white" } } }
                    Rectangle { anchors.fill: parent; radius: 14; color: "transparent"; border.width: 2.5; border.color: Ui.accent; opacity: fm.containsMouse && !fo.vuoto ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } }
                }
                Text { y: carta.height + 15; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: fo.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                Text { y: carta.height + 35; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: fo.sotto; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Medium }
                MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m => fo.clicked(m) }
            }
            Column {
                visible: Uff.c_e; width: parent.width; spacing: 18
                Titolo { text: Ui.t("Comincia") }
                Flow { width: parent.width; spacing: 22
                    Foglio { vuoto: true; testo: Ui.t("Vuoto"); sotto: ""; onClicked: h.app.apri("", true) }
                    Repeater { model: h.mod; Foglio { required property var modelData; foto: modelData.foto; testo: modelData.nome; sotto: ""; onClicked: h.app.apri(modelData.file, true) } } }
            }
            Column {
                visible: h.rec.length > 0; width: parent.width; spacing: 18
                Titolo { text: Ui.t("Riprendi") }
                Flow { width: parent.width; spacing: 22; Repeater { model: h.rec; Foglio { required property var modelData; foto: modelData.foto; testo: modelData.nome; sotto: h.quando(modelData.tempo) + " · " + modelData.dove; onClicked: h.app.apri(modelData.percorso, false) } } }
            }
        }
    }
}
