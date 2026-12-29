import QtQuick

// Una riga di impostazioni: simbolo, titolo, spiegazione e, a destra, quello che ci si mette dentro
Item {
    id: l
    property string title
    property string sub: ""
    property string icon: ""
    property bool first: false
    property bool strong: false
    property bool press: false                     // tutta la riga si clicca
    default property alias trailing: tail.data
    signal clicked()
    width: parent ? parent.width : 0; height: sub !== "" ? 62 : 52
    Rectangle { visible: !l.first; x: l.icon !== "" ? 58 : 18; width: parent.width - x; height: 1; color: Ui.line }
    Rectangle { visible: ma.containsMouse; anchors.fill: parent; anchors.margins: 4; radius: Ui.rM; color: Ui.hover; opacity: 0.7 }
    Tasto { visible: l.press; anchors.margins: 4; nome: l.title; spiega: l.sub; onPremuto: l.clicked() }
    MouseArea { id: ma; anchors.fill: parent; enabled: l.press; hoverEnabled: l.press; cursorShape: l.press ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: l.clicked() }
    Rectangle { visible: l.icon !== ""; x: 12; width: 34; height: 34; radius: Ui.rS; anchors.verticalCenter: parent.verticalCenter; color: l.strong ? Ui.accent : Ui.alpha(Ui.accent, 0.12); Behavior on color { ColorAnimation { duration: Ui.breve } } Ic { anchors.centerIn: parent; name: l.icon; size: 19; color: l.strong ? "white" : Ui.accent } }
    Column {
        x: l.icon !== "" ? 58 : 18; anchors.verticalCenter: parent.verticalCenter
        width: parent.width - x - tail.width - 30; spacing: 2
        Text { horizontalAlignment: Text.AlignLeft; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: l.title; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: l.strong ? Font.Bold : Font.DemiBold }
        Text { horizontalAlignment: Text.AlignLeft; visible: l.sub !== ""; width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: l.sub; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota }
    }
    Row { id: tail; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 8 }
}
