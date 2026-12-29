import QtQuick

// Interruttore. Non cambia da solo: chi lo usa aggiorna "on" quando la scelta è arrivata davvero
Rectangle {
    id: t
    property bool on: false
    signal toggled(bool want)
    property string nome: riga("title")          // dentro una riga di impostazioni si chiama come la riga
    function riga(k) { for (let o = parent; o; o = o.parent) if (o[k] !== undefined) return String(o[k]); return ""; }
    Tasto { anchors.margins: -3; ruolo: Accessible.CheckBox; nome: t.nome; spiega: t.riga("sub"); acceso: t.on; onPremuto: t.toggled(!t.on) }
    implicitWidth: 46; implicitHeight: 28; radius: height / 2
    opacity: enabled ? 1 : 0.45
    color: on ? Ui.accent : Ui.binario
    Behavior on color { ColorAnimation { duration: Ui.breve } }
    Rectangle { y: 3; x: t.on ? parent.width - width - 3 : 3; width: 22; height: 22; radius: height / 2; color: "white"; Behavior on x { NumberAnimation { duration: Ui.breve; easing.type: Easing.OutCubic } } }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: t.toggled(!t.on) }
}
