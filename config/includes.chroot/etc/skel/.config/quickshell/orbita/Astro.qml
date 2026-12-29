import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import QtQuick.Shapes

// La voce (Super+D per i comandi, Super+Maiusc+D per dettare): si tiene premuto e si parla; con un tocco solo finisce da sola quando si tace.
// Il lavoro lo fa orbita-astro, che parte alla prima volta e se ne va dopo cinque minuti; qui c'è solo quello che si vede:
// un notch che spunta dal bordo e si apre: sopra è nero, in fondo si scioglie in vetro liquido che ondeggia con la voce, la tua e la sua.
// Lo disegna il compositore (strumenti/barre/vetro.cpp, "orbita:goccia"), così il vetro piega davvero il desktop che ha dietro.
PanelWindow {
    id: win
    required property var shell
    property string stato: ""                       // ascolta | penso | fatto | scritto | copiato | nonso | niente | conferma | errore | manca | lavora | pronto
    property string modo: "comandi"
    property string titolo: ""
    property string sotto: ""
    property string risposta: ""                    // quello che dice l'intelligenza, man mano che lo scrive
    property bool finita: false
    readonly property bool parla: stato === "dice"
    property real fatta: 0                          // a che punto è un lavoro lungo (una presentazione, un prompt)
    property bool nascosto: false                   // il lavoro va avanti senza farsi vedere
    property var arrivo: null                       // com'è finito, se intanto si stava facendo altro
    property string file: ""
    onStatoChanged: if (stato === "" && arrivo) Qt.callLater(() => { if (stato === "" && arrivo) { const o = arrivo; arrivo = null; arriva(o); } })
    property bool comando: false                    // la domanda è su un comando del terminale
    property real livello: 0
    property real quando: 0
    property real picco: 0                          // il microfono parla cinquanta volte al secondo, al vetro ne bastano venticinque: in mezzo ci pensano le sue molle
    Timer { id: passo; interval: 40; onTriggered: { if (win.liquida && (win.stato === "ascolta" || win.parla)) Hyprland.dispatch("orbita:goccia voce " + win.picco.toFixed(2)); win.picco = 0; } }
    property bool agente: false                     // sta usando il computer da solo: il notch lascia il posto al suo cursore
    property string perche: ""                      // che cosa chiede: paga | manda | cancella | amministra | comando | password
    onAgenteChanged: Quickshell.execDetached(["hyprctl", "keyword"].concat(agente ? ["bindn", ", escape, global, orbita:ferma"] : ["unbind", ", escape"]))
    Cursore { id: cursore; screen: win.screen; attivo: win.agente && win.stato !== "conferma" }
    function ferma() { if (agente) motore.write("smetti\n"); }
    function chiedi(t) { via.stop(); const r = "compito " + t.replace(/[\n\r]+/g, " ") + "\n"; if (motore.processId) motore.write(r); else { inCoda += r; motore.running = true; } }
    property string inCoda: ""                              // la prima richiesta dopo l'accensione: il motore non è ancora partito e la perderebbe
    readonly property bool tacca: Tacca.su(win.screen)      // sui MacBook il notch c'è già: si parte da lui e ci si torna
    readonly property real nh: Tacca.alta(win.screen)       // quanto è alto il notch dentro lo schermo (0: lo schermo comincia sotto)
    readonly property bool su: stato !== ""
    readonly property bool bene: stato === "pronto" || stato === "fatto" || stato === "scritto" || stato === "copiato"
    readonly property bool piccola: stato === "ascolta" || stato === "penso"
    visible: su || coda.running
    anchors.top: true
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: 700; implicitHeight: 470 + nh
    color: "transparent"
    WlrLayershell.namespace: "orbita-voce"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None          // la tastiera resta alla finestra in cui si detta
    mask: Region { item: win.su ? goccia : null }

    function premi(m) {
        if (stato === "ascolta" || !shell.desktopShown) return;
        via.stop(); modo = m; quando = Date.now(); livello = 0;
        if (!motore.running) motore.running = true;
        motore.write(m + "\n");
    }
    function lascia() { if (stato !== "manca") motore.write(Date.now() - quando < 350 ? "libero\n" : "fine\n"); }     // un tocco solo: ascolta finché si parla
    function chiudi() { if (motore.running) motore.write("annulla\n"); stato = ""; via.stop(); }
    function maiuscola(t) { return t === "" ? "" : t.charAt(0).toUpperCase() + t.slice(1); }
    function nome(x) { return x.fai === "comando" ? Tr.t("Lancio «%1»", String(x.dice || x.con).replace("@lancio ", "")) : x.dice === "@cerco" ? Tr.t("Cosa cerco? Di' «cerca…»") : x.dice === "@giorno" ? maiuscola(new Date().toLocaleDateString(Qt.locale(Tr.codice), Locale.LongFormat)) : x.dice ? x.dice
                   : x.fai === "app" ? Tr.t("Apro %1", x.frase) : x.fai === "cerca" || x.fai === "web" ? Tr.t("Cerco «%1»", x.con) : maiuscola(String(x.frase).replace("#", x.n)); }
    function domanda(o) {
        const c = String(o.cosa).slice(0, 40);
        return o.perche === "paga" ? Tr.t("Posso premere «%1»? È un pagamento", c) : o.perche === "cancella" ? Tr.t("Posso premere «%1»? Non si torna indietro", c) : o.perche === "manda" ? Tr.t("Posso mandarlo?")
             : o.perche === "password" ? Tr.t("Scrivi tu la password, poi premi Sì") : o.perche === "amministra" ? Tr.t("Posso cambiare il sistema?") : Tr.t("Posso lanciare questo comando?");
    }
    function arriva(o) {
        if (o.livello !== undefined) { livello = o.livello; picco = Math.max(picco, livello); if ((stato === "ascolta" || parla) && !passo.running) passo.start(); return; }
        if (o.stato === "via") return;
        const occupata = stato !== "" && stato !== "lavora";
        if (o.stato === "lavora") {
            fatta = o.quanto; if (o.inizio) nascosto = false; else if (nascosto || occupata) return;
            titolo = o.che === "prompt" ? Tr.t("Preparo il prompt") : o.che === "documento" ? Tr.t("Documento: %1", maiuscola(o.tema)) : o.che === "foglio" ? Tr.t("Foglio: %1", maiuscola(o.tema)) : Tr.t("Presentazione: %1", maiuscola(o.tema)); sotto = Tr.t(o.testo, o.con); stato = "lavora"; via.stop(); return;
        }
        if (o.stato === "agisce") {
            if (o.inizio) { agente = true; if (stato === "penso") stato = ""; cursore.testo = ""; }
            if (stato === "conferma") stato = "";
            cursore.mossa(o); return;
        }
        if (o.stato === "fattopasso") return;
        if (o.stato === "fermato" || o.agente || o.lavoro) { const era = agente; agente = false; if (era && o.stato === "fermato") { nascosto = false; titolo = Tr.t("Mi sono fermato"); sotto = ""; stato = "niente"; via.interval = 1900; via.restart(); return; } }
        if (o.stato === "fermato") { nascosto = false; if (stato === "lavora") stato = ""; return; }
        if (o.stato === "pronto" || o.lavoro) { nascosto = false; if (occupata) { arrivo = o; return; } }
        const t = o.testo || "", tra = t !== "" ? "«" + t + "»" : "";
        if (o.stato === "ascolta") { titolo = ""; sotto = ""; }
        else if (o.stato === "fatto") {
            const p = o.passi || [o], d = p.filter(x => x.dice); titolo = d.length ? nome(d[d.length - 1]) : p.map(nome).join(", ");       // un risultato conta più dei passi per arrivarci
            sotto = tra;
        }
        else if (o.stato === "dice") { if (o.finito !== true && risposta !== o.dice) { livello = 0.3 + Math.random() * 0.4; picco = livello; if (!passo.running) passo.start(); quieto.restart(); } risposta = o.dice; finita = o.finito === true; if (finita) scorre.contentY = 0; titolo = ""; sotto = tra; }
        else if (o.stato === "scritto") { titolo = t; sotto = ""; }
        else if (o.stato === "copiato") { titolo = t; sotto = Tr.t("L'ho messo negli appunti"); }
        else if (o.stato === "conferma") { perche = o.perche || ""; titolo = o.fai === "agente" ? domanda(o) : o.fai === "comando" ? Tr.t("Lancio «%1»?", o.cosa) : o.cosa === "svuota" ? Tr.t("Svuoto il cestino?") : o.cosa === "riavvia" ? Tr.t("Riavvio il computer?") : Tr.t("Spengo il computer?"); sotto = o.fai === "agente" ? (perche === "comando" || perche === "amministra" || perche === "manda" ? String(o.cosa) : tra) : tra; }
        else if (o.stato === "nonso") { titolo = Tr.t("Non so farlo"); sotto = tra; }
        else if (o.stato === "niente") { titolo = Tr.t("Non ho sentito"); sotto = Tr.t("Tieni premuto Super+D e parla").replace("Super", Theme.tasto); }
        else if (o.stato === "errore") { titolo = o.con ? Tr.t(t, o.con) : Tr.t(t); sotto = ""; }
        else if (o.stato === "pronto") {
            file = o.file;
            titolo = o.che === "prompt" ? Tr.t("Il prompt è pronto") : o.che === "documento" ? Tr.t("Il documento è pronto") : o.che === "foglio" ? Tr.t("Il foglio è pronto") : Tr.t("La presentazione è pronta");
            sotto = o.che !== "prompt" ? Tr.t("«%1» è in Documenti", o.tema) : o.dentro ? Tr.t("È già scritto: rileggilo e premi Invio") : o.copiato ? Tr.t("È negli appunti: incollalo con Ctrl+V") : Tr.t("«%1» è in Documenti", "Prompt");
        }
        else if (o.stato === "manca") { titolo = Tr.t("La voce non è ancora installata"); sotto = Tr.t("Si scarica una volta sola"); }
        comando = o.fai === "comando"; stato = o.stato;
        if (stato === "ascolta" || stato === "penso") via.stop(); else { via.interval = stato === "dice" ? (finita ? Math.min(45000, 6000 + risposta.length * 75) : 60000) : stato === "conferma" ? (o.fai === "agente" ? 115000 : 12000) : stato === "manca" || stato === "pronto" ? 9000 : stato === "errore" && o.lavoro ? 7000 : stato === "fatto" && !o.dice ? 1900 : 3400; via.restart(); }
        if (stato === "fatto" && o.fai === "foto") { stato = ""; }
    }
    Timer { id: via; onTriggered: win.chiudi() }
    Timer { id: quieto; interval: 260; onTriggered: { win.livello = 0; win.picco = 0; if (win.liquida && win.parla) Hyprland.dispatch("orbita:goccia voce 0"); } }
    Timer { interval: 15000; running: true; onTriggered: if (!motore.running) { motore.running = true; motore.write("sveglia\n"); } }
    Process {
        id: motore
        command: ["orbita-astro", "servi"]
        stdinEnabled: true
        onStarted: if (win.inCoda !== "") { write(win.inCoda); win.inCoda = ""; }
        stdout: SplitParser { onRead: r => { try { win.arriva(JSON.parse(r)); } catch (e) { console.warn("voce: " + r); } } }
        onExited: if (win.agente) { win.agente = false; win.stato = ""; } else if (win.stato === "lavora") { win.stato = ""; win.nascosto = false; } else if (win.stato === "ascolta" || win.stato === "penso") win.arriva({ stato: "errore", testo: "Il riconoscimento non parte: riprova a scaricarlo." })
    }

    // ── il notch ──
    readonly property real riposo: tacca ? Tacca.larga(win.screen) : 190
    readonly property real fascia: piccola || !su ? 48 : parla ? 58 : 42           // quanto è alto il vetro in fondo
    readonly property real larga: Math.max(tacca ? riposo + 60 : 0, piccola || !su ? 320 : parla ? 600 : stato === "lavora" ? 580 : Math.min(620, Math.max(320, 76 + Math.max(tt.implicitWidth, st.implicitWidth) + (azioni.visible ? azioni.width + 18 : 0) + 34)))
    readonly property bool permesso: stato === "conferma" && agente && perche !== "password"      // si approva solo quello che si legge per intero
    readonly property real alta: piccola || !su ? 102 : permesso ? Math.max(108, 74 + st.implicitHeight) : parla ? Math.min(400, Math.max(142, rt.height + 106)) : 108
    readonly property string ordine: su ? "su " + Math.round(larga) + " " + Math.round(alta + nh) + " " + fascia + " " + (stato === "penso" ? 1 : 0) + " " + String(Theme.accent).slice(-6) + " " + riposo + " " + nh : "giu"
    property bool liquida: false                    // il compositore sa disegnarla? altrimenti la disegna la shell, più semplice
    property int prove: 0
    onOrdineChanged: if (su) { rientra.stop(); Qt.callLater(manda); } else rientra.restart()
    Timer { id: rientra; interval: 80; onTriggered: win.manda() }          // prima svaniscono le scritte, poi il notch rientra
    property string mandato: "giu"
    function manda() { if (!liquida || mandato === ordine) return; mandato = ordine; Hyprland.dispatch("orbita:goccia " + ordine); }
    onSuChanged: { if (!su) coda.restart(); else if (!liquida) chiede.running = true; }
    Timer { id: coda; interval: 640 }
    Timer { interval: 1500; repeat: true; triggeredOnStart: true; running: !win.liquida && win.prove < 20; onTriggered: { win.prove++; chiede.running = true; } }
    Process {
        id: chiede
        command: ["hyprctl", "dispatch", "orbita:goccia", "notch"]
        stdout: StdioCollector { onStreamFinished: if (text.trim() === "ok") { win.liquida = true; win.manda(); } }
    }

    Item {
        id: goccia
        anchors.horizontalCenter: parent.horizontalCenter
        // la parte in alto c'è sempre: è il bordo dello schermo che si apre
        readonly property bool nato: win.su && spunta.passata
        Timer { id: spunta; property bool passata: false; interval: 150; onTriggered: passata = true }
        Connections { target: win; function onSuChanged() { spunta.stop(); spunta.passata = false; if (win.su) spunta.start(); } }
        y: 0
        width: nato || win.liquida ? win.larga : win.riposo
        height: (nato || win.liquida ? win.alta : win.su && !win.tacca ? 34 : 0) + win.nh
        opacity: win.su || coda.running && !win.liquida ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: win.su ? 100 : win.liquida ? 50 : 160 } }
        Behavior on width { enabled: !win.liquida && !Theme.fermo; SpringAnimation { spring: 3.4; damping: 0.5; epsilon: 0.3 } }
        Behavior on height { enabled: !win.liquida && !Theme.fermo; SpringAnimation { spring: 3.4; damping: 0.5; epsilon: 0.3 } }

        // senza il vetro del compositore: la stessa forma, con una sfumatura al suo posto
        Shape {
            id: forma; visible: !win.liquida; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            readonly property real r: Math.min(height / 2, 38)
            readonly property real g: Math.min(11, height * 0.4)            // le spalle
            property real vivo: Math.min(1, win.livello)
            Behavior on vivo { NumberAnimation { duration: Theme.breve } }
            readonly property real v: Math.min(0.8, win.fascia / Math.max(1, height) * (1 + 0.35 * vivo))
            ShapePath {
                strokeWidth: -1
                fillGradient: LinearGradient {
                    y1: 0; y2: forma.height
                    GradientStop { position: 0; color: "#000000" }
                    GradientStop { position: Math.max(0.01, 1 - forma.v); color: "#000000" }
                    GradientStop { position: 1 - forma.v * 0.5; color: Theme.alpha(Qt.darker(Theme.accent, 1.5), 0.94) }
                    GradientStop { position: 1; color: Theme.alpha(Qt.lighter(Theme.accent, 1.45), 0.72) }
                }
                startX: -forma.g; startY: 0
                PathQuad { x: 0; y: forma.g; controlX: 0; controlY: 0 }
                PathLine { x: 0; y: forma.height - forma.r }
                PathCubic { x: forma.r; y: forma.height; control1X: 0; control1Y: forma.height - forma.r * 0.42; control2X: forma.r * 0.42; control2Y: forma.height }
                PathLine { x: forma.width - forma.r; y: forma.height }
                PathCubic { x: forma.width; y: forma.height - forma.r; control1X: forma.width - forma.r * 0.42; control1Y: forma.height; control2X: forma.width; control2Y: forma.height - forma.r * 0.42 }
                PathLine { x: forma.width; y: forma.g }
                PathQuad { x: forma.width + forma.g; y: 0; controlX: forma.width; controlY: 0 }
                PathLine { x: -forma.g; y: 0 }
            }
        }
        // mentre ascolta e pensa: due parole, il resto lo dice il vetro
        Text {
            anchors.horizontalCenter: parent.horizontalCenter; y: win.nh + 19; opacity: win.piccola && goccia.nato ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.breve } }
            text: win.stato === "penso" ? Tr.t("Ci penso") : win.modo === "detta" ? Tr.t("Scrivo quello che dici") : Tr.t("Ti ascolto"); color: "#F4F7FC"; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.DemiBold
        }
        // mentre ascolta un clic annulla
        MouseArea { anchors.fill: parent; enabled: win.piccola; cursorShape: Qt.PointingHandCursor; onClicked: win.chiudi() }

        // com'è andata: arriva quando il notch si è già aperto
        Item {
            anchors.fill: parent; anchors.topMargin: win.nh; anchors.bottomMargin: 34; clip: true
            opacity: win.su && !win.piccola && !win.parla ? 1 : 0; enabled: opacity > 0.5
            Behavior on opacity { SequentialAnimation { PauseAnimation { duration: win.piccola || !win.su ? 0 : 130 } NumberAnimation { duration: win.piccola || !win.su ? 60 : 200 } } }
            Rectangle {
                x: 20; anchors.verticalCenter: parent.verticalCenter; width: 40; height: 40; radius: height / 2
                color: win.stato === "errore" ? Theme.danger : win.stato === "nonso" || win.stato === "niente" ? "#3A4254" : Theme.accent
                Text { visible: win.stato === "lavora"; anchors.centerIn: parent; text: Math.round(win.fatta * 100) + "%"; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
                Glyph { anchors.centerIn: parent; size: 20; stroke: 2.1; color: "white"; visible: win.stato !== "lavora"; path: win.bene ? Icons.check : win.agente && win.stato === "conferma" ? (win.perche === "password" ? Icons.lock : win.perche === "cancella" ? Icons.trash : win.perche === "manda" ? Icons.plane : win.perche === "paga" ? Icons.cassa : Icons.terminal) : win.stato === "errore" ? Icons.micOff : win.stato === "conferma" ? (win.comando ? Icons.terminal : Icons.power) : Icons.mic }
            }
            Column {
                x: 76; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                width: parent.width - x - 28 - (azioni.visible ? azioni.width + 18 : 0)
                Text { id: tt; width: parent.width; elide: win.stato === "scritto" ? Text.ElideLeft : Text.ElideRight; textFormat: Text.PlainText; text: win.titolo; color: "#F4F7FC"; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                Text { id: st; visible: text !== ""; width: parent.width; elide: win.permesso ? Text.ElideNone : Text.ElideRight; wrapMode: win.permesso ? Text.Wrap : Text.NoWrap; textFormat: Text.PlainText; text: win.sotto; color: "#AEBBD0"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
            }
            Row {
                id: azioni
                visible: win.stato === "conferma" || win.stato === "manca" || win.stato === "nonso" || win.stato === "lavora"
                anchors.right: parent.right; anchors.rightMargin: 22; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Tasto { visible: win.stato === "conferma"; testo: Tr.t("Annulla"); onPremuto: win.chiudi() }
                Tasto { visible: win.stato === "lavora"; testo: Tr.t("Annulla"); onPremuto: { motore.write("smetti\n"); win.nascosto = true; win.stato = ""; } }
                Tasto { visible: win.stato === "lavora"; testo: Tr.t("Nascondi"); onPremuto: { win.nascosto = true; win.stato = ""; } }
                Tasto { visible: win.stato === "conferma"; testo: Tr.t("Sì"); tinta: win.comando || win.agente ? Theme.accent : Theme.danger; onPremuto: { via.stop(); motore.write("si\n"); if (win.agente) win.stato = ""; } }
                Tasto { visible: win.stato === "manca"; testo: Tr.t("Installa"); tinta: Theme.accent; onPremuto: { win.chiudi(); Quickshell.execDetached(["orbita-impostazioni", "voce"]); } }
                Tasto { visible: win.stato === "nonso"; testo: Tr.t("Cosa posso dire"); onPremuto: { win.chiudi(); Quickshell.execDetached(["orbita-impostazioni", "voce"]); } }
            }
        }

        // la risposta: cresce con il testo, resta il tempo di leggerla (e finché ci si tiene sopra il cursore)
        Item {
            anchors.fill: parent; anchors.topMargin: win.nh; clip: true
            opacity: win.su && win.parla ? 1 : 0; enabled: opacity > 0.5; visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.breve } }
            HoverHandler { id: sopra; onHoveredChanged: if (win.parla && win.finita) { if (hovered) via.stop(); else via.restart(); } }
            Text { x: 28; y: 20; width: parent.width - 220; elide: Text.ElideRight; textFormat: Text.PlainText; text: win.sotto; color: "#AEBBD0"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
            Flickable {
                id: scorre; x: 28; y: 54; width: parent.width - 56; height: parent.height - y - 48; contentHeight: rt.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                onContentHeightChanged: if (contentHeight > height && !win.finita) contentY = contentHeight - height
                Text { id: rt; width: 544; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: win.risposta; color: "#F4F7FC"; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.DemiBold; lineHeight: 1.18 }
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 24; y: 15; spacing: 6
                Tasto { height: 28; visible: win.finita; testo: Tr.t("Copia"); onPremuto: { Quickshell.execDetached(["wl-copy", "--", win.risposta]); win.chiudi(); } }
                Tasto { height: 28; testo: Tr.t("Chiudi"); onPremuto: win.chiudi() }
            }
        }
    }
    component Tasto: Rectangle {
        id: b
        property string testo: ""
        property color tinta: "#2C3547"
        signal premuto()
        width: scritta.implicitWidth + 30; height: 36; radius: height / 2
        color: bm.pressed ? Qt.darker(tinta, 1.15) : bm.containsMouse ? Qt.lighter(tinta, 1.18) : tinta
        Behavior on color { ColorAnimation { duration: Theme.breve } }
        Text { id: scritta; anchors.centerIn: parent; text: b.testo; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
        MouseArea { id: bm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.premuto() }
    }
}
