import QtQuick
import QtQuick.Shapes
import "../ui"

// I simboli di Impagina: due toni pieni, come gli altri di Orbita (che valgono per tutti i nomi che qui non ci sono)
Item {
    id: g
    property string name
    property color color: Ui.ink
    property real size: 20
    // [pieno, tenue, linee]
    readonly property var miei: ({
        scegli: ["M6.2 3.6L19.3 10.9C20 11.300 19.900 12.200 19.200 12.400L13.700 13.900L11 19C10.600 19.700 9.700 19.600 9.500 18.800L5.100 4.600C4.900 3.800 5.600 3.200 6.200 3.600z", "", ""],
        rett: ["M5.500 5h13A2 2 0 0 1 20.500 7v10a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z", "", ""], cerchio: ["M3.500 12a8.500 8.500 0 1 0 17 0a8.500 8.500 0 1 0-17 0z", "", ""],
        triangolo: ["M10.700 4.500a1.500 1.500 0 0 1 2.600 0l7.600 13.200a1.500 1.500 0 0 1-1.300 2.300H4.400a1.500 1.500 0 0 1-1.300-2.300z", "", ""], linea: ["", "", "M4.500 19.500L19.500 4.500"],
        sx: ["M3 3h2v18H3z", "M7 5.500h13v5H7zM7 13.500h8v5H7z", ""], cx: ["M11 3h2v18h-2z", "M4.500 5.500h6.500v5H4.500zM13 5.500h6.500v5H13zM7 13.500h4v5H7zM13 13.500h4v5h-4z", ""], dx: ["M19 3h2v18h-2z", "M4 5.500h13v5H4zM9 13.500h8v5H9z", ""],
        su: ["M3 3h18v2H3z", "M5.500 7h5v13h-5zM13.500 7h5v8h-5z", ""], cy: ["M3 11h18v2H3z", "M5.500 4.500h5V11h-5zM5.500 13h5v6.500h-5zM13.500 7h5v4h-5zM13.500 13h5v4h-5z", ""], giu: ["M3 19h18v2H3z", "M5.500 4h5v13h-5zM13.500 9h5v8h-5z", ""],
        dox: ["M3 3h2v18H3zM19 3h2v18h-2z", "M9 7h6v10H9z", ""], doy: ["M3 3h18v2H3zM3 19h18v2H3z", "M7 9h10v6H7z", ""],
        cima: ["M12 3l5 5.500h-3.500V21h-3V8.500H7z", "", ""], fondo: ["M12 21l-5-5.500h3.500V3h3v12.500H17z", "", ""],
        ts: ["", "", "M4 6h16M4 10.500h10M4 15h16M4 19.500h8"], tc: ["", "", "M4 6h16M7 10.500h10M4 15h16M8 19.500h8"], td: ["", "", "M4 6h16M10 10.500h10M4 15h16M12 19.500h8"], tg: ["", "", "M4 6h16M4 10.500h16M4 15h16M4 19.500h16"],
        va: ["M3 3h18v2H3z", "M6 7.500h12v2H6zM6 11.500h12v2H6z", ""], vc: ["M6 8h12v2.500H6zM6 13.500h12V16H6z", "M3 3h18v1.600H3zM3 19.400h18V21H3z", ""], vb: ["M3 19h18v2H3z", "M6 10.500h12v2H6zM6 14.500h12v2H6z", ""],
        catena: ["", "", "M10 14.200l4.200-4.400M8.200 11.200l-2 2.100a3.700 3.700 0 0 0 5.300 5.200l2-2M15.800 12.800l2-2.100a3.700 3.700 0 0 0-5.300-5.200l-2 2"],
        calamita: ["M4 4h5v8a3 3 0 0 0 6 0V4h5v8a8 8 0 0 1-16 0z", "", ""], guide: ["", "M3 3h18v18H3z", "M8 3v18M3 15h18"], aperto: ["M7.800 10.500h8.400A2.800 2.800 0 0 1 19 13.300v4.900a2.800 2.800 0 0 1-2.800 2.800H7.800A2.800 2.800 0 0 1 5 18.200v-4.900a2.800 2.800 0 0 1 2.800-2.800z", "", "M8 10.500V7.300a4 4 0 0 1 7.600-1.700"],
        pagine: ["M4 4.500h7v15H5.500A1.500 1.500 0 0 1 4 18z", "M13 4.500h7V18a1.500 1.500 0 0 1-1.500 1.500H13z", ""], numero: ["M9 16.500h6V20H9z", "M5 3h14v11H5z", ""]
    })
    readonly property var m: miei[name] || null
    implicitWidth: size; implicitHeight: size
    Loader { anchors.centerIn: parent; active: !g.m && g.name !== ""; sourceComponent: Ic { name: g.name; size: g.size; color: g.color } }
    Shape {
        visible: !!g.m; width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: Ui.alpha(g.color, g.color.a * 0.42); PathSvg { path: g.m && g.m[1] || "M0 0" } }
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: g.color; PathSvg { path: g.m && g.m[0] || "M0 0" } }
        ShapePath { strokeColor: g.m && g.m[2] ? g.color : "transparent"; strokeWidth: 2.2; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: g.m && g.m[2] || "M0 0" } }
    }
}
