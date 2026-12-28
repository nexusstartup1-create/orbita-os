import QtQuick

// Tasto destro in un campo di testo: Taglia, Copia, Incolla, Seleziona tutto.   Destro { campo: input }
MouseArea {
    id: d
    required property var campo
    property var menu: null
    anchors.fill: parent; z: 5
    acceptedButtons: Qt.RightButton; cursorShape: Qt.IBeamCursor
    Component { id: fab; Menu {} }
    onPressed: e => {
        const c = campo, base = Window.window.contentItem, p = mapToItem(base, e.x, e.y), scelto = c.selectedText !== "" && !(c.echoMode > 0), voci = [];
        c.forceActiveFocus();
        if (scelto && !c.readOnly) voci.push([Ui.t("Taglia"), "", () => c.cut(), false]);
        if (scelto) voci.push([Ui.t("Copia"), "copy", () => c.copy(), false]);
        if (!c.readOnly) voci.push([Ui.t("Incolla"), "", () => c.paste(), false]);
        if (c.text !== "") voci.push([Ui.t("Seleziona tutto"), "", () => c.selectAll(), false]);
        if (!voci.length) return;
        if (!menu) menu = fab.createObject(base);
        menu.show(p.x, p.y, voci);
    }
    Component.onDestruction: if (menu) menu.destroy()
}
