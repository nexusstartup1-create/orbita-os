import QtQuick
import QtQuick.Effects
import "Camion.js" as Camion

// Il pianetino 3D che gira (strumenti/pianetino3d.py), col camion di Orbita che ci viaggia sopra.
// Lo usano la schermata di blocco e la prima configurazione.
//   angolo: che cosa sta in cima — 0 razzo · 60 cartelli · 120 tastiera · 180 antenna · 240 casa · 300 rullo
Item {
    id: mondo
    property bool notte: false
    property real raggio: 900
    property real cima: height * 0.7          // dove arriva il terreno, dall'alto
    property real angolo: 0
    property real scarto: 0                   // di quanti gradi il camion sta di lato rispetto alla cima
    property bool camion: true
    property real grandezza: 0.56             // del camion
    readonly property real cx: width / 2
    readonly property real cy: cima + raggio

    // alone d'aria intorno al pianeta
    Image { x: mondo.cx - width / 2; y: mondo.cy - height / 2; width: mondo.raggio * 2.8; height: width; source: mondo.notte ? "img/mondo/alone-notte.png" : "img/mondo/alone-giorno.png"; smooth: true }
    property real buio: notte ? 1 : 0          // 0 giorno · 1 notte: i due disegni si sfumano, poi quello che non serve lascia la memoria
    Behavior on buio { NumberAnimation { duration: 700 } }
    component Terra: Image { x: -width / 2; y: -height / 2; width: mondo.raggio * 8 / 3; height: width; sourceSize.width: Math.min(2400, Math.round(width)); smooth: true }
    Item {
        x: mondo.cx; y: mondo.cy; rotation: -mondo.angolo; transformOrigin: Item.TopLeft
        Loader { active: mondo.buio < 1; sourceComponent: Terra { source: "img/mondo/giorno.png" } }
        Loader { active: mondo.buio > 0; opacity: mondo.buio; sourceComponent: Terra { source: "img/mondo/notte.png" } }
    }

    // ── il camion: le ruote girano quanto la strada che scorre ──
    Item {
        visible: mondo.camion
        x: mondo.cx; y: mondo.cy; rotation: mondo.scarto; transformOrigin: Item.TopLeft
        Item {
            id: mezzo
            readonly property var m: Camion.M
            readonly property int n: ((Math.floor(mondo.angolo * Math.PI / 180 * mondo.raggio / mondo.grandezza / m.passo * 10) % 10) + 10) % 10
            width: m.w; height: m.h; scale: mondo.grandezza; transformOrigin: Item.TopLeft
            x: -(m.sinistra + m.destra) / 2 * scale; y: -mondo.raggio * 0.958 - m.road * scale + 0.7 * Math.sin(mondo.angolo * 9)
            Repeater {                   // ombra sulla strada
                model: 3
                Rectangle { required property int index; x: mezzo.m.sinistra + index * 6; y: mezzo.m.road - 12 + index * 2; width: mezzo.m.destra - mezzo.m.sinistra - index * 12; height: 18 - index * 4; radius: height / 2; color: "#020818"; opacity: 0.16 }
            }
            Canvas {                     // i fari, di notte
                visible: mondo.notte
                x: mezzo.m.fari[0][0]; y: mezzo.m.fari[0][1] - 44; width: 330; height: 130
                onPaint: { const c = getContext("2d"), g = c.createLinearGradient(0, 0, width, 0); c.reset(); g.addColorStop(0, "rgba(255,236,180,0.5)"); g.addColorStop(1, "rgba(255,236,180,0)"); c.fillStyle = g; c.beginPath(); c.moveTo(0, 38); c.lineTo(width, 22); c.lineTo(width, height); c.lineTo(0, 50); c.fill(); }
            }
            Item {
                anchors.fill: parent
                layer.enabled: mondo.notte
                layer.effect: MultiEffect { brightness: -0.16; saturation: -0.1; colorization: 0.22; colorizationColor: "#3D63C8" }
                Repeater { model: mondo.camion ? 10 : 0; Image { required property int index; anchors.fill: parent; source: "file:///usr/share/orbita/camion/v0" + index + ".png"; sourceSize.width: 260; visible: mezzo.n === index; smooth: true; mipmap: true } }
            }
            Repeater {                   // i lampeggianti
                model: mezzo.m.lampi
                Rectangle { required property var modelData; required property int index; x: modelData[0] - 13; y: modelData[1] - 13; width: 26; height: 26; radius: 13; color: "#FFB020"; opacity: 0.55 * Math.pow(Math.max(0, Math.sin(mondo.angolo * 2.2 + index * Math.PI)), 2) }
            }
        }
    }
}
