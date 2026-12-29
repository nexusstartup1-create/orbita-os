pragma Singleton
import QtQuick

// Colori, caratteri e simboli di Cometa (gli stessi del design system di Orbita)
QtObject {
    property color accent: "#1F7CF0"
    property bool dark: false          // scheda privata
    property bool tor: false           // finestra Tor: blu notte, si riconosce subito
    property color site: accent        // colore del sito aperto: la cornice ne prende un po'
    Behavior on site { ColorAnimation { duration: 420; easing.type: Easing.OutCubic } }
    readonly property color comet: "#FF8A1E"

    readonly property color bg: dark ? "#0B0F17" : "#EEF3FA"
    // cornice della finestra: un grigio-azzurro appena tinto col colore d'accento
    readonly property color frame: tor ? "#0B173A" : dark ? Qt.tint("#10131B", Qt.rgba(site.r, site.g, site.b, 0.13)) : Qt.tint("#E6ECF5", Qt.rgba(site.r, site.g, site.b, 0.17))
    readonly property color strip: dark ? "#16181E" : "#E2E7EE"
    readonly property color toolbar: tor ? "#1C2F68" : dark ? "#2A2D35" : "#FFFFFF"
    readonly property color field: tor ? "#15244F" : dark ? "#1E2128" : Qt.rgba(1, 1, 1, 0.72)
    readonly property color fieldHover: tor ? "#1A2B5C" : dark ? "#252830" : Qt.rgba(1, 1, 1, 0.92)
    readonly property color tabHover: dark ? Qt.rgba(1, 1, 1, 0.07) : Qt.rgba(0.08, 0.15, 0.3, 0.07)
    readonly property color sep: dark ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(0.08, 0.15, 0.3, 0.16)
    // lo scudo: arancio caldo, come una cometa
    readonly property color shieldTone: "#F57A14"
    readonly property color shieldDark: "#D9610A"
    readonly property color chrome: dark ? "#141A24" : "#F8FBFF"
    readonly property color chrome2: dark ? "#10151E" : "#EDF4FD"
    readonly property color card: tor ? "#13234F" : dark ? "#1C2430" : "#FFFFFF"
    readonly property color hover: dark ? Qt.rgba(1, 1, 1, 0.08) : "#E3ECF8"
    readonly property color line: dark ? Qt.rgba(1, 1, 1, 0.10) : "#DFE8F3"
    readonly property color ink: dark ? "#F1F4F9" : "#131A26"
    readonly property color muted: dark ? Qt.rgba(1, 1, 1, 0.66) : "#4B5668"
    readonly property color subtle: dark ? Qt.rgba(1, 1, 1, 0.42) : "#7C8799"
    readonly property color good: "#16A05A"
    readonly property color warn: "#D98900"
    readonly property color bad: "#EC4C4C"
    readonly property color violet: "#7652F0"

    property bool fermo: false         // Accessibilità → Meno movimento (lo dice Main)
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

    readonly property string display: "Space Grotesk"
    readonly property string ui: "Manrope"

    // meteo: codice WMO -> [testo, simbolo]
    function weatherInfo(code, day) {
        if (code === 0) return ["Sereno", day ? sun : moon];
        if (code <= 2) return ["Poco nuvoloso", day ? cloudSun : cloud];
        if (code === 3) return ["Nuvoloso", cloud];
        if (code === 45 || code === 48) return ["Nebbia", fog];
        if (code >= 51 && code <= 67) return ["Pioggia", rain];
        if (code >= 71 && code <= 77) return ["Neve", snow];
        if (code >= 80 && code <= 82) return ["Rovesci", rain];
        if (code === 85 || code === 86) return ["Neve", snow];
        if (code >= 95) return ["Temporale", storm];
        return ["", cloud];
    }
    // sfondi a colori per la nuova scheda
    readonly property var backdrops: ({
        nasa: ["#070B22", "#12143A", "#2A1246"],
        orbita: ["#1B3A6B", "#0C1A33"],
        aurora: ["#1B1446", "#5B2A9C", "#E0557F"],
        oceano: ["#06325E", "#0E6BA8", "#3CC3C9"],
        notte:  ["#05070C", "#111A2E"],
        alba:   ["#FF9A6B", "#F2657E", "#6B4BC4"]
    })

    function alpha(c, a) { const k = Qt.lighter(c, 1.0); return Qt.rgba(k.r, k.g, k.b, a); }

    // simboli (griglia 24)
    readonly property string back: "M15 5l-7 7 7 7"
    readonly property string fwd: "M9 5l7 7-7 7"
    readonly property string reload: "M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5"
    readonly property string stop: "M6 6l12 12M18 6L6 18"
    readonly property string close: "M7 7l10 10M17 7L7 17"
    readonly property string plus: "M12 5v14M5 12h14"
    readonly property string onion: "M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM12 5.5a6.5 6.5 0 1 0 6.5 6.5M12 2a10 10 0 1 0 10 10M18.5 5.5h.01"
    readonly property string search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4"
    readonly property string shield: "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"
    readonly property string shieldCheck: "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 12l2 2 4-4"
    readonly property string shieldOff: "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 9l6 6M15 9l-6 6"
    readonly property string lock: "M7 11h10v9H7zM9 11V8a3 3 0 0 1 6 0v3"
    readonly property string unlock: "M7 11h10v9H7zM9 11V8a3 3 0 0 1 5.8-1"
    readonly property string star: "M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"
    readonly property string mask: "M3 9c3-2 6-2 9 0 3-2 6-2 9 0v1c0 3-2 5-4.5 5S13 13 12 12c-1 1-2 3-4.5 3S3 13 3 10zM7.5 10.5h.01M16.5 10.5h.01"
    readonly property string down: "M12 4v11M7 10l5 5 5-5M5 20h14"
    readonly property string dots: "M5 12h.01M12 12h.01M19 12h.01"
    readonly property string globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"
    readonly property string eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"
    readonly property string cookie: "M12 3a9 9 0 1 0 9 9 3 3 0 0 1-3-3 3 3 0 0 1-3-3 3 3 0 0 1-3-3zM8.5 10.5h.01M15 15h.01M10 16h.01"
    readonly property string trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"
    readonly property string camera: "M4 8h3l2-3h6l2 3h3v11H4zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z"
    readonly property string mic: "M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3"
    readonly property string pin: "M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11zM12 7.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"
    readonly property string bell: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0"
    readonly property string screen: "M3 5h18v12H3zM8 21h8M12 17v4"
    readonly property string warnTri: "M12 4l9 16H3zM12 10v4M12 17h.01"
    readonly property string file: "M6 3h8l4 4v14H6zM14 3v4h4"
    readonly property string folder: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"
    readonly property string shieldFill: "M12 2.5l8 3.2v5.6c0 5.3-3.4 8.8-8 10.7-4.6-1.9-8-5.4-8-10.7V5.7z"
    readonly property string check: "M8.5 12.2l2.4 2.4 4.6-4.8"
    readonly property string menu: "M4 7h16M4 12h16M4 17h16"
    readonly property string chevron: "M9 6l6 6-6 6"
    readonly property string palette: "M12 3a9 9 0 1 0 0 18c1 0 1.5-.7 1.5-1.5 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.8.7-1.5 1.5-1.5H16a5 5 0 0 0 5-5c0-4.4-4-7.8-9-7.8zM7.5 11.5h.01M10.5 7.5h.01M15 8h.01"
    readonly property string sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"
    readonly property string moon: "M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"
    readonly property string cloud: "M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19 10a4 4 0 0 1 0 8z"
    readonly property string cloudSun: "M8 3v1.5M3.5 7.5H5M4.8 4.3l1 1M12.2 4.3l-1 1M10.9 9.5A4 4 0 0 0 5.4 10M8 20a4 4 0 1 1 .9-7.9A5 5 0 0 1 18 13a3.5 3.5 0 0 1 0 7z"
    readonly property string rain: "M7 15a5 5 0 1 1 1-9.9A6 6 0 0 1 19 7a4 4 0 0 1 0 8M8 18l-1 3M12 18l-1 3M16 18l-1 3"
    readonly property string snow: "M7 14a5 5 0 1 1 1-9.9A6 6 0 0 1 19 6a4 4 0 0 1 0 8M8 18h.01M12 20h.01M16 18h.01M10 22h.01M14 22h.01"
    readonly property string fog: "M4 10h16M2 14h20M6 18h12M7 6h10"
    readonly property string storm: "M7 15a5 5 0 1 1 1-9.9A6 6 0 0 1 19 7a4 4 0 0 1 0 8M13 13l-3 5h4l-3 5"
    readonly property string image: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 9h.01"
    readonly property string sliders: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4"
    readonly property string sparkle: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"
}
