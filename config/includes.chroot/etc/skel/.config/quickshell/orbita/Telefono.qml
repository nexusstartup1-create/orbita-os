import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io

// Il telefono collegato: si inquadra il codice e foto, file e testi passano nei due sensi (orbita-telefono).
// Il servizio vive con la scrivania, e solo se qui è acceso.
Sheet {
    id: tel
    which: "telefono"
    title: Tr.t("Telefono")
    icon: "orbita-telefono"
    sub: !acceso ? Tr.t("Foto, file e testi, senza cavo e senza account")
       : occupato ? Tr.t("Non parte: la porta è già usata da un altro programma.")
       : !st.indirizzo ? Tr.t("Collega il computer al Wi-Fi o al cavo di rete.")
       : st.fuori ? Tr.t("In pausa: su questa rete non l'hai mai usato")
       : vicini.length ? Tr.t("%1 è collegato", vicini[0].nome)
       : st.telefoni.length ? Tr.t("Apri la pagina di Orbita sul telefono") : Tr.t("Inquadra il codice con la fotocamera del telefono")

    property bool acceso: false
    property bool occupato: false
    property bool altro: false              // mostra il codice anche se un telefono c'è già
    property var st: ({ indirizzo: "", qr: [], telefoni: [], cose: [] })
    property var attesa: []                 // comandi dati prima che il servizio fosse pronto
    property var arrivi: []
    property string cartella: ""
    property bool pronto: false
    readonly property var vicini: st.telefoni.filter(t => t.vicino)
    readonly property bool codice: acceso && st.qr.length > 0 && (st.telefoni.length === 0 || altro)
    readonly property string segno: Quickshell.env("HOME") + "/.config/orbita/telefono-acceso"

    onVisibleChanged: { if (!visible) altro = false; if (pronto) di({ aperto: visible }); }
    function di(c) { if (servizio.running && pronto) servizio.write(JSON.stringify(c) + "\n"); else attesa = attesa.concat([c]); }
    function manda(percorsi) { di({ manda: percorsi }); shell.openSheet("telefono"); }
    function accendi() { if (!porta.running) porta.running = true; }
    function spegni() { acceso = false; pronto = false; st = { indirizzo: "", qr: [], telefoni: [], cose: [] }; Quickshell.execDetached(["rm", "-f", segno]); }
    function peso(n) { return n < 1e6 ? Math.max(1, Math.round(n / 1e3)) + " KB" : n < 1e9 ? (n / 1e6).toFixed(1) + " MB" : (n / 1e9).toFixed(2) + " GB"; }
    function avviso(titolo, testo) { Quickshell.execDetached(["notify-send", "-a", Tr.t("Telefono"), "-i", "orbita-telefono", "--", titolo, testo]); }

    Process { running: true; command: ["test", "-e", tel.segno]; onExited: c => { if (c === 0) tel.acceso = true; } }
    // la prima volta si apre il passaggio nel firewall, solo per la rete di casa: serve la password
    Process {
        id: porta
        command: ["sh", "-c", "[ -e /etc/orbita/telefono ] || exec pkexec /usr/local/sbin/orbita-telefono-root"]
        onExited: c => { if (c === 0) { tel.occupato = false; tel.acceso = true; Quickshell.execDetached(["sh", "-c", 'mkdir -p "${1%/*}" && : > "$1"', "sh", tel.segno]); } tel.shell.openSheet("telefono"); }
    }
    Process {
        id: servizio
        running: tel.acceso && !riprova.running
        command: ["orbita-telefono", "servi"]
        stdinEnabled: true
        stdout: SplitParser {
            onRead: riga => {
                let e; try { e = JSON.parse(riga); } catch (x) { return; }
                if (e.ev === "stato") {
                    tel.st = e; tel.occupato = false; if (!tel.pronto) { tel.pronto = true; if (tel.visible) tel.di({ aperto: true }); }
                    if (tel.attesa.length) { const a = tel.attesa; tel.attesa = []; a.forEach(c => tel.di(c)); }
                } else if (e.ev === "collegato") { tel.altro = false; if (!tel.visible) tel.avviso(Tr.t("%1 è collegato", e.nome), Tr.t("Ora può scambiare file con questo computer.")); }
                else if (e.ev === "arrivato") { tel.arrivi = tel.arrivi.concat([e.nome]); tel.cartella = e.cartella; raccolta.restart(); }
                else if (e.ev === "testo") { Quickshell.execDetached(["wl-copy", "--", e.testo]); tel.avviso(Tr.t("Testo dal telefono, già negli appunti"), e.testo.substring(0, 140)); }
                else if (e.ev === "occupato") tel.occupato = true;
            }
        }
        onExited: { tel.pronto = false; if (tel.acceso) riprova.start(); }
    }
    Timer { id: riprova; interval: 4000 }
    // venti foto fanno un avviso solo
    Timer {
        id: raccolta
        interval: 1500
        onTriggered: {
            const n = tel.arrivi.length, uno = tel.arrivi[0]; tel.arrivi = [];
            Quickshell.execDetached(["sh", "-c", '[ "$(notify-send -a "$1" -i orbita-telefono -A apri="$2" -- "$3" "$4")" = apri ] && exec orbita-file "$5"', "sh",
                Tr.t("Telefono"), Tr.t("Apri"), n === 1 ? Tr.t("È arrivato un file dal telefono") : Tr.t("Sono arrivati %1 file dal telefono", n), n === 1 ? uno : Tr.t("Sono in Scaricati, nella cartella «Dal telefono»."), tel.cartella]);
        }
    }

    component Testo: Text { horizontalAlignment: Text.AlignLeft; width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.15; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }

    // ── spento ──
    Column {
        visible: !tel.acceso
        width: parent.width; spacing: 14
        Cosa { anchors.horizontalCenter: parent.horizontalCenter; nome: "telefono"; size: 150 }
        Testo { text: Tr.t("Inquadri un codice e il telefono apre una pagina di questo computer: niente app da installare. Funziona con iPhone e Android, quando sono sulla stessa rete.") }
        Testo { color: Theme.inkMuted; font.pixelSize: Theme.tVoce; text: Tr.t("La prima volta serve la password, per lasciar passare il telefono nel firewall.") }
        Btn { text: Tr.t("Accendi"); main: true; enabled: !porta.running; onClicked: tel.accendi() }
    }
    // ── codice da inquadrare ──
    Column {
        visible: tel.codice
        width: parent.width; spacing: 12
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 232; height: 232; radius: Theme.rXl; color: "white"; border.width: 1; border.color: Theme.line
            Canvas {
                id: tela
                readonly property var righe: tel.st.qr
                readonly property int n: righe.length || 1
                readonly property int lato: Math.floor(196 / n)
                anchors.centerIn: parent
                width: lato * n; height: width
                onRigheChanged: requestPaint()
                onPaint: {
                    const c = getContext("2d"); c.fillStyle = "white"; c.fillRect(0, 0, width, height); c.fillStyle = "#14286A";
                    for (let r = 0; r < righe.length; r++) for (let k = 0; k < righe.length; k++) if (righe[r][k] === "1") c.fillRect(k * lato, r * lato, lato, lato);
                }
            }
        }
        Testo { horizontalAlignment: Text.AlignHCenter; color: Theme.inkMuted; font.pixelSize: Theme.tVoce; text: Tr.t("Il codice vale per un telefono solo, poi cambia.") }
    }
    // ── telefoni ──
    Column {
        visible: tel.acceso && tel.st.telefoni.length > 0 && !tel.altro
        width: parent.width; spacing: 8
        Repeater {
            model: tel.st.telefoni
            Rectangle {
                id: uno
                required property var modelData
                width: parent.width; height: 56; radius: Theme.rL; color: Theme.alpha(Theme.space950, 0.7); border.width: 1; border.color: Theme.line
                Cosa { x: 10; anchors.verticalCenter: parent.verticalCenter; nome: "telefono"; size: 38; spento: !uno.modelData.vicino }
                Column {
                    x: 58; width: parent.width - 180; anchors.verticalCenter: parent.verticalCenter
                    Text { width: parent.width; elide: Text.ElideRight; text: uno.modelData.nome; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.DemiBold }
                    Text { text: (uno.modelData.vicino ? Tr.t("Collegato") : Tr.t("Pagina chiusa")) + (uno.modelData.avvisi ? " · " + Tr.t("Avvisi attivi") : ""); color: uno.modelData.vicino ? Theme.success : Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
                }
                Btn { anchors.right: parent.right; anchors.rightMargin: 11; anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Dimentica"); onClicked: tel.di({ dimentica: uno.modelData.id }) }
            }
        }
        // ── manda ──
        Rectangle {
            width: parent.width; height: 84; radius: Theme.rL
            color: cade.containsDrag ? Theme.alpha(Theme.accent, 0.16) : Theme.alpha(Theme.space950, 0.7)
            border.width: cade.containsDrag ? 2 : 1; border.color: cade.containsDrag ? Theme.accent : Theme.line
            Text { anchors.centerIn: parent; width: parent.width - 36; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Tr.t("Trascina qui i file da mandare. Oppure in File: tasto destro, Manda al telefono."); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce }
            DropArea { id: cade; anchors.fill: parent; onDropped: d => { const p = (d.urls || []).map(u => decodeURIComponent(String(u).replace(/^file:\/\//, ""))).filter(u => u[0] === "/"); if (p.length) tel.di({ manda: p }); d.accept(Qt.CopyAction); } }
        }
        Rectangle {
            width: parent.width; height: 42; radius: height / 2
            color: Theme.alpha(Theme.space950, 0.8); border.width: 1; border.color: scrivi.activeFocus ? Theme.accent : Theme.line
            TextField {
                id: scrivi
                x: 12; width: parent.width - 60; anchors.verticalCenter: parent.verticalCenter
                placeholderText: Tr.t("Manda un testo o un link"); placeholderTextColor: Theme.inkSubtle
                color: Theme.ink; background: null; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto
                Keys.onEscapePressed: tel.shell.closeAll()
                onAccepted: { if (text.trim()) tel.di({ testo: text }); text = ""; }
            }
            Rectangle {
                anchors.right: parent.right; anchors.rightMargin: 5; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; radius: height / 2
                color: scrivi.text.trim() ? Theme.accent : Theme.scnt
                Glyph { anchors.centerIn: parent; path: Icons.arrow; size: 16; color: scrivi.text.trim() ? "white" : Theme.inkSubtle }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: scrivi.accepted() }
            }
        }
        ListView {
            visible: count > 0
            width: parent.width; height: Math.min(contentHeight, 46 * 4); clip: true; boundsBehavior: Flickable.StopAtBounds
            model: tel.st.cose.slice().reverse()
            delegate: Item {
                id: cosa
                required property var modelData
                width: ListView.view.width; height: 46
                Glyph { x: 4; anchors.verticalCenter: parent.verticalCenter; path: cosa.modelData.preso ? Icons.check : cosa.modelData.nome ? Icons.doc : Icons.keys; size: 18; color: cosa.modelData.preso ? Theme.success : Theme.accent }
                Text { x: 34; width: parent.width - 150; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideMiddle; maximumLineCount: 1; textFormat: Text.PlainText; text: (cosa.modelData.nome || cosa.modelData.testo).replace(/\n/g, " "); color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto }
                Text { anchors.right: via.left; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; text: cosa.modelData.preso ? Tr.t("Scaricato") : cosa.modelData.nome ? tel.peso(cosa.modelData.peso) : ""; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota }
                Rectangle {
                    id: via
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 30; radius: height / 2; color: viaMa.containsMouse ? Theme.surface700 : "transparent"
                    Glyph { anchors.centerIn: parent; path: Icons.close; size: 14; color: Theme.inkMuted }
                    MouseArea { id: viaMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tel.di({ togli: cosa.modelData.id }) }
                }
            }
        }
    }
    Row {
        visible: tel.acceso
        spacing: 8
        Btn { visible: tel.st.telefoni.length > 0; text: tel.altro ? Tr.t("Indietro") : Tr.t("Collega un altro telefono"); onClicked: tel.altro = !tel.altro }
        Btn { visible: tel.st.fuori === true && !tel.altro; text: Tr.t("Usa anche su questa rete"); onClicked: tel.di({ fidati: 1 }) }
        Btn { text: Tr.t("Spegni"); onClicked: tel.spegni() }
    }
}
