import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Launcher (docs/design-system.md, Figma "02 Launcher"): pannello di vetro chiaro al centro.
// Campo di ricerca · griglia di app · suggerimenti · piede con i tasti.
//   testo      cerca tra le app
//   > comando  lo esegue nel terminale
//   / o ~      apre la cartella in File
PanelWindow {
    id: win
    required property var shell

    visible: shell.launcherOpen
    exclusionMode: ExclusionMode.Ignore
    // le app si vedono tutte insieme: più sono, più colonne ci sono e più si stringono, finché ci stanno senza scorrere
    readonly property real spazioH: (screen ? screen.height : 900) - 130
    readonly property real spazioW: (screen ? screen.width : 1440) - 80
    readonly property var taglia: {        // [colonne, altezza della cella, icona]
        const T = [[8, 118, 56], [9, 114, 56], [10, 108, 52], [11, 102, 48], [12, 96, 44], [13, 90, 42], [14, 84, 38], [16, 80, 36]].filter(t => t[0] * 90 + 40 <= spazioW);
        return T.find(t => 194 + Math.ceil(allApps.length / t[0]) * t[1] <= spazioH) || T[T.length - 1] || [8, 84, 38];
    }
    implicitWidth: taglia[0] * 90 + 40
    implicitHeight: Math.min(spazioH, Math.max(620, 194 + Math.ceil(allApps.length / taglia[0]) * taglia[1]))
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
    readonly property var apps: {
        const q = mode === "app" ? query.toLowerCase() : "";
        const hit = q === "" ? allApps
            : allApps.filter(a => (title(a) + " " + a.name + " " + (a.genericName || "") + " " + (a.keywords || []).join(" ")).toLowerCase().includes(q));
        return hit.slice().sort((a, b) => {
            if (q !== "") {
                const sa = title(a).toLowerCase().startsWith(q) ? 0 : 1, sb = title(b).toLowerCase().startsWith(q) ? 0 : 1;
                if (sa !== sb) return sa - sb;
            }
            return title(a).localeCompare(title(b));
        });
    }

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
            const words = (e.k + " " + e.text).toLowerCase().split(/[\s,]+/);
            if (w.every(x => words.some(y => y.startsWith(x)))) out.push({ glyph: Icons.gear, text: e.text, hint: Tr.t("Impostazione"), go: e.go });
        }
        return out.slice(0, 3);
    }

    // ── file ── li cerca orbita-cerca, mentre scrivi
    property var files: []
    Process { id: seeker; stdout: StdioCollector { onStreamFinished: { try { win.files = JSON.parse(this.text); } catch (e) { win.files = []; } } } }
    Timer {
        id: seekLater
        interval: 180
        onTriggered: { seeker.running = false; if (win.mode === "app" && win.query.length >= 2 && win.visible) { seeker.command = ["orbita-cerca", win.query]; seeker.running = true; } }
    }
    onQueryChanged: { files = []; rowSel = -1; seekLater.restart(); }
    function webSearch(t) { Quickshell.execDetached(["cometa", "--cerca", t]); }

    // righe sotto le app: esempi a campo vuoto, altrimenti risultati e azioni
    readonly property int maxRows: 5
    readonly property var hints: {
        if (query === "") return [];                 // a campo vuoto il posto è tutto per le app
        const r = rest === "" ? "…" : rest;
        const cmd = { sym: ">", text: "> " + r, hint: Tr.t("Esegui nel terminale"), run: "cmd" };
        if (mode === "cmd") return [cmd];
        if (mode === "path") return [{ sym: "/", text: r, hint: Tr.t("Cartella in File"), run: "path" }, cmd];
        const out = [], n = calc(query);
        if (n !== null) out.push({ sym: "=", text: show(n), hint: Tr.t("Invio per copiare"), sure: true, big: true, go: () => Quickshell.execDetached(["wl-copy", "--", String(n).replace(".", ",")]) });
        for (const e of findSettings(query)) out.push(e);
        const web = { glyph: Icons.globe, text: Tr.t("Cerca «%1» sul web", r), hint: "Cometa", go: () => webSearch(r) };
        const store = { sym: "+", text: Tr.t("Installa «%1»", r), hint: Tr.t("Cerca nello store"), run: "store" };
        const room = maxRows - out.length - (n !== null ? 1 : 2);
        for (const f of files.slice(0, Math.max(1, room)))
            out.push({ glyph: f.dir ? Icons.folder : Icons.doc, text: f.nome, hint: f.dove, go: () => Quickshell.execDetached(f.dir ? ["orbita-file", f.percorso] : ["xdg-open", f.percorso]) });
        const astro = { glyph: Icons.sparkle, text: Tr.t("Chiedi ad Astro: %1", r), hint: "Astro", go: () => shell.chiediAstro(r) };
        if (r.split(/\s+/).length >= 3) out.splice(Math.min(out.length, n !== null ? 1 : 0), 0, astro);         // una frase intera: di solito è per lui
        out.push(web);
        if (n === null) out.push(store);
        return out.slice(0, maxRows);
    }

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
    function pickHint(h) {
        if (h.fill !== undefined) { search.text = h.fill; search.forceActiveFocus(); }
        else if (h.go) { close(); h.go(); }      // prima si chiude: l'azione può aprire un altro pannello
        else run(h.run);
    }
    // la riga che Invio userebbe adesso: un calcolo o "volume 40" vincono sulle app; senza app vince la prima
    property int rowSel: -1
    readonly property int lead: rowSel >= 0 ? rowSel : query === "" || grid.activeFocus ? -1 : mode !== "app" || (hints.length > 0 && hints[0].sure) || apps.length === 0 ? 0 : -1
    function accept() {
        if (lead >= 0 && lead < hints.length) pickHint(hints[lead]);
        else if (grid.currentIndex >= 0 && grid.currentIndex < apps.length) launch(apps[grid.currentIndex]);
    }
    function rowDown() { if (rowSel < hints.length - 1) rowSel++; }

    onVisibleChanged: if (visible) { search.text = shell.daCercare; shell.daCercare = ""; rowSel = -1; files = []; grid.currentIndex = 0; search.forceActiveFocus(); }

    Glass {
        id: panel
        anchors.fill: parent
        radius: 32
        amount: 1.0

        // ── campo di ricerca ──
        Rectangle {
            id: field
            x: 24; y: 24
            width: parent.width - 48
            height: 56
            radius: 28
            color: Theme.alpha(Theme.space950, 0.75)
            border.width: 1
            border.color: Theme.alpha(Theme.line, 0.9)

            Glyph { x: 18; anchors.verticalCenter: parent.verticalCenter; path: Icons.search; size: 22; stroke: 2.2; color: Theme.inkSubtle }
            TextField {
                id: search
                x: 58
                width: parent.width - 58 - keyCap.width - 28
                anchors.verticalCenter: parent.verticalCenter
                placeholderText: Tr.t("Cerca app, file, impostazioni o fai un calcolo")
                placeholderTextColor: Theme.inkSubtle
                color: Theme.ink
                font.family: Theme.fontDisplay
                font.pixelSize: 19
                font.weight: Font.Medium
                background: null
                Accessible.role: Accessible.EditableText; Accessible.name: placeholderText
                onTextChanged: { grid.currentIndex = 0; dillo.restart(); }
                // al lettore di schermo si dice cosa partirebbe con Invio
                readonly property string scelto: win.rowSel >= 0 ? String((win.hints[win.rowSel] || {}).text || "") : grid.currentIndex >= 0 && win.apps[grid.currentIndex] ? win.title(win.apps[grid.currentIndex]) : ""
                onSceltoChanged: dillo.restart()
                Timer { id: dillo; interval: 350; onTriggered: if (win.visible && search.scelto !== "") search.Accessible.announce(search.scelto) }
                Keys.onEscapePressed: win.close()
                Keys.onReturnPressed: win.accept()
                Keys.onEnterPressed: win.accept()
                Keys.onDownPressed: { if (win.rowSel >= 0 || grid.count === 0) win.rowDown(); else grid.forceActiveFocus(); }
                Keys.onUpPressed: { if (win.rowSel > 0) win.rowSel--; else if (win.rowSel === 0) { win.rowSel = -1; if (grid.count > 0) grid.forceActiveFocus(); } }
            }
            Rectangle {
                id: keyCap
                anchors.right: parent.right
                anchors.rightMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                width: keyText.implicitWidth + 20
                height: 28
                radius: 14
                color: Theme.surface800
                Text { id: keyText; anchors.centerIn: parent; text: Tr.t("Super+Spazio").replace("Super", Theme.tasto); color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.Medium }
            }
        }

        // ── app ──
        Text {
            id: appsLabel
            x: 28
            anchors.top: field.bottom
            anchors.topMargin: 24
            text: win.mode !== "app" ? "App" : "App · " + win.apps.length
            color: Theme.inkMuted
            font.family: Theme.fontUi
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }

        GridView {
            id: grid
            x: 20
            anchors.top: appsLabel.bottom
            anchors.topMargin: 8
            width: parent.width - 40
            // cercando basta una riga di app: il posto va ai file e alle impostazioni
            height: win.query === "" ? panel.height - y - 60 : count === 0 ? 40 : cellHeight
            clip: true
            cellWidth: width / win.taglia[0]
            cellHeight: win.taglia[1]
            ScrollBar.vertical: ScrollBar { policy: grid.contentHeight > grid.height + 1 && win.query === "" ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
            model: win.mode === "app" ? win.apps : []
            keyNavigationWraps: false
            highlightFollowsCurrentItem: true
            highlightMoveDuration: 120
            boundsBehavior: Flickable.StopAtBounds
            highlight: Rectangle {
                radius: 18
                color: Theme.pc
                border.width: 1
                border.color: Theme.alpha(Theme.accent, 0.18)
            }
            Keys.onReturnPressed: win.accept()
            Keys.onEnterPressed: win.accept()
            Keys.onEscapePressed: win.close()
            Keys.onUpPressed: event => { if (currentIndex < win.taglia[0]) search.forceActiveFocus(); else event.accepted = false; }
            Keys.onDownPressed: event => {
                if (Math.floor(currentIndex / win.taglia[0]) < Math.floor((count - 1) / win.taglia[0])) event.accepted = false;
                else if (win.hints.length) { win.rowSel = 0; search.forceActiveFocus(); }      // dall'ultima riga si scende ai risultati
            }
            Keys.onPressed: event => {
                // una lettera torna al campo di ricerca
                if (event.text.length === 1 && event.text.trim() !== "" && !(event.modifiers & Qt.ControlModifier)) {
                    search.text += event.text; search.forceActiveFocus(); event.accepted = true;
                }
            }
            delegate: Item {
                id: cell
                required property var modelData
                required property int index
                width: grid.cellWidth
                height: grid.cellHeight
                Column {
                    anchors.centerIn: parent
                    spacing: win.taglia[1] > 100 ? 8 : 5
                    AppIcon {
                        anchors.horizontalCenter: parent.horizontalCenter
                        size: win.taglia[2]
                        iconName: cell.modelData.icon || "application-x-executable"
                        onClicked: win.launch(cell.modelData)
                        onMenu: { const e = win.shell.dockEntry(win.shell.dockKey(cell.modelData.id)), p = mapToItem(null, 0, 0); if (e) win.shell.dockMenu = Object.assign({ open: false, x: (win.screen.width - win.width) / 2 + p.x + 28, y: (win.screen.height - win.height) / 2 + p.y + 40 }, e); }
                    }
                    Text {
                        width: grid.cellWidth - 8
                        height: win.taglia[1] > 100 ? 36 : 30
                        lineHeight: 0.95
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        fontSizeMode: Text.Fit; minimumPixelSize: 10      // un nome lungo si stringe, non si spezza a metà parola
                        text: win.title(cell.modelData)
                        color: grid.currentIndex === cell.index ? Theme.onpc : Theme.ink
                        font.family: Theme.fontUi
                        font.pixelSize: 12
                        font.weight: Font.Medium
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                visible: grid.count === 0
                text: win.mode === "app" ? Tr.t("Nessuna app con questo nome") : win.hints.length ? "⏎  " + win.hints[0].hint : ""
                color: Theme.inkSubtle
                font.family: Theme.fontUi
                font.pixelSize: 14
            }
        }

        // ── suggerimenti ──
        Text {
            id: hintsLabel
            x: 28
            anchors.top: grid.bottom
            anchors.topMargin: 16
            visible: win.query !== ""
            text: Tr.t("File, impostazioni e altro")
            color: Theme.inkMuted
            font.family: Theme.fontUi
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }
        Column {
            x: 20
            anchors.top: hintsLabel.bottom
            anchors.topMargin: 10
            width: parent.width - 40
            spacing: 6
            Repeater {
                id: rows
                model: win.hints
                Rectangle {
                    id: hintRow
                    required property var modelData
                    required property int index
                    width: parent.width
                    height: 46
                    radius: 14
                    readonly property bool lead: index === win.lead
                    color: lead ? Theme.pc : hintMa.containsMouse ? Theme.alpha(Theme.space950, 0.8) : "transparent"
                    Behavior on color { ColorAnimation { duration: 140 } }
                    Rectangle {
                        x: 12
                        anchors.verticalCenter: parent.verticalCenter
                        width: 30; height: 30; radius: 9
                        color: Theme.pc
                        Text { anchors.centerIn: parent; text: hintRow.modelData.sym || ""; color: Theme.dark ? Theme.accentSoft : Theme.accent; font.family: Theme.fontMono; font.pixelSize: 14; font.weight: Font.Bold }
                        Glyph { visible: hintRow.modelData.glyph !== undefined; anchors.centerIn: parent; path: hintRow.modelData.glyph || ""; size: 17; stroke: 2.1; color: Theme.dark ? Theme.accentSoft : Theme.accent }
                    }
                    Text { horizontalAlignment: Text.AlignLeft;
                        x: 56
                        width: parent.width - 56 - hintText.width - 32
                        anchors.verticalCenter: parent.verticalCenter
                        elide: Text.ElideRight
                        text: hintRow.modelData.text
                        color: hintRow.lead ? Theme.onpc : Theme.ink
                        font.family: hintRow.modelData.big ? Theme.fontDisplay : hintRow.modelData.sym === ">" || hintRow.modelData.sym === "/" ? Theme.fontMono : Theme.fontUi
                        font.weight: hintRow.modelData.big ? Font.Bold : Font.Medium
                        font.pixelSize: hintRow.modelData.big ? 21 : 14
                        textFormat: Text.PlainText
                    }
                    Text { horizontalAlignment: Text.AlignLeft;
                        id: hintText
                        anchors.right: parent.right
                        anchors.rightMargin: 16
                        anchors.verticalCenter: parent.verticalCenter
                        width: Math.min(implicitWidth, 260); elide: Text.ElideMiddle
                        text: hintRow.modelData.hint
                        color: Theme.inkMuted
                        font.family: Theme.fontUi
                        font.pixelSize: 12
                    }
                    MouseArea { id: hintMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.pickHint(hintRow.modelData) }
                }
            }
        }

        // ── piede ──
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.leftMargin: 1
            anchors.rightMargin: 1
            anchors.bottomMargin: 1
            height: 48
            radius: 31
            color: Theme.alpha(Theme.space950, 0.55)
            // angoli alti dritti: il piede è una fascia, non una pillola
            Rectangle { width: parent.width; height: parent.radius; color: parent.color }
            Rectangle { width: parent.width; height: 1; color: Theme.alpha(Theme.line, 0.9) }
            Rectangle {
                id: negozio
                anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                width: negozioT.implicitWidth + 28; height: 30; radius: 15; color: negozioM.containsMouse ? Theme.accent : Theme.pc
                Text { id: negozioT; anchors.centerIn: parent; text: "+  " + Tr.t("Installa nuove app"); color: negozioM.containsMouse ? "white" : Theme.onpc; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
                MouseArea { id: negozioM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.run("store") }
            }
            Row {
                x: 27
                anchors.verticalCenter: parent.verticalCenter
                spacing: 20
                Repeater {
                    model: [["↑↓", Tr.t("per scegliere")], [Tr.t("Invio"), Tr.t("per aprire")], ["Esc", Tr.t("per chiudere")]]
                    Row {
                        required property var modelData
                        spacing: 6
                        Text { text: modelData[0]; color: Theme.ink; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
                        Text { text: modelData[1]; color: Theme.inkMuted; font.family: Theme.fontUi; font.pixelSize: 12 }
                    }
                }
            }
        }
    }
}
