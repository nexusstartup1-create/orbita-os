import QtQuick
import "../ui"

// Cerca e sostituisci
Rectangle {
    id: c
    property var app
    property string esito: ""
    function fuoco() { q.input.forceActiveFocus(); q.input.selectAll(); }
    function va(indietro, modo) { if (q.text !== "") Uff.cerca(q.text, indietro, s.text, modo); }
    width: 372; height: 96; radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line; z: 20
    MouseArea { anchors.fill: parent; onWheel: {} }
    Field { id: q; x: 10; y: 10; width: 232; icon: "search"; hint: Ui.t("Cerca"); onAccepted: c.va(false, 0); onEscaped: { c.app.cerca = false; c.app.torna(); } onTextChanged: { c.esito = ""; tq.restart(); } }
    Timer { id: tq; interval: 260; onTriggered: c.va(false, 0) }
    Row { x: 248; y: 10; IconBtn { icon: "left"; onClicked: c.va(true, 0) } IconBtn { icon: "right"; onClicked: c.va(false, 0) } IconBtn { icon: "close"; onClicked: { c.app.cerca = false; c.app.torna(); } } }
    Field { id: s; x: 10; y: 51; width: 232; icon: "pencil"; hint: Ui.t("Sostituisci con"); onAccepted: c.va(false, 2); onEscaped: { c.app.cerca = false; c.app.torna(); } }
    Text { x: 254; y: 51; height: 36; verticalAlignment: Text.AlignVCenter; text: c.esito !== "" ? c.esito : Ui.t("Tutti"); color: c.esito !== "" ? Ui.muted : Ui.accent; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold; MouseArea { anchors.fill: parent; enabled: c.esito === ""; cursorShape: Qt.PointingHandCursor; onClicked: c.va(false, 3) } }
}
