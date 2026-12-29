import QtQuick
import QtQuick.Controls.Basic as C
import "../ui"

// La colonna di destra: quello che si può cambiare di ciò che è scelto; se non è scelto niente, il documento
Item {
    id: p
    property var app                       // la finestra: menu, domande, selettori
    readonly property var i: Imp.info
    readonly property var d: Imp.doc
    readonly property bool nulla: !i.n
    readonly property bool uno: i.n === 1
    readonly property bool testo: i.k === "testo"
    readonly property bool foto: i.k === "foto"
    readonly property bool forma: ["rett", "cerchio", "triangolo", "stella", "linea"].includes(i.k)
    readonly property var t: i.par || ({})
    readonly property real meta: (width - 32 - 8) / 2
    function posto(o) { return o.mapToItem(null, 0, o.height + 4); }

    component Sez: Column {
        property string titolo
        default property alias dentro: cc.data
        width: p.width - 32; x: 16; spacing: 9
        Text { text: parent.titolo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Bold; Accessible.role: Accessible.Heading; Accessible.name: text }
        Flow { id: cc; width: parent.width; spacing: 8 }
    }
    component Mezzo: Numero { width: p.meta }
    component Riga: Item {
        id: rg
        property string title
        default property alias dentro: rc.data
        width: p.width - 32; height: 32
        Text { anchors.verticalCenter: parent.verticalCenter; width: parent.width - rc.width - 8; elide: Text.ElideRight; text: rg.title; color: Ui.muted; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.Medium }
        Row { id: rc; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 6 }
    }
    component Fila: Rectangle {              // pulsanti attaccati, uno solo acceso
        id: fl
        property var voci: []                // [valore, simbolo, nome]
        property var ora
        signal preso(var v)
        width: fr.width + 6; height: 34; radius: 12; color: Ui.bg; border.width: 1; border.color: Ui.line
        Row { id: fr; x: 3; y: 3; Repeater { model: fl.voci; Att { required property var modelData; width: 34; height: 28; radius: 9; icon: modelData[1]; tip: modelData[2]; on: fl.ora === modelData[0]; onClicked: fl.preso(modelData[0]) } } }
    }
    component Scelta: Rectangle {
        id: sc
        property string testo
        property string nome
        property bool aperto: false
        signal clicked()
        height: 34; radius: 11; color: sm.containsMouse ? Ui.hover : Ui.bg; border.width: 1; border.color: Ui.line
        Text { x: 12; width: parent.width - 36; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight; textFormat: Text.PlainText; text: sc.testo; color: Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
        Ic { anchors.right: parent.right; anchors.rightMargin: 11; anchors.verticalCenter: parent.verticalCenter; name: "right"; rotation: 90; size: 13; color: Ui.muted }
        Tasto { ruolo: Accessible.ComboBox; nome: (sc.nome !== "" ? sc.nome + ", " : "") + sc.testo; onPremuto: sc.clicked() }
        MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sc.clicked() }
    }
    component Bot: Btn { implicitHeight: 34; radius: 12 }
    function elenco(o, L, ora, f) { const q = posto(o); p.app.menu.show(q.x, q.y, L.map(v => [v[1], v[0] === ora ? "check" : "", () => f(v[0])])); }

    readonly property var pesi: [[300, Ui.t("Leggero")], [400, Ui.t("Normale")], [500, Ui.t("Medio")], [600, Ui.t("Deciso")], [700, Ui.t("Grassetto")], [800, Ui.t("Molto grasso")]]
    function menuStile(o) {
        const s = p.d.stili.find(x => x.id === p.i.stile), q = posto(o), L = [];
        if (s) { L.push([Ui.t("Aggiorna «%1» da questo testo", Ui.t(s.n)), "refresh", () => Imp.stileDaQui(s.id)]); if (p.i.ritocchi) L.push([Ui.t("Rimetti lo stile com’è"), "undo", () => Imp.stile(s.id)]); }
        L.push([Ui.t("Stile nuovo da questo testo"), "plus", () => p.app.chiedi.show(Ui.t("Stile nuovo"), Ui.t("Lo potrai usare su altri paragrafi. Se cambi lo stile, cambiano tutti insieme."), Ui.t("Crea"), "", n => Imp.stileNuovo(n))]);
        if (s) { L.push([Ui.t("Rinomina"), "pencil", () => p.app.chiedi.show(Ui.t("Rinomina lo stile"), "", Ui.t("Rinomina"), Ui.t(s.n), n => Imp.stileNome(s.id, n))]); if (p.d.stili.length > 1) L.push([Ui.t("Elimina"), "trash", () => Imp.stileVia(s.id), true]); }
        p.app.menu.show(q.x, q.y, L);
    }

    Flickable {
        id: fk
        anchors.fill: parent; contentHeight: col.height + 32; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar { visible: size < 1; contentItem: Rectangle { implicitWidth: 5; radius: 3; color: Ui.alpha(Ui.ink, 0.2) } }
        Column {
            id: col
            y: 16; width: parent.width; spacing: 20

            // ── il documento ──
            Sez { visible: p.nulla; titolo: Ui.t("Pagina")
                Scelta { id: fo; width: p.width - 32; nome: Ui.t("Formato"); testo: p.app.nomeFormato(p.d.formato || "misura")
                    onClicked: p.elenco(fo, p.app.formati.map(f => [f, p.app.nomeFormato(f)]), p.d.formato, f => Imp.documento("formato", f)) }
                Mezzo { nome: Ui.t("Largo"); valore: p.d.w || 0; da: 10; a: 2000; onScelto: v => Imp.documento("w", v) }
                Mezzo { nome: Ui.t("Alto"); valore: p.d.h || 0; da: 10; a: 2000; onScelto: v => Imp.documento("h", v) }
                Bot { visible: p.d.w !== p.d.h; text: Ui.t("Gira la pagina"); icon: "rotate"; onClicked: Imp.documento("gira", 0) }
                Riga { title: Ui.t("Pagine affiancate"); Toggle { nome: Ui.t("Pagine affiancate"); on: !!p.d.fronte; onToggled: v => Imp.documento("fronte", v) } } }
            Sez { visible: p.nulla; titolo: Ui.t("Margini e colonne")
                Mezzo { nome: Ui.t("Sopra"); valore: p.d.marg ? p.d.marg[0] : 0; da: 0; onScelto: v => Imp.documento("marg0", v) }
                Mezzo { nome: Ui.t("Sotto"); valore: p.d.marg ? p.d.marg[1] : 0; da: 0; onScelto: v => Imp.documento("marg1", v) }
                Mezzo { nome: p.d.fronte ? Ui.t("Interno") : Ui.t("Sinistra"); valore: p.d.marg ? p.d.marg[2] : 0; da: 0; onScelto: v => Imp.documento("marg2", v) }
                Mezzo { nome: p.d.fronte ? Ui.t("Esterno") : Ui.t("Destra"); valore: p.d.marg ? p.d.marg[3] : 0; da: 0; onScelto: v => Imp.documento("marg3", v) }
                Mezzo { nome: Ui.t("N° colonne"); unita: ""; cifre: 0; da: 1; a: 12; valore: p.d.colonne || 1; onScelto: v => Imp.documento("colonne", v) }
                Mezzo { nome: Ui.t("Distanza"); da: 0; a: 30; valore: p.d.gut || 0; onScelto: v => Imp.documento("gut", v) } }
            Sez { visible: p.nulla; titolo: Ui.t("Stampa in tipografia")
                Mezzo { width: p.width - 32; nome: Ui.t("Abbondanza"); da: 0; a: 30; valore: p.d.abb || 0; onScelto: v => Imp.documento("abb", v) }
                Text { width: p.width - 32; wrapMode: Text.Wrap; text: Ui.t("È la striscia rossa attorno alla pagina: foto e fondi che toccano il bordo vanno allungati fin lì, poi si taglia."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: 12 } }
            Sez { visible: p.nulla; titolo: Ui.t("Colori del documento")
                Tinte { width: p.width - 32; senza: false; scelta: p.app.selettore; menu: p.app.menu; onPreso: c => { const v = p.d.colori.find(x => x.id === c); if (v) p.app.selettore.apri(v.c, p.app.width - 290, 300, h => Imp.cambiaColore(c, h)); } } }
            Sez { visible: p.nulla; titolo: Ui.t("Numeri di pagina")
                Bot { icon: "plus"; text: Ui.t("Metti il numero su ogni pagina"); onClicked: Imp.numeri() }
                Mezzo { nome: Ui.t("Parte da"); unita: ""; cifre: 0; da: 0; valore: p.d.pri || 0; onScelto: v => Imp.documento("pri", v) } }

            // ── testo ──
            Sez { visible: p.testo; titolo: p.i.tratto ? Ui.t("Testo scelto") : Ui.t("Testo")
                Scelta { id: st; width: p.width - 32 - 42; nome: Ui.t("Stile"); testo: { const s = (p.d.stili || []).find(x => x.id === p.i.stile); return s ? Ui.t(s.n) + (p.i.ritocchi ? " *" : "") : Ui.t("Stili diversi"); }
                    onClicked: p.elenco(st, p.d.stili.map(s => [s.id, Ui.t(s.n)]), p.i.stile, s => Imp.stile(s)) }
                Att { id: sa; height: 34; width: 34; icon: "gear"; tip: Ui.t("Cambia gli stili"); onClicked: p.menuStile(sa) }
                Scelta { id: ca; width: p.width - 32; nome: Ui.t("Carattere"); testo: p.t.f || ""; onClicked: { const q = p.posto(ca); p.app.caratteri.apri(q.x, q.y, p.t.f, f => Imp.testo("f", f)); } }
                Mezzo { nome: Ui.t("Corpo"); unita: "pt"; passo: 1; da: 2; a: 800; valore: p.t.t || 0; onScelto: v => Imp.testo("t", v) }
                Scelta { id: pe; width: p.meta; nome: Ui.t("Spessore"); testo: (p.pesi.find(x => x[0] >= (p.t.p || 400)) || p.pesi[5])[1]; onClicked: p.elenco(pe, p.pesi, p.t.p, v => Imp.testo("p", v)) }
                Att { height: 34; width: 34; icon: "corsivo"; tip: Ui.t("Corsivo"); on: !!p.t.i; onClicked: Imp.testo("i", !p.t.i); Text { anchors.centerIn: parent; text: "I"; font.family: "Noto Serif"; font.italic: true; font.pixelSize: 16; font.weight: Font.Bold; color: parent.on ? "white" : Ui.ink } }
                Att { height: 34; width: 34; icon: "sotto"; tip: Ui.t("Sottolineato"); on: !!p.t.u; onClicked: Imp.testo("u", !p.t.u); Text { anchors.centerIn: parent; text: "S"; font.family: Ui.font; font.underline: true; font.pixelSize: 15; font.weight: Font.Bold; color: parent.on ? "white" : Ui.ink } }
                Fila { voci: [["s", "ts", Ui.t("A sinistra")], ["c", "tc", Ui.t("Al centro")], ["d", "td", Ui.t("A destra")], ["g", "tg", Ui.t("A filo da tutte e due le parti")]]; ora: p.t.al; onPreso: v => Imp.testo("al", v) }
                Tinte { width: p.width - 32; nome: Ui.t("Colore del testo"); senza: false; ora: p.t.c || ""; scelta: p.app.selettore; menu: p.app.menu; onPreso: c => Imp.testo("c", c) } }
            Sez { visible: p.testo; titolo: Ui.t("Paragrafo")
                Mezzo { nome: Ui.t("Interlinea"); unita: "%"; passo: 5; cifre: 0; da: 50; a: 400; valore: p.t.h || 0; onScelto: v => Imp.testo("h", v) }
                Mezzo { nome: Ui.t("Rientro"); da: -50; a: 100; valore: p.t.ri || 0; onScelto: v => Imp.testo("ri", v) }
                Mezzo { nome: Ui.t("Sopra"); unita: "pt"; da: 0; a: 300; valore: p.t.pr || 0; onScelto: v => Imp.testo("pr", v) }
                Mezzo { nome: Ui.t("Sotto"); unita: "pt"; da: 0; a: 300; valore: p.t.do || 0; onScelto: v => Imp.testo("do", v) }
                Mezzo { nome: Ui.t("Lettere"); unita: "%"; da: -20; a: 100; valore: p.t.sp || 0; onScelto: v => Imp.testo("sp", v) }
                Mezzo { nome: Ui.t("Capolettera"); unita: ""; cifre: 0; da: 0; a: 12; valore: p.t.cap || 0; onScelto: v => Imp.testo("cap", v === 1 ? (p.t.cap > 1 ? 0 : 2) : v) }
                Riga { title: Ui.t("Va a capo con il trattino"); enabled: p.d.sillabe === true; Toggle { nome: Ui.t("Va a capo con il trattino"); enabled: p.d.sillabe === true; on: !!p.t.sil && p.d.sillabe === true; onToggled: v => Imp.testo("sil", v) } }
                Riga { title: Ui.t("Tutto maiuscolo"); Toggle { nome: Ui.t("Tutto maiuscolo"); on: !!p.t.mai; onToggled: v => Imp.testo("mai", v) } }
                Riga { title: Ui.t("Puntini fino al Tab"); Toggle { nome: Ui.t("Puntini fino al Tab"); on: !!p.t.gu; onToggled: v => Imp.testo("gu", v) } } }
            Sez { visible: p.testo; titolo: Ui.t("Riquadro")
                Mezzo { nome: Ui.t("N° colonne"); unita: ""; cifre: 0; da: 1; a: 8; valore: p.i.col || 1; onScelto: v => Imp.imposta("col", v) }
                Mezzo { nome: Ui.t("Distanza"); da: 0; a: 100; valore: p.i.gut || 0; onScelto: v => Imp.imposta("gut", v) }
                Mezzo { width: p.width - 32; nome: Ui.t("Bordo interno"); da: 0; a: 100; valore: p.i.pad || 0; onScelto: v => Imp.imposta("pad", v) }
                Fila { voci: [["a", "va", Ui.t("In alto")], ["c", "vc", Ui.t("A metà")], ["b", "vb", Ui.t("In basso")]]; ora: p.i.va; onPreso: v => Imp.imposta("va", v) } }
            Sez { visible: p.testo && p.uno; titolo: Ui.t("Testo che continua")
                Rectangle { visible: !!p.i.avanza; width: p.width - 32; height: av.implicitHeight + 20; radius: 12; color: Ui.dark ? "#4A2226" : "#FDE7E7"
                    Text { id: av; x: 12; y: 10; width: parent.width - 24; wrapMode: Text.Wrap; text: Ui.t("Il testo non ci sta tutto. Allarga il riquadro o fallo continuare in un altro."); color: Ui.dark ? "#FFD9D9" : "#8E1F1F"; font.family: Ui.font; font.pixelSize: 12; font.weight: Font.DemiBold } }
                Text { visible: p.i.anelli > 1; width: p.width - 32; wrapMode: Text.Wrap; text: Ui.t("Riquadro %1 di %2", p.i.anello, p.i.anelli); color: Ui.muted; font.family: Ui.font; font.pixelSize: 13 }
                Bot { icon: "arrow"; text: Imp.carica ? Ui.t("Ora clicca un riquadro…") : Ui.t("Continua in un altro riquadro"); onClicked: Imp.collega() }
                Bot { visible: !!p.i.avanza && !Imp.suMastro; icon: "plus"; text: Ui.t("Aggiungi le pagine che servono"); onClicked: Imp.riempiPagine() }
                Bot { visible: p.i.anello < p.i.anelli; text: Ui.t("Fermalo qui"); onClicked: Imp.scollega() } }

            // ── foto ──
            Sez { visible: p.foto; titolo: Ui.t("Foto")
                Bot { icon: "img"; main: !p.i.pixel; text: p.i.pixel ? Ui.t("Cambia foto") : Ui.t("Scegli una foto"); onClicked: p.app.scegliFoto() }
                Bot { visible: !!p.i.pixel && p.uno; text: Imp.ritaglia ? Ui.t("Fatto") : Ui.t("Sposta dentro"); main: Imp.ritaglia; icon: "crop"; onClicked: p.app.ritaglia() }
                Rectangle { visible: !!p.i.pixel; width: p.width - 32; height: 34; radius: 12; color: Ui.bg; border.width: 1; border.color: Ui.line
                    Row { anchors.fill: parent; anchors.margins: 3
                        Repeater { model: [["riempi", Ui.t("Riempie")], ["dentro", Ui.t("Tutta dentro")]]
                            Rectangle { id: ad; required property var modelData; width: parent.width / 2; height: 28; radius: 9; color: p.i.ad === modelData[0] ? Ui.accent : "transparent"
                                Text { anchors.centerIn: parent; text: ad.modelData[1]; color: p.i.ad === ad.modelData[0] ? "white" : Ui.ink; font.family: Ui.font; font.pixelSize: 13; font.weight: Font.DemiBold }
                                Tasto { nome: ad.modelData[1]; acceso: p.i.ad === ad.modelData[0]; onPremuto: Imp.imposta("ad", ad.modelData[0]) }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Imp.imposta("ad", ad.modelData[0]) } } } } }
                Row { visible: !!p.i.pixel; spacing: 10; Ic { name: "search"; size: 16; color: Ui.muted; anchors.verticalCenter: parent.verticalCenter } Bar { width: p.width - 32 - 26; from: 1; to: 5; value: Math.min(5, p.i.z || 1); onMoved: v => Imp.imposta("z", Math.round(v * 100) / 100) } }
                Text { visible: !!p.i.pixel && p.uno; width: p.width - 32; wrapMode: Text.Wrap; text: (p.i.pixel || "") + (p.i.dpi ? " · " + Ui.t("%1 punti per pollice", p.i.dpi) : "") + (p.i.dpi && p.i.dpi < 150 ? "\n" + Ui.t("Poco definita: in stampa si vedranno i quadretti.") : ""); color: p.i.dpi && p.i.dpi < 150 ? Ui.danger : Ui.subtle; font.family: Ui.font; font.pixelSize: 12 }
                Fila { voci: [["rett", "rett", Ui.t("Rettangolo")], ["cerchio", "cerchio", Ui.t("Cerchio")]]; ora: p.i.forma; onPreso: v => Imp.imposta("forma", v) }
                Bot { visible: !!p.i.pixel && p.uno; text: Ui.t("Adatta il riquadro"); onClicked: Imp.riquadroSuFoto() } }

            // ── fondo e bordo ──
            Sez { visible: !p.nulla && p.i.k !== "linea" && p.i.k !== "misto"; titolo: Ui.t("Fondo")
                Tinte { width: p.width - 32; nome: Ui.t("Fondo"); ora: p.i.c || ""; scelta: p.app.selettore; menu: p.app.menu; onPreso: c => Imp.imposta("c", c) }
                Mezzo { visible: ["rett", "testo"].includes(p.i.k) || p.foto && p.i.forma === "rett"; nome: Ui.t("Angoli"); da: 0; a: 500; valore: p.i.rag || 0; onScelto: v => Imp.imposta("rag", v) }
                Mezzo { visible: p.i.k === "stella"; nome: Ui.t("Punte"); unita: ""; cifre: 0; da: 3; a: 40; valore: p.i.punte || 5; onScelto: v => Imp.imposta("punte", v) }
                Mezzo { visible: p.i.k === "stella"; nome: Ui.t("Rientranza"); unita: "%"; cifre: 0; passo: 5; da: 5; a: 95; valore: 100 - (p.i.dentro || 45); onScelto: v => Imp.imposta("dentro", 100 - v) } }
            Sez { visible: !p.nulla && p.i.k !== "misto"; titolo: p.i.k === "linea" ? Ui.t("Linea") : Ui.t("Bordo")
                Tinte { width: p.width - 32; nome: Ui.t("Bordo"); senza: p.i.k !== "linea"; ora: p.i.bc || ""; scelta: p.app.selettore; menu: p.app.menu; onPreso: c => Imp.imposta("bc", c) }
                Mezzo { nome: Ui.t("Spessore"); unita: "pt"; passo: 0.5; cifre: 2; da: 0; a: 100; valore: p.i.bs || 0; onScelto: v => Imp.imposta("bs", v) }
                Scelta { id: tr; width: p.meta; nome: Ui.t("Tratto"); testo: ({ "": Ui.t("Continuo"), linee: Ui.t("A trattini"), punti: Ui.t("A puntini") })[p.i.tr || ""]; onClicked: p.elenco(tr, [["", Ui.t("Continuo")], ["linee", Ui.t("A trattini")], ["punti", Ui.t("A puntini")]], p.i.tr, v => Imp.imposta("tr", v)) } }

            // ── posizione ──
            Sez { visible: !p.nulla; titolo: p.uno ? Ui.t("Posizione") : Ui.t("%1 oggetti", p.i.n)
                Mezzo { nome: "X"; valore: p.i.x || 0; cifre: 2; onScelto: v => Imp.imposta("x", v) }
                Mezzo { nome: "Y"; valore: p.i.y || 0; cifre: 2; onScelto: v => Imp.imposta("y", v) }
                Mezzo { visible: p.uno; nome: Ui.t("Largo"); valore: p.i.w || 0; cifre: 2; da: 0.1; onScelto: v => Imp.imposta("w", v) }
                Mezzo { visible: p.uno; nome: Ui.t("Alto"); valore: p.i.h || 0; cifre: 2; da: 0; onScelto: v => Imp.imposta("h", v) }
                Mezzo { visible: p.uno; nome: Ui.t("Gira"); unita: "°"; da: -360; a: 360; valore: p.i.rot || 0; onScelto: v => Imp.imposta("rot", v) }
                Mezzo { nome: Ui.t("Si vede"); unita: "%"; cifre: 0; passo: 5; da: 0; a: 100; valore: p.i.op === undefined ? 100 : p.i.op; onScelto: v => Imp.imposta("op", v) }
                Fila { voci: [["sx", "sx", Ui.t("Allinea a sinistra")], ["cx", "cx", Ui.t("Centra in orizzontale")], ["dx", "dx", Ui.t("Allinea a destra")], ["su", "su", Ui.t("Allinea in alto")], ["cy", "cy", Ui.t("Centra in verticale")], ["giu", "giu", Ui.t("Allinea in basso")]]; onPreso: v => Imp.allinea(v) }
                Fila { visible: p.i.n > 2; voci: [["x", "dox", Ui.t("Stesso spazio in orizzontale")], ["y", "doy", Ui.t("Stesso spazio in verticale")]]; onPreso: v => Imp.distribuisci(v) }
                Fila { voci: [["cima", "cima", Ui.t("Porta davanti a tutto")], ["fondo", "fondo", Ui.t("Porta dietro a tutto")]]; onPreso: v => Imp.ordine(v) }
                Att { height: 34; icon: p.i.bl ? "lock" : "aperto"; on: !!p.i.bl; tip: p.i.bl ? Ui.t("Sblocca") : Ui.t("Blocca"); onClicked: Imp.imposta("bl", !p.i.bl) }
                Att { height: 34; icon: "copy"; tip: Ui.t("Duplica"); onClicked: Imp.duplica() }
                Att { height: 34; icon: "trash"; tip: Ui.t("Elimina"); onClicked: Imp.elimina() } }
            Sez { visible: !p.nulla; titolo: Ui.t("Il testo intorno")
                Riga { title: Ui.t("Il testo gli gira intorno"); Toggle { nome: Ui.t("Il testo gli gira intorno"); on: p.i.gira >= 0; onToggled: v => Imp.imposta("gira", v ? 4 : -1) } }
                Mezzo { visible: p.i.gira >= 0; nome: Ui.t("Distanza"); da: 0; a: 200; valore: Math.max(0, p.i.gira || 0); onScelto: v => Imp.imposta("gira", v) } }
        }
    }
    // cambiando oggetto si riparte da sopra
    property string chi: (i.ids || []).join() + (nulla ? "d" : "")
    onChiChanged: fk.contentY = 0
}
