import QtQuick
import QtQuick.Shapes
import "../ui"

// I simboli dell'ufficio che nelle altre app non servono; per tutti gli altri nomi vale Ic
Item {
    id: g
    property string name
    property color color: Ui.ink
    property real size: 20
    property bool duo: false               // con una parte piena, nella tinta dell'app
    readonly property var miei: ({
        pagina: "M7 3.500h7l4 4V11M18 11v0M7 3.500A1.500 1.500 0 0 0 5.500 5v14A1.500 1.500 0 0 0 7 20.500h3.500M16 13.200a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM18.200 18.400l2.300 2.300M9 9h4M9 12.500h2",
        img: "M6.200 4h11.600a2.200 2.200 0 0 1 2.200 2.200v11.600a2.200 2.200 0 0 1-2.200 2.200H6.200A2.200 2.200 0 0 1 4 17.800V6.200A2.200 2.200 0 0 1 6.200 4zM4 17l4.500-4.600 4 4 2.600-2.600L20 18M15.200 8.700h.01",
        tabella: "M6.2 4h11.600a2.200 2.200 0 0 1 2.200 2.200v11.600a2.200 2.200 0 0 1-2.200 2.200H6.200A2.200 2.200 0 0 1 4 17.800V6.200A2.200 2.200 0 0 1 6.200 4zM4 9.500h16M4 14.800h16M11 9.500V20",
        grafico: "M4 20h16M6.500 16.500v-4M12 16.500V5M17.500 16.500V9", link: "M10 14.200l4.200-4.400M8.200 11.200l-2 2.100a3.700 3.700 0 0 0 5.300 5.200l2-2M15.800 12.800l2-2.100a3.700 3.700 0 0 0-5.300-5.200l-2 2",
        commento: "M6.800 4.500h10.400A2.800 2.800 0 0 1 20 7.300v6.400a2.800 2.800 0 0 1-2.800 2.800H12l-4.200 3.600v-3.600h-1A2.800 2.800 0 0 1 4 13.700V7.300a2.800 2.800 0 0 1 2.800-2.800zM8.500 9h7M8.500 12.200h4.500",
        salto: "M6 3.500v4.800a1.700 1.700 0 0 0 1.700 1.700h8.600A1.700 1.700 0 0 0 18 8.300V3.500M6 20.500v-4.800A1.700 1.700 0 0 1 7.700 14h8.600a1.700 1.700 0 0 1 1.700 1.700v4.800M3 12h1.500M8.500 12h2M13.500 12h2M19.500 12H21",
        somma: "M17.500 7V5H6.500l6 7-6 7h11v-2", filtro: "M4 5.500h16l-6.200 7v5.200l-3.600 1.800v-7z", forme: "M4 13h7.500v7.500H4zM16.200 13.200a3.700 3.700 0 1 1 0 7.400 3.700 3.700 0 0 1 0-7.400zM12 3l4 7H8z",
        puntini: "M9.500 6h10.500M9.500 12h10.500M9.500 18h10.500M4.700 6h.01M4.700 12h.01M4.700 18h.01", numeri: "M10 6h10M10 12h10M10 18h10M4 4.700l1.500-.7v4M4 14.200c.3-1.400 2.600-1.200 2.500.2 0 1.200-2.500 1.700-2.500 3.300h2.700",
        rientra: "M4 5h16M11 10h9M11 14h9M4 19h16M4 9.500l3 2.500-3 2.500", esci: "M4 5h16M11 10h9M11 14h9M4 19h16M7 9.500L4 12l3 2.500", sinistra: "M4 5.500h16M4 10h10M4 14.500h16M4 19h8", centro: "M4 5.500h16M7 10h10M4 14.500h16M8 19h8", destra: "M4 5.500h16M10 10h10M4 14.500h16M12 19h8", pari: "M4 5.500h16M4 10h16M4 14.500h16M4 19h16",
        pannello: "M6 4.500h12a2.500 2.500 0 0 1 2.500 2.500v10a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 17V7A2.500 2.500 0 0 1 6 4.500zM15 4.500v15", indice: "M6 4.500h12a2.500 2.500 0 0 1 2.500 2.500v10a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 17V7A2.500 2.500 0 0 1 6 4.500zM9 4.500v15",
        unisci: "M4 5.500h16v13H4zM8 12h8M10 9.700L7.700 12l2.300 2.300M14 9.700l2.300 2.300-2.300 2.300", capo: "M4 6h16M4 12h12.500a2.800 2.800 0 0 1 0 5.700H12M14 15l-2.500 2.700L14 20.300M4 18h3.500", bordi: "M4.500 4.500h15v15h-15zM12 4.500v15M4.500 12h15",
        riga: "M4 5h16v5H4zM12 14v6M9 17h6", colonna: "M5 4h5v16H5zM14 12h6M17 9v6", colonne: "M5 4.500h5.500v15H5zM13.500 4.500H19v15h-5.500z", cresce: "M4.500 9.500V4.500h5M4.500 4.500l6 6M19.500 14.500v5h-5M19.500 19.500l-6-6", copie: "M9 8.500h9A1.500 1.500 0 0 1 19.500 10v9a1.500 1.500 0 0 1-1.500 1.500H9A1.500 1.500 0 0 1 7.500 19v-9A1.500 1.500 0 0 1 9 8.500zM16.500 8.500V5A1.500 1.500 0 0 0 15 3.500H6A1.500 1.500 0 0 0 4.500 5v9A1.500 1.500 0 0 0 6 15.500h1.500" })
    readonly property var pieni: ({
        tabella: "M4 9.5V6.2A2.2 2.2 0 0 1 6.2 4h11.6A2.2 2.2 0 0 1 20 6.2v3.300z", img: "M4 17l4.500-4.600 4 4 2.600-2.600L20 18v0a2.200 2.200 0 0 1-2.200 2.200H6.200A2.200 2.200 0 0 1 4 18z", commento: miei.commento.split("zM")[0] + "z", filtro: miei.filtro, forme: miei.forme,
        salto: "M6 3.500v4.800a1.700 1.700 0 0 0 1.700 1.700h8.600A1.700 1.700 0 0 0 18 8.300V3.500zM6 20.500v-4.800A1.700 1.700 0 0 1 7.700 14h8.600a1.700 1.700 0 0 1 1.700 1.700v4.800z" })
    readonly property bool mio: miei[name] !== undefined
    implicitWidth: size; implicitHeight: size
    Loader { anchors.centerIn: parent; active: !g.mio && g.name !== ""; sourceComponent: Ic { name: g.name; size: g.size; color: g.color } }
    Shape {
        visible: g.mio; width: 24; height: 24; anchors.centerIn: parent; scale: g.size / 24; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; fillColor: Ui.alpha(Ui.accent, 0.3); PathSvg { path: g.duo && g.pieni[g.name] || "M0 0" } }
        ShapePath { strokeColor: g.color; strokeWidth: 1.9; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: g.miei[g.name] || "M0 0" } }
    }
}
