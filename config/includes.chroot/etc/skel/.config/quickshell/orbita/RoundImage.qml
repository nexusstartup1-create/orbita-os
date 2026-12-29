import QtQuick
import QtQuick.Effects

// Immagine con angoli arrotondati (copertine, avatar). Senza immagine mostra una sfumatura.
Item {
    id: r
    property string source: ""
    property real radius: Theme.rS
    property int decode: 0                    // larghezza a cui leggere le foto grandi (0 = intera)
    readonly property bool pronta: img.status === Image.Ready

    Rectangle {
        anchors.fill: parent
        radius: r.radius
        visible: img.status !== Image.Ready
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.pc }
            GradientStop { position: 1; color: Theme.tert }
        }
    }
    Image {
        id: img
        anchors.fill: parent
        source: r.source
        sourceSize: r.decode > 0 ? Qt.size(r.decode, 0) : undefined
        fillMode: Image.PreserveAspectCrop
        visible: false
        asynchronous: true
        smooth: true; mipmap: true
    }
    Rectangle { id: mask; anchors.fill: parent; radius: r.radius; visible: false; layer.enabled: true }
    MultiEffect {
        anchors.fill: parent
        visible: img.status === Image.Ready
        source: img
        maskEnabled: true
        maskSource: mask
        maskThresholdMin: 0.5; maskSpreadAtMin: 1.0      // bordo morbido, non a scalini
    }
}
