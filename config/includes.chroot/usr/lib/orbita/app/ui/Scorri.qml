import QtQuick
import QtQuick.Controls.Basic as C

// La barra per scorrere, uguale in tutte le app: si vede solo se c'è altro sotto
C.ScrollBar {
    id: s
    property color tinta: Ui.ink
    visible: size < 1; minimumSize: 0.06
    background: Item {}
    contentItem: Rectangle { implicitWidth: 6; implicitHeight: 6; radius: 3; color: Ui.alpha(s.tinta, s.pressed ? 0.45 : s.hovered ? 0.34 : 0.22) }
}
