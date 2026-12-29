import QtQuick
import "../ui"

// Ctrl+K: scrivi cosa vuoi fare, senza cercarlo nei pannelli
Rectangle {
    id: k
    property var app
    property var pannello
    property int ora: 0
    signal immagine()
    signal proietta()
    anchors.fill: parent; visible: false; z: 96; color: Ui.velo
    readonly property var tutti: {
        const u = c => () => app.uno(c), n = Uff.nome, T = Ui.t;
        const v = [[T("Annulla"), "undo", u("Undo")], [T("Grassetto"), "text", u("Bold")], [T("Corsivo"), "text", u("Italic")], [T("Sottolineato"), "text", u("Underline")], [T("Barrato"), "text", u("Strikeout")], [T("Togli la formattazione"), "blur", u("ResetAttributes")], [T("Seleziona tutto"), "fit", u("SelectAll")],
            [T("Immagine"), "img", () => k.immagine()], [T("Commento"), "commento", () => app.commenta()], [T("Esporta in PDF"), "open", () => Uff.esporta("pdf")], [T("Cerca"), "search", () => { app.cerca = true; }]];
        if (n === "scrivi") v.push(...pannello.stili.map(s => [T("Stile: %1", s[1]), "text", () => Uff.stile(s[0])]), [T("Elenco puntato"), "puntini", u("DefaultBullet")], [T("Elenco numerato"), "numeri", u("DefaultNumbering")], [T("Link"), "link", () => app.link()], [T("Pagina nuova"), "salto", u("InsertPagebreak")], [T("Nota a piè di pagina"), "note", u("InsertFootnote")], [T("Numero di pagina"), "numeri", u("InsertPageNumberField")], [T("Data di oggi"), "cal", u("InsertDateField")], [T("Tieni traccia delle modifiche"), "pencil", u("TrackChanges")]);
        if (n === "fogli") v.push([T("Somma"), "somma", u("AutoSum")], [T("Filtro"), "filtro", u("DataFilterAutoFilter")], [T("Unisci le celle"), "unisci", u("ToggleMergeCells")], [T("Testo a capo"), "capo", u("WrapText")], [T("Riga sopra"), "plus", u("InsertRowsBefore")], [T("Riga sotto"), "plus", u("InsertRowsAfter")], [T("Colonna a sinistra"), "plus", u("InsertColumnsBefore")], [T("Colonna a destra"), "plus", u("InsertColumnsAfter")], [T("Valuta"), "somma", u("NumberFormatCurrency")], [T("Percento"), "somma", u("NumberFormatPercent")], [T("Tieni ferma la prima riga"), "riga", u("FreezePanesRow")]);
        if (n === "presenta") v.push([T("Diapositiva nuova"), "plus", u("InsertPage")], [T("Duplica"), "copie", u("DuplicatePage")], [T("Proietta"), "play", () => k.proietta()]);
        const g = pannello.grafica;
        if (n === "scrivi") v.push(...g.blocchi.map(b => [T("Blocco: %1", b[1]), "forme", () => g.blocco(b[0])]), ...Object.keys(g.stili).map(s => [T("Stile grafico: %1", g.nomi[s]), "forme", () => { g.stile = s; g.vestiTutto(); }]));
        if (n === "presenta") v.push(...g.pagine.map(b => [T("Diapositiva composta: %1", b[1]), "forme", () => g.pagina(b[0])]), ...Object.keys(g.stili).map(s => [T("Stile grafico: %1", g.nomi[s]), "forme", () => { g.stile = s; g.vestiTutto(); }]), [T("Anima tutta la diapositiva"), "play", () => { g.chi = "tutto"; g.anima("sale"); }]);
        if (n === "fogli") v.push([T("Crea il quadro d'insieme"), "grafico", () => g.quadro()], [T("Aggiungi la riga dei totali"), "somma", () => g.totali()], ...g.segnali.map(b => [T("Evidenzia: %1", b[1]), "filtro", () => g.segnale(b[0])]), ...g.celle.map(b => [T("Stile di cella: %1", b[1]), "tabella", () => g.cella(b[0])]));
        return v;
    }
    readonly property var mostra: { const w = q.text.trim().toLowerCase(); return w === "" ? tutti : tutti.filter(x => w.split(/\s+/).every(p => x[0].toLowerCase().includes(p))); }
    function apri() { q.text = ""; ora = 0; visible = true; q.input.forceActiveFocus(); }
    function fai(x) { visible = false; app.torna(); x[2](); }
    onMostraChanged: ora = 0
    MouseArea { anchors.fill: parent; onPressed: k.visible = false; onWheel: {} }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter; y: 110; width: 480; height: 64 + Math.min(8, Math.max(1, k.mostra.length)) * 42 + 8; radius: Ui.rXl; color: Ui.card; border.width: 1; border.color: Ui.line
        MouseArea { anchors.fill: parent }
        Field { id: q; x: 12; y: 12; width: parent.width - 24; height: Ui.hGrande; icon: "search"; hint: Ui.t("Cosa vuoi fare?"); onAccepted: if (k.mostra.length) k.fai(k.mostra[k.ora]); onEscaped: { k.visible = false; k.app.torna(); }
            Keys.onDownPressed: k.ora = Math.min(k.mostra.length - 1, k.ora + 1); Keys.onUpPressed: k.ora = Math.max(0, k.ora - 1) }
        Text { visible: k.mostra.length === 0; x: 26; y: 74; text: Ui.t("Niente con questo nome"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tTesto }
        ListView {
            id: lv
            x: 10; y: 62; width: parent.width - 20; height: parent.height - y - 8; clip: true; model: k.mostra; currentIndex: k.ora; highlightMoveDuration: 80
            delegate: Rectangle {
                id: d
                required property var modelData
                required property int index
                width: lv.width; height: 42; radius: Ui.rM; color: index === k.ora ? Ui.alpha(Ui.accent, 0.14) : "transparent"
                Segno { x: 14; anchors.verticalCenter: parent.verticalCenter; name: d.modelData[1]; size: 18; color: d.index === k.ora ? Ui.accent : Ui.muted }
                Text { x: 46; anchors.verticalCenter: parent.verticalCenter; text: d.modelData[0]; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.DemiBold }
                MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onPositionChanged: k.ora = d.index; onClicked: k.fai(d.modelData) }
            }
        }
    }
}
