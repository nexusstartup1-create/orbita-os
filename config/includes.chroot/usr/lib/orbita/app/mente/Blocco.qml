import QtQuick
import "../ui"

// Un blocco della pagina: testo che si veste mentre scrivi, oppure riga, immagine, tabella, bacheca. A sinistra la maniglia
Item {
    id: b
    required property int index
    required property string tipo
    required property string testo
    required property bool on
    required property string dati
    required property int liv
    property var casa
    readonly property bool scrivibile: tipo !== "riga" && tipo !== "img" && tipo !== "tabella" && tipo !== "bacheca"
    readonly property bool vivo: { casa.rev; return casa.vis[index] !== false; }
    readonly property bool scelto: casa.sa >= 0 && index >= casa.sa && index <= casa.sb
    readonly property real rientro: liv * 26
    readonly property real segno: tipo === "punto" || tipo === "numero" || tipo === "fare" || tipo === "piega" ? 30 : tipo === "cita" ? 20 : tipo === "avviso" ? 52 : tipo === "codice" ? 18 : 0
    readonly property real sopra: index === 0 ? 2 : ({ h1: 26, h2: 20, h3: 14, codice: 8, avviso: 8, tabella: 10, bacheca: 12, img: 10, riga: 4, cita: 6 })[tipo] || 3
    readonly property int corpo: ({ h1: 30, h2: 24, h3: 19, codice: 14 })[tipo] || 16
    property alias campo: ed
    width: parent ? parent.width : 0; visible: vivo
    height: vivo ? sopra + dentro.height + (tipo === "codice" || tipo === "avviso" || tipo === "img" || tipo === "tabella" || tipo === "bacheca" ? 8 : 3) : 0

    function prendi(p) {
        if (scrivibile) { ed.forceActiveFocus(); ed.cursorPosition = p < 0 ? ed.length : Math.min(p, ed.length); }
        else if (altro.item && altro.item.prendi) altro.item.prendi(p);
        else casa.scegli(index, index);
    }
    function daX(x, basso) { ed.forceActiveFocus(); const q = ed.mapFromItem(null, x, 0).x; ed.cursorPosition = ed.positionAt(q, basso ? ed.height - 6 : 6); }
    function legameA(x, y) {
        const p = ed.positionAt(x, y), r = /\[\[([^\[\]\n]+)\]\]|https?:\/\/[^\s<>"]+[^\s<>".,;:!?)\]]/g, t = ed.text; let m;
        while ((m = r.exec(t)) !== null) if (p > m.index && p < m.index + m[0].length) { const q = ed.positionToRectangle(p); return Math.abs(q.x - x) < 24 && y >= q.y && y <= q.y + q.height ? (m[1] !== undefined ? { pagina: m[1] } : { sito: m[0] }) : null; }
        return null;
    }
    onTestoChanged: if (ed.text !== testo) { ed.fermo = true; ed.text = testo; ed.fermo = false; }

    Rectangle { visible: b.scelto; x: -8; y: b.sopra - 3; width: parent.width + 16; height: dentro.height + 6; radius: Ui.rS; color: Ui.alpha(Ui.accent, 0.16) }
    HoverHandler { id: passa }

    // ── maniglia: trascina per spostare, clic per il menù; il più aggiunge un blocco sotto ──
    Row {
        id: lato
        x: -56; y: b.sopra + Math.max(0, (b.scrivibile ? ed.primaRiga : 28) - 26) / 2 + (b.tipo === "codice" || b.tipo === "avviso" ? 12 : 0); spacing: 0
        opacity: (passa.hovered || mano.containsMouse || mano.pressed || piu.containsMouse) && b.casa.tira < 0 ? 1 : 0
        Rectangle { width: 24; height: 26; radius: Ui.rXs; color: piu.containsMouse ? Ui.hover : "transparent"; Ic { anchors.centerIn: parent; name: "plus"; size: 15; color: Ui.subtle }
            MouseArea { id: piu; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.casa.aggiungiSotto(b.index) } }
        Rectangle { width: 22; height: 26; radius: Ui.rXs; color: mano.containsMouse || mano.pressed ? Ui.hover : "transparent"
            Grid { anchors.centerIn: parent; columns: 2; spacing: 3; Repeater { model: 6; Rectangle { width: 3; height: 3; radius: height / 2; color: Ui.subtle } } }
            MouseArea {
                id: mano
                property real da: 0
                anchors.fill: parent; hoverEnabled: true; preventStealing: true; cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                onPressed: m => da = m.y
                onPositionChanged: m => { if (pressed && (b.casa.tira >= 0 || Math.abs(m.y - da) > 6)) b.casa.trascina(b.index, mapToItem(b.parent, 0, m.y).y); }
                onReleased: m => { if (b.casa.tira >= 0) b.casa.lascia(); else { const p = mapToItem(null, 0, height); b.casa.menuBlocco(b.index, p.x, p.y); } }
                onCanceled: b.casa.tira = -1
            } }
    }

    Item {
        id: dentro
        x: b.rientro; y: b.sopra; width: parent.width - x
        height: b.scrivibile ? ed.height + (b.tipo === "codice" ? 28 : b.tipo === "avviso" ? 28 : 0) : altro.height
        // ── vestiti ──
        Rectangle { visible: b.tipo === "codice"; anchors.fill: parent; radius: Ui.rM; color: Ui.dark ? "#111722" : "#101A33"
            Text { anchors.right: parent.right; anchors.rightMargin: 44; y: 9; text: b.dati; color: "#8FA3C9"; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Bold }
            IconBtn { z: 2; anchors.right: parent.right; anchors.rightMargin: 6; y: 5; implicitWidth: Ui.hMini; implicitHeight: Ui.hMini; icon: "copy"; ink: "#8FA3C9"; over: "#22304F"; tip: Ui.t("Copia"); onClicked: Sys.copy(b.testo) } }
        Rectangle { visible: b.tipo === "avviso"; anchors.fill: parent; radius: Ui.rM; color: Ui.dark ? "#33291B" : "#FFF1DC"; Rectangle { x: 14; anchors.verticalCenter: parent.verticalCenter; width: 26; height: 26; radius: height / 2; color: Ui.sole; Text { anchors.centerIn: parent; text: "!"; color: "white"; font.family: Ui.display; font.pixelSize: Ui.tCapo; font.weight: Font.Bold } } }
        Rectangle { visible: b.tipo === "cita"; x: 2; width: 4; height: parent.height; radius: width / 2; color: Ui.accent }
        Rectangle { visible: b.tipo === "punto"; x: 9; y: ed.primaRiga / 2 - 3.5; width: 7; height: 7; radius: height / 2; color: b.liv % 2 ? "transparent" : Ui.accent; border.width: 1.6; border.color: Ui.accent }
        Text { visible: b.tipo === "numero"; width: 23; horizontalAlignment: Text.AlignRight; y: (ed.primaRiga - height) / 2; text: { b.casa.rev; return (b.casa.num[b.index] || 1) + "."; } color: Ui.accent; font.family: Ui.font; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
        Rectangle { visible: b.tipo === "fare"; x: 2; y: (ed.primaRiga - 20) / 2; width: 20; height: 20; radius: Ui.rXs; color: b.on ? Ui.accent : "transparent"; border.width: b.on ? 0 : 2; border.color: Ui.dark ? "#56647C" : "#B4C1D3"
            Ic { visible: b.on; anchors.centerIn: parent; name: "check"; size: 14; color: "white"; stroke: 3 }
            MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: b.casa.spunta(b.index) } }
        Rectangle { visible: b.tipo === "piega"; x: 0; y: (ed.primaRiga - 24) / 2; width: 24; height: 24; radius: Ui.rS; color: pg.containsMouse ? Ui.hover : "transparent"
            Ic { anchors.centerIn: parent; name: "right"; size: 15; color: Ui.accent; rotation: b.on ? 90 : 0; Behavior on rotation { NumberAnimation { duration: Ui.breve } } }
            MouseArea { id: pg; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.casa.spunta(b.index) } }
        TextEdit {
            id: ed
            property bool fermo: false
            readonly property real primaRiga: Math.max(corpoFinto.height, 20)
            Text { id: corpoFinto; visible: false; text: "Ag"; font: ed.font }
            visible: b.scrivibile; enabled: visible
            x: b.segno; y: b.tipo === "codice" || b.tipo === "avviso" ? 14 : 0; width: parent.width - x - (b.tipo === "codice" ? 44 : b.tipo === "avviso" ? 18 : 0)
            wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; selectByMouse: true; readOnly: b.casa.chiusa
            color: b.tipo === "codice" ? "#E4ECFB" : b.tipo === "fare" && b.on ? Ui.subtle : b.tipo === "cita" ? Ui.muted : Ui.ink
            selectionColor: Ui.accent; selectedTextColor: "white"
            font.family: b.tipo === "codice" ? Ui.mono : b.tipo[0] === "h" ? Ui.display : Ui.font; font.pixelSize: b.corpo; font.weight: b.tipo[0] === "h" ? Font.Bold : b.tipo === "piega" ? Font.DemiBold : Font.Medium
            font.italic: b.tipo === "cita"; font.strikeout: b.tipo === "fare" && b.on
            Component.onCompleted: { fermo = true; text = b.testo; fermo = false; if (b.scrivibile) Men.vesti(textDocument); }
            onTextChanged: if (!fermo) b.casa.digitato(b.index, ed)
            onActiveFocusChanged: { Men.vivo(textDocument, activeFocus || b.tipo === "codice"); if (activeFocus) { b.casa.prendeFuoco(b.index); } else if (!b.casa.barraTocca) deselect(); }
            Keys.onPressed: e => b.casa.tasto(b.index, ed, e)
            Text { visible: ed.text === "" && ed.preeditText === "" && (ed.activeFocus || b.tipo !== "testo" || (b.index === 0 && b.casa.vuota)); font: ed.font; color: b.tipo === "codice" ? "#7286AE" : Ui.dark ? "#66738A" : "#A5B0C0"
                text: b.tipo === "testo" ? Ui.t("Scrivi, o premi / per scegliere un blocco") : b.casa.nomeTipo(b.tipo) }
            MouseArea {
                id: dito
                property var preso: null
                property var sotto: null
                anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; cursorShape: sotto ? Qt.PointingHandCursor : Qt.IBeamCursor
                onPositionChanged: m => sotto = b.tipo === "codice" ? null : b.legameA(m.x, m.y)
                onPressed: m => {
                    preso = null;
                    if (m.button === Qt.RightButton) { const p = mapToItem(null, m.x, m.y); ed.forceActiveFocus(); b.casa.menuTesto(b.index, ed, p.x, p.y); return; }
                    if (m.modifiers & Qt.ShiftModifier && b.casa.fuoco >= 0 && b.casa.fuoco !== b.index) { b.casa.scegli(b.casa.fuoco, b.index); return; }
                    if (b.tipo !== "codice" && !(m.modifiers & Qt.ShiftModifier)) preso = b.legameA(m.x, m.y);
                    if (!preso) m.accepted = false;
                }
                onClicked: { if (preso) { if (preso.pagina) b.casa.apriTitolo(preso.pagina); else Men.sito(preso.sito); } preso = null; }
            }
        }
        // ── gli altri ──
        Loader { id: altro; width: parent.width; active: !b.scrivibile; sourceComponent: b.tipo === "riga" ? cRiga : b.tipo === "img" ? cImg : b.tipo === "tabella" ? cTab : b.tipo === "bacheca" ? cBac : null }
        Component { id: cRiga; Item { height: 24; Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 2; radius: height / 2; color: Ui.line } MouseArea { anchors.fill: parent; onClicked: b.casa.scegli(b.index, b.index) } } }
        Component { id: cTab; Tabella { casa: b.casa; dati: b.dati; onCambiata: d => b.casa.datiNuovi(b.index, d); onEsci: v => b.casa.accanto(b.index, v) } }
        Component { id: cBac; Bacheca { casa: b.casa; dati: b.dati; onCambiata: d => b.casa.datiNuovi(b.index, d) } }
        Component { id: cImg
            Column {
                id: ci
                readonly property string fonte: { b.casa.rev; return b.dati === "" ? "" : Men.url(b.dati); }
                spacing: 8
                function prendi(p) { if (fonte !== "") dida.forceActiveFocus(); else b.casa.scegli(b.index, b.index); }
                Rectangle { visible: ci.fonte === ""; width: parent.width; height: 84; radius: Ui.rM; color: fm.containsMouse ? Ui.hover : Ui.side
                    Row { anchors.centerIn: parent; spacing: 14; Og { width: 46; height: 46; nome: "foto"; anchors.verticalCenter: parent.verticalCenter }
                        Text { anchors.verticalCenter: parent.verticalCenter; text: b.dati === "" ? Ui.t("Scegli un'immagine, o trascinala qui") : Ui.t("L'immagine non c'è più: scegline un'altra"); color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold } }
                    MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.casa.scegliFoto(b.index) } }
                Item { visible: ci.fonte !== ""; width: foto.width; height: foto.height
                    Image { id: foto; source: ci.fonte; asynchronous: true; autoTransform: true; sourceSize.width: 1600; fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true
                        width: Math.min(b.width - b.rientro, implicitWidth > 0 ? implicitWidth : 300, 520 * (implicitHeight > 0 ? implicitWidth / implicitHeight : 1)); height: implicitWidth > 0 ? width * implicitHeight / implicitWidth : 180 }
                    Tondo { raggio: Ui.rM; sfondo: Ui.card }
                    MouseArea { anchors.fill: parent; onClicked: b.casa.scegli(b.index, b.index) } }
                TextEdit { id: dida; visible: ci.fonte !== ""; width: b.width - b.rientro; text: b.testo; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; selectByMouse: true; color: Ui.muted; selectionColor: Ui.accent; font.family: Ui.font; font.pixelSize: Ui.tVoce
                    onTextChanged: if (activeFocus) b.casa.didascalia(b.index, text)
                    Keys.onReturnPressed: b.casa.accanto(b.index, 1)
                    Keys.onPressed: e => b.casa.soloAnnulla(e)
                    Text { visible: dida.text === ""; text: Ui.t("Didascalia"); color: Ui.subtle; font: dida.font; opacity: 0.7 } }
            } }
    }
}
