import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Configurazione iniziale. Prima solo un saluto a tutto schermo, che cambia lingua da solo sopra l'orizzonte di Orbita;
// poi una scheda con una domanda per volta: lingua · tastiera · rete · nome · aspetto · pronto. Ogni scelta si vede subito.
// Parte al primo accesso (manca ~/.config/orbita/configurato) e si riapre da Impostazioni rapide → Personalizza.
PanelWindow {
    id: ob
    required property var shell
    property bool pronta: false      // finché la finestra prende le misure niente animazioni: il pianeta è già al suo posto
    Timer { interval: 300; running: ob.height > 100 && !ob.pronta; onTriggered: ob.pronta = true }

    visible: shell.onboardingOpen
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "orbita-onboarding"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    // sui Mac con chip Apple il sistema arriva già pronto e senza password: si sceglie qui (vedi orbita-primo-avvio)
    property bool senzaPassword: false
    readonly property var steps: ["ciao", "lingua", "tastiera", "wifi", "nome", "lavoro"].concat(senzaPassword ? ["password"] : [], ["aspetto", "fine"])
    property int step: 0
    property int dir: 1
    readonly property string cur: steps[step]
    readonly property bool scheda: cur !== "ciao" && cur !== "fine"
    readonly property bool rete: wifiState === "ok" || wifiState === "wired"
    property bool chiude: false
    function vai(n) { if (n < 0 || n >= steps.length || n === step) return; dir = n > step ? 1 : -1; step = n; }
    // Invio in un campo arriva due volte, dal campo e dalla scheda: vale una volta sola
    property real ultimoInvio: 0
    function doppio() { const o = Date.now(), d = o - ultimoInvio < 80; ultimoInvio = o; return d; }
    function next() {
        if (doppio()) return;
        if (cur === "nome" && nome.trim() !== "") { saveValue("nome", nome.trim()); shell.displayName = nome.trim(); }
        if (cur === "lavoro" && lavoro !== "" && (lavoro !== "altro" || altroLavoro.trim() !== "")) saveValue("mestiere", lavoro === "altro" ? "altro:" + altroLavoro.trim() : lavoro);
        if (cur === "password") { mettiPassword(); return; }
        if (step < steps.length - 1) vai(step + 1); else finish();
    }
    function back() { if (!salvaPw.running) vai(step - 1); }
    property string pw: ""
    property string pw2: ""
    property string pwErrore: ""
    function mettiPassword() {
        if (salvaPw.running || pwFatta) { if (pwFatta) vai(step + 1); return; }
        if (Array.from(pw).length < 6) pwErrore = Tr.t("Almeno 6 caratteri.");
        else if (pw !== pw2) pwErrore = Tr.t("Le due password nuove sono diverse");
        else { pwErrore = ""; salvaPw.running = true; }
    }
    property bool pwFatta: false
    Process {       // la password passa dallo stdin: non si vede nell'elenco dei processi
        id: salvaPw
        command: ["sudo", "-n", "/usr/local/sbin/orbita-primo-avvio"]
        stdinEnabled: true
        onStarted: { write(ob.pw + "\n" + ob.nome.trim() + "\n"); stdinEnabled = false; }
        onExited: code => {
            stdinEnabled = true;
            if (code === 0) { ob.pwFatta = true; ob.pw = ""; ob.pw2 = ""; ob.shell.senzaPassword = false; ob.vai(ob.step + 1); }
            else ob.pwErrore = Tr.t("La password non è cambiata.");
        }
    }
    function finish() { if (!chiude) { chiude = true; saluta.start(); } }
    SequentialAnimation {
        id: saluta
        NumberAnimation { target: tutto; property: "opacity"; to: 0; duration: 650; easing.type: Easing.InCubic }
        ScriptAction { script: {
            Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.config/orbita\" && touch \"$HOME/.config/orbita/configurato\""]);
            ob.step = 0;
            ob.shell.onboardingOpen = false;      // per ultima: chiude e toglie dalla memoria questa finestra
        } }
    }
    onVisibleChanged: if (visible) begin()
    Component.onCompleted: if (visible) begin()
    function begin() { senzaPassword = shell.senzaPassword; step = Number(Quickshell.env("ORBITA_SETUP_DEMO") || 0); nome = shell.displayName; chiude = false; tutto.opacity = 1; }
    function saveValue(file, value) {
        Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.config/orbita\" && printf '%s\\n' \"$2\" > \"$HOME/.config/orbita/$1\"", "sh", file, value]);
    }
    property string nome: ""
    // ── il lavoro ── Astro ci regola tono, esempi e priorità. Gli stessi nomi stanno in astro/mestiere.py
    property string lavoro: ""
    property string altroLavoro: ""
    readonly property var lavori: [["imprenditore", "razzo", Tr.t("Imprenditore")], ["professionista", "borsa", Tr.t("Libero professionista")], ["ufficio", "u-scrivi", Tr.t("Lavoro in ufficio")], ["vendite", "u-presenta", Tr.t("Vendite e marketing")], ["studente", "taccuino", Tr.t("Studente")], ["insegnante", "mente", Tr.t("Insegnante")],
        ["sviluppatore", "chip", Tr.t("Sviluppatore")], ["creativo", "tavolozza", Tr.t("Designer o creativo")], ["sanita", "scudo", Tr.t("Medico o sanità")], ["negozio", "cassa", Tr.t("Artigiano o negozio")], ["casa", "casa", Tr.t("Uso personale")], ["altro", "stella-celeste", Tr.t("Altro")]]
    readonly property string segretario: ({ imprenditore: Tr.t("Ti ricorda clienti e scadenze, confronta preventivi, prepara conti e offerte."), professionista: Tr.t("Tiene appuntamenti, pratiche e fatture, e scrive lettere formali."), ufficio: Tr.t("Prepara email, verbali, relazioni e tabelle pronte da mandare."), vendite: Tr.t("Ti ricorda chi richiamare e prepara offerte, presentazioni e testi."),
        studente: Tr.t("Spiega, fa riassunti e domande di ripasso, e ricorda gli esami."), insegnante: Tr.t("Prepara lezioni, verifiche e schede, e ricorda riunioni e scrutini."), sviluppatore: Tr.t("Parla da collega: risposte brevi, comandi esatti, i tuoi progetti."), creativo: Tr.t("Porta idee, testi e più strade diverse, e tiene le consegne."),
        sanita: Tr.t("Tiene turni e appuntamenti e aiuta con relazioni e ricerche."), negozio: Tr.t("Segue ordini, fornitori, preventivi e incassi, con conti chiari."), casa: Tr.t("Aiuta con famiglia, spese, viaggi e documenti."), altro: Tr.t("Scrivi che cosa fai: Astro si regola da solo.") })[lavoro] || Tr.t("Puoi saltarlo, o cambiarlo quando vuoi nelle Impostazioni.")
    readonly property real u: Math.max(0.68, Math.min(1.25, height / 1080))
    // dove stanno le cose sullo schermo (per le prove): qs ipc call orbita stato
    readonly property var mappa: ({ passo: cur, avanti: [scheda ? carta.x + carta.width - 90 : width / 2, scheda ? carta.y + carta.height - 50 : iniziaBtn.y + 28], indietro: [carta.x + 80, carta.y + carta.height - 50], lavoro: cur === "lavoro" ? [griglia.mapToItem(null, 90, 23).x, griglia.mapToItem(null, 90, 23).y] : [0, 0] })
    onMappaChanged: shell.setupMap = mappa

    // ── lingue ──
    readonly property string cerca: cercaLingua.text.trim().toLowerCase()
    readonly property var lingue: {
        const pulisci = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), q = pulisci(cerca);
        const L = Tr.elenco.filter(l => q === "" || pulisci(l[1]).indexOf(q) >= 0 || (l[6] || "").toLowerCase().indexOf(q) >= 0 || (l[7] || "").toLowerCase().indexOf(q) >= 0 || l[0] === q);
        return L.filter(l => l[5] > 0).concat(L.filter(l => !l[5]));      // prima quelle tradotte
    }
    // ── tastiere ── quella della lingua per prima, poi le più comuni
    readonly property var layouts: [["us", "", "English (US)"], ["it", "", "Italiano"], ["it", "mac", "Italiano (Mac)"], ["gb", "", "English (UK)"], ["fr", "", "Français"], ["de", "", "Deutsch"], ["es", "", "Español"], ["latam", "", "Español (Latinoamérica)"], ["pt", "", "Português"], ["br", "", "Português (Brasil)"], ["ch", "", "Schweiz · Suisse"], ["nl", "", "Nederlands"], ["be", "", "België · Belgique"],
        ["se", "", "Svenska"], ["dk", "", "Dansk"], ["no", "", "Norsk"], ["fi", "", "Suomi"], ["pl", "", "Polski"], ["cz", "", "Čeština"], ["sk", "", "Slovenčina"], ["hu", "", "Magyar"], ["ro", "", "Română"], ["al", "", "Shqip"], ["hr", "", "Hrvatski"], ["si", "", "Slovenščina"], ["tr", "", "Türkçe"], ["gr", "", "Ελληνικά"], ["ru", "", "Русский"], ["ua", "", "Українська"], ["bg", "", "Български"], ["rs", "", "Српски"],
        ["ara", "", "العربية"], ["il", "", "עברית"], ["ir", "", "فارسی"], ["in", "", "हिन्दी"], ["bd", "", "বাংলা"], ["th", "", "ไทย"], ["vn", "", "Tiếng Việt"], ["jp", "", "日本語"], ["kr", "", "한국어"], ["cn", "", "中文"]]
    property string tasti: ""          // "it," · "it,mac"
    readonly property var tastiere: { const v = Tr.voce, m = layouts.filter(l => l[0] === v[3]); return (m.length ? m : [[v[3], v[4], v[1]]]).concat(layouts.filter(l => l[0] !== v[3])); }
    readonly property bool latina: ["ru", "ua", "bg", "rs", "gr", "ara", "il", "ir", "pk", "in", "bd", "np", "lk", "th", "la", "kh", "mm", "jp", "kr", "cn", "am", "ge", "by", "mk", "mn", "kz", "kg", "tj", "et", "af"].indexOf(tasti.split(",")[0]) < 0
    function mettiTasti(l) {
        tasti = l[0] + "," + l[1]; Tr.tasti = l[0]; saveValue("tastiera", tasti);
        // con alfabeti diversi dal nostro resta anche la tastiera americana (vedi orbita-lingua)
        Quickshell.execDetached(["orbita-lingua", "tasti", l[0], l[1]]);
    }

    // ── Wi-Fi ──
    property var networks: []
    property string wifiState: ""        // "", "scanning", "connecting", "ok", "error", "wired"
    property string wifiPick: ""
    Process {
        id: scan
        command: ["sh", "-c", "LC_ALL=C nmcli -t -f TYPE,STATE dev 2>/dev/null | grep -q '^ethernet:connected' && echo WIRED; LC_ALL=C nmcli -t -f IN-USE,SIGNAL,SECURITY,SSID dev wifi list --rescan yes 2>/dev/null"]
        stdout: StdioCollector {
            onStreamFinished: {
                const out = [], seen = {};
                let wired = false;
                for (const line of this.text.split("\n")) {
                    if (line === "WIRED") { wired = true; continue; }
                    const m = line.match(/^([* ]?):(\d*):([^:]*):(.+)$/); if (!m) continue;
                    const ssid = m[4].replace(/\\(.)/g, "$1"); if (seen[ssid]) continue;
                    seen[ssid] = true;
                    out.push({ ssid: ssid, signal: Number(m[2]) || 0, secure: m[3] !== "" && m[3] !== "--", active: m[1] === "*" });
                }
                out.sort((a, b) => (b.active - a.active) || (b.signal - a.signal));
                ob.networks = out.slice(0, 12);
                ob.wifiState = wired ? "wired" : out.some(n => n.active) ? "ok" : "";
            }
        }
    }
    Process {
        id: connect
        property string ssid: ""
        property string pass: ""
        command: pass === "" ? ["nmcli", "dev", "wifi", "connect", ssid] : ["nmcli", "dev", "wifi", "connect", ssid, "password", pass]
        onExited: code => { ob.wifiState = code === 0 ? "ok" : "error"; if (code === 0) { ob.wifiPick = ""; scan.running = true; } }
    }
    function collega(ssid, pass) { wifiPick = ssid; wifiState = "connecting"; connect.ssid = ssid; connect.pass = pass; connect.running = true; }
    onCurChanged: {
        if (cur === "wifi" && !scan.running) { wifiState = "scanning"; scan.running = true; }
        if (cur === "lingua") Qt.callLater(() => { const i = lingue.findIndex(l => l[0] === Tr.codice); if (i > 0) listaLingue.positionViewAtIndex(i, ListView.Center); });
        if (cur === "tastiera" && tasti === "") tasti = Tr.voce[3] + "," + Tr.voce[4];
        fuoco.forceActiveFocus();
        if (cur === "lavoro") fuoco.forceActiveFocus();
        if (cur === "nome") Qt.callLater(() => campoNome.focusInput());
        else if (cur === "password") Qt.callLater(() => campoPw.focusInput());
    }

    Item {
        id: tutto
        anchors.fill: parent
        FocusScope {
            id: tastiera
            anchors.fill: parent; focus: ob.visible
            Item { id: fuoco; focus: true }      // chi ascolta la tastiera quando non si sta scrivendo
            Keys.onReturnPressed: ob.next()
            Keys.onEnterPressed: ob.next()
            Keys.onEscapePressed: if (ob.step > 0) ob.back()

            // ── cielo e orizzonte di Orbita: scendono quando si entra nella scheda ──
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0; color: Theme.dark ? "#050A1C" : "#DCEBFC"; Behavior on color { ColorAnimation { duration: 700 } } }
                    GradientStop { position: 1; color: Theme.dark ? "#1B4099" : "#9CC3F7"; Behavior on color { ColorAnimation { duration: 700 } } }
                }
            }
            MouseArea { anchors.fill: parent; onClicked: fuoco.forceActiveFocus() }   // niente clic verso ciò che sta sotto
            Stelle { anchors.fill: parent; opacity: Theme.dark ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 700 } } }
            Mondo {      // il pianetino 3D: a ogni passo il camion guida fino alla tappa giusta
                id: mondo
                anchors.fill: parent
                notte: Theme.dark
                raggio: Math.max(760 * ob.u, ob.width * 0.42)
                cima: ob.height * (ob.scheda ? 0.875 : ob.cur === "fine" ? 0.8 : 0.79) + (ob.chiude ? ob.height * 0.4 : 0)
                grandezza: 0.56 * ob.u
                scarto: ob.scheda ? -15 : -13
                angolo: ({ ciao: 0, lingua: 60, tastiera: 120, wifi: 180, nome: 230, lavoro: 270, aspetto: 310, fine: 360 })[ob.cur] ?? 0
                Behavior on cima { enabled: ob.pronta; NumberAnimation { duration: 1100; easing.type: Easing.InOutCubic } }
                Behavior on angolo { NumberAnimation { duration: 2200; easing.type: Easing.InOutCubic } }
            }

            // ── 1 · il saluto ──
            Item {
                anchors.fill: parent
                opacity: ob.cur === "ciao" ? 1 : 0; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 420 } }
                Item {
                    id: saluto
                    readonly property var parole: ["ciao", "hello", "hola", "bonjour", "hallo", "olá", "こんにちは", "merhaba", "привет", "你好", "hej", "नमस्ते", "مرحبا", "안녕하세요", "γειά", "xin chào", "สวัสดี", "habari", "שלום", "cześć"]
                    property int i: 0
                    readonly property bool latina: /^[a-zà-žə ]+$/.test(parole[i])
                    property real svelato: 1
                    anchors.horizontalCenter: parent.horizontalCenter; y: ob.height * 0.14
                    width: scrittaSaluto.implicitWidth + 60; height: 220
                    Item {      // la parola si scrive da un lato all'altro
                        readonly property bool verso: /[\u0590-\u06ff]/.test(saluto.parole[saluto.i])
                        height: parent.height; width: parent.width * saluto.svelato; x: verso ? parent.width - width : 0; clip: true
                        Text {
                            id: scrittaSaluto
                            x: 30 - parent.x; anchors.verticalCenter: parent.verticalCenter
                            text: saluto.parole[saluto.i]; textFormat: Text.PlainText
                            color: Theme.dark ? "white" : "#12245A"
                            font.family: saluto.latina ? "Breip" : Theme.fontUi; font.pixelSize: saluto.latina ? 170 : 118; font.weight: saluto.latina ? Font.Normal : Font.DemiBold
                        }
                    }
                    SequentialAnimation {
                        running: ob.visible && ob.cur === "ciao"; loops: Animation.Infinite
                        NumberAnimation { target: saluto; property: "svelato"; from: 0; to: 1; duration: 900; easing.type: Easing.InOutQuad }
                        PauseAnimation { duration: 1500 }
                        NumberAnimation { target: saluto; property: "opacity"; to: 0; duration: 380 }
                        ScriptAction { script: { saluto.svelato = 0; saluto.i = (saluto.i + 1) % saluto.parole.length; saluto.opacity = 1; } }
                    }
                }
                Pulsante {
                    id: iniziaBtn
                    anchors.horizontalCenter: parent.horizontalCenter; y: ob.height * 0.14 + 232
                    text: ""; simbolo: Icons.arrow; width: 84; height: 56
                    onClicked: ob.next()
                }
            }

            // ── ultimo · pronto ──
            Column {
                anchors.horizontalCenter: parent.horizontalCenter; y: ob.height * 0.1; spacing: 14
                opacity: ob.cur === "fine" ? 1 : 0; visible: opacity > 0; width: Math.min(ob.width - 80, 900)
                Behavior on opacity { NumberAnimation { duration: 600 } }
                Scritta { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; text: ob.nome.trim() !== "" ? Tr.t("Benvenuto, %1", ob.nome.trim()) : Tr.t("Benvenuto in Orbita"); font.family: Theme.fontDisplay; font.pixelSize: 60; font.weight: Font.Bold; color: Theme.dark ? "white" : "#12245A" }
                Scritta { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; text: Tr.t("È tutto pronto. Se vuoi cambiare qualcosa, lo trovi in Impostazioni."); font.pixelSize: 19; color: Theme.dark ? "#C9D8F5" : "#4B5F8C" }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter; topPadding: 18; spacing: 12
                    Repeater {
                        model: [["Super", Tr.t("App e ricerca")], ["Super + N", Tr.t("Impostazioni rapide")], ["Super + Shift + V", Tr.t("Cose copiate")]]
                        Rectangle {
                            id: gesto
                            required property var modelData
                            width: Math.max(190, gt.implicitWidth + 36); height: 84; radius: 22; color: Theme.alpha(Theme.space950, Theme.dark ? 0.55 : 0.7)
                            Column { anchors.centerIn: parent; spacing: 7
                                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: kt.implicitWidth + 22; height: 30; radius: 9; color: Theme.space950; border.width: 1; border.color: Theme.line; Scritta { id: kt; anchors.centerIn: parent; text: gesto.modelData[0]; font.pixelSize: 13; font.weight: Font.Bold } }
                                Scritta { id: gt; anchors.horizontalCenter: parent.horizontalCenter; text: gesto.modelData[1]; font.pixelSize: 13; color: Theme.inkMuted } }
                        }
                    }
                }
                Item { width: 1; height: 16 }
                Pulsante { anchors.horizontalCenter: parent.horizontalCenter; text: Tr.t("Inizia a usare Orbita"); onClicked: ob.finish() }
            }

            // ── la scheda ──
            Rectangle {
                id: carta
                anchors.horizontalCenter: parent.horizontalCenter
                y: Math.max(24, (ob.height * 0.83 - height) / 2) + (ob.scheda ? 0 : 60)
                Behavior on y { enabled: ob.pronta; NumberAnimation { duration: 520; easing.type: Easing.OutCubic } }
                width: 820; height: Math.min(660, Math.max(590, ob.height * 0.7), ob.height - 60); radius: 34
                color: Theme.dark ? Qt.rgba(0.09, 0.11, 0.16, 0.97) : Qt.rgba(1, 1, 1, 0.97)
                border.width: 1; border.color: Theme.dark ? Qt.rgba(1, 1, 1, 0.1) : Qt.rgba(1, 1, 1, 0.9)
                opacity: ob.scheda ? 1 : 0; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 360 } }
                layer.enabled: true
                layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#0A1B45"; shadowOpacity: 0.22; shadowBlur: 1; shadowVerticalOffset: 18 }

                Item {
                    id: slide
                    width: parent.width; height: parent.height - 92
                    Connections { target: ob; function onStepChanged() { if (ob.scheda) slideIn.restart(); } }
                    ParallelAnimation {
                        id: slideIn
                        NumberAnimation { target: slide; property: "x"; from: 46 * ob.dir * (Tr.destra ? -1 : 1); to: 0; duration: 420; easing.type: Easing.OutCubic }
                        NumberAnimation { target: slide; property: "opacity"; from: 0; to: 1; duration: 300 }
                    }
                    // simbolo, domanda e una riga di spiegazione, al centro
                    Column {
                        id: testa
                        y: 22; width: parent.width - 120; anchors.horizontalCenter: parent.horizontalCenter; spacing: 8
                        Item {       // l'oggetto 3D del passo: salta su quando si arriva
                            width: 116; height: 104; anchors.horizontalCenter: parent.horizontalCenter
                            Image {
                                id: oggetto
                                width: 124; height: 124; anchors.horizontalCenter: parent.horizontalCenter; y: -14
                                source: { const n = ({ lingua: "globo", tastiera: "tastiera", wifi: "wifi", nome: "persona", lavoro: "borsa", password: "lucchetto", aspetto: "rullo" })[ob.cur]; return n ? "file:///usr/lib/orbita/app/ui/3d/" + n + ".png" : ""; }
                                sourceSize: Qt.size(256, 256); fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true
                                onSourceChanged: salto.restart()
                                SequentialAnimation {
                                    id: salto
                                    ParallelAnimation {
                                        NumberAnimation { target: oggetto; property: "scale"; from: 0.4; to: 1; duration: 520; easing.type: Easing.OutBack; easing.overshoot: 2.2 }
                                        NumberAnimation { target: oggetto; property: "rotation"; from: -16 * ob.dir; to: 0; duration: 620; easing.type: Easing.OutBack }
                                    }
                                }
                            }
                        }
                        Item { width: 1; height: 4 }
                        Scritta {
                            width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; maximumLineCount: 2; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 22
                            text: ({ lingua: Tr.t("Scegli la lingua"), tastiera: Tr.t("Scegli la tastiera"), wifi: Tr.t("Connettiti a Internet"), nome: Tr.t("Come ti chiami?"), lavoro: Tr.t("Che lavoro fai?"), password: Tr.t("Scegli una password"), aspetto: Tr.t("Scegli il tuo stile") })[ob.cur] || ""
                            font.family: Theme.fontDisplay; font.pixelSize: 32; font.weight: Font.Bold
                        }
                        Scritta {
                            width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; color: Theme.inkMuted; font.pixelSize: 15
                            text: ({ lingua: Tr.t("Orbita la usa subito, dappertutto."), tastiera: ob.latina ? Tr.t("Scrivi qualcosa per controllare che i tasti siano giusti.") : Tr.t("I due tasti Maiusc insieme passano da un alfabeto all'altro."),
                                     wifi: ob.wifiState === "wired" ? Tr.t("Sei collegato col cavo: sei già online") : Tr.t("Scegli la tua rete. Se sei collegato col cavo puoi andare avanti."),
                                     nome: Tr.t("Lo vedrai sulla schermata di blocco e nei saluti."), lavoro: Tr.t("Astro, il tuo assistente, si regola su di te."), password: Tr.t("Serve per entrare e per installare i programmi."), aspetto: Tr.t("Cambia tutto davanti ai tuoi occhi.") })[ob.cur] || ""
                        }
                    }
                    Item {
                        id: corpo
                        anchors.top: testa.bottom; anchors.topMargin: 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 14
                        width: 480; anchors.horizontalCenter: parent.horizontalCenter

                        // lingua
                        Item {
                            anchors.fill: parent; visible: ob.cur === "lingua"
                            Campo { id: cercaLingua; width: parent.width; height: 42; simbolo: Icons.search; placeholder: Tr.t("Cerca") }
                            Lista {
                                id: listaLingue
                                anchors.top: cercaLingua.bottom; anchors.topMargin: 10; anchors.bottom: parent.bottom; width: parent.width
                                model: ob.lingue
                                delegate: Riga {
                                    required property var modelData
                                    testo: modelData[1]; nota: modelData[5] === 2 ? (modelData[6] || "") : modelData[5] === 1 ? modelData[6] + " · partly in English" : "Interface in English"
                                    scelta: Tr.codice === modelData[0]
                                    onTocca: { Tr.scegli(modelData[0], true); ob.tasti = modelData[3] + "," + modelData[4]; Tr.tasti = modelData[3]; }
                                }
                            }
                        }
                        // tastiera
                        Item {
                            anchors.fill: parent; visible: ob.cur === "tastiera"
                            Lista {
                                id: listaTasti
                                anchors.top: parent.top; anchors.bottom: prova.top; anchors.bottomMargin: 12; width: parent.width
                                model: ob.tastiere
                                delegate: Riga { required property var modelData; testo: modelData[2]; nota: modelData[0].toUpperCase(); scelta: ob.tasti === modelData[0] + "," + modelData[1]; onTocca: { ob.mettiTasti(modelData); prova.focusInput(); } }
                            }
                            Campo { id: prova; anchors.bottom: parent.bottom; width: parent.width; simbolo: Icons.pencil; placeholder: Tr.t("Prova qui"); onAccepted: ob.next() }
                        }
                        // rete
                        Item {
                            anchors.fill: parent; visible: ob.cur === "wifi"
                            Lista {
                                anchors.fill: parent; visible: ob.networks.length > 0
                                model: ob.networks
                                delegate: Riga {
                                    id: rt
                                    required property var modelData
                                    readonly property bool aperta: ob.wifiPick === modelData.ssid && modelData.secure && !modelData.active
                                    readonly property bool prova: aperta && ob.wifiState === "connecting"
                                    height: aperta ? 112 : 48
                                    testo: modelData.ssid; scelta: modelData.active; segnale: modelData.signal / 100
                                    nota: ob.wifiState === "connecting" && ob.wifiPick === modelData.ssid ? Tr.t("Mi collego…") : aperta && ob.wifiState === "error" ? Tr.t("Password errata, riprova") : modelData.active ? Tr.t("Connessa") : ""
                                    chiusa: modelData.secure
                                    onTocca: { if (modelData.active) return; if (!modelData.secure) ob.collega(modelData.ssid, ""); else { ob.wifiPick = modelData.ssid; if (ob.wifiState === "error") ob.wifiState = ""; Qt.callLater(() => pwd.focusInput()); } }
                                    Row {
                                        visible: rt.aperta; x: 12; y: 54; spacing: 8
                                        Campo { id: pwd; width: rt.width - 24 - 8 - unisci.width; height: 44; simbolo: Icons.lock; placeholder: "Password"; secret: true; onAccepted: ob.collega(rt.modelData.ssid, text) }
                                        Pulsante { id: unisci; height: 44; text: Tr.t("Connetti"); enabled: pwd.text.length >= 8 && !rt.prova; onClicked: ob.collega(rt.modelData.ssid, pwd.text) }
                                    }
                                }
                            }
                            Column {
                                visible: ob.networks.length === 0; anchors.centerIn: parent; spacing: 16; width: parent.width
                                Item {      // l'onda che cerca
                                    width: 90; height: 90; anchors.horizontalCenter: parent.horizontalCenter
                                    Repeater { model: 3; Rectangle { id: eco; required property int index; anchors.centerIn: parent; width: 90; height: 90; radius: 45; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: ob.wifiState === "scanning"
                                        SequentialAnimation on scale { running: eco.visible && ob.visible; loops: Animation.Infinite; PauseAnimation { duration: eco.index * 500 } NumberAnimation { from: 0.3; to: 1; duration: 1500 } PauseAnimation { duration: (2 - eco.index) * 500 } }
                                        opacity: 1.15 - scale } }
                                    Stato { anchors.centerIn: parent; tipo: "wifi"; livello: ob.rete ? 1 : 0.4; size: 40; color: ob.rete ? Theme.success : Theme.accent }
                                }
                                Scritta { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; color: Theme.inkMuted; font.pixelSize: 15; text: ob.wifiState === "scanning" ? Tr.t("Cerco le reti…") : ob.wifiState === "wired" ? Tr.t("Connesso a Internet") : Tr.t("Nessuna rete Wi-Fi trovata.") }
                            }
                        }
                        // nome
                        Column {
                            visible: ob.cur === "nome"; width: parent.width; spacing: 26; topPadding: 6
                            Item {       // lo stesso oblò della schermata di accesso, con l'iniziale
                                anchors.horizontalCenter: parent.horizontalCenter; width: 136; height: 136
                                Image { anchors.fill: parent; source: "img/mondo/oblo.png"; sourceSize: Qt.size(240, 240); smooth: true; mipmap: true }
                                Scritta { anchors.centerIn: parent; visible: ob.nome.trim() !== ""; text: Array.from(ob.nome.trim() || " ")[0].toUpperCase(); color: "white"; font.family: Theme.fontDisplay; font.pixelSize: 52; font.weight: Font.Bold }
                                Glyph { anchors.centerIn: parent; visible: ob.nome.trim() === ""; path: Icons.user; size: 50; color: "white" }
                            }
                            Campo { id: campoNome; width: 380; height: 54; anchors.horizontalCenter: parent.horizontalCenter; centrato: true; placeholder: Tr.t("Il tuo nome"); text: ob.nome; onTextChanged: if (ob.nome !== text) ob.nome = text; onAccepted: ob.next() }
                        }
                        // lavoro
                        Column {
                            visible: ob.cur === "lavoro"; width: parent.width + 60; x: -30; spacing: 12
                            Grid {
                                id: griglia; columns: 3; rowSpacing: 7; columnSpacing: 7
                                Repeater {
                                    model: ob.lavori
                                    Rectangle {
                                        id: mt
                                        required property var modelData
                                        required property int index
                                        readonly property bool on: ob.lavoro === modelData[0]
                                        width: (griglia.parent.width - 14) / 3; height: 46; radius: 15
                                        color: on ? Theme.pc : mtm.containsMouse ? Theme.surface800 : Theme.alpha(Theme.surface800, 0.45)
                                        border.width: on ? 2 : 0; border.color: Theme.accent
                                        scale: mtm.pressed ? 0.97 : 1; Behavior on scale { NumberAnimation { duration: 90 } }
                                        Item {
                                            anchors.fill: parent; LayoutMirroring.enabled: Tr.destra; LayoutMirroring.childrenInherit: true
                                            Image { id: mti; anchors.left: parent.left; anchors.leftMargin: 9; anchors.verticalCenter: parent.verticalCenter; width: 32; height: 32; source: "file:///usr/lib/orbita/app/ui/3d/" + mt.modelData[1] + ".png"; sourceSize: Qt.size(96, 96); fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true }
                                            Scritta { anchors.left: mti.right; anchors.leftMargin: 9; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignLeft; text: mt.modelData[2]; font.pixelSize: 13; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: 0.9; color: mt.on ? Theme.onpc : Theme.ink }
                                        }
                                        MouseArea { id: mtm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { ob.lavoro = mt.on ? "" : mt.modelData[0]; if (ob.lavoro === "altro") Qt.callLater(() => campoLavoro.focusInput()); else fuoco.forceActiveFocus(); } }
                                    }
                                }
                            }
                            Item { width: parent.width; height: 44
                                Scritta { visible: ob.lavoro !== "altro"; width: parent.width; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; color: ob.lavoro !== "" ? Theme.ink : Theme.inkSubtle; font.pixelSize: 14; font.weight: ob.lavoro !== "" ? Font.DemiBold : Font.Medium; text: ob.segretario }
                                Campo { id: campoLavoro; visible: ob.lavoro === "altro"; anchors.fill: parent; simbolo: Icons.pencil; placeholder: ob.segretario; text: ob.altroLavoro; onTextChanged: if (ob.altroLavoro !== text) ob.altroLavoro = text; onAccepted: ob.next() }
                            }
                        }
                        // password
                        Column {
                            visible: ob.cur === "password"; width: parent.width; spacing: 14; topPadding: 14
                            Campo { id: campoPw; width: 380; height: 54; anchors.horizontalCenter: parent.horizontalCenter; centrato: true; secret: true; enabled: !ob.pwFatta; placeholder: Tr.t("Password nuova"); text: ob.pw; onTextChanged: { if (ob.pw !== text) { ob.pw = text; ob.pwErrore = ""; } } onAccepted: { ob.doppio(); campoPw2.focusInput(); } }
                            Campo { id: campoPw2; width: 380; height: 54; anchors.horizontalCenter: parent.horizontalCenter; centrato: true; secret: true; enabled: !ob.pwFatta; placeholder: Tr.t("Ripeti la password nuova"); text: ob.pw2; onTextChanged: { if (ob.pw2 !== text) { ob.pw2 = text; ob.pwErrore = ""; } } onAccepted: ob.next() }
                            Scritta { width: parent.width; height: 22; horizontalAlignment: Text.AlignHCenter; text: ob.pwFatta ? Tr.t("Password cambiata.") : ob.pwErrore; color: ob.pwFatta ? Theme.success : Theme.danger; font.weight: Font.DemiBold }
                        }
                        // aspetto
                        Column {
                            visible: ob.cur === "aspetto"; width: parent.width; spacing: 30; topPadding: 4
                            Row {
                                anchors.horizontalCenter: parent.horizontalCenter; spacing: 18
                                Repeater {
                                    model: [["chiaro", Tr.t("Chiaro")], ["scuro", Tr.t("Scuro")], ["auto", Tr.t("Automatico")]]
                                    Column {
                                        id: tm
                                        required property var modelData
                                        readonly property bool on: Theme.themeMode === modelData[0]
                                        spacing: 10
                                        Rectangle {
                                            width: 148; height: 104; radius: 22; color: "transparent"; border.width: tm.on ? 3 : 0; border.color: Theme.accent
                                            scale: tmm.pressed ? 0.96 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
                                            Image { anchors.fill: parent; anchors.margins: 5; source: "img/aspetto/" + tm.modelData[0] + ".png"; sourceSize: Qt.size(276, 188); smooth: true }
                                            MouseArea { id: tmm; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Theme.setMode(tm.modelData[0]) }
                                        }
                                        Scritta { width: 148; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: tm.modelData[1]; font.pixelSize: 14; font.weight: tm.on ? Font.Bold : Font.Medium; color: tm.on ? Theme.ink : Theme.inkMuted }
                                    }
                                }
                            }
                            Row {
                                anchors.horizontalCenter: parent.horizontalCenter; spacing: 16
                                Repeater {
                                    model: Theme.accentNames
                                    Item {
                                        id: sw
                                        required property string modelData
                                        readonly property bool on: Theme.accentName === modelData
                                        width: 50; height: 50
                                        Rectangle { anchors.centerIn: parent; width: sw.on ? 50 : 40; height: width; radius: width / 2; color: "transparent"; border.width: 2.5; border.color: sw.on ? Theme.accents[sw.modelData][0] : "transparent"; Behavior on width { NumberAnimation { duration: 180; easing.type: Easing.OutBack } } }
                                        Rectangle { anchors.centerIn: parent; width: 38; height: 38; radius: 19; scale: swm.pressed ? 0.9 : swm.containsMouse && !sw.on ? 1.08 : 1; Behavior on scale { NumberAnimation { duration: 120 } } gradient: Gradient { GradientStop { position: 0; color: Theme.accents[sw.modelData][1] } GradientStop { position: 1; color: Theme.accents[sw.modelData][0] } } }
                                        MouseArea { id: swm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Theme.setAccent(sw.modelData) }
                                    }
                                }
                            }
                        }
                    }
                }
                // ── piede ──
                Rectangle { x: 34; width: parent.width - 68; height: 1; anchors.bottom: parent.bottom; anchors.bottomMargin: 91; color: Theme.line; opacity: 0.8 }
                Item {
                    anchors.bottom: parent.bottom; x: 34; width: parent.width - 68; height: 91
                    LayoutMirroring.enabled: Tr.destra; LayoutMirroring.childrenInherit: true
                    Pulsante { anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; leggero: true; text: Tr.t("Indietro"); onClicked: ob.back() }
                    Row {
                        anchors.centerIn: parent; spacing: 8
                        Repeater { model: ob.steps.length - 2; Rectangle { required property int index; width: index + 1 === ob.step ? 22 : 7; height: 7; radius: 3.5; color: index + 1 <= ob.step ? Theme.accent : Theme.surface700; Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } } } }
                    }
                    Pulsante { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: ob.cur === "wifi" && !ob.rete || ob.cur === "lavoro" && (ob.lavoro === "" || ob.lavoro === "altro" && ob.altroLavoro.trim() === "") ? Tr.t("Più tardi") : Tr.t("Continua"); onClicked: ob.next() }
                }
            }
        }
    }

    // ── piccoli componenti ──
    component Scritta: Text { color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 15; textFormat: Text.PlainText }
    component Lista: ListView {
        clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds; cacheBuffer: 200
        Rectangle { parent: parent; anchors.right: parent.right; anchors.rightMargin: -10; width: 4; radius: 2; color: Theme.alpha(Theme.ink, 0.22); visible: parent.contentHeight > parent.height; height: Math.max(30, parent.height * parent.visibleArea.heightRatio); y: parent.visibleArea.yPosition * parent.height }
    }
    component Riga: Rectangle {
        id: rg
        property string testo
        property string nota: ""
        property bool scelta: false
        property bool chiusa: false
        property real segnale: -1
        signal tocca()
        width: ListView.view ? ListView.view.width : 480; height: 48; radius: 15
        color: scelta ? Theme.pc : rgm.containsMouse ? Theme.surface800 : Theme.alpha(Theme.surface800, 0.45)
        Behavior on height { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
        MouseArea { id: rgm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: rg.tocca() }
        Item {
            x: 16; width: parent.width - 32; height: 48
            LayoutMirroring.enabled: Tr.destra; LayoutMirroring.childrenInherit: true
            Loader { id: onde; active: rg.segnale >= 0; width: active ? 34 : 0; height: 48; anchors.left: parent.left; sourceComponent: Item { Stato { anchors.verticalCenter: parent.verticalCenter; tipo: "wifi"; livello: rg.segnale; size: 21; color: rg.scelta ? Theme.accent : Theme.ink } } }
            Scritta { anchors.left: onde.right; anchors.right: destra.left; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; text: rg.testo; horizontalAlignment: Text.AlignLeft; font.weight: rg.scelta ? Font.Bold : Font.DemiBold; color: rg.scelta ? Theme.onpc : Theme.ink }
            Row {
                id: destra
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                Scritta { anchors.verticalCenter: parent.verticalCenter; text: rg.nota; font.pixelSize: 13; color: rg.scelta ? Theme.onpc : Theme.inkSubtle }
                Glyph { visible: rg.chiusa && !rg.scelta; anchors.verticalCenter: parent.verticalCenter; path: Icons.lock; size: 16; color: Theme.inkSubtle }
                Rectangle { visible: rg.scelta; anchors.verticalCenter: parent.verticalCenter; width: 22; height: 22; radius: 11; color: Theme.accent; Glyph { anchors.centerIn: parent; path: Icons.check; size: 15; stroke: 2.8; color: "white" } }
            }
        }
    }
    component Campo: Rectangle {
        id: f
        property alias text: input.text
        property string placeholder: ""
        property string simbolo: ""
        property bool secret: false
        property bool centrato: false
        signal accepted()
        function focusInput() { input.forceActiveFocus(); }
        height: 48; radius: 16
        color: Theme.dark ? "#111723" : "#F4F8FD"
        border.width: input.activeFocus ? 2 : 1
        border.color: input.activeFocus ? Theme.accent : Theme.line
        Loader { active: f.simbolo !== ""; x: 14; anchors.verticalCenter: parent.verticalCenter; sourceComponent: Glyph { path: f.simbolo; size: 18; color: Theme.inkSubtle } }
        TextInput {
            id: input
            anchors.fill: parent; anchors.leftMargin: f.simbolo !== "" ? 42 : 18; anchors.rightMargin: 18
            verticalAlignment: TextInput.AlignVCenter; horizontalAlignment: f.centrato ? TextInput.AlignHCenter : TextInput.AlignLeft
            color: Theme.ink; selectionColor: Theme.accent
            font.family: Theme.fontUi; font.pixelSize: f.centrato ? 20 : 15; font.weight: Font.DemiBold
            echoMode: f.secret ? TextInput.Password : TextInput.Normal
            clip: true
            onAccepted: f.accepted()
            Text { anchors.fill: parent; verticalAlignment: Text.AlignVCenter; horizontalAlignment: f.centrato ? Text.AlignHCenter : Text.AlignLeft; visible: input.text === ""; text: f.placeholder; color: Theme.inkSubtle; font.family: input.font.family; font.pixelSize: input.font.pixelSize; font.weight: Font.Medium; elide: Text.ElideRight }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.IBeamCursor; acceptedButtons: Qt.NoButton }
    }
    component Pulsante: Rectangle {
        id: pb
        property string text
        property string simbolo: ""
        property bool leggero: false
        signal clicked()
        width: Math.max(leggero ? 0 : 132, lbl.implicitWidth + 44); height: 50; radius: height / 2
        opacity: enabled ? 1 : 0.4
        color: leggero ? (pbMa.containsMouse ? Theme.surface800 : "transparent") : pbMa.containsMouse ? Theme.accentSoft : Theme.accent
        scale: pbMa.pressed ? 0.96 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
        Behavior on color { ColorAnimation { duration: 150 } }
        Scritta { id: lbl; anchors.centerIn: parent; text: pb.text; color: pb.leggero ? Theme.inkMuted : "white"; font.weight: Font.Bold }
        Loader { active: pb.simbolo !== ""; anchors.centerIn: parent; sourceComponent: Glyph { path: pb.simbolo; size: 26; stroke: 2.4; color: "white" } }
        MouseArea { id: pbMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pb.clicked() }
    }
}
