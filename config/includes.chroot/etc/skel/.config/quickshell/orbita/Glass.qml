import QtQuick

// Vetro liquido di Orbita (docs/design-system.md, sezione 5).
// Fondo semitrasparente + riflesso sul bordo alto. La sfocatura dietro la fa Hyprland
// (layerrule blur sui namespace orbita-*).
//   variant: "light"  widget, launcher, impostazioni rapide, Ross
//            "dark"   barra delle applicazioni, notifiche
//            "window" finestre chiare
Rectangle {
    id: g
    property string variant: "light"
    // il vetro lo disegna già il compositore (dock): qui restano solo le cose appoggiate sopra
    property bool clear: false
    // compatibilità 0.4: chi passa un colore lo usa come tinta
    property color tint: variant === "dark" ? Theme.shell : variant === "window" ? Theme.surface900 : Theme.dark ? "#18202E" : "#FFFFFF"
    // quanto è coprente il vetro chiaro, da 0 a 1 (-1 = valore del tema); serve a launcher e pannelli
    property real amount: -1
    readonly property real a: variant === "dark" ? Theme.glassDark
                            : variant === "window" ? 0.62
                            : (amount >= 0 ? Math.min(0.9, Theme.glassLight + amount * 0.35) : Theme.glassLight) + (Theme.dark ? 0.08 : 0)

    gradient: Gradient {
        GradientStop { position: 0.0; color: g.clear ? "transparent" : Theme.alpha(Qt.lighter(g.tint, 1.06), g.a + 0.04) }
        GradientStop { position: 1.0; color: g.clear ? "transparent" : Theme.alpha(g.tint, g.a) }
    }
    border.width: g.clear ? 0 : 1
    border.color: g.variant === "dark" ? Qt.rgba(1, 1, 1, Theme.dark ? 0.2 : 0.35) : Qt.rgba(1, 1, 1, Theme.dark ? 0.14 : 0.7)

    // riflesso: una riga di luce sotto il bordo alto
    Rectangle {
        visible: !g.clear
        anchors.top: parent.top
        anchors.topMargin: 1
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.max(0, parent.width - parent.radius * 2.2)
        height: 1
        color: Qt.rgba(1, 1, 1, Theme.dark ? 0.16 : g.variant === "dark" ? 0.35 : 0.9)
    }
}
