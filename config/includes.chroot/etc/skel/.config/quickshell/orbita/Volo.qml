import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

// La scena degli aggiornamenti, grande quanto la finestra. A terra: la base di lancio su un pianeta piccolo, col numero della versione nel cielo.
// Quando si installa: conto alla rovescia, i bracci rientrano, il razzo parte e resta in primo piano mentre il mondo scorre; ogni passo finito è una
// spinta con un giro su sé stesso. In fondo il pianeta nuovo si avvicina, il razzo ci atterra e compare la versione appena installata.
//   fase: "fermo" (hai l'ultima) · "cerca" · "pronto" (c'è una versione) · "volo" · "arrivo" (installata) · "guasto" (server spento, errore)
Item {
    id: v
    property string fase: "fermo"
    property int passo: 0                     // il passo in corso, da 1 a tappe (0: sta scaricando)
    property int tappe: 6
    property bool attiva: visible
    property bool attesa: false               // si aspetta la password: motori spenti
    property string versione                  // il numero gigante quando si è a terra
    readonly property bool vola: fase === "volo" || fase === "arrivo"
    readonly property int fatti: fase === "arrivo" ? tappe : Math.max(0, passo - 1)
    // tutto dipende da pochi orologi, che vanno avanti solo quando la finestra si vede
    property real t: 0
    property real lancio: 0                   // secondi dall'accensione: 0–1.9 conto alla rovescia, poi si sale
    property real atterra: 0                  // secondi dall'inizio della discesa
    property real q: 0                        // quanta strada è fatta, 0–1: è anche la percentuale
    property real qv: 0
    property real sosta: 0                    // da quanto dura questo passo: dentro a un passo lungo si avanza piano, senza mai arrivare al successivo
    property real colpo: 9                    // secondi dall'ultima spinta
    property real strada: 0                   // quanto cielo è passato
    readonly property bool arrivato: atterra > 3.9
    function riparti() { lancio = 0; atterra = 0; q = 0; qv = 0; sosta = 0; colpo = 9; }
    function riprendi(p) { riparti(); lancio = 60; q = Math.max(0, p - 1) / tappe + 0.06; }    // la scrivania si è riavviata a metà viaggio
    onVolaChanged: if (!vola) riparti()
    onPassoChanged: sosta = 0
    onFattiChanged: if (vola && fatti > 0 && lancio > 6 && atterra === 0) colpo = 0
    FrameAnimation {
        running: v.attiva
        onTriggered: {
            const d = Math.min(0.05, frameTime);
            v.t += d; v.colpo += d;
            v.strada += d * v.su * (1 - v.giu) * (0.20 + 0.75 * v.spinta);
            if (!v.vola || v.attesa) return;
            v.lancio += d; v.sosta += d;
            const meta = v.fase === "arrivo" && v.lancio > 6 ? 1 : Math.min(0.99, (v.fatti + 0.86 * (1 - Math.exp(-v.sosta / 22))) / v.tappe);
            // una molla smorzata: parte e arriva piano, e non torna mai indietro
            const w = v.fase === "arrivo" ? 2.6 : 1.7;
            v.qv = Math.max(0, v.qv + d * (w * w * (meta - v.q) - 2 * w * v.qv)); v.q = Math.min(1, v.q + v.qv * d);
            if (v.fase === "arrivo" && v.lancio > 7.5 && v.q > 0.985) { v.q = 1; v.atterra += d; }
        }
    }
    readonly property real motori: !vola || attesa ? 0 : liscio(lancio, 0.7, 1.9) * (1 - liscio(atterra, 3.55, 3.95))      // si accendono durante il conto
    function liscio(x, a, b) { const k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); }
    function fascia(x, a, b, c, d) { return liscio(x, a, b) * (1 - liscio(x, c, d)); }
    function mesc(a, b, k) { return Qt.rgba(a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k, 1); }
    function caso(n) { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
    readonly property real su: liscio(lancio, 1.8, 5.2)                                     // il decollo
    readonly property real giu: liscio(atterra, 1.3, 3.9)                                   // la discesa
    readonly property real alto: liscio(lancio, 3.4, 8.5) * (1 - liscio(atterra, 0.9, 2.8)) // dall'aria allo spazio, e ritorno
    readonly property real spinta: liscio(colpo, 0, 0.35) * (1 - liscio(colpo, 0.9, 2.0))
    readonly property real assetto: 17 * liscio(lancio, 4.2, 7.5) * (1 - liscio(atterra, 0.2, 1.5)) + alto * Math.sin(t * 0.6) * 2.4
    readonly property real cx: width * 0.485
    readonly property real scala: Math.max(1080, width * 1.08) / 1800
    readonly property real suolo: height - 208 * scala         // dove poggia il razzo

    Rectangle { id: forma; anchors.fill: parent; radius: 32; visible: false; layer.enabled: true }
    Item {
        anchors.fill: parent
        layer.enabled: true; layer.smooth: true
        layer.effect: MultiEffect { maskEnabled: true; maskSource: forma; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0 }

        // il cielo: l'ora blu prima dell'alba, poi il buio
        Rectangle { anchors.fill: parent; gradient: Gradient {
            GradientStop { position: 0; color: v.mesc(Qt.color("#060B26"), Qt.color("#02040F"), v.alto) }
            GradientStop { position: 0.42; color: v.mesc(Qt.color("#12308F"), Qt.color("#060B24"), v.alto) }
            GradientStop { position: 0.68; color: v.mesc(Qt.color("#3F7BF0"), Qt.color("#0A1440"), v.alto) }
            GradientStop { position: 0.84; color: v.mesc(Qt.color("#FFC08C"), Qt.color("#101E5C"), v.alto) } } }
        // stelle: in viaggio corrono lungo la rotta del razzo, sempre più lunghe; le vicine più svelte delle lontane
        Item {
            id: cielo
            readonly property real lato: Math.hypot(v.width, v.height)
            width: lato; height: lato; anchors.centerIn: parent; rotation: v.assetto
            readonly property real corsa: v.su * v.motori * (1 - v.giu)
            Repeater {
                model: 130
                Rectangle {
                    required property int index
                    readonly property real k: v.caso(index * 3 + 2)
                    readonly property real base: index % 13 === 0 ? 2.8 : 1.7
                    x: v.caso(index * 3) * cielo.lato; y: ((v.caso(index * 3 + 1) + v.strada * (0.10 + 0.9 * k * k)) % 1) * (cielo.lato + 120) - 100
                    width: base; height: base + cielo.corsa * k * k * (30 + 130 * v.spinta); radius: base / 2
                    color: index % 8 === 0 ? "#FFD3A0" : "white"
                    opacity: (0.20 + 0.65 * v.caso(index * 3 + 5)) * (0.75 + 0.25 * Math.sin(v.t * (1 + k * 2) + index)) * Math.max(v.alto, 1 - Math.min(1, y / (cielo.lato * 0.56)))
                }
            }
        }
        Repeater { model: 3; Rectangle { required property int index; readonly property real d: 1500 + index * 230; width: d; height: d; radius: d / 2; x: v.cx - d / 2; y: v.suolo - 80 - index * 96 + v.su * 900; visible: v.su < 1; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14 - index * 0.03) } }

        // ── quello che si incontra per strada ──
        Cosa { nome: "gigante"; size: 330; visible: opacity > 0; opacity: v.alto * v.fascia(v.q, 0.34, 0.44, 0.66, 0.80); x: v.width * 0.74 - 165 + Math.sin(v.t * 0.3) * 6; y: v.height * (0.36 + (v.q - 0.50) * 2.2) - 165 + Math.sin(v.t * 0.5) * 5 }
        Cosa { nome: "satellite"; size: 150; visible: opacity > 0; opacity: v.alto * v.fascia(v.q, 0.17, 0.24, 0.42, 0.50); x: v.width * 0.76 - 75 + Math.sin(v.t * 0.35) * 14; y: v.height * (0.30 + (v.q - 0.333) * 3.4) - 75; rotation: Math.sin(v.t * 0.4) * 9 }
        Repeater {
            model: 7
            Cosa { required property int index; readonly property real k: v.caso(index + 40)
                   nome: "asteroide"; size: 34 + 62 * k; visible: opacity > 0; opacity: v.alto * v.fascia(v.q, 0.54, 0.64, 0.74, 0.86); rotation: v.t * (14 + 26 * k) * (index % 2 ? 1 : -1) + index * 50
                   x: v.width * (0.30 + 0.68 * ((index * 0.381 + 0.1) % 1)); y: ((v.caso(index + 60) + v.t * (0.05 + 0.09 * k)) % 1) * (v.height + 200) - 120 }
        }
        // il pianeta nuovo: prima un punto, poi riempie il cielo
        Item {
            readonly property real k: v.liscio(v.q, 0.62, 1.0)
            readonly property real vicino: v.liscio(v.atterra, 0, 1.7)
            readonly property real d: 60 + 330 * k * k + 1500 * vicino * vicino
            visible: opacity > 0; opacity: v.liscio(v.lancio, 4, 8) * v.liscio(v.q, 0.60, 0.70) * (1 - v.liscio(v.atterra, 1.0, 1.7))
            x: v.width * (0.86 - 0.05 * k - 0.31 * vicino) - d / 2; y: v.height * (0.12 + 0.18 * k + 0.75 * vicino) - d / 2 + Math.sin(v.t * 0.8) * 4; width: d; height: d
            Repeater { model: 3; Rectangle { required property int index; anchors.centerIn: parent; width: parent.d * (0.92 + index * 0.16) + 6 * Math.sin(v.t * 1.4 + index); height: width; radius: width / 2; color: Qt.rgba(0.35, 0.62, 1, 0.13 - index * 0.035) } }
            Cosa { nome: "meta"; size: parent.d }
        }

        // ── il numero, scritto nel cielo ──
        Text {
            id: num
            x: 42; y: v.height * 0.105
            readonly property bool conta: v.vola && !v.attesa && v.lancio < 1.8
            text: conta ? 3 - Math.floor(v.lancio / 0.6) : v.vola && !(v.arrivato && v.versione !== "") ? Math.floor(v.q * 100 + 0.01) + "%" : v.versione
            // ogni cifra del conto, e la versione all'arrivo, entrano con un colpetto
            readonly property real nato: conta ? v.lancio % 0.6 : v.arrivato ? v.atterra - 3.9 : 9
            transformOrigin: Item.Left; scale: 1 + 0.16 * Math.exp(-nato * 9) * Math.cos(nato * 16)
            font.features: ({ "tnum": 1 })
            font.family: Theme.fontDisplay; font.weight: Font.Bold; font.pixelSize: Math.round(Math.min(168, v.width * 0.187)); font.letterSpacing: -5
            color: "white"; opacity: 0.97
            layer.enabled: true; layer.smooth: true; layer.textureSize: Qt.size(width * 2, height * 2)
            layer.effect: MultiEffect { maskEnabled: true; maskSource: sfuma; maskThresholdMin: 0.0; maskSpreadAtMin: 1.0 }
        }
        Item { id: sfuma; width: num.width; height: num.height; visible: false; layer.enabled: true
               Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0.25; color: "white" } GradientStop { position: 0.95; color: Qt.rgba(1, 1, 1, 0.30) } } } }

        // ── la base di lancio ──
        Rectangle { visible: v.su < 1; readonly property real d: 700; width: d; height: d * 0.36; radius: height / 2; x: v.cx - d / 2; y: v.suolo - 70 + v.su * 900; color: Qt.rgba(1, 0.75, 0.5, 0.10) }
        Item {
            id: terra
            visible: v.su < 1; width: parent.width; height: parent.height; y: v.su * 900
            Image { source: "file:///usr/lib/orbita/app/ui/3d/base.png"; width: 1800 * v.scala; height: sourceSize.width > 0 ? width * sourceSize.height / sourceSize.width : 0; x: v.cx - width / 2; anchors.bottom: parent.bottom; smooth: true; mipmap: true; asynchronous: true }
            // i due bracci: prima di partire rientrano nella torre
            Item {
                readonly property real via: v.liscio(v.lancio, 0.5, 1.5)
                clip: true; x: v.cx - 214 * v.scala; width: 160 * v.scala; height: 200 * v.scala; y: parent.height - 500 * v.scala
                Image { source: "file:///usr/lib/orbita/app/ui/3d/braccio.png"; width: 1800 * v.scala; height: 760 * v.scala; x: -686 * v.scala - 140 * v.scala * parent.via; y: -260 * v.scala; smooth: true; mipmap: true; asynchronous: true }
            }
            // la luce in cima alla torre
            Rectangle { x: v.cx - 259 * v.scala - width / 2; y: v.height - 604 * v.scala - height / 2; width: 30; height: 30; radius: 15; color: Qt.rgba(1, 0.55, 0.15, 0.5); opacity: Math.max(0, Math.sin(v.t * 2.4)) }
            Cosa { visible: v.fase === "fermo"; nome: "bandiera"; size: 96; x: v.cx + 112; y: v.suolo - 76 }
            Cosa { visible: v.fase === "guasto"; nome: "presa"; size: 104; x: v.cx + 112; y: v.suolo - 76 }
            Cosa { visible: v.fase === "cerca"; nome: "lente"; size: 100; x: v.cx + 104 + Math.cos(v.t * 2.2) * 20; y: v.suolo - 150 + Math.sin(v.t * 2.2) * 15 }
        }
        // ── il pianeta nuovo, visto da vicino: sale incontro al razzo ──
        Item {
            visible: v.atterra > 1; width: parent.width; height: parent.height; y: (1 - v.liscio(v.atterra, 1.3, 3.3)) * 620
            Image { source: "file:///usr/lib/orbita/app/ui/3d/arrivo.png"; width: 1800 * v.scala; height: 760 * v.scala; x: v.cx - width / 2; anchors.bottom: parent.bottom; smooth: true; mipmap: true; asynchronous: true }
            Cosa { nome: "bandiera"; size: 104; x: v.cx + 128; y: v.suolo - 82; transformOrigin: Item.Bottom; readonly property real k: Math.max(0, v.atterra - 4.5); scale: k > 0 ? 1 - Math.exp(-k * 7) * Math.cos(k * 11) : 0; rotation: Math.sin(v.t * 1.3) * 1.2 }
        }
        // il vapore: un filo prima di partire, un'onda bianca che si allarga al decollo e uno sbuffo quando si atterra
        Repeater {
            model: 26
            Cosa {
                required property int index
                readonly property real polvere: v.fascia(v.atterra, 2.9, 3.6, 4.0, 5.4)
                readonly property real forza: Math.max(v.motori * (1 - v.liscio(v.lancio, 3.4, 5.4)), polvere)
                readonly property real k: (v.t * (v.vola ? 0.55 : 0.22) + index / 26) % 1
                readonly property int lato: index % 2 ? 1 : -1
                nome: "nuvola"; size: 26 + k * (38 + 130 * forza); rotation: lato * k * 50
                visible: opacity > 0.01; opacity: (1 - k) * Math.min(1, k * 8) * (forza > 0 ? 0.95 * Math.min(1, forza * 1.6) : v.fase === "pronto" && index % 4 === 0 ? 0.5 : 0)
                x: v.cx + lato * (20 + k * (60 + 330 * forza) * (0.45 + 0.55 * v.caso(index))) - size / 2
                y: v.suolo + 6 - size / 2 - k * 46 * v.caso(index + 9) + (v.atterra > 0 ? 0 : v.su * 900)
            }
        }
        // l'ombra scura sotto alle scritte
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 190; opacity: v.vola ? 1 : 0.55; gradient: Gradient { GradientStop { position: 0; color: Qt.rgba(0.02, 0.06, 0.26, 0) } GradientStop { position: 1; color: Qt.rgba(0.02, 0.06, 0.26, 0.62) } } }

        // nuvole lontane, dietro al razzo
        Repeater { model: 5; delegate: nube; }
        // ── il razzo ──
        Item {
            id: razzo
            readonly property real lato: 262 + 14 * v.su * (1 - v.giu)
            readonly property real trema: v.motori * (1 - 0.7 * v.alto) + 0.6 * v.spinta
            readonly property real via: v.su * (1 - v.giu)
            // il peso: si schiaccia un attimo prima di staccarsi, e quando tocca terra
            readonly property real tocco: Math.max(0, v.atterra - 3.9)
            readonly property real molla: 0.05 * v.fascia(v.lancio, 1.2, 1.75, 1.8, 2.3) + (tocco > 0 ? 0.09 * Math.exp(-tocco * 5) * Math.sin(tocco * 17) : 0)
            width: lato; height: lato
            x: v.cx + (v.width * 0.565 - v.cx) * via - lato / 2 + trema * Math.sin(v.t * 41) * 1.5 + v.alto * Math.sin(v.t * 0.7) * 9
            y: (v.suolo - 122) * (1 - via) + (v.height * 0.49 - 34 * v.spinta) * via - lato / 2 - 190 * v.fascia(v.atterra, 0.6, 1.9, 1.9, 3.9) + trema * Math.sin(v.t * 53) * 1.1 + v.alto * Math.sin(v.t * 0.9) * 7
            rotation: v.assetto + v.fascia(v.atterra, 1.2, 2.2, 2.4, 3.7) * Math.sin(v.atterra * 4) * 3
            // gli sbuffi che restano indietro
            Repeater {
                model: 12
                Cosa {
                    required property int index
                    readonly property real k: (v.t * (0.75 + 0.5 * v.spinta) + index / 12) % 1
                    nome: "nuvola"; size: razzo.lato * (0.10 + 0.24 * k); rotation: index * 77 + k * 60
                    visible: opacity > 0.01; opacity: Math.min(1, k * 5) * (1 - k) * (1 - k) * (0.75 - 0.45 * v.alto) * v.motori * v.liscio(v.lancio, 2.2, 3.2) * (1 - v.liscio(v.atterra, 2.6, 3.4))
                    x: razzo.lato / 2 - size / 2 + (v.caso(index + 30) - 0.5) * razzo.lato * (0.10 + 0.34 * k); y: razzo.lato * (1.18 + 0.95 * k) - size / 2
                }
            }
            ShaderEffect {
                visible: v.motori > 0.01
                width: razzo.lato * 2; height: razzo.lato * 2; x: razzo.lato / 2 - width / 2; y: razzo.lato * 0.862 - height * 0.2
                property real t: v.t % 600
                property real forza: v.motori * (0.62 + 0.34 * v.su + 0.38 * v.spinta - 0.30 * v.giu) * (1 + 0.04 * Math.sin(v.t * 47) + 0.03 * Math.sin(v.t * 83))
                property real alone: 0.75 + 0.35 * v.spinta
                property real terra: Math.max(0.12, (v.suolo + 16 - razzo.y) / razzo.lato - 0.862 + (v.atterra > 0 ? (1 - v.liscio(v.atterra, 1.3, 3.3)) * 620 : v.su * 900) / razzo.lato)
                fragmentShader: "img/fiamma.frag.qsb"
            }
            // le scintille
            Repeater {
                model: 14
                Rectangle {
                    required property int index
                    readonly property real k: (v.t * (0.9 + 0.6 * v.caso(index + 5)) + v.caso(index)) % 1
                    width: 5 - 3 * k; height: width; radius: width / 2; color: index % 3 ? "#FFC46B" : "#FFF0CF"; opacity: v.motori * (1 - k)
                    x: razzo.lato * (0.5 + (v.caso(index + 17) - 0.5) * (0.14 + 0.75 * k)); y: razzo.lato * (0.95 + 1.0 * k)
                }
            }
            Item {
                anchors.fill: parent
                transform: Scale { origin.x: razzo.lato / 2; origin.y: razzo.lato * 0.95; xScale: 1 + razzo.molla * 0.7; yScale: 1 - razzo.molla }
                // un giro intero su sé stesso a ogni passo finito: 48 pose vere, non un disegno schiacciato
                readonly property real g: v.liscio(v.colpo, 0.1, 1.9)
                readonly property int posa: Math.round(g * 48) % 48
                id: corpo
                Cosa { anchors.fill: parent; size: razzo.lato; nome: "razzo-dritto"; visible: corpo.posa === 0 }
                Cosa { anchors.fill: parent; size: razzo.lato; nome: "razzo-caldo"; visible: corpo.posa === 0; opacity: v.motori * (0.86 + 0.09 * Math.sin(v.t * 31) + 0.05 * Math.sin(v.t * 57)) }
                Loader {
                    anchors.fill: parent; active: v.vola && v.attiva; visible: corpo.posa !== 0
                    sourceComponent: Item {
                        clip: true
                        Image { source: "file:///usr/lib/orbita/app/ui/3d/razzo-giro.png"; width: razzo.lato * 8; height: razzo.lato * 6; x: -(corpo.posa % 8) * razzo.lato; y: -Math.floor(corpo.posa / 8) * razzo.lato; smooth: true; mipmap: true; asynchronous: true }
                    }
                }
            }
        }
        // nuvole vicine: passano davanti
        Repeater { model: [11, 12, 13, 14]; delegate: nube }
        Component {
            id: nube
            Cosa {
                required property var modelData
                required property int index
                readonly property bool davanti: modelData > 10
                readonly property real k: v.caso(modelData + 70)
                nome: "nuvola"; size: davanti ? 210 + 120 * k : 90 + 80 * k; visible: opacity > 0; opacity: (davanti ? 0.92 : 0.6) * Math.max(v.fascia(v.lancio, 2.9, 3.8, 5.6, 7.4), v.fascia(v.atterra, 0.7, 1.4, 1.9, 2.8))
                x: v.width * (davanti ? [0.62, 0.84, 0.44, 0.99][index] : 0.12 + 0.2 * index) - size / 2; y: ((v.caso(modelData + 90) + (v.atterra > 0 ? 40 - v.atterra * 1.6 : v.lancio) * (davanti ? 0.42 : 0.20) * (0.8 + 0.4 * k)) % 1) * (v.height + size * 2) - size * 1.5
            }
        }

        // la festa: pochi coriandoli, nei colori di Orbita
        Repeater {
            model: v.atterra > 4.2 && v.atterra < 9 ? 46 : 0
            Rectangle {
                required property int index
                readonly property real e: Math.max(0, v.atterra - 4.3 - 0.25 * v.caso(index + 200))
                readonly property real a: (v.caso(index + 210) - 0.5) * 2.0
                width: 9; height: 14; radius: 2; visible: e > 0; opacity: 1 - v.liscio(e, 2.6, 3.8)
                color: ["#2468EE", "#FF8A1E", "#FFFFFF", "#6DB6FF", "#FFC46B"][index % 5]
                x: v.cx + Math.sin(a) * (430 + 220 * v.caso(index + 220)) * (1 - Math.exp(-e * 1.7)) + Math.sin(e * 3 + index) * 12
                y: v.suolo - 130 - Math.cos(a) * (330 + 190 * v.caso(index + 230)) * (1 - Math.exp(-e * 2.4)) + 62 * e * e
                rotation: index * 40 + e * 190 * (index % 2 ? 1 : -1)
                transform: Scale { origin.y: 7; yScale: Math.cos(e * 7 + index) }
            }
        }

        // ── la rotta, in fondo: una tappa per ogni passo dell'installazione ──
        Item {
            x: 50; width: parent.width - 100; height: 40; y: parent.height - 58; opacity: v.vola ? 1 - v.liscio(v.atterra, 3.4, 4.0) : 0; Behavior on opacity { enabled: v.atterra === 0; NumberAnimation { duration: 500 } }
            Rectangle { y: 18; width: parent.width; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.20) }
            Rectangle { y: 18; width: parent.width * v.q; height: 4; radius: 2; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF7A18" } GradientStop { position: 1; color: "#FFC46B" } } }
            Repeater {
                model: v.tappe + 1
                Rectangle {
                    required property int index
                    readonly property real k: index / v.tappe
                    readonly property bool fatto: v.fatti >= index && v.q >= k - 0.03
                    x: parent.width * k - width / 2; y: 20 - height / 2; width: fatto ? 20 : 12; height: width; radius: width / 2
                    Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
                    color: fatto ? "#FF8A1E" : "#1B2C6E"; border.width: 2; border.color: fatto ? "#FFE0BC" : Qt.rgba(1, 1, 1, 0.45)
                    Glyph { visible: parent.fatto; anchors.centerIn: parent; path: "M5 13l4 4L19 7"; size: 11; stroke: 4; color: "white" }
                }
            }
        }
    }
    Rectangle { anchors.fill: parent; radius: 32; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.2) }
}
