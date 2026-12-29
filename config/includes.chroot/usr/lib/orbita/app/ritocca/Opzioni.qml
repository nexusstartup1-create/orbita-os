import QtQuick
import "../ui"

// La striscia sopra gli attrezzi: grandezza, colore, tolleranza… solo quello che serve all'attrezzo in mano
Rectangle {
    id: o
    required property var win
    required property var foglio
    required property var tavolozza
    property real massimo: 900
    readonly property string t: win.tool
    readonly property var l: foglio.attivo
    readonly property bool scritta: win.banco === "componi" && l.tipo === "testo" && (t === "testo" || t === "sposta")
    readonly property bool tinta: win.banco === "componi" && l.tipo === "sfuma" && t === "sposta"
    visible: foglio.aperta && win.banco !== "segna" && (win.dipinge || win.seleziona || foglio.selezione || scritta || tinta || t === "secchiello" || t === "sfumatura" || t === "testo")
    width: Math.min(massimo, fila.implicitWidth + 28); height: 50; radius: 25; color: Ui.card; border.width: 1; border.color: Ui.line
    component Num: Regolo { width: 118; height: 40; y: 6 }
    component Filo: Rectangle { width: 1; height: 24; y: 13; color: Ui.line }
    component Chiaro: Rectangle {
        id: ch
        property string testo
        property bool on: false
        signal clicked()
        y: 9; width: ct.implicitWidth + 20; height: 32; radius: 11; color: on ? Ui.alpha(Ui.accent, 0.18) : cm.containsMouse ? Ui.hover : "transparent"
        Text { id: ct; anchors.centerIn: parent; text: ch.testo; color: ch.on ? Ui.accent : Ui.ink; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold }
        Tasto { nome: ch.testo; acceso: ch.on; onPremuto: ch.clicked() }
        MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ch.clicked() }
    }
    function stile(d, vivo) { foglio.stileTesto(d, !!vivo); }
    Flickable {
        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; contentWidth: fila.implicitWidth; clip: contentWidth > width; boundsBehavior: Flickable.StopAtBounds; interactive: contentWidth > width; flickableDirection: Flickable.HorizontalFlick
        Row {
            id: fila
            height: 50; spacing: 10
            // selezioni
            Scelte { visible: o.win.seleziona; y: 9; valore: o.win.come; voci: [["nuova", Ui.t("Nuova")], ["piu", Ui.t("Aggiungi")], ["meno", Ui.t("Togli")]]; onScelta: v => o.win.come = v }
            Num { visible: o.t === "bacchetta" || o.t === "secchiello"; nome: Ui.t("Tolleranza"); da: 0; a: 120; base: 28; valore: o.win.tolleranza; onLasciata: v => o.win.tolleranza = v }
            Chiaro { visible: o.t === "bacchetta" || o.t === "secchiello"; testo: Ui.t("Solo lì attaccato"); on: o.win.vicini; onClicked: o.win.vicini = !o.win.vicini }
            Filo { visible: o.foglio.selezione && o.win.seleziona }
            Chiaro { visible: o.foglio.selezione; testo: Ui.t("Inverti"); onClicked: o.foglio.sel("inverti") }
            Chiaro { visible: o.foglio.selezione; testo: Ui.t("Sfuma"); onClicked: o.foglio.sel("sfuma", Math.max(2, Math.max(o.foglio.imgWidth, o.foglio.imgHeight) / 150)) }
            Chiaro { visible: o.foglio.selezione && o.win.banco === "componi"; testo: Ui.t("Metti in un livello"); onClicked: { if (o.foglio.stacca()) o.win.tool = "sposta"; } }
            Chiaro { visible: o.foglio.selezione && o.win.banco === "componi"; testo: Ui.t("Cancella"); onClicked: o.foglio.svuota() }
            Chiaro { visible: o.foglio.selezione; testo: Ui.t("Deseleziona"); onClicked: o.foglio.sel("niente") }
            // pennelli
            Text { visible: o.win.dipinge && o.foglio.suMaschera && o.t !== "cerotto" && o.t !== "timbro"; height: 50; verticalAlignment: Text.AlignVCenter; text: Ui.t("Nella maschera"); color: Ui.accent; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.Bold }
            Num { visible: o.win.dipinge; nome: Ui.t("Grandezza"); da: 1; a: Math.max(200, Math.round(Math.max(o.foglio.imgWidth, o.foglio.imgHeight) / 8)); base: 30; curvo: true; valore: Math.round(o.win.raggio); onMossa: v => o.win.raggio = v; onLasciata: v => o.win.raggio = v }
            Num { visible: o.win.dipinge && o.t !== "cerotto"; nome: Ui.t("Durezza"); da: 0; base: 60; valore: o.win.durezza; onLasciata: v => o.win.durezza = v }
            Num { visible: o.win.dipinge && o.t !== "cerotto"; nome: Ui.t("Forza"); da: 5; base: 100; unita: "%"; valore: o.win.forza; onLasciata: v => o.win.forza = v }
            Text { visible: o.t === "timbro" && o.foglio.fontePresa.length === 0; height: 50; verticalAlignment: Text.AlignVCenter; text: Ui.t("Alt e un clic: da dove copiare"); color: Ui.muted; font.family: Ui.font; font.pixelSize: 12 }
            Scelte { visible: o.t === "sfumatura"; y: 9; valore: o.win.forma; voci: [["dritta", Ui.t("Dritta")], ["tonda", Ui.t("Tonda")]]; onScelta: v => o.win.forma = v }
            Colori { visible: ["pennello", "secchiello", "sfumatura"].includes(o.t) || (o.t === "testo" && !o.scritta); y: 7; colore: o.win.ink; tavolozza: o.tavolozza; onScelto: v => o.win.ink = v }
            Chiaro { visible: o.t === "sfumatura"; testo: Ui.t("Finisce trasparente"); on: o.win.sfumaVuota; onClicked: o.win.sfumaVuota = !o.win.sfumaVuota }
            Colori { visible: o.t === "sfumatura" && !o.win.sfumaVuota; y: 7; pronti: []; colore: o.win.ink2; tavolozza: o.tavolozza; onScelto: v => o.win.ink2 = v }
            // la scritta scelta
            Num { visible: o.scritta; nome: Ui.t("Grandezza"); da: 8; a: Math.max(300, Math.round(o.foglio.imgWidth / 3)); base: 24; curvo: true; valore: o.scritta ? Math.round(o.l.testo.px) : 24; onMossa: v => o.stile({ px: v }, true); onLasciata: v => o.stile({ px: v }) }
            Pick { visible: o.scritta; y: 8; width: 142; nome: Ui.t("Carattere"); menu: o.menu; options: [["Manrope", "Manrope"], ["Space Grotesk", "Space Grotesk"], ["Bebas Neue", "Bebas Neue"], ["Roboto Flex", "Roboto Flex"], ["Liberation Serif", "Liberation Serif"], ["JetBrains Mono", "JetBrains Mono"]]; value: o.scritta ? o.l.testo.fam || "Manrope" : "Manrope"; onPicked: v => o.stile({ fam: v }) }
            Row { visible: o.scritta; y: 7
                readonly property var d: o.scritta ? o.l.testo : ({})
                Attrezzo { icona: "text"; nome: Ui.t("Grassetto"); on: (parent.d.peso || 700) > 500; onClicked: o.stile({ peso: on ? 400 : 700 }) }
                Attrezzo { icona: ({ s: "sinistra", c: "centro", d: "destra" })[parent.d.all || "s"]; nome: Ui.t("Allineamento"); onClicked: o.stile({ all: ({ s: "c", c: "d", d: "s" })[parent.d.all || "s"] }) } }
            Chiaro { visible: o.scritta; testo: Ui.t("Contorno"); on: o.scritta && o.l.testo.bordo !== false; onClicked: o.stile({ bordo: !on }) }
            Colori { visible: o.scritta; y: 7; colore: o.scritta ? o.l.testo.c : "#FF7A1A"; tavolozza: o.tavolozza; onScelto: v => o.stile({ c: String(v) }) }
            Colori { visible: o.tinta; y: 7; colore: o.tinta ? o.l.sfuma.c1 : "#FF7A1A"; tavolozza: o.tavolozza; onScelto: v => o.foglio.stileSfuma({ c1: String(v) }) }
        }
    }
    property var menu: null
}
