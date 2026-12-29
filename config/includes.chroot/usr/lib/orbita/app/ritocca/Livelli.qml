import QtQuick
import Orbita 1.0 as Tela
import "../ui"

// I livelli, dal più vicino al più lontano, e la storia dei passi
Item {
    id: p
    required property var foglio
    required property var menu
    required property var ask
    property string pagina: "livelli"
    readonly property var att: foglio.attivo
    signal scegliImmagine()
    readonly property var fusioni: [["normale", Ui.t("Normale")], ["moltiplica", Ui.t("Moltiplica")], ["scurisci", Ui.t("Scurisci")], ["brucia", Ui.t("Brucia")], ["scolora", Ui.t("Scolora")], ["schiarisci", Ui.t("Schiarisci")], ["schiarita", Ui.t("Scherma")], ["somma", Ui.t("Somma")], ["sovrapponi", Ui.t("Sovrapponi")], ["soffusa", Ui.t("Luce soffusa")], ["decisa", Ui.t("Luce decisa")], ["differenza", Ui.t("Differenza")], ["esclusione", Ui.t("Esclusione")]]
    readonly property var simboli: ({ foto: "img", pennello: "pennello", testo: "text", segni: "pen", sfuma: "sfumatura", regola: "sun" })
    function voci(l) {
        return [[Ui.t("Rinomina"), "pencil", () => p.ask.show(Ui.t("Rinomina il livello"), "", Ui.t("Rinomina"), l.nome, t => p.foglio.rinomina(l.id, t)), false], [Ui.t("Duplica"), "copy", () => { p.foglio.scegli(l.id); p.foglio.duplica(); }, false],
            [Ui.t("Porta su"), "up", () => p.foglio.ordina(l.id, 1), false], [Ui.t("Porta giù"), "down", () => p.foglio.ordina(l.id, -1), false], null,
            ...(l.masc ? [[l.mon ? Ui.t("Spegni la maschera") : Ui.t("Accendi la maschera"), "half", () => { p.foglio.scegli(l.id); p.foglio.usaMaschera(!l.mon); }, false], [Ui.t("Rovescia la maschera"), "refresh", () => { p.foglio.scegli(l.id); p.foglio.rovesciaMaschera(); }, false], [Ui.t("Togli la maschera"), "close", () => { p.foglio.scegli(l.id); p.foglio.togliMaschera(); }, false]] : [[Ui.t("Aggiungi maschera"), "half", () => { p.foglio.scegli(l.id); p.foglio.maschera(); }, false]]), null,
            [Ui.t("Copia di tutto in un livello"), "grid", () => p.foglio.unisci(), false], [Ui.t("Elimina"), "trash", () => { p.foglio.scegli(l.id); p.foglio.elimina(); }, true]];
    }
    Scelte { id: linguette; x: 16; y: 14; valore: p.pagina; voci: [["livelli", Ui.t("Livelli")], ["storia", Ui.t("Storia")]]; onScelta: v => p.pagina = v }
    Row {
        visible: p.pagina === "livelli"; anchors.right: parent.right; anchors.rightMargin: 12; y: 12
        Attrezzo { sotto: true; icona: "img"; nome: Ui.t("Aggiungi un'immagine"); onClicked: p.scegliImmagine() }
        Attrezzo { sotto: true; icona: "plus"; nome: Ui.t("Livello vuoto da dipingere"); onClicked: p.foglio.nuovo() }
    }

    // ── livello attivo: quanto si vede e come si mescola ──
    Column {
        id: su
        visible: p.pagina === "livelli"; x: 16; y: 58; width: parent.width - 32; spacing: 8
        Regolo { width: parent.width; nome: Ui.t("Opacità"); da: 0; base: 100; unita: "%"; valore: Math.round((p.att.op ?? 1) * 100); onMossa: v => p.foglio.opacita(v / 100, true); onLasciata: v => p.foglio.opacita(v / 100, false) }
        Row { spacing: 6
            Pick { property string title: Ui.t("Metodo di fusione"); nome: title; width: 150; menu: p.menu; options: p.fusioni; value: p.att.fus; onPicked: v => p.foglio.fusione(v) }
            Attrezzo { icona: "maschera"; nome: p.att.masc ? Ui.t("Togli la maschera") : p.foglio.selezione ? Ui.t("Maschera dalla selezione") : Ui.t("Aggiungi maschera"); on: !!p.att.masc; onClicked: p.att.masc ? p.foglio.togliMaschera() : p.foglio.maschera() }
            Attrezzo { icona: "trash"; nome: Ui.t("Elimina livello"); onClicked: p.foglio.elimina() }
        }
    }
    Rectangle { visible: su.visible; x: 0; y: su.y + su.height + 10; width: parent.width; height: 1; color: Ui.line }

    ListView {
        id: el
        visible: p.pagina === "livelli"; anchors.fill: parent; anchors.topMargin: su.y + su.height + 16; anchors.bottomMargin: 6; anchors.leftMargin: 8; anchors.rightMargin: 8; clip: true; boundsBehavior: Flickable.StopAtBounds
        model: p.foglio.livelli; spacing: 2; reuseItems: false
        property int trascino: -1
        property real ty: 0
        readonly property int meta: trascino < 0 ? -1 : Math.max(0, Math.min(count, Math.round(ty / 54)))
        delegate: Rectangle {
            id: v
            required property var modelData
            required property int index
            readonly property var l: modelData
            width: el.width; height: 52; radius: 13; color: l.att ? Ui.alpha(Ui.accent, 0.14) : ma.containsMouse ? Ui.hover : "transparent"; opacity: el.trascino === index ? 0.45 : 1
            Tasto { ruolo: Accessible.ListItem; nome: v.l.nome + (v.l.vis ? "" : ", " + Ui.t("nascosto")) + (v.l.blocca ? ", " + Ui.t("bloccato") : ""); acceso: v.l.att; onPremuto: p.foglio.scegli(v.l.id) }
            MouseArea {
                id: ma
                property real y0: 0
                anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: true
                onPressed: m => y0 = m.y
                onPositionChanged: m => { if (pressed && (el.trascino >= 0 || Math.abs(m.y - y0) > 9)) { el.trascino = v.index; el.ty = mapToItem(el.contentItem, 0, m.y).y; } }
                onReleased: { if (el.trascino >= 0) { const da = el.trascino, a = el.meta; el.trascino = -1; if (a !== da && a !== da + 1) p.foglio.mettiA(v.l.id, a > da ? a - 1 : a); } }
                onClicked: m => { if (m.button === Qt.RightButton) { const q = mapToItem(p.menu, m.x, m.y); p.menu.show(q.x - 200, q.y, p.voci(v.l)); } else if (el.trascino < 0) p.foglio.scegli(v.l.id); }
                onDoubleClicked: p.ask.show(Ui.t("Rinomina il livello"), "", Ui.t("Rinomina"), v.l.nome, t => p.foglio.rinomina(v.l.id, t))
            }
            Attrezzo { x: 2; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 34; lato: 17; icona: v.l.vis ? "eye" : "occhioNo"; nome: v.l.vis ? Ui.t("Nascondi") : Ui.t("Mostra"); sotto: v.index < 2; opacity: v.l.vis ? 1 : 0.55; onClicked: p.foglio.mostra(v.l.id, !v.l.vis) }
            Item {
                id: mini
                x: 34; width: 52; height: 40; anchors.verticalCenter: parent.verticalCenter
                Tela.Miniatura { visible: v.l.tipo !== "regola"; anchors.fill: parent; anchors.margins: 2; foglio: p.foglio; chi: v.l.id; segnale: v.l.v }
                Rectangle { visible: v.l.tipo === "regola"; anchors.centerIn: parent; width: 36; height: 34; radius: 10; color: Ui.alpha(Ui.accent, 0.14); Segno { anchors.centerIn: parent; nome: "sun"; lato: 19; colore: Ui.accent } }
                Rectangle { visible: v.l.att && v.l.masc && !p.foglio.suMaschera; anchors.fill: parent; radius: 8; color: "transparent"; border.width: 2; border.color: Ui.accent }
                MouseArea { anchors.fill: parent; enabled: v.l.masc; onClicked: p.foglio.scegli(v.l.id, false) }
            }
            Item {
                visible: v.l.masc; x: 88; width: 46; height: 40; anchors.verticalCenter: parent.verticalCenter; opacity: v.l.mon ? 1 : 0.35
                Tela.Miniatura { anchors.fill: parent; anchors.margins: 2; foglio: p.foglio; chi: v.l.id; masc: true; segnale: v.l.v }
                Rectangle { visible: v.l.att && p.foglio.suMaschera; anchors.fill: parent; radius: 8; color: "transparent"; border.width: 2; border.color: Ui.accent }
                Tasto { nome: Ui.t("Maschera di %1", v.l.nome); acceso: v.l.att && p.foglio.suMaschera; onPremuto: p.foglio.scegli(v.l.id, true) }
                MouseArea { anchors.fill: parent; onClicked: p.foglio.scegli(v.l.id, true) }
            }
            Column {
                x: v.l.masc ? 140 : 94; width: parent.width - x - 36; anchors.verticalCenter: parent.verticalCenter
                Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: v.l.nome; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: v.l.att ? Font.Bold : Font.DemiBold }
                Text { visible: text !== ""; width: parent.width; elide: Text.ElideRight; text: [v.l.fus !== "normale" ? (p.fusioni.find(f => f[0] === v.l.fus) || ["", ""])[1] : "", v.l.op < 0.995 ? Math.round(v.l.op * 100) + "%" : ""].filter(x => x).join(" · "); color: Ui.muted; font.family: Ui.font; font.pixelSize: 11 }
            }
            Attrezzo { anchors.right: parent.right; anchors.rightMargin: 3; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 34; lato: 16; visible: v.l.blocca || v.l.att || ma.containsMouse; opacity: v.l.blocca ? 1 : 0.55; icona: v.l.blocca ? "lock" : "aperto"; nome: v.l.blocca ? Ui.t("Sblocca") : Ui.t("Blocca"); sotto: v.index < 2; onClicked: p.foglio.blocca(v.l.id, !v.l.blocca) }
        }
        Rectangle { parent: el.contentItem; visible: el.meta >= 0; x: 6; y: el.meta * 54 - 2; width: el.width - 12; height: 3; radius: 1.5; color: Ui.accent; z: 5 }
    }

    // ── storia ──
    ListView {
        id: st
        visible: p.pagina === "storia"; anchors.fill: parent; anchors.topMargin: 58; anchors.bottomMargin: 6; anchors.leftMargin: 8; anchors.rightMargin: 8; clip: true; boundsBehavior: Flickable.StopAtBounds
        model: [Ui.t("Come l'hai aperta")].concat(p.foglio.passi); onCountChanged: positionViewAtEnd()
        delegate: Rectangle {
            id: s
            required property string modelData
            required property int index
            readonly property bool ora: index === p.foglio.passo
            width: st.width; height: 34; radius: 11; color: ora ? Ui.alpha(Ui.accent, 0.14) : ms.containsMouse ? Ui.hover : "transparent"; opacity: index > p.foglio.passo ? 0.45 : 1
            Rectangle { x: 13; anchors.verticalCenter: parent.verticalCenter; width: 8; height: 8; radius: 4; color: s.ora ? Ui.accent : Ui.subtle }
            Text { x: 32; width: parent.width - 42; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: s.modelData; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: s.ora ? Font.Bold : Font.Medium }
            Tasto { ruolo: Accessible.ListItem; nome: s.modelData; acceso: s.ora; onPremuto: p.foglio.vaiPasso(s.index) }
            MouseArea { id: ms; anchors.fill: parent; hoverEnabled: true; onClicked: p.foglio.vaiPasso(s.index) }
        }
    }
}
