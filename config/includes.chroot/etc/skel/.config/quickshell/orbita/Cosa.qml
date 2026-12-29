import QtQuick
import QtQuick.Effects

// Un oggetto 3D di Orbita (strumenti/app3d.py → usr/lib/orbita/app/ui/3d). Spento perde i colori.
Item {
    id: c
    property string nome
    property real size: 40
    property bool spento: false
    implicitWidth: size; implicitHeight: size
    width: size; height: size
    Image {
        anchors.fill: parent
        source: c.nome === "" ? "" : "file:///usr/lib/orbita/app/ui/3d/" + c.nome + ".png"
        smooth: true; mipmap: true
        opacity: c.spento ? 0.62 : 1
        Behavior on opacity { NumberAnimation { duration: Theme.breve } }
        layer.enabled: c.spento; layer.smooth: true
        layer.effect: MultiEffect { saturation: -0.92; brightness: 0.04 }
    }
}
