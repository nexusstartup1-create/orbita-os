import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Aggiornamenti: dice se c'è una versione nuova, cosa cambia, la installa e permette di tornare a quella di prima.
// Tutto il lavoro lo fa orbita-aggiorna (pacchetti firmati); qui si legge il suo stato in /run/orbita-aggiorna.
// È una finestra al centro dello schermo, tutta scena (Volo.qml): a destra le novità, in basso cosa si può fare.
PanelWindow {
    id: up
    required property var shell
    visible: shell.sheet === "updates"
    exclusionMode: ExclusionMode.Ignore
    implicitWidth: Math.min(1000, (screen ? screen.width : 1440) - 60)
    implicitHeight: Math.min(600, (screen ? screen.height : 900) - 150)
    color: "transparent"
    WlrLayershell.namespace: "orbita-aggiornamenti"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    property var info: ({})
    property var job: ({})
    property bool checking: false
    readonly property bool available: info.stato === "nuovo"
    // un lavoro è in corso solo se lo stato è recente: se il computer si è spento a metà non resta appeso
    property bool asked: false                         // premuto il pulsante, in attesa della password o del primo stato
    readonly property bool working: asked || ((job.fase === "scarico" || job.fase === "installo") && Date.now() / 1000 - job.ora < 1800)
    onAvailableChanged: shell.updateReady = available
    function check() { if (!checker.running && !working) { ultimo = Date.now(); checking = true; checker.running = true; } }
    property real askedAt: 0
    function go(what) {
        askedAt = Date.now() / 1000; job = {}; asked = true;
        // la finestra della password è una finestra normale: i pannelli e il velo le starebbero sopra
        shell.closeAll();
        Quickshell.execDetached(["setsid", "-f", "orbita-aggiorna", what]);
    }
    function cancelled() { asked = false; shell.openSheet("updates"); }
    // dopo l'ultimo passo il razzo atterra: resta lì finché non si chiude la finestra
    property bool arrivo: false
    // la scrivania si riavvia a metà lavoro: quella nuova riapre la finestra e continua il viaggio, ma non se l'avevi chiusa tu
    readonly property string segno: Quickshell.env("XDG_RUNTIME_DIR") + "/orbita-volo-chiuso"
    property bool prima: true
    onVisibleChanged: {
        if (visible) { check(); if (working && !asked) Quickshell.execDetached(["rm", "-f", segno]); }
        else { if (working && !asked) Quickshell.execDetached(["touch", segno]); arrivo = false; }
    }
    function riprendi(j) {
        ripresa.passo = j.passo; ripresa.running = true;
    }
    Process {
        id: ripresa
        property int passo: 0
        command: ["test", "-e", up.segno]
        onExited: code => { if (code === 0) { Quickshell.execDetached(["rm", "-f", up.segno]); up.arrivo = false; return; } scena.riprendi(passo); up.shell.openSheet("updates"); }
    }

    Process {
        id: checker
        command: ["orbita-aggiorna", "controlla"]
        stdout: StdioCollector { onStreamFinished: { try { up.info = JSON.parse(this.text); } catch (e) { up.info = { stato: "irraggiungibile" }; } } }
        onExited: up.checking = false
    }
    // controlla da solo ogni mezz'ora, e ogni 3 minuti finché non trova la rete. Conta l'orologio vero: dopo una sospensione controlla subito
    property real ultimo: Date.now() + 30000
    Timer { interval: 30000; running: true; repeat: true; onTriggered: if (Date.now() - up.ultimo > (up.info.stato === "irraggiungibile" ? 170000 : 1790000) || (!up.info.stato && Date.now() > up.ultimo)) up.check() }
    // una volta per versione, anche se la scrivania riparte; premendo l'avviso si apre il pannello. Il telefono riprova finché non lo riceve
    onInfoChanged: {
        if (info.stato !== "nuovo") return;
        const t = Tr.t("È pronto Orbita %1", info.versione), n = (Tr.codice === "it" ? info.novita : info.novita_en) || [], b = n[0] || Tr.t("Aprilo da Impostazioni rapide → Aggiornamenti.");
        Quickshell.execDetached(["orbita-telefono", "avvisa", info.versione, t, b]);
        Quickshell.execDetached(["sh", "-c", 'f="$HOME/.config/orbita/aggiornamento-detto"; [ "$(cat "$f" 2>/dev/null)" = "$1" ] && exit; mkdir -p "${f%/*}"; echo "$1" > "$f"; [ "$2" = 1 ] && exit; [ "$(notify-send -a Aggiornamenti -i orbita-aggiornamenti -A apri="$3" -- "$4" "$5")" = apri ] && exec qs -c orbita ipc call orbita aggiornamenti', "sh",
            info.versione, visible ? "1" : "0", Tr.t("Apri"), t, b]);
    }
    FileView {
        id: stato
        path: "/run/orbita-aggiorna/stato.json"
        printErrors: false
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { 
            try {
                const j = JSON.parse(text());
                if (up.asked && j.ora < Math.floor(up.askedAt)) return;       // è lo stato di un lavoro di prima
                if (up.asked) { up.asked = false; up.shell.openSheet("updates"); }   // password giusta: si vede l'avanzamento
                const ended = j.fase === "fatto" && up.job.fase !== "fatto", eta = Date.now() / 1000 - j.ora;
                if (up.prima) {
                    up.prima = false;
                    if (j.passo >= 5 && ((j.fase === "installo" && eta < 600) || (j.fase === "fatto" && eta < 40))) { up.arrivo = j.fase === "fatto"; up.riprendi(j); }
                } else if (ended && up.visible && j.passo >= j.tot) up.arrivo = true;
                up.job = j;
                if (ended) up.check();
            } catch (e) {}
        }
    }
    Timer { interval: 800; repeat: true; running: up.working; onTriggered: stato.reload() }

    readonly property bool inviaggio: working || (arrivo && !scena.arrivato)      // finché il razzo non ha toccato terra
    readonly property bool recente: !working && (job.fase === "fatto" || job.fase === "errore") && Date.now() / 1000 - job.ora < 3600
    // un oggetto per ogni novità, secondo di cosa parla
    function cosa(t) {
        t = String(t).toLowerCase();
        for (const [k, n] of [["terminal|comand|riga", "monitor"], ["finestr|tastin", "finestre"], ["cometa|browser|internet", "globo"], ["sicurezza|firewall|tor |vpn|password", "scudo"], ["notific|avvis|destra", "campana"], ["volume|audio|suon|musica", "cassa"], ["aggiorn", "razzo"], ["wi-fi|rete|bluetooth", "wifi"], ["veloc|memoria|process", "chip"], ["file|cartell", "cartella"], ["sfond|design|color|icon|cursore", "rullo"], ["dock|app|launcher|widget", "scatola"], ["modalit|notte|silenzi", "luna"], ["impostazion", "ingranaggio"]]) if (new RegExp(k).test(t)) return n;
        return "meta";
    }

    Item {
        id: tutto
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: up.shell.closeAll()
        opacity: up.visible ? 1 : 0; scale: up.visible ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: Theme.breve } }
        Behavior on scale { NumberAnimation { duration: Theme.medio; easing.type: Easing.OutBack; easing.overshoot: 1.1 } }

        Volo {
            id: scena
            anchors.fill: parent
            attiva: up.visible
            attesa: up.asked
            fase: up.arrivo ? "arrivo" : up.working ? "volo" : up.checking && !up.available ? "cerca" : up.recente && up.job.fase === "errore" ? "guasto" : up.available ? "pronto" : up.info.stato === "aggiornato" ? "fermo" : "guasto"
            passo: up.job.passo || 0
            tappe: up.job.tot || 6
            versione: up.available && !up.arrivo ? (up.info.versione || "") : (up.info.installata || "")
        }

        // chiudi
        Rectangle {
            anchors.right: parent.right; anchors.rightMargin: 18; y: 18; width: 36; height: 36; radius: height / 2; z: 3
            color: Qt.rgba(1, 1, 1, chMa.containsMouse ? 0.28 : 0.14)
            Glyph { anchors.centerIn: parent; path: Icons.close; size: 14; stroke: 2.6; color: "white" }
            MouseArea { id: chMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: up.shell.closeAll() }
        }

        // in alto: dove siamo
        Text {
            x: 50; y: 40; text: up.available || up.working || up.arrivo ? Tr.t("Aggiornamenti") : "Orbita"
            color: Qt.rgba(1, 1, 1, 0.75); font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.DemiBold
        }

        // ── le novità ──
        Rectangle {
            id: novita
            readonly property bool si: up.available && !up.working && !up.arrivo && (up.info.novita || []).length > 0
            visible: opacity > 0; opacity: si ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.medio } }
            width: Math.min(352, parent.width * 0.37); anchors.right: parent.right; anchors.rightMargin: si ? 18 : -40; y: 66
            Behavior on anchors.rightMargin { NumberAnimation { duration: Theme.lungo; easing.type: Easing.OutCubic } }
            height: Math.min(parent.height - y - 18, news.implicitHeight + 20); radius: Theme.rXl
            color: Qt.rgba(0.03, 0.07, 0.22, 0.72); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14)
            Flickable {
                id: fl
                anchors.fill: parent; anchors.margins: 10; contentHeight: news.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: news
                    width: parent.width; spacing: 2
                    Repeater {
                        model: Tr.codice === "it" ? up.info.novita || [] : (up.info.novita_en || []).length ? up.info.novita_en : up.info.novita || []
                        Item {
                            id: voce
                            required property var modelData
                            required property int index
                            readonly property string it: String((up.info.novita || [])[index] || modelData)      // l'oggetto si sceglie dal testo italiano: le due liste vanno di pari passo
                            readonly property int due: String(modelData).indexOf(": ")
                            readonly property bool conTitolo: due > 0 && due < 48
                            width: news.width; height: Math.max(62, vCol.implicitHeight + 22)
                            Rectangle { anchors.fill: parent; radius: Theme.rM; color: Qt.rgba(1, 1, 1, vHo.hovered ? 0.08 : 0) }
                            HoverHandler { id: vHo }
                            Cosa { x: 8; y: 10; size: 42; nome: up.cosa(voce.it.indexOf(": ") > 0 && voce.it.indexOf(": ") < 48 ? voce.it.slice(0, voce.it.indexOf(": ")) : voce.it); scale: vHo.hovered ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: Theme.breve; easing.type: Easing.OutBack } } }
                            Column {
                                id: vCol
                                x: 62; width: parent.width - 74; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                                Text { visible: voce.conTitolo; horizontalAlignment: Text.AlignLeft; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: voce.conTitolo ? String(voce.modelData).slice(0, voce.due) : ""; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Bold }
                                Text { horizontalAlignment: Text.AlignLeft; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; readonly property string r: voce.conTitolo ? String(voce.modelData).slice(voce.due + 2) : String(voce.modelData); text: r.charAt(0).toUpperCase() + r.slice(1); color: "#C3D2F2"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; lineHeight: 1.1 }
                            }
                        }
                    }
                }
            }
            Rectangle { visible: fl.contentHeight > fl.height + 2; x: parent.width - 7; width: 3; radius: width / 2; color: Qt.rgba(1, 1, 1, 0.35); y: 12 + (parent.height - 24 - height) * (fl.contentY / Math.max(1, fl.contentHeight - fl.height)); height: Math.max(26, (parent.height - 24) * fl.height / Math.max(1, fl.contentHeight)) }
        }

        // ── in basso a sinistra: come va, e cosa si può fare ──
        Column {
            x: 48; anchors.bottom: parent.bottom; anchors.bottomMargin: up.inviaggio ? 74 : 34; spacing: 16
            width: up.inviaggio || up.arrivo ? parent.width * 0.36 : Math.min(320, parent.width * 0.30)
            Text {
                horizontalAlignment: Text.AlignLeft; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 5; elide: Text.ElideRight
                visible: text !== ""
                text: up.working ? (Tr.t(up.job.testo || "") || Tr.t("Aspetto la tua password…"))
                    : up.recente || up.arrivo ? Tr.t(up.job.testo || "")
                    : up.available ? Tr.t("Hai Orbita %1", up.info.installata || "")
                    : up.checking ? Tr.t("Controllo se c'è una versione nuova…")
                    : up.info.stato === "aggiornato" ? Tr.t("Hai già l'ultima versione.")
                    : up.info.stato === "firma" ? Tr.t("Ho trovato un aggiornamento con la firma sbagliata: non lo installo.")
                    : Tr.t("Non trovo il server degli aggiornamenti. Deve essere acceso e sulla stessa rete di questo computer.")
                color: "white"; font.family: Theme.fontUi; font.pixelSize: up.working || up.arrivo ? 22 : 17; font.weight: Font.DemiBold; lineHeight: 1.08
                style: Text.Raised; styleColor: Qt.rgba(0.02, 0.06, 0.22, 0.35)
            }
            Text { visible: up.inviaggio; topPadding: -10; text: Tr.t("Non spegnere il computer"); color: "#C3D2F2"; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
            Rectangle {
                id: goBtn
                visible: up.available && !up.working && !up.arrivo
                width: goT.implicitWidth + 56; height: 54; radius: height / 2; color: goMa.containsMouse ? "#FFFFFF" : "#F1F6FF"
                scale: goMa.pressed ? Theme.premuto : 1; Behavior on scale { NumberAnimation { duration: Theme.breve } }
                Text { id: goT; anchors.centerIn: parent; text: Tr.t("Aggiorna adesso"); color: "#0B2A7A"; font.family: Theme.fontUi; font.pixelSize: Theme.tCapo; font.weight: Font.Bold }
                MouseArea { id: goMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: up.go("installa") }
            }
            Row {
                visible: !up.working && !up.inviaggio; spacing: 8
                Velo { text: Tr.t("Controlla di nuovo"); enabled: !up.checking; onClicked: up.check() }
                Velo { visible: (up.info.precedente || "") !== ""; property bool ask: false; text: ask ? Tr.t("Sì, torna indietro") : Tr.t("Torna a %1", up.info.precedente); pericolo: ask
                       onClicked: { if (ask) up.go("indietro"); ask = !ask; } }
            }
        }
    }
    component Velo: Rectangle {
        id: ve
        property string text
        property bool pericolo: false
        signal clicked()
        width: veT.implicitWidth + 28; height: 36; radius: height / 2; opacity: enabled ? 1 : 0.5
        color: pericolo ? "#E0463A" : Qt.rgba(0.03, 0.07, 0.25, veMa.containsMouse ? 0.62 : 0.42); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.22)
        Text { id: veT; anchors.centerIn: parent; text: ve.text; color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
        MouseArea { id: veMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ve.clicked() }
    }
}
