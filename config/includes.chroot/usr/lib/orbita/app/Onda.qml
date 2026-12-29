import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import Orbita.Onda 1.0
import "ui"
import "onda"

// Onda: registrare e montare l'audio su più tracce.  orbita-app onda [FILE.onda | AUDIO…]
// Al centro il nastro (onda/tela.py), a sinistra le teste delle tracce, a destra il pezzo scelto, sotto i comandi. Il lavoro si salva da solo.
Window {
    id: win
    width: Math.min(1360, Screen.width - 80); height: Math.min(860, Screen.height - 160)
    minimumWidth: 960; minimumHeight: 560
    visible: true
    title: Ond.schermataIniziale ? "Onda" : (Ond.nome || Ui.t("Senza titolo")) + (Ond.modificato ? " •" : "")
    color: Ui.bg

    property bool aperto: false
    property bool poiRegistra: false
    readonly property string audio: Ui.t("Audio") + " (*.wav *.mp3 *.flac *.ogg *.oga *.opus *.m4a *.aac *.aif *.aiff *.wma *.mp4 *.mkv *.webm *.mov)"
    readonly property bool libera: !Ond.schermataIniziale && !menu.visible && !ask.visible && !esporta.visible && !tasti.visible && !reg.visible
    function allaTela() { nastro.forceActiveFocus(); }
    function dici(t, a) { avviso.mostra(Ui.t(t, a)); }
    function chiedi(a, b, c, f) { ask.show(a, b, c, null, f, true); }
    function dura(p) { const s = Math.round(p / 48000), z = v => String(v).padStart(2, "0"), o = Math.floor(s / 3600); return (o ? o + ":" + z(Math.floor(s / 60) % 60) : Math.floor(s / 60)) + ":" + z(s % 60); }
    function uri(p) { return "file://" + p.split("/").map(encodeURIComponent).join("/"); }
    function salvaCome() { salva.currentFolder = uri(Ond.cartella()); salva.selectedFile = uri(Ond.cartella() + "/" + (Ond.nome || Ui.t("Progetto")) + ".onda"); salva.open(); }
    function registra() { if (Ond.registra) { Ond.smetti(); allaTela(); } else reg.mostra(); }
    function percorsi(l) { const r = []; for (let i = 0; i < l.length; i++) r.push(Sys.path(String(l[i]))); return r; }
    function menuPezzi(x, y) {
        const s = Ond.stato, F = k => () => Ond.fai(k), L = [];
        if (s.n > 0) L.push([Ui.t("Dividi nel cursore"), "crop", F("dividi")], [Ui.t("Taglia"), "minus", F("taglia")], [Ui.t("Copia"), "copy", F("copia")], [Ui.t("Duplica"), "plus", F("duplica")]);
        if (s.memo > 0) L.push([Ui.t("Incolla nel cursore"), "doc", F("incolla")]);
        if (s.n > 0) L.push([Ui.t("Incrocia con il vicino"), "blur", F("incrocia")], [Ui.t("Più forte che si può"), "up", F("pieno")], [Ui.t("Ripulisci…"), "sparkle", () => fianco.lato = "pulisci"], null, [Ui.t("Elimina e accosta"), "left", F("eliminaChiudi")], [Ui.t("Elimina"), "trash", F("elimina"), true]);
        else L.push([Ui.t("Metti un audio…"), "music", () => metti.open()], [Ui.t("Aggiungi una traccia"), "plus", () => Ond.nuovaTraccia("")], [Ui.t("Scegli tutto"), "check", F("tutto")]);
        menu.show(x, y, L);
    }
    Component.onCompleted: { if (Sys.arg !== "") Ond.apri(Sys.arg); }
    onClosing: c => { if (Ond.occupato && !win.via) { c.accepted = false; chiedi(Ui.t("Chiudere adesso?"), Ui.t("Onda sta ancora scrivendo un file: se chiudi, quel file non ci sarà."), Ui.t("Chiudi"), () => { win.via = true; win.close(); }); } }
    property bool via: false

    Connections { target: Sys; function onOpened(p) { Ond.apri(p); } }
    Connections {
        target: Ond
        function onAvviso(t, a) { win.dici(t, a); }
        function onChiediNome() { win.salvaCome(); }
        function onAperto() { win.aperto = true; if (win.poiRegistra) { win.poiRegistra = false; reg.mostra(); } else win.allaTela(); }
        function onStoria() { if (Ond.file !== "") Sys.here(Ond.file); }
        function onEsportato(p, nota) { avviso.mostra(nota === "forte" ? Ui.t("Salvato come «%1». In qualche punto era troppo forte: l'ho trattenuto", p.split("/").pop()) : Ui.t("Salvato come «%1»", p.split("/").pop()), Ui.t("Mostra"), () => Sys.openWith("orbita-file", p.slice(0, p.lastIndexOf("/")) || "/")); }
    }
    FileDialog { id: apri; title: Ui.t("Apri un audio"); fileMode: FileDialog.OpenFiles; nameFilters: [win.audio.replace("(", "(*.onda "), win.audio, Ui.t("Progetti di Onda") + " (*.onda)"]; onAccepted: Ond.apriTutti(win.percorsi(selectedFiles)) }
    FileDialog { id: metti; title: Ui.t("Metti un audio"); fileMode: FileDialog.OpenFiles; nameFilters: [win.audio]; onAccepted: Ond.importa(win.percorsi(selectedFiles)) }
    FileDialog { id: salva; title: Ui.t("Salva con nome"); fileMode: FileDialog.SaveFile; defaultSuffix: "onda"; nameFilters: [Ui.t("Progetti di Onda") + " (*.onda)"]; onAccepted: Ond.salva(Sys.path(String(selectedFile))) }

    // ── scorciatoie ──
    component Sc: Shortcut { property string k; enabled: win.libera; onActivated: Ond.fai(k) }
    Sc { sequence: "Ctrl+C"; k: "copia" } Sc { sequence: "Ctrl+X"; k: "taglia" } Sc { sequence: "Ctrl+V"; k: "incolla" } Sc { sequence: "Ctrl+D"; k: "duplica" } Sc { sequence: "Ctrl+A"; k: "tutto" }
    Shortcut { sequence: "Ctrl+Z"; enabled: win.libera; onActivated: Ond.annulla() } Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: win.libera; onActivated: Ond.ripeti() }
    Shortcut { sequence: "Ctrl+S"; enabled: win.libera; onActivated: Ond.salva("") } Shortcut { sequence: "Ctrl+Shift+S"; enabled: win.libera; onActivated: win.salvaCome() } Shortcut { sequence: "Ctrl+E"; enabled: win.libera; onActivated: esporta.mostra() }
    Shortcut { sequence: "Ctrl+O"; onActivated: apri.open() } Shortcut { sequence: "Ctrl+I"; enabled: win.libera; onActivated: metti.open() } Shortcut { sequence: "Ctrl+N"; enabled: win.libera && !Ond.registra; onActivated: Ond.schermataIniziale = true }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; enabled: win.libera; onActivated: nastro.ingrandisci(1.6) } Shortcut { sequence: "Ctrl+-"; enabled: win.libera; onActivated: nastro.ingrandisci(1 / 1.6) } Shortcut { sequence: "Ctrl+0"; enabled: win.libera; onActivated: nastro.adatta() } Shortcut { sequence: "Ctrl+2"; enabled: win.libera; onActivated: nastro.mostraScelti() }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() } Shortcut { sequence: "F1"; enabled: win.libera; onActivated: tasti.apri() }

    Item {
        id: tutto
        anchors.fill: parent; enabled: !Ond.schermataIniziale; visible: enabled
        // i tasti da soli: chi sta scrivendo in un campo, o su un pulsante, li tiene per sé
        Keys.onPressed: e => {
            const sh = e.modifiers & Qt.ShiftModifier; if (!win.libera || (e.modifiers & ~Qt.ShiftModifier & ~Qt.KeypadModifier)) return;
            const t = Ond.elenco[Ond.attiva], f = ({ [Qt.Key_Space]: () => { Ond.suona(); }, [Qt.Key_R]: () => win.registra(), [Qt.Key_S]: () => Ond.fai("dividi"), [Qt.Key_Delete]: () => Ond.fai(sh ? "eliminaChiudi" : "elimina"), [Qt.Key_Backspace]: () => Ond.fai(sh ? "eliminaChiudi" : "elimina"), [Qt.Key_X]: () => Ond.fai("incrocia"), [Qt.Key_L]: () => Ond.ripete = !Ond.ripete, [Qt.Key_M]: () => Ond.traccia(t.id, "muto", !t.muto), [Qt.Key_O]: () => Ond.traccia(t.id, "solo", !t.solo), [Qt.Key_BracketLeft]: () => { Ond.salta(-1); nastro.mostra(); }, [Qt.Key_BracketRight]: () => { Ond.salta(1); nastro.mostra(); }, [Qt.Key_Home]: () => { Ond.vaiA(0); nastro.mostra(); }, [Qt.Key_End]: () => { Ond.vaiA(Ond.stato.durata); nastro.mostra(); } })[e.key];
            if (f && !(e.isAutoRepeat && e.key === Qt.Key_Space)) { f(); e.accepted = true; }
        }

        // ── sopra ──
        Item {
            id: testa
            width: parent.width; height: 56; z: 3
            Row { x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                Bott { icon: "home"; nome: Ui.t("Inizio"); tasti: "Ctrl N"; enabled: !Ond.registra; onClicked: Ond.schermataIniziale = true }
                Bott { segno: "altro"; nome: Ui.t("Altro"); onClicked: { const q = mapToItem(menu, 0, height + 4); menu.show(q.x, q.y, [[Ui.t("Apri…"), "open", () => apri.open()], [Ui.t("Metti un audio…"), "music", () => metti.open()], null, [Ui.t("Salva con nome…"), "save", () => win.salvaCome()], [Ui.t("Esporta…"), "up", () => esporta.mostra()], null, [Ui.t("Scorciatoie"), "keys", () => tasti.apri()]]); } }
                Rectangle { width: 1; height: 22; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
                Bott { icon: "undo"; nome: Ui.t("Annulla"); tasti: "Ctrl Z"; enabled: Ond.puoAnnullare && !Ond.registra; onClicked: { Ond.annulla(); win.allaTela(); } }
                Bott { segno: "ripeti"; nome: Ui.t("Ripeti"); tasti: "Ctrl Y"; enabled: Ond.puoRipetere && !Ond.registra; onClicked: { Ond.ripeti(); win.allaTela(); } }
                Rectangle { width: 1; height: 22; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
                Bott { segno: "dividi"; nome: Ui.t("Dividi nel cursore"); tasti: "S"; enabled: !Ond.registra && Ond.stato.pezzi > 0; onClicked: { Ond.fai("dividi"); win.allaTela(); } }
                Bott { segno: "accosta"; nome: Ui.t("Elimina e accosta"); tasti: Ui.t("Maiusc") + " " + Ui.t("Canc"); enabled: !Ond.registra && (Ond.stato.n > 0 || Ond.stato.zona.length > 0); onClicked: { Ond.fai("eliminaChiudi"); win.allaTela(); } }
                Bott { segno: "incrocia"; nome: Ui.t("Incrocia con il vicino"); tasti: "X"; enabled: Ond.stato.vicini === true; onClicked: { Ond.fai("incrocia"); win.allaTela(); } }
                Bott { segno: "calamita"; nome: Ui.t("Aggancia ai bordi"); on: Ond.aggancio; onClicked: Ond.aggancio = !Ond.aggancio }
            }
            Column { anchors.centerIn: parent; anchors.horizontalCenterOffset: 40; width: Math.min(340, parent.width - 720); spacing: 1
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: Ond.nome || Ui.t("Senza titolo"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: Ond.modificato ? (Ond.file ? Ui.t("Modifiche da salvare nel file") : Ui.t("Non salvato, ma lo tengo io")) : Ond.file ? Ui.t("Salvato") : ""; visible: text !== ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini } }
            Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Btn { text: Ui.t("Metti un audio"); icon: "plus"; visible: win.width > 1180; onClicked: metti.open() }
                Btn { text: Ui.t("Esporta"); onClicked: esporta.mostra() }
                Btn { text: Ui.t("Salva"); icon: "save"; main: true; onClicked: Ond.salva("") } }
        }

        // ── il nastro ──
        Foglio {
            id: piano
            x: Ui.margine; y: 56; width: parent.width - fianco.width - Ui.margine * 3; height: parent.height - 56 - comandi.height - Ui.margine * 2
            Teste { id: teste; x: 1; y: 6; width: 236; height: parent.height - 12; tela: nastro; menu: menu }
            Nastro {
                id: nastro
                x: 240; y: 6; width: parent.width - 246; height: parent.height - 12; onda: Ond; focus: true; clip: true
                colori: ({ fondo: String(Ui.card), carta: String(Ui.card), corsia: Ui.dark ? "#161D29" : "#EEF3FA", corsiaAttiva: Ui.dark ? "#1B2535" : "#E3ECF8", riga: String(Ui.line), testo: String(Ui.muted), ink: String(Ui.ink), accento: String(Ui.accent), sole: String(Ui.sole), rosso: "#D93A3A", zitta: Ui.dark ? "#4A566B" : "#8E9AAD", attesa: Ui.t("Un momento…"), registro: Ui.t("Sto registrando") + " " })
                Accessible.role: Accessible.Canvas; Accessible.focusable: true; Accessible.name: Ui.t("Nastro") + ", " + Ui.t("%1 tracce", Ond.stato.tracce) + ", " + (Ond.stato.n > 0 ? Ui.t("scelto %1", Ond.stato.nome) : Ui.t("%1 pezzi", Ond.stato.pezzi)) + ", " + win.dura(Ond.punto)
                onMenu: (x, y) => { const q = mapToItem(menu, x, y); win.menuPezzi(q.x, q.y); }
                PinchHandler { target: null; onScaleChanged: d => nastro.ingrandisci(d) }
                Rectangle { id: ago; readonly property real px: (Ond.punto - nastro.sx) / nastro.passo; visible: px >= -1 && px <= nastro.width; x: Math.round(px) - 1; y: 14; width: 2; height: parent.height - 14; color: Ond.registra ? Ui.danger : Ui.ink
                    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: -2; width: 12; height: 12; radius: 6; color: parent.color } }
                Vuoto { visible: Ond.stato.pezzi === 0 && !Ond.registra && Ond.lavoro.testo === ""; anchors.centerIn: parent; anchors.verticalCenterOffset: 14; oggetto: "microfono"; grande: Math.min(150, parent.height * 0.3); titolo: Ui.t("Il nastro è vuoto"); sotto: Ui.t("Registra qualcosa, oppure trascina qui un audio.")
                    Btn { icon: "mic"; main: true; text: Ui.t("Registra"); onClicked: win.registra() } Btn { icon: "plus"; text: Ui.t("Metti un audio"); onClicked: metti.open() } }
                DropArea { anchors.fill: parent; enabled: !Ond.registra; onDropped: d => { if (d.hasUrls) { const l = win.percorsi(d.urls); if (l.some(p => /\.onda$/i.test(p))) Ond.apriTutti(l); else Ond.importa(l, Math.max(0, nastro.sx + d.x * nastro.passo), Math.max(0, Math.min(Ond.stato.tracce - 1, Math.floor((d.y - nastro.altoRighello + nastro.giu) / nastro.altoTraccia)))); } } }
            }
            Rectangle { anchors.fill: parent; radius: parent.radius; color: "transparent"; border.width: nastro.conTasti ? 2 : 1; border.color: nastro.conTasti ? Ui.fuoco : Ui.line }
            // cosa sta facendo in sottofondo
            Rectangle { visible: Ond.lavoro.testo !== ""; anchors.horizontalCenter: nastro.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; width: Math.min(420, nastro.width - 40); height: 52; radius: Ui.rL; color: Ui.galleggia
                Text { x: 18; y: 9; width: parent.width - 116; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: Ui.t(Ond.lavoro.testo, Ond.lavoro.nome) + (Ond.lavoro.altri > 0 ? "  +" + Ond.lavoro.altri : ""); color: "white"; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
                Rectangle { x: 18; y: 34; width: parent.width - 116; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.22); Rectangle { height: 6; radius: 3; width: parent.width * Math.max(0.03, Ond.lavoro.quanto); color: Ui.soleChiaro } }
                Btn { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; implicitHeight: Ui.hPiccolo; bianco: true; text: Ui.t("Annulla"); onClicked: Ond.fermaLavoro() } }
        }
        Foglio { id: fianco; readonly property alias pan: pan; property alias lato: pan.lato; anchors.right: parent.right; anchors.rightMargin: Ui.margine; y: 56; width: 280; height: piano.height; Pannello { id: pan; anchors.fill: parent } }
        Comandi { id: comandi; x: Ui.margine; anchors.bottom: parent.bottom; anchors.bottomMargin: Ui.margine; width: parent.width - Ui.margine * 2; tela: nastro; onRegistra: win.registra() }
    }

    Inizio { id: iniz; anchors.fill: parent; visible: Ond.schermataIniziale; puoTornare: win.aperto; onApriFile: apri.open(); onRegistra: { win.poiRegistra = true; Ond.modello("voce", "", [Ui.t("Voce")]); } }
    DropArea { anchors.fill: parent; enabled: Ond.schermataIniziale; onDropped: d => { if (d.hasUrls) Ond.apriTutti(win.percorsi(d.urls)); } }
    Registra { id: reg; menu: menu }
    Esporta { id: esporta; menu: menu }
    Tasti { id: tasti }
    Menu { id: menu }
    Ask { id: ask }
    Avviso { id: avviso; anchors.bottomMargin: 104 }
}
