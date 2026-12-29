import QtQuick
import QtQuick.Shapes

// Simboli che dicono il livello vero: "wifi" (onde piene quanto il segnale), "volume" (onde), "batteria" (carica).
// livello va da 0 a 1; spento = barrato.
Item {
    id: st
    property string tipo: "wifi"
    property real livello: 1
    property bool spento: false
    property bool carica: false        // batteria attaccata alla corrente
    property color color: Theme.onsurf
    property real size: 18
    property real stroke: 2.7
    implicitWidth: tipo === "batteria" ? size * 1.45 : size
    implicitHeight: size

    // wi-fi: tre onde e un punto
    component Onda: Shape {
        id: on
        property string d
        property bool accesa: true
        width: 24; height: 24; anchors.centerIn: parent
        opacity: accesa ? 1 : 0.28
        Behavior on opacity { NumberAnimation { duration: Theme.medio } }
        preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: st.color; strokeWidth: st.stroke; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: on.d } }
    }
    Loader {
        active: st.tipo === "wifi" && !st.spento; anchors.centerIn: parent; width: 24; height: 24; scale: st.size / 24
        sourceComponent: Item {
            Onda { d: "M2.5 8.6A13.6 13.6 0 0 1 21.5 8.6"; accesa: st.livello > 0.66 }
            Onda { d: "M5.5 12.2A9.3 9.3 0 0 1 18.5 12.2"; accesa: st.livello > 0.33 }
            Onda { d: "M8.7 15.7A4.7 4.7 0 0 1 15.3 15.7"; accesa: st.livello > 0.05 }
            Rectangle { x: 12 - width / 2; y: 19.4 - width / 2; width: st.stroke * 1.25; height: width; radius: width / 2; color: st.color }
        }
    }
    Loader { active: st.tipo === "wifi" && st.spento; anchors.centerIn: parent; sourceComponent: Glyph { path: Icons.wifiOff; size: st.size; stroke: st.stroke; color: st.color } }
    // volume: la cassa piena e le onde secondo quanto è alto
    Loader {
        active: st.tipo === "volume" && !st.spento; anchors.centerIn: parent; width: 24; height: 24; scale: st.size / 24
        sourceComponent: Item {
            Glyph { anchors.centerIn: parent; path: Icons.cassa; size: 24; stroke: st.stroke; color: st.color }
            Onda { d: "M15.9 9.2a4 4 0 0 1 0 5.6"; accesa: st.livello > 0.02 }
            Onda { d: "M18.5 6.6a7.7 7.7 0 0 1 0 10.8"; accesa: st.livello > 0.5 }
        }
    }
    Loader { active: st.tipo === "volume" && st.spento; anchors.centerIn: parent; sourceComponent: Glyph { path: Icons.volOff; size: st.size; stroke: st.stroke; color: st.color } }
    // batteria: si riempie davvero; sotto il 20% diventa rossa, in carica verde
    Loader {
        active: st.tipo === "batteria"; anchors.centerIn: parent; width: st.size * 1.45; height: st.size
        sourceComponent: Item {
            readonly property real h: Math.round(st.size * 0.68)
            Rectangle {
                id: guscio
                anchors.verticalCenter: parent.verticalCenter; width: parent.width - 3; height: parent.h; radius: height * 0.34
                color: "transparent"; border.width: 1.3; border.color: Qt.rgba(st.color.r, st.color.g, st.color.b, 0.55)
                Rectangle { x: 2.6; y: 2.6; height: parent.height - 5.2; radius: height * 0.3; width: Math.max(height * 0.5, (parent.width - 5.2) * Math.min(1, st.livello)); color: st.carica ? "#3DDC84" : st.livello <= 0.2 ? "#FF5A5A" : st.color; Behavior on width { NumberAnimation { duration: Theme.medio } } }
            }
            Rectangle { anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; width: 1.8; height: parent.h * 0.42; radius: width / 2; color: Qt.rgba(st.color.r, st.color.g, st.color.b, 0.55) }
        }
    }
}
