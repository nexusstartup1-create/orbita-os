import QtQuick
import Quickshell
import Quickshell.Io

// I promemoria di Astro: quando ne scade uno (agenda.json) chiama orbita-astro, che manda l'avviso. Niente demone: basta guardare l'ora.
Item {
    id: ag
    property var voci: []
    property bool pronta: false
    function leggi() { try { const v = JSON.parse(f.text() || "[]"); voci = Array.isArray(v) ? v : []; } catch (e) { voci = []; } guarda(); }
    function guarda() {
        if (!pronta || avvisa.running) return;
        const ora = Date.now() / 1000;
        if (voci.some(x => x && !x.detto && x.quando + (x.tutto ? 28800 : 0) - (x.prima || 0) * 60 <= ora)) avvisa.running = true;
    }
    FileView { id: f; path: Quickshell.env("HOME") + "/.config/orbita/agenda.json"; printErrors: false; watchChanges: true; onFileChanged: reload(); onLoaded: ag.leggi(); onLoadFailed: ag.voci = [] }
    Timer { interval: 8000; running: true; onTriggered: { ag.pronta = true; f.reload(); } }      // appena accesi si lascia arrivare la scrivania
    Timer { interval: 15000; running: ag.voci.length > 0; repeat: true; onTriggered: ag.guarda() }
    Process { id: avvisa; command: ["orbita-astro", "avvisa"] }
}
