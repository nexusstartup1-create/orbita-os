import QtQuick

// Il nome che compare fermandosi mezzo secondo sopra un simbolo:  Fumetto { testo: "…"; sopra: ma.containsMouse }
Rectangle {
    id: f
    property string testo
    property bool sopra: false
    property real sotto: 6
    visible: testo !== "" && sopra && attesa.passata; z: 50
    y: parent.height + sotto
    x: visible ? Math.max(-parent.mapToItem(null, 0, 0).x + 6, Math.min((parent.width - width) / 2, (parent.Window.width || 9999) - parent.mapToItem(null, 0, 0).x - width - 6)) : 0
    width: t.implicitWidth + 18; height: 26; radius: Ui.rS; color: Ui.fumetto
    Text { id: t; anchors.centerIn: parent; text: f.testo; color: "white"; font.family: Ui.font; font.pixelSize: Ui.tNota }
    Timer { id: attesa; property bool passata: false; interval: 500; running: f.sopra; onTriggered: passata = true; onRunningChanged: if (!f.sopra) passata = false }
}
