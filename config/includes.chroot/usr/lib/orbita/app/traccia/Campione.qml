import QtQuick
import QtQuick.Shapes
import "../ui"

// Un colore o una sfumatura in piccolo; vernice null = niente
Item {
    id: c
    property var vernice: null
    property string nome
    property string testo: !vernice ? Ui.t("Nessuno") : vernice.t === "pieno" ? String(vernice.c).toUpperCase() : vernice.t === "lin" ? Ui.t("Sfumatura dritta") : Ui.t("Sfumatura tonda")
    property bool largo: true
    signal clicked()
    implicitHeight: 34; implicitWidth: 34
    Rectangle { visible: c.largo; anchors.fill: parent; radius: 11; color: ma.containsMouse ? Ui.hover : Ui.bg; border.width: 1; border.color: Ui.line }
    Item {
        x: c.largo ? 5 : 0; anchors.verticalCenter: parent.verticalCenter; width: c.largo ? 38 : parent.width; height: c.largo ? 24 : parent.height
        Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer        // quadretti e colore, con gli angoli tondi veri
            ShapePath { strokeWidth: 1; strokeColor: Ui.line; fillColor: "white"; PathRectangle { width: 38; height: 24; radius: 7 } }
            ShapePath { strokeWidth: 0; strokeColor: "transparent"; fillColor: "#D5DCE7"; PathSvg { path: "M8 2h8v10H8zM24 2h8v10h-8zM16 12h8v10h-8zM2 12h6v10H4a2 2 0 0 1-2-2zM32 12h4v8a2 2 0 0 1-2 2h-2z" } } }
        Rectangle { anchors.fill: parent; radius: 7; visible: !!c.vernice; border.width: 1; border.color: Qt.rgba(0.4, 0.5, 0.65, 0.4)
            color: c.vernice && c.vernice.t === "pieno" ? Ui.alpha(c.vernice.c, c.vernice.a) : "transparent"
            gradient: c.vernice && c.vernice.t !== "pieno" ? gr : null
            Gradient { id: gr; orientation: Gradient.Horizontal
                GradientStop { position: 0; color: c.vernice && c.vernice.s ? Ui.alpha(c.vernice.s[0][1], c.vernice.s[0][2]) : "white" }
                GradientStop { position: 1; color: c.vernice && c.vernice.s ? Ui.alpha(c.vernice.s[c.vernice.s.length - 1][1], c.vernice.s[c.vernice.s.length - 1][2]) : "white" } } }
        Rectangle { visible: !c.vernice; anchors.centerIn: parent; width: parent.width - 6; height: 2; radius: 1; rotation: -30; color: Ui.danger }
    }
    Text { visible: c.largo; x: 52; width: parent.width - 60; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: c.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
    Tasto { radius: 11; nome: c.nome + ", " + c.testo; onPremuto: c.clicked() }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.clicked() }
}
