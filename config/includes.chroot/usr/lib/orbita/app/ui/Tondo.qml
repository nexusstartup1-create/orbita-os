import QtQuick

// Arrotonda gli angoli di quello che ha sotto (clip non segue il raggio): una cornice del colore dello sfondo
Rectangle {
    property real raggio: Ui.rM
    property color sfondo: Ui.card
    anchors.fill: parent; anchors.margins: -10
    color: "transparent"; radius: raggio + 10; border.width: 10; border.color: sfondo
}
