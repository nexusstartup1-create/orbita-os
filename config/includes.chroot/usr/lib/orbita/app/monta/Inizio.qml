import QtQuick
import "../ui"

// La prima schermata: un montaggio nuovo, o uno di quelli già cominciati
Rectangle {
    id: p
    property var win
    property var recenti: []
    color: Ui.bg
    onVisibleChanged: if (visible) recenti = Mnt.recenti()
    Component.onCompleted: recenti = Mnt.recenti()
    MouseArea { anchors.fill: parent }
    Flickable {
        anchors.fill: parent; contentHeight: col.height + 80; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            y: Math.max(28, (p.height - height) / 2 - 20); width: Math.min(860, parent.width - 64); anchors.horizontalCenter: parent.horizontalCenter; spacing: 26
            Rectangle {
                width: parent.width; height: 208; radius: 28; color: Ui.accent
                Og { id: og; anchors.right: parent.right; anchors.rightMargin: 34; anchors.verticalCenter: parent.verticalCenter; width: Math.min(190, parent.width * 0.26); height: width; nome: "monta"; su: ma.containsMouse }
                Column { x: 36; anchors.verticalCenter: parent.verticalCenter; width: og.x - 56; spacing: 8
                    Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Monta un video"); color: "white"; font.family: Ui.display; font.pixelSize: 34; font.weight: Font.Bold }
                    Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Trascina qui video, foto e musica, oppure comincia da una pagina vuota."); color: "white"; font.family: Ui.font; font.pixelSize: 15 }
                    Row { topPadding: 10; spacing: 10
                        Btn { bianco: true; icon: "plus"; text: Ui.t("Nuovo montaggio"); onClicked: Mnt.nuovo() }
                        Btn { bianco: true; icon: "folder"; text: Ui.t("Apri…"); onClicked: p.win.scegliProgetto() } } }
                MouseArea { id: ma; anchors.fill: og; hoverEnabled: true; onClicked: Mnt.nuovo() }
            }
            Text { visible: p.recenti.length > 0; text: Ui.t("Di recente"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 19; font.weight: Font.Bold }
            Grid {
                id: g
                columns: Math.max(1, Math.floor((width + 16) / 212)); width: parent.width; spacing: 16; visible: p.recenti.length > 0
                Repeater { model: p.recenti
                    Rectangle {
                        id: r
                        required property var modelData
                        width: (g.width - 16 * (g.columns - 1)) / g.columns; height: width * 0.56 + 58; radius: 18; color: rm.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: Ui.line
                        Rectangle { x: 8; y: 8; width: parent.width - 16; height: parent.width * 0.56 - 8; color: "#101828"; radius: 12; clip: true
                            Image { anchors.fill: parent; source: r.modelData.img; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                            Ic { visible: r.modelData.img === ""; anchors.centerIn: parent; name: "film"; size: 30; color: "#8FA3C4" }
                            Tondo { raggio: 12; sfondo: r.color } }
                        Text { x: 14; y: parent.height - 46; width: parent.width - 28; elide: Text.ElideRight; textFormat: Text.PlainText; text: r.modelData.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
                        Text { x: 14; y: parent.height - 25; width: parent.width - 28; elide: Text.ElideRight; text: p.win.durataBreve(r.modelData.dur) + "  ·  " + Ui.data(new Date(r.modelData.quando * 1000), "d MMMM"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                        Tasto { nome: r.modelData.nome; onPremuto: Mnt.apri(r.modelData.path) }
                        MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Mnt.apri(r.modelData.path) }
                    } }
            }
        }
    }
}
