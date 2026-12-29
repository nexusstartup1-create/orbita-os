import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import "ui"
import "ufficio"

// Scrivi, Fogli e Presenta: la stessa finestra, che cambia strumenti.  orbita-app scrivi|fogli|presenta [FILE]
// Il documento sta al centro, a destra un pannello che segue quello che scegli; si salva da solo.
Window {
    id: win
    width: Math.min(1320, Screen.width - 80); height: Math.min(860, Screen.height - 160)      // la barra in alto e il dock restano liberi
    minimumWidth: 820; minimumHeight: 540
    visible: true
    title: Uff.pronto ? Uff.titolo || Ui.t("Senza titolo") : nomi[Uff.nome]
    color: Ui.fam.v2

    readonly property var nomi: ({ scrivi: Ui.t("Scrivi"), fogli: Ui.t("Fogli"), presenta: Ui.t("Presenta") })
    readonly property string n: Uff.nome
    readonly property var st: Uff.stato
    property bool inizio: true
    readonly property alias tuttoPannello: pannello
    readonly property bool stretta: width < 1130
    onStrettaChanged: { lato = !stretta; indice = !stretta; }      // poco posto: i pannelli si ripiegano, e tornano con il posto
    property bool lato: true                                    // pannello a destra
    property var parole: [0, 0]
    property bool indice: true                                  // struttura o diapositive a sinistra
    property bool cerca: false
    property var titoli: []
    property var scritture: []
    function acceso(k) { return st[k] === "true"; }
    function num(c) { return parseInt(c.slice(1), 16); }
    function str(v) { return ["string", v]; }
    function dici(t) { toast.mostra(t); }
    function fotoDentro() { foto.dentro = true; foto.open(); }
    function proietta(k) { proiezione.parti(k); }
    function torna() { tela.tasti.forceActiveFocus(); }
    function uno(c, a) { if (a) Uff.uno(c, a); else Uff.uno(c); torna(); }
    function apri(p, nuovo) { inizio = false; Uff.apri(p, !!nuovo); }
    function colore(c) { const v = ["long", c === "" ? -1 : num(c)]; if (n === "scrivi") uno("FontColor", { "FontColor.Color": v }); else uno("Color", { "Color.Color": v }); }
    function link() { ask.show(Ui.t("Collega a una pagina"), Ui.t("Scrivi l'indirizzo."), Ui.t("Collega"), "https://", t => uno("SetHyperlink", { "Hyperlink.Text": str(""), "Hyperlink.URL": str(t) })); }
    // a voce: se non c'è ancora un documento ne comincia uno, e quello che è stato chiesto aspetta che sia pronto
    property var attesa: []
    Connections { target: Uff; function onAperto(e) { const l = win.attesa; win.attesa = []; if (e === "") l.forEach(x => win.voce(x[0], x[1])); } }
    readonly property var semplici: ({ grassetto: "Bold", corsivo: "Italic", sottolineato: "Underline", tutto: "SelectAll", centro: "CenterPara", sinistra: "LeftPara", destra: "RightPara", giustifica: "JustifyPara", puntini: "DefaultBullet", numeri: "DefaultNumbering",
        pagina: "InsertPagebreak", data: "InsertDateField", giu: "GoDown", lato: "GoRight", euro: "NumberFormatCurrency", nuova: "InsertPage", duplica: "DuplicatePage" })
    function voce(cosa, d) {
        if (cosa === "ferma") { if (!proiezione.visible) return null; proiezione.visible = false; return ""; }
        if (proiezione.visible && (cosa === "dopo" || cosa === "prima")) { proiezione.vai(cosa === "dopo" ? 1 : -1); return ""; }
        if (!Uff.pronto) { if (inizio) apri("", true); attesa = attesa.concat([[cosa, d]]); return ""; }
        if (semplici[cosa]) uno(semplici[cosa]);
        else if (cosa === "scrivi") { if (n === "fogli") { uno("EnterString", { StringName: str(d), DontCommit: ["boolean", false] }); } else { torna(); Uff.detta(d); } }
        else if (cosa === "somma") { Uff.somma(); torna(); }
        else if (cosa === "cella") uno("GoToCell", { ToPoint: str(d) });
        else if (cosa === "metti") { const x = d.split("\t"); uno("GoToCell", { ToPoint: str(x[0]) }); uno("EnterString", { StringName: str(x[1]), DontCommit: ["boolean", false] }); }
        else if (cosa === "tabella") { const x = d.split(" "); Uff.tabella(Number(x[0]), Number(x[1])); torna(); }
        else if (cosa === "stile") { Uff.stile(d); torna(); }
        else if (cosa === "pdf") Uff.esporta("pdf");
        else if (cosa === "stampa") Uff.stampa();
        else if (cosa === "foglio") { let k = Uff.parti.length + 1; while (Uff.parti.some(p => p.nome === Ui.t("Foglio %1", k))) k++; uno("Insert", { Name: str(Ui.t("Foglio %1", k)), Index: ["long", Uff.parti.length + 1] }); }
        else if (cosa === "dopo" || cosa === "prima") { const p = Uff.parte + (cosa === "dopo" ? 1 : -1); if (p < 0 || p >= Uff.parti.length) return null; Uff.vaiParte(p); }
        else if (cosa === "proietta") proiezione.parti(0);
        else return null;
        return "";
    }
    function commenta() { ask.show(Ui.t("Nuovo commento"), "", Ui.t("Aggiungi"), "", t => uno("InsertAnnotation", { Text: str(t) })); }
    Component.onCompleted: { scritture = Qt.fontFamilies().filter(f => !/^(Noto (Sans|Serif) (?!CJK|Display|Mono)|\.|Droid Sans F|D050|C059|P052|Z003|Standard Symbols|Nimbus|URW)/.test(f)); if (Sys.arg !== "") apri(Sys.arg); else Uff.scalda(); }
    onClosing: Uff.salva()
    Connections {
        target: Uff
        function onAperto(e) {
            if (e === "") return; win.inizio = true;
            ask.show(Ui.t("Non riesco ad aprire questo file"), e === "motore" ? Ui.t("Manca il motore dei documenti.") : Ui.t("Il file è rovinato oppure protetto."), Ui.t("Va bene"), null, () => {});
        }
        function onDici(t) { win.dici(Ui.t(t)); }
        function onChiedePassword(modifica) { ask.show(Ui.t("Questo file è protetto"), Ui.t("Scrivi la password per aprirlo."), Ui.t("Apri"), "", t => Uff.password(t)); ask.annulla = () => Uff.password(""); }
        function onStrutturaPronta(v) { win.titoli = v; }
        function onContati(p, c) { win.parole = [p, c]; }
        function onEsportato(p) { if (p === "") win.dici(Ui.t("Non riesco a salvare la copia.")); else { win.dici(Ui.t("Salvato come «%1»", p.split("/").pop())); if (p.endsWith(".pdf")) Sys.open(p); } }
        function onDaStampare(p) { if (p === "") win.dici(Ui.t("Non riesco a preparare la stampa.")); else Sys.openWith("orbita-stampa", p); }
        function onTrovato(si, quanti) { barraCerca.esito = si ? (quanti > 1 ? Ui.t("%1 trovati", quanti) : "") : Ui.t("Niente"); }
        function onMenuTesto(v) { win.menuDocumento(v); }
    }

    // ── tasto destro: le parole giuste vengono dal motore, il resto è nostro ──
    property point qui
    function menuDocumento(v) {
        const c = {}, voci = []; for (const x of v) c[x[0].split("?")[0]] = x;
        const sug = v.filter(x => x[0].startsWith(".uno:SpellCheckApplySuggestion")).slice(0, 5);
        for (const x of sug) voci.push([x[1], "check", () => uno(x[0])]);
        const ign = v.find(x => x[0].startsWith(".uno:SpellCheckIgnoreAll")); if (ign) voci.push([Ui.t("Ignora questa parola"), "close", () => uno(ign[0])]);
        if (voci.length) voci.push(null);
        voci.push([Ui.t("Taglia"), "", () => Uff.copia(true)], [Ui.t("Copia"), "copy", () => Uff.copia(false)], [Ui.t("Incolla"), "", () => Uff.incolla(false)], [Ui.t("Incolla solo il testo"), "", () => Uff.incolla(true)]);
        const agg = (k, t, ic, f, rosso) => { if (c[".uno:" + k]) voci.push([t, ic, f || (() => uno(k)), rosso]); };
        voci.push(null);
        agg("OpenHyperlinkOnCursor", Ui.t("Apri il collegamento"), "open"); agg("RemoveHyperlink", Ui.t("Togli il collegamento"), "close");
        agg("AcceptTrackedChange", Ui.t("Accetta la modifica"), "check"); agg("RejectTrackedChange", Ui.t("Rifiuta la modifica"), "close");
        agg("InsertRowsBefore", Ui.t("Riga sopra"), "plus"); agg("InsertRowsAfter", Ui.t("Riga sotto"), "plus"); agg("InsertColumnsBefore", Ui.t("Colonna a sinistra"), "plus"); agg("InsertColumnsAfter", Ui.t("Colonna a destra"), "plus");
        agg("DeleteRows", Ui.t("Elimina la riga"), "trash", null, true); agg("DeleteColumns", Ui.t("Elimina la colonna"), "trash", null, true); agg("DeleteTable", Ui.t("Elimina la tabella"), "trash", null, true);
        agg("BringToFront", Ui.t("Porta davanti"), "up"); agg("SendToBack", Ui.t("Porta dietro"), "");
        if (n === "fogli" && !voci.some(x => x && x[0] === Ui.t("Elimina la riga"))) voci.push([Ui.t("Svuota"), "", () => uno("ClearContents")]);
        if (Uff.oggetto.w > 0) voci.push([Ui.t("Elimina"), "trash", () => uno("Delete"), true]); else if (n !== "fogli") voci.push([Ui.t("Commenta"), "", () => commenta()], [Ui.t("Collega a una pagina"), "", () => link()]);
        while (voci.length && voci[voci.length - 1] === null) voci.pop();
        menu.show(qui.x, qui.y, voci);
    }

    // ── scorciatoie dell'app (quelle del testo le ascolta la tela) ──
    Shortcut { sequence: "Ctrl+S"; onActivated: { if (Uff.salvataggio === "fatto" || !Uff.pronto) win.dici(Ui.t("È già tutto salvato")); else Uff.salva(); } }
    Shortcut { sequence: "Ctrl+F"; onActivated: { win.cerca = true; barraCerca.fuoco(); } }
    Shortcut { sequence: "Ctrl+K"; enabled: Uff.pronto; onActivated: comandi.apri() }
    Shortcut { sequence: "Ctrl+P"; enabled: Uff.pronto; onActivated: Uff.stampa() }
    Shortcut { sequence: "Ctrl+O"; onActivated: scegli.open() }
    Shortcut { sequence: "Ctrl+N"; onActivated: Sys.openWith("orbita-app", win.n) }
    Shortcut { sequence: "F5"; enabled: win.n === "presenta" && Uff.pronto; onActivated: proiezione.parti(Uff.parte) }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; onActivated: tela.zoomMano(tela.zoom * 1.15, tela.width / 2, tela.height / 2) }
    Shortcut { sequence: "Ctrl+-"; onActivated: tela.zoomMano(tela.zoom / 1.15, tela.width / 2, tela.height / 2) }
    Shortcut { sequence: "Ctrl+0"; onActivated: { tela.adatta = true; tela.sistema(); } }
    Shortcut { sequences: ["Ctrl+Q", "Ctrl+W"]; onActivated: win.close() }
    Repeater { model: 4; Item { id: sc; required property int index; Shortcut { sequence: "Ctrl+Alt+" + sc.index; enabled: win.n === "scrivi"; onActivated: Uff.stile(sc.index === 0 ? "Text body" : "Heading " + sc.index) } } }

    FileDialog { id: scegli; title: Ui.t("Apri un file"); nameFilters: [win.nomi[win.n] + " (" + ({ scrivi: "*.docx *.doc *.odt *.rtf *.txt", fogli: "*.xlsx *.xls *.ods *.csv", presenta: "*.pptx *.ppt *.odp" })[win.n] + ")"]; onAccepted: { const p = Sys.path(String(selectedFile)); if (Uff.pronto) Sys.openWith("orbita-" + win.n, p); else win.apri(p); } }
    FileDialog { id: foto; title: Ui.t("Scegli un'immagine"); nameFilters: [Ui.t("Immagini") + " (*.png *.jpg *.jpeg *.webp *.svg *.gif *.bmp)"]; onAccepted: { const f = Sys.path(String(selectedFile)); if (dentro) Uff.fotoDentro(f); else Uff.immagine(f); dentro = false; win.torna(); } property bool dentro: false; onRejected: dentro = false }

    // ── la pagina iniziale ──
    Loader { anchors.fill: parent; active: win.inizio; sourceComponent: Inizio { app: win; onSfoglia: scegli.open() } }

    // ── il documento ──
    Item {
        id: ed
        anchors.fill: parent; visible: !win.inizio

        // il tavolo
        Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: Ui.fam.v1 } GradientStop { position: 0.7; color: Ui.fam.v2 } } }

        Testata {
            id: su
            width: parent.width; height: 60; z: 5; giro: 0.36; raggio: 150
            Rectangle { x: 14; anchors.verticalCenter: parent.verticalCenter; width: 40; height: 40; radius: Ui.rM; color: "white"
                Image { anchors.centerIn: parent; width: 32; height: 32; sourceSize: Qt.size(128, 128); smooth: true; mipmap: true; source: "image://tema/orbita-" + win.n } }
            Column {
                x: 66; anchors.verticalCenter: parent.verticalCenter; spacing: 1; width: Math.max(120, trova.x - x - 18); clip: true
                TextInput {
                    id: nome
                    width: Math.min(parent.width, Math.max(150, contentWidth + 6)); height: 24; clip: true; text: Uff.titolo; color: "white"; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold; selectByMouse: true; selectionColor: Qt.rgba(1, 1, 1, 0.35); selectedTextColor: "white"; maximumLength: 120
                    onEditingFinished: { if (text !== Uff.titolo) { if (!Uff.rinomina(text)) text = Qt.binding(() => Uff.titolo); } }
                    onAccepted: win.torna(); Keys.onEscapePressed: { text = Qt.binding(() => Uff.titolo); win.torna(); }
                    Text { visible: nome.text === ""; text: Ui.t("Senza titolo"); color: Qt.rgba(1, 1, 1, 0.85); font: nome.font }
                }
                Row { spacing: 6; height: 16
                    Segno { visible: Uff.salvataggio === "fatto"; anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 13; color: "white" }
                    Rectangle { visible: Uff.salvataggio !== "fatto"; width: 7; height: 7; radius: height / 2; anchors.verticalCenter: parent.verticalCenter; color: Uff.salvataggio === "errore" ? "#FFD0D0" : Uff.salvataggio === "scrivo" ? "#FFD08A" : Qt.rgba(1, 1, 1, 0.5) }
                    Text { anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, 0.86); font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold
                        text: Uff.salvataggio === "errore" ? Ui.t("Non riesco a salvare") : Uff.salvataggio === "scrivo" ? Ui.t("Salvo…") : Uff.salvataggio === "fatto" ? Ui.t("Salvato") : Ui.t("Si salva da solo quando inizi") } }
            }
            // cosa vuoi fare?
            Rectangle {
                id: trova
                x: Math.max(250, Math.min((parent.width - width) / 2, destra.x - width - 14)); anchors.verticalCenter: parent.verticalCenter; width: win.stretta ? 36 : 290; height: Ui.hNormale; radius: win.stretta ? Ui.rS : height / 2; enabled: Uff.pronto
                color: Qt.rgba(1, 1, 1, tm.containsMouse ? 0.26 : 0.15); Behavior on color { ColorAnimation { duration: Ui.rapido } }
                Ic { x: 11; anchors.verticalCenter: parent.verticalCenter; name: "wand"; size: 16; color: "white"; visible: false }
                Segno { x: win.stretta ? 9 : 12; anchors.verticalCenter: parent.verticalCenter; name: "search"; size: 17; color: "white" }
                Text { visible: !win.stretta; x: 38; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Cosa vuoi fare?"); color: Qt.rgba(1, 1, 1, 0.92); font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
                Text { visible: !win.stretta; anchors.right: parent.right; anchors.rightMargin: 13; anchors.verticalCenter: parent.verticalCenter; text: "Ctrl K"; color: Qt.rgba(1, 1, 1, 0.7); font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Bold }
                MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: comandi.apri() }
            }
            Row {
                id: destra
                anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 4; enabled: Uff.pronto
                Bianco { icon: "undo"; tip: Ui.t("Annulla"); onClicked: win.uno("Undo") }
                Bianco { icon: "undo"; specchio: true; onClicked: win.uno("Redo") }
                Bianco { icon: "pagina"; tip: Ui.t("Cerca nel testo"); on: win.cerca; onClicked: { win.cerca = !win.cerca; if (win.cerca) barraCerca.fuoco(); else win.torna(); } }
                Item { width: 4; height: 1 }
                Bianco { id: bEsp; text: win.stretta ? "" : Ui.t("Esporta"); icon: "open"; onClicked: { const p = bEsp.mapToItem(menu, 0, bEsp.height + 6); const e = { scrivi: [["Word (.docx)", "docx"], ["OpenDocument (.odt)", "odt"], [Ui.t("Solo testo") + " (.txt)", "txt"]], fogli: [["Excel (.xlsx)", "xlsx"], ["OpenDocument (.ods)", "ods"], ["CSV", "csv"]], presenta: [["PowerPoint (.pptx)", "pptx"], ["OpenDocument (.odp)", "odp"]] }[win.n];
                    const v = [[Ui.t("Stampa…"), "print", () => Uff.stampa()], ["PDF", "download", () => Uff.esporta("pdf")], null].concat(e.map(x => [x[0], "doc", () => Uff.esporta(x[1])])); if (Uff.ceraPrima()) v.push(null, [Ui.t("Apri com'era all'inizio"), "undo", () => { const q = Uff.apriPrima(); if (q) Sys.openWith("orbita-" + win.n, q); }]); menu.show(p.x + bEsp.width - 230, p.y, v); } }
                Bianco { visible: win.n === "presenta"; pieno: true; text: Ui.t("Proietta"); icon: "play"; onClicked: proiezione.parti(0) }
                Bianco { icon: "pannello"; on: win.lato; onClicked: win.lato = !win.lato }
            }
        }

        // ── gli strumenti: in Fogli accanto alla formula, altrimenti galleggiano sulla pagina ──
        Scheda {
            id: isola
            readonly property bool fogli: win.n === "fogli"
            z: 4; radius: Ui.rXl; height: 58; y: su.height + 12
            width: fogli ? parent.width - 24 - (pannello.visible ? pannello.width + 12 : 0) : attrezzi.width + 10
            x: fogli ? 12 : tela.x + (tela.width - width) / 2
            Row {
                id: attrezzi
                readonly property bool stretti: win.stretta || isola.fogli && isola.width < 900
                x: 5; anchors.verticalCenter: parent.verticalCenter; spacing: 1; enabled: Uff.pronto
                Tasto { corto: attrezzi.stretti; visible: win.n === "presenta"; forte: true; icon: "plus"; text: Ui.t("Diapositiva"); onClicked: win.uno("InsertPage") }
                Tasto { corto: attrezzi.stretti; visible: win.n === "presenta"; icon: "text"; text: Ui.t("Testo"); onClicked: { Uff.macro("CasellaTesto", [Ui.t("Scrivi qui"), 24, 1251878]); win.torna(); } }
                Tasto { corto: attrezzi.stretti; visible: win.n === "fogli"; forte: true; icon: "somma"; text: Ui.t("Somma"); onClicked: win.uno("AutoSum") }
                Tasto { corto: attrezzi.stretti; id: tGraf; visible: win.n === "fogli"; icon: "grafico"; text: Ui.t("Grafico"); onClicked: { win.lato = true; pannello.scheda = 1; } }
                Tasto { corto: attrezzi.stretti; visible: win.n === "fogli"; icon: "filtro"; text: Ui.t("Filtro"); onClicked: win.uno("DataFilterAutoFilter") }
                Tasto { corto: attrezzi.stretti; id: tTab; visible: win.n !== "fogli"; icon: "tabella"; text: Ui.t("Tabella"); onClicked: griglia.apri(tTab) }
                Tasto { corto: attrezzi.stretti; icon: "img"; text: Ui.t("Immagine"); onClicked: foto.open() }
                Tasto { corto: attrezzi.stretti; id: tFor; visible: win.n !== "scrivi"; icon: "forme"; text: Ui.t("Forma"); onClicked: { const p = tFor.mapToItem(menu, 0, tFor.height + 6); const f = (t, k) => [t, "", () => { Uff.macro("Forma", [k, 2063600]); win.torna(); }];
                    menu.show(p.x, p.y, [f(Ui.t("Rettangolo tondo"), "round-rectangle"), f(Ui.t("Rettangolo"), "rectangle"), f(Ui.t("Cerchio"), "ellipse"), f(Ui.t("Triangolo"), "isosceles-triangle"), f(Ui.t("Freccia"), "right-arrow"), f(Ui.t("Stella"), "star5"), f(Ui.t("Fumetto"), "round-rectangular-callout")]); } }
                Tasto { corto: attrezzi.stretti; visible: win.n === "scrivi"; icon: "link"; text: Ui.t("Link"); onClicked: win.link() }
                Tasto { corto: attrezzi.stretti; icon: "commento"; text: Ui.t("Commento"); onClicked: win.commenta() }
                Tasto { corto: attrezzi.stretti; visible: win.n === "scrivi"; icon: "salto"; text: Ui.t("Pagina nuova"); onClicked: win.uno("InsertPagebreak") }
            }
            Item {
                visible: isola.fogli; x: attrezzi.x + attrezzi.width + 8; width: parent.width - x - 10; height: parent.height
                Rectangle { y: 12; width: 1; height: parent.height - 24; color: Ui.line }
                Rectangle { x: 12; y: 10; width: 74; height: 38; radius: Ui.rS; color: Ui.alpha(Ui.accent, 0.14)
                    TextInput { anchors.fill: parent; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: Uff.indirizzo; color: Ui.accent; font.family: Ui.mono; font.pixelSize: Ui.tVoce; font.weight: Font.Bold; selectByMouse: true; onAccepted: { const v = text; text = Qt.binding(() => Uff.indirizzo); win.uno("GoToCell", { ToPoint: win.str(v) }); } } }
                Text { x: 98; anchors.verticalCenter: parent.verticalCenter; text: "ƒ"; color: Ui.accent; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
                Rectangle {
                    x: 116; y: 10; width: parent.width - x; height: 38; radius: Ui.rS; color: fin.activeFocus ? Ui.card : Ui.side; border.width: fin.activeFocus ? 2 : 0; border.color: Ui.accent
                    TextInput {
                        id: fin
                        anchors.fill: parent; anchors.leftMargin: 13; anchors.rightMargin: 13; verticalAlignment: Text.AlignVCenter; clip: true; selectByMouse: true; selectionColor: Ui.accent; color: Ui.ink; font.family: Ui.mono; font.pixelSize: Ui.tVoce
                        function metti() { win.uno("EnterString", { StringName: win.str(text), DontCommit: ["boolean", false] }); }
                        onAccepted: { metti(); Uff.uno("GoDown"); } Keys.onEscapePressed: { text = Uff.formula; win.torna(); } Keys.onTabPressed: { metti(); Uff.uno("GoRight"); }
                        Connections { target: Uff; function onFoglioCambiato() { if (!fin.activeFocus) fin.text = Uff.formula; } }
                        Text { visible: fin.text === "" && !fin.activeFocus; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Un valore, oppure = e una formula"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tVoce }
                    }
                }
            }
        }

        Fianco { id: fianco; app: win; z: 3; visible: win.indice && win.n !== "fogli"; x: 12; y: su.height + 12; width: visible ? (win.n === "presenta" ? 232 : 214) : 0; height: parent.height - y - 12 }
        // in Fogli la griglia sta in una cornice, con le linguette sotto
        Scheda { id: cornice; visible: win.n === "fogli"; x: 12; y: isola.y + isola.height + 12; width: isola.width; height: parent.height - y - 12; color: Ui.dark ? Ui.side : "#FFFFFF" }
        Tela {
            id: tela; objectName: "tela"
            readonly property bool g: win.n === "fogli"
            tetto: g ? 0 : 66; piede: g ? 0 : 46
            x: g ? cornice.x + 7 : fianco.visible ? fianco.x + fianco.width + 6 : 0; y: g ? cornice.y + 7 : su.height
            width: g ? cornice.width - 14 : parent.width - x - (pannello.visible ? pannello.width + 16 : 0); height: g ? cornice.height - 7 - 46 : parent.height - y
            onMenu: (x, y) => win.qui = tela.mapToItem(menu, x, y)
            onMenuTesta: (col, i, p) => { const q = tela.mapToItem(menu, p.x, p.y); menu.show(q.x, q.y, col
                ? [[Ui.t("Colonna a sinistra"), "plus", () => win.uno("InsertColumnsBefore")], [Ui.t("Colonna a destra"), "plus", () => win.uno("InsertColumnsAfter")], null, [Ui.t("Adatta la larghezza"), "", () => win.uno("SetOptimalColumnWidthDirect")], [Ui.t("Nascondi"), "", () => win.uno("HideColumn")], [Ui.t("Mostra le nascoste"), "eye", () => win.uno("ShowColumn")], null, [Ui.t("Elimina la colonna"), "trash", () => win.uno("DeleteColumns"), true]]
                : [[Ui.t("Riga sopra"), "plus", () => win.uno("InsertRowsBefore")], [Ui.t("Riga sotto"), "plus", () => win.uno("InsertRowsAfter")], null, [Ui.t("Nascondi"), "", () => win.uno("HideRow")], [Ui.t("Mostra le nascoste"), "eye", () => win.uno("ShowRow")], null, [Ui.t("Elimina la riga"), "trash", () => win.uno("DeleteRows"), true]]); }
            // apertura
            Rectangle { anchors.fill: parent; color: tela.g ? Ui.card : Ui.fam.v1; visible: opacity > 0; opacity: Uff.apre ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Ui.breve } }
                Column { anchors.centerIn: parent; spacing: 14
                    Image { anchors.horizontalCenter: parent.horizontalCenter; width: 96; height: 96; sourceSize: Qt.size(256, 256); mipmap: true; source: "image://tema/orbita-" + win.n }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: Ui.t("Apro…"); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold } } }
            Cerca { id: barraCerca; app: win; visible: win.cerca; anchors.right: parent.right; anchors.rightMargin: 18; y: tela.testaY + tela.tetto + 14 }
        }
        Pannello { id: pannello; app: win; tendina: tendina; z: 3; visible: win.lato; anchors.right: parent.right; anchors.rightMargin: 12; y: su.height + 12; width: visible ? 292 : 0; height: parent.height - y - 12 }

        // ── in fondo: pagine o fogli, conti, zoom ──
        Scheda {
            id: sotto
            visible: win.n !== "fogli"; z: 3; radius: Ui.rM; x: tela.x + 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; width: qs.width + 18; height: 40
            Row {
                id: qs
                x: 6; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                Rectangle { width: 30; height: 28; radius: Ui.rS; color: win.indice ? Ui.alpha(Ui.accent, 0.16) : im.containsMouse ? Ui.hover : "transparent"; Segno { anchors.centerIn: parent; name: "indice"; size: 17; color: win.indice ? Ui.accent : Ui.muted } MouseArea { id: im; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.indice = !win.indice } }
                Text { anchors.verticalCenter: parent.verticalCenter; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold
                    text: win.n === "presenta" ? Ui.t("Diapositiva %1 di %2", Uff.parte + 1, Math.max(1, Uff.parti.length)) : Ui.t("Pagina %1 di %2", Math.max(1, Uff.pagine.findIndex(p => (tela.sy + tela.height / 2) / tela.k < p[1] + p[3]) + 1 || Uff.pagine.length), Math.max(1, Uff.pagine.length)) }
                Text { visible: win.n === "scrivi" && text !== ""; anchors.verticalCenter: parent.verticalCenter; color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota
                    readonly property var q: Uff.selezione.length && win.st.StateWordCount ? String(win.st.StateWordCount).replace(/[.,\s](?=\d{3})/g, "").match(/\d+/g) : win.parole; text: q ? Ui.t("%1 parole", q[0]) + (q[1] ? " · " + Ui.t("%1 caratteri", q[1]) : "") : "" }
            }
        }
        Linguette { id: ling; app: win; menu: menu; ask: ask; visible: win.n === "fogli"; z: 3; x: cornice.x + 9; y: cornice.y + cornice.height - 44; height: 40; width: zr.x - x - conti.width - 30 }
        Text { id: conti; z: 3; visible: win.n === "fogli"; anchors.right: zr.left; anchors.rightMargin: 14; anchors.verticalCenter: zr.verticalCenter; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold; textFormat: Text.PlainText
            text: /\d;|: ?;/.test(String(win.st.StateTableCell || "")) && !/\d/.test(String(win.st.StateTableCell).split(";")[0]) ? "" : String(win.st.StateTableCell || "").replace("Average", Ui.t("Media")).replace("Sum", Ui.t("Somma")).replace(/;/g, "  ·") }
        Rectangle {
            id: zr
            z: 3; radius: Ui.rM; width: 124; height: 40; x: tela.g ? cornice.x + cornice.width - width - 6 : tela.x + tela.width - width - 14; y: tela.g ? cornice.y + cornice.height - 43 : parent.height - 52; color: "transparent"
            Scheda { visible: !tela.g; anchors.fill: parent; radius: Ui.rM }
            Row { id: zz; anchors.centerIn: parent; spacing: 3
                IconBtn { width: Ui.hMini; height: Ui.hMini; radius: Ui.rS; icon: "minus"; onClicked: tela.zoomMano(tela.zoom / 1.15, tela.width / 2, tela.height / 2) }
                Text { width: 44; horizontalAlignment: Text.AlignHCenter; anchors.verticalCenter: parent.verticalCenter; text: Math.round(3840 / Uff.passo * 100) + "%"; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold; MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { tela.adatta = true; tela.sistema(); } } }
                IconBtn { width: Ui.hMini; height: Ui.hMini; radius: Ui.rS; icon: "plus"; onClicked: tela.zoomMano(tela.zoom * 1.15, tela.width / 2, tela.height / 2) } }
        }
        DropArea { anchors.fill: parent; onDropped: d => { for (const u of d.urls) { const p = Sys.path(String(u)); if (/\.(png|jpe?g|webp|svg|gif|bmp)$/i.test(p)) { if (n !== "fogli" && Uff.oggetto.w > 0) Uff.fotoDentro(p); else Uff.immagine(p); } else Sys.open(p); } } }
    }

    // tabella: si sceglie quanto grande passandoci sopra
    Item {
        id: griglia
        anchors.fill: parent; visible: false; z: 90
        property int c: 3; property int r: 3
        function apri(el) { const p = el.mapToItem(griglia, 0, el.height + 6); gb.x = p.x; gb.y = p.y; c = r = 3; visible = true; }
        MouseArea { anchors.fill: parent; onPressed: griglia.visible = false }
        Rectangle { id: gb; width: 236; height: 226; radius: Ui.rL; color: Ui.card; border.width: 1; border.color: Ui.line
            Grid { id: gg; x: 14; y: 14; columns: 8; spacing: 4; Repeater { model: 56; Rectangle { required property int index; readonly property bool on: index % 8 < griglia.c && Math.floor(index / 8) < griglia.r; width: 22; height: 20; radius: Ui.rXs; color: on ? Ui.alpha(Ui.accent, 0.3) : Ui.side; border.width: on ? 1 : 0; border.color: Ui.accent } } }
            MouseArea { anchors.fill: gg; hoverEnabled: true; onPositionChanged: m => { griglia.c = Math.min(8, Math.floor(m.x / 26) + 1); griglia.r = Math.min(7, Math.floor(m.y / 24) + 1); } onClicked: { griglia.visible = false; Uff.tabella(griglia.c, griglia.r); win.torna(); } }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 192; text: griglia.c + " × " + griglia.r; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold } }
    }
    Tendina { id: tendina }
    Menu { id: menu }
    Comandi { id: comandi; app: win; pannello: pannello; onImmagine: foto.open(); onProietta: proiezione.parti(0) }
    Ask { id: ask; property var annulla: null; onVisibleChanged: if (!visible) { if (annulla) { const f = annulla; annulla = null; Qt.callLater(() => f()); } win.torna(); } }
    Avviso { id: toast; anchors.bottomMargin: 46 }
    Proiezione { id: proiezione }
}
