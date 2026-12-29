import QtQuick
import QtQuick.Dialogs
import QtQuick.Window
import QtMultimedia
import "ui"
import "monta"

// Monta: si mettono in fila video, foto e musica, si taglia, si guarda e si esporta. Il lavoro lo fa monta.py; il progetto si salva da solo.
Window {
    id: win
    width: 1280; height: 800
    minimumWidth: 860; minimumHeight: 560
    visible: true
    title: Mnt.attivo ? Mnt.nome + " · Monta" : "Monta"
    color: Ui.bg

    property var sel: []                            // i pezzi scelti
    readonly property var mat: { const o = {}; for (const m of Mnt.materiali) o[m.id] = m; return o; }
    readonly property var primo: { const v = Mnt.elenco; return sel.length ? v.find(c => c.id === sel[0]) || null : null; }
    readonly property var tinte: ({ video: Ui.dark ? "#2F62C9" : "#2B66DA", foto: Ui.dark ? "#0F7F9E" : "#0E83A6", audio: Ui.dark ? "#16804F" : "#14874F", titolo: Ui.dark ? "#B4570F" : "#C95F0C" })
    readonly property var stili: [["grande", Ui.t("Titolo grande")], ["etichetta", Ui.t("Etichetta")], ["sottotitolo", Ui.t("Sottotitolo")], ["due-righe", Ui.t("Nome e chi è")], ["macchina", Ui.t("A macchina")]]
    property alias menu: menu
    property alias ask: ask
    readonly property bool scrive: activeFocusItem !== null && activeFocusItem.cursorPosition !== undefined
    readonly property bool libera: Mnt.attivo && !ask.visible && !uscita.visible && !menu.visible
    readonly property bool svelta: libera && !scrive

    function tutti() { return Mnt.elenco; }
    function pezziDi(tr) { return Mnt.elenco.filter(c => c.tr === tr); }
    function tipoTraccia(id) { const t = Mnt.tracce.find(x => x.id === id); return t ? t.t : ""; }
    function scegli(id, piu) { if (piu) sel = sel.includes(id) ? sel.filter(x => x !== id) : [id].concat(sel); else sel = [id]; }
    function base() { fondo.forceActiveFocus(); }
    function due(n) { return n < 10 ? "0" + n : String(n); }
    function orario(t) { const f = Math.round(Mnt.fps), s = Math.floor(t / f), h = Math.floor(s / 3600); return (h ? h + ":" + due(Math.floor(s % 3600 / 60)) : String(Math.floor(s / 60))) + ":" + due(s % 60) + "." + due(t % f); }
    function durataBreve(s) { s = s > 0 && s < 1 ? 1 : Math.round(s); const h = Math.floor(s / 3600); return (h ? h + ":" + due(Math.floor(s % 3600 / 60)) : String(Math.floor(s / 60))) + ":" + due(s % 60); }
    function tacca(s, passo) { return passo < 1 ? s.toLocaleString(Ui.loc, "f", 1) + "s" : durataBreve(s); }
    function say(t) { toast.text = t; toastT.restart(); }
    function mostraFile(f) { Sys.openWith("orbita-file", Sys.parent(f)); }
    function menuPezzo(x, y, c) {
        const m = mat[c.m], v = [[Ui.t("Dividi alla testina"), "minus", () => Mnt.dividi(sel, Mnt.ora)], [Ui.t("Duplica"), "copy", () => Mnt.duplica(sel)], [Ui.t("Copia"), "copy", () => Mnt.copia(sel)]];
        if (m && m.tipo === "video" && m.suono && !c.muto && tipoTraccia(c.tr) === "v") v.push([Ui.t("Stacca il suono"), "music", () => Mnt.separa(c.id)]);
        if (m && m.manca) v.push([Ui.t("Ritrova il file…"), "search", () => ritrova(c.m)]);
        v.push(null, [Ui.t("Elimina e chiudi il buco"), "trash", () => Mnt.elimina(sel, true), true], [Ui.t("Elimina e lascia il vuoto"), "trash", () => Mnt.elimina(sel, false), true]); menu.show(x, y, v);
    }
    function salta(v) { const b = Mnt.bordi([]), t = Mnt.ora, q = v > 0 ? b.find(x => x > t) : b.filter(x => x < t).pop(); if (q !== undefined) Mnt.vai(q); }

    // ── file ──
    property var porto: null                        // il materiale che si sta portando sulla linea
    property real portoX
    property real portoY
    onPortoXChanged: if (porto) ospita(Qt.point(portoX, portoY))
    onPortoYChanged: if (porto) ospita(Qt.point(portoX, portoY))
    onPortoChanged: if (!porto) linea.ospite = null
    function ospita(p) { linea.ospite = linea.dentro(p) ? linea.dovePosa(p) : null; }
    function posaPorto() { const p = Qt.point(portoX, portoY), i = porto.id; porto = null; if (linea.dentro(p)) { const d = linea.dovePosa(p); linea.zitta(); Mnt.aggiungi(i, d.tr, d.a); } }
    property bool subito: false
    function scegliFile(sulla) { subito = sulla; dialogo.open(); }
    function scegliProgetto() { dialogoP.open(); }
    property var poiCartella: null
    function scegliCartella(f) { poiCartella = f; dialogoC.open(); }
    property string perso: ""
    function ritrova(id) { perso = id; dialogoR.open(); }
    FileDialog { id: dialogo; title: Ui.t("Scegli video, foto e musica"); fileMode: FileDialog.OpenFiles; onAccepted: Mnt.importa(selectedFiles.map(String), "", win.subito ? Mnt.durata : -1) }
    FileDialog { id: dialogoP; title: Ui.t("Apri un montaggio"); nameFilters: ["Monta (*.monta)"]; onAccepted: Mnt.apri(String(selectedFile)) }
    FileDialog { id: dialogoR; title: Ui.t("Dov'è finito?"); onAccepted: Mnt.ritrova(win.perso, String(selectedFile)) }
    FolderDialog { id: dialogoC; title: Ui.t("Dove lo metto?"); onAccepted: win.poiCartella(String(selectedFolder)) }

    Connections {
        target: Mnt
        function onScelti(ids) { win.sel = ids; }
        function onStatoCambiato() { if (!Mnt.attivo) win.sel = []; Sys.here(Mnt.percorso); }
        function onCambiato() { const v = Mnt.elenco, r = win.sel.filter(i => v.some(c => c.id === i)); if (r.length !== win.sel.length) win.sel = r; }
        function onDetto(che, x) {
            const t = { "non-entrati": Ui.t("Questi non si aprono: %1", x), "mancano": Ui.t("Qualche file non è più al suo posto"), "ritrovati": Ui.t("File ritrovati: %1", x), "non-ritrovato": Ui.t("Non è lo stesso file, o non si apre"), "non-salvo": Ui.t("Non riesco a salvare: controlla lo spazio sul disco"),
                "spazio-leggera": Ui.t("Poco spazio: l'anteprima userà il file originale"), "senza-leggera": Ui.t("«%1»: l'anteprima userà il file originale", x), "non-si-apre": x === "nuova" ? Ui.t("Questo montaggio è fatto con una versione più nuova di Monta") : Ui.t("«%1» è rovinato o non è un montaggio", x), "gia-aperto": Ui.t("«%1» è già aperto in un'altra finestra", x), "guasto": Ui.t("Un file non si legge bene") }[che];
            if (t) win.say(t);
        }
    }
    Component.onCompleted: { Mnt.schermo(vo.videoSink); Mnt.comincia(); }
    property bool davvero: false
    onClosing: e => { if (Mnt.fuori.va && !davvero) { e.accepted = false; ask.show(Ui.t("Sto ancora esportando"), Ui.t("Se chiudi, il video non viene finito."), Ui.t("Chiudi lo stesso"), null, () => { win.davvero = true; win.close(); }, true); } else Mnt.salva(); }

    // ── tasti ──
    Shortcut { sequence: "Space"; enabled: win.svelta && !(win.activeFocusItem && win.activeFocusItem.ruolo !== undefined); onActivated: Mnt.gioca() }
    Shortcut { sequences: ["S", "Ctrl+B"]; enabled: win.svelta; onActivated: Mnt.dividi(win.sel, Mnt.ora) }
    Shortcut { sequences: ["Delete", "Backspace"]; enabled: win.svelta && win.sel.length > 0; onActivated: Mnt.elimina(win.sel, true) }
    Shortcut { sequence: "Shift+Delete"; enabled: win.svelta && win.sel.length > 0; onActivated: Mnt.elimina(win.sel, false) }
    Shortcut { sequence: "Ctrl+D"; enabled: win.svelta; onActivated: Mnt.duplica(win.sel) }
    Shortcut { sequence: "Ctrl+C"; enabled: win.svelta; onActivated: Mnt.copia(win.sel) }
    Shortcut { sequence: "Ctrl+X"; enabled: win.svelta; onActivated: { Mnt.copia(win.sel); Mnt.elimina(win.sel, true); } }
    Shortcut { sequence: "Ctrl+V"; enabled: win.svelta; onActivated: Mnt.incolla(Mnt.ora) }
    Shortcut { sequence: "Ctrl+A"; enabled: win.svelta; onActivated: win.sel = win.tutti().map(c => c.id) }
    Shortcut { sequence: "Ctrl+Z"; enabled: win.svelta; onActivated: Mnt.annulla() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: win.svelta; onActivated: Mnt.ripeti() }
    readonly property bool frecce: svelta && !(activeFocusItem && activeFocusItem.valore !== undefined)      // sui cursori le frecce sono loro
    Shortcut { sequence: "Left"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(Mnt.ora - 1); } }
    Shortcut { sequence: "Right"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(Mnt.ora + 1); } }
    Shortcut { sequence: "Shift+Left"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(Mnt.ora - Math.round(Mnt.fps)); } }
    Shortcut { sequence: "Shift+Right"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(Mnt.ora + Math.round(Mnt.fps)); } }
    Shortcut { sequence: "Alt+Left"; enabled: win.frecce && win.sel.length > 0; onActivated: Mnt.sposta(win.sel, "", -1) }
    Shortcut { sequence: "Alt+Right"; enabled: win.frecce && win.sel.length > 0; onActivated: Mnt.sposta(win.sel, "", 1) }
    Shortcut { sequence: "Up"; enabled: win.frecce; onActivated: { Mnt.ferma(); win.salta(-1); } }
    Shortcut { sequence: "Down"; enabled: win.frecce; onActivated: { Mnt.ferma(); win.salta(1); } }
    Shortcut { sequence: "Home"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(0); linea.mostra(0, 0); } }
    Shortcut { sequence: "End"; enabled: win.frecce; onActivated: { Mnt.ferma(); Mnt.vai(Mnt.durata); linea.mostra(Mnt.durata, Mnt.durata); } }
    Shortcut { sequences: ["+", "=", "Ctrl++"]; enabled: win.svelta; onActivated: linea.zoom(1.5, Mnt.ora * linea.pf - linea.vx) }
    Shortcut { sequences: ["-", "Ctrl+-"]; enabled: win.svelta; onActivated: linea.zoom(1 / 1.5, Mnt.ora * linea.pf - linea.vx) }
    Shortcut { sequence: "Ctrl+0"; enabled: win.svelta; onActivated: linea.tutto() }
    Shortcut { sequence: "T"; enabled: win.svelta; onActivated: Mnt.titolo("grande", Mnt.ora) }
    Shortcut { sequence: "Ctrl+I"; enabled: win.libera; onActivated: win.scegliFile(false) }
    Shortcut { sequence: "Ctrl+E"; enabled: win.libera && Mnt.durata > 0; onActivated: { Mnt.ferma(); uscita.apri(); } }
    Shortcut { sequence: "Ctrl+S"; enabled: Mnt.attivo; onActivated: if (Mnt.salva()) win.say(Ui.t("Salvato: lo fa da solo a ogni modifica")) }
    Shortcut { sequence: "Ctrl+N"; enabled: !ask.visible && !uscita.visible; onActivated: Mnt.nuovo() }
    Shortcut { sequence: "Ctrl+O"; enabled: !ask.visible && !uscita.visible; onActivated: win.scegliProgetto() }
    Shortcut { sequence: "Escape"; enabled: win.svelta; onActivated: win.sel = [] }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }

    Item { id: fondo; anchors.fill: parent; focus: true }
    DropArea { anchors.fill: parent; keys: ["text/uri-list"]
        onPositionChanged: d => { if (Mnt.attivo) win.ospita(Qt.point(d.x, d.y)); }
        onExited: linea.ospite = null
        onDropped: d => {
            linea.ospite = null; const u = d.urls.map(String), pr = u.find(x => x.endsWith(".monta")); d.accept(Qt.CopyAction);
            if (pr) { Mnt.apri(pr); return; }
            const p = Qt.point(d.x, d.y), nuovo = !Mnt.attivo; if (nuovo) Mnt.nuovo();
            if (!nuovo && linea.dentro(p)) { const q = linea.dovePosa(p); linea.zitta(); Mnt.importa(u, q.tr, q.a); } else Mnt.importa(u, "", nuovo ? 0 : -1);
        } }

    // ── sopra ──
    Rectangle {
        id: testa
        width: parent.width; height: 54; color: Ui.side; z: 4
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Ui.line }
        IconBtn { x: 12; y: 9; icon: "home"; tip: Ui.t("Tutti i montaggi"); onClicked: Mnt.chiudiProgetto() }
        Rectangle { x: 54; y: 9; width: Math.min(nm.implicitWidth + 24, 300); height: 36; radius: 11; color: nmm.containsMouse ? Ui.hover : "transparent"
            Text { id: nm; anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: Mnt.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 15; font.weight: Font.Bold }
            function cambia() { ask.show(Ui.t("Come si chiama?"), "", Ui.t("Rinomina"), Mnt.nome, t => Mnt.rinomina(t)); }
            Tasto { nome: Ui.t("Rinomina «%1»", Mnt.nome); onPremuto: parent.cambia() }
            MouseArea { id: nmm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.cambia() } }
        Text { anchors.centerIn: parent; visible: win.width > 980; width: 340; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideMiddle; textFormat: Text.PlainText; color: Mnt.stato === "guasto" ? Ui.danger : Ui.subtle; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold
            text: Mnt.stato === "guasto" ? Ui.t("Non salvato") : Mnt.lavori.length ? Ui.t("Preparo «%1» per l'anteprima: %2", Mnt.lavori[0].nome, Math.round(Mnt.lavori[0].k * 100) + "%") : Ui.t("Si salva da solo") }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; y: 9; spacing: 8
            Btn { visible: Mnt.manca.length > 0; text: Ui.t("Mancano %1 file", Mnt.manca.length); icon: "search"; danger: true; onClicked: menu.show(win.width - 260, 52, Mnt.manca.slice(0, 12).map(m => [m.nome, "search", () => win.ritrova(m.id)])) }
            Btn { main: true; icon: "save"; text: Mnt.fuori.va ? Math.floor(Mnt.fuori.k * 100) + "%" : Ui.t("Esporta"); enabled: Mnt.durata > 0; onClicked: { Mnt.ferma(); uscita.apri(); } } }
    }

    // ── in mezzo ──
    property real sotto: Math.max(210, Math.min(height - 300, height > 780 ? 314 : height * 0.38))
    readonly property real fianchi: Math.max(204, Math.min(270, width * 0.2))
    Scatola { id: scatola; win: win; y: testa.height; width: win.fianchi; height: parent.height - testa.height - win.sotto }
    Scheda { id: scheda; win: win; anchors.right: parent.right; y: testa.height; width: Math.max(232, win.fianchi); height: scatola.height }
    Item {
        id: mezzo
        x: scatola.width; y: testa.height; width: parent.width - scatola.width - scheda.width; height: scatola.height
        Rectangle { id: nero; x: 14; y: 14; width: parent.width - 28; height: parent.height - 72; radius: 16; color: "#0B1020"; clip: true
            VideoOutput { id: vo; anchors.fill: parent; anchors.margins: 6; fillMode: VideoOutput.PreserveAspectFit; visible: Mnt.durata > 0; Accessible.role: Accessible.Graphic; Accessible.name: Ui.t("Anteprima") }
            Column { visible: Mnt.durata === 0; anchors.centerIn: parent; spacing: 10; Og { nome: "monta"; width: Math.min(120, nero.height * 0.4); height: width; anchors.horizontalCenter: parent.horizontalCenter } Text { anchors.horizontalCenter: parent.horizontalCenter; text: Ui.t("Qui si guarda il montaggio"); color: "#B9C6DC"; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.DemiBold } }
            // il pezzo scelto si sposta e si ingrandisce direttamente sull'immagine
            MouseArea {
                id: su
                readonly property bool puo: win.primo !== null && !win.primo.titolo && win.sel.length === 1 && win.tipoTraccia(win.primo.tr) === "v" && !Mnt.va
                property point da
                property real x0
                property real y0
                property bool mosso: false
                anchors.fill: vo; cursorShape: puo ? Qt.SizeAllCursor : Qt.ArrowCursor
                onPressed: m => { win.base(); da = Qt.point(m.x, m.y); mosso = false; if (puo) { x0 = win.primo.x; y0 = win.primo.y; } }
                onPositionChanged: m => { if (!pressed || !puo) return; if (!mosso && Math.hypot(m.x - da.x, m.y - da.y) < 5) return; mosso = true; const r = vo.contentRect, a = v => Math.abs(v) < 0.015 ? 0 : v; Mnt.cambia(win.sel, { x: a(x0 + (m.x - da.x) / r.width), y: a(y0 + (m.y - da.y) / r.height) }, false); }
                onReleased: { if (mosso) Mnt.fineTocco(); else if (!puo) Mnt.gioca(); }
                onWheel: w => { if (puo) { Mnt.cambia(win.sel, { zoom: win.primo.zoom * (w.angleDelta.y > 0 ? 1.05 : 1 / 1.05) }, false); ruota.restart(); } }
                Timer { id: ruota; interval: 500; onTriggered: Mnt.fineTocco() }
            }
        }
        Item { y: parent.height - 52; width: parent.width; height: 44
            Text { x: 18; anchors.verticalCenter: parent.verticalCenter; text: win.orario(Mnt.ora) + (mezzo.width > 430 ? "  /  " + win.orario(Mnt.durata) : ""); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; font.features: { "tnum": 1 } }
            Row { anchors.centerIn: parent; spacing: 6
                IconBtn { icon: "prev"; tip: Ui.t("Taglio prima"); anchors.verticalCenter: parent.verticalCenter; onClicked: win.salta(-1) }
                Rectangle { width: 44; height: 44; radius: 22; color: pm.containsMouse ? Qt.darker(Ui.accent, 1.08) : Ui.accent; opacity: Mnt.durata > 0 ? 1 : 0.45; Ic { anchors.centerIn: parent; name: Mnt.va ? "pause" : "play"; size: 21; color: "white" }
                    Tasto { nome: Mnt.va ? Ui.t("Pausa") : Ui.t("Guarda"); onPremuto: Mnt.gioca() } MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Mnt.gioca() } }
                IconBtn { icon: "next"; tip: Ui.t("Taglio dopo"); anchors.verticalCenter: parent.verticalCenter; onClicked: win.salta(1) } }
            Row { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                IconBtn { property real era: 1; icon: Mnt.volume > 0 ? "vol" : "volOff"; tip: Ui.t("Volume dell'anteprima"); onClicked: { if (Mnt.volume > 0) { era = Mnt.volume; Mnt.metti_volume(0); } else Mnt.metti_volume(era); } }
                Bar { visible: mezzo.width > 430; width: 84; anchors.verticalCenter: parent.verticalCenter; value: Mnt.volume; onMoved: v => Mnt.metti_volume(v); onReleased: value = Qt.binding(() => Mnt.volume) } }
        }
    }
    Linea { id: linea; win: win; y: parent.height - win.sotto; width: parent.width; height: win.sotto }
    MouseArea { y: linea.y - 4; width: parent.width; height: 8; cursorShape: Qt.SplitVCursor; preventStealing: true; onPositionChanged: m => { if (pressed) win.sotto = Math.max(190, Math.min(win.height - 270, win.height - mapToItem(win.contentItem, 0, m.y).y)); } }

    // quello che si sta portando
    Rectangle { visible: win.porto !== null; x: win.portoX - 20; y: win.portoY - 16; width: Math.min(200, pt.implicitWidth + 28); height: 34; radius: 12; z: 60; color: win.porto ? win.tinte[win.porto.tipo] : "transparent"; Text { id: pt; anchors.fill: parent; anchors.margins: 9; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.porto ? win.porto.nome : ""; color: "white"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold } }
    Inizio { win: win; anchors.fill: parent; visible: !Mnt.attivo; z: 50 }
    Uscita { id: uscita; win: win }
    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 66; z: 95; width: Math.min(win.width - 60, toast.implicitWidth + 34); height: 36; radius: 18; color: "#1C2430"; opacity: toastT.running ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Text { id: toast; anchors.centerIn: parent; width: Math.min(implicitWidth, parent.width - 30); elide: Text.ElideRight; textFormat: Text.PlainText; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold; Accessible.role: Accessible.AlertMessage; Accessible.name: text } Timer { id: toastT; interval: 3600 } }
    Menu { id: menu }
    Ask { id: ask }
}
