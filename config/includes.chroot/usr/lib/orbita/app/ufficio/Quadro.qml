import QtQuick

// Una diapositiva in proiezione: strati fermi e pezzi che entrano, ognuno con la sua animazione.  passo = quanti clic sono già passati
Item {
    id: q
    property var dati: null                 // {forma, cambio, passi, strati: [{u, x, y, w, h, clic, dopo, dura, come, verso}]}
    property int passo: 0
    property bool subito: false             // tutto già al suo posto (si torna indietro)
    readonly property int passi: dati ? dati.passi : 0
    readonly property bool pronta: { if (!dati) return false; for (let i = 0; i < pezzi.count; i++) { const p = pezzi.itemAt(i); if (p && !p.carica) return false; } return pezzi.count === dati.strati.length; }
    property bool via: false                // le animazioni partono solo quando la diapositiva è arrivata
    Item {
        id: foglio
        readonly property real f: q.dati ? q.dati.forma : 1.7778
        anchors.centerIn: parent; width: Math.min(q.width, q.height * f); height: width / f; clip: true
        Repeater {
            id: pezzi
            model: q.dati ? q.dati.strati : []
            Item {
                id: p
                required property var modelData
                readonly property bool carica: im.status === Image.Ready
                readonly property string come: modelData.come
                readonly property bool fermo: modelData.clic < 0
                readonly property bool mosso: q.via && q.passo >= modelData.clic
                property real k: fermo || q.subito ? 1 : 0
                readonly property bool tendina: /wipe|blinds|box|circle|wheel|split|strips|wedge|peek/.test(come)
                readonly property bool sale: /ascend|rise|float|descend|fly|crawl|ease/.test(come)
                readonly property bool cresce: /zoom|grow|expand|stretch|compress|swivel|bounce|center/.test(come)
                readonly property string verso: modelData.verso
                readonly property real lontano: /fly|crawl/.test(come) ? 0.5 : 0.055
                x: modelData.x * foglio.width + (sale && /left/.test(verso) ? -1 : sale && /right/.test(verso) ? 1 : 0) * (1 - k) * foglio.width * lontano
                y: modelData.y * foglio.height + (!sale || /left|right/.test(verso) ? 0 : /descend/.test(come) || /top/.test(verso) ? -1 : 1) * (1 - k) * foglio.height * lontano
                width: modelData.w * foglio.width; height: modelData.h * foglio.height
                opacity: tendina ? (k > 0 ? 1 : 0) : /appear/.test(come) ? (k > 0 ? 1 : 0) : Math.min(1, k * 1.25)
                scale: cresce ? 0.82 + 0.18 * k : 1
                Item {      // la tendina scopre da un lato
                    readonly property bool su: /top|bottom|vertical/.test(p.verso)
                    readonly property real c: p.tendina ? p.k : 1
                    clip: p.tendina && p.k < 1
                    width: su ? parent.width : parent.width * c; height: su ? parent.height * c : parent.height
                    x: /from-right/.test(p.verso) ? parent.width - width : 0; y: /from-bottom/.test(p.verso) ? parent.height - height : 0
                    Image { id: im; x: -parent.x; y: -parent.y; width: p.width; height: p.height; source: p.modelData.u; cache: false; asynchronous: true; smooth: true }
                }
                onMossoChanged: if (mosso && !fermo && !q.subito) entra.restart()
                SequentialAnimation { id: entra; PauseAnimation { duration: p.modelData.dopo } NumberAnimation { target: p; property: "k"; from: 0; to: 1; duration: p.modelData.dura; easing.type: Easing.OutCubic } }
                function finisci() { if (!fermo && modelData.clic <= q.passo) { entra.stop(); k = 1; } }
                readonly property bool gira: entra.running
            }
        }
    }
    function inMoto() { for (let i = 0; i < pezzi.count; i++) if (pezzi.itemAt(i).gira) return true; return false; }
    function finisci() { for (let i = 0; i < pezzi.count; i++) pezzi.itemAt(i).finisci(); }
}
