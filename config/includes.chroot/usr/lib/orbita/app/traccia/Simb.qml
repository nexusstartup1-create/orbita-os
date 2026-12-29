import QtQuick
import QtQuick.Shapes
import "../ui"

// I simboli di Traccia, su griglia 24×24 come quelli di Orbita: pieno, tenue e filo.  Se un nome qui non c'è lo disegna Ic
Item {
    id: g
    property string name
    property color color: Ui.ink
    property real size: 20
    readonly property var s: tutti[name] || null
    implicitWidth: size; implicitHeight: size
    readonly property var tutti: ({      // [pieno, tenue, filo]
        scegli: ["M6 3.4L19 12.2L12.8 13.4L9.5 19.2Z", "", ""],
        nodi: ["M3 15.6h5v5H3zM16 3.4h5v5h-5z", "", "M8 17.5C15.500 17.5 8.500 6.200 16 6"],
        penna: ["M12 3.2L16.8 11L14.4 16.4H9.6L7.2 11Z", "", "M9.400 20.200h5.200"],
        rett: ["", "M4.5 6.5h15v11h-15z", "M4.5 6.5h15v11h-15z"], ell: ["", "M12 4.5a7.5 7.5 0 1 0 .01 0z", "M12 4.5a7.5 7.5 0 1 0 .01 0z"],
        poli: ["", "M12 4L19 8v8l-7 4-7-4V8z", "M12 4L19 8v8l-7 4-7-4V8z"], stella: ["", "M12 4l2.4 5.300 5.800.6-4.300 3.900 1.200 5.700-5.100-2.900-5.100 2.900 1.200-5.700-4.300-3.900 5.800-.6z", "M12 4l2.4 5.300 5.800.6-4.300 3.900 1.200 5.700-5.100-2.900-5.100 2.900 1.200-5.700-4.300-3.900 5.800-.6z"],
        linea: ["M4.2 17h3v3h-3zM16.800 4h3v3h-3z", "", "M7 17.200L17 6.800"], mano: ["", "", "M12 3.600v16.800M3.600 12h16.800M9.400 6L12 3.600 14.600 6M9.400 18l2.600 2.400 2.600-2.400M6 9.400L3.600 12 6 14.600M18 9.400l2.400 2.600-2.400 2.600"],
        contagocce: ["M14 5.500l4.500 4.500 1.800-2.400a2.600 2.600 0 0 0-3.900-3.900z", "", "M13 8l3 3-7.600 7.600-3.700.8.800-3.700z"], sfuma: ["M4.500 6.500h5v11h-5z", "M9.500 6.500h10v11h-10z", ""], tavola: ["", "M7 7h10v10H7z", "M7 3.500v17M17 3.500v17M3.500 7h17M3.500 17h17"],
        sinistra: ["M8 6h10v4H8zM8 14h6v4H8z", "", "M4.500 4v16"], centro: ["M6.500 6h11v4h-11zM9 14h6v4H9z", "", "M12 3.500v17"], destra: ["M6 6h10v4H6zM10 14h6v4h-6z", "", "M19.500 4v16"],
        alto: ["M6 8h4v10H6zM14 8h4v6h-4z", "", "M4 4.500h16"], mezzo: ["M6 6.500h4v11H6zM14 9h4v6h-4z", "", "M3.500 12h17"], basso: ["M6 6h4v10H6zM14 10h4v6h-4z", "", "M4 19.500h16"],
        spazioO: ["M9.500 7h5v10h-5z", "", "M4.500 4v16M19.500 4v16"], spazioV: ["M7 9.500h10v5H7z", "", "M4 4.500h16M4 19.500h16"],
        unisci: ["M4.500 4.500h10v5h5v10h-10v-5h-5z", "", ""], sottrai: ["M4.500 4.500h10v5h-5v5h-5z", "M9.500 9.500h10v10h-10z", ""], interseca: ["M9.500 9.500h5v5h-5z", "M4.500 4.500h10v5h5v10h-10v-5h-5z", ""], escludi: ["M4.500 4.500h10v3.500h-6.500v6.500h-3.500zM16 9.500h3.500v10h-10v-3.500h6.500z", "", ""],
        gruppo: ["M8 8h3.500v3.500H8zM12.500 12.500H16V16h-3.500z", "", "M4 7.500V4h3.500M16.500 4H20v3.500M20 16.500V20h-3.500M7.500 20H4v-3.500"], separa: ["M4 4h6v6H4zM14 14h6v6h-6z", "", "M14 4h6v6M10 20H4v-6"], ritaglia: ["M8 8h8v8H8z", "M4 4h16v16H4z", ""],
        cima: ["", "", "M5 4.500h14M12 20V9M7.800 13L12 8.800l4.200 4.200"], su: ["", "", "M12 19V5.500M7.300 10L12 5.300l4.700 4.700"], giu: ["", "", "M12 5v13.500M7.300 14L12 18.700l4.700-4.700"], fondo: ["", "", "M5 19.500h14M12 4v11M7.800 11L12 15.200l4.200-4.200"],
        specchiaO: ["M9.500 6v12H4z", "M14.500 6v12H20z", "M12 3.500v17"], specchiaV: ["M6 9.500h12V4z", "M6 14.500h12V20z", "M3.500 12h17"],
        capo0: ["M9 10.500h3v3H9z", "M10.500 7.500H20v9h-9.500z", ""], capo1: ["M9 10.500h3v3H9z", "M20 7.500h-9.500a4.500 4.500 0 0 0 0 9H20z", ""], capo2: ["M9 10.500h3v3H9z", "M6 7.500h14v9H6z", ""],
        giunto0: ["", "M5 5h14v7h-7v7H5z", ""], giunto1: ["", "M11.500 5H19v7h-7v7H5v-7.500A6.500 6.500 0 0 1 11.500 5z", ""], giunto2: ["", "M11 5h8v7h-7v7H5v-8z", ""],
        angolo: ["M9.700 4h4.600v4.600H9.700z", "", "M4 19.500l6.500-11M20 19.500l-6.500-11"], liscio: ["M12 4a2.400 2.400 0 1 0 .01 0z", "", "M4 19.500C4 11.500 7 6.500 12 6.500s8 5 8 13"], apri: ["", "", "M9 5.500H5.500v13h13V15M14 5h5v5M19 5l-7 7"], chiudi: ["", "M5.500 5.500h13v13h-13z", "M5.500 5.500h13v13h-13z"],
        testoSx: ["", "", "M4 6h16M4 12h10M4 18h13"], testoCx: ["", "", "M4 6h16M7 12h10M5.500 18h13"], testoDx: ["", "", "M4 6h16M10 12h10M7 18h13"], corsivo: ["", "", "M10 5h8M6 19h8M14 5l-4 14"],
        calamita: ["M5.500 5h4v7a2.500 2.500 0 0 0 5 0V5h4v7a6.500 6.500 0 0 1-13 0z", "", ""], righello: ["", "M4 8h16v8H4z", "M4 8h16v8H4zM8 8v3M12 8v4M16 8v3"], livelli: ["M12 4l8 4.200-8 4.200-8-4.200z", "", "M4.500 12.200L12 16l7.500-3.800M4.500 16L12 19.800l7.500-3.800"], tracciato: ["", "", "M4 17C7 5 12 20 20 7"], altro: ["M5 10.500h3v3H5zM10.500 10.500h3v3h-3zM16 10.500h3v3h-3z", "", ""]
    })
    Loader { anchors.fill: parent; active: !g.s; sourceComponent: Ic { name: g.name; size: g.size; color: g.color } }
    Shape {
        visible: !!g.s; width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: Ui.alpha(g.color, 0.42); PathSvg { path: g.s ? g.s[1] : "" } }
        ShapePath { strokeColor: g.s && g.s[0] ? g.color : "transparent"; strokeWidth: 1.4; joinStyle: ShapePath.RoundJoin; fillColor: g.color; PathSvg { path: g.s ? g.s[0] : "" } }
        ShapePath { strokeColor: g.s && g.s[2] ? g.color : "transparent"; strokeWidth: 2; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; fillColor: "transparent"; PathSvg { path: g.s ? g.s[2] : "" } }
    }
}
