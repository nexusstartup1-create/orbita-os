import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: pres
    Timer { interval: 12000; repeat: true; running: pres.activatedInCalamares; onTriggered: pres.goToNextSlide() }

    component Pagina: Slide {
        property alias foto: im.source
        property alias titolo: t.text
        property alias testo: d.text
        anchors.fill: parent
        Rectangle { anchors.fill: parent; color: "#F4F8FF" }
        Column {
            anchors.centerIn: parent; spacing: 14
            Image { id: im; width: 560; height: 315; anchors.horizontalCenter: parent.horizontalCenter; smooth: true }
            Text { id: t; width: 600; horizontalAlignment: Text.AlignHCenter; font.family: "Space Grotesk"; font.pixelSize: 24; font.bold: true; color: "#0A1638" }
            Text { id: d; width: 600; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.family: "Manrope"; font.pixelSize: 14; color: "#4A5B82" }
        }
    }
    Pagina { foto: "1.jpg"; titolo: "Orbita is moving in"; testo: "It takes a few minutes. Keep the computer plugged in." }
    Pagina { foto: "2.jpg"; titolo: "Everything one click away"; testo: "Wi-Fi, sound, modes and night light live in the bottom right corner." }
    Pagina { foto: "3.jpg"; titolo: "A mode for every moment"; testo: "Silence, work, rest, cinema, gaming: each one changes the whole desktop." }
}
