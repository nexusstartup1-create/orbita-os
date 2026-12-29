import QtQuick
import QtQuick.Shapes
import "../ui"

// Un segno sulla pagina, nelle misure della pagina (punti). Lo stesso aspetto lo rifà bottega.py quando si salva.
Item {
    id: g
    property var m: ({})
    property bool scelto: false
    property real k: 1                       // ingrandimento, per bordi sempre sottili
    property real dx: 0
    property real dy: 0
    readonly property string tipo: m.k || ""
    readonly property bool scatola: ["testo", "firma", "nascondi", "nota"].includes(tipo)
    readonly property color tinta: m.c || "#FF7A1A"
    x: (scatola ? m.x || 0 : 0) + dx; y: (scatola ? m.y || 0 : 0) + dy
    width: tipo === "nota" ? 22 : m.w || 0; height: tipo === "nota" ? 22 : m.h || 0
    function tratto(p) {
        if (!p || !p.length) return ""; let s = "M" + p[0][0] + " " + p[0][1];
        if (p.length === 1) return s + "l.1 0";
        for (let i = 1; i < p.length - 1; i++) s += "Q" + p[i][0] + " " + p[i][1] + " " + (p[i][0] + p[i + 1][0]) / 2 + " " + (p[i][1] + p[i + 1][1]) / 2;
        return s + "L" + p[p.length - 1][0] + " " + p[p.length - 1][1];
    }
    readonly property var punta: {
        if (tipo !== "freccia" || !m.pts || m.pts.length < 2) return ["", ""];
        const a = m.pts[0], b = m.pts[m.pts.length - 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L, t = Math.min(L, 5 + m.s * 3.2), bx = b[0] - ux * t, by = b[1] - uy * t, z = t * .55;
        return ["M" + a[0] + " " + a[1] + "L" + bx + " " + by, "M" + (b[0] - ux * m.s / 2) + " " + (b[1] - uy * m.s / 2) + "L" + (bx - uy * z) + " " + (by + ux * z) + "L" + (bx + uy * z) + " " + (by - ux * z) + "Z"];
    }
    // quanto occupa, per sceglierlo col mouse e per il bordo
    readonly property rect ingombro: {
        if (scatola) return Qt.rect(m.x, m.y, width, height);
        const q = m.rr ? [].concat(...m.rr.map(r => [[r[0], r[1]], [r[0] + r[2], r[1] + r[3]]])) : m.pts || [[0, 0]], xs = q.map(p => p[0]), ys = q.map(p => p[1]), o = m.rr ? 0 : (m.s || 2) + 2, x0 = Math.min(...xs) - o, y0 = Math.min(...ys) - o;
        return Qt.rect(x0, y0, Math.max(...xs) + o - x0, Math.max(...ys) + o - y0);
    }
    Repeater {
        model: g.m.rr || []
        Rectangle { required property var modelData; readonly property bool giallo: g.tipo === "evidenzia"; x: modelData[0]; width: modelData[2]; y: modelData[1] + (giallo ? 0 : modelData[3] * (g.tipo === "barra" ? .55 : .93) - height / 2); height: giallo ? modelData[3] : Math.max(.8, modelData[3] * .07); color: giallo ? Ui.alpha(g.tinta, .45) : g.tinta }
    }
    Shape {
        visible: g.tipo === "penna" || g.tipo === "freccia"; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: g.tinta; strokeWidth: g.m.s || 2; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: g.tipo === "penna" ? g.tratto(g.m.pts) : g.punta[0] } }
        ShapePath { strokeColor: g.tinta; strokeWidth: g.tipo === "freccia" ? g.m.s || 2 : 0; fillColor: g.tipo === "freccia" ? g.tinta : "transparent"; joinStyle: ShapePath.RoundJoin; PathSvg { path: g.punta[1] } }
    }
    Shape {
        visible: g.tipo === "nota"; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: "transparent"; strokeWidth: 0; fillColor: g.tinta; PathSvg { path: "M5 18H17Q21 18 21 14V6Q21 2 17 2H5Q1 2 1 6V14Q1 18 5 18ZM5 17V21.500L11 17Z" } }
        ShapePath { strokeColor: "white"; strokeWidth: 1.8; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathSvg { path: "M6 7.500H16M6 12.500H12.500" } }
    }
    Item {
        visible: g.tipo === "testo" || g.tipo === "firma"; anchors.centerIn: parent; rotation: g.m.g || 0
        width: rotation % 180 ? g.height : g.width; height: rotation % 180 ? g.width : g.height
        Text { visible: g.tipo === "testo"; textFormat: Text.PlainText; text: g.m.t || ""; color: g.tinta; font.family: "Manrope"; font.weight: Font.DemiBold; font.pixelSize: g.m.s || 14; font.letterSpacing: .005 }
        Image { visible: g.tipo === "firma"; anchors.fill: parent; source: g.tipo === "firma" ? Leg.figura(g.m.f) : ""; mipmap: true; smooth: true; asynchronous: true }
    }
    Rectangle { visible: g.tipo === "nascondi"; anchors.fill: parent; color: "#0B0E14"; opacity: g.scelto ? .8 : 1 }
    Rectangle { visible: g.scelto; x: g.ingombro.x - g.x + g.dx - 3 / g.k; y: g.ingombro.y - g.y + g.dy - 3 / g.k; width: g.ingombro.width + 6 / g.k; height: g.ingombro.height + 6 / g.k; color: "transparent"; radius: 4 / g.k; border.width: 2 / g.k; border.color: "#1F7CF0" }
}
