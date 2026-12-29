import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import Orbita.Traccia 1.0
import "ui"
import "traccia"

// Traccia: marchi, icone e volantini fatti di forme.  orbita-app traccia [FILE.svg]
// Al centro la tela (traccia/tela.py), a sinistra gli arnesi, a destra aspetto ed elenco delle figure. Il lavoro si salva da solo.
Window {
    id: win
    width: Math.min(1340, Screen.width - 80); height: Math.min(860, Screen.height - 160)
    minimumWidth: 900; minimumHeight: 560
    visible: true
    title: Tra.schermataIniziale ? Ui.t("Traccia") : (Tra.nome || Ui.t("Senza titolo")) + (Tra.modificato ? " •" : "")
    color: Ui.bg

    readonly property var arnesi: [["scegli", "scegli", Ui.t("Scegli e sposta"), "V"], ["nodi", "nodi", Ui.t("Muovi i punti"), "A"], ["penna", "penna", Ui.t("Penna"), "P"], ["matita", "pencil", Ui.t("Matita"), "B"], ["rett", "rett", Ui.t("Rettangolo"), "R"], ["ell", "ell", Ui.t("Ellisse"), "E"], ["poli", "poli", Ui.t("Poligono"), "Y"], ["stella", "stella", Ui.t("Stella"), "S"], ["linea", "linea", Ui.t("Linea"), "L"], ["testo", "text", Ui.t("Testo"), "T"], ["sfuma", "sfuma", Ui.t("Sfumatura"), "G"], ["contagocce", "contagocce", Ui.t("Copia l'aspetto"), "I"], ["tavola", "tavola", Ui.t("Tavole"), "O"], ["mano", "mano", Ui.t("Sposta la vista"), "H"]]
    readonly property var nomi: ({ rett: Ui.t("Rettangolo"), ell: Ui.t("Ellisse"), poli: Ui.t("Poligono"), stella: Ui.t("Stella"), tracciato: Ui.t("Tracciato"), testo: Ui.t("Testo"), img: Ui.t("Immagine"), gruppo: Ui.t("Gruppo"), misto: Ui.t("Figure") })
    property string lato: "aspetto"
    property bool aperto: false
    readonly property alias menuDi: menu
    function nomeDi(k) { return nomi[k] || ""; }
    function allaTela() { tela.forceActiveFocus(); }
    function dici(t, a, fatti) { avv.text = Ui.t(t, a); avv.file = fatti || ""; avvT.restart(); }
    function chiedi(a, b, c, f) { ask.show(a, b, c, null, f, true); }
    function salvaCome() { salva.currentFolder = "file://" + Tra.cartella(); salva.selectedFile = "file://" + Tra.cartella() + "/" + encodeURIComponent((Tra.nome.replace(/\.svg$/i, "") || Ui.t("Disegno")) + ".svg"); salva.open(); }
    function scegliCarattere(da) { const q = da.mapToItem(caratteri, 0, 0); caratteri.apri(q.x, q.y); }
    function menuFigure(x, y) {
        const s = Tra.stato, F = k => () => Tra.fai(k), n = s.n;
        if (!n) { menu.show(x, y, [[Ui.t("Incolla"), "doc", () => Tra.fai("incolla")], [Ui.t("Scegli tutto"), "check", () => Tra.tutto()], [Ui.t("Metti un'immagine o un SVG…"), "img", () => foto.open()], null, [Ui.t("Tutto nella finestra"), "fit", () => tela.adatta()], [Tra.griglia ? Ui.t("Nascondi la griglia") : Ui.t("Mostra la griglia"), "grid", () => Tra.griglia = !Tra.griglia], [Ui.t("Togli le guide"), "close", () => Tra.foglio("guide", null)]]); return; }
        const L = [[Ui.t("Taglia"), "minus", F("taglia")], [Ui.t("Copia"), "copy", F("copia")], [Ui.t("Incolla"), "doc", F("incolla")], [Ui.t("Duplica"), "plus", F("duplica")], null];
        if (n > 1) L.push([Ui.t("Raggruppa"), "box", F("raggruppa")], [Ui.t("Ritaglia con quella sopra"), "crop", F("ritaglia")]);
        if (s.k === "gruppo") L.push([s.clip ? Ui.t("Togli il ritaglio") : Ui.t("Separa il gruppo"), "box", F("separa")]);
        if (["rett", "ell", "poli", "stella", "testo"].includes(s.k)) L.push([Ui.t("Modifica i punti"), "pen", F("punti")]);
        if (s.cont && s.cont.p && s.vernici) L.push([Ui.t("Contorno in forma piena"), "marker", F("contornoPieno")]);
        L.push([Ui.t("Porta davanti a tutto"), "up", F("cima")], [Ui.t("Porta dietro a tutto"), "down", F("fondo")], null, [Ui.t("Blocca"), "lock", () => { Tra.metti("blocca", true); }], [Ui.t("Nascondi"), "eye", () => Tra.metti("vis", false)], [Ui.t("Elimina"), "trash", F("elimina"), true]);
        menu.show(x, y, L);
    }
    Component.onCompleted: if (Sys.arg !== "") Tra.apri(Sys.arg)

    Connections { target: Sys; function onOpened(p) { Tra.apri(p); } }
    Connections {
        target: Tra
        function onAvviso(t, a) { win.dici(t, a); }
        function onChiediNome() { win.salvaCome(); }
        function onAperto() { win.aperto = true; win.allaTela(); }
        function onStoria() { if (Tra.file !== "") Sys.here(Tra.file); }
        function onEsportato(l, d) { win.dici(l.length === 1 ? "Salvato come «%1»" : "Salvati %1 file", l.length === 1 ? l[0].split("/").pop() : l.length, d); }
        function onPersi(l) { persi.l = l; persi.visible = true; persiOk.tasto.forceActiveFocus(); }
        function onScriviTesto(i) { scrive.apri(i); }
    }
    FileDialog { id: apri; title: Ui.t("Apri un SVG"); nameFilters: ["SVG (*.svg *.svgz *.SVG)"]; onAccepted: Tra.apri(Sys.path(String(selectedFile))) }
    FileDialog { id: foto; title: Ui.t("Scegli un'immagine"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)"]; onAccepted: Tra.immagineDa(Sys.path(String(selectedFile))) }
    FileDialog { id: salva; title: Ui.t("Salva con nome"); fileMode: FileDialog.SaveFile; defaultSuffix: "svg"; nameFilters: ["SVG (*.svg)"]; onAccepted: Tra.salva(Sys.path(String(selectedFile))) }

    // ── scorciatoie ──
    readonly property bool libera: !Tra.schermataIniziale && !scrive.visible && !menu.visible && !ask.visible && !esporta.visible && !tasti.visible && !persi.visible
    component Sc: Shortcut { property string k; enabled: win.libera; onActivated: Tra.fai(k) }
    Sc { sequence: "Ctrl+C"; k: "copia" } Sc { sequence: "Ctrl+X"; k: "taglia" } Sc { sequence: "Ctrl+V"; k: "incolla" } Sc { sequence: "Ctrl+D"; k: "duplica" } Sc { sequence: "Ctrl+G"; k: "raggruppa" } Sc { sequence: "Ctrl+Shift+G"; k: "separa" }
    Sc { sequence: "Ctrl+]"; k: "su" } Sc { sequence: "Ctrl+["; k: "giu" } Sc { sequence: "Ctrl+Shift+]"; k: "cima" } Sc { sequence: "Ctrl+Shift+["; k: "fondo" }
    Shortcut { sequence: "Ctrl+Z"; enabled: win.libera; onActivated: Tra.annulla() } Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: win.libera; onActivated: Tra.ripeti() }
    Shortcut { sequence: "Ctrl+A"; enabled: win.libera; onActivated: Tra.tutto() } Shortcut { sequence: "Ctrl+S"; enabled: win.libera; onActivated: Tra.salva("") } Shortcut { sequence: "Ctrl+Shift+S"; enabled: win.libera; onActivated: win.salvaCome() }
    Shortcut { sequence: "Ctrl+E"; enabled: win.libera; onActivated: esporta.apri() } Shortcut { sequence: "Ctrl+O"; onActivated: apri.open() } Shortcut { sequence: "Ctrl+N"; enabled: win.libera; onActivated: Tra.schermataIniziale = true }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; enabled: win.libera; onActivated: tela.zoomAl(tela.zoom * 1.25) } Shortcut { sequence: "Ctrl+-"; enabled: win.libera; onActivated: tela.zoomAl(tela.zoom / 1.25) } Shortcut { sequence: "Ctrl+0"; enabled: win.libera; onActivated: tela.adatta() } Shortcut { sequence: "Ctrl+1"; enabled: win.libera; onActivated: tela.zoomAl(1) } Shortcut { sequence: "Ctrl+2"; enabled: win.libera; onActivated: tela.adattaScelte() }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() } Shortcut { sequence: "F1"; enabled: win.libera; onActivated: tasti.apri() }

    Item {
        id: tutto
        anchors.fill: parent; enabled: !Tra.schermataIniziale
        // le lettere scelgono l'arnese (chi sta scrivendo in un campo le tiene per sé)
        Keys.onPressed: e => { if (e.modifiers & ~Qt.ShiftModifier & ~Qt.KeypadModifier) return; const a = win.arnesi.find(x => x[3].charCodeAt(0) === e.key); if (a) { Tra.arnese = a[0]; win.allaTela(); e.accepted = true; } }

        // ── sopra ──
        Item {
            id: testa
            width: parent.width; height: 56; z: 3
            Row { x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                Arnese { icon: "home"; tip: Ui.t("Inizio"); tasti: "Ctrl N"; onClicked: Tra.schermataIniziale = true }
                Arnese { icon: "altro"; tip: Ui.t("Altro"); onClicked: { const q = mapToItem(menu, 0, height + 4); menu.show(q.x, q.y, [[Ui.t("Apri un SVG"), "open", () => apri.open()], [Ui.t("Metti un'immagine o un SVG…"), "img", () => foto.open()], null, [Ui.t("Salva con nome…"), "save", () => win.salvaCome()], [Ui.t("Esporta…"), "up", () => esporta.apri()], null, [Ui.t("Scorciatoie"), "keys", () => tasti.apri()]]); } }
                Rectangle { width: 1; height: 22; color: Ui.line; anchors.verticalCenter: parent.verticalCenter }
                Arnese { icon: "undo"; tip: Ui.t("Annulla"); tasti: "Ctrl Z"; enabled: Tra.puoAnnullare; onClicked: { Tra.annulla(); win.allaTela(); } }
                Arnese { icon: "undo"; tip: Ui.t("Ripeti"); enabled: Tra.puoRipetere; onClicked: { Tra.ripeti(); win.allaTela(); } transform: Scale { xScale: -1; origin.x: 17 } }
            }
            Column { anchors.centerIn: parent; width: Math.min(360, parent.width - 640); spacing: 1
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: Tra.nome || Ui.t("Senza titolo"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 15; font.weight: Font.Bold }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: Tra.occupato ? Ui.t("Un momento…") : Tra.modificato ? (Tra.file ? Ui.t("Modifiche da salvare nel file") : Ui.t("Bozza, si tiene da sola")) : Tra.file ? Ui.t("Salvato") : ""; visible: text !== ""; color: Ui.muted; font.family: Ui.font; font.pixelSize: 11 } }
            Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                Arnese { icon: "calamita"; tip: Ui.t("Aggancia a bordi e centri"); on: Tra.aggancio; onClicked: Tra.aggancio = !Tra.aggancio; anchors.verticalCenter: parent.verticalCenter }
                Arnese { icon: "grid"; tip: Ui.t("Griglia"); on: Tra.griglia; onClicked: Tra.griglia = !Tra.griglia; anchors.verticalCenter: parent.verticalCenter }
                Rectangle { width: 112; height: 34; radius: 17; color: Ui.card; border.width: 1; border.color: Ui.line; anchors.verticalCenter: parent.verticalCenter
                    Arnese { x: 2; y: 2; width: 30; height: 30; radius: 15; icon: "minus"; grande: 15; tip: Ui.t("Rimpicciolisci"); onClicked: tela.zoomAl(tela.zoom / 1.25) }
                    Text { anchors.centerIn: parent; text: Math.round(tela.zoom * 100) + "%"; color: Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold; MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: tela.adatta() } }
                    Arnese { anchors.right: parent.right; anchors.rightMargin: 2; y: 2; width: 30; height: 30; radius: 15; icon: "plus"; grande: 15; tip: Ui.t("Ingrandisci"); onClicked: tela.zoomAl(tela.zoom * 1.25) } }
                Btn { text: Ui.t("Esporta"); onClicked: esporta.apri(); anchors.verticalCenter: parent.verticalCenter }
                Btn { text: Ui.t("Salva"); icon: "save"; main: true; onClicked: Tra.salva(""); anchors.verticalCenter: parent.verticalCenter } }
        }

        // ── arnesi ──
        Rectangle {
            id: banco
            readonly property real passo: Math.min(40, (tutto.height - 56 - 30) / win.arnesi.length)
            x: 10; y: 56 + Math.max(0, (parent.height - 66 - height) / 2); z: 4; width: 48; height: ac.implicitHeight + 12; radius: 18; color: Ui.card; border.width: 1; border.color: Ui.line
            Accessible.role: Accessible.ToolBar; Accessible.name: Ui.t("Arnesi")
            Column { id: ac; x: 6; y: 6
                Repeater { model: win.arnesi
                    Item { id: ar; required property var modelData; width: 36; height: banco.passo; Arnese { anchors.centerIn: parent; width: 36; height: Math.min(36, banco.passo - 1); lato: true; icon: ar.modelData[1]; tip: ar.modelData[2]; tasti: ar.modelData[3]; on: Tra.arnese === ar.modelData[0]; onClicked: { Tra.arnese = ar.modelData[0]; win.allaTela(); } } } } }
        }

        // ── tela ──
        Item {
            id: posto
            x: 68; y: 56; width: parent.width - 68 - fianco.width - 10; height: parent.height - 66
            Tela {
                id: tela
                anchors.fill: parent; tra: Tra; fondo: Ui.dark ? "#10151E" : "#DDE5F0"; scrive: scrive.id_; focus: true
                Accessible.role: Accessible.Canvas; Accessible.focusable: true; Accessible.name: Ui.t("Tela") + ", " + (Tra.stato.n > 0 ? (Tra.stato.n === 1 ? (Tra.stato.nome || win.nomeDi(Tra.stato.k)) : Ui.t("%1 figure", Tra.stato.n)) : Ui.t("%1 figure", Tra.stato.ogg))
                onMenu: (x, y) => { const q = mapToItem(menu, x, y); win.menuFigure(q.x, q.y); }
                PinchHandler { target: null; onScaleChanged: d => tela.zooma(d, centroid.position.x, centroid.position.y) }
                Sopra { anchors.fill: parent; tela: tela; colori: ({ accento: String(Ui.accent), carta: String(Ui.card), testo: String(Ui.muted), riga: String(Ui.line), scuro: Ui.dark, tavola: Ui.t("Tavola") }) }
                // il testo si scrive dove sta
                TextEdit {
                    id: scrive
                    property string id_: ""
                    property var s: ({})
                    property var m: [1, 0, 0, 1, 0, 0]
                    function apri(i) { if (id_ !== "") fine(); s = Tra.stato; id_ = i; m = tela.postoTesto(i); text = Tra.testoDi(i); visible = true; forceActiveFocus(); selectAll(); }
                    function fine() { if (id_ === "") return; const i = id_, t = text; id_ = ""; visible = false; Tra.mettiTesto(i, t); }
                    visible: false; textFormat: TextEdit.PlainText; wrapMode: TextEdit.NoWrap; selectByMouse: true; selectionColor: Ui.accent; selectedTextColor: "white"
                    readonly property real px: Math.max(1, Math.round(s.f_corpo || 48)); readonly property real k: (s.f_corpo || 48) / px
                    color: s.riemp ? (s.riemp.t === "pieno" ? s.riemp.c : s.riemp.s[0][1]) : Ui.accent
                    font.family: s.f_font || "Manrope"; font.pixelSize: px; font.weight: s.f_peso || 700; font.italic: s.f_corsivo === true; font.letterSpacing: (s.f_spazio || 0) / k; font.hintingPreference: Font.PreferNoHinting
                    horizontalAlignment: s.f_allinea === 1 ? TextEdit.AlignHCenter : s.f_allinea === 2 ? TextEdit.AlignRight : TextEdit.AlignLeft
                    width: Math.max(implicitWidth, 4)
                    transform: [Translate { x: -scrive.width * (scrive.s.f_allinea || 0) / 2; y: -scrive.baselineOffset }, Scale { xScale: scrive.k; yScale: scrive.k }, Matrix4x4 { matrix: Qt.matrix4x4(scrive.m[0], scrive.m[2], 0, scrive.m[4], scrive.m[1], scrive.m[3], 0, scrive.m[5], 0, 0, 1, 0, 0, 0, 0, 1) }]
                    Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Testo")
                    Keys.onPressed: e => { if (e.key === Qt.Key_Escape || ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && (e.modifiers & Qt.ControlModifier))) { e.accepted = true; fine(); win.allaTela(); } }
                    onActiveFocusChanged: if (!activeFocus) fine()
                    Rectangle { anchors.fill: parent; anchors.margins: -4 / (scrive.k * tela.zoom); z: -1; color: "transparent"; border.width: 1.5 / (scrive.k * tela.zoom); border.color: Ui.accent; radius: 4 / (scrive.k * tela.zoom) }
                    Connections { target: tela; function onVistaCambiata() { if (scrive.id_ !== "") scrive.m = tela.postoTesto(scrive.id_); } }
                }
            }
            Rectangle { anchors.fill: parent; color: "transparent"; border.width: tela.conTasti ? 2 : 1; border.color: tela.conTasti ? Ui.fuoco : Ui.line }
            // cosa fare con l'arnese preso
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; visible: at.text !== ""; width: at.implicitWidth + 28; height: 32; radius: 16; color: Ui.card; border.width: 1; border.color: Ui.line
                Text { id: at; anchors.centerIn: parent; color: Ui.muted; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold
                    text: Tra.stato.dentro > 0 && Tra.arnese === "scegli" ? Ui.t("Sei dentro un gruppo. Esc per uscire.") : ({ penna: Ui.t("Clic: un punto. Trascina: una curva. Invio per finire."), nodi: "", sfuma: Ui.t("Trascina sulla figura per dare il verso alla sfumatura."), contagocce: Ui.t("Tocca una figura per prenderne colore e contorno."), tavola: Ui.t("Trascina una tavola per spostarla con quello che c'è sopra."), testo: Ui.t("Tocca dove vuoi scrivere.") })[Tra.arnese] || "" } }
        }

        // ── aspetto ed elenco ──
        Rectangle {
            id: fianco
            anchors.right: parent.right; y: 56; width: 288; height: parent.height - 56; color: Ui.card
            Rectangle { width: 1; height: parent.height; color: Ui.line } Rectangle { width: parent.width; height: 1; color: Ui.line }
            Spicchi { x: 14; y: 12; width: parent.width - 28; height: 36; value: win.lato; onScelto: v => win.lato = v; voci: [["aspetto", Ui.t("Aspetto")], ["livelli", Ui.t("Figure")]] }
            Pannello { visible: win.lato === "aspetto"; x: 1; y: 54; width: parent.width - 1; height: parent.height - 54; menu: menu; tavolozza: tavolozza }
            Livelli { visible: win.lato === "livelli"; x: 1; y: 54; width: parent.width - 1; height: parent.height - 54 }
        }
    }

    // ── elenco dei caratteri ──
    Item {
        id: caratteri
        anchors.fill: parent; visible: false; z: 72
        property var tutti: []
        function apri(x, y) { if (!tutti.length) tutti = Tra.caratteri(); cer.text = ""; visible = true; fc.x = Math.max(8, x - fc.width - 10); fc.y = Math.max(8, Math.min(y - 40, height - fc.height - 8)); cer.input.forceActiveFocus(); }
        function via() { visible = false; win.allaTela(); }
        MouseArea { anchors.fill: parent; onPressed: caratteri.via(); onWheel: {} }
        Rectangle { id: fc; width: 280; height: Math.min(440, win.height - 40); radius: 20; color: Ui.card; border.width: 1; border.color: Ui.line
            MouseArea { anchors.fill: parent }
            Field { id: cer; x: 12; y: 12; width: parent.width - 24; icon: "search"; hint: Ui.t("Cerca un carattere"); onEscaped: caratteri.via(); onAccepted: if (lc.model.length) { Tra.metti("font", lc.model[Math.max(0, lc.currentIndex)]); caratteri.via(); } input.Keys.onDownPressed: lc.incrementCurrentIndex(); input.Keys.onUpPressed: lc.decrementCurrentIndex() }
            ListView { id: lc; x: 6; y: 56; width: parent.width - 12; height: parent.height - 64; clip: true; boundsBehavior: Flickable.StopAtBounds; model: caratteri.tutti.filter(f => f.toLowerCase().includes(cer.text.toLowerCase())); onModelChanged: currentIndex = cer.text === "" ? -1 : 0
                delegate: Rectangle { id: cq; required property string modelData; required property int index; width: lc.width; height: 40; radius: 11; color: cqm.containsMouse || lc.currentIndex === index ? Ui.hover : "transparent"; Accessible.role: Accessible.ListItem; Accessible.name: modelData
                    Text { x: 12; width: parent.width - 40; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: cq.modelData; color: Ui.ink; font.family: cq.modelData; font.pixelSize: 16 } Ic { visible: Tra.stato.f_font === cq.modelData; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 15; color: Ui.accent }
                    MouseArea { id: cqm; anchors.fill: parent; hoverEnabled: true; onClicked: { Tra.metti("font", cq.modelData); caratteri.via(); } } } } }
    }
    Vernice { id: tavolozza }
    Menu { id: menu }
    Esporta { id: esporta }
    Tasti { id: tasti }

    // ── quello che il file aveva e Traccia non sa tenere ──
    Rectangle {
        id: persi
        property var l: []
        anchors.fill: parent; visible: false; z: 95; color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
        Accessible.role: Accessible.AlertMessage; Accessible.name: Ui.t("Non tutto è arrivato")
        MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
        Rectangle { anchors.centerIn: parent; width: Math.min(440, parent.width - 40); height: pc.implicitHeight + 44; radius: 24; color: Ui.card; border.width: 1; border.color: Ui.line
            Column { id: pc; x: 22; y: 22; width: parent.width - 44; spacing: 13
                Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Non tutto è arrivato"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 20; font.weight: Font.Bold }
                Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Questo file contiene cose che Traccia non sa disegnare. Il resto c'è, e il file originale non viene toccato."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
                Column { width: parent.width; spacing: 5; Repeater { model: persi.l; Row { id: pr; required property var modelData; width: parent.width; spacing: 9; Rectangle { width: 26; height: 22; radius: 8; color: Ui.alpha(Ui.accent, 0.14); Text { anchors.centerIn: parent; text: pr.modelData[2]; color: Ui.accent; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold } } Text { width: parent.width - 36; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: Ui.t(pr.modelData[0], pr.modelData[1]); color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium } } } }
                Btn { id: persiOk; anchors.right: parent.right; main: true; text: Ui.t("Va bene"); Keys.onEscapePressed: clicked(); onClicked: { persi.visible = false; win.allaTela(); } } } }
    }
    Inizio { id: iniz; anchors.fill: parent; visible: Tra.schermataIniziale; puoTornare: win.aperto; onApriFile: apri.open() }
    Ask { id: ask }
    // ── avvisi ──
    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 64; z: 98; width: ar_.width + 34; height: 38; radius: 19; color: "#1C2430"; opacity: avvT.running ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
        Row { id: ar_; anchors.centerIn: parent; spacing: 12
            Text { id: avv; property string file: ""; textFormat: Text.PlainText; color: "white"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold; Accessible.role: Accessible.StaticText; Accessible.name: text }
            Text { visible: avv.file !== ""; text: Ui.t("Mostra"); color: "#8DBEFF"; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: Sys.openWith("orbita-file", avv.file) } } }
        Timer { id: avvT; interval: 4200 } }
    DropArea { anchors.fill: parent; enabled: Tra.schermataIniziale; onDropped: d => { if (d.hasUrls) Tra.apri(Sys.path(String(d.urls[0]))); } }
}
