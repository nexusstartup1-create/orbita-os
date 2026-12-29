import QtQuick
import "../ui"

// Bacheca: colonne con le schede da trascinare. dati = [{"nome": "Da fare", "schede": ["…"]}, …] in JSON
Item {
    id: k
    property var casa
    property string dati
    property string mandati: ""
    property var c: []
    property int ver: 0
    property var tira: null                 // {c, s, testo, x, y, ac, as}: la scheda che si sta spostando
    property var apri: null                 // [colonna, scheda] da aprire appena compare
    readonly property var tinte: ["#1B3FB8", "#E9780F", "#138A58", "#0F8FB8", "#6B4FD8", "#4A566E"]
    readonly property real largo: Math.max(196, Math.min(280, (width - 44 - 12 * (c.length - 1)) / Math.max(1, c.length)))
    signal cambiata(string d)
    height: riga.height + 4
    function leggi() { if (dati === mandati) return; let q; try { q = JSON.parse(dati); } catch (e) { q = []; } c = q.map(x => ({ nome: String(x.nome || ""), schede: (x.schede || []).map(String) })); mandati = dati; ver++; }
    onDatiChanged: leggi()
    Component.onCompleted: leggi()
    function manda(nuovo) { mandati = JSON.stringify(c); if (nuovo) { casa.annota(); c = JSON.parse(mandati); ver++; } cambiata(mandati); if (nuovo) casa.annota(); }
    function prendi(p) { if (c.length) aggiungi(0); }
    function aggiungi(i) { apri = [i, c[i].schede.length]; c[i].schede.push(""); manda(true); }
    function via(i, s) { c[i].schede.splice(s, 1); manda(true); }
    function dove(x, y) {
        const p = riga.mapFromItem(k, x, y); let i = Math.max(0, Math.min(c.length - 1, Math.floor(p.x / (largo + 12)))); const col = cr.itemAt(i); let s = 0;
        for (let n = 0; n < col.carte.count; n++) { const q = col.carte.itemAt(n), m = q.mapToItem(k, 0, q.height / 2).y; if (y > m) s = n + 1; }
        return [i, s];
    }
    function posa() {
        const t = tira; tira = null; if (!t) return;
        let s = t.as; const x = c[t.c].schede.splice(t.s, 1)[0]; if (t.ac === t.c && s > t.s) s--; c[t.ac].schede.splice(s, 0, x); manda(true);
    }
    function sposta(i, v) { const j = i + v; if (j < 0 || j >= c.length) return; const x = c.splice(i, 1)[0]; c.splice(j, 0, x); manda(true); }
    Flickable {
        id: fl
        width: parent.width; height: riga.height; contentWidth: riga.width + 44; clip: true; interactive: contentWidth > width && !k.tira; boundsBehavior: Flickable.StopAtBounds
        Row {
            id: riga
            spacing: 12
            Repeater {
                id: cr
                model: k.c
                Rectangle {
                    id: col
                    required property var modelData
                    required property int index
                    property alias carte: sr
                    width: k.largo; height: dent.height + 20; radius: Ui.rM; color: k.tira && k.tira.ac === index ? Ui.hover : Ui.side
                    Column {
                        id: dent
                        x: 9; y: 9; width: parent.width - 18; spacing: 7
                        Rectangle {
                            width: parent.width; height: 34; radius: Ui.rS; color: k.tinte[col.index % k.tinte.length]
                            TextInput { id: nm; x: 12; width: parent.width - 74; height: parent.height; clip: true; verticalAlignment: TextInput.AlignVCenter; text: col.modelData.nome; selectByMouse: true; readOnly: k.casa.chiusa; color: "white"; selectionColor: "#0B1F66"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold
                                onTextEdited: { k.c[col.index].nome = text; k.manda(false); }
                                onActiveFocusChanged: if (activeFocus) k.casa.prendeFuoco(-1)
                                Keys.onPressed: e => k.casa.soloAnnulla(e)
                                Text { visible: nm.text === ""; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Nome"); color: Qt.rgba(1, 1, 1, 0.7); font: nm.font } }
                            Text { anchors.right: parent.right; anchors.rightMargin: 38; anchors.verticalCenter: parent.verticalCenter; text: { k.ver; return col.modelData.schede.length; } color: Qt.rgba(1, 1, 1, 0.85); font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold }
                            IconBtn { anchors.right: parent.right; anchors.rightMargin: 3; anchors.verticalCenter: parent.verticalCenter; implicitWidth: Ui.hMini; implicitHeight: Ui.hMini; icon: "gear"; ink: "white"; over: Qt.rgba(1, 1, 1, 0.2)
                                onClicked: { const p = mapToItem(null, 0, height + 2); k.casa.menu.show(p.x, p.y, [[Ui.t("Sposta a sinistra"), "left", () => k.sposta(col.index, -1)], [Ui.t("Sposta a destra"), "right", () => k.sposta(col.index, 1)], null, [Ui.t("Elimina la colonna"), "trash", () => { k.c.splice(col.index, 1); k.manda(true); }, true]]); } }
                        }
                        Repeater {
                            id: sr
                            model: col.modelData.schede
                            Rectangle {
                                id: s
                                required property string modelData
                                required property int index
                                readonly property bool mossa: k.tira !== null && k.tira.c === col.index && k.tira.s === index
                                property bool aperta: false
                                width: dent.width; height: Math.max(38, tx.implicitHeight + 20); radius: Ui.rS; color: Ui.card; opacity: mossa ? 0.35 : 1; border.width: tx.activeFocus ? 2 : 1; border.color: tx.activeFocus ? Ui.accent : Ui.line
                                function scrivi() { aperta = true; tx.forceActiveFocus(); tx.cursorPosition = tx.length; }
                                Component.onCompleted: if (k.apri && k.apri[0] === col.index && k.apri[1] === index) { k.apri = null; Qt.callLater(() => s.scrivi()); }
                                Rectangle { visible: k.tira !== null && k.tira.ac === col.index && k.tira.as === s.index; y: -5; width: parent.width; height: 3; radius: height / 2; color: Ui.accent }
                                TextEdit { id: tx; x: 12; y: 10; width: parent.width - 24; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; text: s.modelData; readOnly: k.casa.chiusa; selectByMouse: true; color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Medium
                                    onTextChanged: if (activeFocus) { k.c[col.index].schede[s.index] = text; k.manda(false); }
                                    onActiveFocusChanged: { if (activeFocus) k.casa.prendeFuoco(-1); else { s.aperta = false; deselect(); } }
                                    Keys.onPressed: e => {
                                        if (k.casa.soloAnnulla(e)) return;
                                        if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { e.accepted = true; if (text.trim() !== "") { k.apri = [col.index, s.index + 1]; k.c[col.index].schede.splice(s.index + 1, 0, ""); k.manda(true); } }
                                        else if (e.key === Qt.Key_Backspace && text === "") { e.accepted = true; k.via(col.index, s.index); }
                                        else if (e.key === Qt.Key_Escape) { e.accepted = true; focus = false; if (text === "") k.via(col.index, s.index); }
                                    } }
                                MouseArea {
                                    anchors.fill: parent; enabled: !s.aperta; hoverEnabled: true; preventStealing: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: k.tira ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                    property point da
                                    onPressed: m => da = Qt.point(m.x, m.y)
                                    onPositionChanged: m => { if (!(pressedButtons & Qt.LeftButton) || k.casa.chiusa) return; if (!k.tira && Math.abs(m.x - da.x) + Math.abs(m.y - da.y) < 8) return;
                                        const p = mapToItem(k, m.x, m.y), d = k.dove(p.x, p.y); k.tira = { c: col.index, s: s.index, testo: s.modelData, x: p.x - da.x, y: p.y - da.y, ac: d[0], as: d[1] }; }
                                    onReleased: m => { if (k.tira) { k.posa(); return; } if (m.button === Qt.RightButton) { const p = mapToItem(null, m.x, m.y); k.casa.menu.show(p.x, p.y, [[Ui.t("Copia"), "copy", () => Sys.copy(s.modelData)], [Ui.t("Elimina"), "trash", () => k.via(col.index, s.index), true]]); } else s.scrivi(); }
                                    onCanceled: k.tira = null
                                }
                            }
                        }
                        Rectangle { visible: k.tira !== null && k.tira.ac === col.index && k.tira.as === col.modelData.schede.length; width: parent.width; height: 3; radius: height / 2; color: Ui.accent }
                        Rectangle { visible: !k.casa.chiusa; width: parent.width; height: 32; radius: Ui.rS; color: am.containsMouse ? Ui.card : "transparent"
                            Row { x: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8; Ic { name: "plus"; size: 14; color: Ui.muted; anchors.verticalCenter: parent.verticalCenter } Text { text: Ui.t("Aggiungi"); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.DemiBold } }
                            MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: k.aggiungi(col.index) } }
                    }
                }
            }
            IconBtn { visible: !k.casa.chiusa; implicitWidth: Ui.hPiccolo; implicitHeight: Ui.hPiccolo; icon: "plus"; ink: Ui.muted; tip: Ui.t("Colonna nuova"); onClicked: { k.c.push({ nome: "", schede: [] }); k.manda(true); } }
        }
    }
    Rectangle { visible: k.tira !== null; z: 5; x: k.tira ? k.tira.x : 0; y: k.tira ? k.tira.y : 0; width: k.largo - 18; height: gt.implicitHeight + 20; radius: Ui.rS; rotation: 2.5; color: Ui.card; border.width: 2; border.color: Ui.accent
        Text { id: gt; x: 12; y: 10; width: parent.width - 24; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: k.tira ? k.tira.testo : ""; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Medium } }
}
