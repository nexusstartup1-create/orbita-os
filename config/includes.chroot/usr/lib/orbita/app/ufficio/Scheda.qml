import QtQuick
import "../ui"

// Un riquadro che galleggia sul tavolo, con la sua ombra morbida
Rectangle {
    id: s
    radius: Ui.rXl; color: Ui.card; border.width: Ui.dark ? 1 : 0; border.color: Ui.line
    Repeater {
        model: 11
        Rectangle { required property int index; z: -1; anchors.fill: parent; anchors.margins: -index * 1.7; anchors.topMargin: 5 - index * 1.7; anchors.bottomMargin: -5 - index * 1.7; radius: s.radius + index * 1.7; color: Ui.dark ? Qt.rgba(0, 0, 0, 0.045) : Ui.alpha(Ui.fam ? Ui.fam.t1 : "#12348C", 0.011) }
    }
    MouseArea { anchors.fill: parent; z: -1; onWheel: {} }
}
