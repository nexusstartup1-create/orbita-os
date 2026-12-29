import QtQuick

// Cursore dei pannelli: a sinistra l'oggetto (premuto fa da muto), in mezzo la pista, a destra il valore, sempre leggibile
// perché sta fuori dalla pista. Si trascina, si gira la rotellina, si usano le frecce, Pag su/giù, Inizio e Fine.
// "value" lo decide chi lo usa: qui non si tocca mai, così segue anche i cambi fatti da altre parti (tasti, dock, altre app).
Item {
    id: s
    property real value: 0.5
    property string nome: ""            // per chi usa il lettore di schermo
    property string cosa: ""            // oggetto 3D
    property bool muto: false
    property bool premibile: false      // l'oggetto a sinistra è un pulsante (muto)
    property bool rotella: true         // falso mentre il pannello sta scorrendo
    property bool anello: false         // si sta usando la tastiera: fa vedere dove si è
    property real minimo: 0
    signal moved(real v)
    signal premuto()

    readonly property real v: drag.pressed || tieni.running ? mano : Math.max(0, Math.min(1, value))
    readonly property alias premuta: drag.pressed
    property real mano: 0               // dove l'ha messo la persona, finché il sistema non risponde
    function metti(x) { mano = Math.max(minimo, Math.min(1, x)); tieni.restart(); moved(mano); }
    function passo(d) { metti(Math.round((v + d) * 100) / 100); }
    Timer { id: tieni; interval: 500 }

    implicitHeight: 44
    opacity: enabled ? 1 : 0.5
    activeFocusOnTab: enabled
    Accessible.role: Accessible.Slider
    Accessible.name: s.nome + " " + valore.text
    Accessible.focusable: true
    Accessible.onIncreaseAction: s.passo(0.05)
    Accessible.onDecreaseAction: s.passo(-0.05)
    Keys.onPressed: e => {
        const k = e.key; e.accepted = true;
        if (k === Qt.Key_Right || k === Qt.Key_Up) passo(0.05);
        else if (k === Qt.Key_Left || k === Qt.Key_Down) passo(-0.05);
        else if (k === Qt.Key_PageUp) passo(0.2);
        else if (k === Qt.Key_PageDown) passo(-0.2);
        else if (k === Qt.Key_Home) metti(0);
        else if (k === Qt.Key_End) metti(1);
        else if (s.premibile && (k === Qt.Key_M || k === Qt.Key_Space || k === Qt.Key_Return || k === Qt.Key_Enter)) premuto();
        else e.accepted = false;
    }

    Rectangle {
        id: tondo
        width: 44; height: 44; radius: height / 2
        color: tMa.containsMouse && s.premibile ? Theme.surface700 : Theme.scnt
        Behavior on color { ColorAnimation { duration: Theme.breve } }
        Cosa { anchors.centerIn: parent; nome: s.cosa; size: 32; scale: tMa.pressed && s.premibile ? 0.88 : 1; Behavior on scale { NumberAnimation { duration: Theme.breve } } }
        Accessible.role: Accessible.Button; Accessible.name: s.nome + ", " + Tr.t("Muto"); Accessible.ignored: !s.premibile
        Accessible.checkable: true; Accessible.checked: s.muto; Accessible.onPressAction: s.premuto()
        MouseArea { id: tMa; anchors.fill: parent; enabled: s.premibile; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.premuto() }
    }
    Item {
        id: pista
        anchors.left: tondo.right; anchors.leftMargin: 8; anchors.right: valore.left; anchors.rightMargin: 6
        height: parent.height
        readonly property real px: (width - 44) * s.v
        Rectangle { anchors.fill: parent; radius: Theme.rXl; color: Theme.scnt }
        Rectangle {
            width: pista.px + 44; height: parent.height; radius: Theme.rXl
            color: s.muto ? Theme.inkSubtle : Qt.darker(Theme.accent, 1.12)
            opacity: s.muto ? 0.55 : 1
            Behavior on width { enabled: !drag.pressed; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
            Behavior on color { ColorAnimation { duration: Theme.breve } }
        }
        Rectangle {
            x: pista.px + 4; anchors.verticalCenter: parent.verticalCenter; width: 36; height: 36; radius: height / 2; color: "white"
            border.width: 1; border.color: Qt.rgba(0.05, 0.12, 0.3, 0.12)
            scale: drag.pressed ? 1.08 : 1
            Behavior on x { enabled: !drag.pressed; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
            Behavior on scale { NumberAnimation { duration: Theme.breve } }
            // due tacche: qui si afferra
            Row { anchors.centerIn: parent; spacing: 4; Repeater { model: 2; Rectangle { width: 2.5; height: 12; radius: width / 2; color: s.muto ? Theme.inkSubtle : Theme.accent } } }
        }
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: Theme.rXl; color: "transparent"; border.width: 2; border.color: Theme.ink; visible: s.anello && s.activeFocus }
        MouseArea {
            id: drag
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            preventStealing: true
            property real avanzo: 0
            onPressed: m => { s.forceActiveFocus(Qt.MouseFocusReason); s.metti((m.x - 22) / (width - 44)); }
            onPositionChanged: m => { if (pressed) s.metti((m.x - 22) / (width - 44)); }
            onWheel: w => {
                if (!s.rotella) { w.accepted = false; return; }
                avanzo += w.angleDelta.y / 120 * 0.05;       // i trackpad mandano tanti pezzetti piccoli
                const p = Math.trunc(avanzo * 100 + (avanzo > 0 ? 0.001 : -0.001)) / 100; if (p !== 0) { avanzo -= p; s.passo(p); }
            }
        }
    }
    Text {
        id: valore
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        width: 48; horizontalAlignment: Text.AlignRight; rightPadding: 4
        fontSizeMode: Text.HorizontalFit; minimumPixelSize: 11
        text: s.muto ? Tr.t("Muto") : Math.round(s.v * 100) + "%"
        color: s.muto ? Theme.inkMuted : Theme.ink
        font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold; font.features: { "tnum": 1 }
    }
}
