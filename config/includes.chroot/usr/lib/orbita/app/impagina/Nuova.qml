import QtQuick
import "../ui"

// Pagina bianca: misura, verso, colonne
Rectangle {
    id: n
    anchors.fill: parent; visible: false; z: 80; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    property var app
    property string f
    property real w: 210
    property real h: 297
    property bool fronte: false
    property int colonne: 1
    property real m: 15
    function apri(k) { f = k; const v = Imp.formati[k] || [210, 210]; w = v[0]; h = v[1]; fronte = false; colonne = 1; m = Math.min(15, Math.round(Math.min(w, h) * 0.08)); visible = true; crea.tasto.forceActiveFocus(); }
    function ok() { visible = false; Imp.nuovo(w, h, fronte, colonne, [m, m, m, m]); app.pronta(); }
    Accessible.role: Accessible.Dialog; Accessible.name: tit.text
    Keys.onEscapePressed: visible = false
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    Rectangle {
        anchors.centerIn: parent; width: 430; height: c.implicitHeight + 48; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
        Column {
            id: c
            x: 24; y: 24; width: parent.width - 48; spacing: 16
            Text { id: tit; text: n.app ? n.app.nomeFormato(n.f) : ""; color: Ui.ink; font.family: Ui.display; font.pixelSize: 24; font.weight: Font.Bold }
            Row { spacing: 20
                Item { width: 130; height: 130; Rectangle { readonly property real k: 122 / Math.max(n.w * (n.fronte ? 2 : 1), n.h); width: n.w * k * (n.fronte ? 2 : 1); height: n.h * k; anchors.centerIn: parent; color: Ui.dark ? "#DCE6F4" : "white"; border.width: 2; border.color: Ui.accent; radius: 3
                    Rectangle { visible: n.fronte; anchors.horizontalCenter: parent.horizontalCenter; width: 1; height: parent.height; color: Ui.accent }
                    Row { x: n.m * parent.k; y: x; spacing: 2; Repeater { model: n.colonne; Rectangle { width: Math.max(1, (n.w - 2 * n.m) * parent.parent.k / n.colonne - 2); height: Math.max(1, (n.h - 2 * n.m) * parent.parent.k); color: Ui.alpha("#1F7CF0", 0.14) } } } } }
                Column { spacing: 8
                    Numero { width: 214; nome: Ui.t("Largo"); valore: n.w; da: 10; a: 2000; onScelto: v => n.w = v }
                    Numero { width: 214; nome: Ui.t("Alto"); valore: n.h; da: 10; a: 2000; onScelto: v => n.h = v }
                    Numero { width: 214; nome: Ui.t("Margini"); valore: n.m; da: 0; a: Math.min(n.w, n.h) * 0.4; onScelto: v => n.m = v }
                    Numero { width: 214; nome: Ui.t("N° colonne"); unita: ""; cifre: 0; da: 1; a: 12; valore: n.colonne; onScelto: v => n.colonne = v } } }
            Item { property string title: Ui.t("Pagine affiancate"); property string sub: Ui.t("Per riviste e libretti: la prima pagina è la copertina"); width: parent.width; height: 40
                Text { y: 2; text: parent.title; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold } Text { y: 22; text: parent.sub; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
                Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; on: n.fronte; onToggled: v => n.fronte = v } }
            Row { anchors.right: parent.right; spacing: 8
                Btn { visible: n.w !== n.h; text: Ui.t("Gira la pagina"); icon: "rotate"; onClicked: { const x = n.w; n.w = n.h; n.h = x; } }
                Btn { text: Ui.t("Annulla"); onClicked: n.visible = false }
                Btn { id: crea; main: true; text: Ui.t("Crea"); onClicked: n.ok() } }
        }
    }
}
