import QtQuick
import "../ui"

// Tabella di testo: la prima riga è l'intestazione. dati = [["a","b"],["c","d"]] in JSON
Item {
    id: t
    property var casa
    property string dati
    property string mandati: ""
    property var r: [[""]]
    property int ver: 0
    readonly property int righe: { ver; return r.length; }
    readonly property int colonne: { ver; return r[0].length; }
    readonly property real largo: Math.max(96, (width - 26) / colonne)
    signal cambiata(string d)
    signal esci(int verso)
    height: griglia.height + 26
    function leggi() { if (dati === mandati) return; let q; try { q = JSON.parse(dati); } catch (e) { q = []; } if (!q.length || !q[0].length) q = [["", ""], ["", ""]]; r = q; mandati = dati; ver++; }
    onDatiChanged: leggi()
    Component.onCompleted: leggi()
    function manda(forte) { mandati = JSON.stringify(r); if (forte) casa.annota(); cambiata(mandati); if (forte) casa.annota(); }
    function cella(i, j) { const x = rr.itemAt(i); return x ? x.celle.itemAt(j) : null; }
    function vai(i, j) { const c = cella(i, j); if (c) { c.campo.forceActiveFocus(); c.campo.cursorPosition = c.campo.length; } }
    function avanti(i, j) { if (j < colonne - 1) vai(i, j + 1); else { if (i === righe - 1) riga(i + 1); vai(i + 1, 0); } }
    function prendi(p) { vai(p < 0 ? righe - 1 : 0, p < 0 ? colonne - 1 : 0); }
    function riga(i) { r.splice(i, 0, r[0].map(() => "")); ver++; manda(true); }
    function colonna(j) { r.forEach(x => x.splice(j, 0, "")); ver++; manda(true); }
    function viaRiga(i) { if (r.length > 1) { r.splice(i, 1); ver++; manda(true); } }
    function viaColonna(j) { if (r[0].length > 1) { r.forEach(x => x.splice(j, 1)); ver++; manda(true); } }
    function menu(i, j, x, y) {
        casa.menu.show(x, y, [[Ui.t("Riga sopra"), "up", () => riga(i)], [Ui.t("Riga sotto"), "down", () => riga(i + 1)], [Ui.t("Colonna a sinistra"), "left", () => colonna(j)], [Ui.t("Colonna a destra"), "right", () => colonna(j + 1)], null,
            [Ui.t("Elimina la riga"), "trash", () => viaRiga(i), true], [Ui.t("Elimina la colonna"), "trash", () => viaColonna(j), true]]);
    }
    HoverHandler { id: hh }
    Flickable {
        id: fl
        width: parent.width - 26; height: griglia.height; contentWidth: griglia.width; clip: true; interactive: contentWidth > width; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: griglia
            width: t.largo * t.colonne
            Repeater {
                id: rr
                model: t.righe
                Item {
                    id: riga
                    required property int index
                    property alias celle: cc
                    property real alta: 38
                    width: griglia.width; height: alta
                    function misura() { let h = 38; for (let k = 0; k < cc.count; k++) { const c = cc.itemAt(k); if (c) h = Math.max(h, c.campo.implicitHeight + 18); } alta = h; }
                    // angoli tondi solo in cima e in fondo: il resto del tondo resta fuori dal ritaglio
                    Item { anchors.fill: parent; clip: true; readonly property bool cima: riga.index === 0; readonly property bool fondo: riga.index === t.righe - 1
                        Rectangle { y: parent.cima ? 0 : parent.fondo ? -14 : 0; width: parent.width; height: parent.height + (parent.cima !== parent.fondo ? 14 : 0); radius: parent.cima || parent.fondo ? 12 : 0; color: riga.index === 0 ? Ui.accent : riga.index % 2 ? Ui.card : Ui.side; border.width: 1; border.color: riga.index === 0 ? Ui.accent : Ui.line } }
                    Repeater {
                        id: cc
                        model: t.colonne
                        Item {
                            id: ce
                            required property int index
                            property alias campo: ed
                            x: index * t.largo; width: t.largo; height: riga.alta
                            readonly property string valore: { t.ver; const q = t.r[riga.index]; return q && q[index] !== undefined ? q[index] : ""; }
                            onValoreChanged: if (ed.text !== valore) ed.text = valore
                            Rectangle { visible: ce.index > 0; width: 1; height: parent.height; color: riga.index === 0 ? Qt.rgba(1, 1, 1, 0.25) : Ui.line }
                            Rectangle { visible: ed.activeFocus; anchors.fill: parent; anchors.margins: 1; radius: Ui.rXs; color: "transparent"; border.width: 2; border.color: riga.index === 0 ? Ui.soleChiaro : Ui.accent }
                            TextEdit {
                                id: ed
                                x: 12; y: 9; width: parent.width - 20; height: parent.height - 9; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; selectByMouse: true; readOnly: t.casa.chiusa
                                color: riga.index === 0 ? "white" : Ui.ink; selectionColor: riga.index === 0 ? "#0B1F66" : Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: riga.index === 0 ? Font.Bold : Font.Medium
                                Component.onCompleted: text = ce.valore
                                onTextChanged: { if (activeFocus && t.r[riga.index][ce.index] !== text) { t.r[riga.index][ce.index] = text; t.manda(); } }
                                onImplicitHeightChanged: riga.misura()
                                onActiveFocusChanged: if (activeFocus) t.casa.prendeFuoco(-1)
                                Keys.onPressed: e => {
                                    const i = riga.index, j = ce.index; e.accepted = true;
                                    if (t.casa.soloAnnulla(e)) return;
                                    if (e.key === Qt.Key_Tab) t.avanti(i, j);
                                    else if (e.key === Qt.Key_Backtab) { if (j > 0) t.vai(i, j - 1); else if (i > 0) t.vai(i - 1, t.colonne - 1); }
                                    else if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { if (i === t.righe - 1) t.esci(1); else t.vai(i + 1, j); }
                                    else if (e.key === Qt.Key_Escape) t.esci(1);
                                    else if (e.key === Qt.Key_Up && positionToRectangle(0).y === cursorRectangle.y) { if (i > 0) t.vai(i - 1, j); else t.esci(-1); }
                                    else if (e.key === Qt.Key_Down && positionToRectangle(length).y === cursorRectangle.y) { if (i < t.righe - 1) t.vai(i + 1, j); else t.esci(1); }
                                    else e.accepted = false;
                                }
                                MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton; cursorShape: Qt.IBeamCursor; onPressed: m => { const p = mapToItem(null, m.x, m.y); t.menu(riga.index, ce.index, p.x, p.y); } }
                            }
                        }
                    }
                }
            }
        }
    }
    component Piu: Rectangle { id: p; signal clicked(); radius: Ui.rS; color: pm.containsMouse ? Ui.accent : Ui.side; opacity: hh.hovered ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Ui.breve } } Ic { anchors.centerIn: parent; name: "plus"; size: 13; color: pm.containsMouse ? "white" : Ui.muted } MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.clicked() } }
    Piu { x: fl.width + 6; width: 20; height: griglia.height; onClicked: { t.colonna(t.colonne); fl.contentX = Math.max(0, fl.contentWidth - fl.width); } }
    Piu { y: griglia.height + 6; width: fl.width; height: 20; onClicked: t.riga(t.righe) }
}
