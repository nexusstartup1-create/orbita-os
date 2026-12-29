import QtQuick
import QtQuick.Effects
import Quickshell

// Icona app con luce "liquid glass" alla Apple (docs/design-system.md, sezione 5).
// Nessuna piastrella intorno: ogni icona ha la sua forma, a piena grandezza.
// Il vetro sta SULLA forma dell'icona (shader in strumenti/ombre/icona.frag):
//   · bordo spesso che prende luce da un lato, resta in ombra dall'altro e piega un poco l'immagine
//   · due ombre: una stretta di contatto e una larga e morbida
//   · col mouse sopra l'icona si inclina verso il puntatore e la luce lo segue
// Quelle di Orbita hanno già luce e strati loro (strumenti/icone-misto.py): lì lo shader lavora più piano.
// Senza icona di tema disegna uno squircle colorato con il simbolo (notifiche e riserve).
Item {
    id: r
    property color fill: "#4C9BF5"
    property color fg: "white"
    property string glyph: ""
    property string iconName: ""
    property real size: 42
    property real artSize: size                // misura del disegno: se size cambia da sola (dock che si stringe) questa resta ferma, o l'ombra si sdoppia
    property string label: ""
    property bool running: false
    property color dotColor: Theme.accent
    property bool onDark: false
    signal clicked()
    signal menu()                              // tasto destro
    property bool movable: false               // si può trascinare (nel dock)
    signal dragged(real x, real y)             // posizione del puntatore nella finestra
    signal dropped()
    property bool dragging: false
    readonly property alias dragFrom: ma.from  // dove era stato premuto

    implicitWidth: size
    implicitHeight: size
    scale: ma.pressed ? 0.92 : 1
    Behavior on scale { enabled: !Theme.fermo; SpringAnimation { spring: Theme.mollaViva; damping: Theme.frenoVivo; epsilon: 0.005 } }

    readonly property bool real: iconName !== ""
    readonly property string src: real ? Quickshell.iconPath(iconName, "application-x-executable") : ""

    readonly property bool own: iconName === "cometa" || iconName.startsWith("orbita-")

    readonly property bool matte: ["orbita-terminale", "orbita-cattura", "orbita-calcolatrice", "cometa"].includes(iconName)      // oggetti opachi: niente riflesso di vetro

    // inclinazione e luce seguono il mouse
    property real tiltX: hovered ? Math.max(-1, Math.min(1, ma.mouseX / width * 2 - 1)) : 0
    property real tiltY: hovered ? Math.max(-1, Math.min(1, ma.mouseY / height * 2 - 1)) : 0
    Behavior on tiltX { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
    Behavior on tiltY { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

    // ── forma dell'icona: l'icona vera o lo squircle di riserva ──
    Item {
        id: art
        width: Math.round(r.artSize * 2.5); height: width     // grande, così resta nitida quando il dock la ingrandisce
        visible: false

        Image {
            anchors.fill: parent
            visible: r.real
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
            sourceSize.width: r.artSize * 3
            sourceSize.height: r.artSize * 3
            source: r.src
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: parent.width * 0.04
            visible: !r.real
            radius: width * 0.27
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.lighter(r.fill, 1.25) }
                GradientStop { position: 1.0; color: Qt.darker(r.fill, 1.25) }
            }
            Glyph { anchors.centerIn: parent; anchors.verticalCenterOffset: parent.width * 0.03; path: r.glyph; color: Qt.rgba(0, 0, 0, 0.22); size: parent.width * 0.5; stroke: 2.4 }
            Glyph { anchors.centerIn: parent; path: r.glyph; color: r.fg; size: parent.width * 0.5; stroke: 2.4 }
        }
    }

    Item {
        anchors.fill: parent
        transform: [
            Rotation { origin.x: r.width / 2; origin.y: r.height / 2; axis { x: 0; y: 1; z: 0 } angle: r.tiltX * 13 },
            Rotation { origin.x: r.width / 2; origin.y: r.height / 2; axis { x: 1; y: 0; z: 0 } angle: -r.tiltY * 13 }
        ]
        MultiEffect {   // ombra larga
            anchors.fill: parent
            source: art
            autoPaddingEnabled: true
            shadowEnabled: true
            shadowColor: Qt.rgba(0, 0.03, 0.12, r.onDark ? 0.6 : 0.34)
            shadowVerticalOffset: r.size * (r.hovered ? 0.1 : 0.07)
            shadowBlur: Math.min(1, r.size / 80 + 0.1)
        }
        ShaderEffect {
            anchors.fill: parent
            // una sorgente tutta sua: MultiEffect allarga il riquadro di quella che usa, per farci stare l'ombra
            // Dev'essere un figlio normale: dichiarata dentro la proprietà, quando l'icona spariva restava agganciata alla finestra
            // già chiusa e faceva cadere tutta la shell (prove/casi-crash.sh)
            property variant src: glassSrc
            ShaderEffectSource { id: glassSrc; anchors.fill: parent; visible: false; sourceItem: art; smooth: true; mipmap: true }
            property real px: Math.max(1, r.size / 44) / r.size
            property real light: r.hovered ? 1 : 0
            property real press: ma.pressed ? 1 : 0
            property real amount: r.matte ? 0 : r.own ? 0.3 : 0.7
            property vector2d lamp: Qt.vector2d(-0.5 + r.tiltX * 0.9, -0.86 + r.tiltY * 0.5)
            fragmentShader: "img/icona.frag.qsb"
            Behavior on light { NumberAnimation { duration: 160 } }
            Behavior on press { NumberAnimation { duration: 100 } }
        }
    }

    // ── nome dell'app sopra l'icona, in vetro come i suggerimenti del Dock ──
    Rectangle {
        visible: r.label !== "" && r.hovered
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.top
        anchors.bottomMargin: 16
        width: tip.implicitWidth + 22
        height: 28
        radius: 14
        color: Theme.alpha(Theme.space950, 0.88)
        border.width: 1
        border.color: Theme.dark ? Qt.rgba(1, 1, 1, 0.16) : Qt.rgba(1, 1, 1, 0.95)
        Text { id: tip; anchors.centerIn: parent; text: r.label; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
    }

    // punto sotto le app aperte, come nel Dock
    Rectangle {
        visible: r.running
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.bottom
        anchors.topMargin: 3
        width: 4; height: 4; radius: 2
        color: r.dotColor
    }

    // Dopo un clic l'app si apre e il puntatore spesso non "esce" mai dall'icona (Wayland non
    // manda l'evento di uscita), quindi containsMouse resterebbe vero e il nome resterebbe a schermo.
    // Il nome si nasconde al clic e torna solo se il mouse si sposta davvero o esce e rientra.
    property bool tipBlocked: false
    property point clickAt: Qt.point(0, 0)
    readonly property bool hovered: ma.containsMouse && !tipBlocked

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        preventStealing: r.movable
        property point from: Qt.point(0, 0)
        onPressed: m => { r.dragging = false; from = ma.mapToItem(null, m.x, m.y); }
        onReleased: if (r.dragging) r.dropped()
        onCanceled: if (r.dragging) { r.dragging = false; r.dropped(); }
        onClicked: m => { if (r.dragging) { r.dragging = false; return; } if (m.button === Qt.RightButton) { r.tipBlocked = true; r.clickAt = Qt.point(m.x, m.y); r.menu(); return; } r.tipBlocked = true; r.clickAt = Qt.point(m.x, m.y); r.clicked(); }
        onPositionChanged: m => {
            if (r.movable && (ma.pressedButtons & Qt.LeftButton)) {
                const p = ma.mapToItem(null, m.x, m.y);
                if (!r.dragging && Math.abs(p.x - from.x) + Math.abs(p.y - from.y) > 9) { r.dragging = true; r.tipBlocked = true; }
                if (r.dragging) { r.dragged(p.x, p.y); return; }
            }
            if (r.tipBlocked && Math.abs(m.x - r.clickAt.x) + Math.abs(m.y - r.clickAt.y) > 12) r.tipBlocked = false;
        }
        onEntered: r.tipBlocked = false
        onExited: r.tipBlocked = false
    }
}
