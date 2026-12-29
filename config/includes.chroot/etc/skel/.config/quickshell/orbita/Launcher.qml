import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Quello che si apre dalla barra di ricerca del dock: il pannello sale da lì, col campo in fondo, sempre fermo nello stesso punto.
//   campo vuoto  tutte le app, in ordine alfabetico
//   testo        una sola lista: app, impostazioni, file, calcoli; la riga accesa è quella che parte con Invio
//   > comando    lo esegue nel terminale
//   / o ~        apre la cartella in File
// La finestra è grande quanto può servire e non cambia misura mentre si scrive: cambia solo il pannello, il resto lascia passare i clic.
PanelWindow {
    id: win
    required property var shell

    visible: shell.launcherOpen
    exclusionMode: ExclusionMode.Ignore
    anchors.bottom: true
    margins.bottom: Theme.screenMargin * 2 + Theme.barHeight
    readonly property real spazioH: (screen ? screen.height : 900) - margins.bottom - 24
    readonly property real spazioW: (screen ? screen.width : 1440) - 48
    readonly property int sopra: 68          // titolo e Negozio
    readonly property int sotto: 88          // il campo
    // le app si vedono tutte insieme: più sono, più colonne ci sono e più si stringono, finché ci stanno senza scorrere
    readonly property var taglia: {        // [colonne, larghezza e altezza della cella, icona]
        const T = [[7, 108, 120, 60], [8, 106, 118, 58], [9, 104, 112, 54], [10, 100, 104, 50], [11, 98, 98, 46], [12, 96, 94, 44], [13, 90, 80, 36], [14, 92, 86, 40], [16, 90, 82, 36], [18, 90, 80, 36]].filter(t => t[0] * t[1] + 48 <= spazioW), su = sopra + sotto;
        const sta = (t, h) => su + Math.ceil(allApps.length / t[0]) * t[2] <= h;
        return T.find(t => sta(t, spazioH * 0.8)) || T.find(t => sta(t, spazioH)) || T[T.length - 1] || [6, 96, 86, 40];
    }
    readonly property int colonne: taglia[0]
    readonly property real largo: Math.min(spazioW, 804)      // il campo e la lista restano sempre di questa misura
    implicitWidth: Math.max(largo, colonne * taglia[1] + 48)
    implicitHeight: spazioH
    mask: Region { item: panel }
    color: "transparent"
    WlrLayershell.namespace: "orbita-launcher"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    readonly property string query: search.text.trim()
    readonly property string mode: query.startsWith(">") ? "cmd" : (query.startsWith("/") || query.startsWith("~")) ? "path" : "app"
    readonly property string rest: mode === "app" || mode === "path" ? query : query.substring(1).trim()

    // Si vedono tutte: fuori restano solo i pezzi di altre app, che da soli non aprono niente di utile
    readonly property var hiddenIds: ["foot-server", "footclient", "kdesystemsettings", "thunar-bulk-rename", "thunar-volman-settings", "debian-uxterm",
        // quello che facevano questi lo fanno il Negozio, il Monitor, le Impostazioni e i comandi del terminale
        "org.gnome.Software", "btop", "htop", "foot", "kitty", "vim", "blueman-manager", "blueman-adapters", "nm-connection-editor", "org.pulseaudio.pavucontrol", "pavucontrol", "qt5ct", "qt6ct", "systemsettings", "thunar-settings", "lynis", "xterm", "debian-xterm", "uxterm"]
    // Nomi chiari al posto di quelli dei pacchetti
    readonly property var renames: ({
        "org.gnome.eog": Tr.t("Immagini"), "thunar": Tr.t("File"), "calamares-install-debian": Tr.t("Installa Orbita"),
        "com.microsoft.VSCode": "VS Code", "code": "VS Code",
        "firefox-esr": "Firefox", "cometa": "Cometa",
        "org.gnome.TextEditor": Tr.t("Testo"), "org.keepassxc.KeePassXC": Tr.t("Password")
    })
    function title(a) { return !a ? "" : renames[a.id] || (a.id.startsWith("orbita-") ? Tr.t(a.name) : a.name) || ""; }      // le app di Orbita seguono la lingua del sistema

    readonly property var allApps: {
        try {
            const d = DesktopEntries.applications;
            const list = (d && d.values) ? d.values : (Array.isArray(d) ? d : []);
            return list.filter(a => a && !a.noDisplay && hiddenIds.indexOf(a.id) < 0);
        } catch (e) {
            return [];
        }
    }
    // Quanto un'app risponde alla ricerca: 0 il nome comincia così · 1 una parola del nome · 2 dentro il nome · 3 a che cosa serve · 9 no
    function piano(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
    function quanto(a, q) {
        const n = piano(title(a)), o = piano(a.name), w = q.split(/\s+/), inizia = (t, x) => t.split(/[\s\-_.,;]+/).some(p => p.startsWith(x));
        if (n.startsWith(q)) return 0;
        if (w.every(x => inizia(n, x) || inizia(o, x))) return 1;
        if (n.includes(q) || (q.length > 2 && o.includes(q))) return 2;
        return q.length > 2 && w.every(x => inizia(n + " " + piano(a.genericName) + " " + piano((a.keywords || []).join(" ")), x)) ? 3 : 9;
    }
    readonly property var tutte: allApps.slice().sort((a, b) => title(a).localeCompare(title(b)))
    readonly property var trovate: { const q = piano(query); return mode !== "app" || q === "" ? [] : tutte.map((a, i) => [quanto(a, q), a, i]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || a[2] - b[2]); }

    // ── calcoli ── un piccolo interprete: numeri, + - * / ^ %, parentesi, "20% di 150". Niente eval.
    function calc(t) {
        let q = t.toLowerCase().replace(/^quanto fa\s+/, "").replace(/[=?]\s*$/, "").replace(/×/g, "*").replace(/[÷:]/g, "/").replace(/(\d)\s*x\s*(?=[\d(])/g, "$1*").replace(/−/g, "-").replace(/\bdi\b/g, "*").replace(/\bradice\b/g, "√").replace(/\s+/g, "");
        if (!/\d/.test(q) || !/[-+*\/^%√(]/.test(q.replace(/^-/, "")) || !/^[\d.,+\-*\/^%√()]+$/.test(q)) return null;
        let i = 0;
        const num = () => {
            const m = q.substring(i).match(/^[\d.,]+/);
            if (!m) throw 0;
            i += m[0].length;
            // "1.250,5" all'italiana; "1.5" resta un decimale
            const n = m[0].indexOf(",") >= 0 ? m[0].replace(/\./g, "").replace(",", ".") : /^\d{1,3}(\.\d{3})+$/.test(m[0]) ? m[0].replace(/\./g, "") : m[0];
            if (!/^\d*\.?\d*$/.test(n) || n === ".") throw 0;
            return Number(n);
        };
        const atom = () => {
            let v;
            if (q[i] === "(") { i++; v = sum().v; if (q[i] !== ")") throw 0; i++; }
            else if (q[i] === "√") { i++; v = Math.sqrt(atom().v); }
            else if (q[i] === "-") { i++; return { v: -pow().v, p: false }; }
            else v = num();
            let p = false;
            if (q[i] === "%") { i++; v /= 100; p = true; }
            return { v: v, p: p };
        };
        const pow = () => { const a = atom(); if (q[i] === "^") { i++; return { v: Math.pow(a.v, pow().v), p: false }; } return a; };
        const prod = () => { let a = pow(); while (q[i] === "*" || q[i] === "/") { const o = q[i++], b = pow(); a = { v: o === "*" ? a.v * b.v : a.v / b.v, p: false }; } return a; };
        // 200 + 10% = 220, come sulle calcolatrici
        const sum = () => { let a = prod(); while (q[i] === "+" || q[i] === "-") { const o = q[i++], b = prod(), x = b.p ? a.v * b.v : b.v; a = { v: o === "+" ? a.v + x : a.v - x, p: false }; } return a; };
        try { const v = sum().v; return i === q.length && isFinite(v) ? Number(v.toPrecision(12)) : null; } catch (e) { return null; }
    }
    function show(n) {
        const p = String(Math.abs(n)).split(".");
        if (p[0].indexOf("e") >= 0 || (p[1] || "").indexOf("e") >= 0) return String(n).replace(".", ",");
        return (n < 0 ? "−" : "") + p[0].replace(/\B(?=(\d{3})+$)/g, ".") + (p[1] ? "," + p[1] : "");
    }

    // ── impostazioni ── parole che le trovano, cosa dicono, cosa fanno
    readonly property var settings: {
        const s = win.shell, sh = c => () => Quickshell.execDetached(c);
        return [
            { k: "wifi wi-fi rete internet", text: s.wifiOn ? Tr.t("Spegni il Wi-Fi") : Tr.t("Accendi il Wi-Fi"), go: () => { Quickshell.execDetached(["nmcli", "radio", "wifi", s.wifiOn ? "off" : "on"]); s.wifiOn = !s.wifiOn; } },
            { k: "reti wifi connetti rete", text: Tr.t("Reti Wi-Fi"), go: sh(["orbita-impostazioni", "rete"]) },
            { k: "bluetooth cuffie mouse", text: s.btOn ? Tr.t("Spegni il Bluetooth") : Tr.t("Accendi il Bluetooth"), go: () => { Quickshell.execDetached(["bluetoothctl", "power", s.btOn ? "off" : "on"]); s.btOn = !s.btOn; } },
            { k: "tema scuro notte dark modalità", text: Tr.t("Tema scuro"), go: () => Theme.setMode("scuro") },
            { k: "tema chiaro giorno modalità", text: Tr.t("Tema chiaro"), go: () => Theme.setMode("chiaro") },
            { k: "tema automatico tramonto sole modalità", text: Tr.t("Tema automatico, segue il sole"), go: () => Theme.setMode("auto") },
            { k: "non disturbare silenzio notifiche", text: s.dnd ? Tr.t("Spegni Non disturbare") : Tr.t("Accendi Non disturbare"), go: () => s.setMode(s.dnd ? "" : "silenzio") },
            ...s.modes.slice(1).map(m => ({ k: "modalità modo " + m.k, text: s.mode === m.id ? Tr.t("Spegni %1", m.name) : Tr.t("Accendi %1", m.name), go: () => s.setMode(s.mode === m.id ? "" : m.id) })),
            { k: "suoni di sistema audio", text: s.soundsOn ? Tr.t("Spegni i suoni di sistema") : Tr.t("Accendi i suoni di sistema"), go: () => s.setSounds(!s.soundsOn) },
            { k: "muto volume audio silenzia", text: Tr.t("Muto"), go: sh(["orbita-volume", "muto"]) },
            { k: "aggiornamenti aggiorna versione", text: Tr.t("Aggiornamenti"), go: () => s.openSheet("updates") },
            { k: "backup copia ripristina file", text: Tr.t("Backup"), go: () => s.openSheet("backup") },
            { k: "riporta ripristina vecchio computer mac backup file migrazione", text: Tr.t("Riporta i miei file"), go: () => s.openSheet("riporta") },
            { k: "telefono iphone android foto manda ricevi codice", text: Tr.t("Collega il telefono"), go: () => s.openSheet("telefono") },
            { k: "personalizza colore nome accento", text: Tr.t("Personalizza Orbita"), go: () => s.setup() },
            { k: "dock app barra icone fissa scegli", text: Tr.t("Scegli le app del dock"), go: () => { s.dockEdit = true; } },
            { k: "blocca schermo", text: Tr.t("Blocca lo schermo"), go: () => s.lock() },
            { k: "spegni riavvia arresta computer", text: Tr.t("Spegni o riavvia"), go: sh(["orbita-powermenu"]) },
            { k: "schermata screenshot cattura foto schermo", text: Tr.t("Fotografa una zona dello schermo"), go: sh(["sh", "-c", "sleep 0.4; exec orbita-screenshot"]) },
            { k: "registra video schermo filma", text: s.recording ? Tr.t("Ferma la registrazione") : Tr.t("Registra lo schermo"), go: () => { if (s.recording) Quickshell.execDetached(["orbita-screenshot", "ferma"]); else s.toggle("capture"); } },
            { k: "appunti copiati incolla cronologia", text: Tr.t("Appunti copiati"), go: () => s.toggle("clip") },
            { k: "schermo risoluzione monitor grandezza", text: Tr.t("Impostazioni dello schermo"), go: sh(["orbita-impostazioni", "schermo"]) },
        { k: "schermata blocco bloccare accesso orario orologio sfondo", text: Tr.t("Schermata di blocco"), go: sh(["orbita-impostazioni", "blocco"]) },
            { k: "stampa stampante stampanti stampare", text: Tr.t("Stampanti"), go: sh(["orbita-impostazioni", "stampa"]) },
            { k: "aiuto problema guasto ripara non funziona internet audio lento errore disco pieno", text: Tr.t("Qualcosa non va"), go: sh(["orbita-impostazioni", "cura"]) },
            { k: "tastiera mouse lingua velocità", text: Tr.t("Tastiera e mouse"), go: sh(["orbita-impostazioni", "tastiera"]) },
            { k: "password cambia utente", text: Tr.t("Cambia la password"), go: sh(["orbita-impostazioni", "utente"]) },
            { k: "astro assistente voce parla comandi vocali microfono", text: Tr.t("Parla ad Astro"), go: () => s.parla() },
            { k: "svuota cestino", text: Tr.t("Svuota il cestino"), go: () => s.toggle("trash") }
        ];
    }
    function findSettings(q) {
        const w = q.toLowerCase().split(/\s+/), out = [];
        const m = q.toLowerCase().match(/^(volume|audio|luminosit\S*)\s+(\d{1,3})\s*%?$/);
        if (m) {
            const n = Math.min(100, Number(m[2])), vol = m[1][0] !== "l";
            return [{ glyph: vol ? Icons.speaker : Icons.sun, text: vol ? Tr.t("Volume al %1", n + "%") : Tr.t("Luminosità al %1", n + "%"), hint: Tr.t("Imposta"), sure: true,
                      go: () => Quickshell.execDetached(vol ? ["sh", "-c", "wpctl set-mute @DEFAULT_AUDIO_SINK@ 0; wpctl set-volume @DEFAULT_AUDIO_SINK@ " + n + "%; exec orbita-suono volume"] : ["brightnessctl", "s", Math.max(1, n) + "%"]) }];
        }
        if (q.length < 2) return out;
        for (const e of settings) {
            const words = ((q.length > 2 ? e.k + " " : "") + e.text).toLowerCase().split(/[\s,]+/);
            if (w.every(x => words.some(y => y.startsWith(x)))) out.push({ glyph: Icons.gear, text: e.text, hint: Tr.t("Impostazione"), go: e.go });
        }
        return out.slice(0, 3);
    }

    // ── chi arriva da Windows o da Mac ── cerca il programma che usava e trova quello che c'è qui (al-posto-di.json)
    property var noti: []
    FileView { path: "/usr/share/orbita/al-posto-di.json"; printErrors: false; onLoaded: { try { win.noti = JSON.parse(text()); } catch (e) { win.noti = []; } } }
    function alPosto(q) {
        const t = q.toLowerCase().trim();
        if (t.length < 4) return [];
        const v = noti.find(x => x.n.some(n => n.toLowerCase() === t)) || noti.find(x => x.n.some(n => n.toLowerCase().startsWith(t)));
        if (!v) return [];
        const nome = v.n.find(n => n.toLowerCase().startsWith(t));
        if (v.no) return [{ glyph: Icons.close, text: Tr.t("%1 non funziona su Orbita", nome), hint: v.no === "gioco" ? Tr.t("Il suo anti-cheat accetta solo Windows") : Tr.t("Esiste solo per altri sistemi"), sure: true, go: () => webSearch(nome + " Linux") }];
        const usa = v.cmd ? Tr.t(v.usa) : v.usa;
        return [{ glyph: v.id ? Icons.download : Icons.sparkle, text: Tr.t("%1 al posto di %2", usa, nome), hint: v.id ? Tr.t("Vedi nel Negozio") : v.web ? "Cometa" : Tr.t("È già qui"), sure: true,
                  go: () => Quickshell.execDetached(v.id ? ["orbita-negozio", "cerca", v.usa] : v.web ? ["cometa", v.web] : v.cmd) }];
    }

    // ── file ── li cerca orbita-cerca, qui sul computer, mentre scrivi
    property var files: []
    property bool cercando: false             // i file non sono ancora arrivati
    property bool inAttesa: false             // Invio premuto prima che arrivassero
    Process {
        id: seeker
        property string per: ""
        stdout: StdioCollector { onStreamFinished: {
            if (seeker.per !== win.query) return;          // risposta di una ricerca già cambiata
            try { win.files = JSON.parse(this.text); } catch (e) { win.files = []; }
            win.arrivati();
        } }
    }
    Timer {
        id: seekLater
        interval: 160
        onTriggered: { seeker.running = false; if (win.cercando && win.visible) { seeker.per = win.query; seeker.command = ["orbita-cerca", win.query]; seeker.running = true; seekMax.restart(); } }
    }
    Timer { id: seekMax; interval: 2500; onTriggered: win.arrivati() }
    function arrivati() { cercando = false; seekMax.stop(); if (inAttesa) { inAttesa = false; accept(); } }
    onQueryChanged: { files = []; sel = query === "" ? -1 : 0; inAttesa = false; cercando = mode === "app" && query.length >= 2; seekLater.restart(); }
    function webSearch(t) { Quickshell.execDetached(["cometa", "--cerca", t]); }

    // ── le righe ── quello che si è trovato, poi (fuori: true) quello che si può fare altrove
    readonly property var righe: {
        if (query === "") return [];
        const r = rest === "" ? "…" : rest;
        const cmd = { glyph: Icons.terminal, text: r, mono: true, hint: Tr.t("Esegui nel terminale"), run: "cmd" };
        if (mode === "cmd") return [cmd];
        if (mode === "path") return [{ glyph: Icons.folder, text: r, mono: true, hint: Tr.t("Cartella in File"), run: "path" }, cmd];
        const n = calc(query), imp = findSettings(query), app = x => ({ app: x[1], text: title(x[1]), hint: "App", go: () => x[1].execute() });
        const vere = trovate.filter(x => x[0] < 3), forse = trovate.filter(x => x[0] === 3);
        const astro = { glyph: Icons.sparkle, text: Tr.t("Chiedi ad Astro: %1", r), hint: "Astro", fuori: true, go: () => shell.chiediAstro(r) };
        const out = [];
        if (n !== null) out.push({ sym: "=", text: show(n), hint: Tr.t("Invio per copiare"), big: true, go: () => Quickshell.execDetached(["wl-copy", "--", String(n).replace(".", ",")]) });
        const frase = r.split(/\s+/).length >= 3;
        if (frase) out.push(astro);                // una frase intera: di solito è per lui
        const max = Math.max(4, Math.min(8, Math.floor((spazioH - sotto - 40) / alta) - 2));      // quante righe ci stanno, tolte le ultime due
        const file = files.slice(0, 3).map(f => ({ glyph: f.dir ? Icons.folder : Icons.doc, text: f.nome, hint: f.dove, go: () => Quickshell.execDetached(f.dir ? ["orbita-file", f.percorso] : ["xdg-open", f.percorso]) }));
        const posto = Math.max(2, max - out.length - imp.length - file.length), a1 = vere.slice(0, posto).map(app);
        if (!vere.length) out.push(...alPosto(r));
        if (imp.length && imp[0].sure) out.push(...imp, ...a1); else out.push(...a1, ...imp); out.push(...forse.slice(0, posto - a1.length).map(app), ...file);
        const trovati = out.slice(0, max);
        trovati.push({ glyph: Icons.globe, text: Tr.t("Cerca «%1» sul web", r), hint: "Cometa", fuori: true, go: () => webSearch(r) });
        if (n === null) trovati.push({ glyph: Icons.download, text: Tr.t("Installa «%1»", r), hint: Tr.t("Cerca nello store"), fuori: true, run: "store" });
        if (n === null && !frase && !trovati.some(x => !x.fuori)) trovati.splice(1, 0, astro);
        return trovati;
    }
    readonly property bool niente: mode === "app" && query !== "" && !cercando && righe.length > 0 && !righe.some(x => !x.fuori) && query.split(/\s+/).length < 3      // una frase va ad Astro: non è un errore
    readonly property int alta: 50            // una riga

    function close() { shell.launcherOpen = false; }
    function launch(entry) { entry.execute(); close(); }
    function run(kind) {
        const t = rest;
        if (kind === "store") {
            Quickshell.execDetached(t === "" ? ["orbita-negozio"] : ["orbita-negozio", "cerca", t]);
            close();
            return;
        }
        if (t === "") return;
        if (kind === "cmd") Quickshell.execDetached(["orbita-terminal", "sh", "-c", t + "; exec zsh"]);
        else if (kind === "path") Quickshell.execDetached(["orbita-file", t.startsWith("~") ? Quickshell.env("HOME") + t.substring(1) : t]);
        close();
    }
    function pick(h) { if (h.go) { close(); h.go(); } else run(h.run); }      // prima si chiude: l'azione può aprire un altro pannello
    function menuDi(a, item) {
        const e = shell.dockEntry(shell.dockKey(a.id)), p = item.mapToItem(null, 0, 0);
        if (e) shell.dockMenu = Object.assign({ open: false, x: (screen.width - win.width) / 2 + p.x + 28, y: screen.height - margins.bottom - win.height + p.y + 40 }, e);
    }

    // ── la scelta ── un numero solo: l'app della griglia a campo vuoto (-1 = nessuna), la riga quando si cerca
    property int sel: -1
    function accept() {
        if (query === "") { if (sel >= 0 && sel < tutte.length) launch(tutte[sel]); return; }
        const h = righe[Math.max(0, Math.min(sel, righe.length - 1))];
        if (!h) return;
        if (cercando && h.fuori && sel <= 0) { inAttesa = true; return; }      // non si va sul web se un file sta per arrivare
        pick(h);
    }
    function muovi(dx, dy) {
        if (query !== "") { if (dy && righe.length) sel = (sel + dy + righe.length) % righe.length; return; }
        const n = tutte.length, c = colonne; if (!n) return;
        if (sel < 0) { sel = dy < 0 ? Math.floor((n - 1) / c) * c : 0; return; }
        if (dx) sel = Math.max(0, Math.min(n - 1, sel + dx));
        else if (dy > 0) sel = sel + c < n ? sel + c : Math.floor(sel / c) < Math.floor((n - 1) / c) ? n - 1 : -1;      // sotto l'ultima riga c'è il campo
        else sel = sel >= c ? sel - c : sel;
    }

    onVisibleChanged: {
        if (!visible) { inAttesa = false; seekLater.stop(); return; }
        search.text = shell.daCercare; shell.daCercare = ""; sel = query === "" ? -1 : 0; grid.positionViewAtBeginning(); search.forceActiveFocus(); sale.restart();
    }

    Rectangle {
        id: panel
        readonly property real voluta: win.query === "" ? win.sopra + win.sotto + Math.ceil(win.tutte.length / win.colonne) * win.taglia[2] : win.sotto + 16 + (win.niente ? 84 : 0) + lista.implicitHeight
        width: win.query === "" ? win.width : win.largo
        height: Math.min(win.spazioH, voluta)
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        radius: Theme.rFinestra
        clip: true
        color: Theme.dark ? Theme.surface900 : Theme.space950
        border.width: 1
        border.color: Theme.dark ? Theme.surface700 : Theme.line
        Behavior on width { enabled: win.visible && !sale.running; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: win.visible && !sale.running; NumberAnimation { duration: Theme.breve; easing.type: Easing.OutCubic } }
        // si apre salendo dalla barra
        transform: Translate { id: salita }
        ParallelAnimation {
            id: sale
            NumberAnimation { target: salita; property: "y"; from: 28; to: 0; duration: Theme.medio; easing.type: Easing.OutCubic }
            NumberAnimation { target: panel; property: "opacity"; from: 0; to: 1; duration: Theme.breve }
        }

        // ── tutte le app ──
        Item {
            id: casa
            width: win.width; height: parent.height - win.sotto
            anchors.horizontalCenter: parent.horizontalCenter
            opacity: win.query === "" ? 1 : 0; visible: opacity > 0
            Behavior on opacity { enabled: !sale.running; NumberAnimation { duration: Theme.rapido } }
            Text { x: 32; y: 22; text: "App"; color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
            Rectangle {
                id: negozio
                anchors { right: parent.right; rightMargin: 24; top: parent.top; topMargin: 18 }
                width: negozioT.implicitWidth + 50; height: 36; radius: height / 2; color: negozioM.containsMouse ? Theme.accent : Theme.pc
                Behavior on color { ColorAnimation { duration: Theme.breve } }
                Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; path: Icons.plus; size: 15; stroke: 2.6; color: negozioT.color }
                Text { id: negozioT; x: 36; anchors.verticalCenter: parent.verticalCenter; text: Tr.t("Installa nuove app"); color: negozioM.containsMouse ? "white" : Theme.onpc; font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.DemiBold }
                MouseArea { id: negozioM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.run("store") }
            }
            GridView {
                id: grid
                x: 24; y: win.sopra
                width: win.width - 48; height: parent.height - y
                clip: true
                cellWidth: Math.floor(width / win.colonne); cellHeight: win.taglia[2]
                interactive: contentHeight > height + 1
                ScrollBar.vertical: ScrollBar { parent: casa; x: casa.width - 16; y: grid.y; height: grid.height; policy: grid.interactive ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
                model: win.tutte
                // la scelta la tiene win.sel: currentIndex si rimetterebbe da solo sulla prima app
                readonly property int scelta: win.query === "" ? win.sel : -1
                onSceltaChanged: if (scelta >= 0) positionViewAtIndex(scelta, GridView.Contain)
                boundsBehavior: Flickable.StopAtBounds
                delegate: Item {
                    id: cell
                    required property var modelData
                    required property int index
                    readonly property bool larga: win.taglia[2] > 95
                    width: grid.cellWidth; height: grid.cellHeight
                    HoverHandler { id: sopraCella }
                    readonly property bool scelta: grid.scelta === index
                    Rectangle { anchors.fill: parent; anchors.margins: 3; radius: Theme.rL; visible: cell.scelta || sopraCella.hovered; color: cell.scelta ? Theme.pc : Theme.surface800; border.width: cell.scelta ? 2 : 0; border.color: Theme.accent }
                    MouseArea {      // si preme tutta la casella, non solo l'icona
                        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: Qt.PointingHandCursor
                        onClicked: m => m.button === Qt.RightButton ? win.menuDi(cell.modelData, ico) : win.launch(cell.modelData)
                    }
                    AppIcon {
                        id: ico
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: cell.larga ? 12 : 9
                        size: win.taglia[3]
                        iconName: cell.modelData.icon || "application-x-executable"
                        onClicked: win.launch(cell.modelData)
                        onMenu: win.menuDi(cell.modelData, ico)
                    }
                    Text {
                        anchors.top: ico.bottom; anchors.topMargin: cell.larga ? 6 : 4
                        x: cell.larga ? 5 : 1; width: parent.width - 2 * x; height: parent.height - y - 4
                        lineHeight: 0.92
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        fontSizeMode: Text.Fit; minimumPixelSize: 10      // un nome lungo si stringe, non si spezza a metà parola
                        text: win.title(cell.modelData)
                        textFormat: Text.PlainText
                        color: cell.scelta ? Theme.onpc : Theme.ink
                        font.family: Theme.fontUi
                        font.pixelSize: cell.larga ? 13 : 12
                        font.weight: Font.DemiBold
                    }
                }
            }
        }

        // ── quello che si è trovato ──
        Item {
            id: esito
            width: win.largo; height: parent.height - win.sotto
            anchors.horizontalCenter: parent.horizontalCenter
            opacity: win.query === "" ? 0 : 1; visible: opacity > 0
            Behavior on opacity { enabled: !sale.running; NumberAnimation { duration: Theme.rapido } }
            Column {
                visible: win.niente
                x: 32; width: parent.width - 64
                anchors.bottom: lista.top; anchors.bottomMargin: 14
                spacing: 3
                Text { text: Tr.t("Nessun risultato"); color: Theme.ink; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
                Text { width: parent.width; elide: Text.ElideRight; text: Tr.t("Controlla come è scritto, oppure prova così"); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tTesto; font.weight: Font.Medium }
            }
            Column {
                id: lista
                x: 16; width: parent.width - 32
                anchors.bottom: parent.bottom
                Repeater {
                    model: win.righe
                    Item {
                        id: riga
                        required property var modelData
                        required property int index
                        readonly property bool scelta: index === win.sel
                        readonly property bool stacco: modelData.fuori === true && index > 0 && win.righe[index - 1].fuori !== true      // qui finisce quello che c'è sul computer
                        width: parent.width
                        height: (modelData.big ? 64 : win.alta) + (stacco ? 13 : 0)
                        Rectangle { visible: riga.stacco; x: 16; y: 6; width: parent.width - 32; height: 1; color: Theme.line }
                        Rectangle {
                            anchors.fill: parent; anchors.topMargin: riga.stacco ? 14 : 1; anchors.bottomMargin: 1
                            radius: Theme.rM
                            color: riga.scelta ? Theme.pc : rigaMa.containsMouse ? Theme.surface800 : "transparent"
                            MouseArea { id: rigaMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
                                onClicked: m => { if (m.button === Qt.LeftButton) win.pick(riga.modelData); else if (riga.modelData.app) win.menuDi(riga.modelData.app, riga); } }
                            Loader {
                                active: riga.modelData.app !== undefined
                                x: 14; width: 36; height: 36; anchors.verticalCenter: parent.verticalCenter
                                sourceComponent: AppIcon { size: 36; iconName: riga.modelData.app.icon || "application-x-executable"; onClicked: win.pick(riga.modelData); onMenu: win.menuDi(riga.modelData.app, riga) }
                            }
                            Rectangle {
                                visible: riga.modelData.app === undefined
                                x: 15; anchors.verticalCenter: parent.verticalCenter
                                width: 34; height: 34; radius: Theme.rS
                                color: riga.scelta ? Theme.accent : Theme.surface800
                                readonly property color tinta: riga.scelta ? "white" : Theme.dark ? Theme.accentSoft : Theme.accent
                                Text { visible: riga.modelData.sym !== undefined; anchors.centerIn: parent; text: riga.modelData.sym || ""; color: parent.tinta; font.family: Theme.fontDisplay; font.pixelSize: Theme.tPagina; font.weight: Font.Bold }
                                Glyph { visible: riga.modelData.sym === undefined; anchors.centerIn: parent; path: riga.modelData.glyph || ""; size: 18; stroke: 2.3; color: parent.tinta }
                            }
                            Text {
                                horizontalAlignment: Text.AlignLeft
                                x: 64; width: coda.x - x - 14
                                anchors.verticalCenter: parent.verticalCenter
                                elide: Text.ElideRight
                                text: riga.modelData.text
                                textFormat: Text.PlainText
                                color: riga.scelta ? Theme.onpc : Theme.ink
                                font.family: riga.modelData.big ? Theme.fontDisplay : riga.modelData.mono ? Theme.fontMono : Theme.fontUi
                                font.weight: riga.modelData.big ? Font.Bold : Font.DemiBold
                                font.pixelSize: riga.modelData.big ? 28 : 15
                            }
                            Row {
                                id: coda
                                anchors.right: parent.right; anchors.rightMargin: 14
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 12
                                Text {
                                    width: Math.min(implicitWidth, 240); elide: Text.ElideMiddle
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: riga.modelData.hint
                                    textFormat: Text.PlainText
                                    color: riga.scelta ? Theme.onpc : Theme.inkMuted
                                    font.family: Theme.fontUi; font.pixelSize: Theme.tVoce; font.weight: Font.Medium
                                }
                                Rectangle {
                                    visible: riga.scelta && !riga.modelData.big
                                    width: invioT.implicitWidth + 20; height: 26; radius: Theme.rS; color: Theme.accent
                                    Text { id: invioT; anchors.centerIn: parent; text: Tr.t("Invio"); color: "white"; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.Bold }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ── il campo ── sopra la barra del dock da cui nasce
        Rectangle {
            id: field
            width: win.largo - 32; height: 56; radius: height / 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom; anchors.bottomMargin: 16
            color: Theme.dark ? Theme.space950 : Theme.surface900
            border.width: 2
            border.color: Theme.accent
            MouseArea { anchors.fill: parent; cursorShape: Qt.IBeamCursor; onClicked: search.forceActiveFocus() }
            Glyph { x: 20; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 22; stroke: 2.5; color: Theme.dark ? Theme.accentSoft : Theme.accent }
            TextField {
                id: search
                x: 52
                width: parent.width - x - (cancella.visible ? 58 : keyCap.width + 28)
                height: parent.height
                verticalAlignment: TextInput.AlignVCenter
                placeholderText: Tr.t("Cerca app, file, impostazioni o fai un calcolo")
                placeholderTextColor: Theme.inkSubtle
                color: Theme.ink
                selectionColor: Theme.accent; selectedTextColor: "white"
                font.family: Theme.fontDisplay
                font.pixelSize: Theme.tPagina
                font.weight: Font.Medium
                background: null
                Accessible.role: Accessible.EditableText; Accessible.name: placeholderText
                // al lettore di schermo si dice cosa partirebbe con Invio
                readonly property string scelto: win.sel < 0 ? "" : win.query === "" ? win.title(win.tutte[win.sel]) : String((win.righe[win.sel] || {}).text || "")
                onSceltoChanged: dillo.restart()
                Timer { id: dillo; interval: 350; onTriggered: if (win.visible && search.scelto !== "") search.Accessible.announce(search.scelto) }
                Keys.onEscapePressed: win.close()
                Keys.onReturnPressed: win.accept()
                Keys.onEnterPressed: win.accept()
                Keys.onDownPressed: win.muovi(0, 1)
                Keys.onUpPressed: win.muovi(0, -1)
                Keys.onTabPressed: win.muovi(1, win.query === "" ? 0 : 1)
                Keys.onBacktabPressed: win.muovi(-1, win.query === "" ? 0 : -1)
                Keys.onLeftPressed: e => { if (text === "" && win.sel >= 0) win.muovi(-1, 0); else e.accepted = false; }
                Keys.onRightPressed: e => { if (text === "" && win.sel >= 0) win.muovi(1, 0); else e.accepted = false; }
            }
            Rectangle {
                id: keyCap
                visible: search.text === ""
                anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                width: keyText.implicitWidth + 20; height: 28; radius: Theme.rS
                color: Theme.surface800
                Text { id: keyText; anchors.centerIn: parent; text: Tr.t("Super+Spazio").replace("Super", Theme.tasto); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: Theme.tNota; font.weight: Font.DemiBold }
            }
            Rectangle {
                id: cancella
                visible: search.text !== ""
                anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                width: 36; height: 36; radius: height / 2
                color: cancellaM.containsMouse ? Theme.surface700 : Theme.surface800
                Glyph { anchors.centerIn: parent; path: Icons.close; size: 15; stroke: 2.6; color: Theme.ink }
                MouseArea { id: cancellaM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { search.text = ""; search.forceActiveFocus(); } }
            }
        }
    }
}
