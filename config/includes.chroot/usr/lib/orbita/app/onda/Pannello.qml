import QtQuick
import "../ui"
import "../traccia"
import QtQuick.Controls.Basic as C

// A destra: il pezzo scelto (volume, dissolvenze) e i filtri che lo ripuliscono
Item {
    id: p
    property string lato: "pezzo"
    readonly property var s: Ond.stato
    readonly property var fx: s.fx || ({ fruscio: 0, voce: 0, eq: [0, 0, 0, 0, 0], podcast: false })
    property real minimo: 0.6
    component Capo: Text { width: parent.width; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold; wrapMode: Text.Wrap }
    component Nota: Text { width: parent.width; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; wrapMode: Text.Wrap }
    component Linea: Rectangle { width: parent.width; height: 1; color: Ui.line }
    component Tasti2: Btn { implicitHeight: Ui.hPiccolo }
    // un filtro: si accende con un gesto, poi si decide quanto
    component Filtro: Column {
        id: f
        property string k
        property string titolo
        property string sub
        property bool acceso: false
        property var su: null
        property real quanto: -1
        width: parent.width; spacing: 4
        Item { width: parent.width; height: Math.max(28, ft.implicitHeight + fs.implicitHeight + 2)
            Text { id: ft; width: parent.width - 56; text: f.titolo; color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold; wrapMode: Text.Wrap }
            Text { id: fs; anchors.top: ft.bottom; anchors.topMargin: 2; width: parent.width - 56; text: f.sub; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tNota; wrapMode: Text.Wrap }
            Toggle { anchors.right: parent.right; nome: f.titolo; on: f.acceso; onToggled: v => Ond.filtro(f.k, f.quanto < 0 ? v : v ? 0.6 : 0) } }
        Cursore { visible: f.acceso && f.quanto >= 0; stretto: true; width: parent.width; nome: Ui.t("Quanto") + ", " + f.titolo; scritto: Math.round(f.quanto * 100) + "%"; value: f.quanto; onCambia: v => Ond.filtro(f.k, Math.max(0.05, v)) }
    }
    Spicchi { id: sp; x: 14; y: 12; width: parent.width - 28; height: 36; value: p.lato; onScelto: v => p.lato = v; voci: [["pezzo", Ui.t("Pezzo")], ["pulisci", Ui.t("Pulisci")]] }
    Column { visible: !(p.s.n > 0); x: 20; y: 70; width: parent.width - 40; spacing: 10
        Text { width: parent.width; wrapMode: Text.Wrap; text: p.lato === "pezzo" ? Ui.t("Nessun pezzo scelto") : Ui.t("Che cosa ripulire?"); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
        Nota { text: Ui.t("Tocca un pezzo sul nastro: qui trovi volume, dissolvenze e filtri. Per sceglierne più di uno tieni premuto Maiusc.") }
        Nota { text: Ui.t("Trascinando sul righello scegli un tratto: puoi ascoltarlo in tondo, copiarlo o eliminarlo.") }
    }
    Flickable {
        id: fl
        visible: p.s.n > 0; x: 0; y: 58; width: parent.width; height: parent.height - 58; contentHeight: (p.lato === "pezzo" ? uno : due).implicitHeight + 28; clip: true; boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Scorri {}
        // ── il pezzo ──
        Column {
            id: uno
            visible: p.lato === "pezzo"; x: 20; y: 6; width: parent.width - 40; spacing: 12
            Text { width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText; text: p.s.n === 1 ? p.s.nome : Ui.t("%1 pezzi", p.s.n); color: Ui.ink; font.family: Ui.display; font.pixelSize: Ui.tTitolo; font.weight: Font.Bold }
            Row { spacing: 8; width: parent.width
                Num { width: (parent.width - 8) / 2; label: Ui.t("Da"); nome: Ui.t("Comincia a"); dopo: " s"; cifre: 3; passo: 0.1; da: 0; value: (p.s.a || 0) / 48000; onCambia: v => Ond.metti("a", v * 48000) }
                Num { width: (parent.width - 8) / 2; enabled: p.s.n === 1; label: Ui.t("Dura"); nome: label; dopo: " s"; cifre: 3; passo: 0.1; da: 0.001; value: p.lungo / 48000; onCambia: v => Ond.metti("n", v * 48000) } }
            Cursore { width: parent.width; nome: Ui.t("Volume"); scritto: ((p.s.vol || 0) > 0 ? "+" : "") + (p.s.vol || 0).toFixed(1).replace(".", Ui.loc.decimalPoint) + " dB"; from: -36; to: 24; passo: 1; value: p.s.vol || 0; onCambia: v => Ond.metti("vol", Math.abs(v) < 0.5 ? 0 : v) }
            Tasti2 { width: parent.width; icon: "up"; text: Ui.t("Più forte che si può"); onClicked: Ond.fai("pieno") }
            Linea {}
            Capo { text: Ui.t("Dissolvenze") }
            Row { spacing: 8; width: parent.width
                Num { width: (parent.width - 8) / 2; label: Ui.t("Entra"); nome: Ui.t("Entra in"); dopo: " s"; passo: 0.1; da: 0; value: (p.s.e || 0) / 48000; onCambia: v => Ond.metti("e", v * 48000) }
                Num { width: (parent.width - 8) / 2; label: Ui.t("Esce"); nome: Ui.t("Esce in"); dopo: " s"; passo: 0.1; da: 0; value: (p.s.u || 0) / 48000; onCambia: v => Ond.metti("u", v * 48000) } }
            Spicchi { width: parent.width; value: p.s.ce; onScelto: v => { Ond.metti("ce", v); Ond.metti("cu", v); } voci: [[1, Ui.t("Dolce")], [0, Ui.t("Dritta")], [2, Ui.t("Piena")]] }
            Nota { text: Ui.t("Le puoi trascinare anche sul nastro, dai due pallini in cima al pezzo.") }
            Tasti2 { width: parent.width; enabled: p.s.vicini === true; text: Ui.t("Incrocia con il vicino"); onClicked: Ond.fai("incrocia") }
            Linea {}
            Row { spacing: 8; width: parent.width
                Tasti2 { width: (parent.width - 8) / 2; icon: "copy"; text: Ui.t("Duplica"); onClicked: Ond.fai("duplica") }
                Tasti2 { width: (parent.width - 8) / 2; icon: "trash"; text: Ui.t("Elimina"); onClicked: Ond.fai("elimina") } }
        }
        // ── pulire ──
        Column {
            id: due
            visible: p.lato === "pulisci"; x: 20; y: 6; width: parent.width - 40; spacing: 14
            Column { width: parent.width; spacing: 6
                Spicchi { width: parent.width; height: 36; enabled: p.s.conFx === true; opacity: enabled ? 1 : 0.45; value: Ond.comePrima; onScelto: v => Ond.comePrima = v; voci: [[true, Ui.t("Originale"), "", Ui.t("Ascolta com'era prima")], [false, Ui.t("Ripulito"), "", Ui.t("Ascolta con i filtri")]] }
                Nota { text: !p.s.conFx ? Ui.t("Accendi un filtro, premi Ascolta e passa da Originale a Ripulito per sentire la differenza.") : p.s.pronto ? Ui.t("Pronto. L'originale resta com'è: puoi cambiare idea quando vuoi.") : Ui.t("Lo sto preparando: intanto senti com'era.") } }
            Linea {}
            Filtro { k: "fruscio"; titolo: Ui.t("Togli il fruscio"); sub: Ui.t("Ventole, ronzio di fondo, aria nel microfono"); acceso: p.fx.fruscio > 0; quanto: p.fx.fruscio }
            Filtro { k: "voce"; titolo: Ui.t("Livella la voce"); sub: Ui.t("Alza chi parla piano, abbassa chi parla forte"); acceso: p.fx.voce > 0; quanto: p.fx.voce }
            Filtro { k: "podcast"; titolo: Ui.t("Volume da podcast"); sub: Ui.t("-16 LUFS, come chiedono le app di podcast"); acceso: p.fx.podcast === true }
            Linea {}
            Item { width: parent.width; height: 24; Text { text: Ui.t("Equalizzatore"); color: Ui.ink; font.family: Ui.font; font.pixelSize: Ui.tTesto; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter }
                Text { visible: p.fx.eq.some(v => v !== 0); anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: Ui.t("Azzera"); color: Ui.accent; font.family: Ui.font; font.pixelSize: Ui.tVoce; font.weight: Font.Bold; Tasto { anchors.margins: -5; nome: Ui.t("Azzera l'equalizzatore"); onPremuto: Ond.filtro("eq", [0, 0, 0, 0, 0]) } MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: Ond.filtro("eq", [0, 0, 0, 0, 0]) } } }
            Row { width: parent.width; height: 158
                Repeater { model: [Ui.t("Bassi"), Ui.t("Calore"), Ui.t("Medi"), Ui.t("Presenza"), Ui.t("Acuti")]
                    Item { id: b; required property string modelData; required property int index; width: due.width / 5; height: 158
                        readonly property real v: p.fx.eq[index]
                        function manda(x) { const l = [...p.fx.eq]; l[index] = Math.max(-12, Math.min(12, Math.abs(x) < 0.6 ? 0 : Math.round(x * 2) / 2)); if (l[index] !== v) Ond.filtro("eq", l); }
                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: (b.v > 0 ? "+" : "") + String(b.v).replace(".", Ui.loc.decimalPoint); color: b.v ? Ui.ink : Ui.subtle; font.family: Ui.font; font.pixelSize: Ui.tNota; font.weight: Font.Bold }
                        Item { id: bi; anchors.horizontalCenter: parent.horizontalCenter; y: 20; width: 28; height: 116
                            readonly property real y0: (1 - (b.v + 12) / 24) * (height - 22)
                            Rectangle { x: 11; width: 6; height: parent.height; radius: 3; color: Ui.binario }
                            Rectangle { x: 11; width: 6; radius: 3; color: Ui.accent; y: Math.min(bi.y0 + 11, bi.height / 2); height: Math.abs(bi.y0 + 11 - bi.height / 2) }
                            Rectangle { x: 3; y: bi.y0; width: 22; height: 22; radius: height / 2; color: "white"; border.width: 1; border.color: Qt.rgba(0.07, 0.15, 0.3, 0.18) }
                            Rectangle { anchors.fill: parent; anchors.margins: -2; radius: 14; color: "transparent"; border.width: activeFocus ? 2 : 0; border.color: Ui.fuoco; activeFocusOnTab: true; Accessible.role: Accessible.Slider; Accessible.name: b.modelData + ", " + b.v + " dB"; Accessible.focusable: true; Accessible.focused: activeFocus
                                Accessible.onIncreaseAction: b.manda(b.v + 1); Accessible.onDecreaseAction: b.manda(b.v - 1)
                                Keys.onPressed: e => { const s = e.key === Qt.Key_Up || e.key === Qt.Key_Right ? 1 : e.key === Qt.Key_Down || e.key === Qt.Key_Left ? -1 : 0; if (s) { e.accepted = true; b.manda(b.v + s); } } }
                            MouseArea { anchors.fill: parent; preventStealing: true; cursorShape: Qt.PointingHandCursor; function qui(y) { b.manda(12 - 24 * Math.max(0, Math.min(1, (y - 11) / (height - 22)))); } onPressed: m => qui(m.y); onPositionChanged: m => qui(m.y); onDoubleClicked: b.manda(0) } }
                        Text { anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: b.modelData; color: Ui.muted; font.family: Ui.font; font.pixelSize: Ui.tMini; font.weight: Font.DemiBold } } } }
            Linea {}
            Cursore { width: parent.width; nome: Ui.t("Pause più lunghe di"); scritto: p.minimo.toFixed(1).replace(".", Ui.loc.decimalPoint) + " s"; from: 0.3; to: 3; passo: 0.1; base: 0.6; value: p.minimo; onCambia: v => p.minimo = Math.round(v * 10) / 10 }
            Tasti2 { width: parent.width; text: Ui.t("Taglia i silenzi"); onClicked: Ond.togliSilenzi(p.minimo, Math.min(0.15, p.minimo / 4)) }
            Nota { text: Ui.t("Accosta quello che resta di questi pezzi. Le altre tracce non si muovono.") }
        }
    }
    readonly property real lungo: s.dura || 0
}
