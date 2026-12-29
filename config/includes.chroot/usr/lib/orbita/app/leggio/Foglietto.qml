import QtQuick
import "../ui"

// Una pagina nella finestra. Tutto quello che ci sta sopra (parole, segni, campi) è nelle misure della pagina: ingrandisce e gira con lei.
Item {
    id: f
    required property var fin
    property int i: -1
    property real ing: 1
    readonly property var p: fin.pagine[i] || null
    readonly property bool storta: p !== null && p.g % 180 !== 0
    readonly property real k: p ? ing * fin.fattore(p) : 1
    readonly property int s: p ? p.s : -1
    readonly property int n: p ? p.n : -1
    readonly property string chiave: p ? fin.chiave(p, ing) : ""
    readonly property string piccola: p ? fin.piccola(p) : ""
    property string vista: ""
    property string vistaPiccola: ""
    property bool rotta: false
    property var parole: []
    property var segni: []
    property var campi: []
    property var link: []
    property var fatto: null                 // il segno che si sta tracciando
    property string preso: ""                // quello che si sta spostando
    property bool allarga: false
    property var su: null                    // il collegamento sotto il mouse
    width: p ? (storta ? p.h : p.w) * k : 10; height: p ? (storta ? p.w : p.h) * k : 10
    visible: i >= 0 && p !== null
    Accessible.role: Accessible.Document; Accessible.name: Ui.t("Pagina %1 di %2", String(i + 1), String(fin.pagine.length)); Accessible.ignored: !visible

    function guarda() { if (chiave !== "" && Leg.ce(chiave)) vista = chiave; if (piccola !== "" && Leg.ce(piccola)) vistaPiccola = piccola; rotta = chiave !== "" && Leg.rotta(chiave); }
    function leggi() { parole = i >= 0 ? Leg.parole(i) : []; }
    function rileggi() { segni = i >= 0 ? Leg.segni(i) : []; const c = i >= 0 ? Leg.campi(i) : []; if (JSON.stringify(c) !== JSON.stringify(campi)) campi = c; link = i >= 0 ? Leg.link(i) : []; }
    readonly property string chi: p ? p.id : ""
    onChiChanged: { vista = ""; vistaPiccola = ""; fatto = null; preso = ""; su = null; campi = []; guarda(); rileggi(); leggi(); }
    onChiaveChanged: guarda()
    onIChanged: rileggi()
    Connections {
        target: Leg
        function onVisto(k, ok) { if (k === f.chiave) { if (ok) f.vista = k; else f.rotta = true; } else if (k === f.piccola && ok) f.vistaPiccola = k; }
        function onTestoPronto(s, n) { if (s === f.s && n === f.n) f.leggi(); }
        function onCambiato() { f.rileggi(); }
    }

    // ── misure ──
    function qui(m) { const q = ma.mapToItem(carta, m.x, m.y); return [Math.max(0, Math.min(p.w, q.x / k)), Math.max(0, Math.min(p.h, q.y / k))]; }
    function parolaA(x, y, vicina) {
        let b = -1, d = 1e9;
        for (let j = 0; j < parole.length; j++) {
            const w = parole[j], ex = x < w[0] ? w[0] - x : x > w[0] + w[2] ? x - w[0] - w[2] : 0, ey = y < w[1] ? w[1] - y : y > w[1] + w[3] ? y - w[1] - w[3] : 0;
            if (ex === 0 && ey === 0) return j;
            const v = w[3] > w[2] * 2 ? ex * 4 + ey : ex + ey * 4; if (v < d) { d = v; b = j; }
        }
        return vicina ? b : -1;
    }
    // i riquadri delle parole da a a b, uno per riga
    function righe(a, b) {
        const r = []; let l = -1;
        for (let j = Math.max(0, a); j <= b && j < parole.length; j++) {
            const w = parole[j];
            if (w[4] === l) { const o = r[r.length - 1], x = Math.max(o[0] + o[2], w[0] + w[2]), y = Math.max(o[1] + o[3], w[1] + w[3]); o[0] = Math.min(o[0], w[0]); o[1] = Math.min(o[1], w[1]); o[2] = x - o[0]; o[3] = y - o[1]; }
            else { r.push([w[0], w[1], w[2], w[3]]); l = w[4]; }
        }
        return r;
    }
    readonly property var scelte: {
        const a = fin.selA, b = fin.selB; if (!a || !b || i < 0) return [];
        const g = a.p > b.p || (a.p === b.p && a.w > b.w), x = g ? b : a, y = g ? a : b;
        return i < x.p || i > y.p ? [] : righe(i === x.p ? x.w : 0, i === y.p ? y.w : parole.length - 1);
    }
    function segnoA(q) { for (let j = segni.length - 1; j >= 0; j--) { const r = rs.itemAt(j); if (!r) continue; const b = r.ingombro, o = 3 / k; if (q[0] >= b.x - o && q[0] <= b.x + b.width + o && q[1] >= b.y - o && q[1] <= b.y + b.height + o && (r.tipo !== "penna" && r.tipo !== "freccia" || vicino(segni[j].pts, q, 6 / k + segni[j].s))) return segni[j]; } return null; }
    function vicino(pp, q, o) { for (let j = 0; j < pp.length - 1; j++) { const a = pp[j], b = pp[j + 1], L = Math.pow(b[0] - a[0], 2) + Math.pow(b[1] - a[1], 2), t = L ? Math.max(0, Math.min(1, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / L)) : 0; if (Math.hypot(q[0] - a[0] - t * (b[0] - a[0]), q[1] - a[1] - t * (b[1] - a[1])) <= o) return true; } return false; }
    function linkA(q) { return link.find(l => q[0] >= l[0][0] && q[0] <= l[0][0] + l[0][2] && q[1] >= l[0][1] && q[1] <= l[0][1] + l[0][3] && (l[1] !== "" || l[2] >= 0)) || null; }

    Rectangle { anchors.fill: parent; anchors.margins: -1; color: Ui.dark ? "#0A0E16" : "#C9D5E6"; radius: 2 }
    Item {
        id: carta
        readonly property real w: f.p ? f.p.w : 10
        readonly property real h: f.p ? f.p.h : 10
        anchors.centerIn: parent; width: w * f.k; height: h * f.k; rotation: f.p ? f.p.g : 0
        Rectangle { anchors.fill: parent; color: "white" }
        Image { anchors.fill: parent; visible: f.vista === "" && source !== ""; source: f.vistaPiccola !== "" ? "image://leggio/" + f.vistaPiccola : ""; cache: false; smooth: true }
        Image { anchors.fill: parent; visible: f.vista !== ""; source: f.vista !== "" ? "image://leggio/" + f.vista : ""; cache: false; smooth: true }
        Image { id: nitida; readonly property var t: f.fin.lente && f.fin.lente.i === f.i ? f.fin.lente : null; property string pronta: ""; visible: t !== null && pronta === t.k; x: t ? t.x : 0; y: t ? t.y : 0; width: t ? t.w : 0; height: t ? t.h : 0; source: visible ? "image://leggio/" + pronta : ""; cache: false; smooth: true
            onTChanged: if (t && Leg.ce(t.k)) pronta = t.k
            Connections { target: Leg; function onVisto(k, ok) { if (ok && f.fin.lente && f.fin.lente.i === f.i && k === f.fin.lente.k) nitida.pronta = k; } } }
        Text { visible: f.rotta && f.vista === ""; anchors.centerIn: parent; width: parent.width * .8; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; text: Ui.t("Questa pagina non si riesce a disegnare."); color: "#5A6678"; font.family: Ui.font; font.pixelSize: 14 }

        // tutto quello che sta sopra la pagina, in punti
        Item {
            id: strato
            width: carta.w; height: carta.h; scale: f.k; transformOrigin: Item.TopLeft
            Repeater { model: f.fin.trovatiQui(f.chi)
                Rectangle { required property var modelData; x: modelData.r[0] - 1; y: modelData.r[1]; width: modelData.r[2] + 2; height: modelData.r[3]; radius: 2; color: modelData.n === f.fin.trovato ? "#FF8A1E" : "#FFD24A"; opacity: modelData.n === f.fin.trovato ? .55 : .4 } }
            Repeater { model: f.scelte; Rectangle { required property var modelData; x: modelData[0]; y: modelData[1]; width: modelData[2]; height: modelData[3]; color: "#1F7CF0"; opacity: .3 } }
            Repeater {
                id: rs
                model: f.segni
                Segno { required property var modelData; m: modelData; k: f.k; scelto: f.fin.segno === modelData.id; visible: f.fin.scriveSu !== modelData.id
                    dx: f.preso === modelData.id && !f.allarga ? ma.dx : 0; dy: f.preso === modelData.id && !f.allarga ? ma.dy : 0
                    Accessible.role: Accessible.StaticText; Accessible.name: f.fin.nomeSegno(modelData.k) + (modelData.t ? ": " + modelData.t : "") }
            }
            Segno { visible: f.fatto !== null; m: f.fatto || ({}); k: f.k }
        }
    }

    // ── mouse ──
    MouseArea {
        id: ma
        property var da: null
        property real dx: 0
        property real dy: 0
        property bool mosso: false
        property bool testo: false
        anchors.fill: parent; hoverEnabled: true; preventStealing: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
        readonly property string at: f.fin.attrezzo
        cursorShape: at === "mano" ? (f.su ? Qt.PointingHandCursor : sopra ? Qt.IBeamCursor : Qt.ArrowCursor) : at === "testo" ? Qt.IBeamCursor : Qt.CrossCursor
        property bool sopra: false
        onPressed: m => {
            const q = f.qui(m); da = q; dx = dy = 0; mosso = false; testo = false; f.fin.fuocoPagina(f.i);
            if (m.button === Qt.RightButton) { const s = f.segnoA(q); f.fin.menuPagina(f, s, f.linkA(q), mapToItem(null, m.x, m.y)); return; }
            if (at === "mano") {
                const s = f.segnoA(q);
                if (s) { f.fin.scegliSegno(f.i, s); if (f.fin.puo) { const v = rs.itemAt(f.segni.indexOf(s)); f.preso = s.id; f.allarga = (s.k === "firma" || s.k === "nascondi") && q[0] > v.ingombro.x + v.ingombro.width - 12 / f.k && q[1] > v.ingombro.y + v.ingombro.height - 12 / f.k; } return; }
                f.fin.scegliSegno(-1, null);
                if (m.modifiers & Qt.ShiftModifier && f.fin.selA) { const j = f.parolaA(q[0], q[1], true); if (j >= 0) f.fin.selB = { p: f.i, w: j }; testo = true; return; }
                f.fin.selA = f.fin.selB = null; const j = f.parolaA(q[0], q[1], false); testo = f.parole.length > 0 && !f.linkA(q); if (testo) f.fin.selDa = j >= 0 ? { p: f.i, w: j } : { p: f.i, w: f.parolaA(q[0], q[1], true) };
            } else if (["evidenzia", "sottolinea", "barra"].includes(at)) { testo = f.parolaA(q[0], q[1], false) >= 0; f.fin.selDa = testo ? { p: f.i, w: f.parolaA(q[0], q[1], true) } : null; }
            else if (at === "penna") f.fatto = { k: "penna", c: String(f.fin.tinta), s: f.fin.grosso, pts: [q] };
            else if (at === "testo") { const s = f.segnoA(q); f.fin.scrivi(f, s && s.k === "testo" ? s : null, q); da = null; }
            else if (at === "nota") { f.fin.nota(f, null, [Math.max(0, Math.min(f.p.w - 22, q[0] - 4)), Math.max(0, Math.min(f.p.h - 22, q[1] - 18))]); da = null; }
            else if (at === "firma") { f.fin.posaFirma(f, q); da = null; }
        }
        onPositionChanged: m => {
            const q = f.qui(m);
            if (!pressed) { f.su = at === "mano" ? f.linkA(q) : null; sopra = at === "mano" && f.parolaA(q[0], q[1], false) >= 0; return; }
            if (!da || !(pressedButtons & Qt.LeftButton)) return;
            if (!mosso && Math.hypot(q[0] - da[0], q[1] - da[1]) * f.k < 4) return;
            mosso = true;
            if (f.preso !== "") {
                dx = q[0] - da[0]; dy = q[1] - da[1];
                if (f.allarga) { const s = f.segni.find(x => x.id === f.preso), r = s.h / s.w; let w = Math.max(12, s.w + dx), h = s.k === "firma" ? w * r : Math.max(6, s.h + dy); f.fatto = Object.assign({}, s, { w: w, h: h }); }
            } else if (at === "mano" || ["evidenzia", "sottolinea", "barra"].includes(at)) {
                if (testo) { const g = mapToItem(f.fin.contentItem, m.x, m.y); f.fin.tiraSelezione(g.x, g.y); }
                else if (at !== "mano") f.fatto = { k: at, c: String(f.fin.tinta), rr: [[Math.min(da[0], q[0]), Math.min(da[1], q[1]), Math.abs(q[0] - da[0]), Math.abs(q[1] - da[1])]] };
            } else if (at === "penna") { const l = f.fatto.pts[f.fatto.pts.length - 1]; if (Math.hypot(q[0] - l[0], q[1] - l[1]) * f.k > 2.5) f.fatto = Object.assign({}, f.fatto, { pts: f.fatto.pts.concat([q]) }); }
            else if (at === "freccia") f.fatto = { k: "freccia", c: String(f.fin.tinta), s: f.fin.grosso, pts: [da, q] };
            else if (at === "nascondi") f.fatto = { k: "nascondi", x: Math.min(da[0], q[0]), y: Math.min(da[1], q[1]), w: Math.abs(q[0] - da[0]), h: Math.abs(q[1] - da[1]) };
        }
        onReleased: m => {
            f.fin.fermaTiro(); const q = f.qui(m), t = f.fatto, pr = f.preso; const vecchio = pr !== "" ? f.segni.find(x => x.id === pr) : null; f.preso = ""; f.fatto = null;
            if (m.button !== Qt.LeftButton || !da) return;
            if (vecchio) {
                if (mosso && f.allarga) Leg.cambiaSegno(f.i, pr, { w: t.w, h: t.h });
                else if (mosso && vecchio.x !== undefined) Leg.cambiaSegno(f.i, pr, { x: vecchio.x + dx, y: vecchio.y + dy });
                else if (mosso && vecchio.pts) Leg.cambiaSegno(f.i, pr, { pts: vecchio.pts.map(a => [a[0] + dx, a[1] + dy]) });
                else if (!mosso && vecchio.k === "nota") f.fin.nota(f, vecchio, null);
                f.allarga = false; dx = dy = 0; return;
            }
            if (at === "mano") { const l = !mosso ? f.linkA(q) : null; if (l) f.fin.segui(l); return; }
            if (testo) { f.fin.segnaTesto(at); return; }
            if (t && mosso && t.k === "nascondi" && t.h < 6 && f.parolaA(da[0], da[1], false) >= 0) { f.fin.selDa = f.fin.selA = { p: f.i, w: f.parolaA(da[0], da[1], true) }; f.fin.selB = { p: f.i, w: f.parolaA(q[0], q[1], true) }; f.fin.segnaTesto("nascondi"); return; }          // tirato lungo una riga: copre le parole
            if (t && (t.k === "penna" || mosso) && !(t.rr && (t.rr[0][2] < 2 || t.rr[0][3] < 2)) && !(t.k === "nascondi" && (t.w < 2 || t.h < 2))) Leg.aggiungiSegno(f.i, t);
        }
        onDoubleClicked: m => {
            if (at !== "mano" || m.button !== Qt.LeftButton) return;
            const q = f.qui(m), s = f.segnoA(q); f.preso = "";
            if (s) { if (s.k === "testo") f.fin.scrivi(f, s, q); return; }
            const j = f.parolaA(q[0], q[1], false); if (j >= 0) { f.fin.selA = { p: f.i, w: j }; f.fin.selB = { p: f.i, w: j }; }
        }
        onCanceled: { f.fatto = null; f.preso = ""; }
        onExited: f.su = null
    }

    // ── i campi da compilare ──
    Item {
        anchors.centerIn: parent; width: carta.width; height: carta.height; rotation: carta.rotation
        Item {
            width: carta.w; height: carta.h; scale: f.k; transformOrigin: Item.TopLeft; enabled: f.fin.attrezzo === "mano" && f.fin.puo
            Repeater {
                model: f.campi.length          // il numero e non l'elenco: scrivendo in un campo gli altri restano dove sono, e il Tab li trova
                Item {
                    id: c
                    required property int index
                    readonly property var d: f.campi[index] || ({ r: [0, 0, 1, 1], k: "", v: "", nome: "", chiuso: true })
                    readonly property string nome: d.aiuto || d.nome
                    x: d.r[0]; y: d.r[1]; width: d.r[2]; height: d.r[3]; visible: !d.chiuso && f.fin.puo
                    readonly property bool testo: d.k === "testo"
                    readonly property color fondo: "#E6F0FF"
                    readonly property real g: d.g > 0 ? d.g : d.righe ? 12 : Math.max(4, Math.min(12, height * .68))
                    function metti(v) { Leg.compila(f.i, d.nome, v); }
                    Rectangle { anchors.fill: parent; visible: c.testo || c.d.k === "elenco"; color: c.fondo; border.width: tx.activeFocus || ta.activeFocus || te.activeFocus ? 1.4 : .6; border.color: tx.activeFocus || ta.activeFocus || te.activeFocus ? "#1F7CF0" : "#9DBDEB" }
                    TextInput {
                        id: tx
                        visible: c.testo && !c.d.righe; anchors.fill: parent; anchors.leftMargin: 2; anchors.rightMargin: 2; clip: true; verticalAlignment: TextInput.AlignVCenter; horizontalAlignment: [TextInput.AlignLeft, TextInput.AlignHCenter, TextInput.AlignRight][c.d.al || 0] || TextInput.AlignLeft
                        text: visible ? c.d.v : ""; color: "#101828"; font.family: "Manrope"; font.weight: Font.Medium; font.pixelSize: Math.max(1, Math.round(c.g)); selectByMouse: true; selectionColor: "#1F7CF0"; maximumLength: c.d.max > 0 ? c.d.max : 32767; echoMode: c.d.segreto ? TextInput.Password : TextInput.Normal
                        activeFocusOnTab: visible; onActiveFocusChanged: if (activeFocus) f.fin.fuocoPagina(f.i); onEditingFinished: c.metti(text); Keys.onEscapePressed: { text = Qt.binding(() => c.d.v); f.fin.torna(); }
                        Accessible.role: Accessible.EditableText; Accessible.name: c.nome
                    }
                    Flickable {
                        visible: c.testo && c.d.righe === true; anchors.fill: parent; anchors.margins: 1; clip: true; contentHeight: te.implicitHeight; interactive: contentHeight > height; boundsBehavior: Flickable.StopAtBounds
                        TextEdit {
                            id: te
                            width: parent.width; height: Math.max(implicitHeight, parent.height); leftPadding: 1; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; text: c.testo && c.d.righe ? c.d.v : ""; color: "#101828"; font.family: "Manrope"; font.weight: Font.Medium; font.pixelSize: Math.max(1, Math.round(c.g)); selectByMouse: true; selectionColor: "#1F7CF0"
                            activeFocusOnTab: c.testo && c.d.righe === true; onActiveFocusChanged: if (!activeFocus) c.metti(text); else f.fin.fuocoPagina(f.i); KeyNavigation.priority: KeyNavigation.BeforeItem; Keys.onTabPressed: nextItemInFocusChain().forceActiveFocus(); Keys.onEscapePressed: { text = Qt.binding(() => c.d.v); f.fin.torna(); }
                            Accessible.role: Accessible.EditableText; Accessible.name: c.nome
                        }
                    }
                    Rectangle {
                        readonly property bool acceso: (c.d.k === "spunta" || c.d.k === "scelta1") && c.d.v === c.d.on
                        visible: c.d.k === "spunta" || c.d.k === "scelta1"; anchors.centerIn: parent; width: Math.min(c.width, c.height); height: width; radius: c.d.k === "scelta1" ? width / 2 : width * .18; color: acceso ? "#1F7CF0" : c.fondo; border.width: .8; border.color: "#5E93DE"
                        Ic { visible: parent.acceso && c.d.k === "spunta"; anchors.centerIn: parent; size: parent.width * .82; stroke: 3; name: "check"; color: "white" }
                        Rectangle { visible: parent.acceso && c.d.k === "scelta1"; anchors.centerIn: parent; width: parent.width * .42; height: width; radius: width / 2; color: "white" }
                        Tasto { ruolo: c.d.k === "spunta" ? Accessible.CheckBox : Accessible.RadioButton; acceso: parent.acceso; nome: c.nome; border.width: activeFocus ? 1.6 : 0; anchors.margins: -2; onPremuto: tocca.fai() }
                        MouseArea { id: tocca; anchors.fill: parent; anchors.margins: -2; cursorShape: Qt.PointingHandCursor; function fai() { c.metti(parent.acceso ? (c.d.k === "spunta" ? "" : c.d.v) : c.d.on); } onClicked: fai() }
                    }
                    Item {
                        id: el
                        visible: c.d.k === "elenco"; anchors.fill: parent
                        function apri() { const q = el.mapToItem(f.fin.menu, 0, el.height); f.fin.menu.show(q.x, q.y + 2, (c.d.op || []).slice(0, 14).map(o => [o[1], o[0] === c.d.v ? "check" : "", () => c.metti(o[0])])); }
                        Text { x: 2; width: parent.width - 14; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: { const o = (c.d.op || []).find(o => o[0] === c.d.v); return o ? o[1] : c.d.v || ""; } color: "#101828"; font.family: "Manrope"; font.weight: Font.Medium; font.pixelSize: Math.max(1, Math.round(c.g)) }
                        Ic { anchors.right: parent.right; anchors.rightMargin: 2; anchors.verticalCenter: parent.verticalCenter; name: "right"; rotation: 90; size: Math.min(10, c.height * .6); color: "#4B5668" }
                        Tasto { id: ta; radius: 0; ruolo: Accessible.ComboBox; nome: c.nome; border.width: 0; onPremuto: el.apri() }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: el.apri() }
                    }
                    Rectangle {
                        visible: c.d.k === "firma" && c.d.v === "" && !f.segni.some(s => s.k === "firma" && s.x < c.d.r[0] + c.d.r[2] && s.x + s.w > c.d.r[0] && s.y < c.d.r[1] + c.d.r[3] && s.y + s.h > c.d.r[1]); anchors.fill: parent; color: qf.containsMouse ? "#D6E6FF" : c.fondo; border.width: .8; border.color: "#5E93DE"; radius: 2
                        Text { anchors.centerIn: parent; text: Ui.t("Firma qui"); color: "#0B3FA8"; font.family: "Manrope"; font.weight: Font.Bold; font.pixelSize: Math.max(1, Math.round(Math.min(12, c.height * .5))) }
                        Tasto { nome: Ui.t("Firma qui"); radius: 2; onPremuto: f.fin.firmaIn(f, c.d.r) }
                        MouseArea { id: qf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: f.fin.firmaIn(f, c.d.r) }
                    }
                }
            }
        }
    }
}
