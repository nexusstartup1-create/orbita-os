import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// Quello che si può mettere nel montaggio: i file portati dentro e i titoli
Rectangle {
    id: p
    property var win
    property string pagina: "file"
    color: Ui.side
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Ui.line }
    Row { x: 14; y: 12; spacing: 6
        Repeater { model: [["file", Ui.t("File"), "film"], ["titoli", Ui.t("Titoli"), "text"]]
            Rectangle { id: li; required property var modelData; readonly property bool on: p.pagina === modelData[0]; width: lr.implicitWidth + 26; height: 34; radius: 12; color: on ? Ui.accent : lm.containsMouse ? Ui.hover : "transparent"
                Row { id: lr; anchors.centerIn: parent; spacing: 7; Ic { name: li.modelData[2]; size: 16; color: li.on ? "white" : Ui.ink; anchors.verticalCenter: parent.verticalCenter } Text { text: li.modelData[1]; color: li.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter } }
                Tasto { ruolo: Accessible.PageTab; nome: li.modelData[1]; acceso: li.on; onPremuto: p.pagina = li.modelData[0] }
                MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.pagina = li.modelData[0] } } } }
    IconBtn { anchors.right: parent.right; anchors.rightMargin: 12; y: 11; icon: "plus"; tip: Ui.t("Porta dentro dei file"); onClicked: p.win.scegliFile(false) }

    Flickable {
        visible: p.pagina === "file"; clip: true; boundsBehavior: Flickable.StopAtBounds
        anchors.fill: parent; anchors.topMargin: 56; anchors.rightMargin: 1; contentHeight: gr.height + 20
        C.ScrollBar.vertical: C.ScrollBar {}
        Column {
            visible: Mnt.materiali.length === 0; y: 18; x: 18; width: parent.width - 36; spacing: 12
            Og { nome: "rullo"; width: 92; height: 92; anchors.horizontalCenter: parent.horizontalCenter }
            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Lascia cadere qui video, foto e musica"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold }
            Btn { anchors.horizontalCenter: parent.horizontalCenter; main: true; icon: "folder"; text: Ui.t("Scegli i file"); onClicked: p.win.scegliFile(true) }
        }
        Grid {
            id: gr
            x: 14; width: parent.width - 28; columns: Math.max(2, Math.floor(width / 116)); spacing: 10
            Repeater { model: Mnt.materiali.length        // il numero e non l'elenco: se no a ogni miniatura pronta i riquadri rinascono e chi sta trascinando perde la presa
                Item {
                    id: m
                    required property int index
                    readonly property var modelData: Mnt.materiali[index] || ({ id: "", nome: "", tipo: "foto", dove: "", min: 0, dur: 0, leggera: -1, usato: false, manca: false })
                    readonly property real lato: (gr.width - gr.spacing * (gr.columns - 1)) / gr.columns
                    width: lato; height: lato * 0.6 + 34
                    Rectangle { id: q; width: parent.width; height: m.lato * 0.6; radius: 12; color: m.modelData.tipo === "audio" ? p.win.tinte.audio : "#101828"; clip: true
                        Image { anchors.fill: parent; visible: m.modelData.tipo !== "audio" && !m.modelData.manca; source: m.modelData.min > 0 && m.modelData.dove !== "" ? m.modelData.dove + "/m00.jpg" : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                        Ic { visible: m.modelData.tipo === "audio" || m.modelData.manca; anchors.centerIn: parent; name: m.modelData.manca ? "search" : "music"; size: 26; color: "white" }
                        Tondo { raggio: 12; sfondo: Ui.side }
                        Rectangle { visible: m.modelData.tipo !== "foto"; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; width: du.implicitWidth + 12; height: 19; radius: 7; color: "#CC101828"; Text { id: du; anchors.centerIn: parent; text: m.modelData.manca ? Ui.t("Non c'è più") : p.win.durataBreve(m.modelData.dur); color: "white"; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.Bold } }
                        Rectangle { visible: m.modelData.usato; x: 7; y: 7; width: 18; height: 18; radius: 9; color: Ui.accent; Ic { anchors.centerIn: parent; name: "check"; size: 11; color: "white" } }
                        // copia leggera in preparazione
                        Rectangle { visible: m.modelData.leggera >= 0 && m.modelData.leggera < 1; x: 8; anchors.bottom: parent.bottom; anchors.bottomMargin: 9; width: parent.width * 0.42; height: 5; radius: 3; color: "#66FFFFFF"; Rectangle { height: 5; radius: 3; width: parent.width * m.modelData.leggera; color: "white" } }
                    }
                    Rectangle { anchors.fill: q; radius: 12; color: "transparent"; border.width: 2; border.color: Ui.accent; visible: mm.containsMouse }
                    Text { y: m.lato * 0.6 + 6; width: parent.width; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: m.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Medium }
                    Tasto { anchors.margins: -3; radius: 14; nome: m.modelData.nome; spiega: Ui.t("Invio lo mette nel montaggio"); onPremuto: Mnt.aggiungi(m.modelData.id, "", -1) }
                    MouseArea {
                        id: mm
                        property point da
                        anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: true; cursorShape: Qt.PointingHandCursor
                        onPressed: e => da = Qt.point(e.x, e.y)
                        onPositionChanged: e => { if (!(e.buttons & Qt.LeftButton)) return; if (!p.win.porto && Math.hypot(e.x - da.x, e.y - da.y) > 6) p.win.porto = m.modelData; if (p.win.porto) { const q = mapToItem(p.win.contentItem, e.x, e.y); p.win.portoX = q.x; p.win.portoY = q.y; } }
                        onReleased: e => { if (p.win.porto) p.win.posaPorto(); }
                        onCanceled: p.win.porto = null
                        onDoubleClicked: Mnt.aggiungi(m.modelData.id, "", -1)
                        onClicked: e => { if (e.button === Qt.RightButton) { const q = mapToItem(p.win.contentItem, e.x, e.y); p.win.menu.show(q.x, q.y, [[Ui.t("Metti in fondo al montaggio"), "plus", () => Mnt.aggiungi(m.modelData.id, "", -1)], [Ui.t("Metti alla testina"), "down", () => Mnt.aggiungi(m.modelData.id, "", Mnt.ora)], [Ui.t("Mostra nella cartella"), "folder", () => p.win.mostraFile(m.modelData.path)], null, [Ui.t("Togli dal montaggio"), "trash", () => m.modelData.usato ? p.win.ask.show(Ui.t("Togliere «%1»?", m.modelData.nome), Ui.t("Spariscono anche i pezzi che lo usano. Il file resta dov'è."), Ui.t("Togli"), null, () => Mnt.togliMateriale(m.modelData.id), true) : Mnt.togliMateriale(m.modelData.id), true]]); } }
                    }
                } }
        }
    }

    Flickable {
        visible: p.pagina === "titoli"; clip: true; boundsBehavior: Flickable.StopAtBounds
        anchors.fill: parent; anchors.topMargin: 56; anchors.rightMargin: 1; contentHeight: tc.height + 20
        Column { id: tc; x: 14; width: parent.width - 28; spacing: 10
            Repeater { model: p.win.stili
                Rectangle {
                    id: ti
                    required property var modelData
                    width: tc.width; height: 78; radius: 14; color: "#22304A"; border.width: tm.containsMouse ? 2 : 0; border.color: Ui.accent
                    Loader { anchors.centerIn: parent; sourceComponent: ({ "grande": st1, "etichetta": st2, "sottotitolo": st3, "due-righe": st4, "macchina": st5 })[ti.modelData[0]] }
                    Tasto { nome: ti.modelData[1]; onPremuto: Mnt.titolo(ti.modelData[0], Mnt.ora) }
                    MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Mnt.titolo(ti.modelData[0], Mnt.ora) }
                } }
            Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Un clic lo mette dove sta la testina."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
        }
    }
    Component { id: st1; Text { text: Ui.t("Titolo grande"); color: "white"; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold } }
    Component { id: st2; Rectangle { width: e2.implicitWidth + 28; height: 32; radius: 16; color: "white"; Text { id: e2; anchors.centerIn: parent; text: Ui.t("Etichetta"); color: "#101828"; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.ExtraBold } } }
    Component { id: st3; Rectangle { width: e3.implicitWidth + 20; height: 28; radius: 7; color: "#101828"; Text { id: e3; anchors.centerIn: parent; text: Ui.t("Sottotitolo"); color: "white"; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold } } }
    Component { id: st4; Row { spacing: 9; Rectangle { width: 4; height: 42; color: "white" } Column { Text { text: Ui.t("Nome"); color: "white"; font.family: Ui.display; font.pixelSize: 20; font.weight: Font.Bold } Text { text: Ui.t("Chi è"); color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold } } } }
    Component { id: st5; Rectangle { width: e5.implicitWidth + 20; height: 30; radius: 7; color: "#101828"; Text { id: e5; anchors.centerIn: parent; text: Ui.t("A macchina"); color: "white"; font.family: Ui.mono; font.pixelSize: 14; font.weight: Font.DemiBold } } }
}
