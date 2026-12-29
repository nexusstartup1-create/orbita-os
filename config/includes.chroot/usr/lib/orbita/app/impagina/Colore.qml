import QtQuick
import "../ui"

// Il colore si sceglie qui: tinta, quanto è vivo, quanto è scuro, oppure il codice.   apri(da, x, y, funzione)
Item {
    id: p
    anchors.fill: parent; visible: false; z: 95
    property real h: 0.6
    property real s: 0.8
    property real v: 0.9
    property var fn
    readonly property color ora: Qt.hsva(h, s, v, 1)
    function hex(c) { const f = x => ("0" + Math.round(x * 255).toString(16)).slice(-2); return ("#" + f(c.r) + f(c.g) + f(c.b)).toUpperCase(); }
    function metti(c) { const q = Qt.color(c); if (q.hsvHue >= 0) h = q.hsvHue; s = q.hsvSaturation; v = q.hsvValue; }
    function apri(da, x, y, f) { metti(da || "#1F7CF0"); fn = f; box.x = Math.max(8, Math.min(x, width - box.width - 8)); box.y = Math.max(8, Math.min(y, height - box.height - 8)); visible = true; cod.input.forceActiveFocus(); cod.input.selectAll(); }
    function ok() { visible = false; fn(hex(ora)); }
    MouseArea { anchors.fill: parent; onPressed: p.visible = false; onWheel: {} }
    Keys.onEscapePressed: visible = false
    Rectangle {
        id: box
        width: 268; height: 296; radius: 20; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Rectangle {
            id: q
            x: 14; y: 14; width: 240; height: 160; radius: 12
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "white" } GradientStop { position: 1; color: Qt.hsva(p.h, 1, 1, 1) } }
            Rectangle { anchors.fill: parent; radius: 12; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: "black" } } }
            Rectangle { x: p.s * q.width - 9; y: (1 - p.v) * q.height - 9; width: 18; height: 18; radius: 9; color: p.ora; border.width: 3; border.color: "white" }
            MouseArea { anchors.fill: parent; preventStealing: true; function f(m) { p.s = Math.max(0, Math.min(1, m.x / width)); p.v = 1 - Math.max(0, Math.min(1, m.y / height)); } onPressed: m => f(m); onPositionChanged: m => f(m) }
        }
        Rectangle {
            x: 14; y: 188; width: 240; height: 18; radius: 9
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF0000" } GradientStop { position: 0.167; color: "#FFFF00" } GradientStop { position: 0.333; color: "#00FF00" } GradientStop { position: 0.5; color: "#00FFFF" } GradientStop { position: 0.667; color: "#0000FF" } GradientStop { position: 0.833; color: "#FF00FF" } GradientStop { position: 1; color: "#FF0000" } }
            Rectangle { x: p.h * 240 - 10; y: -2; width: 22; height: 22; radius: 11; color: Qt.hsva(p.h, 1, 1, 1); border.width: 3; border.color: "white" }
            MouseArea { anchors.fill: parent; anchors.margins: -4; preventStealing: true; function f(m) { p.h = Math.max(0, Math.min(0.999, (m.x - 4) / 240)); } onPressed: m => f(m); onPositionChanged: m => f(m) }
        }
        Rectangle { x: 14; y: 224; width: 36; height: 36; radius: 12; color: p.ora; border.width: 1; border.color: Ui.line }
        Field { id: cod; x: 58; y: 224; width: 108; hint: Ui.t("Codice del colore"); text: p.hex(p.ora); onTextChanged: if (/^#[0-9a-fA-F]{6}$/.test(text) && text.toUpperCase() !== p.hex(p.ora)) p.metti(text); onAccepted: p.ok(); onEscaped: p.visible = false }
        Btn { x: 174; y: 224; width: 80; main: true; text: Ui.t("Usa"); onClicked: p.ok() }
    }
    onOraChanged: if (!cod.input.activeFocus || !/^#?[0-9a-fA-F]{0,5}$/.test(cod.text)) cod.text = hex(ora)
}
