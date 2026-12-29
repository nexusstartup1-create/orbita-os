import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Shapes

// Finestra Tor: prima il collegamento (con i ponti, se la rete lo blocca), poi la pagina "nuova scheda".
Rectangle {
    id: tp
    property bool home: false
    signal open(string text)
    property bool pickBridge: false
    gradient: Gradient { GradientStop { position: 0; color: "#070F28" } GradientStop { position: 1; color: "#15295F" } }

    // stelle ferme
    Repeater {
        model: 70
        Rectangle {
            required property int index
            function h(k) { const v = Math.sin((index + 1) * k) * 43758.5453; return v - Math.floor(v); }
            width: h(12.98) < 0.2 ? 2.4 : 1.4; height: width; radius: 2
            x: h(78.233) * tp.width; y: h(37.719) * tp.height; color: "#D6E6FF"; opacity: 0.2 + 0.5 * h(93.98)
        }
    }

    // tre orbite: i tre computer da cui passa ogni sito. Si accendono una alla volta mentre Tor si collega.
    Item {
        id: sky
        width: 230; height: 230
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(20, (parent.height - (tp.pickBridge ? 700 : tp.home && tor.ready ? 600 : 460)) / 2)
        Behavior on y { NumberAnimation { duration: P.medio; easing.type: Easing.OutCubic } }
        Repeater {
            model: 3
            Item {
                id: orb
                required property int index
                readonly property real r: 56 + index * 26
                readonly property real part: Math.max(0, Math.min(1, tor.percent / 100 * 3 - index))
                anchors.fill: parent
                Rectangle { anchors.centerIn: parent; width: orb.r * 2; height: width; radius: orb.r; color: "transparent"; border.width: 2; border.color: Qt.rgba(1, 1, 1, 0.13) }
                Shape {
                    anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        fillColor: "transparent"; strokeWidth: 4; capStyle: ShapePath.RoundCap; strokeColor: orb.part > 0 ? ["#7CC8FF", "#3D92FF", "#FFFFFF"][orb.index] : "transparent"
                        PathAngleArc { centerX: 115; centerY: 115; radiusX: orb.r - 1; radiusY: orb.r - 1; startAngle: -90; sweepAngle: 360 * orb.part; Behavior on sweepAngle { NumberAnimation { duration: P.lungo; easing.type: Easing.OutCubic } } }
                    }
                }
                Item {
                    anchors.fill: parent
                    RotationAnimator on rotation { from: orb.index * 120; to: orb.index * 120 + (orb.index === 1 ? -360 : 360); duration: 9000 + orb.index * 5000; loops: Animation.Infinite; running: tp.visible && !P.fermo }
                    Rectangle { width: 14; height: 14; radius: height / 2; x: 108; y: 115 - orb.r - 6; color: orb.index === 1 ? "#FF9A2E" : "#DCE9FF"; opacity: orb.part > 0 ? 1 : 0.35; Behavior on opacity { NumberAnimation { duration: P.lungo } } }
                }
            }
        }
        Rectangle {
            anchors.centerIn: parent; width: 70; height: 70; radius: height / 2
            gradient: Gradient { GradientStop { position: 0; color: "#7CC8FF" } GradientStop { position: 1; color: "#1F6FF0" } }
            Text { anchors.centerIn: parent; visible: !tor.ready; text: tor.percent + "%"; font.family: P.display; font.pixelSize: P.tPagina; font.weight: Font.Bold; color: "white" }
            Ic { anchors.centerIn: parent; visible: tor.ready; d: P.check; size: 40; stroke: 2.4; color: "white" }
        }
    }

    Column {
        anchors.top: sky.bottom; anchors.topMargin: 22
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(620, parent.width - 48); spacing: 14

        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.family: P.display; font.pixelSize: P.tTestata; font.weight: Font.DemiBold; color: "white"
            text: tor.ready ? "Navighi con Tor" : "Mi collego a Tor" }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.family: P.ui; font.pixelSize: P.tTesto; lineHeight: 1.25; color: tor.error !== "" ? "#FFC27A" : Qt.rgba(1, 1, 1, 0.74)
            text: tor.error !== "" ? tor.error : tor.ready ? "I siti vedono un altro computer, non il tuo. Chiudendo la finestra sparisce tutto." : tor.phase + "…" }

        // ricerca
        Rectangle {
            visible: tor.ready && tp.home
            width: parent.width; height: 54; radius: height / 2
            color: q.activeFocus ? "white" : Qt.rgba(1, 1, 1, 0.92)
            Ic { x: 20; anchors.verticalCenter: parent.verticalCenter; d: P.search; size: 19; color: "#5B6B8C" }
            TextField {
                id: q
                anchors.fill: parent; leftPadding: 52; rightPadding: 20; background: null
                font.family: P.ui; font.pixelSize: P.tCapo; color: "#0E1F4D"; placeholderText: "Cerca con DuckDuckGo o scrivi un indirizzo .onion"; placeholderTextColor: "#6C7A97"
                onAccepted: if (text.trim() !== "") tp.open(text)
            }
        }
        Row {
            visible: tor.ready && tp.home
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            TorBtn { label: "Controlla il collegamento"; onClicked: tp.open("https://check.torproject.org/?lang=it") }
            TorBtn { label: "Scarica Tor Browser"; onClicked: tp.open("https://www.torproject.org/it/download/") }
        }
        Text { visible: tor.ready && tp.home; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.family: P.ui; font.pixelSize: P.tVoce; lineHeight: 1.25; color: Qt.rgba(1, 1, 1, 0.6)
            text: "Se accedi con il tuo nome, il sito sa chi sei anche qui. Se essere scoperto ti metterebbe in pericolo, usa Tor Browser: è fatto perché chi lo usa sia indistinguibile dagli altri." }

        // ponti, per le reti che bloccano Tor
        TorBtn { visible: !tor.ready && !tp.pickBridge; anchors.horizontalCenter: parent.horizontalCenter; label: tor.bridge === "no" ? "La mia rete blocca Tor" : "Cambia ponte"; onClicked: tp.pickBridge = true }
        TorBridge { visible: !tor.ready && tp.pickBridge; width: parent.width; onDone: tp.pickBridge = false }
    }
}
