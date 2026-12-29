//@ pragma UseQApplication
//@ pragma IconTheme Papirus
// Orbita OS · shell del desktop (Quickshell). Avvio: qs -c orbita
import QtQuick
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Services.Notifications

ShellRoot {
    id: orbita
    settings.watchFiles: false                         // niente ricarica da sola durante un aggiornamento: ci pensa installa.sh

    // pannelli aperti
    property bool launcherOpen: false
    property bool quickOpen: false
    property bool overviewOpen: false
    property bool trashOpen: false
    property bool modesOpen: false                     // pannello delle modalità (Modes.qml), dal dock
    property bool clipOpen: false                      // appunti (Clip.qml)
    property bool captureOpen: false                   // barra di cattura (Capture.qml)
    property bool driveOpen: false                     // chiavette e dischi (Drives.qml)
    readonly property var drives: drivesPanel.list
    readonly property string driveSel: drivesPanel.curId
    function showDrive(id) { drivesPanel.show(id); }
    property int clipCount: 0

    // ── app del dock ── ~/.config/orbita/dock.json = {"app": ["orbita-file", …]}: si salva a ogni cambio
    // Quickshell non chiede da sé i dati delle finestre nuove: senza, il dock non sa che app sono
    function winApp(t) { const o = t.lastIpcObject; return String((o && o.class) || (t.wayland && t.wayland.appId) || ""); }
    function winClass(t) { return winApp(t).toLowerCase(); }
    Connections { target: Hyprland; function onRawEvent(e) { if (["openwindow", "closewindow", "movewindowv2"].includes(e.name)) fresh.restart(); } }
    Timer { id: fresh; interval: 120; onTriggered: Hyprland.refreshToplevels() }
    property bool dockEdit: false                      // pannello per sceglierle (DockEdit.qml)
    property var dockMenu: null                        // menu del tasto destro (DockMenu.qml)
    readonly property var dockOwn: ({
        "orbita-terminal": { label: Tr.t("Terminale"), icon: "orbita-terminale", keys: ["kitty", "foot"], cmd: ["orbita-terminal"] },
        "orbita-file": { label: Tr.t("File"), icon: "orbita-file", keys: ["orbita-file"], cmd: ["orbita-file"] },
        "cometa": { label: "Cometa", icon: "cometa", keys: ["cometa"], cmd: ["cometa"] },
        "code": { label: "VS Code", icon: "code", keys: ["code"], cmd: ["orbita-code"] },
        "orbita-negozio": { label: Tr.t("Negozio"), icon: "orbita-negozio", keys: ["orbita-negozio"], cmd: ["orbita-negozio"] },
        "orbita-calcolatrice": { label: Tr.t("Calcolatrice"), icon: "orbita-calcolatrice", keys: ["orbita-calcolatrice"], cmd: ["orbita-calcolatrice"] },
        "orbita-immagini": { label: Tr.t("Immagini"), icon: "orbita-immagini", keys: ["orbita-immagini"], cmd: ["orbita-immagini"] },
        "orbita-note": { label: Tr.t("Note"), icon: "orbita-note", keys: ["orbita-note"], cmd: ["orbita-note"] },
        "orbita-mente": { label: Tr.t("Mente"), icon: "orbita-mente", keys: ["orbita-mente"], cmd: ["orbita-mente"] },
        "orbita-impostazioni": { label: Tr.t("Impostazioni"), icon: "orbita-impostazioni", keys: ["orbita-impostazioni"], cmd: ["orbita-impostazioni"] },
        "keepassxc": { label: Tr.t("Password"), icon: "orbita-password", keys: ["keepassxc"], cmd: ["keepassxc"] }
    })
    readonly property var dockDefault: (live ? ["calamares-install-debian"] : []).concat(Object.keys(dockOwn))
    readonly property var dockAlias: ({ "kitty": "orbita-terminal", "foot": "orbita-terminal", "com.microsoft.VSCode": "code", "org.gnome.Software": "orbita-negozio", "gnome-software": "orbita-negozio", "org.keepassxc.KeePassXC": "keepassxc" })
    property var dockIds: dockDefault
    readonly property var launcherApps: launcherPanel.allApps
    function dockKey(id) { return dockAlias[id] || id; }
    function dockEntry(id) {
        if (dockOwn[id]) return Object.assign({ id: id }, dockOwn[id]);
        const e = launcherApps.find(a => a.id === id) || DesktopEntries.byId(id); if (!e || !e.name || (e.noDisplay && Array.from(e.command || [])[0] === "true")) return null;      // "true" = messa lì solo per nasconderla
        const last = id.split(".").pop().toLowerCase();
        return { id: id, label: launcherPanel.title(e), icon: e.icon || id, cmd: (e.runInTerminal ? ["orbita-terminal"] : []).concat(Array.from(e.command || [])),
                 keys: [e.startupClass, id, last.length > 3 ? last : ""].filter(k => k).map(k => String(k).toLowerCase()).filter((k, i, l) => l.indexOf(k) === i) };
    }
    readonly property var dockApps: dockIds.map(dockEntry).filter(x => x)      // una disinstallata non si vede, ma se torna riprende il suo posto
    function setDock(ids) { dockIds = ids.filter((x, i, l) => typeof x === "string" && x !== "" && l.indexOf(x) === i); dockStore.setText(JSON.stringify({ app: dockIds })); }
    function pinApp(id, on, at) {
        id = dockKey(id); const l = dockIds.filter(x => x !== id);
        if (on) l.splice(at === undefined ? l.length : at, 0, id);
        setDock(l);
    }
    FileView {
        id: dockStore
        path: Quickshell.env("HOME") + "/.config/orbita/dock.json"
        blockLoading: true
        printErrors: false
        onLoaded: { try { const o = JSON.parse(text()); if (Array.isArray(o.app)) orbita.dockIds = o.app.filter(x => typeof x === "string").map(orbita.dockKey).filter((x, i, l) => l.indexOf(x) === i); } catch (e) {} }
    }
    Process { id: clipWatch; running: true; command: ["orbita-appunti", "guarda"]; onExited: clipAgain.restart() }
    Timer { id: clipAgain; interval: 30000; onTriggered: clipWatch.running = true }
      // ricorda quello che si copia; se ce n'è già uno attivo esce subito
    property bool recording: false                     // si sta registrando lo schermo (orbita-screenshot video)
    property string sheet: ""                          // "updates" | "backup" | "riporta" | "telefono" | "meteo": pannelli
    property bool updateReady: false                   // c'è una versione nuova (puntino nel dock)
    function closeAll() { launcherOpen = false; quickOpen = false; overviewOpen = false; trashOpen = false; modesOpen = false; clipOpen = false; captureOpen = false; driveOpen = false; dockEdit = false; dockMenu = null; sheet = ""; }
    readonly property bool parlando: voce.visible   // la goccia della voce sta al posto dell'isola
    property string daCercare: ""                  // quello che il launcher trova già scritto (dalla voce)
    function chiediAstro(t) { closeAll(); voce.chiedi(t); }
    function parla() { closeAll(); voce.premi("comandi"); voce.lascia(); }
    readonly property var meteoOra: meteo          // il meteo, per il dock
    function openSheet(w) { closeAll(); sheet = w; }
    // una finestra a tutto schermo copre tutto: sfondo e widget si fermano
    readonly property bool covered: Hyprland.focusedWorkspace !== null && Hyprland.focusedWorkspace.hasFullscreen

    // ── suoni ── (orbita-suono; si spengono dalle impostazioni rapide)
    property bool soundsOn: true
    function sound(n) { if (soundsOn) Quickshell.execDetached(["orbita-suono", n]); }
    function setSounds(on) { soundsOn = on; Quickshell.execDetached(["sh", "-c", on ? "rm -f \"$HOME/.config/orbita/suoni-spenti\"" : "mkdir -p \"$HOME/.config/orbita\"; : > \"$HOME/.config/orbita/suoni-spenti\""]); if (on) sound("notifica"); }
    FileView { path: Quickshell.env("HOME") + "/.config/orbita/suoni-spenti"; printErrors: false; onLoaded: orbita.soundsOn = false }
    function toggle(which) {
        const was = which === "launcher" ? launcherOpen : which === "quick" ? quickOpen : which === "trash" ? trashOpen : which === "modes" ? modesOpen : which === "clip" ? clipOpen : which === "capture" ? captureOpen : overviewOpen;
        closeAll();
        if (which === "launcher") launcherOpen = !was;
        else if (which === "quick") quickOpen = !was;
        else if (which === "trash") trashOpen = !was;
        else if (which === "modes") modesOpen = !was;
        else if (which === "clip") clipOpen = !was;
        else if (which === "capture") captureOpen = !was;
        else overviewOpen = !was;
    }

    // ── cestino (orbita-cestino) ──
    property int trashCount: 0
    property rect trashRect: Qt.rect(-1, -1, 0, 0)   // dove sta il cestino nel dock (coordinate dello schermo)
    property bool trashHover: false                   // qualcosa trascinato sopra il cestino
    function trashHit(x, y) { return x >= trashRect.x - 8 && x <= trashRect.x + trashRect.width + 8 && y >= trashRect.y - 12 && y <= trashRect.y + trashRect.height + 8; }
    function refreshTrash() { trashCounter.running = true; }
    // svuotare il cestino: arriva il camion della spazzatura (Truck.qml), che al momento giusto chiama trashDumpNow
    property bool truckRunning: false
    property bool binHeld: false                      // il cestino è sulle forche del camion (il dock lo nasconde)
    function emptyTrash() {
        closeAll();
        if (truckRunning) return;
        if (trashRect.x < 0) { trashDumpNow(); return; }
        truckRunning = true;
    }
    function trashDumpNow() { Quickshell.execDetached(["orbita-cestino", "svuota"]); trashLater.restart(); if (truckRunning) sound("camion"); }
    function throwAway(paths) { Quickshell.execDetached(["orbita-cestino", "butta"].concat(paths)); trashLater.restart(); sound("cestino"); }
    Process {
        id: trashCounter
        command: ["orbita-cestino", "conta"]
        stdout: StdioCollector { onStreamFinished: { const n = parseInt(this.text); if (!isNaN(n)) orbita.trashCount = n; } }
    }
    // la cartella del cestino avvisa da sola quando cambia: niente controlli continui
    FolderListModel {
        id: trashDir
        folder: "file:///usr/share/orbita"             // quella vera la mette trashMake
        showHidden: true; showDirs: true; showDotAndDotDot: false
        onCountChanged: trashLater.restart()
    }
    // finché non si butta qualcosa la cartella non esiste, e una cartella che non c'è non si può osservare: la creiamo
    readonly property string trashPath: (Quickshell.env("XDG_DATA_HOME") || Quickshell.env("HOME") + "/.local/share") + "/Trash"
    Process { id: trashMake; running: true; command: ["mkdir", "-p", "-m", "700", orbita.trashPath + "/files", orbita.trashPath + "/info"]; onExited: trashDir.folder = "file://" + orbita.trashPath + "/files" }
    Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true; onTriggered: trashCounter.running = true }
    Timer { id: trashLater; interval: 400; onTriggered: trashCounter.running = true }

    // ── finestre ridotte a icona (pulsante giallo): stanno nello spazio speciale "ridotte" ──
    // minShots: immagine di ogni finestra presa al momento di ridurla (per il dock e per l'animazione)
    property var minShots: ({})
    property var minRects: ({})
    property point minTarget: Qt.point(-1, -1)        // dove atterra la prossima finestra nel dock
    function minimize(info) { genie.minimize(info); }
    function restore(addr, slot) { genie.restore(addr, slot); }
    property bool senzaPassword: Quickshell.env("ORBITA_SENZA_PASSWORD") === "1"      // Mac appena installato: la password si sceglie nella configurazione, finché manca non ci si blocca
    readonly property bool live: Quickshell.env("ORBITA_LIVE") === "1"      // dalla chiavetta: niente password da sapere, quindi non si blocca mai
    function lock() { closeAll(); if (live || senzaPassword) return; bootFlag.setText("0"); lockScreen.locked = true; }

    // configurazione iniziale "Rendilo tuo" (Onboarding.qml) e preferenze dell'utente
    property bool onboardingOpen: false
    property var setupMap: null                        // dove stanno i pulsanti della configurazione (per le prove)
    property string displayName: ""
    property string city: ""
    function setup() { closeAll(); onboardingOpen = true; }
    Process {
        running: true
        command: ["sh", "-c", "d=\"$HOME/.config/orbita\"; [ -f \"$d/configurato\" ] && echo FATTO; n=$(head -1 \"$d/nome\" 2>/dev/null); [ -n \"$n\" ] || n=$(getent passwd \"$USER\" | cut -d: -f5 | cut -d, -f1); echo \"NOME=$n\"; echo \"CITTA=$(head -1 \"$d/citta\" 2>/dev/null)\""]
        stdout: StdioCollector {
            onStreamFinished: {
                for (const l of this.text.split("\n")) {
                    if (l.startsWith("NOME=")) orbita.displayName = l.substring(5).trim();
                    else if (l.startsWith("CITTA=")) orbita.city = l.substring(6).trim();
                }
                if (this.text.indexOf("FATTO") < 0) orbita.onboardingOpen = true;
            }
        }
    }

    // stato radio (aggiornato quando si aprono le impostazioni rapide e ogni 30 s)
    property bool wifiOn: true
    property bool btOn: false
    property bool cavo: false                          // collegato col cavo di rete
    property real wifiLivello: 1                       // forza del segnale, 0–1
    property bool airplane: false
    // ── modalità ── una alla volta; tutte silenziano le notifiche. Gli effetti sul sistema li fa orbita-modo.
    // Ricordata in ~/.config/orbita/modo.json, con l'ora in cui si spegne da sola (0 = resta accesa).
    readonly property var modes: [
        { id: "silenzio", name: Tr.t("Non disturbare"), short: Tr.t("Silenzio"), def: ["zitte", "urgenti"], k: "non disturbare silenzio" },
        { id: "lavoro", name: Tr.t("Concentrazione"), short: Tr.t("Lavoro"), def: ["zitte", "urgenti", "sveglio"], k: "concentrazione lavoro studio focus timer" },
        { id: "riposo", name: Tr.t("Riposo"), short: Tr.t("Riposo"), def: ["zitte", "urgenti", "scuro", "caldo"], k: "riposo notte dormire sonno luce blu" },
        { id: "cinema", name: Tr.t("Cinema"), short: Tr.t("Cinema"), def: ["zitte", "scuro", "sveglio"], k: "cinema film video schermo acceso" },
        { id: "gioco", name: Tr.t("Gioco"), short: Tr.t("Gioco"), def: ["zitte", "urgenti", "sveglio", "leggero", "auto"], k: "gioco giochi prestazioni" }
    ]
    // cosa può fare una modalità: si sceglie dal pannello, modalità per modalità (~/.config/orbita/modi.json)
    readonly property var modeChoices: [
        { k: "zitte", name: Tr.t("Senza avvisi"), glyph: Icons.bell0 }, { k: "urgenti", name: Tr.t("Tranne urgenti"), glyph: Icons.bell }, { k: "scuro", name: Tr.t("Tema scuro"), glyph: Icons.moon },
        { k: "caldo", name: Tr.t("Luce calda"), glyph: Icons.sun }, { k: "sveglio", name: Tr.t("Resta acceso"), glyph: Icons.laptop }, { k: "leggero", name: Tr.t("Senza effetti"), glyph: Icons.sparkle }
    ]
    property var modeOpts: ({})                        // solo quello che l'utente ha cambiato: { riposo: { caldo: false } }
    function modeOpt(id, k) { const o = modeOpts[id]; return o && o[k] !== undefined ? o[k] : (modes.find(m => m.id === id) || modes[0]).def.includes(k); }
    function setModeOpt(id, k, on) {
        if (!modes.some(m => m.id === id) || !modeChoices.some(c => c.k === k) && k !== "auto" && k !== "ciclo") return;
        const all = Object.assign({}, modeOpts); all[id] = Object.assign({}, all[id] || {}); all[id][k] = on;
        modeOpts = all; optStore.setText(JSON.stringify(all)); syncTheme(); saveMode();
    }
    FileView {
        id: optStore
        path: Quickshell.env("HOME") + "/.config/orbita/modi.json"
        blockLoading: true
        printErrors: false
        onLoaded: { try { const o = JSON.parse(text()); if (o && typeof o === "object" && !Array.isArray(o)) orbita.modeOpts = o; } catch (e) {} }
    }
    readonly property var modeInfo: modes.find(m => m.id === (mode || lastMode)) || modes[0]
    property string mode: ""
    property string lastMode: "silenzio"
    property double modeUntil: 0
    property double modeFrom: 0                        // da quando conta il tempo (per l'anello che si svuota)
    property double modeNow: 0
    readonly property int modeSpan: modeUntil > 0 ? Math.round((modeUntil - modeFrom) / 60000) : 0   // durata scelta, in minuti
    readonly property real modeFrac: mode === "lavoro" ? focusLeft / focusTotal : modeUntil > 0 ? Math.max(0, Math.min(1, (modeUntil - modeNow) / Math.max(1, modeUntil - modeFrom))) : 1
    readonly property string modeLeftText: {
        const m = mode === "lavoro" ? Math.ceil(focusLeft / 60) : Math.max(1, Math.ceil((modeUntil - modeNow) / 60000));
        return m < 60 ? Tr.t("%1 min", m) : m % 60 ? Tr.t("%1 h %2 min", Math.floor(m / 60), m % 60) : Tr.t("%1 h", m / 60);
    }
    property var modesMap: null                        // dove stanno i pulsanti del pannello (per le prove)
    property string themeBefore: ""                    // tema da rimettere quando la modalità non vuole più quello scuro
    property int missed: 0                             // notifiche arrivate in silenzio
    readonly property bool dnd: mode !== "" && modeOpt(mode, "zitte")
    function syncTheme() {
        const want = mode !== "" && modeOpt(mode, "scuro");
        if (want && themeBefore === "") { themeBefore = Theme.themeMode; Theme.setMode("scuro"); }
        else if (!want && themeBefore !== "") { Theme.setMode(themeBefore); themeBefore = ""; }
    }
    // effetti sullo schermo: li fa orbita-modo ogni volta che questa riga cambia
    readonly property string modeFx: (mode || "normale") + ((mode !== "" && modeOpt(mode, "caldo")) || (nightNow && nightWarm) ? " caldo" : "") + (mode !== "" && modeOpt(mode, "leggero") ? " leggero" : "")
    onModeFxChanged: fxLater.restart()
    Timer { id: fxLater; interval: 60; onTriggered: Quickshell.execDetached(["orbita-modo"].concat(orbita.modeFx.split(" "))) }
    function setMode(id, until, from) {
        if (id !== "" && !modes.some(m => m.id === id)) return;
        modeNow = Date.now(); modeFrom = from || modeNow; modeUntil = id === "" ? 0 : until || 0;
        if (id === mode) { saveMode(); return; }
        if (mode === "") missed = 0;
        mode = id;
        if (id !== "") { lastMode = id; pauseLeft = 0; if (!modesOpen && !from && !lockScreen.locked) wave.play(modeInfo); }
        syncTheme();
        if (id === "lavoro") focusRun = true; else if (focusRun) focusReset();
        saveMode();
        if (id === "" && missed > 0) { const n = missed; missed = 0; Quickshell.execDetached(["notify-send", "-a", "Orbita", "-i", "orbita-aggiornamenti", n === 1 ? Tr.t("Una notifica mentre eri in silenzio") : Tr.t("%1 notifiche mentre eri in silenzio", n), Tr.t("Le trovi nelle impostazioni rapide.")]); }
    }
    function saveMode() { modeStore.setText(JSON.stringify({ modo: mode, da: modeFrom, fino: modeUntil, tema: themeBefore, ultima: lastMode })); }
    // l'ora di fine scelta dal pannello: tra un'ora, o domattina (la fine del "silenzio di notte")
    function morning() { const d = new Date(); d.setHours(Math.floor(nightTo / 60), nightTo % 60, 0, 0); if (d.getTime() <= Date.now() + 3600000) d.setDate(d.getDate() + 1); return d.getTime(); }
    Timer { running: orbita.modeUntil > 0; interval: orbita.modesOpen ? 1000 : 5000; repeat: true; triggeredOnStart: true; onTriggered: { orbita.modeNow = Date.now(); if (orbita.modeNow >= orbita.modeUntil) orbita.setMode(""); } }
    Process { running: orbita.mode !== "" && orbita.modeOpt(orbita.mode, "sveglio"); command: ["systemd-inhibit", "--what=idle:sleep", "--who=Orbita", "--why=Modalità", "sleep", "infinity"] }
    FileView {
        id: modeStore
        path: Quickshell.env("HOME") + "/.config/orbita/modo.json"
        printErrors: false
        onLoaded: {
            if (orbita.mode !== "") return;
            try {
                const o = JSON.parse(text()); if (orbita.modes.some(m => m.id === o.ultima)) orbita.lastMode = o.ultima;
                if (!orbita.modes.some(m => m.id === o.modo)) return;
                const t = o.tema || "";
                if (o.modo === "lavoro" || (o.fino > 0 && Date.now() >= o.fino)) { if (t !== "") Theme.setMode(t); Quickshell.execDetached(["orbita-modo", "normale"]); orbita.saveMode(); return; }
                orbita.setMode(o.modo, o.fino, o.da); if (t !== "" && orbita.themeBefore !== "") { orbita.themeBefore = t; orbita.saveMode(); }
            } catch (e) {}
        }
    }
    // "Di notte": Non disturbare da solo in una fascia oraria. ~/.config/orbita/notte.json
    property bool nightOn: false
    property int nightFrom: 1350                       // minuti dalla mezzanotte: 22:30
    property int nightTo: 450                          // 7:30
    property bool nightWarm: false                     // di notte anche la luce calda
    property int nowMin: 0
    readonly property bool nightNow: nightOn && (nightFrom <= nightTo ? nowMin >= nightFrom && nowMin < nightTo : nowMin >= nightFrom || nowMin < nightTo)
    readonly property bool quiet: dnd || nightNow      // le notifiche vanno solo nel centro notifiche, in silenzio
    function hm(m) { return Math.floor(m / 60) + ":" + String(m % 60).padStart(2, "0"); }
    function saveNight() { nightStore.setText(JSON.stringify({ acceso: nightOn, da: nightFrom, a: nightTo, calda: nightWarm })); }
    Timer { interval: 20000; running: true; repeat: true; triggeredOnStart: true; onTriggered: { const d = new Date(); orbita.nowMin = d.getHours() * 60 + d.getMinutes(); } }
    FileView {
        id: nightStore
        path: Quickshell.env("HOME") + "/.config/orbita/notte.json"
        printErrors: false
        onLoaded: { try { const o = JSON.parse(text()); orbita.nightFrom = Number(o.da) || 0; orbita.nightTo = Number(o.a) || 0; orbita.nightWarm = !!o.calda; orbita.nightOn = !!o.acceso; } catch (e) {} }
    }

    // ── widget della scrivania ──
    // il desktop è in vista (non c'è la schermata di blocco): all'entrata sfondo, dock e widget si animano
    readonly property bool desktopShown: !lockScreen.locked
    // "1" solo da sbloccati: se la shell riparte mentre lo schermo è bloccato, lo riblocca lei
    property bool ready: false                        // il segno "orbita-avviato" è già stato letto
    onDesktopShownChanged: { if (!ready) return; bootFlag.setText(desktopShown ? "1" : "0"); if (desktopShown) sound("sblocco"); }
    property var dockMap: ({})                         // dove stanno i pulsanti del dock (per le prove)
    property bool widgetEdit: false                    // modalità modifica (i widget tremano)
    property rect widgetRect: Qt.rect(40, 40, 564, 420) // dove sta la griglia: la scrivania ci lascia spazio
    // timer Focus: 25 minuti di lavoro con Non disturbare acceso
    property int focusTotal: 1500
    property int focusLeft: 1500
    property bool focusRun: false
    onFocusRunChanged: if (focusRun) { if (mode !== "lavoro") setMode("lavoro"); } else if (mode === "lavoro") setMode("")
    function focusToggle() { focusRun = !focusRun; }
    function focusReset() { focusRun = false; focusLeft = focusTotal; }
    Timer {
        running: orbita.focusRun; interval: 1000; repeat: true
        onTriggered: {
            orbita.focusLeft -= 1;
            if (orbita.focusLeft <= 0) {
                orbita.focusReset();
                const again = orbita.modeOpt("lavoro", "ciclo");
                if (again) orbita.pauseLeft = 300;
                Quickshell.execDetached(["notify-send", "-a", "Focus", Tr.t("Tempo finito"), again ? Tr.t("Pausa di 5 minuti, poi si riparte.") : Tr.t("Bel lavoro! Fai una pausa di 5 minuti.")]);
            }
        }
    }
    // pausa tra due sessioni di lavoro (solo se scelto dal pannello): finita la pausa si riparte da soli
    property int pauseLeft: 0
    readonly property string pauseText: Math.floor(pauseLeft / 60) + ":" + String(pauseLeft % 60).padStart(2, "0")
    Timer { running: orbita.pauseLeft > 0; interval: 1000; repeat: true; onTriggered: { if (orbita.pauseLeft > 1) orbita.pauseLeft -= 1; else { orbita.pauseLeft = 0; orbita.setMode("lavoro"); orbita.sound("notifica"); } } }

    // ── modalità che si accendono da sole ── Cinema con un video, Gioco con un gioco, a tutto schermo (se scelto dal pannello)
    property string autoOn: ""                         // accesa da noi: la spegniamo noi quando finisce
    function autoMode(cls, full) {
        const c = String(cls || "").toLowerCase();
        const kind = full < 2 ? "" : /^steam_app_|\.exe$|gamescope|minecraft|retroarch|supertux|lutris|heroic|dolphin-emu|ppsspp|xonotic|wesnoth|openttd|mindustry|gzdoom|^0ad|hedgewars|osu!|pcsx2|rpcs3|duckstation|^love$|godot_project/.test(c) ? "gioco"
            : /mpv|vlc|totem|celluloid|haruna|showtime|cometa|firefox|chrom|brave|epiphany/.test(c) ? "cinema" : "";
        const want = kind !== "" && modeOpt(kind, "auto") ? kind : "";
        if (want === autoOn) return;
        if (autoOn !== "" && mode === autoOn) setMode("");
        autoOn = want;
        if (want !== "") { if (mode === "") setMode(want); else autoOn = ""; }
    }
    Connections {
        target: Hyprland
        function onRawEvent(e) { if (["fullscreen", "activewindowv2", "closewindow", "workspacev2"].includes(e.name) && (orbita.autoOn !== "" || orbita.modeOpt("cinema", "auto") || orbita.modeOpt("gioco", "auto"))) autoLater.restart(); }
    }
    Timer { id: autoLater; interval: orbita.autoOn !== "" ? 2500 : 700; onTriggered: autoLook.running = true }
    Process {
        id: autoLook
        command: ["hyprctl", "-j", "clients"]
        stdout: StdioCollector { onStreamFinished: { try { const ws = Hyprland.focusedWorkspace ? Hyprland.focusedWorkspace.id : -1;
            const o = JSON.parse(this.text).find(c => c.fullscreen >= 2 && c.workspace.id === ws); orbita.autoMode(o ? o.class : "", o ? 2 : 0); } catch (e) { orbita.autoMode("", 0); } } }
    }
    // sicurezza (da orbita-secstatus)
    property bool fwOn: false
    property string vpnName: "off"
    property bool torOn: false
    property int openPorts: 0
    property string localIp: "-"
    function refreshRadios() { radios.running = true; sec.running = true; }
    Process {
        id: sec
        command: ["orbita-secstatus"]
        stdout: StdioCollector {
            onStreamFinished: {
                const kv = {};
                this.text.trim().split(";").forEach(p => { const i = p.indexOf("="); if (i > 0) kv[p.substring(0, i)] = p.substring(i + 1); });
                orbita.fwOn = kv.fw === "on";
                orbita.vpnName = kv.vpn || "off";
                orbita.torOn = kv.tor === "on";
                orbita.openPorts = parseInt(kv.ports) || 0;
                orbita.localIp = kv.ip || "-";
            }
        }
    }
    Timer { interval: 10000; running: true; repeat: true; onTriggered: sec.running = true }
    // dopo un clic su un riquadro, rilegge lo stato (pkexec chiede la password)
    Timer { id: secLater; interval: 2500; onTriggered: sec.running = true }
    function secToggle(cmd) { Quickshell.execDetached([cmd, "toggle"]); secLater.restart(); }
    Process {
        id: radios
        command: ["sh", "-c", "nmcli radio wifi 2>/dev/null; LC_ALL=C nmcli -t -f TYPE,STATE dev 2>/dev/null | grep -q '^ethernet:connected' && echo cavo; echo segnale=$(LC_ALL=C nmcli -t -f IN-USE,SIGNAL dev wifi list --rescan no 2>/dev/null | sed -n 's/^\\*://p' | head -1); bluetoothctl show 2>/dev/null | grep -q 'Powered: yes' && echo bt-on || echo bt-off"]
        stdout: StdioCollector {
            onStreamFinished: {
                const t = this.text;
                orbita.wifiOn = t.includes("enabled");
                orbita.btOn = t.includes("bt-on");
                orbita.cavo = t.includes("cavo");
                const g = t.match(/segnale=(\d+)/); orbita.wifiLivello = g ? Number(g[1]) / 100 : 0;
            }
        }
    }
    Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true; onTriggered: orbita.refreshRadios() }

    // Ross (assistente vocale) è stato tolto: niente più collegamento al suo servizio
    readonly property var assistant: null

    // notifiche: arrivano nella dynamic island
    property var lastNotif: null
    readonly property int notifCount: notifLog.length
    // centro notifiche: le ultime 80, anche quelle già sparite o arrivate prima di riaccendere
    property var notifLog: []                          // [{id, app, icona, titolo, testo, ora}] dalla più recente
    function liveNotif(id) { return id < 0 ? null : notifs.trackedNotifications.values.find(n => n.id === id) || null; }
    function dropNotif(test) {
        for (const e of notifLog) if (test(e)) { const n = liveNotif(e.id); if (n) n.dismiss(); }
        notifLog = notifLog.filter(e => !test(e)); saveLog.restart();
    }
    FileView {
        id: logStore
        path: Quickshell.env("HOME") + "/.config/orbita/notifiche.json"
        printErrors: false
        onLoaded: { try { const l = JSON.parse(text()); if (Array.isArray(l)) orbita.notifLog = orbita.notifLog.concat(l.map(e => Object.assign(e, { id: -1 }))).slice(0, 80); } catch (e) {} }
    }
    Timer { id: saveLog; interval: 1500; onTriggered: logStore.setText(JSON.stringify(orbita.notifLog)) }
    NotificationServer {
        id: notifs
        bodySupported: true
        actionsSupported: true
        imageSupported: true
        persistenceSupported: true
        keepOnReload: false
        onNotification: n => {
            n.tracked = true;
            const app = n.appName && n.appName !== "notify-send" ? n.appName : (n.desktopEntry || Tr.t("Sistema"));
            orbita.notifLog = [{ id: n.id, app: Tr.t(app), icona: n.appIcon || n.desktopEntry || "", titolo: Tr.t(n.summary), testo: Tr.t(String(n.body || "").replace(/<[^>]*>/g, "")), ora: Date.now() }]
                .concat(orbita.notifLog.filter(e => e.id !== n.id)).slice(0, 80);
            saveLog.restart();
            const urgent = n.urgency === NotificationUrgency.Critical && (!orbita.dnd || orbita.modeOpt(orbita.mode, "urgenti"));
            if (orbita.quiet && !urgent) orbita.missed += 1;
            if (!orbita.quiet || urgent) { orbita.lastNotif = n; notifTimer.restart(); orbita.sound("notifica"); }
        }
    }
    Timer { id: notifTimer; interval: 5500; onTriggered: orbita.lastNotif = null }

    // scorciatoie (in hyprland.conf: bind = ..., global, orbita:<nome>)
    GlobalShortcut { appid: "orbita"; name: "launcher"; description: "Apri il launcher"; onPressed: orbita.toggle("launcher") }
    GlobalShortcut { appid: "orbita"; name: "overview"; description: "Apri la panoramica"; onPressed: orbita.toggle("overview") }
    GlobalShortcut { appid: "orbita"; name: "voce"; description: "Parla ad Astro"; onPressed: voce.premi("comandi"); onReleased: voce.lascia() }
    GlobalShortcut { appid: "orbita"; name: "ferma"; description: "Ferma Astro"; onPressed: voce.ferma() }
    GlobalShortcut { appid: "orbita"; name: "detta"; description: "Detta un testo"; onPressed: voce.premi("detta"); onReleased: voce.lascia() }
    GlobalShortcut { appid: "orbita"; name: "quick"; description: "Impostazioni rapide"; onPressed: orbita.toggle("quick") }

    // comandi da terminale: qs -c orbita ipc call orbita <funzione>
    IpcHandler {
        target: "orbita"
        function launcher(): void { orbita.toggle("launcher"); }
        function overview(): void { orbita.toggle("overview"); }
        function quick(): void { orbita.toggle("quick"); }
        function lock(): void { orbita.lock(); }
        function glass(amount: real): void { Theme.glass = amount; }
        function setup(): void { orbita.setup(); }
        function lingua(c: string): void { Tr.codice = c; }
        function widgets(): void { orbita.widgetEdit = !orbita.widgetEdit; }
        function svuota(): void { orbita.emptyTrash(); }
        function riduci(info: string): void { orbita.minimize(info); }
        function cestino(): void { orbita.toggle("trash"); }
        function aggiornamenti(): void { orbita.openSheet("updates"); }
        function chiudi(): void { orbita.closeAll(); }
        function aggiornamentoAnnullato(): void { updates.cancelled(); }
        function modo(m: string): void { orbita.setMode(m === "normale" ? "" : m); }
        function modi(): void { orbita.toggle("modes"); }
        function modoAuto(classe: string, pieno: int): void { orbita.autoMode(classe, pieno); }   // per le prove
        function modoTempo(s: int): void { orbita.focusLeft = Math.max(1, Math.min(orbita.focusTotal, s)); }
        function modoFine(): void { if (orbita.focusRun) orbita.focusLeft = 1; else if (orbita.pauseLeft > 0) orbita.pauseLeft = 1; }
        function modoOpzione(m: string, cosa: string, si: bool): void { orbita.setModeOpt(m, cosa, si); }
        function backup(): void { orbita.openSheet("backup"); }
        function meteo(): void { orbita.openSheet("meteo"); }
        function riporta(): void { orbita.openSheet("riporta"); }
        function telefono(): void { orbita.openSheet("telefono"); }
        function telefonoManda(p: string): void { telefono.manda([p]); }
        function tema(m: string): void { Theme.setMode(m); }
        function accento(n: string): void { Theme.setAccent(n); }
        function sfondo(n: string): void { Theme.setWall(n); }
        function suoni(si: bool): void { orbita.setSounds(si); }
        function nome(n: string): void { orbita.displayName = n; }
        function appunti(): void { orbita.toggle("clip"); }
        function dischi(): void { if (orbita.drives.length) orbita.showDrive(orbita.driveSel); }
        function dockScegli(): void { orbita.closeAll(); orbita.dockEdit = true; }
        function dockApp(id: string, si: bool): void { if (!si || orbita.dockEntry(orbita.dockKey(id))) orbita.pinApp(id, si); }
        function astro(testo: string): void { if (testo === "ferma") voce.ferma(); else orbita.chiediAstro(testo); }
        function voce(modo: string): void { if (modo === "lascia") voce.lascia(); else if (modo === "chiudi") voce.chiudi(); else voce.premi(modo); }
        function cerca(t: string): void { orbita.closeAll(); orbita.daCercare = t; orbita.launcherOpen = true; }
        function cattura(): void { orbita.toggle("capture"); }
        function foto(file: string, immagine: string): void { shot.show(file, immagine); }
        function registra(si: bool): void { orbita.recording = si; }
        // stato in JSON, per le prove automatiche (prove/)
        function stato(): string {
            return JSON.stringify({ primo: orbita.onboardingOpen ? orbita.setupMap : null, lingua: Tr.codice, tasti: Tr.tasti, launcher: orbita.launcherOpen, fissate: orbita.dockApps.map(a => a.label), dockScegli: orbita.dockEdit, menu: orbita.dockMenu === null ? null : dockMenuPanel.spots, dischi: orbita.drives.map(d => [d.nome, d.tipo, d.stato]), disco: [drivesPanel.open, drivesPanel.state_, drivesPanel.cur ? drivesPanel.cur.nome : "", drivesPanel.said[drivesPanel.curId] || ""], appunti: orbita.clipOpen, copiati: orbita.clipCount, cattura: orbita.captureOpen, foto: shot.file, registra: orbita.recording, accento: Theme.accentName, sfondo: Theme.wall, nome: orbita.displayName, quick: orbita.quickOpen, overview: orbita.overviewOpen, trash: orbita.trashOpen, sheet: orbita.sheet,
                voce: [voce.stato, voce.titolo, voce.sotto, voce.risposta, voce.finita], agente: [voce.agente, voce.perche], cestino: orbita.trashCount, camion: orbita.truckRunning, scuro: Theme.dark, tema: Theme.themeMode, suoni: orbita.soundsOn, dnd: orbita.dnd, modo: orbita.mode, modi: orbita.modesOpen, modoFx: orbita.modeFx, pausa: orbita.pauseLeft > 0, modoFino: orbita.modeUntil, notteDa: orbita.nightFrom, notteOn: orbita.nightOn, modiDove: orbita.modesOpen && orbita.modesMap ? orbita.modesMap() : null, notte: orbita.nightNow,
                notifiche: orbita.notifLog.length, isola: orbita.lastNotif !== null, modifica: orbita.widgetEdit, blocco: lockScreen.locked, dock: orbita.dockMap,
                cestinoRect: [orbita.trashRect.x, orbita.trashRect.y, orbita.trashRect.width, orbita.trashRect.height] });
        }
    }

    // scrivania con cartelle e file (sotto il widget e le finestre)
    // sfondo animato (il pianeta e la luna che gira sull'orbita), sotto tutto
    Variants {
        model: Quickshell.screens
        Background { required property var modelData; screen: modelData; shell: orbita }
    }

    Desktop { shell: orbita }

    // su ogni schermo: island, barra (con stato e ora), widget
    Variants {
        model: Quickshell.screens
        Scope {
            id: perScreen
            required property var modelData
            Widgets { screen: perScreen.modelData; shell: orbita }
            Shelf { screen: perScreen.modelData; shell: orbita }
            Island { screen: perScreen.modelData; shell: orbita }
            // le finestre cominciano sotto il notch, quando lo schermo arriva fin lassù
            PanelWindow { screen: perScreen.modelData; visible: Tacca.alta(screen) > 0; anchors { top: true; left: true; right: true } implicitHeight: Tacca.alta(screen); color: "black"; WlrLayershell.namespace: "orbita-tacca"; WlrLayershell.layer: WlrLayer.Bottom; mask: Region {} }
        }
    }

    // pannelli solo sullo schermo principale
    Scrim { shell: orbita }
    Launcher { id: launcherPanel; shell: orbita }
    DockEdit { shell: orbita }
    DockMenu { id: dockMenuPanel; shell: orbita }
    Overview { shell: orbita }
    QuickSettings { shell: orbita; server: notifs }
    Lock { id: lockScreen; shell: orbita }

    // all'accensione si entra da soli (orbita-getty): la prima cosa che si vede è la schermata
    // di blocco con la password. Se la shell si riavvia riblocca solo se lo schermo era bloccato.
    FileView {
        id: bootFlag
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/orbita-avviato"
        blockLoading: true
        printErrors: false
    }
    Component.onCompleted: {
        const first = bootFlag.text().trim() !== "1";
        ready = true;
        if (Quickshell.env("XDG_RUNTIME_DIR") && first && !live && !senzaPassword) lockScreen.locked = true;
        else bootFlag.setText("1");
    }
    LazyLoader { active: orbita.onboardingOpen; Onboarding { shell: orbita } }    // si usa una volta: in memoria solo mentre è aperta
    Trash { shell: orbita }
    Modes { shell: orbita }
    Clip { shell: orbita }
    Capture { shell: orbita }
    Drives { id: drivesPanel; shell: orbita }
    Shot { id: shot; shell: orbita }
    Astro { id: voce; shell: orbita }
    Agenda {}
    ModeWave { id: wave; shell: orbita }
    Updates { id: updates; shell: orbita }
    Backup { shell: orbita }
    Riporta { shell: orbita }
    Telefono { id: telefono; shell: orbita }
    Meteo { id: meteo; shell: orbita }
    Password { shell: orbita }
    Truck { shell: orbita }
    Genie { id: genie; shell: orbita }
}
