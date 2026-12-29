import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io

// Riporta i miei file: da un disco con una vecchia copia, o dal vecchio computer attraverso la rete di casa (orbita-porta).
Sheet {
    id: rp
    which: "riporta"
    title: Tr.t("Riporta i miei file")
    icon: "orbita-backup"
    sub: copia ? Tr.t("Puoi chiudere questo pannello: continua da solo")
       : fase === "scegli" ? Tr.t("Trovati in «%1»", casa.nome || "") : Tr.t("Da un vecchio backup o da un altro computer")

    property var lavoro: ({})
    property var dischi: null
    property var casa: ({ gruppi: [], note: {} })
    property var no: ({ programmi: true })          // gruppi da lasciare fuori
    property bool rete: false
    property real inizio: 0                         // quando è partita la copia, finché non risponde
    property bool cerco: false
    property string guaio: ""
    property string sorgente: ""
    property string codice: ""
    readonly property bool copia: lavoro.fase === "preparo" || lavoro.fase === "copio"
    readonly property string fase: copia ? "copia" : lavoro.fase === "fatto" ? "fatto" : casa.gruppi.length ? "scegli" : rete ? "rete" : "dove"
    readonly property var scelti: casa.gruppi.filter(g => !no[g.id])
    readonly property real totale: scelti.reduce((a, g) => a + g.byte, 0)
    readonly property bool ciSta: totale + 5e8 < (casa.libero || 0)

    onVisibleChanged: if (visible) { guaio = ""; if (!copia && lavoro.fase !== "fatto") ricomincia(); leggi.running = true; }
    function ricomincia() { casa = { gruppi: [], note: {} }; no = { programmi: true }; rete = false; cerco = false; cod.campo.text = ""; ind.campo.text = ""; cerca.running = true; }
    function peso(n) { return n < 1e6 ? Math.max(1, Math.round(n / 1e3)) + " KB" : n < 1e9 ? Math.round(n / 1e6) + " MB" : (n / 1e9).toFixed(1) + " GB"; }
    function tempo(s) { return s < 90 ? Tr.t("meno di due minuti") : s < 5400 ? Tr.t("circa %1 minuti", Math.round(s / 60)) : Tr.t("circa %1 ore", Math.round(s / 3600)); }
    function perche(p) {
        return p === "codice" ? Tr.t("Il codice non è giusto. Guardalo sull'altro computer e riscrivilo.")
             : p === "assente" ? Tr.t("Non trovo l'altro computer. È acceso, sulla stessa rete e con la finestra aperta?")
             : p === "spazio" ? Tr.t("Qui non c'è abbastanza spazio: lascia fuori qualcosa.")
             : p === "interrotto" ? Tr.t("La copia si è interrotta. Rifalla: riprende da dov'era.")
             : Tr.t("Qui dentro non trovo le cartelle di un computer.");
    }
    function nome(id) {
        return id === "DESKTOP" ? Tr.t("Scrivania") : id === "DOCUMENTS" ? Tr.t("Documenti") : id === "DOWNLOAD" ? Tr.t("Scaricati") : id === "PICTURES" ? Tr.t("Immagini")
             : id === "foto" ? Tr.t("Foto del Mac") : id === "anteprime" ? Tr.t("Foto solo in anteprima") : id === "MUSIC" ? Tr.t("Musica") : id === "VIDEOS" ? Tr.t("Video")
             : id === "programmi" ? Tr.t("Programmi del Mac") : Tr.t("Altre cartelle");
    }
    function spiega(g) {
        return g.id === "anteprime" ? Tr.t("Piccole: gli originali erano rimasti in iCloud") : g.id === "programmi" ? Tr.t("Qui non si aprono: meglio lasciarli")
             : g.id === "foto" ? Tr.t("%1 foto e video, divisi per anno", g.file) : g.file === 1 ? Tr.t("1 file") : Tr.t("%1 file", g.file);
    }
    function apriCasa(s, c) { guaio = ""; cerco = true; codice = c; guarda.command = conCodice(["guarda", s]); guarda.running = true; }
    function conCodice(a) { return ["sh", "-c", 'export ORBITA_CODICE="$1"; shift; exec orbita-porta "$@"', "sh", codice || "-"].concat(a); }     // un argomento vuoto si perderebbe per strada
    function parti() {
        lavoro = { fase: "preparo", perc: 0 }; guaio = ""; inizio = Date.now() / 1000;
        Quickshell.execDetached(conCodice(["copia", sorgente, scelti.map(g => g.id).join(",")]));
    }

    Process { id: cerca; command: ["orbita-porta", "dischi"]; stdout: StdioCollector { onStreamFinished: { try { rp.dischi = JSON.parse(this.text); } catch (e) { rp.dischi = []; } } } }
    Process {
        id: guarda
        stdout: StdioCollector { onStreamFinished: {
            let d; try { d = JSON.parse(this.text); } catch (e) { d = { stato: "assente" }; }
            if (!rp.cerco) return; rp.cerco = false;
            if (d.stato === "ok") { rp.sorgente = d.sorgente; rp.casa = d; } else rp.guaio = rp.perche(d.stato);
        } }
    }
    Process {
        id: leggi
        running: true
        command: ["orbita-porta", "stato"]
        stdout: StdioCollector { onStreamFinished: {
            let d; try { d = JSON.parse(this.text); } catch (e) { return; }
            // è appena partita: l'esito di prima non conta; se entro dieci secondi non dice niente, non è partita
            if (rp.inizio > 0 && (d.ora || 0) < rp.inizio) { if (Date.now() / 1000 - rp.inizio < 10) return; d = { fase: "errore", perche: "interrotto" }; }
            rp.inizio = 0;
            const prima = rp.copia;
            if (d.fase === "errore") { if (prima || rp.visible) rp.guaio = rp.perche(d.perche); rp.via(); }
            else rp.lavoro = d;
            if (prima && !rp.copia && !rp.visible) Quickshell.execDetached(["notify-send", "-a", Tr.t("Backup"), "-i", "orbita-backup", "--", d.fase === "fatto" ? Tr.t("I tuoi file sono tornati") : Tr.t("La copia si è fermata"), d.fase === "fatto" ? Tr.t("%1 file copiati", d.fatti) : rp.guaio]);
        } }
    }
    function via() { lavoro = {}; Quickshell.execDetached(["orbita-porta", "scorda"]); }
    Timer { interval: 700; repeat: true; running: rp.copia; onTriggered: if (!leggi.running) leggi.running = true }
    Timer { interval: 3000; repeat: true; running: rp.visible && rp.fase === "dove"; onTriggered: if (!cerca.running) cerca.running = true }

    component Testo: Text { horizontalAlignment: Text.AlignLeft; width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.15; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
    component Voce: Rectangle {
        id: vo
        property string nome; property string sotto; property string cosa
        signal scelta()
        width: parent.width; height: 60; radius: Theme.rL
        color: voMa.containsMouse ? Theme.surface700 : Theme.alpha(Theme.space950, 0.7); border.width: 1; border.color: Theme.line
        Cosa { x: 12; anchors.verticalCenter: parent.verticalCenter; nome: vo.cosa; size: 38 }
        Column {
            x: 62; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter
            Text { width: parent.width; elide: Text.ElideRight; text: vo.nome; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
            Text { width: parent.width; elide: Text.ElideMiddle; text: vo.sotto; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
        }
        Glyph { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; path: Icons.chevron; size: 16; color: Theme.inkSubtle }
        MouseArea { id: voMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vo.scelta() }
    }
    component Campo: Rectangle {
        property alias campo: ca
        property alias segnaposto: ca.placeholderText
        signal invio()
        width: parent.width; height: 46; radius: height / 2
        color: Theme.alpha(Theme.space950, 0.8); border.width: 1; border.color: ca.activeFocus ? Theme.accent : Theme.line
        TextField { id: ca; x: 14; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; placeholderTextColor: Theme.inkSubtle; color: Theme.ink; background: null; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; Keys.onEscapePressed: rp.shell.closeAll(); onAccepted: parent.invio() }
    }

    Testo { visible: rp.guaio !== ""; text: rp.guaio; color: Theme.danger; font.weight: Font.DemiBold }

    // ── da dove ──
    Column {
        visible: rp.fase === "dove"
        width: parent.width; spacing: 8
        Repeater { model: rp.dischi || []; Voce { required property string modelData; cosa: "disco"; nome: modelData.split("/").pop() === "adesso" ? modelData.split("/").slice(-2)[0] : modelData.split("/").pop(); sotto: modelData; onScelta: rp.apriCasa(modelData, "") } }
        Voce { cosa: "monitor"; nome: Tr.t("Da un altro computer"); sotto: Tr.t("Attraverso la rete di casa, con un codice"); onScelta: { rp.guaio = ""; rp.rete = true; } }
        Testo { color: Theme.inkMuted; font.pixelSize: Theme.tVoce; text: rp.cerco ? Tr.t("Guardo cosa c'è…") : Tr.t("Se la vecchia copia è su un disco USB, collegalo: compare qui.") }
    }
    // ── dal vecchio computer ──
    Column {
        visible: rp.fase === "rete"
        width: parent.width; spacing: 10
        Testo { text: Tr.t("Sul vecchio computer, Mac o Linux, apri il Terminale e scrivi:") }
        Rectangle {
            width: parent.width; height: riga.height + 24; radius: Theme.rM; color: "#0C1B4A"
            Text { id: riga; x: 14; y: 12; width: parent.width - 28; wrapMode: Text.WrapAnywhere; text: "curl -LO https://orbita-os-lac.vercel.app/porta\npython3 porta offri"; color: "#DCE8FF"; font.family: "monospace"; font.pixelSize: Theme.tNota; lineHeight: 1.25 }
        }
        Testo { text: Tr.t("Ti mostra un codice di dieci lettere e numeri. Scrivilo qui:") }
        Campo { id: cod; segnaposto: Tr.t("Codice"); campo.font.capitalization: Font.AllUppercase; campo.font.letterSpacing: 2; campo.maximumLength: 12; onInvio: vai.clicked() }
        Campo { id: ind; segnaposto: Tr.t("Indirizzo, solo se non lo trova da solo"); campo.maximumLength: 64; onInvio: vai.clicked() }
        Row {
            spacing: 8
            Btn { id: vai; text: rp.cerco ? Tr.t("Cerco…") : Tr.t("Collega"); main: true; enabled: !rp.cerco && (cod.campo.text.replace(/[^A-Za-z0-9]/g, "").length === 10 || cod.campo.text.replace(/[^A-Za-z0-9]/g, "").length === 8); onClicked: if (enabled) rp.apriCasa(ind.campo.text.trim() ? "rete:" + ind.campo.text.trim() : "rete", cod.campo.text) }
            Btn { text: Tr.t("Indietro"); onClicked: { rp.cerco = false; rp.rete = false; rp.guaio = ""; } }
        }
    }
    // ── cosa ──
    Column {
        visible: rp.fase === "scegli"
        width: parent.width; spacing: 10
        ListView {
            width: parent.width; height: Math.min(contentHeight, 48 * 8); clip: true; boundsBehavior: Flickable.StopAtBounds
            model: rp.casa.gruppi
            delegate: Item {
                id: gr
                required property var modelData
                readonly property bool si: !rp.no[modelData.id]
                width: ListView.view.width; height: 48
                Rectangle {
                    x: 2; anchors.verticalCenter: parent.verticalCenter; width: 24; height: 24; radius: Theme.rS; color: gr.si ? Theme.accent : "transparent"; border.width: gr.si ? 0 : 2; border.color: Theme.line
                    Glyph { visible: gr.si; anchors.centerIn: parent; path: Icons.check; size: 15; color: "white" }
                }
                Column {
                    x: 40; width: parent.width - 120; anchors.verticalCenter: parent.verticalCenter
                    Text { width: parent.width; elide: Text.ElideRight; text: rp.nome(gr.modelData.id); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
                    Text { width: parent.width; elide: Text.ElideRight; text: rp.spiega(gr.modelData); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
                }
                Text { anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; text: rp.peso(gr.modelData.byte); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { const n = Object.assign({}, rp.no); n[gr.modelData.id] = gr.si; rp.no = n; } }
            }
        }
        Testo { color: rp.ciSta ? Theme.inkMuted : Theme.danger; font.pixelSize: Theme.tVoce; text: rp.ciSta ? Tr.t("Ogni cosa torna nella sua cartella. Quello che c'è già qui non viene toccato.") : rp.perche("spazio") }
        Row {
            spacing: 8
            Btn { text: Tr.t("Riporta %1", rp.peso(rp.totale)); main: true; enabled: rp.scelti.length > 0 && rp.ciSta; onClicked: rp.parti() }
            Btn { text: Tr.t("Indietro"); onClicked: rp.ricomincia() }
        }
    }
    // ── copia ──
    Column {
        visible: rp.fase === "copia"
        width: parent.width; spacing: 12
        Testo { font.pixelSize: Theme.tPagina; font.weight: Font.Bold; text: rp.lavoro.fase === "preparo" ? Tr.t("Preparo l'elenco…") : (rp.lavoro.perc || 0) + "%" }
        Rectangle { width: parent.width; height: 8; radius: height / 2; color: Theme.scnt; Rectangle { height: 8; radius: height / 2; color: Theme.accent; width: Math.max(8, parent.width * (rp.lavoro.perc || 0) / 100); Behavior on width { NumberAnimation { duration: Theme.lungo } } } }
        Testo { visible: rp.lavoro.fase === "copio"; color: Theme.inkMuted; font.pixelSize: Theme.tVoce; text: Tr.t("%1 di %2", rp.peso(rp.lavoro.byte || 0), rp.peso(rp.lavoro.totale || 0)) + (rp.lavoro.manca ? " · " + rp.tempo(rp.lavoro.manca) : "") }
        Text { width: parent.width; elide: Text.ElideMiddle; textFormat: Text.PlainText; text: rp.lavoro.nome || ""; color: Theme.inkSubtle; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
        Btn { text: Tr.t("Ferma"); onClicked: { rp.lavoro = {}; rp.inizio = 0; Quickshell.execDetached(["orbita-porta", "ferma"]); } }
    }
    // ── fatto ──
    Column {
        visible: rp.fase === "fatto"
        width: parent.width; spacing: 12
        Row { spacing: 10; Glyph { path: Icons.check; size: 26; color: Theme.success } Text { text: Tr.t("I tuoi file sono tornati"); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTitolo; font.weight: Font.Bold } }
        Testo { text: Tr.t("%1 file copiati", rp.lavoro.fatti || 0) + (rp.lavoro.gia ? ", " + Tr.t("%1 c'erano già", rp.lavoro.gia) : "") + "." }
        Testo { visible: !!rp.lavoro.foglio; color: Theme.inkMuted; font.pixelSize: Theme.tVoce; text: Tr.t("Qualcosa nella vecchia copia mancava già. L'elenco è in Documenti: «File riportati dal backup».") }
        Row {
            spacing: 8
            Btn { visible: !!rp.lavoro.foglio; text: Tr.t("Apri l'elenco"); onClicked: { Quickshell.execDetached(["orbita-note", rp.lavoro.foglio]); rp.shell.closeAll(); } }
            Btn { text: Tr.t("Fine"); main: true; onClicked: { rp.via(); rp.shell.closeAll(); } }
        }
    }
}
