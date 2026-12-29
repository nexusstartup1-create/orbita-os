import QtQuick
import QtQuick.Shapes
import "../ui"

// I simboli che Ui non ha, su griglia 24×24 come i suoi: pieno, tenue e filo.  Se un nome qui non c'è lo disegna Ic
Item {
    id: g
    property string name
    property color color: Ui.ink
    property real size: 19
    readonly property var s: tutti[name] || null
    implicitWidth: size; implicitHeight: size
    readonly property var tutti: ({      // [pieno, tenue, filo]
        dividi: ["", "M3.500 7h6.500v10H3.500zM14 7h6.500v10H14z", "M12 3.500v17"],
        incrocia: ["", "M3.500 17.500V7C11 7 13 17.500 20.500 17.500z", "M3.500 7C11 7 13 17.500 20.500 17.500M3.500 17.500C11 17.500 13 7 20.500 7"],
        accosta: ["M3 7h5v10H3zM16 7h5v10h-5z", "", "M9.800 12h4.400M12 9.800L9.800 12 12 14.200"],
        giro: ["", "", "M7 7.500h9.500a3.500 3.500 0 0 1 3.500 3.500v1M17 16.500H7.500A3.500 3.500 0 0 1 4 13v-1M9.500 4.800L6.800 7.500l2.700 2.700M14.500 13.800l2.700 2.700-2.700 2.700"],
        tondo: ["M12 5a7 7 0 1 0 .01 0z", "", ""],
        calamita: ["M5.500 5h4v7a2.500 2.500 0 0 0 5 0V5h4v7a6.500 6.500 0 0 1-13 0z", "", ""],
        entra: ["", "M4 18L20 6v12z", "M4 18L20 6"], esce: ["", "M4 6l16 12H4z", "M4 6l16 12"],
        lati: ["M8.500 7v10L3 12zM15.500 7v10L21 12z", "", "M12 5v14"],
        altro: ["M5 10.500h3v3H5zM10.500 10.500h3v3h-3zM16 10.500h3v3h-3z", "", ""],
        ripeti: ["", "", "M18 9H9.500a5 5 0 0 0 0 10H15M14.500 5.200L18.300 9l-3.800 3.800"]
    })
    Loader { anchors.fill: parent; active: !g.s; sourceComponent: Ic { name: g.name; size: g.size; color: g.color } }
    Shape {
        visible: !!g.s; width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: Ui.alpha(g.color, 0.42); PathSvg { path: g.s ? g.s[1] : "" } }
        ShapePath { strokeColor: g.s && g.s[0] ? g.color : "transparent"; strokeWidth: 1.4; joinStyle: ShapePath.RoundJoin; fillColor: g.color; PathSvg { path: g.s ? g.s[0] : "" } }
        ShapePath { strokeColor: g.s && g.s[2] ? g.color : "transparent"; strokeWidth: 2; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; fillColor: "transparent"; PathSvg { path: g.s ? g.s[2] : "" } }
    }
}
