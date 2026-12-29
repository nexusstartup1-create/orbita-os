import QtQuick
import "../ui"

// L'elenco delle figure, dalla più alta.  Si trascinano, si nascondono, si bloccano, si rinominano con un doppio clic
ListView {
    id: l
    clip: true; boundsBehavior: Flickable.StopAtBounds; topMargin: 8; bottomMargin: 8; reuseItems: true
    property var sel: Tra.selezione
    property int preso: -1                    // riga trascinata
    property real dove: 0
    property string scrive: ""
    readonly property int fra: Math.max(0, Math.min(count, Math.round((dove + contentY) / 36)))
    model: Tra.livelli.length
    // il modello è solo un numero: cambiando i dati la lista non torna in cima
    readonly property var dati: Tra.livelli
    function lascia() { if (preso < 0) return; const i = preso, d = fra; preso = -1; if (d === i || d === i + 1 || !dati[i]) return; if (d < count) Tra.riordina(dati[i].id, dati[d].id, true); else Tra.riordina(dati[i].id, dati[count - 1].id, false); }
    delegate: Item {
        id: r
        required property int index
        readonly property var d: l.dati[index] || ({ id: "", k: "", nome: "", liv: 0, vis: true })
        readonly property bool on: l.sel.indexOf(d.id) >= 0
        width: l.width; height: 36; opacity: l.preso === index ? 0.4 : 1
        Rectangle { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; anchors.topMargin: 1; anchors.bottomMargin: 1; radius: 10; color: r.on ? Ui.accent : ma.containsMouse ? Ui.hover : "transparent" }
        Tasto { anchors.leftMargin: 8; anchors.rightMargin: 8; ruolo: Accessible.ListItem; acceso: r.on; chiaro: r.on; nome: (r.d.nome || win.nomeDi(r.d.k)) + (r.d.vis ? "" : ", " + Ui.t("nascosta")) + (r.d.blocca ? ", " + Ui.t("bloccata") : ""); onPremuto: Tra.scegli(r.d.id, false); Keys.onRightPressed: if (r.d.k === "gruppo" && !r.d.aperto) Tra.apriGruppo(r.d.id); Keys.onLeftPressed: if (r.d.aperto) Tra.apriGruppo(r.d.id) }
        MouseArea {
            id: ma
            anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: true
            property real y0
            onPressed: m => y0 = m.y
            onPositionChanged: m => { if (pressed && (l.preso >= 0 || Math.abs(m.y - y0) > 6)) { l.preso = r.index; l.dove = mapToItem(l, 0, m.y).y; } }
            onReleased: l.lascia()
            onClicked: m => { if (l.preso >= 0) return; if (m.button === Qt.RightButton) { if (!r.on) Tra.scegli(r.d.id, false); const q = mapToItem(win.menuDi, m.x, m.y); win.menuFigure(q.x, q.y); } else Tra.scegli(r.d.id, !!(m.modifiers & (Qt.ShiftModifier | Qt.ControlModifier))); }
            onDoubleClicked: { l.scrive = r.d.id; nome.text = r.d.nome || win.nomeDi(r.d.k); nome.forceActiveFocus(); nome.selectAll(); }
        }
        Row {
            x: 14 + r.d.liv * 14; anchors.verticalCenter: parent.verticalCenter; spacing: 7
            Item { width: 14; height: 24; anchors.verticalCenter: parent.verticalCenter; Ic { visible: r.d.k === "gruppo"; anchors.centerIn: parent; name: "right"; size: 11; rotation: r.d.aperto ? 90 : 0; color: r.on ? "white" : Ui.muted } MouseArea { visible: r.d.k === "gruppo"; anchors.fill: parent; anchors.margins: -5; onClicked: Tra.apriGruppo(r.d.id) } }
            Rectangle { width: 24; height: 24; radius: 7; anchors.verticalCenter: parent.verticalCenter; color: r.on ? Qt.rgba(1, 1, 1, 0.2) : Ui.bg; border.width: 1; border.color: r.on ? "transparent" : Ui.line
                Simb { anchors.centerIn: parent; size: 15; name: ({ testo: "text", img: "img", gruppo: r.d.clip ? "ritaglia" : "gruppo", tracciato: "tracciato" })[r.d.k] || r.d.k; color: r.on ? "white" : Ui.muted }
                Rectangle { visible: r.d.tinta !== "" && r.d.tinta !== undefined; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: -3; width: 9; height: 9; radius: 5; color: r.d.tinta || "transparent"; border.width: 1.5; border.color: r.on ? Ui.accent : Ui.card } }
        }
        Text { visible: l.scrive !== r.d.id || r.d.id === ""; x: 68 + r.d.liv * 14; width: parent.width - x - 72; elide: Text.ElideRight; textFormat: Text.PlainText; anchors.verticalCenter: parent.verticalCenter; text: r.d.nome || win.nomeDi(r.d.k); color: r.on ? "white" : Ui.ink; opacity: r.d.vis ? 1 : 0.5; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium }
        TextInput { id: nome; visible: l.scrive === r.d.id && r.d.id !== ""; x: 68 + r.d.liv * 14; width: parent.width - x - 72; anchors.verticalCenter: parent.verticalCenter; color: r.on ? "white" : Ui.ink; selectionColor: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium; clip: true; Accessible.name: Ui.t("Nome")
            onEditingFinished: { if (l.scrive !== r.d.id) return; l.scrive = ""; Tra.mettiA(r.d.id, "nome", text.trim()); } Keys.onEscapePressed: l.scrive = "" }
        component Segno: Item { id: sg; property string icon; property string nomeS; property bool acceso; signal premi(); width: 26; height: 30; opacity: acceso ? 1 : ma.containsMouse || sma.containsMouse || r.on || tst.activeFocus ? 0.55 : 0
            Ic { anchors.centerIn: parent; name: sg.icon; size: 15; color: r.on ? "white" : Ui.ink } Tasto { id: tst; nome: sg.nomeS; acceso: sg.acceso; ruolo: Accessible.CheckBox; onPremuto: sg.premi() } MouseArea { id: sma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sg.premi() } }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
            Segno { icon: "lock"; nomeS: Ui.t("Bloccata"); acceso: r.d.blocca === true; onPremi: Tra.mettiA(r.d.id, "blocca", !r.d.blocca) }
            Segno { icon: "eye"; nomeS: Ui.t("Nascosta"); acceso: !r.d.vis; onPremi: Tra.mettiA(r.d.id, "vis", !r.d.vis)
                Rectangle { visible: !r.d.vis; anchors.centerIn: parent; width: 20; height: 2; radius: 1; rotation: -45; color: r.on ? "white" : Ui.ink } } }
    }
    Rectangle { visible: l.preso >= 0; parent: l; x: 14; width: l.width - 28; height: 3; radius: 2; color: Ui.accent; y: l.fra * 36 - l.contentY - 1.5; z: 5 }
    Column { visible: l.count === 0; anchors.centerIn: parent; width: parent.width - 50; spacing: 10; parent: l
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: Ui.t("Qui trovi tutto quello che disegni, una riga per figura."); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 } }
}
