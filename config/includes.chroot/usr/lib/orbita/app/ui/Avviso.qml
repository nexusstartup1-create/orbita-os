import QtQuick

// Il messaggio che compare in basso e se ne va da solo:  avviso.mostra(testo, pulsante, funzione)   gli ultimi due si possono non dare
Rectangle {
    id: a
    property alias testo: at.text
    property alias azione: ab.text
    property var fai: null
    function mostra(t, b, f) { at.text = t; ab.text = b || ""; fai = f || null; tempo.interval = b ? 7000 : 3800; tempo.restart(); at.Accessible.announce(t); }
    function via() { tempo.stop(); }
    z: 95; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 24
    width: Math.min(parent.width - 40, at.implicitWidth + 40 + (ab.text ? ab.width + 14 : 0)); height: Math.max(42, at.height + 22); radius: Math.min(height / 2, Ui.rXl); color: Ui.galleggia
    opacity: tempo.running ? 1 : 0; visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Ui.breve } }
    Text { id: at; x: 20; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, a.parent.width - 80 - (ab.text ? ab.width + 14 : 0)); wrapMode: Text.Wrap; textFormat: Text.PlainText; color: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold; Accessible.role: Accessible.StaticText; Accessible.name: text }
    Text { id: ab; visible: text !== ""; anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; color: Ui.soleChiaro; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold
        Tasto { visible: ab.visible; anchors.margins: -6; chiaro: true; nome: ab.text; onPremuto: { a.via(); a.fai(); } }
        MouseArea { anchors.fill: parent; anchors.margins: -10; cursorShape: Qt.PointingHandCursor; onClicked: { a.via(); a.fai(); } } }
    Timer { id: tempo; interval: 3800 }
}
