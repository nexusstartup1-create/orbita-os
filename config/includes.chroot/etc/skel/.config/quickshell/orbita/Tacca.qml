pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// I MacBook con il notch: la goccia e l'isola non ci passano sopra, escono da lui.
// Linux di solito tiene spenta la striscia di schermo ai lati del notch: allora il bordo in alto sta appena sotto (alta: 0) e basta partire da lì.
// Se la striscia è accesa lo schermo è più alto di un 16:10, e la differenza è proprio l'altezza del notch.
// Per provarla su un altro computer:  echo si > ~/.config/orbita/notch   (no per spegnerla)
Singleton {
    id: t
    property bool mac: false
    property bool sempre: false
    function su(s) { return !!s && (sempre || mac && /^(eDP|DSI)/.test(s.name)); }
    function alta(s) { if (!su(s)) return 0; const d = Math.round(s.height - s.width * 0.625); return d > 4 && d < s.height * 0.06 ? d : 0; }
    function larga(s) { return su(s) ? Math.round(s.width * 0.126) : 0; }
    Process {
        running: true
        // 14 e 16 pollici dal 2021, Air dal 2022
        command: ["sh", "-c", 'n=$(cat ~/.config/orbita/notch 2>/dev/null); if [ "$n" = si ]; then echo sempre; elif [ "$n" != no ] && tr "\\0" "\\n" 2>/dev/null </proc/device-tree/compatible | grep -qE "^apple,j(314|316|413|414|415|416|504|513|514|516|604|613|614|615|616|713|715)"; then echo mac; fi']
        stdout: StdioCollector { onStreamFinished: { const r = text.trim(); t.sempre = r === "sempre"; t.mac = r === "mac"; } }
    }
}
