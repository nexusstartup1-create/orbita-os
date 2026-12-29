import QtQuick
import QtQuick.Shapes
import "../ui"

// La cornice del livello scelto: gli angoli ingrandiscono, i lati allungano, il pomello in cima gira
Item {
    id: m
    required property var foglio
    readonly property var c: foglio.cornice.map(p => Qt.point((p[0] - foglio.offX) * foglio.k + foglio.px, (p[1] - foglio.offY) * foglio.k + foglio.py))
    readonly property bool ok: c.length === 4 && !foglio.attivo.blocca
    visible: ok
    function mezzo(a, b) { return ok ? Qt.point((c[a].x + c[b].x) / 2, (c[a].y + c[b].y) / 2) : Qt.point(0, 0); }
    readonly property point su: mezzo(0, 1)
    readonly property point cen: mezzo(0, 2)
    readonly property real lon: Math.max(1, Math.hypot(su.x - cen.x, su.y - cen.y))
    // un livello piccolo sullo schermo deve restare afferrabile per spostarlo: via le maniglie dei lati corti, e gli angoli prendono solo dove si vedono
    readonly property real largo: ok ? Math.hypot(c[1].x - c[0].x, c[1].y - c[0].y) : 0
    readonly property real alto: ok ? Math.hypot(c[2].x - c[1].x, c[2].y - c[1].y) : 0
    readonly property bool stretto: Math.min(largo, alto) < 70
    readonly property point giro: Qt.point(su.x + (su.x - cen.x) / lon * 30, su.y + (su.y - cen.y) / lon * 30)
    function foto(o, x, y) { const p = o.mapToItem(foglio, x, y); return [(p.x - foglio.px) / foglio.k + foglio.offX, (p.y - foglio.py) / foglio.k + foglio.offY]; }
    Shape {
        anchors.fill: parent; visible: m.ok
        ShapePath { strokeColor: "white"; strokeWidth: 3.5; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; PathPolyline { path: m.ok ? [m.c[0], m.c[1], m.c[2], m.c[3], m.c[0], m.c[0]] : [] } }
        ShapePath { strokeColor: Ui.accent; strokeWidth: 1.6; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; PathPolyline { path: m.ok ? [m.c[0], m.c[1], m.c[2], m.c[3], m.c[0]] : [] } }
        ShapePath { strokeColor: Ui.accent; strokeWidth: 1.6; fillColor: "transparent"; PathPolyline { path: [m.su, m.giro] } }
    }
    Repeater {
        model: 9
        Rectangle {
            id: h
            required property int index
            readonly property point p: !m.ok ? Qt.point(0, 0) : index < 4 ? m.c[index] : index === 4 ? m.su : index === 5 ? m.mezzo(1, 2) : index === 6 ? m.mezzo(2, 3) : index === 7 ? m.mezzo(3, 0) : m.giro
            x: p.x - width / 2; y: p.y - height / 2; width: index < 4 ? 14 : index === 8 ? 16 : 11; height: width; radius: index < 4 ? 5 : width / 2
            color: index === 8 ? Ui.accent : "white"; border.width: 2; border.color: index === 8 ? "white" : Ui.accent
            visible: index < 4 || index === 8 || (index % 2 ? m.alto : m.largo) >= 70
            Accessible.ignored: true
            MouseArea {
                id: mh
                property var da: null
                anchors.fill: parent; anchors.margins: m.stretto && h.index < 4 ? 0 : -7; preventStealing: true; cursorShape: h.index === 8 ? Qt.OpenHandCursor : h.index < 4 ? (h.index % 2 ? Qt.SizeBDiagCursor : Qt.SizeFDiagCursor) : h.index % 2 ? Qt.SizeHorCursor : Qt.SizeVerCursor
                onPressed: e => { da = m.foglio.prendi() ? m.foto(mh, e.x, e.y) : null; }
                onPositionChanged: e => { if (!da) return; const q = m.foto(mh, e.x, e.y); if (h.index === 8) m.foglio.gira(da[0], da[1], q[0], q[1], !!(e.modifiers & Qt.ShiftModifier)); else m.foglio.maniglia(h.index, q[0], q[1], !!(e.modifiers & Qt.ShiftModifier)); }
                onReleased: { if (da) m.foglio.lascia(); da = null; }
            }
        }
    }
}
