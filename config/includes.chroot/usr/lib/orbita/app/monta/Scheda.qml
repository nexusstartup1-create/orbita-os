import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// A destra: come sono fatti i pezzi scelti, oppure il montaggio intero se non se n'è scelto nessuno
Rectangle {
    id: p
    property var win
    color: Ui.side
    readonly property var c: win.primo
    readonly property var m: c && win.mat[c.m] || null
    readonly property bool nelVideo: c !== null && win.tipoTraccia(c.tr) === "v"
    readonly property string pagina: { const v = linguette.map(x => x[0]); return v.includes(voluta) ? voluta : v[0] || ""; }
    property string voluta: "quadro"
    readonly property var linguette: !c ? [] : c.titolo ? [["testo", Ui.t("Testo")], ["tempo", Ui.t("Tempo")]] : (nelVideo ? [["quadro", Ui.t("Quadro")], ["colore", Ui.t("Colore")]] : []).concat(m && m.suono ? [["suono", Ui.t("Suono")]] : []).concat([["tempo", Ui.t("Tempo")]])
    function metti(k, v, fine) { const o = {}; o[k] = v; Mnt.cambia(win.sel, o, fine === true); }
    function titolo(k, v, fine) { const o = {}; o[k] = v; metti("titolo", o, fine); }
    function filtro(l, co, s, ca) { Mnt.cambia(win.sel, { luce: l, contr: co, sat: s, caldo: ca }, true); }
    readonly property var secondi: v => (v / Mnt.fps).toLocaleString(Ui.loc, "f", 1) + " s"
    Rectangle { width: 1; height: parent.height; color: Ui.line }
    component Sotto: Text { width: parent.width; wrapMode: Text.Wrap; color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
    component Capo: Text { topPadding: 6; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold }
    component Si: Item { id: si; property string title; property bool on; signal scelto(bool v); width: parent.width; height: 34
        Text { width: parent.width - 56; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; text: si.title; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
        Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; on: si.on; nome: si.title; onToggled: v => si.scelto(v) } }
    component Mano: Cursore { property string k; valore: p.c ? p.c[k] || 0 : 0; onMosso: v => p.metti(k, v); onFinito: Mnt.fineTocco() }

    // ── niente di scelto: il montaggio ──
    Flickable {
        visible: !p.c; anchors.fill: parent; anchors.margins: 16; contentHeight: gen.height; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column { id: gen; width: parent.width; spacing: 12
            Text { text: Ui.t("Il montaggio"); color: Ui.ink; font.family: Ui.display; font.pixelSize: 18; font.weight: Font.Bold }
            Capo { text: Ui.t("Forma") }
            Scelte { nome: Ui.t("Forma"); voci: [["16:9", "16:9"], ["9:16", "9:16"], ["1:1", "1:1"], ["4:5", "4:5"], ["4:3", "4:3"]]; valore: Mnt.forma; onScelto: v => Mnt.metti_forma(v) }
            Sotto { text: ({ "16:9": Ui.t("Per tele e computer"), "9:16": Ui.t("In piedi, per il telefono"), "1:1": Ui.t("Quadrato"), "4:5": Ui.t("Quasi quadrato, in piedi"), "4:3": Ui.t("Come le vecchie tele") })[Mnt.forma] || "" }
            Capo { text: Ui.t("Fotogrammi al secondo") }
            Pick { nome: Ui.t("Fotogrammi al secondo"); menu: p.win.menu; options: Mnt.ritmi.map((r, i) => [i, r.replace(".", Ui.loc.decimalPoint)]); value: Mnt.ritmo; onPicked: v => Mnt.metti_ritmo(v) }
            Capo { text: Ui.t("Come si fa") }
            Sotto { text: Ui.t("Spazio fa partire e ferma. S divide dove sta la testina. Canc elimina e chiude il buco. Le frecce vanno avanti e indietro di un fotogramma, con Maiusc di un secondo.") }
        }
    }

    // ── linguette ──
    Row { id: lin; visible: p.c !== null; x: 10; y: 12; width: parent.width - 20
        Repeater { model: p.linguette
            Rectangle { id: li; required property var modelData; readonly property bool on: p.pagina === modelData[0]; width: lin.width / Math.max(1, p.linguette.length); height: 32; radius: 11; color: on ? Ui.accent : lm.containsMouse ? Ui.hover : "transparent"
                Text { anchors.centerIn: parent; width: parent.width - 6; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: li.modelData[1]; color: li.on ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
                Tasto { ruolo: Accessible.PageTab; nome: li.modelData[1]; acceso: li.on; onPremuto: p.voluta = li.modelData[0] }
                MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.voluta = li.modelData[0] } } } }
    Flickable {
        id: fk
        visible: p.c !== null; anchors.fill: parent; anchors.topMargin: 54; anchors.leftMargin: 16; anchors.rightMargin: 4; clip: true; contentHeight: ld.height + 24; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        Loader { id: ld; width: parent.width - 14; active: p.c !== null; sourceComponent: ({ testo: testo, quadro: quadro, colore: colore, suono: suono, tempo: tempo })[p.pagina] || null; onLoaded: fk.contentY = 0 }
    }

    Component { id: quadro
        Column { width: ld.width; spacing: 10
            Scelte { nome: Ui.t("Quadro"); voci: [[false, Ui.t("Intero"), "fit"], [true, Ui.t("Riempi"), "box"]]; valore: p.c ? p.c.riempi : false; onScelto: v => p.metti("riempi", v, true) }
            Mano { k: "zoom"; nome: Ui.t("Grandezza"); da: 0.1; a: 4; solito: 1; dice: v => Math.round(v * 100) + "%" }
            Mano { k: "x"; nome: Ui.t("Sinistra e destra"); da: -1; a: 1; dalCentro: true }
            Mano { k: "y"; nome: Ui.t("Su e giù"); da: -1; a: 1; dalCentro: true }
            Mano { k: "rot"; nome: Ui.t("Rotazione"); da: -180; a: 180; passo: 1; dalCentro: true; dice: v => Math.round(v) + "°" }
            Row { spacing: 8
                Btn { text: Ui.t("Gira"); icon: "rotate"; onClicked: { const r = p.c.rot + 90; p.metti("rot", r > 180 ? r - 360 : r, true); } }
                Btn { text: Ui.t("Specchia"); onClicked: p.metti("spec", !p.c.spec, true) } }
            Mano { k: "op"; nome: Ui.t("Opacità"); solito: 1; dice: v => Math.round(v * 100) + "%" }
            Capo { text: Ui.t("Ritaglia i bordi") }
            Mano { k: "rl"; nome: Ui.t("Sinistra"); a: 0.9; dice: v => Math.round(v * 100) + "%" }
            Mano { k: "rr"; nome: Ui.t("Destra"); a: 0.9; dice: v => Math.round(v * 100) + "%" }
            Mano { k: "rt"; nome: Ui.t("Sopra"); a: 0.9; dice: v => Math.round(v * 100) + "%" }
            Mano { k: "rb"; nome: Ui.t("Sotto"); a: 0.9; dice: v => Math.round(v * 100) + "%" }
            Btn { text: Ui.t("Com'era"); icon: "undo"; onClicked: Mnt.cambia(p.win.sel, { zoom: 1, x: 0, y: 0, rot: 0, op: 1, rl: 0, rr: 0, rt: 0, rb: 0, spec: false, riempi: false }, true) }
        } }
    Component { id: colore
        Column { width: ld.width; spacing: 10
            Scelte { nome: Ui.t("Colore"); valore: p.c ? [p.c.luce, p.c.contr, p.c.sat, p.c.caldo].map(v => v.toFixed(2)).join() : ""
                voci: [["0.00,0.00,0.00,0.00", Ui.t("Com'era")], ["0.05,0.10,0.10,0.45", Ui.t("Caldo")], ["0.00,0.10,-0.10,-0.45", Ui.t("Freddo")], ["0.05,0.20,0.40,0.05", Ui.t("Vivace")], ["0.10,-0.25,-0.35,0.15", Ui.t("Morbido")], ["0.00,0.20,-1.00,0.00", Ui.t("Bianco e nero")]]
                onScelto: v => { const q = v.split(",").map(Number); p.filtro(q[0], q[1], q[2], q[3]); } }
            Mano { k: "luce"; nome: Ui.t("Luce"); da: -1; a: 1; dalCentro: true }
            Mano { k: "contr"; nome: Ui.t("Contrasto"); da: -1; a: 1; dalCentro: true }
            Mano { k: "sat"; nome: Ui.t("Colori"); da: -1; a: 1; dalCentro: true }
            Mano { k: "caldo"; nome: Ui.t("Calore"); da: -1; a: 1; dalCentro: true }
        } }
    Component { id: suono
        Column { width: ld.width; spacing: 10
            Mano { k: "vol"; nome: Ui.t("Volume"); a: 2; solito: 1; dice: v => Math.round(v * 100) + "%" }
            Si { title: Ui.t("Muto"); on: p.c ? p.c.muto : false; onScelto: v => p.metti("muto", v, true) }
            Si { title: Ui.t("Si abbassa quando si parla"); on: p.c ? p.c.sotto : false; onScelto: v => p.metti("sotto", v, true) }
            Sotto { text: Ui.t("Da accendere sulla musica: scende da sola quando suonano gli altri pezzi, poi risale.") }
            Btn { visible: p.nelVideo && p.m !== null && p.m.tipo === "video" && !p.c.muto; text: Ui.t("Stacca il suono"); icon: "music"; onClicked: Mnt.separa(p.c.id) }
        } }
    Component { id: tempo
        Column { width: ld.width; spacing: 10
            Capo { visible: vl.visible; text: Ui.t("Velocità") }
            Scelte { id: vl; visible: p.m !== null && p.m.tipo !== "foto"; nome: Ui.t("Velocità"); voci: [0.25, 0.5, 1, 1.5, 2, 4].map(v => [v, "×" + String(v).replace(".", Ui.loc.decimalPoint)]); valore: p.c ? p.c.vel : 1; onScelto: v => p.metti("vel", v, true) }
            Capo { text: Ui.t("Dissolvenze") }
            Mano { k: "fin"; nome: Ui.t("All'inizio"); a: Math.round(Mnt.fps * 3); passo: 1; dice: p.secondi }
            Mano { k: "fout"; nome: Ui.t("Alla fine"); a: Math.round(Mnt.fps * 3); passo: 1; dice: p.secondi }
            Capo { text: Ui.t("Passaggio dal pezzo prima") }
            Sotto { visible: !ps.visible; text: Ui.t("Serve un pezzo attaccato subito prima.") }
            Scelte { id: ps; visible: p.c !== null && p.win.pezziDi(p.c.tr).some(o => o.a + o.n === p.c.a); nome: Ui.t("Passaggio dal pezzo prima"); voci: [["", Ui.t("Netto")], ["dissolvi", Ui.t("Sfuma")]].concat(p.nelVideo ? [["nero", Ui.t("Dal nero")], ["scorre", Ui.t("Scorre")]] : []); valore: p.c ? p.c.pas : ""; onScelto: v => p.metti("pas", v, true) }
            Mano { visible: ps.visible && p.c.pas !== ""; k: "pasn"; nome: Ui.t("Quanto dura"); da: 2; a: Math.round(Mnt.fps * 3); solito: Math.round(Mnt.fps * 0.6); passo: 1; dice: p.secondi }
        } }
    Component { id: testo
        Column { width: ld.width; spacing: 10
            Rectangle { width: parent.width; height: Math.max(74, te.contentHeight + 22); radius: 14; color: Ui.card; border.width: te.activeFocus ? 2 : 1; border.color: te.activeFocus ? Ui.accent : Ui.line
                TextEdit { id: te; anchors.fill: parent; anchors.margins: 11; wrapMode: TextEdit.Wrap; selectByMouse: true; textFormat: TextEdit.PlainText; color: Ui.ink; selectionColor: Ui.accent; selectedTextColor: "white"; font.family: Ui.font; font.pixelSize: 14
                    property string per: p.c ? p.c.id : ""
                    activeFocusOnTab: true; Accessible.role: Accessible.EditableText; Accessible.name: Ui.t("Testo del titolo")
                    function prendi() { const t = p.c && p.c.titolo ? p.c.titolo.testo : ""; if (t !== text) text = t; }
                    onPerChanged: prendi()
                    Component.onCompleted: prendi()
                    Connections { target: Mnt; function onCambiato() { te.prendi(); } }
                    onTextChanged: if (p.c && p.c.titolo && text !== p.c.titolo.testo) p.titolo("testo", text)
                    onActiveFocusChanged: if (!activeFocus) Mnt.fineTocco()
                    Keys.onEscapePressed: p.win.base()
                    Destro { campo: te } } }
            Scelte { nome: Ui.t("Stile"); voci: p.win.stili; valore: p.c && p.c.titolo ? p.c.titolo.stile : ""; onScelto: v => p.titolo("stile", v, true) }
            Row { spacing: 6
                Repeater { model: [["#FFFFFF", Ui.t("Bianco")], ["#101828", Ui.t("Nero")], ["#FFC928", Ui.t("Giallo")], ["#FF7A1A", Ui.t("Arancio")], ["#EC4C4C", Ui.t("Rosso")], ["#1F7CF0", Ui.t("Blu")], ["#19B36B", Ui.t("Verde")]]
                    Rectangle { id: co; required property var modelData; readonly property bool on: !!p.c && !!p.c.titolo && Qt.colorEqual(p.c.titolo.colore, modelData[0]); width: 26; height: 26; radius: 13; color: modelData[0]; border.width: on ? 3 : 1; border.color: on ? Ui.accent : Ui.subtle
                        Tasto { ruolo: Accessible.RadioButton; nome: co.modelData[1]; acceso: co.on; onPremuto: p.titolo("colore", co.modelData[0], true) }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: p.titolo("colore", co.modelData[0], true) } } } }
            Scelte { nome: Ui.t("Posizione"); voci: [["alto", Ui.t("In alto")], ["centro", Ui.t("Al centro")], ["basso", Ui.t("In basso")]]; valore: p.c && p.c.titolo ? p.c.titolo.dove : ""; onScelto: v => p.titolo("dove", v, true) }
            Cursore { nome: Ui.t("Grandezza"); da: 0.4; a: 2.5; solito: 1; valore: p.c && p.c.titolo ? p.c.titolo.misura : 1; dice: v => Math.round(v * 100) + "%"; onMosso: v => p.titolo("misura", v); onFinito: Mnt.fineTocco() }
        } }
}
