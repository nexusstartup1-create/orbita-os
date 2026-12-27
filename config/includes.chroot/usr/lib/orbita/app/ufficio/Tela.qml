import QtQuick
import QtQuick.Controls.Basic as C
import Orbita.Ufficio 1.0
import "../ui"

// Il documento: le tessere le disegna il motore, qui si mettono in fila e sopra ci vanno cursore, selezione, righe e colonne
Item {
    id: t
    clip: true
    readonly property bool fogli: Uff.nome === "fogli"
    property real tetto: 0                 // quanto occupano gli strumenti che galleggiano sopra e sotto
    property real piede: 0
    readonly property bool scrivi: Uff.nome === "scrivi"
    readonly property bool presenta: Uff.nome === "presenta"
    readonly property real dpr: Screen.devicePixelRatio
    readonly property real k: Uff.lato / Uff.passo                      // punti per twip
    readonly property real testaX: fogli ? 52 : 0
    readonly property real testaY: fogli ? 28 : 0
    readonly property real vw: width - testaX
    readonly property real vh: height - testaY
    readonly property real bordo: fogli ? 0 : 28
    readonly property real dw: Uff.larga * k
    readonly property real dh: Uff.alta * k
    readonly property real maxX: Math.max(0, dw + 2 * bordo - vw)
    readonly property real maxY: Math.max(0, dh + 2 * bordo + tetto + piede + (scrivi ? 16 : 0) - vh)
    property real sx: 0
    property real sy: 0
    readonly property real ox: testaX + (dw + 2 * bordo < vw ? (fogli ? 0 : px((vw - dw) / 2)) : bordo)
    readonly property real oy: testaY + (presenta && dh + 2 * bordo + tetto + piede < vh ? px(tetto + (vh - tetto - piede - dh) / 2) : bordo + tetto)
    property real zoom: 1
    property bool adatta: true                                           // lo zoom segue la finestra finché non lo si tocca
    property alias tasti: tasti
    signal menu(real x, real y)
    function px(v) { return Math.round(v * dpr) / dpr; }
    function metti(z) { zoom = Math.max(0.25, Math.min(4, z)); Uff.zoom(zoom, dpr); }
    function sistema() {
        if (!Uff.pronto || !adatta || vw < 50) return;
        const tw = Uff.larga / 15, th = Uff.alta / 15;
        metti(presenta ? Math.min((vw - 72) / tw, (vh - 58 - tetto - piede) / th) : scrivi ? Math.max(0.7, Math.min(1.25, (vw - 90) / tw)) : 1);
    }
    function scorri(x, y) { sx = px(Math.max(0, Math.min(maxX, x))); sy = px(Math.max(0, Math.min(maxY, y))); vista.restart(); }
    function zoomMano(z, mx, my) { adatta = false; const dx = (mx - ox + sx) / k, dy = (my - oy + sy) / k; metti(z); scorri(dx * k + ox - mx, dy * k + oy - my); }
    // porta in vista un rettangolo del documento
    function segui(r) {
        const x = r[0] * k, y = r[1] * k, w = Math.min(r[2] * k, vw / 2), h = Math.min(r[3] * k, vh / 2); let nx = sx, ny = sy;
        if (y + oy - testaY - sy < 14 + tetto) ny = y + oy - testaY - (fogli ? 0 : 60 + tetto); else if (y + h + oy - testaY - sy > vh - 40 - piede) ny = y + h + oy - testaY - vh + (fogli ? 44 : 110 + piede);
        if (x + ox - testaX - sx < 10) nx = x + ox - testaX - (fogli ? 0 : 40); else if (x + w + ox - testaX - sx > vw - 20) nx = x + w + ox - testaX - vw + 60;
        if (nx !== sx || ny !== sy) { mossa.enabled = !fogli; scorri(nx, ny); mossa.enabled = false; }
    }
    onWidthChanged: Qt.callLater(sistema)
    onHeightChanged: Qt.callLater(sistema)
    onMaxYChanged: if (sy > maxY) scorri(sx, sy)
    onDprChanged: Uff.zoom(zoom, dpr)
    Behavior on sy { id: mossa; enabled: false; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
    Timer { id: vista; interval: 120; onTriggered: Uff.vedo((t.sx - t.ox + t.testaX) / t.k, (t.sy - t.oy + t.testaY) / t.k, t.vw / t.k, t.vh / t.k) }
    Connections {
        target: Uff
        function onAperto(e) { if (e === "") { t.adatta = true; t.sx = 0; t.sy = 0; t.sistema(); vista.restart(); tasti.forceActiveFocus(); } }
        function onPaginaCambiata() { if (t.presenta) t.sistema(); }
        function onCursoreCambiato() { if (batti.recente && Uff.cursoreVisibile) t.segui(Uff.cursore); }
        function onFoglioCambiato() { if (batti.recente && Uff.cella[4] >= 0) t.segui(Uff.cella); }
    }
    Timer { id: batti; property bool recente: running; interval: 700 }

    // ── carta ──
    Item {
        x: t.ox - t.sx; y: t.oy - t.sy
        Repeater {
            model: t.fogli ? [] : Uff.pagine
            Item {
                id: pg
                required property var modelData
                x: modelData[0] * t.k; y: modelData[1] * t.k; width: modelData[2] * t.k; height: modelData[3] * t.k
                visible: y + height > t.sy - 200 && y < t.sy + t.height + 200
                Repeater { model: 5; Rectangle { required property int index; anchors.fill: parent; anchors.margins: -index * 2.4; anchors.topMargin: -index * 2.4 + 5; anchors.bottomMargin: -index * 2.4 - 5; radius: 3 + index * 2.4; color: Ui.dark ? Qt.rgba(0, 0, 0, 0.11) : Qt.rgba(0.05, 0.16, 0.4, 0.028) } }
                Rectangle { anchors.fill: parent; anchors.margins: t.presenta ? 1 : 0; color: "white" }
            }
        }
    }
    Rectangle { visible: t.fogli; x: t.testaX; y: t.testaY; width: t.vw; height: t.vh; color: "white" }

    // ── tessere: sempre le stesse, che scorrendo cambiano posto ──
    Item {
        id: mosaico
        // le figure che escono dalla diapositiva non si vedono fuori
        x: t.presenta ? t.ox - t.sx + 1 : 0; y: t.presenta ? t.oy - t.sy + 1 : 0; width: Uff.larga * t.k - 2; height: Uff.alta * t.k - 2; clip: t.presenta
        readonly property int nc: Math.ceil(t.vw / Uff.lato) + 2
        readonly property int nr: Math.ceil(t.vh / Uff.lato) + 2
        readonly property int c0: Math.max(0, Math.floor((t.sx - t.ox + t.testaX) / Uff.lato))
        readonly property int r0: Math.max(0, Math.floor((t.sy - t.oy + t.testaY) / Uff.lato))
        Repeater {
            model: Uff.pronto ? mosaico.nc * mosaico.nr : 0
            Tessera {
                required property int index
                readonly property int i: index % mosaico.nc
                readonly property int j: Math.floor(index / mosaico.nc)
                colonna: mosaico.c0 + ((i - mosaico.c0) % mosaico.nc + mosaico.nc) % mosaico.nc
                riga: mosaico.r0 + ((j - mosaico.r0) % mosaico.nr + mosaico.nr) % mosaico.nr
                x: t.ox - t.sx + colonna * Uff.lato - mosaico.x; y: t.oy - t.sy + riga * Uff.lato - mosaico.y; width: Uff.lato; height: Uff.lato
                visible: colonna * Uff.passo < Uff.larga && riga * Uff.passo < Uff.alta
            }
        }
    }

    // ── sopra la carta ──
    Item {
        id: sopra
        x: t.ox - t.sx; y: t.oy - t.sy
        Repeater { model: Uff.selezione; Rectangle { required property var modelData; x: modelData[0] * t.k; y: modelData[1] * t.k; width: modelData[2] * t.k; height: modelData[3] * t.k; color: Ui.alpha(Ui.accent, t.fogli ? 0.12 : 0.24); radius: t.fogli ? 0 : 2 } }
        Rectangle {
            id: caret
            property bool su: true
            visible: Uff.cursoreVisibile && tasti.activeFocus && Uff.selezione.length === 0; opacity: su ? 1 : 0
            x: t.px(Uff.cursore[0] * t.k) - 0.5; y: Uff.cursore[1] * t.k; width: 2; height: Math.max(8, Uff.cursore[3] * t.k); radius: 1; color: Ui.accent
            Behavior on x { NumberAnimation { duration: 45 } }
            Timer { interval: 530; repeat: true; running: caret.visible; onTriggered: caret.su = !caret.su }
            Connections { target: Uff; function onCursoreCambiato() { caret.su = true; } }
        }
        // la cella di adesso e l'angolo che copia trascinando
        Rectangle {
            visible: t.fogli && Uff.cella[4] >= 0; color: "transparent"; border.width: 2; border.color: Ui.accent; radius: 2
            readonly property var r: Uff.area.length === 4 ? Uff.area : Uff.cella
            x: r[0] * t.k - 1; y: r[1] * t.k - 1; width: r[2] * t.k + 2; height: r[3] * t.k + 2
            Behavior on x { NumberAnimation { duration: 70; easing.type: Easing.OutCubic } } Behavior on y { NumberAnimation { duration: 70; easing.type: Easing.OutCubic } }
            Rectangle { visible: Uff.maniglia.length === 4; anchors.horizontalCenter: parent.right; anchors.verticalCenter: parent.bottom; width: 9; height: 9; radius: 3; color: Ui.accent; border.width: 1.5; border.color: "white" }
        }
        // l'oggetto scelto (immagine, forma, grafico): cornice e maniglie
        Item {
            id: og
            readonly property bool c_e: Uff.oggetto.w !== undefined && Uff.oggetto.w > 0
            property real dx: 0; property real dy: 0; property real dl: 0; property real da: 0
            visible: c_e
            x: c_e ? Uff.oggetto.x * t.k + dx : 0; y: c_e ? Uff.oggetto.y * t.k + dy : 0; width: c_e ? Uff.oggetto.w * t.k + dl : 0; height: c_e ? Uff.oggetto.h * t.k + da : 0
            Connections { target: Uff; function onOggettoCambiato() { og.dx = og.dy = og.dl = og.da = 0; } }
            Rectangle { anchors.fill: parent; anchors.margins: -1; color: "transparent"; border.width: 2; border.color: Ui.accent; radius: 2 }
            Repeater {
                model: [[0, 0], [0.5, 0], [1, 0], [0, 0.5], [1, 0.5], [0, 1], [0.5, 1], [1, 1]]
                Rectangle {
                    id: h
                    required property var modelData
                    x: modelData[0] * og.width - 6; y: modelData[1] * og.height - 6; width: 12; height: 12; radius: 6; color: "white"; border.width: 2; border.color: Ui.accent; z: 3
                    scale: hm.containsMouse || hm.pressed ? 1.25 : 1; Behavior on scale { NumberAnimation { duration: 90 } }
                    MouseArea {
                        id: hm
                        property point da
                        anchors.fill: parent; anchors.margins: -5; hoverEnabled: true; preventStealing: true
                        cursorShape: h.modelData[0] === 0.5 ? Qt.SizeVerCursor : h.modelData[1] === 0.5 ? Qt.SizeHorCursor : h.modelData[0] === h.modelData[1] ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
                        onPressed: m => { da = mapToItem(sopra, m.x, m.y); Uff.afferra(0, (Uff.oggetto.x + h.modelData[0] * Uff.oggetto.w), (Uff.oggetto.y + h.modelData[1] * Uff.oggetto.h)); }
                        onPositionChanged: m => { if (!pressed) return; const q = mapToItem(sopra, m.x, m.y); let vx = q.x - da.x, vy = q.y - da.y; const angolo = h.modelData[0] !== 0.5 && h.modelData[1] !== 0.5;
                            if (angolo) { const s = Uff.oggetto.h / Uff.oggetto.w, sg = h.modelData[0] === h.modelData[1] ? 1 : -1; vy = vx * s * sg; }
                            if (h.modelData[0] === 0) { og.dx = vx; og.dl = -vx; } else if (h.modelData[0] === 1) og.dl = vx;
                            if (h.modelData[1] === 0) { og.dy = vy; og.da = -vy; } else if (h.modelData[1] === 1) og.da = vy; }
                        onReleased: { const o = Uff.oggetto, X = h.modelData[0] === 0 ? og.dx : og.dl, Y = h.modelData[1] === 0 ? og.dy : og.da;
                            Uff.afferra(1, o.x + h.modelData[0] * o.w + X / t.k, o.y + h.modelData[1] * o.h + Y / t.k); }
                    }
                }
            }
        }
    }

    // ── mano ──
    MouseArea {
        id: ma
        anchors.fill: parent; anchors.leftMargin: t.testaX; anchors.topMargin: t.testaY; z: -0.5
        acceptedButtons: Qt.LeftButton | Qt.RightButton; hoverEnabled: true
        property int volte: 1; property double prima: 0; property point dove; property bool trascina: false
        cursorShape: t.fogli ? Qt.ArrowCursor : og.c_e ? Qt.ArrowCursor : Qt.IBeamCursor
        function doc(m) { return [Math.round((m.x + t.testaX - t.ox + t.sx) / t.k), Math.round((m.y + t.testaY - t.oy + t.sy) / t.k)]; }
        onPressed: m => {
            tasti.forceActiveFocus(); const n = Date.now();
            volte = n - prima < 420 && Math.hypot(m.x - dove.x, m.y - dove.y) < 6 ? Math.min(3, volte + 1) : 1; prima = n; dove = Qt.point(m.x, m.y); trascina = false;
            const p = doc(m); Uff.mouse(0, p[0], p[1], volte, m.button, m.modifiers);
            if (m.button === Qt.RightButton) t.menu(m.x + t.testaX, m.y + t.testaY);
        }
        onPositionChanged: m => {
            if (!pressed) return; const p = doc(m); if (!trascina && Math.hypot(m.x - dove.x, m.y - dove.y) < 4) return; trascina = true; Uff.mouse(2, p[0], p[1], 1, 1, m.modifiers);
            spinta.y = m.y < 0 ? -1 : m.y > height ? 1 : 0; spinta.x = m.x < 0 ? -1 : m.x > width ? 1 : 0; spinta.mx = m.x; spinta.my = m.y;
        }
        onReleased: m => { spinta.x = spinta.y = 0; const p = doc(m); Uff.mouse(1, p[0], p[1], volte, m.button, m.modifiers); }
        onWheel: w => {
            if (w.modifiers & Qt.ControlModifier) { t.zoomMano(t.zoom * Math.pow(1.0014, w.angleDelta.y), w.x + t.testaX, w.y + t.testaY); return; }
            const fine = w.pixelDelta.x !== 0 || w.pixelDelta.y !== 0; let dx = fine ? w.pixelDelta.x : w.angleDelta.x * 0.75, dy = fine ? w.pixelDelta.y : w.angleDelta.y * 0.75;
            if (w.modifiers & Qt.ShiftModifier && dx === 0) { dx = dy; dy = 0; }
            if (t.presenta && t.maxY === 0) { rot.va(dy); return; }
            t.scorri(t.sx - dx, t.sy - dy);
        }
    }
    // rotella sulle diapositive intere: passa a quella dopo
    QtObject { id: rot; property real s: 0; property double prima: 0; function va(d) { const n = Date.now(); if (n - prima < 260) return; s += d; if (Math.abs(s) >= 100) { Uff.vaiParte(Uff.parte + (s < 0 ? 1 : -1)); s = 0; prima = n; } } }
    // trascinando fuori dal bordo si scorre da soli
    Timer { id: spinta; property int x: 0; property int y: 0; property real mx; property real my; interval: 40; repeat: true; running: x !== 0 || y !== 0
        onTriggered: { t.scorri(t.sx + x * 22, t.sy + y * 22); const p = ma.doc({ x: mx, y: my }); Uff.mouse(2, p[0], p[1], 1, 1, 0); } }
    Tastiera {
        id: tasti
        x: t.ox - t.sx + Uff.cursore[0] * t.k; y: t.oy - t.sy + Uff.cursore[1] * t.k; width: 1; height: Math.max(1, Uff.cursore[3] * t.k); punto: Qt.rect(0, 0, 1, height)
        focus: true
        onPremuto: batti.restart()
        onScritto: batti.restart()
    }

    // ── righe e colonne ──
    Item {
        visible: t.fogli; anchors.fill: parent
        component Testa: Rectangle {
            id: h
            property bool colonne: true
            required property var modelData
            readonly property bool on: { const a = Uff.area.length === 4 ? Uff.area : Uff.cella, i = colonne ? 0 : 1; return Uff.cella[4] >= 0 && modelData[1] + modelData[2] > a[i] + 8 && modelData[1] < a[i] + a[i + 2] - 8; }
            color: on ? Ui.accent : hm.containsMouse ? Ui.hover : "transparent"
            Rectangle { x: h.colonne ? parent.width - 1 : 0; y: h.colonne ? 6 : parent.height - 1; width: h.colonne ? 1 : parent.width; height: h.colonne ? parent.height - 12 : 1; color: Ui.line }
            Text { anchors.centerIn: parent; text: h.colonne ? lettere(h.modelData[0]) : h.modelData[0] + 1; color: h.on ? (Ui.dark ? "#0A1410" : "white") : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: h.on ? Font.Bold : Font.DemiBold
                function lettere(n) { let s = ""; for (n = n + 1; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; } }
            MouseArea { id: hm; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onPressed: m => { tasti.forceActiveFocus(); const mod = (m.modifiers & Qt.ShiftModifier ? 4096 : 0) + (m.modifiers & Qt.ControlModifier ? 8192 : 0);
                    if (h.colonne) Uff.uno("SelectColumn", { Col: ["unsigned short", h.modelData[0]], Modifier: ["unsigned short", mod] }); else Uff.uno("SelectRow", { Row: ["long", h.modelData[0]], Modifier: ["unsigned short", mod] });
                    if (m.button === Qt.RightButton) t.menuTesta(h.colonne, h.modelData[0], mapToItem(t, m.x, m.y)); } }
            // il bordo si trascina per cambiare misura, doppio clic la adatta
            MouseArea { property real da: 0; property real v: 0; x: h.colonne ? parent.width - 5 : 0; y: h.colonne ? 0 : parent.height - 4; width: h.colonne ? 9 : parent.width; height: h.colonne ? parent.height : 8; cursorShape: h.colonne ? Qt.SplitHCursor : Qt.SplitVCursor; preventStealing: true
                onPressed: m => { const p = mapToItem(t, m.x, m.y); da = h.colonne ? p.x : p.y; v = 0; guida.colonne = h.colonne; guida.a = da; guida.visible = true; }
                onPositionChanged: m => { const p = mapToItem(t, m.x, m.y); v = (h.colonne ? p.x : p.y) - da; guida.a = da + v; }
                onReleased: { guida.visible = false; if (Math.abs(v) < 2) return; const mm = Math.max(60, Math.round((h.modelData[2] + v / t.k) * 2540 / 1440));
                    if (h.colonne) Uff.uno("ColumnWidth", { ColumnWidth: ["unsigned short", mm], Column: ["unsigned short", h.modelData[0] + 1] }); else Uff.uno("RowHeight", { RowHeight: ["unsigned short", mm], Row: ["long", h.modelData[0] + 1] }); }
                onDoubleClicked: { if (h.colonne) Uff.uno("SetOptimalColumnWidthDirect"); else Uff.uno("SetOptimalRowHeight", { aExtraHeight: ["unsigned short", 0] }); } }
        }
        Rectangle { width: parent.width; height: t.testaY; color: Ui.side
            Item { x: t.testaX; width: t.vw; height: parent.height; clip: true
                Repeater { model: { Uff.formula; return t.fogli && Uff.pronto ? Uff.righello(true, t.sx / t.k, (t.sx + t.vw) / t.k) : []; } delegate: Testa { colonne: true; x: modelData[1] * t.k - t.sx; width: modelData[2] * t.k; height: t.testaY } } } }
        Rectangle { y: t.testaY; width: t.testaX; height: t.vh; color: Ui.side
            Item { anchors.fill: parent; clip: true
                Repeater { model: { Uff.formula; return t.fogli && Uff.pronto ? Uff.righello(false, t.sy / t.k, (t.sy + t.vh) / t.k) : []; } delegate: Testa { colonne: false; y: modelData[1] * t.k - t.sy; height: modelData[2] * t.k; width: t.testaX } } } }
        Rectangle { width: t.testaX; height: t.testaY; color: Ui.side; MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Uff.uno("SelectAll") } Rectangle { anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; width: 9; height: 9; radius: 2.5; color: Ui.line } }
        Rectangle { x: t.testaX - 1; width: 1; height: parent.height; color: Ui.line } Rectangle { y: t.testaY - 1; width: parent.width; height: 1; color: Ui.line }
        Rectangle { id: guida; property bool colonne: true; property real a: 0; visible: false; color: Ui.accent; x: colonne ? a : 0; y: colonne ? 0 : a; width: colonne ? 2 : parent.width; height: colonne ? parent.height : 2 }
    }
    signal menuTesta(bool colonne, int n, point p)

    // ── barre di scorrimento ──
    component Barra: C.ScrollBar { id: b; visible: size < 1; minimumSize: 0.06; policy: C.ScrollBar.AlwaysOn; background: Item {} contentItem: Rectangle { implicitWidth: 7; implicitHeight: 7; radius: 4; color: Ui.alpha(t.fogli ? "#131A26" : Ui.ink, b.pressed ? 0.45 : b.hovered ? 0.34 : 0.2) } }
    Barra { orientation: Qt.Vertical; anchors.right: parent.right; y: t.testaY; height: t.vh; size: t.vh / (t.maxY + t.vh); position: t.sy / (t.maxY + t.vh); onPositionChanged: if (pressed) t.scorri(t.sx, position * (t.maxY + t.vh)) }
    Barra { orientation: Qt.Horizontal; anchors.bottom: parent.bottom; x: t.testaX; width: t.vw; size: t.vw / (t.maxX + t.vw); position: t.sx / (t.maxX + t.vw); onPositionChanged: if (pressed) t.scorri(position * (t.maxX + t.vw), t.sy) }
}
