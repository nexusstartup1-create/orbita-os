import QtQuick
import "../ui"

// La figurina di una pagina già composta, disegnata con i colori e i caratteri dello stile scelto
Rectangle {
    id: t
    property string quale
    property var st: []                     // i pezzi dello stile: [titoli, testo, fondo, carta, inchiostro, tenue, colore, secondo, scuro, maiuscolo]
    property string nome
    signal clicked()
    function c(i) { return "#" + Number(t.st[i] || 0).toString(16).padStart(6, "0"); }
    function righe(col) { const v = []; for (let i = 0; i < 6; i++) for (const k of col) v.push([k[0], 30 + i * 7, k[1], 2, 5]); return v; }
    readonly property bool alta: height > width
    // [x, y, larghezza, altezza, colore] in centesimi; le scritte: [x, y, testo, corpo, colore]
    readonly property var pezzi: ({
        copertina: alta ? [[0, 0, 100, 100, 8], [36, 0, 64, 56, 6], [9, 61, 10, 2, 7], [9, 66, 56, 7, "w"], [9, 76, 40, 7, "w"], [9, 88, 50, 2, "v"]] : [[0, 0, 100, 100, 8], [56, 0, 44, 100, 3], [8, 32, 8, 3, 7], [8, 40, 38, 9, "w"], [8, 53, 28, 9, "w"], [8, 72, 34, 4, "v"]],
        capitolo: alta ? [[9, 32, 52, 7, 4], [9, 43, 82, 1, 7], [9, 50, 76, 2, 5], [9, 55, 60, 2, 5]] : [[0, 0, 100, 100, 6], [8, 55, 8, 3, "w"], [8, 62, 56, 11, "w"], [8, 82, 40, 4, "v"]],
        foto: [[0, 0, 100, 100, 3], [0, 52, 100, 48, "n"], [8, 64, 52, 10, "w"], [8, 82, 38, 4, "v"]],
        numero: alta ? [[9, 58, 70, 2, 5], [9, 63, 52, 2, 5]] : [[8, 14, 34, 5, 5], [66, 32, 1, 38, 7], [71, 34, 22, 4, 5], [71, 43, 18, 4, 5]],
        citazione: alta ? [[9, 36, 2, 22, 7], [16, 37, 70, 5, 6], [16, 47, 52, 5, 6]] : [[0, 0, 100, 100, 8], [18, 42, 62, 8, "w"], [18, 55, 44, 8, "w"], [18, 78, 6, 2, 7], [27, 76, 22, 4, "v"]],
        confronto: [[6, 12, 48, 8, 4], [6, 32, 43, 56, 3], [51, 32, 43, 56, 8], [11, 41, 16, 7, 6], [56, 41, 16, 7, "w"], [11, 56, 30, 3, 5], [56, 56, 30, 3, "v"]],
        tre: [[6, 12, 48, 8, 4], [6, 32, 28, 56, 3], [36, 32, 28, 56, 3], [66, 32, 28, 56, 3], [6, 32, 28, 2, 6], [36, 32, 28, 2, 7], [66, 32, 28, 2, 6], [10, 58, 16, 4, 4], [40, 58, 16, 4, 4], [70, 58, 16, 4, 4]],
        linea: [[6, 12, 48, 8, 4], [6, 54, 94, 1, 6], [6, 50, 4, 8, 6], [29, 50, 4, 8, 6], [52, 50, 4, 8, 6], [75, 50, 4, 8, 7], [6, 66, 17, 3, 5], [29, 66, 17, 3, 5], [52, 66, 17, 3, 5], [75, 66, 17, 3, 5]],
        mosaico: [[0, 0, 56, 100, 3], [57, 0, 43, 48, 3], [57, 50, 43, 50, 8], [62, 60, 30, 8, "w"], [62, 78, 28, 4, "v"]],
        riquadro: [[8, 32, 84, 36, 3], [14, 40, 28, 4, 6], [14, 50, 70, 2, 4], [14, 56, 58, 2, 4]],
        capolettera: [[34, 30, 58, 2, 5], [34, 37, 58, 2, 5], [34, 44, 58, 2, 5], [8, 54, 84, 2, 5], [8, 61, 84, 2, 5], [8, 68, 60, 2, 5]],
        col2: righe([[8, 39], [53, 39]]),
        col3: righe([[8, 24], [38, 24], [68, 24]]),
        col1: righe([[8, 84]]),
        fascia: [[0, 0, 100, 34, 6], [9, 44, 60, 5, 4], [9, 56, 82, 2, 5], [9, 62, 82, 2, 5], [9, 68, 50, 2, 5]],
        filo: [[9, 34, 82, 2, 5], [9, 49, 82, 1, 6], [9, 63, 82, 2, 5]] })[quale] || []
    readonly property var scritte: ({ capitolo: alta ? [[9, 6, "01", 0.2, 6]] : [[70, -2, "01", 0.42, "v"]], numero: alta ? [[9, 32, "72%", 0.18, 6]] : [[8, 26, "72%", 0.4, 6]], citazione: alta ? [] : [[7, 2, "“", 0.5, 6]], capolettera: [[8, 22, "A", 0.24, 6]] })[quale] || []
    function tinta(x) { return x === "w" ? "#FFFFFF" : x === "v" ? Qt.rgba(1, 1, 1, 0.55) : x === "n" ? Qt.rgba(0.02, 0.04, 0.08, 0.62) : c(x); }
    radius: Ui.rS; color: c(2); border.width: ma.containsMouse ? 2 : 1; border.color: ma.containsMouse ? Ui.accent : Ui.line
    Item {
        anchors.fill: parent; anchors.margins: t.border.width; clip: true
        Repeater { model: t.pezzi; Rectangle { required property var modelData; x: modelData[0] / 100 * parent.width; y: modelData[1] / 100 * parent.height; width: modelData[2] / 100 * parent.width; height: Math.max(1, modelData[3] / 100 * parent.height); color: t.tinta(modelData[4]) } }
        Repeater { model: t.scritte; Text { required property var modelData; x: modelData[0] / 100 * parent.width; y: modelData[1] / 100 * parent.height; text: modelData[2]; font.family: t.st[0] || Ui.display; font.pixelSize: Math.max(8, modelData[3] * parent.height); font.weight: Font.Bold; color: t.tinta(modelData[4]) } }
    }
    scale: ma.pressed ? Ui.premuto : 1; Behavior on scale { NumberAnimation { duration: Ui.rapido } }
    Accessible.role: Accessible.Button; Accessible.name: t.nome; Accessible.onPressAction: t.clicked()
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: t.clicked() }
}
