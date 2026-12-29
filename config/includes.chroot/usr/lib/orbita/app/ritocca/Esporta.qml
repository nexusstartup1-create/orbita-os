import QtQuick
import "../ui"

// Esportare: tipo di file, qualità, misura. La foto nuova va accanto all'originale
Rectangle {
    id: e
    required property var foglio
    property string tipo: "jpg"
    property int qualita: 90
    property bool intera: true
    signal pronta(string tipo, int qualita, int largo)
    anchors.fill: parent; visible: false; z: 70; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    readonly property int largo: intera ? 0 : Math.max(1, Math.min(30000, parseInt(w.text) || 0))
    function apri() { intera = true; w.text = Math.round(foglio.imgWidth); visible = true; fuoco.forceActiveFocus(); }
    function vai() { visible = false; pronta(tipo, qualita, largo === Math.round(foglio.imgWidth) ? 0 : largo); }
    Accessible.role: Accessible.Dialog; Accessible.name: Ui.t("Esporta")
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    Item { id: fuoco; Keys.onEscapePressed: e.visible = false; Keys.onReturnPressed: e.vai() }
    Rectangle {
        anchors.centerIn: parent; width: Math.min(400, parent.width - 40); height: c.height + 44; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
        Column {
            id: c
            x: 22; y: 22; width: parent.width - 44; spacing: 14
            Row { spacing: 12
                Og { width: 46; height: 46; nome: "foto" }
                Column { anchors.verticalCenter: parent.verticalCenter
                    Text { text: Ui.t("Esporta la foto"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 19; font.weight: Font.Bold }
                    Text { text: Ui.t("L'originale resta com'è."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 } } }
            Scelte { valore: e.tipo; voci: [["jpg", "JPG"], ["png", "PNG"], ["webp", "WebP"]]; onScelta: v => e.tipo = v }
            Text { width: parent.width; wrapMode: Text.Wrap; text: e.tipo === "png" ? Ui.t("Non perde niente e tiene la trasparenza; il file è più grande.") : e.tipo === "jpg" ? Ui.t("Si apre ovunque. Dove è trasparente mette il bianco.") : Ui.t("Più leggero a parità di qualità, tiene la trasparenza; per i siti."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
            Regolo { visible: e.tipo !== "png"; width: parent.width; nome: Ui.t("Qualità"); da: 10; a: 100; base: 90; valore: e.qualita; onMossa: v => e.qualita = v; onLasciata: v => e.qualita = v }
            Row { spacing: 8
                Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Larghezza"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                Field { id: w; width: 90; hint: Ui.t("Larghezza"); input.validator: IntValidator { bottom: 1; top: 30000 } input.onTextEdited: e.intera = false; onAccepted: e.vai(); onEscaped: e.visible = false }
                Text { anchors.verticalCenter: parent.verticalCenter; text: "× " + Math.max(1, Math.round((parseInt(w.text) || 0) * e.foglio.imgHeight / Math.max(1, e.foglio.imgWidth))); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
            }
            Row { anchors.right: parent.right; spacing: 8
                Btn { text: Ui.t("Annulla"); onClicked: e.visible = false }
                Btn { text: Ui.t("Esporta"); main: true; icon: "download"; onClicked: e.vai() } }
        }
    }
}
