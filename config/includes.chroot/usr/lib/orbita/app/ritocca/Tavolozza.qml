import QtQuick
import "../ui"

// Un colore qualsiasi: tinta sotto, chiarezza e forza nel quadrato, il codice, e la pipetta che lo prende dalla foto
Item {
    id: t
    anchors.fill: parent; visible: false; z: 80
    property var dopo
    property real h: 0
    property real s: 1
    property real v: 1
    readonly property color ora: Qt.hsva(h, s, v, 1)
    signal pipetta(var fn)
    function apri(x, y, c, fn) { h = Math.max(0, c.hsvHue); s = c.hsvSaturation; v = c.hsvValue; dopo = fn; q.x = Math.max(10, Math.min(width - q.width - 10, x - q.width / 2)); q.y = Math.max(10, y - q.height - 12); visible = true; cod.text = String(ora).toUpperCase(); q.forceActiveFocus(); }
    function dai() { cod.text = String(ora).toUpperCase(); dopo(ora); }
    MouseArea { anchors.fill: parent; onPressed: t.visible = false; onWheel: {} }
    Rectangle {
        id: q
        width: 232; height: 236; radius: 20; color: Ui.card; border.width: 1; border.color: Ui.line
        Keys.onEscapePressed: t.visible = false
        MouseArea { anchors.fill: parent }
        Rectangle {
            id: sv
            x: 14; y: 14; width: 204; height: 124; radius: 10; color: Qt.hsva(t.h, 1, 1, 1)
            Rectangle { anchors.fill: parent; radius: 10; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FFFFFFFF" } GradientStop { position: 1; color: "#00FFFFFF" } } }
            Rectangle { anchors.fill: parent; radius: 10; gradient: Gradient { GradientStop { position: 0; color: "#00000000" } GradientStop { position: 1; color: "#FF000000" } } }
            Rectangle { x: t.s * parent.width - 8; y: (1 - t.v) * parent.height - 8; width: 16; height: 16; radius: 8; color: t.ora; border.width: 2.5; border.color: "white" }
            MouseArea { anchors.fill: parent; preventStealing: true; function vai(m) { t.s = Math.max(0, Math.min(1, m.x / width)); t.v = 1 - Math.max(0, Math.min(1, m.y / height)); t.dai(); } onPressed: m => vai(m); onPositionChanged: m => vai(m) }
        }
        Rectangle {
            x: 14; y: 152; width: 204; height: 16; radius: 8
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF0000" } GradientStop { position: 0.167; color: "#FFFF00" } GradientStop { position: 0.333; color: "#00FF00" } GradientStop { position: 0.5; color: "#00FFFF" } GradientStop { position: 0.667; color: "#0000FF" } GradientStop { position: 0.833; color: "#FF00FF" } GradientStop { position: 1; color: "#FF0000" } }
            Rectangle { x: t.h * (parent.width - 16); width: 16; height: 16; radius: 8; color: Qt.hsva(t.h, 1, 1, 1); border.width: 2.5; border.color: "white" }
            MouseArea { anchors.fill: parent; anchors.margins: -4; preventStealing: true; function vai(m) { t.h = Math.max(0, Math.min(0.999, (m.x - 4) / (width - 8))); t.dai(); } onPressed: m => vai(m); onPositionChanged: m => vai(m) }
        }
        Field { id: cod; x: 14; y: 184; width: 152; hint: "#FF7A1A"; onAccepted: { if (/^#?[0-9a-fA-F]{6}$/.test(text.trim())) { const c = Qt.color("#" + text.trim().replace("#", "")); t.h = Math.max(0, c.hsvHue); t.s = c.hsvSaturation; t.v = c.hsvValue; t.dai(); } else cod.text = String(t.ora).toUpperCase(); } onEscaped: t.visible = false }
        Attrezzo { x: 180; y: 184; icona: "contagocce"; nome: Ui.t("Prendi un colore dalla foto"); onClicked: { t.visible = false; t.pipetta(t.dopo); } }
    }
}
