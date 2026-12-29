pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Qt.labs.folderlistmodel

// Orbita 0.5 · tutti i valori del design system (docs/design-system.md).
// Tema chiaro "cielo": superfici bianche, testo quasi nero, blu solo per ciò che è attivo.
// Tema scuro "notte": stesse superfici in blu notte. Con "auto" cambia da solo all'alba e al tramonto (orbita-tema).
Singleton {
    // ── Chiaro o scuro ── themeMode: "auto" | "chiaro" | "scuro"
    property string themeMode: "auto"
    property bool dark: false
    function setMode(m) { themeMode = m; themeProc.command = ["orbita-tema", m]; themeProc.running = true; }
    Process {
        id: themeProc
        command: ["orbita-tema"]
        stdout: StdioCollector { onStreamFinished: { const t = this.text.trim(); if (t === "scuro" || t === "chiaro") Theme.dark = t === "scuro"; } }
    }
    Timer { interval: 120000; running: true; repeat: true; triggeredOnStart: true; onTriggered: if (!themeProc.running) themeProc.running = true }
    FileView {
        path: Quickshell.env("HOME") + "/.config/orbita/tema"
        printErrors: false
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { const m = text().trim(); if (["auto", "chiaro", "scuro"].indexOf(m) >= 0) { Theme.themeMode = m; if (!themeProc.running) { themeProc.command = ["orbita-tema"]; themeProc.running = true; } } }
    }

    // come si chiama davvero, sulla tastiera di questo computer, il tasto che Linux chiama Super
    property string tasto: "Win"
    Process { running: true; command: ["sh", "-c", "[ \"$(uname -m)\" = aarch64 ] || grep -qi apple /sys/class/dmi/id/sys_vendor"]; onExited: c => Theme.tasto = c === 0 ? "Cmd" : "Win" }

    // Impostazioni → Accessibilità → Contrasto alto
    property bool alto: false
    FileView {
        id: contrastoFile
        path: Quickshell.env("HOME") + "/.config/orbita/contrasto"
        printErrors: false; watchChanges: true
        onFileChanged: reload()
        onLoaded: Theme.alto = text().trim() === "si"
        onLoadFailed: setText("no")          // deve esistere, altrimenti non ci si accorge quando cambia
    }

    // ── Colori (sezione 2) ──
    property color space950: dark ? "#1E2634" : "#FFFFFF"
    Behavior on space950 { ColorAnimation { duration: 900 } }
    property color surface900: dark ? "#161C27" : "#F8FBFF"
    Behavior on surface900 { ColorAnimation { duration: 900 } }
    property color surface800: dark ? "#273142" : "#EDF4FD"
    Behavior on surface800 { ColorAnimation { duration: 900 } }
    property color surface700: dark ? "#33405A" : "#D9E6F6"
    Behavior on surface700 { ColorAnimation { duration: 900 } }
    property color line: alto ? (dark ? "#8C9AB0" : "#6B7789") : dark ? "#364257" : "#DFE8F3"
    Behavior on line { ColorAnimation { duration: 900 } }
    property color ink: dark ? "#EEF2F9" : "#131A26"
    Behavior on ink { ColorAnimation { duration: 900 } }
    property color inkMuted: alto ? (dark ? "#DCE4F0" : "#2A3342") : dark ? "#AEB9CB" : "#4B5668"
    Behavior on inkMuted { ColorAnimation { duration: 900 } }
    property color inkSubtle: alto ? inkMuted : dark ? "#8F9BAF" : "#667286"
    Behavior on inkSubtle { ColorAnimation { duration: 900 } }
    // colore d'accento scelto dall'utente (configurazione iniziale): ~/.config/orbita/accento
    //   accento, accento chiaro, contenitore, testo sul contenitore
    readonly property var accents: ({
        blu:     ["#1F7CF0", "#3F97F7", "#D3E5FC", "#0B3A7A"],
        viola:   ["#7652F0", "#9479F6", "#E4DDFD", "#341C86"],
        verde:   ["#14995A", "#34B873", "#D0F0DF", "#0B4D2C"],
        arancio: ["#EA6A0C", "#F38A3A", "#FDE3CF", "#76350A"],
        rosa:    ["#DB3F78", "#E86A97", "#FADBE6", "#721639"],
        grafite: ["#3B4658", "#5A6577", "#DDE3EB", "#1B2330"]
    })
    readonly property var accentNames: ["blu", "viola", "verde", "arancio", "rosa", "grafite"]
    property string accentName: "blu"
    readonly property var accentSet: accents[accentName] || accents.blu
    readonly property color accent: accentSet[0]
    function setAccent(name) {
        if (!accents[name]) return;
        accentName = name;
        Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.config/orbita\" && printf %s \"$1\" > \"$HOME/.config/orbita/accento\" && orbita-accento \"$2\"", "sh", name, accents[name][0]]);
    }
    FileView {
        path: Quickshell.env("HOME") + "/.config/orbita/accento"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { const n = text().trim(); if (n !== "" && n !== Theme.accentName) Theme.accentName = n; }
    }
    // ── sfondo della scrivania: i tre di vetro hanno la versione di giorno e quella di notte, "mia:FILE" è una foto tua ──
    property string wall: "orizzonti"      // quello di chi non ha mai scelto
    readonly property string wallImage: wall === "" ? "" : wall.startsWith("mia:") ? "file://" + wall.slice(4).split("/").map(encodeURIComponent).join("/") : "file:///usr/share/backgrounds/orbita/" + wall + (dark ? "-notte.jpg" : "-giorno.jpg")
    function setWall(n) {
        if (!/^(orizzonti|incontro|lama|mia:\/.+)$/.test(n)) return;
        wall = n;
        Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.config/orbita\" && printf %s \"$1\" > \"$HOME/.config/orbita/sfondo\"", "sh", n]);
    }
    FileView {
        path: Quickshell.env("HOME") + "/.config/orbita/sfondo"
        watchChanges: true
        onFileChanged: reload()
        // quelli tolti nella 0.9.57 (orbita, segno, orbite, anelli, alba) diventano Orizzonti
        onLoaded: { const t = text().trim(), n = /^(orizzonti|incontro|lama|mia:\/.+)$/.test(t) ? t : "orizzonti"; if (n !== Theme.wall) Theme.wall = n; }
    }
    readonly property color inkOnAccent: "#FFFFFF"
    readonly property color accentSoft: accentSet[1]
    readonly property color success: "#16A05A"
    readonly property color warning: "#D98900"
    readonly property color danger: "#EC4C4C"
    readonly property color bene: dark ? "#3FCB8C" : "#14995A"      // riuscito, acceso, collegato
    readonly property color attento: dark ? "#FFB03A" : "#C97A00"   // da guardare
    readonly property color fumetto: dark ? "#0B1019" : "#1C2430"   // suggerimenti, con scritte bianche
    readonly property color binario: dark ? "#3A465B" : "#CBD5E2"   // la parte spenta di interruttori e cursori

    // shell scura (barra, notifiche) e isola
    readonly property color shell: "#1C2430"
    readonly property real shellAlpha: 0.42
    readonly property color inkOnShell: "#FFFFFF"
    readonly property color inkOnShellMuted: Qt.rgba(1, 1, 1, 0.78)
    readonly property color island: "#05070C"
    readonly property color terminal: "#0B0F17"

    // ── Tipografia (sezione 3) ──
    // Space Grotesk e Manrope sono nella ISO in /usr/share/fonts/truetype/orbita-bundled (OFL)
    readonly property string fontDisplay: "Space Grotesk"
    readonly property string fontUi: "Manrope"
    readonly property string fontMono: "JetBrains Mono"

    // ── Spazi e raggi (sezione 4) ──
    // Impostazioni → Accessibilità → Meno movimento
    readonly property bool fermo: segnoFermo.count > 0
    FolderListModel { id: segnoFermo; folder: "file://" + Quickshell.env("HOME") + "/.config/orbita"; nameFilters: ["meno-movimento"]; showDirs: false }
    // ── Misure del disegno (REGOLE-DESIGN.md) ── gli stessi nomi e valori in Ui.qml (app), Theme.qml (scrivania) e P.qml (Cometa):
    // le controlla prove/misura-design.py. Quello che è tutto tondo non ha una misura sua: radius: height / 2
    readonly property int rXs: 6             // etichette, quadratini, barrette
    readonly property int rS: 10             // righe, pulsanti con la sola icona, suggerimenti
    readonly property int rM: 14             // caselle, voci di lato, menu
    readonly property int rL: 18             // riquadri e tessere
    readonly property int rXl: 22            // fogli, colonne, testate, finestrelle
    readonly property int rFinestra: 28      // pannelli della scrivania
    readonly property int margine: 10        // aria intorno ai fogli e alle colonne
    readonly property int hMini: 28          // pulsanti dentro una riga stretta
    readonly property int hPiccolo: 32       // pulsanti dentro un riquadro
    readonly property int hNormale: 36       // pulsanti, campi, scelte
    readonly property int hGrande: 42        // la cosa principale di una pagina, ricerche in cima a una colonna
    readonly property int tMini: 11          // numeretti
    readonly property int tNota: 12          // spiegazioni
    readonly property int tVoce: 13          // pulsanti, menu
    readonly property int tTesto: 14         // testo e campi
    readonly property int tCapo: 16          // titolo di un riquadro
    readonly property int tTitolo: 18        // titolo di una finestrella o di una parte
    readonly property int tPagina: 22        // titolo di una pagina
    readonly property int tTestata: 28       // titolo in una testata; più grande solo per orologi e copertine
    // movimento: con «Meno movimento» è tutto subito
    readonly property int rapido: fermo ? 0 : 90        // premere, passarci sopra
    readonly property int breve: fermo ? 0 : 160        // cambiare stato, comparire
    readonly property int medio: fermo ? 0 : 240        // aprire, spostarsi
    readonly property int lungo: fermo ? 0 : 420        // pannelli grandi, scene brevi
    readonly property real premuto: 0.96     // quanto si stringe quello che si preme
    // le molle: viva per quello che si preme o si tocca, calma per quello che si sposta
    readonly property real mollaViva: 5
    readonly property real frenoVivo: 0.4
    readonly property real mollaCalma: 3.4
    readonly property real frenoCalmo: 0.32
    readonly property int radiusSm: rS       // nomi di prima
    readonly property int radiusMd: rL
    readonly property int radiusLg: rXl
    readonly property int radiusWindow: rFinestra
    readonly property int screenMargin: 12
    readonly property int barHeight: 60
    readonly property int barRadius: 20

    // ── Vetro (sezione 5) ── 0 = più trasparente, 1 = più coprente
    property real glass: 0.5
    readonly property real glassLight: 0.45 + glass * 0.2     // bianco 55% con glass = 0.5
    readonly property real glassDark: shellAlpha + (glass - 0.5) * 0.3

    readonly property string wallpaper: "file:///usr/share/backgrounds/orbita/orbita.png"

    function alpha(c, a) { if (typeof c === "string") c = Qt.color(c); return Qt.rgba(c.r, c.g, c.b, a); }

    // ── Nomi della 0.4 (Material) mappati sul tema nuovo ──
    // Li usano i componenti non ancora riscritti: non aggiungerne di nuovi.
    readonly property color p: accent
    readonly property color onp: inkOnAccent
    readonly property color pc: dark ? Qt.rgba(accent.r * 0.42 + 0.06, accent.g * 0.42 + 0.07, accent.b * 0.42 + 0.1, 1) : accentSet[2]
    readonly property color onpc: dark ? "#EAF2FF" : accentSet[3]
    property color scnt: dark ? "#2A3547" : "#E3ECF8"
    Behavior on scnt { ColorAnimation { duration: 900 } }
    property color onscnt: dark ? "#D6E2F5" : "#1B2A40"
    Behavior on onscnt { ColorAnimation { duration: 900 } }
    readonly property color tert: "#26B5C0"
    readonly property color ontert: "#FFFFFF"
    readonly property color surf: surface900
    property color sc1: dark ? "#1A2130" : "#F3F7FC"
    Behavior on sc1 { ColorAnimation { duration: 900 } }
    property color sc2: dark ? "#1E2634" : "#FFFFFF"
    Behavior on sc2 { ColorAnimation { duration: 900 } }
    readonly property color sc3: surface800
    readonly property color onsurf: ink
    readonly property color onsurfv: inkMuted
    readonly property color outv: line
    property color wbg: dark ? "#0D1526" : "#D3E4F5"
    Behavior on wbg { ColorAnimation { duration: 900 } }
    readonly property color onwall: ink
    readonly property string font: fontUi
    readonly property string mono: fontMono
}
