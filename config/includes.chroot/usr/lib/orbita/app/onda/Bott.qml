import QtQuick
import "../ui"

// Un IconBtn con i simboli di Onda; tasti: la scorciatoia, scritta nel fumetto
IconBtn {
    id: b
    property string segno
    property string tasti: ""
    property string nome: ""
    property color tinta: Ui.accent
    tip: nome + (tasti ? "  " + tasti : "")
    Segno { anchors.centerIn: parent; name: b.segno; color: b.on ? b.tinta : b.ink }
}
