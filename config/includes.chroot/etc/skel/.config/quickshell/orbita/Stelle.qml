import QtQuick

// Le stelle fisse del cielo di notte (schermata di accesso, prima configurazione)
Item {
    id: cielo
    property int quante: 90
    Repeater {
        model: cielo.quante
        Rectangle {
            required property int index
            readonly property real c: Math.abs(Math.sin(index * 12.9898) * 43758.5453) % 1
            readonly property real d: Math.abs(Math.sin(index * 78.233) * 12543.123) % 1
            x: c * cielo.width; y: d * d * cielo.height * 0.68
            width: index % 11 === 0 ? 3 : index % 3 === 0 ? 2 : 1.4; height: width; radius: width / 2
            color: index % 17 === 0 ? "#FFD9A8" : "white"; opacity: (0.25 + 0.6 * ((c * 7 + d) % 1)) * (1 - d * 0.5)
        }
    }
}
