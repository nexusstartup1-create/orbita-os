import QtQuick

// Scelta da un elenco: mostra quella di adesso, un clic apre il menu dell'app.  options: [[valore, testo], …]
Rectangle {
    id: p
    property var options: []
    property var value
    property var menu
    property string blank: "Scegli"      // quando il valore di adesso non è nell'elenco
    readonly property var cur: options.find(o => o[0] === value)
    signal picked(var v)
    property string nome: { for (let o = parent; o; o = o.parent) if (o.title !== undefined) return String(o.title); return ""; }
    function apri() { const q = p.mapToItem(p.menu, 0, p.height + 4); p.menu.show(q.x + p.width - 230, q.y, p.options.map(o => [o[1], o[0] === p.value ? "check" : "", () => p.picked(o[0])])); }
    Tasto { ruolo: Accessible.ComboBox; nome: (p.nome !== "" ? p.nome + ", " : "") + t.text; onPremuto: p.apri() }
    implicitWidth: Math.min(260, t.implicitWidth + 48); implicitHeight: Ui.hNormale; radius: height / 2
    color: ma.containsMouse ? Ui.hover : Ui.bg; border.width: 1; border.color: Ui.line
    Text { horizontalAlignment: Text.AlignLeft; id: t; x: 16; width: parent.width - 44; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; text: p.cur ? p.cur[1] : p.blank; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold }
    Ic { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; name: "right"; rotation: 90; size: 14; color: Ui.muted }
    MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: p.apri() }
}
