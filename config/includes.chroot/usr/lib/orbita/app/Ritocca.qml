import QtQuick
import QtQuick.Dialogs
import QtQuick.Window
import Orbita 1.0 as Tela            // qualificato: anche ui/ ha un Foglio, che è il riquadro bianco
import "ui"
import "ritocca"

// Ritocca: segna, regola luce e colore, componi con i livelli.  orbita-app ritocca FOTO|PROGETTO.ritocca
// Tre banchi: «Segna» è quello di sempre e si apre così; gli altri due aggiungono il pannello a destra. Foto, livelli e passi li tiene Foglio (foglio.py); qui strumenti e mouse. L'originale non si tocca mai.
Window {
    id: win
    width: 1240; height: 800
    minimumWidth: 660; minimumHeight: 420
    visible: true
    title: sheet.percorso.split("/").pop() || Sys.arg.split("/").pop() || Ui.t("Ritocca")
    color: Ui.bg

    property string banco: "segna"
    property string tool: "freccia"
    property var ultimi: ({ segna: "freccia", regola: "mano", componi: "sposta" })
    property color ink: "#FF7A1A"
    property color ink2: "#1F7CF0"
    property color other: "#FF7A1A"      // l'evidenziatore parte giallo; agli altri strumenti torna il colore di prima
    property bool marking: false
    property real thick: 1                         // 0.6 sottile, 1 medio, 1.8 grosso
    property bool bad: false
    property real raggio: 30
    property real durezza: 60
    property real forza: 100
    property int tolleranza: 28
    property bool vicini: true
    property string come: "nuova"                 // la selezione: nuova, piu, meno
    property string forma: "dritta"
    property bool sfumaVuota: true                // la sfumatura finisce nel trasparente
    property bool spazio: false
    property bool prima: false
    property var pipetta: null
    readonly property bool scrive: tx.visible || ask.visible || esporta.visible || tavolozza.visible || menu.visible || sheet.occupato
    readonly property bool dipinge: ["pennello", "gomma", "cerotto", "timbro"].includes(tool)
    readonly property bool seleziona: ["rettangolo", "ellisse", "lazo", "bacchetta"].includes(tool)
    readonly property real unit: Math.max(2, Math.max(sheet.imgWidth, sheet.imgHeight) / 320) * thick
    readonly property var tools: [["ritaglia", "crop", Ui.t("Ritaglia"), "R"], ["freccia", "arrow", Ui.t("Freccia"), "F"], ["riquadro", "box", Ui.t("Riquadro"), "Q"], ["penna", "pen", Ui.t("Penna"), "P"], ["evidenzia", "marker", Ui.t("Evidenzia"), "E"], ["testo", "text", Ui.t("Testo"), "T"], ["nascondi", "blur", Ui.t("Nascondi"), "N"]]
    readonly property var scelte: [["rettangolo", "rettangolo", Ui.t("Seleziona un rettangolo"), "M"], ["ellisse", "ellisse", Ui.t("Seleziona un ovale"), "O"], ["lazo", "lazo", Ui.t("Seleziona a mano libera"), "L"], ["bacchetta", "bacchetta", Ui.t("Seleziona per colore"), "B"]]
    readonly property var barre: ({
        segna: tools,
        regola: [["mano", "target", Ui.t("Guarda"), "H"], tools[0], null, ...scelte],
        componi: [["sposta", "sposta", Ui.t("Sposta e trasforma"), "S"], tools[0], null, ...scelte, null, ["pennello", "pennello", Ui.t("Pennello"), "D"], ["gomma", "gomma", Ui.t("Gomma"), "G"], ["cerotto", "cerotto", Ui.t("Cerotto: toglie un difetto"), "C"], ["timbro", "timbro", Ui.t("Timbro: copia da un altro punto"), "K"], ["secchiello", "secchiello", Ui.t("Secchiello"), "Z"], ["sfumatura", "sfumatura", Ui.t("Sfumatura"), "U"], tools[5]]
    })
    function say(t) { toast.text = t; toastT.restart(); }
    function save() { commitText(); if (sheet.progetto) sheet.salvaProgetto(); else sheet.salvaFoto(); }
    function copy() { commitText(); sheet.copy(); }
    function mark(pts, t) { return { k: tool, c: String(ink), w: unit, pts: pts, t: t || "" }; }
    function vai(b, t) {
        if (b !== banco) { const u = Object.assign({}, ultimi); u[banco] = tool; ultimi = u; banco = b; }
        tool = t || ultimi[b];
    }
    // una lettera sceglie l'attrezzo: prima fra quelli del banco aperto, poi negli altri
    function lettera(x) { for (const b of [banco, "segna", "componi", "regola"]) { const v = barre[b].find(z => z && z[3] === x); if (v) { vai(b, v[0]); return; } } }
    function commitText() {
        if (!tx.visible) return;
        const t = tx.text, n = tx.chi, d = { t: t, c: String(tx.color), px: tx.grande, x: tx.at[0], y: tx.at[1] }; tx.visible = false; tx.text = ""; tx.chi = -1; sheet.scrivi(n, d); room.forceActiveFocus();
    }
    function apriTesto(p, v) {
        const g = v && v.testo; tx.chi = g ? v.id : -1; tx.at = g ? [v.x, v.y] : p; tx.scala = g ? v.k : 1; tx.grande = g ? g.px : Math.max(8, unit * 6); tx.color = g ? g.c : ink; tx.font.family = g && g.fam ? g.fam : "Manrope"; tx.text = g ? g.t : ""; tx.visible = true;
        if (g) sheet.nascosto(v.id);
        tx.forceActiveFocus(); tx.cursorPosition = tx.length;
    }
    function apri(f) { bad = !sheet.open(f); if (bad) return; Sys.here(f); raggio = Math.max(4, Math.round(Math.max(sheet.imgWidth, sheet.imgHeight) / 70)); if (sheet.resumed) say(Ui.t("Ho ripreso i ritocchi lasciati a metà")); }
    function nuova(u) { if (sheet.aperta) { sheet.aggiungi(Sys.path(String(u))); vai("componi", "sposta"); } else apri(Sys.path(String(u))); }
    Component.onCompleted: if (Sys.arg !== "") apri(Sys.arg); else bad = true
    onToolChanged: {
        commitText();
        const m = tool === "evidenzia";
        if (m && !marking) { other = ink; ink = "#FFC928"; } else if (!m && marking) ink = other;
        marking = m;
    }
    onClosing: { commitText(); sheet.finisci(); }          // niente domande: i ritocchi restano nella bozza e si ritrovano riaprendo la foto
    Shortcut { sequence: "Ctrl+Z"; enabled: !win.scrive; onActivated: sheet.undo() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: !win.scrive; onActivated: sheet.redo() }
    Shortcut { sequence: "Ctrl+S"; enabled: !sheet.occupato && sheet.aperta; onActivated: win.save() }
    Shortcut { sequence: "Ctrl+Shift+S"; enabled: !win.scrive && sheet.aperta; onActivated: sheet.salvaProgetto() }
    Shortcut { sequence: "Ctrl+E"; enabled: !win.scrive && sheet.aperta; onActivated: esporta.apri() }
    Shortcut { sequence: "Ctrl+C"; enabled: !win.scrive && sheet.aperta; onActivated: win.copy() }
    Shortcut { sequence: "Ctrl+V"; enabled: !win.scrive && sheet.aperta; onActivated: if (sheet.incolla()) win.vai("componi", "sposta"); else win.say(Ui.t("Negli appunti non c'è un'immagine.")) }
    Shortcut { sequence: "Ctrl+A"; enabled: !win.scrive && sheet.aperta; onActivated: sheet.sel("tutto") }
    Shortcut { sequences: ["Ctrl+D", "Escape"]; enabled: !win.scrive && sheet.selezione && !ma.pressed; onActivated: sheet.sel("niente") }
    Shortcut { sequence: "Ctrl+I"; enabled: !win.scrive && sheet.selezione; onActivated: sheet.sel("inverti") }
    Shortcut { sequence: "Ctrl+J"; enabled: !win.scrive && sheet.aperta; onActivated: if (sheet.selezione) sheet.copiaSelezione(); else sheet.duplica() }
    Shortcut { sequences: ["Delete", "Backspace"]; enabled: !win.scrive && sheet.aperta && win.banco !== "segna" && room.activeFocus; onActivated: sheet.svuota() }
    Shortcut { sequence: "Ctrl+0"; onActivated: sheet.adatta() }
    Shortcut { sequence: "Ctrl+1"; onActivated: sheet.zoom(1 / sheet.k, room.width / 2, room.height / 2) }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; onActivated: sheet.zoom(1.25, room.width / 2, room.height / 2) }
    Shortcut { sequence: "Ctrl+-"; onActivated: sheet.zoom(0.8, room.width / 2, room.height / 2) }
    Shortcut { sequence: "["; enabled: !win.scrive; onActivated: win.raggio = Math.max(1, win.raggio * 0.85) }
    Shortcut { sequence: "]"; enabled: !win.scrive; onActivated: win.raggio = Math.min(1500, win.raggio * 1.18 + 0.5) }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Repeater { model: ["R", "F", "Q", "P", "E", "T", "N", "S", "M", "O", "L", "B", "D", "G", "C", "K", "Z", "U", "H"]; Item { id: sk; required property string modelData; Shortcut { sequence: sk.modelData; enabled: !win.scrive && sheet.aperta; onActivated: win.lettera(sk.modelData) } } }
    Repeater { model: ["segna", "regola", "componi"]; Item { id: sb; required property string modelData; required property int index; Shortcut { sequence: "Alt+" + (sb.index + 1); enabled: !win.scrive && sheet.aperta; onActivated: win.vai(sb.modelData) } } }

    // ── la foto ──
    Item {
        id: room
        x: 0; y: 60; width: parent.width - lato.largo; height: parent.height - y - 84 - (opz.visible ? 56 : 0); clip: true; focus: true
        Keys.onPressed: e => {
            const d = e.modifiers & Qt.ShiftModifier ? 10 : 1, v = { [Qt.Key_Left]: [-d, 0], [Qt.Key_Right]: [d, 0], [Qt.Key_Up]: [0, -d], [Qt.Key_Down]: [0, d] }[e.key];
            if (e.key === Qt.Key_Space) { win.spazio = true; e.accepted = true; }
            else if (v && win.tool === "sposta" && sheet.aperta) { sheet.spinta(v[0], v[1]); e.accepted = true; }
        }
        Keys.onReleased: e => { if (e.key === Qt.Key_Space && !e.isAutoRepeat) win.spazio = false; }
        Tela.Foglio {
            id: sheet
            anchors.fill: parent
            confronto: win.prima ? metro.x / Math.max(1, imgWidth * k) : -1
            Component.onCompleted: aria(28, 10, 28, 10)
            onWidthChanged: if (adattata) adatta()
            onHeightChanged: if (adattata) adatta()
            onAvviso: t => win.say(t)
            onAvanza: v => barra.v = v
            onFatto: (p, che) => {
                if (che === "copia") win.say(Ui.t("Copiata"));
                else if (p === "") ask.show(Ui.t("Non riesco a salvare"), Ui.t("Il disco è pieno o la cartella è protetta."), Ui.t("Va bene"), null, () => {});
                else { if (che === "progetto") Sys.here(p); win.say(che === "progetto" ? Ui.t("Progetto salvato: «%1»", p.split("/").pop()) : Ui.t("Salvata come «%1»", p.split("/").pop())); }
            }
            function at(x, y) { return [Math.max(0, Math.min(imgWidth, (x - px) / k)) + offX, Math.max(0, Math.min(imgHeight, (y - py) / k)) + offY]; }
            function libero(x, y) { return [(x - px) / k + offX, (y - py) / k + offY]; }
        }
        MouseArea {
            id: ma
            property var pts: []
            property var da: null                 // per spostare la vista
            property string fa: ""
            anchors.fill: parent; enabled: sheet.aperta; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.MiddleButton
            cursorShape: win.pipetta ? Qt.CrossCursor : win.spazio || win.tool === "mano" || fa === "vista" ? (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor) : win.tool === "testo" ? Qt.IBeamCursor : win.tool === "sposta" ? Qt.SizeAllCursor : win.dipinge ? Qt.BlankCursor : Qt.CrossCursor
            function come(m) { return m.modifiers & Qt.ShiftModifier ? "piu" : m.modifiers & Qt.AltModifier ? "meno" : win.come; }
            onPressed: m => {
                room.forceActiveFocus(); const p = sheet.at(m.x, m.y), l = sheet.libero(m.x, m.y), t = win.tool; fa = ""; pts = [];
                if (win.pipetta) { const f = win.pipetta; win.pipetta = null; f(Qt.color(sheet.colore(p[0], p[1]))); return; }
                if (m.button === Qt.MiddleButton || win.spazio || t === "mano") { fa = "vista"; da = [m.x, m.y]; return; }
                if (t === "testo") { if (tx.visible) { win.commitText(); return; } const v = sheet.testoIn(p[0], p[1]); if (v.id !== undefined) sheet.scegli(v.id); win.apriTesto(p, v); return; }
                if (t === "sposta") {
                    const n = sheet.tocca(l[0], l[1]);
                    if (n >= 0) sheet.scegli(n); else if (sheet.attivo.blocca) { win.say(Ui.t("Lo sfondo è bloccato: si sblocca dal lucchetto.")); return; }
                    if (sheet.prendi()) { fa = "sposta"; da = l; } return;
                }
                if (win.dipinge) {
                    if (t === "timbro" && (m.modifiers & Qt.AltModifier)) { sheet.fonte(p[0], p[1]); win.say(Ui.t("Copio da qui: adesso dipingi dove serve.")); return; }
                    if (sheet.pennello(t, l[0], l[1], { r: win.raggio, dur: win.durezza / 100, op: win.forza / 100, c: String(win.ink) })) fa = "dipinge"; return;
                }
                if (t === "bacchetta") { sheet.bacchetta(p[0], p[1], win.tolleranza, win.vicini, come(m)); return; }
                if (t === "secchiello") { sheet.secchiello(p[0], p[1], String(win.ink), win.tolleranza, win.vicini); return; }
                fa = "disegna"; pts = [p];
            }
            onPositionChanged: m => {
                if (fa === "vista") { sheet.scorri(m.x - da[0], m.y - da[1]); da = [m.x, m.y]; return; }
                if (fa === "sposta") { const l = sheet.libero(m.x, m.y); sheet.sposta(l[0] - da[0], l[1] - da[1]); return; }
                if (fa === "dipinge") { sheet.passa([sheet.libero(m.x, m.y)]); return; }
                if (fa !== "disegna" || pts.length === 0) return;
                let q = sheet.at(m.x, m.y); const dritto = m.modifiers & Qt.ShiftModifier;
                if (["penna", "evidenzia", "lazo"].includes(win.tool)) {
                    const l = pts[pts.length - 1];
                    // l'evidenziatore con Maiusc va dritto
                    if (dritto && win.tool !== "lazo") pts = [pts[0], [q[0], pts[0][1]]]; else if (Math.hypot(q[0] - l[0], q[1] - l[1]) * sheet.k > 2) pts = pts.concat([q]);
                } else {
                    if (dritto && win.tool === "sfumatura") q = Math.abs(q[0] - pts[0][0]) > Math.abs(q[1] - pts[0][1]) ? [q[0], pts[0][1]] : [pts[0][0], q[1]];
                    pts = [pts[0], q];
                }
                if (win.tools.some(z => z[0] === win.tool)) sheet.preview(win.mark(pts));
            }
            onReleased: m => {
                const f = fa, v = pts, t = win.tool; fa = ""; pts = [];
                if (f === "sposta") sheet.lascia(); else if (f === "dipinge") sheet.alza();
                else if (f === "disegna" && v.length > 1) {
                    if (win.seleziona) sheet.selForma(t, v, come(m)); else if (t === "sfumatura") sheet.sfumatura(win.forma, v, String(win.ink), win.sfumaVuota ? String(Ui.alpha(win.ink, 0)) : String(win.ink2));
                    else { sheet.add(win.mark(v)); if (t === "ritaglia") win.tool = win.banco === "segna" ? "freccia" : win.banco === "regola" ? "mano" : "sposta"; }
                } else if (f === "disegna" && win.seleziona && sheet.selezione && win.come === "nuova") sheet.sel("niente");
            }
            onDoubleClicked: m => { if (win.tool !== "sposta") return; const p = sheet.libero(m.x, m.y), v = sheet.testoIn(p[0], p[1]); if (v.id !== undefined) { fa = ""; sheet.lascia(); win.apriTesto(p, v); } }
            onWheel: w => {
                if (w.modifiers & Qt.ControlModifier) sheet.zoom(Math.pow(1.0015, w.angleDelta.y || w.pixelDelta.y * 4), w.x, w.y);
                else if (w.pixelDelta.x || w.pixelDelta.y) sheet.scorri(w.pixelDelta.x, w.pixelDelta.y); else if (w.modifiers & Qt.ShiftModifier) sheet.scorri(w.angleDelta.y / 2, 0); else sheet.scorri(w.angleDelta.x / 2, w.angleDelta.y / 2);
            }
        }
        PinchHandler { target: null; onScaleChanged: d => sheet.zoom(d, centroid.position.x, centroid.position.y) }
        // ritaglio: scuro tutto intorno; selezioni e sfumature: la forma mentre si traccia
        Item {
            id: cut
            x: sheet.px; y: sheet.py; width: sheet.imgWidth * sheet.k; height: sheet.imgHeight * sheet.k
            visible: ma.fa === "disegna" && ma.pts.length > 1 && (win.tool === "ritaglia" || win.seleziona || win.tool === "sfumatura")
            readonly property bool taglia: win.tool === "ritaglia"
            readonly property var a: visible ? ma.pts[0] : [0, 0]
            readonly property var b: visible ? ma.pts[ma.pts.length - 1] : [0, 0]
            readonly property real x0: (Math.min(a[0], b[0]) - sheet.offX) * sheet.k
            readonly property real y0: (Math.min(a[1], b[1]) - sheet.offY) * sheet.k
            readonly property real x1: (Math.max(a[0], b[0]) - sheet.offX) * sheet.k
            readonly property real y1: (Math.max(a[1], b[1]) - sheet.offY) * sheet.k
            component Dim: Rectangle { visible: cut.taglia; color: Qt.rgba(0.01, 0.04, 0.14, 0.55) }
            Dim { width: parent.width; height: cut.y0 } Dim { y: cut.y1; width: parent.width; height: parent.height - cut.y1 }
            Dim { y: cut.y0; width: cut.x0; height: cut.y1 - cut.y0 } Dim { x: cut.x1; y: cut.y0; width: parent.width - cut.x1; height: cut.y1 - cut.y0 }
            Rectangle { visible: cut.taglia || win.tool === "rettangolo" || win.tool === "ellisse"; x: cut.x0; y: cut.y0; width: cut.x1 - cut.x0; height: cut.y1 - cut.y0; radius: win.tool === "ellisse" ? Math.min(width, height) / 2 : 0; color: cut.taglia ? "transparent" : Ui.alpha(Ui.accent, 0.12); border.width: 2; border.color: cut.taglia ? "white" : Ui.accent }
            Canvas {
                id: filo
                visible: win.tool === "lazo" || win.tool === "sfumatura" || win.tool === "ellisse"; anchors.fill: parent
                property var p: ma.pts
                onPChanged: requestPaint()
                onPaint: {
                    const c = getContext("2d"); c.clearRect(0, 0, width, height); if (!cut.visible || p.length < 2) return;
                    const q = p.map(z => [(z[0] - sheet.offX) * sheet.k, (z[1] - sheet.offY) * sheet.k]); c.beginPath();
                    if (win.tool !== "ellisse") { c.moveTo(q[0][0], q[0][1]); for (const z of q) c.lineTo(z[0], z[1]); }
                    for (const [s, w] of [["white", 4], [String(Ui.accent), 2]]) { c.strokeStyle = s; c.lineWidth = w; c.stroke(); }
                }
            }
            Text { visible: win.tool !== "lazo" && win.tool !== "sfumatura"; x: cut.x0 + 8; y: cut.y0 + 6; text: Math.round(Math.abs(cut.b[0] - cut.a[0])) + " × " + Math.round(Math.abs(cut.b[1] - cut.a[1])); color: "white"; style: Text.Outline; styleColor: "#66000000"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
        }
        Maniglie { anchors.fill: parent; foglio: sheet; visible: ok && win.tool === "sposta" && !tx.visible }
        // da dove copia il timbro
        Item { visible: win.tool === "timbro" && sheet.fontePresa.length > 0
            readonly property var f: sheet.fontePresa
            readonly property var qui: visible && f.length === 4 && ma.fa === "dipinge" ? [ma.mouseX + f[2] * sheet.k, ma.mouseY + f[3] * sheet.k] : visible && f.length ? [(f[0] - sheet.offX) * sheet.k + sheet.px, (f[1] - sheet.offY) * sheet.k + sheet.py] : [0, 0]
            x: qui[0]; y: qui[1]
            Rectangle { x: -9; y: -9; width: 18; height: 18; radius: 9; color: "transparent"; border.width: 2; border.color: "white" }
            Rectangle { x: -7; y: -1; width: 14; height: 2; color: Ui.accent } Rectangle { x: -1; y: -7; width: 2; height: 14; color: Ui.accent } }
        // la punta del pennello
        Rectangle { visible: win.dipinge && ma.containsMouse && !win.spazio && !win.pipetta; readonly property real d: Math.max(4, win.raggio * 2 * sheet.k); x: ma.mouseX - d / 2; y: ma.mouseY - d / 2; width: d; height: d; radius: d / 2; color: "transparent"; border.width: 1.5; border.color: "white"
            Rectangle { anchors.fill: parent; anchors.margins: 1.5; radius: width / 2; color: "transparent"; border.width: 1; border.color: "#101828" } }
        // prima | dopo
        Item {
            id: metro
            visible: win.prima; x: Math.max(0, Math.min(sheet.imgWidth * sheet.k, da * sheet.imgWidth * sheet.k)); property real da: 0.5
            Item { x: sheet.px; y: Math.max(0, sheet.py); height: Math.min(room.height - y, sheet.py + sheet.imgHeight * sheet.k - y)
                Rectangle { x: -1.5; width: 3; height: parent.height; color: "white" }
                component Nome: Rectangle { y: 10; width: tn.implicitWidth + 20; height: 26; radius: 13; color: "#1C2430"; property alias t: tn.text; Text { id: tn; anchors.centerIn: parent; color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold } }
                Nome { t: Ui.t("Prima"); x: -width - 10 } Nome { t: Ui.t("Dopo"); x: 10 }
                Rectangle { x: -17; y: parent.height / 2 - 17; width: 34; height: 34; radius: 17; color: "white"; border.width: 1; border.color: Ui.line; Segno { anchors.centerIn: parent; nome: "confronto"; lato: 18; colore: "#1F7CF0" }
                    MouseArea { anchors.fill: parent; anchors.margins: -6; preventStealing: true; cursorShape: Qt.SplitHCursor; onPositionChanged: m => { if (pressed) metro.da = Math.max(0, Math.min(1, (mapToItem(room, m.x, 0).x - sheet.px) / (sheet.imgWidth * sheet.k))); } } } }
        }
        TextEdit {
            id: tx
            property var at: [0, 0]
            property int chi: -1
            property real grande: 24
            property real scala: 1
            visible: false; x: (at[0] - sheet.offX) * sheet.k + sheet.px; y: (at[1] - sheet.offY) * sheet.k + sheet.py
            color: win.ink; font.family: "Manrope"; font.weight: Font.Bold; font.pixelSize: Math.max(8, Math.round(grande * scala * sheet.k)); selectByMouse: true
            Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Testo")
            Keys.onEscapePressed: { if (chi < 0) text = ""; visible = false; if (chi >= 0) sheet.nascosto(-1); chi = -1; room.forceActiveFocus(); }
            Keys.onPressed: e => { if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { win.commitText(); e.accepted = true; } }
            Rectangle { anchors.fill: parent; anchors.margins: -6; z: -1; radius: 8; color: "transparent"; border.width: 1.5; border.color: Ui.accent }
        }
        // misura e ingrandimento
        Rectangle {
            visible: sheet.aperta; x: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: 8; width: mz.implicitWidth + 22; height: 26; radius: 13; color: Ui.card; border.width: 1; border.color: Ui.line
            Text { id: mz; anchors.centerIn: parent; text: Math.round(sheet.imgWidth) + " × " + Math.round(sheet.imgHeight) + "  ·  " + Math.round(sheet.k * 100) + "%"; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
            Tasto { nome: sheet.adattata ? Ui.t("Guarda a grandezza vera") : Ui.t("Guarda tutta la foto"); spiega: mz.text; onPremuto: mzm.clicked(null) }
            MouseArea { id: mzm; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (sheet.adattata) sheet.zoom(1 / sheet.k, room.width / 2, room.height / 2); else sheet.adatta() }
        }
        Column { visible: win.bad; anchors.centerIn: parent; spacing: 14
            Og { anchors.horizontalCenter: parent.horizontalCenter; width: 110; height: 110; nome: "foto" }
            Text { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(implicitWidth, room.width - 40); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; text: Sys.arg === "" && sheet.errore === "" ? Ui.t("Quale foto ritocchiamo?") : sheet.errore === "grande" ? Ui.t("Questa foto è troppo grande.") : Ui.t("Questa foto non si apre."); color: Ui.ink; font.family: Ui.font; font.pixelSize: 16; font.weight: Font.DemiBold }
            Btn { anchors.horizontalCenter: parent.horizontalCenter; text: Ui.t("Apri una foto"); icon: "img"; main: true; onClicked: scegli.open() } }
        DropArea { anchors.fill: parent; onDropped: e => { for (const u of e.urls) win.nuova(u); } }
    }

    // ── sopra: annulla, i tre banchi, copia, salva ──
    Row { x: 16; y: 12; spacing: 2
        IconBtn { icon: "undo"; tip: Ui.t("Annulla"); enabled: sheet.canUndo; onClicked: sheet.undo() }
        IconBtn { icon: "undo"; tip: Ui.t("Ripeti"); enabled: sheet.canRedo; transform: Scale { xScale: -1; origin.x: 18 } onClicked: sheet.redo() }
        Attrezzo { sotto: true; icona: "confronto"; nome: Ui.t("Prima e dopo"); on: win.prima; enabled: sheet.aperta; onClicked: win.prima = !win.prima } }
    Rectangle {
        id: banchi
        readonly property bool stretto: win.width < 940
        anchors.horizontalCenter: parent.horizontalCenter; anchors.horizontalCenterOffset: stretto ? -28 : 0; y: 10; width: bn.implicitWidth + 8; height: 42; radius: 21; color: Ui.dark ? "#141A25" : "#E7EEF7"; visible: sheet.aperta
        Row { id: bn; x: 4; y: 4; spacing: 2
            Repeater { model: [["segna", "taccuino", Ui.t("Segna")], ["regola", "sole", Ui.t("Luce e colore")], ["componi", "tavolozza", Ui.t("Componi")]]
                Rectangle { id: bb; required property var modelData; readonly property bool on: win.banco === modelData[0]; width: banchi.stretto ? 52 : bt.implicitWidth + 54; height: 34; radius: 17; color: on ? Ui.card : bm.containsMouse ? Ui.hover : "transparent"; border.width: on ? 1 : 0; border.color: Ui.line
                    Og { x: banchi.stretto ? 12 : 11; width: 27; height: 27; anchors.verticalCenter: parent.verticalCenter; nome: bb.modelData[1]; su: bm.containsMouse }
                    Text { id: bt; visible: !banchi.stretto; x: 43; anchors.verticalCenter: parent.verticalCenter; text: bb.modelData[2]; color: bb.on ? Ui.ink : Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
                    Tasto { ruolo: Accessible.PageTab; nome: bb.modelData[2]; acceso: bb.on; onPremuto: win.vai(bb.modelData[0]) }
                    MouseArea { id: bm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.vai(bb.modelData[0]) } } } }
    }
    Row { anchors.right: parent.right; anchors.rightMargin: 16; y: 12; spacing: 6
        Btn { text: Ui.t("Copia"); icon: "copy"; enabled: sheet.aperta; onClicked: win.copy() }
        Btn { text: Ui.t("Salva"); icon: "save"; main: true; enabled: sheet.aperta && !sheet.occupato; onClicked: win.save() }
        Attrezzo { id: piu; sotto: true; icona: "chevron"; gira: 90; nome: Ui.t("Altri modi di salvare"); enabled: sheet.aperta && !sheet.occupato
            onClicked: { win.commitText(); const p = piu.mapToItem(menu, 0, 42); menu.show(p.x - 194, p.y, [[Ui.t("Esporta…"), "download", () => esporta.apri(), false], [Ui.t("Salva il progetto"), "box", () => sheet.salvaProgetto(), false], null, [Ui.t("Aggiungi un'immagine"), "img", () => scegli.open(), false]]); } } }

    // ── a destra: regolazioni o livelli ──
    Rectangle {
        id: lato
        readonly property bool aperto: win.banco !== "segna" && sheet.aperta
        readonly property int largo: aperto ? (win.width < 820 ? 252 : 288) : 0
        visible: aperto; anchors.right: parent.right; y: 60; width: largo; height: parent.height - 60; color: Ui.card
        Rectangle { width: parent.width; height: 1; color: Ui.line } Rectangle { width: 1; height: parent.height; color: Ui.line }
        Regola { visible: win.banco === "regola"; anchors.fill: parent; anchors.leftMargin: 1; anchors.topMargin: 1; foglio: sheet; menu: menu; onNuova: sheet.nuovaRegola() }
        Livelli { visible: win.banco === "componi"; anchors.fill: parent; anchors.leftMargin: 1; anchors.topMargin: 1; foglio: sheet; menu: menu; ask: ask; onScegliImmagine: scegli.open() }
    }

    // ── sotto: attrezzi, e quello che si può scegliere per ognuno ──
    Opzioni { id: opz; win: win; foglio: sheet; tavolozza: tavolozza; menu: menu; x: (room.width - width) / 2; y: win.height - 130; massimo: room.width - 24 }
    Rectangle {
        x: (room.width - width) / 2; anchors.bottom: parent.bottom; anchors.bottomMargin: 18; visible: sheet.aperta
        width: bar.implicitWidth + 24; height: 54; radius: 27; color: Ui.card; border.width: 1; border.color: Ui.line
        Row {
            id: bar
            readonly property real passo: Math.min(36, (room.width - 60) / (win.barre[win.banco].length + (win.banco === "regola" ? 5 : 0)) - 3)
            anchors.centerIn: parent; spacing: win.banco === "segna" ? 4 : 2
            Repeater { model: win.barre[win.banco]
                Item { id: tb; required property var modelData; width: modelData ? at.width : 9; height: 36
                    Rectangle { visible: !tb.modelData; anchors.centerIn: parent; width: 1; height: 24; color: Ui.line }
                    Attrezzo { id: at; visible: !!tb.modelData; width: win.banco === "segna" ? 36 : Math.max(24, bar.passo); icona: tb.modelData ? tb.modelData[1] : ""; nome: tb.modelData ? tb.modelData[2] : ""; tasto: tb.modelData ? tb.modelData[3] : ""; on: !!tb.modelData && win.tool === tb.modelData[0]; onClicked: { win.tool = tb.modelData[0]; room.forceActiveFocus(); } } } }
            Rectangle { visible: win.banco !== "componi"; width: 1; height: 24; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
            Row { visible: win.banco === "regola"; spacing: 2
                Attrezzo { icona: "rotate"; specchio: true; nome: Ui.t("Ruota a sinistra"); onClicked: sheet.ruota(-1) }
                Attrezzo { icona: "rotate"; nome: Ui.t("Ruota a destra"); onClicked: sheet.ruota(1) }
                Attrezzo { icona: "specchia"; nome: Ui.t("Specchia"); onClicked: sheet.specchia(true) }
                Attrezzo { icona: "capovolgi"; nome: Ui.t("Capovolgi"); onClicked: sheet.specchia(false) } }
            Repeater { model: win.banco === "segna" ? [0.6, 1, 1.8] : []
                Rectangle { id: th; required property real modelData; required property int index; width: 30; height: 36; radius: 11; color: win.thick === modelData ? Ui.alpha(Ui.accent, 0.18) : "transparent"
                    Rectangle { anchors.centerIn: parent; width: 5 + th.modelData * 6; height: width; radius: width / 2; color: win.thick === th.modelData ? Ui.accent : Ui.muted }
                    Tasto { nome: [Ui.t("Sottile"), Ui.t("Medio"), Ui.t("Grosso")][th.index]; acceso: win.thick === th.modelData; onPremuto: win.thick = th.modelData }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.thick = th.modelData } } }
            Rectangle { visible: win.banco === "segna"; width: 1; height: 24; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
            Colori { visible: win.banco === "segna"; colore: win.ink; tavolozza: tavolozza; onScelto: v => { win.ink = v; if (tx.visible) tx.color = v; } }
        }
    }
    Rectangle { anchors.horizontalCenter: room.horizontalCenter; y: 68; width: toast.implicitWidth + 34; height: 36; radius: 18; color: "#1C2430"; opacity: toastT.running ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Text { id: toast; anchors.centerIn: parent; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } Timer { id: toastT; interval: 2600 } }

    // ── mentre si salva ──
    MouseArea {
        anchors.fill: parent; visible: sheet.occupato; hoverEnabled: true; z: 60; onVisibleChanged: barra.v = 0; onWheel: {}
        Rectangle { visible: attesa.done; anchors.centerIn: parent; width: 260; height: 84; radius: 22; color: Ui.card; border.width: 1; border.color: Ui.line
            Text { x: 22; y: 18; text: Ui.t("Preparo la foto…"); color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold }
            Rectangle { id: barra; property real v: 0; x: 22; y: 52; width: 216; height: 8; radius: 4; color: Ui.dark ? "#3A465B" : "#D5DEEA"; Rectangle { width: Math.max(8, parent.width * barra.v); height: 8; radius: 4; color: Ui.accent } } }
        Timer { id: attesa; property bool done: false; interval: 350; running: sheet.occupato; onTriggered: done = true; onRunningChanged: if (running) done = false }
    }
    Tavolozza { id: tavolozza; onPipetta: fn => { win.pipetta = fn; win.say(Ui.t("Tocca un punto della foto.")); } }
    Esporta { id: esporta; foglio: sheet; onPronta: (t, q, w) => sheet.esportaCome(t, q, w) }
    Menu { id: menu }
    Ask { id: ask }
    FileDialog { id: scegli; title: Ui.t("Scegli un'immagine"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.svg)", "Ritocca (*.ritocca)"]; onAccepted: win.nuova(selectedFile) }
}
