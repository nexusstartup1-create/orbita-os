import QtQuick
import QtQuick.Shapes
import QtQuick.Controls.Basic as C
import "../ui"

// A destra: gli strumenti per quello che è scelto adesso. Prima scheda il testo o la cella, seconda il documento intero
Scheda {
    id: p
    property var app
    property var tendina
    property int scheda: 0
    readonly property var st: Uff.stato
    readonly property string n: Uff.nome
    readonly property bool ogg: Uff.oggetto.w > 0
    function on(k) { return st[k] === "true"; }
    function s(v) { return ["string", v]; }
    readonly property string carattere: { const v = st.CharFontName || ""; return v.split(";")[0]; }
    readonly property real corpo: parseFloat(String(st.FontHeight || "").replace(",", ".")) || 0
    readonly property string stile: Uff.stileOra
    // i nomi interni degli stili (inglesi) e come li chiamiamo noi
    readonly property var stili: [["Title", Ui.t("Titolo"), 22, 700], ["Subtitle", Ui.t("Sottotitolo"), 15, 500], ["Heading 1", Ui.t("Capitolo"), 19, 700], ["Heading 2", Ui.t("Paragrafo"), 16, 700], ["Heading 3", Ui.t("Sezione"), 14, 700], ["Text body", Ui.t("Testo"), 14, 500], ["Quotations", Ui.t("Citazione"), 14, 500]]
    readonly property var aspetti: [
        ["Orbita", "Space Grotesk", "Manrope", "#1F7CF0", 11, 125], ["Libro", "Noto Serif", "Noto Serif", "#131A26", 11.5, 135], ["Ufficio", "Carlito", "Carlito", "#12348C", 11, 115],
        ["Moderno", "Inter", "Inter", "#FF8A2A", 10.5, 130], ["Bosco", "Noto Serif", "Manrope", "#14995A", 11, 130], ["Macchina", "JetBrains Mono", "JetBrains Mono", "#4B5668", 10, 130]]
    readonly property var temi: [
        ["#FFFFFF", "#FFFFFF", 0, "#12348C", "#131A26"], ["#EDF4FD", "#D3E6FD", 45, "#12348C", "#1C2430"], ["#0B1E4B", "#12348C", 45, "#FFFFFF", "#D7E6FF"],
        ["#0D1322", "#0D1322", 0, "#7AB8FF", "#E6ECF6"], ["#FFF4E8", "#FFE3C4", 45, "#B4500B", "#3A2412"], ["#E9F8F0", "#CDEFDC", 45, "#0C6B3E", "#15302A"], ["#1F7CF0", "#12348C", 90, "#FFFFFF", "#EAF3FF"], ["#F4F5F7", "#F4F5F7", 0, "#131A26", "#4B5668"]]
    onOggChanged: if (ogg) scheda = 0

    Serie {
        id: sch
        x: 16; y: 14; width: parent.width - 32
        voci: [["0", p.ogg ? Ui.t("Oggetto") : p.n === "fogli" ? Ui.t("Cella") : Ui.t("Testo"), "", p.scheda === 0, "t"], ["1", p.n === "fogli" ? Ui.t("Dati") : p.n === "presenta" ? Ui.t("Diapositiva") : Ui.t("Documento"), "", p.scheda === 1, "t"], ["2", p.n === "fogli" ? Ui.t("Evidenzia") : Ui.t("Grafica"), "", p.scheda === 2, "t"]]
        onScelto: v => p.scheda = parseInt(v)
    }

    Flickable {
        id: fl
        x: 16; y: 62; width: parent.width - 20; height: parent.height - y - 10; contentHeight: col.implicitHeight + 28; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Scorri { }
        Column {
            id: col
            width: parent.width - 12; spacing: 22

            // ── stili del testo ──
            Sezione {
                visible: p.scheda === 0 && p.n === "scrivi" && !p.ogg; titolo: Ui.t("Stile")
                Flow {
                    width: parent.width; spacing: 6
                    Repeater {
                        model: p.stili
                        Rectangle {
                            id: sv
                            required property var modelData
                            required property int index
                            readonly property bool on: p.stile === modelData[0] || (modelData[0] === "Text body" && (p.stile === "Standard"))
                            width: index === 0 ? parent.width : (parent.width - 6) / 2; height: index === 0 ? 50 : 42; radius: Ui.rM; color: on ? Ui.accent : sm.containsMouse ? Ui.hover : Ui.side
                            Behavior on color { ColorAnimation { duration: Ui.rapido } }
                            Text { x: 13; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 22; elide: Text.ElideRight; text: sv.modelData[1]; color: sv.on ? (Ui.dark ? "#0B1220" : "white") : Ui.ink; font.family: sv.modelData[2] > 14 ? Ui.display : Ui.font; font.pixelSize: Math.min(sv.index === 0 ? 23 : 17, sv.modelData[2]); font.weight: sv.modelData[3]; font.italic: sv.modelData[0] === "Quotations" }
                            MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.stile(sv.modelData[0]); p.app.torna(); } }
                        }
                    }
                }
            }

            // ── oggetto scelto ──
            Sezione {
                visible: p.scheda === 0 && p.ogg; titolo: Ui.t("Riempimento")
                Tinte { colori: ["#FFFFFF", "#1F7CF0", "#12348C", "#7AB8FF", "#14995A", "#FF8A2A", "#EC4C4C", "#131A26"]; onScelto: c => { Uff.macro("Riempi", [p.app.num(c)]); p.app.torna(); } }
            }
            Sezione {
                visible: p.scheda === 0 && p.ogg; titolo: Ui.t("Posizione")
                Row { spacing: 8; Btn { text: Ui.t("Davanti"); onClicked: p.app.uno("BringToFront") } Btn { text: Ui.t("Dietro"); onClicked: p.app.uno("SendToBack") } }
                Serie { visible: p.n === "presenta"; voci: [["ObjectAlignLeft", "sinistra", Ui.t("A sinistra")], ["AlignCenter", "centro", Ui.t("Al centro")], ["ObjectAlignRight", "destra", Ui.t("A destra")]]; onScelto: v => p.app.uno(v) }
                Serie { visible: p.n === "presenta"; voci: [["AlignUp", Ui.t("In alto"), "", false, "t"], ["AlignMiddle", Ui.t("A metà"), "", false, "t"], ["AlignDown", Ui.t("In basso"), "", false, "t"]]; onScelto: v => p.app.uno(v) }
                Text { text: Ui.t("Inclinazione"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
                Serie { voci: [["-8", "−8°", "", false, "t"], ["0", Ui.t("Dritto"), "", false, "t"], ["8", "8°", "", false, "t"], ["90", "90°", "", false, "t"]]; onScelto: v => p.vesti("Vesti", ["gira", v]) }
                Btn { text: Ui.t("Elimina"); icon: "trash"; onClicked: p.app.uno("Delete") }
            }

            // ── vestire l'oggetto ──
            Sezione {
                visible: p.scheda === 0 && p.ogg; titolo: Ui.t("Sfumatura")
                Row {
                    width: parent.width; spacing: 6
                    Repeater {
                        model: [["#1F7CF0", "#0C1F52"], ["#7AB8FF", "#1F7CF0"], ["#FFB36B", "#EC4C4C"], ["#3FC48A", "#0C6B3E"], ["#F6F1E7", "#D9CDBB"], ["#2A3753", "#050812"]]
                        Rectangle { id: sf; required property var modelData; width: (parent.width - 30) / 6; height: 30; radius: Ui.rS; border.width: fm.containsMouse ? 2 : 1; border.color: fm.containsMouse ? Ui.accent : Ui.line
                            gradient: Gradient { orientation: p.angolo === 90 ? Gradient.Horizontal : Gradient.Vertical; GradientStop { position: 0; color: sf.modelData[0] } GradientStop { position: 1; color: sf.modelData[1] } }
                            MouseArea { id: fm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.vesti("Sfuma", [p.app.num(sf.modelData[0]), p.app.num(sf.modelData[1]), p.angolo]) } }
                    }
                }
                Serie { voci: [["0", Ui.t("Dall'alto"), "", p.angolo === 0, "t"], ["90", Ui.t("Di lato"), "", p.angolo === 90, "t"], ["45", Ui.t("In diagonale"), "", p.angolo === 45, "t"]]; onScelto: v => p.angolo = parseInt(v) }
            }
            Sezione {
                visible: p.scheda === 0 && p.ogg; titolo: Ui.t("Foto dentro una forma")
                Row {
                    width: parent.width; spacing: 6
                    Repeater {
                        model: [["rectangle", 0], ["round-rectangle", 0.24], ["ellipse", 0.5], ["hexagon", -6], ["diamond", -4], ["parallelogram", -5]]
                        Rectangle { id: fo; required property var modelData; width: (parent.width - 30) / 6; height: 40; radius: Ui.rS; color: om.containsMouse ? Ui.hover : Ui.side
                            Shape { anchors.centerIn: parent; width: 24; height: 20; preferredRendererType: Shape.CurveRenderer
                                ShapePath { fillColor: Ui.accent; strokeColor: "transparent"; PathSvg { path: ({ rectangle: "M0 0H24V20H0z", "round-rectangle": "M6 0H18A6 6 0 0 1 24 6V14A6 6 0 0 1 18 20H6A6 6 0 0 1 0 14V6A6 6 0 0 1 6 0z", ellipse: "M12 0A12 10 0 0 1 12 20A12 10 0 0 1 12 0z", hexagon: "M6 0H18L24 10L18 20H6L0 10z", diamond: "M12 0L24 10L12 20L0 10z", parallelogram: "M6 0H24L18 20H0z" })[fo.modelData[0]] } } }
                            MouseArea { id: om; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.ritaglia(fo.modelData[0]); p.app.torna(); } } }
                    }
                }
                Btn { text: Ui.t("Metti una foto qui dentro"); icon: "plus"; onClicked: p.app.fotoDentro() }
            }
            Sezione {
                visible: p.scheda === 0 && p.ogg; titolo: Ui.t("Ombra")
                Serie { voci: [["0", Ui.t("Nessuna"), "", false, "t"], ["1", Ui.t("Leggera"), "", false, "t"], ["3", Ui.t("Profonda"), "", false, "t"]]; onScelto: v => p.vesti("Vesti", ["ombra", v]) }
                Text { text: Ui.t("Trasparenza"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
                Serie { voci: ["0", "25", "50", "75"].map(v => [v, v + "%", "", false, "t"]); onScelto: v => p.vesti("Vesti", ["velo", v]) }
                Text { text: Ui.t("Contorno"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
                Tinte { nessuno: true; colori: ["#FFFFFF", "#1F7CF0", "#12348C", "#FF8A2A", "#131A26"]; onScelto: c => p.vesti("Vesti", ["contorno", c === "" ? "" : p.app.num(c)]) }
                Serie { voci: [["35", Ui.t("Sottile"), "", false, "t"], ["120", Ui.t("Medio"), "", false, "t"], ["280", Ui.t("Spesso"), "", false, "t"]]; onScelto: v => p.vesti("Vesti", ["spessore", v]) }
            }

            // ── carattere ──
            Sezione {
                visible: p.scheda === 0 && (!p.ogg || p.n === "presenta"); titolo: Ui.t("Carattere")
                Scelta { id: sc; width: parent.width; testo: p.carattere || "—"; carattere: p.carattere; onClicked: p.tendina.apri(sc, p.app.scritture, p.carattere, v => p.app.uno("CharFontName", { "CharFontName.FamilyName": p.s(v) }), true) }
                Row {
                    width: parent.width; spacing: 8
                    Rectangle {
                        width: 104; height: 36; radius: Ui.rS; color: Ui.card; border.width: cp.activeFocus ? 2 : 1; border.color: cp.activeFocus ? Ui.accent : Ui.line
                        IconBtn { x: 2; y: 3; width: Ui.hMini; height: Ui.hMini; icon: "minus"; onClicked: p.misura(p.corpo - 1) }
                        TextInput { id: cp; anchors.centerIn: parent; width: 40; horizontalAlignment: Text.AlignHCenter; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold; selectByMouse: true; selectionColor: Ui.accent; validator: RegularExpressionValidator { regularExpression: /\d{1,3}([.,]\d)?/ }
                            text: p.corpo ? String(p.corpo) : ""; onAccepted: { const v = parseFloat(text.replace(",", ".")); text = Qt.binding(() => p.corpo ? String(p.corpo) : ""); p.misura(v); } }
                        IconBtn { x: 72; y: 3; width: Ui.hMini; height: Ui.hMini; icon: "plus"; onClicked: p.misura(p.corpo + 1) }
                    }
                    Serie { width: parent.width - 112; voci: [["Bold", "B", Ui.t("Grassetto"), p.on("Bold"), "b"], ["Italic", "I", Ui.t("Corsivo"), p.on("Italic"), "i"], ["Underline", "U", Ui.t("Sottolineato"), p.on("Underline"), "u"], ["Strikeout", "S", Ui.t("Barrato"), p.on("Strikeout"), "s"]]; onScelto: v => p.app.uno(v) }
                }
                Tinte { ora: { const v = parseInt(p.n === "scrivi" ? p.st.FontColor : p.st.Color); return isNaN(v) ? -2 : v; } onScelto: c => p.app.colore(c) }
            }
            Sezione {
                visible: p.scheda === 0 && p.n === "scrivi" && !p.ogg; titolo: Ui.t("Evidenziatore")
                Tinte { nessuno: true; colori: ["#FFF1A8", "#C9F2D9", "#CFE5FF", "#FFD9BF", "#FFD0D6", "#E2D8FF"]; onScelto: c => p.app.uno("CharBackColor", { "CharBackColor.Color": ["long", c === "" ? -1 : p.app.num(c)] }) }
            }

            // ── paragrafo ──
            Sezione {
                visible: p.scheda === 0 && (!p.ogg || p.n === "presenta"); titolo: p.n === "fogli" ? Ui.t("Allineamento") : Ui.t("Paragrafo")
                Serie { voci: p.n === "fogli" ? [["AlignLeft", "sinistra", Ui.t("A sinistra"), p.on("AlignLeft") || p.on("CommonAlignLeft")], ["AlignHorizontalCenter", "centro", Ui.t("Al centro"), p.on("AlignHorizontalCenter") || p.on("CommonAlignHorizontalCenter")], ["AlignRight", "destra", Ui.t("A destra"), p.on("AlignRight") || p.on("CommonAlignRight")]]
                    : [["LeftPara", "sinistra", Ui.t("A sinistra"), p.on("LeftPara")], ["CenterPara", "centro", Ui.t("Al centro"), p.on("CenterPara")], ["RightPara", "destra", Ui.t("A destra"), p.on("RightPara")], ["JustifyPara", "pari", Ui.t("Da bordo a bordo"), p.on("JustifyPara")]]; onScelto: v => p.app.uno(v) }
                Serie { visible: p.n !== "fogli"; voci: [["DefaultBullet", "puntini", Ui.t("Elenco puntato"), p.on("DefaultBullet")], ["DefaultNumbering", "numeri", Ui.t("Elenco numerato"), p.on("DefaultNumbering")], ["DecrementIndent", "esci", Ui.t("Meno rientro")], ["IncrementIndent", "rientra", Ui.t("Più rientro")]]; onScelto: v => p.app.uno(v) }
                Serie { visible: p.n === "scrivi"; voci: [["SpacePara1", "1", Ui.t("Righe vicine"), p.on("SpacePara1"), "t"], ["SpacePara115", "1,15", Ui.t("Righe normali"), p.on("SpacePara115"), "t"], ["SpacePara15", "1,5", Ui.t("Righe larghe"), p.on("SpacePara15"), "t"], ["SpacePara2", "2", Ui.t("Righe doppie"), p.on("SpacePara2"), "t"]]; onScelto: v => p.app.uno(v) }
                Serie { visible: p.n === "fogli"; voci: [["WrapText", "capo", Ui.t("Testo a capo"), p.on("WrapText")], ["ToggleMergeCells", "unisci", Ui.t("Unisci le celle"), p.on("ToggleMergeCells")]]; onScelto: v => p.app.uno(v) }
            }

            // ── Fogli: numeri e celle ──
            Sezione {
                visible: p.scheda === 0 && p.n === "fogli" && !p.ogg; titolo: Ui.t("Tipo di numero")
                Grid {
                    width: parent.width; columns: 3; spacing: 6
                    Repeater {
                        model: [["123", Ui.t("Normale"), "NumberFormatStandard"], ["1.234,50", Ui.t("Numero"), "NumberFormatDecimal"], ["€ 12", Ui.t("Valuta"), "NumberFormatCurrency"], ["45%", Ui.t("Percento"), "NumberFormatPercent"], ["26/12", Ui.t("Data"), "NumberFormatDate"], ["09:41", Ui.t("Ora"), "NumberFormatTime"]]
                        Rectangle {
                            id: nf
                            required property var modelData
                            readonly property bool on: p.on(modelData[2])
                            width: (parent.width - 12) / 3; height: 52; radius: Ui.rM; color: on ? Ui.alpha(Ui.accent, 0.14) : nm.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: on ? Ui.accent : Ui.line
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 9; text: nf.modelData[0]; color: nf.on ? Ui.accent : Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTesto; font.weight: Font.Bold }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 30; text: nf.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.Medium }
                            MouseArea { id: nm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.app.uno(nf.modelData[2]) }
                        }
                    }
                }
                Serie { voci: [["NumberFormatDecDecimals", ",0", Ui.t("Meno decimali"), false, "t"], ["NumberFormatIncDecimals", ",000", Ui.t("Più decimali"), false, "t"]]; onScelto: v => p.app.uno(v) }
            }
            Sezione {
                visible: p.scheda === 0 && p.n === "fogli" && !p.ogg; titolo: Ui.t("Sfondo della cella")
                Tinte { nessuno: true; ora: { const v = parseInt(p.st.BackgroundColor); return isNaN(v) ? -2 : v; } colori: ["#EDF4FD", "#CFE5FF", "#C9F2D9", "#FFF1A8", "#FFD9BF", "#FFD0D6", "#12348C"]; onScelto: c => p.app.uno("BackgroundColor", { "BackgroundColor.Color": ["long", c === "" ? -1 : p.app.num(c)] }) }
            }

            // ── terza scheda: la grafica ──
            Grafica { id: gra; visible: p.scheda === 2; width: parent.width; app: p.app }

            // ── seconda scheda ──
            Sezione {
                visible: p.scheda === 1 && p.n === "scrivi"; titolo: Ui.t("Aspetto")
                Grid {
                    width: parent.width; columns: 2; spacing: 8
                    Repeater {
                        model: p.aspetti
                        Rectangle {
                            id: ap
                            required property var modelData
                            width: (parent.width - 8) / 2; height: 92; radius: Ui.rM; color: "white"; border.width: am.containsMouse ? 2 : 1; border.color: am.containsMouse ? Ui.accent : Ui.line
                            Text { x: 13; y: 11; text: Ui.t(ap.modelData[0]); color: ap.modelData[3]; font.family: ap.modelData[1]; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                            Text { x: 13; y: 37; width: parent.width - 24; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; text: Ui.t("Così si legge il testo del documento."); color: "#4B5668"; font.family: ap.modelData[2]; font.pixelSize: Ui.tMini; lineHeight: ap.modelData[5] / 118 }
                            MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const a = ap.modelData; Uff.macro("Aspetto", [a[1], a[2], p.app.num(a[3]), a[4], a[5], 26]); p.app.torna(); } }
                        }
                    }
                }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "scrivi"; titolo: Ui.t("Foglio")
                Serie { id: fmt; property string v: "A4"; voci: [["A4", "A4", "", v === "A4", "t"], ["A5", "A5", "", v === "A5", "t"], ["Lettera", Ui.t("Lettera"), "", v === "Lettera", "t"]]; onScelto: x => { v = x; p.foglio(); } }
                Serie { id: ori; property bool largo: false; voci: [["v", Ui.t("In piedi"), "", !largo, "t"], ["o", Ui.t("Sdraiato"), "", largo, "t"]]; onScelto: x => { largo = x === "o"; p.foglio(); } }
                Text { text: Ui.t("Margini"); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.DemiBold }
                Serie { id: mar; property int v: 20; voci: [["12", Ui.t("Stretti"), "", v === 12, "t"], ["20", Ui.t("Normali"), "", v === 20, "t"], ["30", Ui.t("Larghi"), "", v === 30, "t"]]; onScelto: x => { v = parseInt(x); p.foglio(); } }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "scrivi"; titolo: Ui.t("Controlli")
                Repeater {
                    model: [["SpellOnline", Ui.t("Segna gli errori")], ["TrackChanges", Ui.t("Tieni traccia delle modifiche")], ["ControlCodes", Ui.t("Mostra spazi e invii")]]
                    Item { id: cx; required property var modelData; width: parent.width; height: 32
                        Text { anchors.verticalCenter: parent.verticalCenter; width: parent.width - 56; wrapMode: Text.Wrap; text: cx.modelData[1]; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Medium }
                        Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; on: p.on(cx.modelData[0]); onToggled: p.app.uno(cx.modelData[0]) } }
                }
            }

            // ── Fogli: dati ──
            Sezione {
                visible: p.scheda === 1 && p.n === "fogli"; titolo: Ui.t("Grafico dalle celle scelte")
                Grid {
                    width: parent.width; columns: 3; spacing: 6
                    Repeater {
                        model: [["colonne", Ui.t("Colonne")], ["barre", Ui.t("Barre")], ["linee", Ui.t("Linee")], ["area", Ui.t("Area")], ["torta", Ui.t("Torta")], ["anello", Ui.t("Anello")]]
                        Rectangle {
                            id: gr
                            required property var modelData
                            width: (parent.width - 12) / 3; height: 78; radius: Ui.rM; color: gm.containsMouse ? Ui.hover : Ui.card; border.width: 1; border.color: gm.containsMouse ? Ui.accent : Ui.line
                            Disegnino { anchors.horizontalCenter: parent.horizontalCenter; y: 12; width: 42; height: 34; tipo: gr.modelData[0] }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 54; text: gr.modelData[1]; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold }
                            MouseArea { id: gm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.macro("Grafico", [gr.modelData[0], ""]); p.app.torna(); } }
                        }
                    }
                }
                Text { width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Basta stare in una cella della tabella: la prendo tutta."); color: Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "fogli"; titolo: Ui.t("Vesti la tabella")
                Row {
                    width: parent.width; spacing: 8
                    Repeater {
                        model: [["#1F7CF0", "#EDF4FD", "#FFFFFF"], ["#12348C", "#EEF1F8", "#FFFFFF"], ["#14995A", "#EAF7F0", "#FFFFFF"], ["#FFE3C4", "#FFF8F0", "#7A3A08"], ["#E3E8EF", "#F6F8FA", "#131A26"]]
                        Rectangle { id: vt; required property var modelData; width: (parent.width - 32) / 5; height: 44; radius: Ui.rS; color: "white"; border.width: vm.containsMouse ? 2 : 1; border.color: vm.containsMouse ? Ui.accent : Ui.line; clip: true
                            Column { x: 5; y: 6; spacing: 2; Repeater { model: 4; Rectangle { required property int index; width: vt.width - 10; height: 6; radius: 2; color: index === 0 ? vt.modelData[0] : index % 2 ? "#FFFFFF" : vt.modelData[1]; border.width: index % 2 ? 1 : 0; border.color: "#EDF1F6" } } }
                            MouseArea { id: vm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Uff.macro("Tabella", [p.app.num(vt.modelData[0]), p.app.num(vt.modelData[1]), p.app.num(vt.modelData[2])]); p.app.torna(); } } }
                    }
                }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "fogli"; titolo: Ui.t("Ordina e blocca")
                Row { spacing: 8; Btn { text: "A → Z"; onClicked: p.app.uno("SortAscending") } Btn { text: "Z → A"; onClicked: p.app.uno("SortDescending") } }
                Item { width: parent.width; height: 32
                    Text { anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Tieni ferma la prima riga"); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Medium }
                    Toggle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; on: p.on("FreezePanes"); onToggled: p.app.uno(on ? "FreezePanes" : "FreezePanesRow") } }
                Btn { text: Ui.t("Adatta le colonne"); icon: "colonne"; onClicked: { Uff.macro("Adatta", []); p.app.torna(); } }
            }

            // ── Presenta: diapositiva ──
            Sezione {
                visible: p.scheda === 1 && p.n === "presenta"; titolo: Ui.t("Disposizione")
                Grid {
                    width: parent.width; columns: 3; spacing: 8
                    Repeater {
                        // numero della disposizione e riquadri [x, y, larghezza, altezza]
                        model: [[0, [[.18, .3, .64, .2], [.28, .56, .44, .1]]], [1, [[.1, .12, .8, .14], [.1, .34, .8, .52]]], [3, [[.1, .12, .8, .14], [.1, .34, .38, .52], [.52, .34, .38, .52]]], [19, [[.1, .12, .8, .14]]], [32, [[.1, .4, .8, .2]]], [20, []]]
                        Rectangle { id: di; required property var modelData; width: (parent.width - 16) / 3; height: width * 0.6; radius: Ui.rS; color: "white"; border.width: dm.containsMouse ? 2 : 1; border.color: dm.containsMouse ? Ui.accent : Ui.line
                            Repeater { model: di.modelData[1]; Rectangle { required property var modelData; required property int index; x: modelData[0] * di.width; y: modelData[1] * di.height; width: modelData[2] * di.width; height: modelData[3] * di.height; radius: 2.5; color: index === 0 ? "#7AB8FF" : "#DCE9F8" } }
                            MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.app.uno("AssignLayout", { WhatLayout: ["long", di.modelData[0]] }) } }
                    }
                }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "presenta"; titolo: Ui.t("Tema di tutta la presentazione")
                Grid {
                    width: parent.width; columns: 4; spacing: 8
                    Repeater {
                        model: p.temi
                        Rectangle { id: te; required property var modelData; width: (parent.width - 24) / 4; height: 40; radius: Ui.rS; border.width: em.containsMouse ? 2 : 1; border.color: em.containsMouse ? Ui.accent : Ui.line
                            gradient: Gradient { GradientStop { position: 0; color: te.modelData[0] } GradientStop { position: 1; color: te.modelData[1] } }
                            Text { anchors.centerIn: parent; text: "Aa"; color: te.modelData[3]; font.family: Ui.display; font.pixelSize: Ui.tCapo; font.weight: Font.Bold }
                            MouseArea { id: em; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { const t = te.modelData; Uff.macro("Tema", [p.app.num(t[0]), p.app.num(t[1]), t[2], "Space Grotesk", "Manrope", p.app.num(t[3]), p.app.num(t[4])]); p.app.torna(); } } }
                    }
                }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "presenta"; titolo: Ui.t("Sfondo di questa diapositiva")
                Tinte { colori: ["#FFFFFF", "#EDF4FD", "#7AB8FF", "#1F7CF0", "#0B1E4B", "#FFF4E8", "#FF8A2A", "#0D1322"]; onScelto: c => { Uff.macro("Sfondo", [p.app.num(c), p.app.num(c), 0]); p.app.torna(); } }
            }
            Sezione {
                visible: p.scheda === 1 && p.n === "presenta"; titolo: Ui.t("Appunti per te")
                Rectangle {
                    width: parent.width; height: Math.max(110, note.implicitHeight + 26); radius: Ui.rM; color: Ui.card; border.width: note.activeFocus ? 2 : 1; border.color: note.activeFocus ? Ui.accent : Ui.line
                    TextEdit {
                        id: note
                        property int di: -1
                        property bool arrivo: false
                        anchors.fill: parent; anchors.margins: 13; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; color: Ui.ink; selectionColor: Ui.accent; selectByMouse: true; font.family: Ui.font; font.pixelSize: Ui.tVoce
                        function salva() { if (tn.running) { tn.stop(); Uff.macro("Appunti", [di, text.replace(/\n/g, "¶")]); } }
                        onTextChanged: if (!arrivo && di >= 0) tn.restart()
                        onActiveFocusChanged: if (!activeFocus) salva()
                        Timer { id: tn; interval: 700; onTriggered: Uff.macro("Appunti", [note.di, note.text.replace(/\n/g, "¶")]) }
                        Connections { target: Uff; enabled: p.n === "presenta"
                            function onPartiCambiate() { if (Uff.parte !== note.di) { note.salva(); Uff.appunti(Uff.parte); } }
                            function onAperto() { note.di = -1; Uff.appunti(0); }
                            function onAppuntiPronti(n, t) { if (n === Uff.parte && !(note.activeFocus && note.di === n)) { note.arrivo = true; note.di = n; note.text = t; note.arrivo = false; } } }
                        Text { visible: note.text === ""; width: parent.width; wrapMode: Text.Wrap; text: Ui.t("Quello che vuoi ricordarti di dire. In proiezione si vede premendo N."); color: Ui.subtle; font: note.font }
                    }
                }
            }
        }
    }
    property int angolo: 0
    readonly property alias grafica: gra
    function vesti(m, a) { Uff.macro(m, a); app.torna(); }
    onSchedaChanged: fl.contentY = 0
    function misura(v) { if (v >= 2 && v <= 400) app.uno("FontHeight", { "FontHeight.Height": ["float", v] }); }
    function foglio() { let m = { A4: [21000, 29700], A5: [14800, 21000], Lettera: [21590, 27940] }[fmt.v]; if (ori.largo) m = [m[1], m[0]]; Uff.macro("Pagina", [m[0], m[1], mar.v * 100, mar.v * 100]); app.torna(); }
}
