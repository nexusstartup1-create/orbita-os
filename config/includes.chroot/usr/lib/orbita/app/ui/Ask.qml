import QtQuick

// Finestrella di conferma o di richiesta sopra l'app:  ask.show(titolo, testo, pulsante, valore|null, funzione, pericolo)
Rectangle {
    id: a
    anchors.fill: parent
    visible: false
    z: 100
    color: Qt.rgba(0.01, 0.03, 0.09, 0.45)
    property var done
    property bool asks: false
    property Item da: null
    function via() { visible = false; if (da) da.forceActiveFocus(); da = null; }
    Accessible.role: Accessible.Dialog; Accessible.name: head.text; Accessible.description: body.text
    function show(title, text, ok, value, fn, danger) {
        head.text = title; body.text = text; yes.text = ok; yes.danger = !!danger; done = fn; asks = value !== null && value !== undefined;
        field.text = asks ? value : ""; if (!visible) da = Window.activeFocusItem; visible = true;
        if (asks) { field.input.forceActiveFocus(); const dot = value.lastIndexOf("."); field.input.select(0, dot > 0 ? dot : value.length); } else keys.forceActiveFocus();
    }
    function ok() { if (asks && field.text.trim() === "") return; via(); done(field.text.trim()); }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    Item { id: keys; Keys.onEscapePressed: a.via(); Keys.onReturnPressed: a.ok(); KeyNavigation.tab: no.tasto; KeyNavigation.backtab: yes.tasto }
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(380, parent.width - 40); height: col.implicitHeight + 44; radius: 24
        color: Ui.card; border.width: 1; border.color: Ui.line
        Column {
            id: col
            x: 22; y: 22; width: parent.width - 44; spacing: 14
            Text { horizontalAlignment: Text.AlignLeft; id: head; width: parent.width; wrapMode: Text.Wrap; color: Ui.ink; font.family: Ui.font; font.pixelSize: 17; font.weight: Font.Bold }
            Text { horizontalAlignment: Text.AlignLeft; id: body; visible: text !== ""; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; color: Ui.muted; font.family: Ui.font; font.pixelSize: 14 }
            Field { id: field; visible: a.asks; width: parent.width; onAccepted: a.ok(); onEscaped: a.via(); input.KeyNavigation.tab: no.tasto; input.KeyNavigation.backtab: yes.tasto }
            Row { anchors.right: parent.right; spacing: 8; Btn { id: no; text: Ui.t("Annulla"); tasto.dopo: yes.tasto; tasto.prima: a.asks ? field.input : yes.tasto; Keys.onEscapePressed: a.via(); onClicked: a.via() } Btn { id: yes; main: true; tasto.dopo: a.asks ? field.input : no.tasto; tasto.prima: no.tasto; Keys.onEscapePressed: a.via(); onClicked: a.ok() } }
        }
    }
}
