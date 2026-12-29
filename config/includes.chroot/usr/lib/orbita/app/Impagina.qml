import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import OrbitaImpagina 1.0 as Carta
import "ui"
import "impagina"

// Impagina: pagine vere, da stampare.  orbita-app impagina [DOCUMENTO.impagina]
// Il documento e le mani stanno in impagina.py; qui la finestra, i pannelli e la casella nascosta che tiene la tastiera quando si scrive
Window {
    id: win
    width: 1240; height: 780
    minimumWidth: 900; minimumHeight: 560
    visible: true
    title: Imp.aperto ? Imp.nome + " · " + Ui.t("Impagina") : Ui.t("Impagina")
    color: Ui.side
    property bool chiusa: false
    readonly property alias menu: menu_
    readonly property alias chiedi: ask
    readonly property alias selettore: sel
    readonly property alias caratteri: car
    readonly property var formati: ["A4", "A5", "A3", "A6", "dl", "quadrato", "cartolina", "biglietto", "misura"]
    readonly property var attrezzi: [["scegli", "scegli", Ui.t("Scegli e sposta"), "V"], ["testo", "text", Ui.t("Testo"), "T"], ["foto", "img", Ui.t("Foto"), "F"], ["rett", "rett", Ui.t("Rettangolo"), "R"], ["cerchio", "cerchio", Ui.t("Cerchio"), "C"], ["triangolo", "triangolo", Ui.t("Triangolo"), "G"], ["stella", "stella", Ui.t("Stella"), "S"], ["linea", "linea", Ui.t("Linea"), "L"]]
    function nomeFormato(f) { return ({ quadrato: Ui.t("Quadrato"), biglietto: Ui.t("Biglietto"), cartolina: Ui.t("Cartolina"), dl: Ui.t("Pieghevole"), misura: Ui.t("Su misura") })[f] || f; }
    function dico(t) { toast.text = t; toastT.restart(); }
    function pronta() { if (!Imp.scrivendo) mani.forceActiveFocus(); }
    function apri(p) { if (Imp.apri(p)) { Sys.here(p); pronta(); } }
    function modello(m) { Imp.modello(m); pronta(); }
    function bianca(f) { nuova.apri(f); }
    function sfoglia() { scegliDoc.open(); }
    function scegliFoto() { scegliF.open(); }
    function ritaglia() { if (Imp.ritaglia) Imp.finisci(); else { const o = Imp.info; Imp.finisci(); Imp.spostaDentro(); } }
    function casa() { Imp.chiudi(); Sys.here(""); }
    function esporta() { Imp.finisci(); esp.apri(); }
    function voce(cosa, d) {
        if (cosa !== "scrivi" || !Imp.aperto) return null;
        if (!Imp.scrivendo) { if (Imp.info.k !== "testo" || Imp.info.n !== 1) return null; Imp.scriviQui(); }
        ed.insert(ed.cursorPosition, d); return "";
    }
    Component.onCompleted: { colora(); if (Sys.arg !== "") { if (Imp.apri(Sys.arg)) Sys.here(Sys.arg); } pronta(); }
    onClosing: Imp.chiudi()
    function colora() { tela.colori({ accento: String(Ui.accent), tavolo: Ui.dark ? "#10151E" : "#DCE5F1", riga: String(Ui.line), scuro: String(Ui.muted), carta: String(Ui.card) }); }
    Connections { target: Ui; function onDarkChanged() { win.colora(); } function onAccentChanged() { win.colora(); } }
    Connections { target: Sys; function onFinished(t) { if (t !== "") win.dico(Ui.t(t)); } }
    Connections {
        target: Imp
        function onAvviso(t) { win.dico(t); }
        function onChiesto(c) { if (c === "foto") win.scegliFoto(); }
        function onStato() { if (Imp.aperto && Imp.statoFile === "salvato") Sys.here(Imp.percorso); }
        function onEntra(t, a, b) { ed.metti(t, a, b); }
        function onEsce() { mani.forceActiveFocus(); }
    }

    // ── tastiera ──
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Shortcut { sequence: "Ctrl+O"; onActivated: win.sfoglia() }
    component Via: Shortcut { enabled: Imp.aperto && !esp.visible && !nuova.visible && !ask.visible }
    Via { sequence: "Ctrl+Z"; onActivated: Imp.annulla() }
    Via { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; onActivated: Imp.ripeti() }
    Via { sequence: "Ctrl+S"; onActivated: Imp.salva() }
    Via { sequences: ["Ctrl+E", "Ctrl+P"]; onActivated: win.esporta() }
    Via { sequence: "Ctrl+D"; onActivated: Imp.duplica() }
    Via { sequence: "Ctrl+0"; onActivated: tela.adatta() }
    Via { sequence: "Ctrl+1"; onActivated: tela.scala(1) }
    Via { sequences: ["Ctrl++", "Ctrl+="]; onActivated: tela.ingrandisci(1.25, -1, -1) }
    Via { sequence: "Ctrl+-"; onActivated: tela.ingrandisci(0.8, -1, -1) }
    Via { sequence: "Ctrl+Shift+Up"; onActivated: Imp.ordine("cima") }
    Via { sequence: "Ctrl+Shift+Down"; onActivated: Imp.ordine("fondo") }
    Via { sequence: "Ctrl+Up"; enabled: Imp.aperto && !Imp.scrivendo; onActivated: Imp.ordine("su") }
    Via { sequence: "Ctrl+Down"; enabled: Imp.aperto && !Imp.scrivendo; onActivated: Imp.ordine("giu") }
    Item {
        id: mani
        focus: true
        Keys.onPressed: e => {
            if (!Imp.aperto) return;
            const c = e.modifiers & Qt.ControlModifier, k = e.key, m = e.modifiers & Qt.ShiftModifier ? 10 : 1; e.accepted = true;
            if (c && k === Qt.Key_A) Imp.tutto(); else if (c && k === Qt.Key_C) Imp.copia(false); else if (c && k === Qt.Key_X) Imp.copia(true); else if (c && k === Qt.Key_V) Imp.incolla(); else if (c && k === Qt.Key_L) Imp.imposta("bl", !Imp.info.bl);
            else if (c || e.modifiers & Qt.AltModifier) e.accepted = false;
            else if (k === Qt.Key_Delete || k === Qt.Key_Backspace) Imp.elimina();
            else if (k === Qt.Key_Escape) { if (Imp.carica || Imp.ritaglia) Imp.finisci(); else if (Imp.attrezzo !== "scegli") Imp.prendi("scegli"); else tela.nessuno(); }
            else if (k === Qt.Key_Left) Imp.sposta(-m, 0); else if (k === Qt.Key_Right) Imp.sposta(m, 0); else if (k === Qt.Key_Up) Imp.sposta(0, -m); else if (k === Qt.Key_Down) Imp.sposta(0, m);
            else if (k === Qt.Key_PageDown) Imp.vai(Math.min(Imp.quante - 1, Imp.pagina + 1)); else if (k === Qt.Key_PageUp) Imp.vai(Math.max(0, Imp.pagina - 1));
            else if (k === Qt.Key_Return || k === Qt.Key_Enter) Imp.scriviQui();
            else if (k === Qt.Key_Space) { if (!e.isAutoRepeat) spazio = true; }
            else if (k === Qt.Key_W) Imp.mostra("pulito");
            else { const a = win.attrezzi.find(x => x[3] === e.text.toUpperCase()); if (a) Imp.prendi(a[0]); else e.accepted = false; }
        }
        property bool spazio: false
        Keys.onReleased: e => { if (e.key === Qt.Key_Space && !e.isAutoRepeat) spazio = false; }
        onActiveFocusChanged: if (!activeFocus) spazio = false
    }

    Inizio { id: inizio; anchors.fill: parent; visible: !Imp.aperto; app: win }

    Item {
        id: lavoro
        anchors.fill: parent; visible: Imp.aperto
        // ── sopra ──
        Item {
            id: capo
            width: parent.width; height: 58
            Row {
                x: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                Att { icon: "left"; tip: Ui.t("Tutti i documenti"); onClicked: win.casa() }
                Og { width: 32; height: 32; nome: "impagina"; anchors.verticalCenter: parent.verticalCenter }
                Column { anchors.verticalCenter: parent.verticalCenter; spacing: 0
                    Text { width: Math.min(implicitWidth, capo.width / 2 - at.width / 2 - 110); elide: Text.ElideRight; textFormat: Text.PlainText; text: Imp.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 14; font.weight: Font.Bold
                        Tasto { nome: Ui.t("Rinomina"); spiega: Imp.nome; onPremuto: capo.rinomina() } MouseArea { anchors.fill: parent; cursorShape: Qt.IBeamCursor; onClicked: capo.rinomina() } }
                    Text { text: Imp.statoFile === "salvato" ? Ui.t("Salvato") : Imp.statoFile === "male" ? Ui.t("Non salvato") : Imp.statoFile === "salvo" ? Ui.t("Salvo da solo…") : Ui.t("Si salva da solo"); color: Imp.statoFile === "male" ? Ui.danger : Ui.subtle; font.family: Ui.font; font.pixelSize: 11 } }
            }
            function rinomina() { ask.show(Ui.t("Che nome gli diamo?"), "", Ui.t("Rinomina"), Imp.nome, n => Imp.rinomina(n)); }
            Rectangle {
                id: at
                anchors.centerIn: parent; width: ar.width + 12; height: 44; radius: 16; color: Ui.card; border.width: 1; border.color: Ui.line
                Row { id: ar; x: 6; y: 4; spacing: 2; Repeater { model: win.attrezzi; Att { required property var modelData; icon: modelData[1]; tip: modelData[2] + "  " + modelData[3]; on: Imp.attrezzo === modelData[0] && !Imp.carica; onClicked: { Imp.prendi(modelData[0]); win.pronta(); } } } }
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                Att { icon: "undo"; tip: Ui.t("Annulla"); enabled: Imp.puoAnnulla; onClicked: Imp.annulla() }
                Att { icon: "undo"; tip: Ui.t("Ripeti"); enabled: Imp.puoRipeti; onClicked: Imp.ripeti(); transform: Scale { xScale: -1; origin.x: 18 } }
                Item { width: 4; height: 1 }
                Btn { visible: Imp.guai.length > 0 && capo.width > 1000; implicitHeight: 38; text: String(Imp.guai.length); icon: "eye"; onClicked: win.esporta(); Accessible.name: Ui.t("%1 cose da guardare", Imp.guai.length) }
                Btn { implicitHeight: 38; main: true; icon: "print"; text: Ui.t("Esporta"); onClicked: win.esporta() }
            }
        }

        // ── le pagine ──
        Rectangle {
            id: lato
            x: 10; y: capo.height; width: 126; height: parent.height - y - 10; radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line
            readonly property real lw: 78
            readonly property real lh: Math.min(120, lw * (Imp.doc.h || 1) / (Imp.doc.w || 1))
            readonly property real mw: lh * (Imp.doc.w || 1) / (Imp.doc.h || 1)
            component Foglietto: Item {
                id: fg
                property int pag: 0
                property bool qui: false
                property string nome
                width: lato.width - 2; height: lato.lh + 30
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 2; width: lato.mw + 8; height: lato.lh + 8; radius: 8; color: "transparent"; border.width: fg.qui ? 3 : 1; border.color: fg.qui ? Ui.accent : Ui.line
                    Carta.Mini { x: 4; y: 4; width: lato.mw; height: lato.lh; pag: fg.pag } }
                Text { anchors.horizontalCenter: parent.horizontalCenter; y: lato.lh + 12; text: fg.nome; color: fg.qui ? Ui.accent : Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: fg.qui ? Font.Bold : Font.Medium }
            }
            ListView {
                id: lv
                property int tiro: -1
                property int verso: -1
                x: 1; y: 10; width: parent.width - 2; height: parent.height - 56 - y; clip: true; model: Imp.quante; boundsBehavior: Flickable.StopAtBounds; interactive: tiro < 0; reuseItems: false
                C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Ui.alpha(Ui.ink, 0.2) } }
                header: Item {
                    width: lv.width; height: lato.lh + 44
                    Foglietto { pag: -1; qui: Imp.suMastro; nome: Ui.t("Mastro") }
                    Tasto { anchors.margins: 6; nome: Ui.t("Pagina mastro"); spiega: Ui.t("Quello che metti qui compare su tutte le pagine"); acceso: Imp.suMastro; onPremuto: Imp.vai(-1) }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { Imp.vai(-1); win.pronta(); } }
                    Rectangle { x: 16; width: parent.width - 32; y: parent.height - 8; height: 1; color: Ui.line }
                }
                delegate: Item {
                    id: de
                    required property int index
                    width: lv.width; height: lato.lh + 34
                    opacity: lv.tiro === index ? 0.4 : 1
                    function voci() { const i = index, c = Imp.doc.conMastro || []; return [[Ui.t("Duplica"), "copy", () => Imp.duplicaPagina(i)], [Ui.t("Sposta su"), "left", () => Imp.spostaPagina(i, i - 1)], [Ui.t("Sposta giù"), "right", () => Imp.spostaPagina(i, i + 1)], [Ui.t("Usa la pagina mastro"), c[i] ? "check" : "", () => Imp.mastroSiNo(i)], null, [Ui.t("Elimina la pagina"), "trash", () => Imp.togliPagina(i), true]]; }
                    Foglietto { pag: de.index; qui: !Imp.suMastro && Imp.pagina === de.index; nome: String(de.index + (Imp.doc.pri || 1)) }
                    Rectangle { visible: lv.tiro >= 0 && lv.verso === de.index && lv.verso !== lv.tiro; x: 12; width: parent.width - 24; y: lv.verso > lv.tiro ? parent.height - 3 : -2; height: 4; radius: 2; color: Ui.accent }
                    Tasto { anchors.margins: 4; nome: Ui.t("Pagina %1", de.index + 1); acceso: parent.children[0].qui; onPremuto: Imp.vai(de.index)
                        Keys.onMenuPressed: { const p = mapToItem(null, 60, 40); menu_.show(p.x, p.y, de.voci()); } }
                    MouseArea {
                        id: dm
                        property real y0: 0
                        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor; preventStealing: true
                        onPressed: m => y0 = m.y
                        onPositionChanged: m => { if (!(pressedButtons & Qt.LeftButton)) return; if (lv.tiro < 0 && Math.abs(m.y - y0) > 8) lv.tiro = de.index; if (lv.tiro >= 0) { const q = mapToItem(lv.contentItem, 0, m.y).y; lv.verso = Math.max(0, Math.min(Imp.quante - 1, Math.floor(q / de.height))); const s = mapToItem(lv, 0, m.y).y; if (s < 24) lv.contentY = Math.max(lv.originY, lv.contentY - 8); else if (s > lv.height - 24) lv.contentY = Math.max(lv.originY, Math.min(lv.originY + lv.contentHeight - lv.height, lv.contentY + 8)); } }
                        onReleased: { const a = lv.tiro, b = lv.verso; lv.tiro = lv.verso = -1; if (a >= 0 && b >= 0 && a !== b) Imp.spostaPagina(a, b); }
                        onClicked: m => { if (m.button === Qt.RightButton) { const p = mapToItem(null, m.x, m.y); menu_.show(p.x, p.y, de.voci()); } else { Imp.vai(de.index); win.pronta(); } }
                    }
                }
            }
            Btn { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; implicitHeight: 34; icon: "plus"; text: Ui.t("Pagina"); onClicked: { Imp.aggiungiPagina(); win.pronta(); } }
        }

        // ── il tavolo ──
        Item {
            id: mezzo
            x: lato.x + lato.width + 10; y: capo.height; width: parent.width - x - 296 - 20; height: parent.height - y - 10
            clip: true
            Carta.Tavolo {
                id: tela
                width: parent.width; height: parent.height - 40
                property var punte: ({ freccia: Qt.ArrowCursor, croce: Qt.CrossCursor, mano: Qt.OpenHandCursor, pugno: Qt.ClosedHandCursor, sposta: Qt.SizeAllCursor, dito: Qt.PointingHandCursor, gira: Qt.PointingHandCursor, testo: Qt.IBeamCursor, tirao: Qt.SizeHorCursor, tirav: Qt.SizeVerCursor, tirad: Qt.SizeFDiagCursor, tiras: Qt.SizeBDiagCursor, guidav: Qt.SplitHCursor, guidao: Qt.SplitVCursor, carico: Qt.DragCopyCursor })
                function nessuno() { Imp.lascia_tutto(); }
                onMenu: (x, y) => win.menuTela(x, y)
                Accessible.role: Accessible.Canvas; Accessible.name: Ui.t("Pagina %1 di %2", Imp.pagina + 1, Imp.quante)
                MouseArea {
                    id: ma
                    anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton; preventStealing: true
                    cursorShape: mani.spazio ? (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor) : tela.punte[tela.punta] || Qt.ArrowCursor
                    onPressed: m => { if (!Imp.scrivendo) mani.forceActiveFocus(); tela.premi(m.x, m.y, mani.spazio ? 4 : m.button, m.modifiers); if (!Imp.scrivendo) mani.forceActiveFocus(); }
                    onPositionChanged: m => tela.muovi(m.x, m.y, m.modifiers, pressed)
                    onReleased: m => tela.lascia(m.x, m.y)
                    onDoubleClicked: m => { if (m.button === Qt.LeftButton) tela.doppio(m.x, m.y); }
                    onWheel: w => { if (w.modifiers & Qt.ControlModifier) tela.ingrandisci(Math.pow(1.0016, w.angleDelta.y), w.x, w.y); else { const p = w.pixelDelta, dx = p.x || w.angleDelta.x / 2, dy = p.y || w.angleDelta.y / 2; if (w.modifiers & Qt.ShiftModifier) tela.scorri(dx || dy, 0); else tela.scorri(dx, dy); } }
                }
                PinchHandler { target: null; onActiveScaleChanged: d => tela.ingrandisci(d, centroid.position.x, centroid.position.y) }
                DropArea { anchors.fill: parent; keys: ["text/uri-list"]; onDropped: d => { let k = 0; for (const u of d.urls) { tela.lasciaFoto(String(u), d.x + 14 * k, d.y + 14 * k); k++; } d.acceptProposedAction(); } }
                Rectangle {           // il cursore che lampeggia
                    readonly property var q: Imp.punto
                    visible: Imp.scrivendo && q[3] > 0 && batte.si; x: q[0] - 1; y: q[1]; width: 2; height: q[3]; rotation: q[2]; transformOrigin: Item.Top; antialiasing: true; color: Ui.accent
                    onQChanged: { batte.si = true; batte.restart(); }
                    Timer { id: batte; property bool si: true; interval: 530; repeat: true; running: Imp.scrivendo; onTriggered: si = !si }
                }
                Rectangle { visible: Imp.suMastro || Imp.ritaglia || Imp.carica; anchors.horizontalCenter: parent.horizontalCenter; y: 34; width: Math.min(parent.width - 20, avv.implicitWidth + 32); height: 32; radius: 16; color: "#1C2430"
                    Text { id: avv; anchors.centerIn: parent; width: Math.min(implicitWidth, tela.width - 52); elide: Text.ElideRight; text: Imp.carica ? Ui.t("Clicca il riquadro in cui il testo continua, o disegnane uno nuovo") : Ui.t(Imp.ritaglia ? "Trascina la foto dentro il riquadro. Esc quando hai finito" : "Pagina mastro: quello che metti qui compare su tutte le pagine"); color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold } }
            }
            // la casella che tiene la tastiera: non si vede, il testo lo disegna il tavolo
            TextEdit {
                id: ed
                property bool zitto: false
                x: 0; y: 0; width: 10; height: 10; opacity: 0; enabled: Imp.scrivendo; textFormat: TextEdit.PlainText; wrapMode: TextEdit.NoWrap; selectByMouse: false; persistentSelection: true
                Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Testo")
                function metti(t, a, b) { zitto = true; if (text !== t) text = t; cursorPosition = Math.min(a, length); if (a !== b) moveCursorSelection(b, TextEdit.SelectCharacters); else deselect(); zitto = false; forceActiveFocus(); }
                function dice() { if (!zitto && Imp.scrivendo) Imp.cursore(selectionStart === selectionEnd ? cursorPosition : cursorPosition === selectionStart ? selectionEnd : selectionStart, cursorPosition); }
                function va(p, m) { if (m & Qt.ShiftModifier) moveCursorSelection(p, TextEdit.SelectCharacters); else cursorPosition = p; }
                onTextChanged: if (!zitto && Imp.scrivendo) { Imp.scritto(text); dice(); }
                onCursorPositionChanged: dice()
                onSelectionStartChanged: dice()
                onSelectionEndChanged: dice()
                Keys.priority: Keys.BeforeItem
                Keys.onShortcutOverride: e => { if (e.modifiers & Qt.ControlModifier && [Qt.Key_Z, Qt.Key_Y, Qt.Key_B, Qt.Key_I, Qt.Key_U].includes(e.key) || e.key === Qt.Key_Escape) e.accepted = true; }
                Keys.onPressed: e => {
                    const c = e.modifiers & Qt.ControlModifier, k = e.key; e.accepted = true;
                    if (c && k === Qt.Key_Z) { if (e.modifiers & Qt.ShiftModifier) Imp.ripeti(); else Imp.annulla(); }
                    else if (c && k === Qt.Key_Y) Imp.ripeti();
                    else if (c && k === Qt.Key_B) Imp.testo("p", Imp.info.par.p >= 700 ? 400 : 700); else if (c && k === Qt.Key_I) Imp.testo("i", !Imp.info.par.i); else if (c && k === Qt.Key_U) Imp.testo("u", !Imp.info.par.u);
                    else if (k === Qt.Key_Escape) Imp.finisci();
                    else if (c || e.modifiers & Qt.AltModifier) e.accepted = false;
                    else if (k === Qt.Key_Up) va(Imp.riga(cursorPosition, "su"), e.modifiers); else if (k === Qt.Key_Down) va(Imp.riga(cursorPosition, "giu"), e.modifiers);
                    else if (k === Qt.Key_Home) va(Imp.riga(cursorPosition, "inizio"), e.modifiers); else if (k === Qt.Key_End) va(Imp.riga(cursorPosition, "fine"), e.modifiers);
                    else if (k === Qt.Key_Tab) insert(cursorPosition, "\t");
                    else e.accepted = false;
                }
            }
            Rectangle {
                y: parent.height - 40; width: parent.width; height: 40; color: Ui.card
                Row { x: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Att { width: 32; height: 30; sopra: true; icon: "guide"; tip: Ui.t("Margini e guide"); on: Imp.mostraGuide; onClicked: Imp.mostra("guide") }
                    Att { width: 32; height: 30; sopra: true; icon: "calamita"; tip: Ui.t("Aggancia (Ctrl per farne a meno)"); on: Imp.calamita; onClicked: Imp.mostra("calamita") }
                    Att { width: 32; height: 30; sopra: true; icon: "eye"; tip: Ui.t("Come viene stampata") + "  W"; on: Imp.soloPagina; onClicked: Imp.mostra("pulito") } }
                Text { anchors.centerIn: parent; visible: mezzo.width > 420; text: Imp.suMastro ? Ui.t("Pagina mastro") : Ui.t("Pagina %1 di %2", Imp.pagina + 1, Imp.quante); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
                Row { anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Att { width: 32; height: 30; sopra: true; icon: "minus"; tip: Ui.t("Rimpicciolisci"); onClicked: tela.ingrandisci(0.8, -1, -1) }
                    Rectangle { width: 54; height: 30; radius: 9; color: zm.containsMouse ? Ui.hover : "transparent"; Text { anchors.centerIn: parent; text: Math.round(tela.zoom * 100) + "%"; color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                        Tasto { nome: Ui.t("Adatta alla finestra"); spiega: Math.round(tela.zoom * 100) + "%"; onPremuto: tela.adatta() } MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tela.adatta() } }
                    Att { width: 32; height: 30; sopra: true; icon: "plus"; tip: Ui.t("Ingrandisci"); onClicked: tela.ingrandisci(1.25, -1, -1) }
                    Att { width: 32; height: 30; sopra: true; icon: "fit"; tip: Ui.t("Adatta alla finestra"); onClicked: tela.adatta() } }
            }
            Tondo { raggio: 18; sfondo: Ui.side }
            Rectangle { anchors.fill: parent; radius: 18; color: "transparent"; border.width: 1; border.color: Ui.line }
        }

        Rectangle {
            anchors.right: parent.right; anchors.rightMargin: 10; y: capo.height; width: 296; height: parent.height - y - 10; radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line
            Pannello { anchors.fill: parent; anchors.margins: 1; app: win }
        }
    }

    function menuTela(x, y) {
        const i = Imp.info, p = tela.mapToItem(null, x, y), L = [];
        if (!i.n) { L.push([Ui.t("Incolla"), "copy", () => Imp.incolla()], [Ui.t("Seleziona tutto"), "", () => Imp.tutto()], null, [Ui.t("Togli le guide da questa pagina"), "", () => Imp.senzaGuide()], [Ui.t("Torna a com’era all’apertura"), "undo", () => Imp.comEra()]); menu_.show(p.x, p.y, L); return; }
        if (i.k === "testo" && i.n === 1) { L.push([Ui.t("Scrivi"), "pencil", () => Imp.scriviQui()], [Ui.t("Continua in un altro riquadro"), "arrow", () => Imp.collega()]); if (i.avanza && !Imp.suMastro) L.push([Ui.t("Aggiungi le pagine che servono"), "plus", () => Imp.riempiPagine()]); L.push(null); }
        if (i.k === "foto" && i.n === 1) { L.push([i.pixel ? Ui.t("Cambia foto") : Ui.t("Scegli una foto"), "img", () => win.scegliFoto()]); if (i.pixel) L.push([Ui.t("Sposta dentro"), "crop", () => win.ritaglia()]); L.push(null); }
        L.push([Ui.t("Taglia"), "", () => Imp.copia(true)], [Ui.t("Copia"), "copy", () => Imp.copia(false)], [Ui.t("Duplica"), "", () => Imp.duplica()], null, [Ui.t("Porta davanti a tutto"), "", () => Imp.ordine("cima")], [Ui.t("Porta dietro a tutto"), "", () => Imp.ordine("fondo")], [i.bl ? Ui.t("Sblocca") : Ui.t("Blocca"), "lock", () => Imp.imposta("bl", !i.bl)], null, [Ui.t("Elimina"), "trash", () => Imp.elimina(), true]);
        menu_.show(p.x, p.y, L);
    }

    FileDialog { id: scegliF; title: Ui.t("Scegli una foto"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.svg *.gif *.bmp *.tif *.tiff *.heic *.avif *.PNG *.JPG *.JPEG *.HEIC)"]; onAccepted: Imp.foto(String(selectedFile)) }
    FileDialog { id: scegliDoc; title: Ui.t("Apri un documento"); nameFilters: ["Impagina (*.impagina)"]; onAccepted: win.apri(Sys.path(String(selectedFile))) }
    Rectangle { z: 120; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 64; width: Math.min(parent.width - 40, toast.implicitWidth + 36); height: 40; radius: 20; color: "#1C2430"; opacity: toastT.running ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Text { id: toast; anchors.centerIn: parent; width: Math.min(implicitWidth, win.width - 76); elide: Text.ElideRight; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold; Accessible.role: Accessible.AlertMessage; Accessible.name: text } Timer { id: toastT; interval: 3600 } }
    Nuova { id: nuova; app: win }
    Esporta { id: esp; app: win }
    Caratteri { id: car }
    Colore { id: sel }
    Menu { id: menu_ }
    Ask { id: ask }
}
