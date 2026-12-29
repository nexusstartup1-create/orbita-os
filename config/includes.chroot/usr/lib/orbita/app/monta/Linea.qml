import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// La linea del tempo: righello, tracce, pezzi, testina
Rectangle {
    id: l
    property var win
    color: Ui.bg
    readonly property var tracce: Mnt.tracce
    property real pf: 2                             // punti per fotogramma
    property bool calam: true                       // la calamita: i bordi si attaccano
    readonly property int testa: win.width < 1000 ? 92 : 116
    readonly property alias piano: piano
    readonly property real vx: fl.contentX
    readonly property real vw: fl.width
    readonly property int durata: Mnt.durata
    // ── righe ──
    function rigaDi(id) { for (let i = 0; i < tracce.length; i++) if (tracce[i].id === id) return i; return -1; }
    function hDi(i) { return tracce[i] && tracce[i].t === "a" ? 46 : 58; }
    function yDi(i) { let y = 6; for (let k = 0; k < i; k++) y += hDi(k) + 4; return y; }
    readonly property real alto: yDi(tracce.length) + 10
    function rigaA(y) { for (let i = 0; i < tracce.length; i++) if (y < yDi(i) + hDi(i) + 2) return i; return tracce.length; }
    function attaccato(c) { return win.pezziDi(c.tr).some(o => o.a + o.n === c.a); }
    // ── zoom ──
    function zoom(k, px) { const f = (fl.contentX + px) / pf; pf = Math.max(Math.min(0.02, (vw - 60) / Math.max(1, durata)), Math.min(24, pf * k)); fl.contentX = Math.max(0, Math.min(fl.contentWidth - fl.width, f * pf - px)); }
    function tutto() { pf = Math.max(0.005, Math.min(8, (vw - 70) / Math.max(90, durata))); fl.contentX = 0; }
    function mostra(a, b) { const x = a * pf, w = Math.min((b - a) * pf, vw); if (x < fl.contentX) fl.contentX = Math.max(0, x - 40); else if (x + w > fl.contentX + vw) fl.contentX = Math.max(0, Math.min(fl.contentWidth - vw, x + w - vw + 60)); }
    // ── calamita ──
    property var punti: []
    property int preso: -1
    function preparaCalamita(tranne) { punti = Mnt.bordi(tranne).concat([Mnt.ora]); }
    function calamita(t, libera) { preso = -1; if (!calam || libera) return t; let m = 9 / pf, r = t; for (const p of punti) if (Math.abs(p - t) < m) { m = Math.abs(p - t); r = p; preso = p; } return r; }
    // ── spostare ──
    property bool muove: false
    property bool sola: false
    property int delta: 0
    property string mira: ""
    property real yMira: 0
    function cominciaMossa(c) { if (!win.sel.includes(c.id)) win.scegli(c.id, false); sola = win.sel.length === 1; preparaCalamita(win.sel); mira = c.tr; delta = 0; yMira = yDi(rigaDi(c.tr)); muove = true; }
    function mossa(c, dx, y, libera) {
        let t = Math.max(0, c.a + Math.round(dx / pf)); const i = calamita(t, libera), k1 = preso, f = calamita(t + c.n, libera) - c.n, k2 = preso;
        if (Math.abs(i - t) <= Math.abs(f - t) && i !== t || f === t) { t = i; preso = k1; } else { t = f; preso = k2; }
        delta = Math.max(0, t) - c.a;
        if (sola) {
            const v = tracce[rigaDi(c.tr)].t, r = rigaA(y);
            if (y < 2 && v === "v") { mira = "+v"; yMira = -14; }
            else if (r >= tracce.length && v === "a") { mira = "+a"; yMira = alto - 20; }
            else if (tracce[r] && tracce[r].t === v && !tracce[r].chiusa) { mira = tracce[r].id; yMira = yDi(r); }
        }
        dice(c.a + delta, NaN);
    }
    function finisciMossa(c) { const d = delta, t = mira; muove = false; delta = 0; zitta(); if (d !== 0 || (sola && t !== c.tr)) Mnt.sposta(win.sel, sola ? t : "", d); }
    property int dove: -1
    property real cambio: NaN
    function dice(t, d) { dove = t; cambio = d; }
    function zitta() { dove = -1; preso = -1; cambio = NaN; }
    // ── cose lasciate cadere ──
    function dovePosa(p) { const q = piano.mapFromItem(win.contentItem, p.x, p.y); preparaCalamita([]); const i = rigaA(q.y); return { a: calamita(Math.max(0, Math.round(q.x / pf)), false), tr: q.y < 2 ? "" : tracce[i] ? tracce[i].id : "" }; }
    property var ospite: null                       // dove cadrebbe quello che si sta portando
    function dentro(p) { const q = mapFromItem(win.contentItem, p.x, p.y); return q.x >= 0 && q.y > barra.height && q.x < width && q.y < height; }
    onDurataChanged: if (durata > 0 && !vista) { vista = true; tutto(); }
    property bool vista: false
    Connections { target: Mnt; function onStatoCambiato() { if (Mnt.durata === 0) l.vista = false; } function onOraCambiata() { if (Mnt.va) { const x = Mnt.ora * l.pf; if (x > fl.contentX + fl.width - 30 || x < fl.contentX) fl.contentX = Math.max(0, Math.min(fl.contentWidth - fl.width, x - 60)); } } }

    // ── comandi ──
    Rectangle {
        id: barra
        width: parent.width; height: 44; color: Ui.side
        Rectangle { width: parent.width; height: 1; color: Ui.line }
        Row { x: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 2
            IconBtn { icon: "undo"; tip: Ui.t("Annulla"); enabled: Mnt.puoAnnulla; onClicked: Mnt.annulla() }
            IconBtn { icon: "undo"; tip: Ui.t("Ripeti"); enabled: Mnt.puoRipetere; transform: Scale { xScale: -1; origin.x: 18 } onClicked: Mnt.ripeti() }
            Item { width: 8; height: 1 }
            Btn { text: Ui.t("Dividi"); implicitHeight: 32; anchors.verticalCenter: parent.verticalCenter; enabled: l.durata > 0; onClicked: Mnt.dividi(l.win.sel, Mnt.ora) }
            Item { width: 6; height: 1 }
            IconBtn { icon: "copy"; tip: Ui.t("Duplica"); enabled: l.win.sel.length > 0; onClicked: Mnt.duplica(l.win.sel) }
            IconBtn { icon: "trash"; tip: Ui.t("Elimina e chiudi il buco"); enabled: l.win.sel.length > 0; onClicked: Mnt.elimina(l.win.sel, true) }
            IconBtn { icon: "text"; tip: Ui.t("Aggiungi un titolo"); onClicked: Mnt.titolo("grande", Mnt.ora) }
        }
        Row { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            Rectangle { width: cr.implicitWidth + 22; height: 32; radius: 11; anchors.verticalCenter: parent.verticalCenter; color: l.calam ? Ui.alpha(Ui.accent, 0.18) : cm.containsMouse ? Ui.hover : "transparent"
                Row { id: cr; anchors.centerIn: parent; spacing: 7; Rectangle { width: 9; height: 9; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: l.calam ? Ui.accent : Ui.subtle } Text { text: Ui.t("Calamita"); color: l.calam ? (Ui.dark ? "#A9CBFF" : Ui.accent) : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter } }
                Tasto { ruolo: Accessible.CheckBox; nome: Ui.t("Calamita"); spiega: Ui.t("I bordi si attaccano fra loro e alla testina"); acceso: l.calam; onPremuto: l.calam = !l.calam }
                MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: l.calam = !l.calam } }
            IconBtn { icon: "minus"; tip: Ui.t("Più lontano"); onClicked: l.zoom(1 / 1.5, l.vw / 2) }
            IconBtn { icon: "plus"; tip: Ui.t("Più vicino"); onClicked: l.zoom(1.5, l.vw / 2) }
            IconBtn { icon: "fit"; tip: Ui.t("Tutto il montaggio"); onClicked: l.tutto() }
        }
    }
    // ── righello ──
    Rectangle {
        id: righello
        x: l.testa; y: barra.height; width: parent.width - x; height: 26; color: Ui.side; clip: true
        readonly property real passo: { const s = l.pf * Mnt.fps; for (const v of [0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600]) if (s * v >= 74) return v; return 7200; }
        Repeater {
            model: Math.ceil(righello.width / (righello.passo * Mnt.fps * l.pf)) + 2
            Item { required property int index; readonly property int k: Math.floor(l.vx / (righello.passo * Mnt.fps * l.pf)) + index; x: k * righello.passo * Mnt.fps * l.pf - l.vx; height: 26
                Rectangle { width: 1; y: 15; height: 11; color: Ui.subtle } Text { x: 5; y: 5; text: l.win.tacca(parent.k * righello.passo, righello.passo); color: Ui.muted; font.family: Ui.font; font.pixelSize: 11; font.weight: Font.DemiBold }
                Repeater { model: 4; Rectangle { required property int index; x: (index + 1) * righello.passo * Mnt.fps * l.pf / 5; y: 21; width: 1; height: 5; color: Ui.line } } }
        }
        MouseArea { anchors.fill: parent; preventStealing: true; function v(m) { Mnt.vai(Math.round((l.vx + m.x) / l.pf)); } onPressed: m => { l.win.base(); if (Mnt.va) Mnt.ferma(); v(m); } onPositionChanged: m => { if (pressed) v(m); } onWheel: w => l.zoom(w.angleDelta.y > 0 ? 1.2 : 1 / 1.2, w.x) }
    }
    Rectangle { x: 0; y: barra.height; width: l.testa; height: 26; color: Ui.side
        Row { anchors.centerIn: parent; spacing: 4
            IconBtn { width: 26; height: 24; icon: "video"; tip: Ui.t("Una traccia video in più"); onClicked: Mnt.aggiungiTraccia("v"); Rectangle { x: 17; y: 1; width: 9; height: 9; radius: 5; color: Ui.accent; Text { anchors.centerIn: parent; anchors.verticalCenterOffset: -1; text: "+"; color: "white"; font.pixelSize: 9; font.bold: true } } }
            IconBtn { width: 26; height: 24; icon: "music"; tip: Ui.t("Una traccia audio in più"); onClicked: Mnt.aggiungiTraccia("a"); Rectangle { x: 17; y: 1; width: 9; height: 9; radius: 5; color: Ui.accent; Text { anchors.centerIn: parent; anchors.verticalCenterOffset: -1; text: "+"; color: "white"; font.pixelSize: 9; font.bold: true } } } } }

    // ── nomi delle tracce ──
    Item {
        x: 0; y: righello.y + righello.height; width: l.testa; height: parent.height - y; clip: true; z: 3
        Rectangle { anchors.fill: parent; color: Ui.side } Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Ui.line }
        Repeater { model: l.tracce
            Item {
                id: t
                required property var modelData
                required property int index
                y: l.yDi(index) - fl.contentY; width: l.testa; height: l.hDi(index)
                readonly property string nome: (modelData.t === "v" ? Ui.t("Video %1", modelData.id.slice(1)) : Ui.t("Audio %1", modelData.id.slice(1)))
                Text { x: 12; y: 7; text: t.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                Row { x: 6; anchors.bottom: parent.bottom; anchors.bottomMargin: t.modelData.t === "v" ? 5 : 0
                    IconBtn { width: 26; height: 24; visible: t.modelData.t === "v"; icon: "eye"; tip: t.nome + ": " + Ui.t("si vede"); on: false; ink: t.modelData.nascosta ? Ui.danger : Ui.muted; onClicked: Mnt.traccia(t.modelData.id, "nascosta", !t.modelData.nascosta); Rectangle { visible: !!t.modelData.nascosta; anchors.centerIn: parent; width: 20; height: 2; rotation: 45; color: Ui.danger } }
                    IconBtn { width: 26; height: 24; icon: t.modelData.muta ? "volOff" : "vol"; tip: t.nome + ": " + Ui.t("si sente"); ink: t.modelData.muta ? Ui.danger : Ui.muted; onClicked: Mnt.traccia(t.modelData.id, "muta", !t.modelData.muta) }
                    IconBtn { width: 26; height: 24; icon: "lock"; tip: t.nome + ": " + Ui.t("bloccata"); on: !!t.modelData.chiusa; ink: Ui.muted; onClicked: Mnt.traccia(t.modelData.id, "chiusa", !t.modelData.chiusa) } }
                MouseArea { anchors.fill: parent; z: -1; acceptedButtons: Qt.RightButton; onClicked: m => { const q = mapToItem(l.win.contentItem, m.x, m.y); l.win.menu.show(q.x, q.y, [[Ui.t("Togli la traccia"), "trash", () => l.win.pezziDi(t.modelData.id).length ? l.win.ask.show(Ui.t("Togliere «%1»?", t.nome), Ui.t("Spariscono anche i pezzi che ci stanno sopra."), Ui.t("Togli"), null, () => Mnt.togliTraccia(t.modelData.id), true) : Mnt.togliTraccia(t.modelData.id), true]]); } }
            } }
    }
    Flickable {
        id: fl
        x: l.testa; y: righello.y + righello.height; width: parent.width - x; height: parent.height - y
        clip: true; boundsBehavior: Flickable.StopAtBounds; interactive: false
        contentWidth: Math.max(width, (l.durata + 10 * Mnt.fps) * l.pf + 200); contentHeight: Math.max(height, l.alto)
        C.ScrollBar.horizontal: C.ScrollBar { policy: fl.contentWidth > fl.width + 1 ? C.ScrollBar.AlwaysOn : C.ScrollBar.AsNeeded } C.ScrollBar.vertical: C.ScrollBar {}
        Item {
            id: piano
            width: fl.contentWidth; height: fl.contentHeight
            Repeater { model: l.tracce; Rectangle { required property int index; required property var modelData; x: fl.contentX; y: l.yDi(index); width: fl.width; height: l.hDi(index); color: Ui.dark ? "#1B2331" : "#EAF1FA"; opacity: modelData.chiusa ? 0.5 : 1 } }
            MouseArea {
                // sul vuoto: si sposta la testina, si sceglie con un riquadro
                property point da
                anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onPressed: m => { l.win.base(); da = Qt.point(m.x, m.y); }
                onPositionChanged: m => { if (!(m.buttons & Qt.LeftButton)) return; lazo.x = Math.min(m.x, da.x); lazo.y = Math.min(m.y, da.y); lazo.width = Math.abs(m.x - da.x); lazo.height = Math.abs(m.y - da.y); lazo.visible = lazo.width + lazo.height > 8; if (lazo.visible) l.win.sel = l.win.tutti().filter(c => { const r = l.rigaDi(c.tr); return c.a * l.pf < lazo.x + lazo.width && (c.a + c.n) * l.pf > lazo.x && l.yDi(r) < lazo.y + lazo.height && l.yDi(r) + l.hDi(r) > lazo.y; }).map(c => c.id); }
                onReleased: m => {
                    if (lazo.visible) { lazo.visible = false; return; }
                    const t = Math.round(m.x / l.pf), i = l.rigaA(m.y), tr = l.tracce[i];
                    if (m.button === Qt.RightButton) { const b = tr ? Mnt.buco(tr.id, t) : [], q = mapToItem(l.win.contentItem, m.x, m.y), v = []; if (b.length) v.push([Ui.t("Chiudi questo buco"), "fit", () => Mnt.chiudiBuco(tr.id, t)]); if (Mnt.incollabile) v.push([Ui.t("Incolla qui"), "copy", () => Mnt.incolla(t)]); v.push([Ui.t("Aggiungi un titolo"), "text", () => Mnt.titolo("grande", t)]); l.win.menu.show(q.x, q.y, v); return; }
                    l.win.sel = []; Mnt.vai(t);
                }
                onWheel: w => {
                    if (w.modifiers & Qt.ControlModifier) l.zoom(w.angleDelta.y > 0 ? 1.2 : 1 / 1.2, w.x - fl.contentX);
                    else if ((w.modifiers & Qt.ShiftModifier) || Math.abs(w.angleDelta.x) > Math.abs(w.angleDelta.y) || l.alto <= fl.height) fl.contentX = Math.max(0, Math.min(fl.contentWidth - fl.width, fl.contentX - (w.angleDelta.x || w.angleDelta.y)));
                    else fl.contentY = Math.max(0, Math.min(fl.contentHeight - fl.height, fl.contentY - w.angleDelta.y / 2));
                }
            }
            Repeater { model: Mnt.pezzi; Pezzo { win: l.win; linea: l } }
            Rectangle { visible: l.ospite !== null; x: l.ospite ? l.ospite.a * l.pf : 0; y: l.ospite ? l.yDi(Math.max(0, l.rigaDi(l.ospite.tr))) : 0; width: 4; radius: 2; height: 58; color: Ui.accent }
            Rectangle { visible: l.preso >= 0; x: l.preso * l.pf - 1; y: 0; width: 2; height: parent.height; color: "#FF8A1E"; z: 28 }
            Rectangle { id: lazo; visible: false; color: Ui.alpha(Ui.accent, 0.16); border.width: 1; border.color: Ui.accent; z: 25 }
        }
    }
    // testina
    Item {
        x: l.testa; y: barra.height; width: parent.width - x; height: parent.height - y; clip: true; z: 2
        Item { x: Mnt.ora * l.pf - l.vx; height: parent.height
            Rectangle { x: -1; y: 14; width: 2; height: parent.height; color: Ui.danger } Rectangle { x: -7; y: 4; width: 14; height: 16; radius: 5; color: Ui.danger } }
        Rectangle { visible: l.dove >= 0; x: Math.max(0, Math.min(parent.width - width, l.dove * l.pf - l.vx - width / 2)); y: 28; width: dt.implicitWidth + 16; height: 24; radius: 8; color: "#1C2430"; Text { id: dt; anchors.centerIn: parent; text: l.win.orario(l.dove) + (isNaN(l.cambio) ? "" : "   " + (l.cambio >= 0 ? "+" : "−") + Math.abs(l.cambio).toLocaleString(Ui.loc, "f", 2) + " s"); color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold } }
    }
    Column { visible: l.durata === 0 && !l.win.porto; anchors.horizontalCenter: parent.horizontalCenter; anchors.horizontalCenterOffset: l.testa / 2; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 34
        Text { text: Ui.t("Trascina qui il primo video"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.DemiBold } }
}
