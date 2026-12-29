import QtQuick

// Il cervello: ogni pagina, ogni progetto e ogni ricordo di Astro è una stella in orbita attorno all'anello di luce.
//   mostra(id)   segnali: chiudi(), apriPagina(id)      le stelle le dà Men.stelle()
// Trascina per girarci intorno, rotella per avvicinarti, un tocco apre la scheda, due la pagina
Rectangle {
    id: c
    property var stelle: []
    property int scelta: -1
    property int sopra: -1
    property string filtro: ""
    signal chiudi()
    signal apriPagina(string id)
    // la vista: quella vera insegue quella voluta
    property real giro: 0.4
    property real alto: 0.2                  // quanto si guarda dall'alto (radianti)
    property real vicino: 1
    property real altoV: 0.2
    property real vicinoV: 1
    property real giroV: NaN                 // verso dove gira da sola: porta davanti la stella scelta
    property real tempo: 0
    property real passo: 1                   // gli astri rallentano quando ne guardi uno
    property var posti: []                   // dove sono adesso: [x, y, grandezza, davanti]
    property real cy: height * (scelta >= 0 ? 0.36 : 0.47)
    Behavior on cy { NumberAnimation { duration: 700; easing.type: Easing.InOutCubic } }
    readonly property real cx: width / 2
    readonly property real u: Math.min(width, height * 1.5) / 15 * vicino       // un raggio in pixel
    readonly property real lontano: 26
    readonly property var trovate: { const w = filtro.trim().toLowerCase().split(/\s+/).filter(x => x); return w.length ? stelle.map(s => w.every(x => s.testo.indexOf(x) >= 0)) : null; }
    readonly property int quante: trovate ? trovate.filter(x => x).length : stelle.length
    readonly property int pagine: stelle.filter(s => s.tipo === "pagina").length
    readonly property int progetti: stelle.filter(s => s.tipo === "progetto").length
    color: "#04050A"; visible: false; clip: true
    gradient: Gradient { GradientStop { position: 0; color: "#0D0F18" } GradientStop { position: 0.55; color: "#050609" } GradientStop { position: 1; color: "#020203" } }

    function mostra(id) {
        stelle = prepara(Men.stelle()); scelta = -1; filtro = ""; cerca.text = ""; visible = true; vicino = 0.45; vicinoV = 1; forceActiveFocus(); disponi(0);
        if (id) { const i = stelle.findIndex(s => s.id === id); if (i >= 0) scegli(i); }
    }
    property var tolto: null                 // il ricordo appena dimenticato, finché si può rimettere
    function scorda() { const r = Men.scorda(stelle[scelta].id); if (!r.length) return; const g = giro, v = vicinoV; mostra(""); giro = g; vicino = vicinoV = v; tolto = r; via.restart(); }
    Timer { id: via; interval: 8000; onTriggered: c.tolto = null }
    Connections { target: Men; ignoreUnknownSignals: true; function onProgettiLetti() { if (c.visible) c.rileggi(); } }
    function rileggi() { const id = scelta >= 0 ? stelle[scelta].id : ""; sopra = -1; scelta = -1; stelle = prepara(Men.stelle()); scelta = id ? stelle.findIndex(s => s.id === id) : -1; disponi(0.001); }      // chi sta guardando non si sposta
    function apriStella(s) { if (s.tipo === "pagina") apriPagina(s.id); else if (s.tipo === "progetto") Men.apri_progetto(s.id); }
    // posto fisso di ogni stella: chi ha più collegamenti gira più vicino all'anello; ogni volta la stessa
    function prepara(n) {
        const caso = (t, k) => { let h = 2166136261 ^ k; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); return ((h ^ (h >>> 13)) >>> 0) % 10007 / 10007; };
        const ord = n.map((s, i) => i).sort((a, b) => n[b].legami.length - n[a].legami.length || caso(n[a].id, 1) - caso(n[b].id, 1)), r = [];
        ord.forEach((i, k) => { const s = n[i], q = n.length > 1 ? k / (n.length - 1) : 0.4;
            r[i] = { id: s.id, tipo: s.tipo, titolo: s.titolo, gruppo: s.gruppo, colore: s.colore, punti: s.punti, testo: s.testo, legami: s.legami,
                     r: 3 + 6.2 * Math.pow(q, 0.8) + caso(s.id, 2) * 0.5, a: caso(s.id, 3) * 6.2832, z: (caso(s.id, 4) - 0.5) * 0.55, m: 0.55 + Math.min(1.1, s.legami.length * 0.13) + caso(s.id, 5) * 0.25 }; });
        return r;
    }
    function dove(r, a, z) {
        const g = a + giro, X = r * Math.cos(g), Y = r * Math.sin(g), si = Math.sin(alto), co = Math.cos(alto), f = lontano / (lontano - Y * co - z * si);
        return [cx + X * f * u, cy + (Y * si - z * co) * f * u, f, Y > 0];
    }
    function disponi(dt) {
        alto += (altoV - alto) * Math.min(1, dt * 6 + (dt === 0 ? 1 : 0)); vicino += (vicinoV - vicino) * Math.min(1, dt * 4.5); passo += ((scelta >= 0 || sopra >= 0 ? 0.06 : 1) - passo) * Math.min(1, dt * 3); tempo += dt * passo;
        if (!isNaN(giroV)) { giro += (giroV - giro) * Math.min(1, dt * 3.2); if (Math.abs(giroV - giro) < 0.002) giroV = NaN; }
        const p = [];
        for (let i = 0; i < stelle.length; i++) {
            const s = stelle[i], q = dove(s.r, corre(s), s.z), o = astri.itemAt(i); p.push(q);
            if (!o) continue;
            const acceso = trovate ? trovate[i] : true, mio = i === scelta || i === sopra, vicina = scelta >= 0 && s.legami.some(l => l[0] === scelta), k = 54 * s.m * q[2] * Math.sqrt(vicino) * (mio ? 1.7 : trovate && acceso ? 1.45 : 1);
            o.width = k; o.x = q[0] - k / 2; o.y = q[1] - k / 2; o.z = q[3] ? 3 : 1;
            o.opacity = !acceso ? 0.13 : scelta >= 0 && !mio && !vicina ? 0.42 : 1;
        }
        posti = p;
        for (let i = 0; i < 150; i++) { const o = polvere.itemAt(i); if (!o) break; const q = dove(o.r, corre(o), o.h); o.x = q[0]; o.y = q[1]; o.z = q[3] ? 3 : 1; }
    }
    function corre(s) { return s.a + tempo * 0.23 / Math.pow(s.r / 3, 1.5); }      // vicino all'anello si gira più in fretta
    function scegli(i) {
        scelta = i; if (i < 0) { giroV = NaN; return; }
        const s = stelle[i], pieno = 6.283185; let d = (1.5708 + 0.42 - corre(s) - giro) % pieno; if (d > pieno / 2) d -= pieno; else if (d < -pieno / 2) d += pieno;
        giroV = giro + d; vicinoV = Math.max(0.95, Math.min(1.7, 5.6 / s.r)); altoV = Math.max(0.2, Math.min(0.42, altoV));
    }
    function tocco(x, y) {      // la stella sotto il dito, o la più vicina
        let m = -1, d = 26 * 26;
        for (let i = 0; i < posti.length; i++) { if (trovate && !trovate[i]) continue; const e = (posti[i][0] - x) * (posti[i][0] - x) + (posti[i][1] - y) * (posti[i][1] - y); if (e < d) { d = e; m = i; } }
        return m;
    }
    FrameAnimation { running: c.visible && (c.Window.active || c.vicino < 0.98); onTriggered: c.disponi(Math.min(0.05, frameTime)) }
    onWidthChanged: if (visible) disponi(0)
    onHeightChanged: if (visible) disponi(0)
    Keys.onEscapePressed: scelta >= 0 ? scegli(-1) : chiudi()
    Keys.onPressed: e => { if (e.key === Qt.Key_F && e.modifiers & Qt.ControlModifier) { cerca.input.forceActiveFocus(); e.accepted = true; } else if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && scelta >= 0) { apriStella(stelle[scelta]); e.accepted = true; } }

    MouseArea {
        id: mano
        anchors.fill: parent; hoverEnabled: true; cursorShape: pressed && mosso ? Qt.ClosedHandCursor : c.sopra >= 0 ? Qt.PointingHandCursor : Qt.ArrowCursor
        property real px; property real py; property bool mosso: false
        onPressed: e => { px = e.x; py = e.y; mosso = false; c.forceActiveFocus(); }
        onPositionChanged: e => {
            if (!pressed) { c.sopra = c.tocco(e.x, e.y); return; }
            if (!mosso && Math.abs(e.x - px) + Math.abs(e.y - py) < 5) return;
            mosso = true; c.sopra = -1; c.giroV = NaN; c.giro -= (e.x - px) / c.u * 0.16; c.altoV = Math.max(0.06, Math.min(1.1, c.altoV + (e.y - py) * 0.004)); px = e.x; py = e.y;
        }
        onExited: c.sopra = -1
        onClicked: e => { if (!mosso) c.scegli(c.tocco(e.x, e.y)); }
        onDoubleClicked: e => { const i = c.tocco(e.x, e.y); if (i >= 0) c.apriStella(c.stelle[i]); }
        onWheel: e => c.vicinoV = Math.max(0.5, Math.min(3.2, c.vicinoV * Math.pow(1.0014, e.angleDelta.y || e.pixelDelta.y * 2)))
    }
    // le orbite: cerchi visti in prospettiva. Si ridisegnano solo quando cambia la vista
    Canvas {
        id: orbite
        anchors.fill: parent; z: 0
        readonly property string vista: [c.width, c.height, c.cy.toFixed(0), c.alto.toFixed(3), c.vicino.toFixed(3), c.stelle.length].join()
        onVistaChanged: requestPaint()
        onPaint: {
            const g = getContext("2d"); g.reset(); const n = 30, si = Math.sin(c.alto), co = Math.cos(c.alto);
            for (let k = 0; k < n; k++) {
                const r = 2.75 + Math.pow(k / (n - 1), 1.25) * 9.5 + (k % 3) * 0.09;
                g.strokeStyle = "rgba(255,244,228," + (0.26 * Math.pow(1 - k / n, 0.9) + 0.05).toFixed(3) + ")"; g.lineWidth = k % 4 ? 0.8 : 1.2; g.beginPath();
                for (let i = 0; i <= 90; i++) { const a = i / 90 * 6.28319, Y = r * Math.sin(a), f = c.lontano / (c.lontano - Y * co), x = c.cx + r * Math.cos(a) * f * c.u, y = c.cy + Y * si * f * c.u; i ? g.lineTo(x, y) : g.moveTo(x, y); }
                g.stroke();
            }
        }
    }
    Image { source: Qt.resolvedUrl("3d/anello.png"); z: 2; width: c.u * 9.6; height: width * 0.625; x: c.cx - width / 2; y: c.cy - height / 2; smooth: true; mipmap: true }
    Repeater { id: polvere; model: 150
        Rectangle { required property int index; readonly property real r: 2.7 + Math.pow((index * 0.6180339) % 1, 0.7) * 10; readonly property real a: Math.abs(Math.sin(index * 12.9898) * 43758.5453) % 6.2832; readonly property real h: (Math.abs(Math.sin(index * 78.233) * 24634.6345) % 1 - 0.5) * 0.5; width: index % 5 ? 1.4 : 2.2; height: width; radius: width / 2; color: index % 7 ? "#F4EEE4" : "#9FC0FF"; opacity: 0.25 + (index * 0.5698) % 0.5 } }
    // i fili fra la stella scelta e quelle collegate
    Repeater { model: c.scelta >= 0 && c.stelle[c.scelta] ? c.stelle[c.scelta].legami.slice(0, 24) : []
        Rectangle { required property var modelData; readonly property var a: c.posti[c.scelta] || [0, 0]; readonly property var b: c.posti[modelData[0]] || a; readonly property real dx: b[0] - a[0]; readonly property real dy: b[1] - a[1]; z: 2.5
            x: a[0]; y: a[1]; width: Math.hypot(dx, dy); height: 1.2; transformOrigin: Item.TopLeft; rotation: Math.atan2(dy, dx) * 57.29578; antialiasing: true; color: modelData[1] === "parole" ? "#FFFFFF" : "#FFD9A0"; opacity: modelData[1] === "parole" ? 0.22 : 0.6 } }
    Repeater { id: astri; model: c.stelle.length
        Image { required property int index; height: width; source: Qt.resolvedUrl("3d/stella-" + ({ blu: "blu", celeste: "celeste", arancio: "arancio", verde: "verde", viola: "viola", rosa: "rosa" }[c.stelle[index] ? c.stelle[index].colore : ""] || "bianca") + ".png"); smooth: true; mipmap: true } }
    // i nomi: la stella sotto il puntatore, quella scelta, quelle vicine e quelle trovate
    Repeater { model: c.stelle.length
        Rectangle {
            id: nome
            required property int index
            readonly property bool mio: index === c.scelta || index === c.sopra
            readonly property bool vicina: c.scelta >= 0 && !!c.stelle[c.scelta] && c.stelle[c.scelta].legami.findIndex(l => l[0] === index) >= 0
            readonly property var p: serve && c.posti[index] || [0, 0]
            visible: serve && p[0] > 0 && p[0] < c.width && p[1] > 60 && p[1] < c.height
            readonly property bool serve: mio || (vicina && c.stelle[c.scelta].legami.length < 14) || (c.trovate !== null && c.quante < 14 && c.trovate[index]) || (c.trovate === null && c.scelta < 0 && c.stelle.length < 16)
            z: mio ? 6 : 5; x: Math.max(8, Math.min(c.width - width - 8, p[0] - width / 2)); y: p[1] + (mio ? 20 : 13); width: nt.width + (mio ? 28 : 12); height: mio ? 30 : 20; radius: height / 2
            color: mio ? "#1B1A24" : "transparent"; border.width: mio ? 1.4 : 0; border.color: "#E9E4DB"
            Text { id: nt; anchors.centerIn: parent; width: Math.min(implicitWidth, 260); elide: Text.ElideRight; textFormat: Text.PlainText; text: c.stelle[nome.index] ? c.stelle[nome.index].titolo : ""; color: "white"; opacity: nome.mio ? 1 : 0.8; font.family: Ui.font; font.pixelSize: nome.mio ? 13 : 11; font.weight: Font.Bold }
        } }

    // in alto: torna, titolo e ricerca
    Rectangle { x: 18; y: 18; z: 8; width: 40; height: 40; radius: height / 2; color: tm.containsMouse ? "#2B2A36" : "#1B1A24"; border.width: 1; border.color: "#3A3946"; Ic { anchors.centerIn: parent; name: "left"; size: 18; color: "white" } MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.chiudi() } }
    Column { x: 72; y: 17; z: 8; visible: c.width > 760
        Text { text: Ui.t("Il tuo cervello"); color: "white"; font.family: Ui.display; font.pixelSize: 19; font.weight: Font.Bold }
        Text { text: Ui.t("Pagine: %1", c.pagine) + (c.progetti ? " · " + Ui.t("Progetti: %1", c.progetti) : "") + (c.stelle.length > c.pagine + c.progetti ? " · " + Ui.t("Ricordi di Astro: %1", c.stelle.length - c.pagine - c.progetti) : ""); color: "#B9B4AA"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold } }
    Rectangle {
        id: cerca
        property alias text: ci.text
        property alias input: ci
        z: 8; y: 18; anchors.right: parent.right; anchors.rightMargin: 18; width: Math.min(300, parent.width - 90); height: 40; radius: height / 2; color: "#1B1A24"; border.width: ci.activeFocus ? 1.6 : 1; border.color: ci.activeFocus ? "#FFD9A0" : "#3A3946"
        Ic { x: 14; anchors.verticalCenter: parent.verticalCenter; name: "search"; size: 16; color: "#B9B4AA" }
        TextInput { id: ci; anchors.fill: parent; anchors.leftMargin: 40; anchors.rightMargin: 16; verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true; color: "white"; selectionColor: "#FFD9A0"; selectedTextColor: "#1B1A24"; font.family: Ui.font; font.pixelSize: Ui.tTesto
            onTextChanged: { c.filtro = text; if (c.scelta >= 0) c.scegli(-1); if (text !== "") c.vicinoV = 0.8; }
            Keys.onEscapePressed: { if (text !== "") text = ""; else c.forceActiveFocus(); }
            onAccepted: { const i = c.trovate ? c.trovate.indexOf(true) : -1; if (i >= 0) { c.scegli(i); c.forceActiveFocus(); } }
            Text { visible: ci.text === ""; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Accendi le stelle"); color: "#8E8A83"; font: ci.font } }
    }
    Text { visible: c.stelle.length === 0; z: 8; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.76; text: Ui.t("Ancora nessuna stella: scrivi la prima pagina."); color: "#CFCAC0"; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold }
    Text { visible: c.trovate !== null && c.quante === 0; z: 8; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.8; text: Ui.t("Non trovo niente"); color: "#CFCAC0"; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold }

    Rectangle {
        id: annulla
        visible: c.tolto !== null; z: 10; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 66; width: ta.width + tb.width + 54; height: 42; radius: height / 2; color: "#1B1A24"; border.width: 1; border.color: "#3A3946"
        Text { id: ta; x: 20; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Ricordo dimenticato"); color: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
        Text { id: tb; anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Annulla"); color: "#FFB45C"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { const r = c.tolto; Men.riporta(r); c.tolto = null; c.mostra("r" + r[0]); } }
    }

    // la scheda della stella scelta
    Rectangle {
        id: sch
        property var s: null
        readonly property var ora: c.scelta >= 0 ? c.stelle[c.scelta] || null : null
        onOraChanged: if (ora) s = ora
        z: 9; anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(560, parent.width - 36); height: corpo.height + 44; radius: Ui.rXl
        y: c.height - (ora ? height + 26 : -20); opacity: ora ? 1 : 0; visible: opacity > 0.01
        Behavior on y { NumberAnimation { duration: Ui.lungo; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Ui.medio } }
        color: "#0F0E17"; border.width: 1; border.color: "#34323F"
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
        Column {
            id: corpo
            x: 24; y: 22; width: parent.width - 48; spacing: 9
            Row { spacing: 9
                Rectangle { width: 9; height: 9; radius: height / 2; anchors.verticalCenter: parent.verticalCenter; color: sch.s && sch.s.tipo === "ricordo" ? "#FFA53D" : sch.s && sch.s.tipo === "progetto" ? "#FF7FB0" : "white" }
                Text { width: Math.min(implicitWidth, corpo.width - 60); elide: Text.ElideRight; textFormat: Text.PlainText; text: !sch.s ? "" : (sch.s.tipo === "ricordo" ? Ui.t("Ricordo di Astro") : sch.s.tipo === "progetto" ? Ui.t("Progetto") : sch.s.gruppo || Ui.t("Pagina")).toUpperCase(); color: "#A9A5B8"; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Bold; font.letterSpacing: 0.8 } }
            Text { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; textFormat: Text.PlainText; text: sch.s ? sch.s.titolo : ""; color: "white"; font.family: Ui.display; font.pixelSize: 23; font.weight: Font.Bold }
            Repeater { model: sch.s ? sch.s.punti : []
                Text { required property string modelData; width: corpo.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: "•  " + modelData; color: "#DEDBE6"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Medium } }
            Flow { width: parent.width; spacing: 7; topPadding: 4
                Repeater { model: sch.s ? sch.s.legami.slice(0, 6) : []
                    Rectangle { id: pil; required property var modelData; readonly property var d: c.stelle[modelData[0]] || null; width: pt.width + 26; height: 30; radius: height / 2; color: pm.containsMouse ? "#302E3D" : "#1D1B28"; border.width: 1; border.color: "#4A4757"
                        Text { id: pt; anchors.centerIn: parent; width: Math.min(implicitWidth, 200); elide: Text.ElideRight; textFormat: Text.PlainText; text: "→ " + (pil.d ? pil.d.titolo : ""); color: "white"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
                        MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.scegli(pil.modelData[0]) } } }
                Rectangle { visible: !!sch.s && sch.s.tipo === "pagina"; width: ap.width + 30; height: 30; radius: height / 2; color: am.containsMouse ? "#FFFFFF" : "#F3EDE2"; Text { id: ap; anchors.centerIn: parent; text: Ui.t("Apri la pagina"); color: "#15131C"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold } MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.apriPagina(sch.s.id) } }
                Rectangle { visible: !!sch.s && sch.s.tipo === "progetto"; width: pj.width + 30; height: 30; radius: height / 2; color: pjm.containsMouse ? "#FFFFFF" : "#F3EDE2"; Text { id: pj; anchors.centerIn: parent; text: Ui.t("Apri il progetto"); color: "#15131C"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold } MouseArea { id: pjm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.apriStella(sch.s) } }
                Rectangle { visible: !!sch.s && sch.s.tipo === "progetto"; width: pg.width + 30; height: 30; radius: height / 2; color: pgm.containsMouse ? "#FFFFFF" : "#F3EDE2"; Text { id: pg; anchors.centerIn: parent; text: Ui.t("Pagina del progetto"); color: "#15131C"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold } MouseArea { id: pgm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const p = Men.pagina_progetto(sch.s.id); if (p) c.apriPagina(p); } } }
                Rectangle { visible: !!sch.s && sch.s.tipo === "ricordo"; width: dm.width + 30; height: 30; radius: height / 2; color: dmm.containsMouse ? "#FFFFFF" : "#F3EDE2"; Text { id: dm; anchors.centerIn: parent; text: Ui.t("Dimentica"); color: "#15131C"; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold } MouseArea { id: dmm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.scorda() } } }
        }
    }
}
