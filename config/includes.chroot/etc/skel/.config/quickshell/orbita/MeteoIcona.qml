import QtQuick

// L'icona del meteo (disegni di strumenti/icone-meteo.py). Ferma è un disegno solo; viva è fatta a pezzi, ognuno col suo movimento
// (strumenti/meteo-strati.py: stessa inquadratura, quindi i pezzi si sovrappongono e basta).
// tipo: sole luna poco_nuvoloso poco_nuvoloso_notte coperto pioggia rovescio temporale neve vento nebbia arcobaleno
Item {
    id: ic
    property string tipo: "sole"
    property bool viva: false
    readonly property bool mobile: viva && !Theme.fermo
    property real size: 40
    width: size; height: size; implicitWidth: size; implicitHeight: size
    readonly property string cartella: "file:///usr/lib/orbita/app/ui/3d/meteo/"
    // [pezzo, centro x, centro y, movimento, ritardo] dal più lontano al più vicino
    readonly property var pezzi: ({
        sole: [["raggi", 0.5, 0.5, "raggi", 0], ["sole", 0.5, 0.5, "respira", 0]],
        luna: [["luna", 0.448, 0.5, "dondola", 0], ["stella3", 0.848, 0.137, "brilla", 0.7], ["stella2", 0.87, 0.532, "brilla", 0.35], ["stella", 0.747, 0.347, "brilla", 0]],
        poco_nuvoloso: [["raggi", 0.588, 0.422, "raggi", 0], ["sole", 0.588, 0.422, "respira", 0], ["nuvola", 0.495, 0.692, "naviga", 0]],
        poco_nuvoloso_notte: [["luna", 0.561, 0.336, "dondola", 0], ["stella", 0.837, 0.235, "brilla", 0], ["stella2", 0.718, 0.142, "brilla", 0.5], ["nuvola", 0.5, 0.654, "naviga", 0]],
        coperto: [["nuvola-dietro", 0.634, 0.331, "naviga", 0.5], ["nuvola", 0.5, 0.555, "naviga", 0]],
        pioggia: [["goccia", 0.29, 0.725, "cade", 0], ["goccia2", 0.454, 0.825, "cade", 0.4], ["goccia3", 0.581, 0.682, "cade", 0.7], ["goccia4", 0.731, 0.768, "cade", 0.2], ["nuvola", 0.5, 0.344, "naviga", 0]],
        rovescio: [["raggi", 0.575, 0.34, "raggi", 0], ["sole", 0.575, 0.34, "respira", 0], ["goccia", 0.36, 0.79, "cade", 0], ["goccia2", 0.523, 0.844, "cade", 0.4], ["goccia3", 0.655, 0.758, "cade", 0.7], ["nuvola", 0.5, 0.522, "naviga", 0]],
        temporale: [["nuvola-dietro", 0.631, 0.199, "naviga", 0.5], ["goccia", 0.322, 0.712, "cade", 0], ["goccia2", 0.74, 0.683, "cade", 0.5], ["fulmine", 0.566, 0.5, "scatta", 0], ["nuvola", 0.5, 0.34, "fermo", 0], ["lampo", 0.5, 0.34, "lampo", 0]],
        neve: [["fiocco", 0.31, 0.747, "fiocca", 0], ["fiocco2", 0.55, 0.81, "fiocca", 0.36], ["fiocco3", 0.76, 0.701, "fiocca", 0.68], ["palla-di-neve", 0.398, 0.894, "fiocca", 0.55], ["palla-di-neve2", 0.705, 0.856, "fiocca", 0.15], ["nuvola", 0.5, 0.335, "naviga", 0]],
        vento: [["vento", 0.398, 0.299, "soffia", 0], ["vento2", 0.559, 0.438, "soffia", 0.33], ["vento3", 0.411, 0.743, "soffia", 0.66]],
        nebbia: [["nuvola", 0.464, 0.351, "naviga", 0], ["nebbia", 0.47, 0.615, "scorre", 0], ["nebbia2", 0.608, 0.714, "scorre", 0.5], ["nebbia3", 0.454, 0.831, "scorre", 0.12], ["nebbia4", 0.829, 0.787, "scorre", 0.12]],
        arcobaleno: [["arco", 0.474, 0.64, "respira", 0], ["nuvola", 0.264, 0.648, "naviga", 0], ["nuvola2", 0.758, 0.601, "naviga", 0.5]]
    })
    property real t: 0                        // un giro in 12 secondi: ogni movimento ne fa un numero intero, così ricomincia senza scatti
    NumberAnimation on t { running: ic.mobile; from: 0; to: 1; duration: 12000; loops: Animation.Infinite }

    Image {
        anchors.fill: parent; source: ic.cartella + ic.tipo + ".png"; sourceSize: Qt.size(288, 288); smooth: true; mipmap: true
        opacity: mossa.item && ic.mobile ? 0 : 1; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220 } }
    }
    Loader {
        id: mossa
        anchors.fill: parent
        opacity: ic.mobile ? 1 : 0; active: ic.mobile || opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220 } }
        sourceComponent: Component { Item { Repeater {
            model: ic.pezzi[ic.tipo] || []
            Image {
                id: pz
                required property var modelData
                readonly property string m: modelData[3]
                readonly property real f: modelData[4]
                function onda(n, g) { return Math.sin((ic.t * n + f + (g || 0)) * Math.PI * 2); }
                // chi cade parte da sotto la nuvola e svanisce prima del bordo
                readonly property real p: m === "cade" ? (ic.t * 9 + f) % 1 : m === "fiocca" ? (ic.t * 4 + f) % 1 : 0
                // doppio lampo, ogni quattro secondi
                readonly property real q: (ic.t * 3) % 1
                readonly property real lampo: q < 0.08 ? 0 : q < 0.12 ? (q - 0.08) / 0.04 : q < 0.18 ? 1 - (q - 0.12) / 0.07 : q < 0.21 ? 0.15 + (q - 0.18) * 21 : q < 0.42 ? 0.78 * (1 - (q - 0.21) / 0.21) : 0
                readonly property real dx: m === "naviga" ? 0.018 * onda(2) : m === "soffia" ? 0.035 * onda(4) : m === "scorre" ? 0.045 * onda(2) : m === "fiocca" ? 0.012 * onda(4) : m === "cade" ? 0.022 * (0.5 - p) : 0
                readonly property real dy: m === "naviga" ? 0.01 * onda(3, 0.25) : m === "cade" ? -0.09 + 0.17 * Math.pow(p, 1.35) : m === "fiocca" ? -0.08 + 0.15 * p : m === "soffia" ? 0.01 * onda(3) : m === "dondola" ? 0.008 * onda(2) : 0
                width: ic.size; height: ic.size; x: ic.size * dx; y: ic.size * dy
                source: ic.cartella + ic.tipo + "." + modelData[0] + ".png"; sourceSize: Qt.size(288, 288); smooth: true; mipmap: true
                opacity: p > 0 || m === "cade" || m === "fiocca" ? Math.min(1, p / 0.16, (1 - p) / 0.2) : m === "lampo" ? lampo : 1
                transform: [
                    Scale { origin.x: ic.size * pz.modelData[1]; origin.y: ic.size * pz.modelData[2]
                        xScale: pz.m === "respira" ? 1 + 0.025 * pz.onda(3) : pz.m === "raggi" ? 1 + 0.045 * pz.onda(3, 0.5) : pz.m === "brilla" ? 1 + 0.2 * pz.onda(4) : pz.m === "scatta" ? 1 + 0.1 * pz.lampo : 1; yScale: xScale },
                    Rotation { origin.x: ic.size * pz.modelData[1]; origin.y: ic.size * pz.modelData[2]
                        angle: pz.m === "raggi" ? 9 * pz.onda(1) : pz.m === "dondola" ? 4 * pz.onda(2, 0.1) : pz.m === "brilla" ? 12 * pz.onda(2) : pz.m === "fiocca" ? 70 * (pz.p - 0.5) : 0 }
                ]
            }
        } } }
    }
}
