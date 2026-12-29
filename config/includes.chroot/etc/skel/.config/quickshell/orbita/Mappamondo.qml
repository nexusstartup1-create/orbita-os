import QtQuick
import Quickshell
import Quickshell.Io
import "mappamondo/terra.js" as Terra

// Il mappamondo di «Dove abiti?»: una palla liscia con le terre vere (Natural Earth, vedi strumenti/mappamondo.py).
// Senza un paese si vede per intero e gira piano; scelto un paese ci vola sopra, lo accende e ci mette il segnaposto.
// Proiezione ortografica: si ridisegna solo mentre si muove, da fermo resta un'immagine.
Item {
    id: globo
    property string paese: ""          // codice ISO, "" = nessuno
    property var luogo: null           // [fuso, lat, lon] dove va il segnaposto
    property bool attivo: true         // la schermata si vede
    readonly property bool vola: volo.running
    readonly property real zoom: raggio / base           // 1 = globo intero
    readonly property var segno: [ping.x, ping.y]        // dov'è il segnaposto, dentro questo oggetto
    property real tempo: 0             // millisecondi per disegnare un fotogramma, in media (per le prove)
    property int disegni: 0            // quante volte si è ridisegnato
    property int alSecondo: 0          // fotogrammi al secondo nell'ultimo volo

    readonly property real meta: Math.min(width, height) / 2
    readonly property real base: meta * 0.9
    property real raggio: base         // della Terra, in punti: oltre «meta» la palla riempie il tondo e si ingrandisce solo la mappa
    onBaseChanged: if (paese === "") raggio = base; else arriva()
    property var giro: verso(12, 16)   // com'è girata: quaternione, sempre col nord in alto quando è ferma
    onGiroChanged: tela.requestPaint()
    onRaggioChanged: tela.requestPaint()

    // ── i conti ── x verso destra, y verso l'alto, z verso chi guarda
    function verso(lon, lat) {
        const a = -lon * Math.PI / 360, b = lat * Math.PI / 360, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
        return [cb * ca, sb * ca, cb * sa, sb * sa];      // prima intorno all'asse dei poli, poi verso chi guarda
    }
    function vett(lon, lat) { const a = lon * Math.PI / 180, b = lat * Math.PI / 180; return [Math.cos(b) * Math.sin(a), Math.sin(b), Math.cos(b) * Math.cos(a)]; }
    function ruota(q) {      // le nove caselle della rotazione
        const w = q[0], x = q[1], y = q[2], z = q[3];
        return [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)];
    }
    function fra(a, b, t) {  // da una posizione all'altra per la via più breve
        let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (c < 0) { c = -c; s = -1; }
        const o = Math.acos(Math.min(1, c)), n = Math.sin(o), p = n < 1e-4 ? 1 - t : Math.sin((1 - t) * o) / n, q = (n < 1e-4 ? t : Math.sin(t * o) / n) * s;
        const r = a.map((v, i) => v * p + b[i] * q), l = Math.hypot(r[0], r[1], r[2], r[3]); return r.map(v => v / l);
    }

    // ── dove guardare ──
    function traguardo() {
        const p = Terra.PAESI[paese]; if (!p) return null;
        // il paese prende due terzi del tondo; i più piccoli si fermano dove si riconosce ancora la costa intorno
        const largo = Math.min(1.25, Math.max(p[3], 0.085)), r = Math.max(base * 1.25, Math.min(base * 8.5, meta * 0.7 / Math.sin(largo)));
        let lon = p[1], lat = p[2];
        if (luogo) {         // se la città resta fuori (Pasqua, Honolulu) ci si sposta verso di lei
            const c = vett(lon, lat), d = vett(luogo[2], luogo[1]), ang = Math.acos(Math.max(-1, Math.min(1, c[0] * d[0] + c[1] * d[1] + c[2] * d[2]))), vista = Math.asin(Math.min(1, meta / r));
            if (ang > vista * 0.72) {
                const t = 1 - vista * 0.5 / ang, n = Math.sin(ang), f = Math.sin((1 - t) * ang) / n, g = Math.sin(t * ang) / n, v = [0, 1, 2].map(i => c[i] * f + d[i] * g);
                lon = Math.atan2(v[0], v[2]) * 180 / Math.PI; lat = Math.asin(Math.max(-1, Math.min(1, v[1]))) * 180 / Math.PI;
            }
        }
        return { giro: verso(lon, Math.max(-78, Math.min(78, lat))), raggio: r };
    }
    property bool fermo: false         // Impostazioni → Accessibilità → Meno movimento
    FileView { path: Quickshell.env("HOME") + "/.config/orbita/meno-movimento"; printErrors: false; onLoaded: globo.fermo = true; onLoadFailed: globo.fermo = false }
    property var da: null
    property var a: null
    property real salto: 0             // quanto ci si allontana a metà strada
    property real via: 0
    onViaChanged: if (volo.running) {
        giro = fra(da.giro, a.giro, via);
        raggio = Math.max(Math.min(base, da.raggio), Math.exp(Math.log(da.raggio) * (1 - via) + Math.log(a.raggio) * via - salto * Math.sin(Math.PI * via)));
    }
    NumberAnimation { id: volo; target: globo; property: "via"; from: 0; to: 1; easing.type: Easing.InOutCubic; onFinished: { globo.alSecondo = Math.round((globo.disegni - globo.prima) * 1000 / duration); globo.arriva(); } }
    property int prima: 0
    function arriva() { const t = traguardo(); if (!t) return; volo.stop(); giro = t.giro; raggio = t.raggio; }
    function parti() {
        const t = traguardo(); if (!t) return;
        if (!attivo || fermo) { arriva(); return; }
        volo.stop(); da = { giro: giro, raggio: raggio }; a = t;
        const c = Math.abs(giro[0] * t.giro[0] + giro[1] * t.giro[1] + giro[2] * t.giro[2] + giro[3] * t.giro[3]), ang = 2 * Math.acos(Math.min(1, c));
        if (ang < 0.002 && Math.abs(raggio - t.raggio) < 1) { arriva(); return; }
        const vista = Math.asin(Math.min(1, meta / Math.min(raggio, t.raggio)));
        salto = Math.max(0, Math.log(ang / vista)) * 1.1; volo.duration = 1100 + 900 * Math.min(1, ang / 2); via = 0; prima = disegni; volo.start();
    }
    // paese e città cambiano insieme: si parte una volta sola
    property string meta_: paese + (luogo ? luogo[0] : "")
    onMeta_Changed: Qt.callLater(parti)

    // da soli, senza un paese scelto, si gira piano; dopo due minuti ci si ferma
    property real inizio: 0
    readonly property bool gira: attivo && visible && paese === "" && !fermo
    property bool stanco: false
    onGiraChanged: stanco = false
    Timer { interval: 120000; running: globo.gira; onTriggered: globo.stanco = true }
    property real lon0: 12
    Timer { interval: 40; repeat: true; running: globo.gira && !globo.stanco; onTriggered: { globo.lon0 = (globo.lon0 - 0.2 + 540) % 360 - 180; globo.giro = globo.verso(globo.lon0, 16); } }

    // ── le linee ── si leggono una volta, la prima volta che servono
    property var carte: null
    function leggi() {
        if (carte) return carte;
        const archi = Terra.ARCHI.split("|").map(s => {
            const n = s.split(" "), l = n.length / 2, v = new Float64Array(l * 3); let x = 0, y = 0;
            for (let i = 0; i < l; i++) { x += +n[i * 2]; y += +n[i * 2 + 1]; const p = vett(x / 100, y / 100); v[i * 3] = p[0]; v[i * 3 + 1] = p[1]; v[i * 3 + 2] = p[2]; }
            return v;
        });
        const cerchio = v => {     // centro e larghezza, per saltare quello che non si vede
            let c = [0, 0, 0], m = 1; for (let i = 0; i < v.length; i++) c[i % 3] += v[i];
            const l = Math.hypot(c[0], c[1], c[2]) || 1; c = c.map(q => q / l);
            for (let i = 0; i < v.length; i += 3) m = Math.min(m, c[0] * v[i] + c[1] * v[i + 1] + c[2] * v[i + 2]);
            return [c[0], c[1], c[2], Math.acos(Math.max(-1, m))];
        };
        const anello = giri => {   // unisce le linee; negli incroci l'angolo resta vivo, altrove si arrotonda
            const p = [], vivo = [];
            for (const g of giri) {
                const v = archi[g < 0 ? ~g : g], l = v.length / 3;
                for (let i = 0; i < l - 1; i++) { const k = (g < 0 ? l - 1 - i : i) * 3; p.push(v[k], v[k + 1], v[k + 2]); vivo.push(i === 0 && giri.length > 1); }
            }
            const v = new Float64Array(p); return { v: v, vivo: vivo, c: cerchio(v) };
        };
        carte = { coste: Terra.COSTE.map(anello), confini: Terra.CONFINI.map(i => ({ v: archi[i], c: cerchio(archi[i]) })), anello: anello };
        return carte;
    }
    property string accesoDi: ""
    property var acceso: []
    function accendi() { if (accesoDi !== paese) { const c = leggi(); acceso = paese !== "" && Terra.PAESI[paese] ? Terra.PAESI[paese][0].map(c.anello) : []; accesoDi = paese; } return acceso; }

    Image { anchors.centerIn: parent; width: 2 * Math.min(globo.raggio, globo.meta); height: width; source: "mappamondo/mare.png"; smooth: true; mipmap: true }
    Canvas {
        id: tela
        anchors.centerIn: parent; width: Math.ceil(globo.meta) * 2; height: width
        renderStrategy: Canvas.Immediate      // nello stesso fotogramma della palla: con le altre la mappa resta indietro di uno
        onAvailableChanged: requestPaint()
        onPaint: {
            const t0 = Date.now(), K = globo.leggi(), c = getContext("2d"), S = width / 2, R = globo.raggio, m = globo.ruota(globo.giro);
            const vista = R <= S ? Math.PI / 2 : Math.asin(S / R), tondi = R > globo.base * 1.7;
            const cz0 = m[6], cz1 = m[7], cz2 = m[8];
            const vicino = q => Math.acos(Math.max(-1, Math.min(1, cz0 * q[0] + cz1 * q[1] + cz2 * q[2]))) < vista + q[3] + 0.03;
            const limbo = (da, a) => {     // lungo il bordo della palla, dalla parte giusta
                let d = a - da; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
                if (Math.abs(d) < 0.03) c.lineTo(S + R * Math.cos(a), S + R * Math.sin(a)); else c.arc(S, S, R, da, da + d, d < 0);
            };
            // un anello: la parte dietro si schiaccia sul bordo. Se dentro l'anello c'è il punto opposto a chi guarda, quel bordo
            // racchiude il contrario di quello che deve: con la regola pari-dispari basta aggiungere il cerchio intero
            const disegna = an => {
                const v = an.v, n = v.length / 3, X = new Float64Array(n), Y = new Float64Array(n), Z = new Float64Array(n); let primo = -1, dietro = false;
                for (let i = 0, k = 0; i < n; i++, k += 3) {
                    const x = v[k], y = v[k + 1], z = v[k + 2];
                    X[i] = m[0] * x + m[1] * y + m[2] * z; Y[i] = -(m[3] * x + m[4] * y + m[5] * z); const zz = Z[i] = cz0 * x + cz1 * y + cz2 * z;
                    if (zz > 0) { if (primo < 0) primo = i; } else dietro = true;
                }
                if (primo < 0) return;
                if (!dietro) {
                    if (tondi && n > 3) {
                        c.moveTo(S + R * (X[n - 1] + X[0]) / 2, S + R * (Y[n - 1] + Y[0]) / 2);
                        for (let i = 0; i < n; i++) {
                            const j = i + 1 < n ? i + 1 : 0, mx = S + R * (X[i] + X[j]) / 2, my = S + R * (Y[i] + Y[j]) / 2;
                            if (an.vivo[i]) { c.lineTo(S + R * X[i], S + R * Y[i]); c.lineTo(mx, my); } else c.quadraticCurveTo(S + R * X[i], S + R * Y[i], mx, my);
                        }
                    } else { c.moveTo(S + R * X[0], S + R * Y[0]); for (let i = 1; i < n; i++) c.lineTo(S + R * X[i], S + R * Y[i]); }
                    c.closePath(); return;
                }
                c.moveTo(S + R * X[primo], S + R * Y[primo]);
                let qui = 0, giri = false;
                for (let s = 1; s <= n; s++) {
                    const j = (primo + s - 1) % n, i = (primo + s) % n, zj = Z[j], zi = Z[i];
                    if (zj > 0 && zi > 0) {
                        const l = (i + 1) % n;
                        if (tondi && !an.vivo[i] && Z[l] > 0 && s < n) c.quadraticCurveTo(S + R * X[i], S + R * Y[i], S + R * (X[i] + X[l]) / 2, S + R * (Y[i] + Y[l]) / 2);
                        else c.lineTo(S + R * X[i], S + R * Y[i]);
                    } else if (zj > 0 || zi > 0) {
                        const t = zj / (zj - zi), a = Math.atan2(Y[j] + (Y[i] - Y[j]) * t, X[j] + (X[i] - X[j]) * t);
                        if (zj > 0) { c.lineTo(S + R * Math.cos(a), S + R * Math.sin(a)); qui = Math.atan2(Y[i], X[i]); limbo(a, qui); }
                        else { limbo(qui, a); c.lineTo(S + R * X[i], S + R * Y[i]); }
                    } else { const a = Math.atan2(Y[i], X[i]); limbo(qui, a); qui = a; }
                }
                c.closePath();
                // il punto opposto è dentro? Si contano i lati che incrociano il suo meridiano verso il polo nord
                const ox = -cz0, oy = -cz1, oz = -cz2, l = Math.hypot(ox, oz) || 1, ux = oz / l, uz = -ox / l; let dentro = false;
                let pa = v[n * 3 - 3], pb = v[n * 3 - 2], pc = v[n * 3 - 1], sp = pa * ux + pc * uz;
                for (let k = 0; k < n * 3; k += 3) {
                    const x = v[k], y = v[k + 1], z = v[k + 2], sq = x * ux + z * uz;
                    if ((sp > 0) !== (sq > 0)) { const t = sp / (sp - sq), gx = pa + (x - pa) * t, gy = pb + (y - pb) * t, gz = pc + (z - pc) * t; if (gx * ox + gz * oz > 0 && gy / Math.hypot(gx, gy, gz) > oy) dentro = !dentro; }
                    pa = x; pb = y; pc = z; sp = sq;
                }
                if (dentro) { c.moveTo(S + R, S); c.arc(S, S, R, 0, 2 * Math.PI, false); c.closePath(); }
            };
            c.reset(); c.fillRule = Qt.OddEvenFill; c.lineJoin = "round"; c.lineCap = "round";
            c.beginPath(); for (const an of K.coste) if (vicino(an.c)) disegna(an);
            c.fillStyle = "#CBE6FA"; c.fill();
            c.beginPath();
            for (const b of K.confini) {
                if (!vicino(b.c)) continue;
                const v = b.v, n = v.length / 3; let su = false, px = 0, py = 0;
                for (let k = 0, i = 0; i < n; i++, k += 3) {
                    if (cz0 * v[k] + cz1 * v[k + 1] + cz2 * v[k + 2] <= 0) { su = false; continue; }
                    const x = S + R * (m[0] * v[k] + m[1] * v[k + 1] + m[2] * v[k + 2]), y = S - R * (m[3] * v[k] + m[4] * v[k + 1] + m[5] * v[k + 2]);
                    if (!su) c.moveTo(x, y); else if (tondi && i > 1) c.quadraticCurveTo(px, py, (px + x) / 2, (py + y) / 2); else if (!tondi) c.lineTo(x, y);
                    if (tondi && i === n - 1) c.lineTo(x, y);
                    su = true; px = x; py = y;
                }
            }
            c.strokeStyle = "rgba(58,118,206,0.42)"; c.lineWidth = Math.min(1.6, 0.6 + 0.16 * R / globo.base); c.stroke();
            const mio = globo.accendi();
            if (mio.length) { c.beginPath(); for (const an of mio) if (vicino(an.c)) disegna(an); c.fillStyle = "#F7902D"; c.fill(); }
            // via quello che esce dalla palla
            c.globalCompositeOperation = "destination-out"; c.beginPath(); c.rect(-2, -2, 2 * S + 4, 2 * S + 4); c.moveTo(S + Math.min(R, S) - 0.6, S); c.arc(S, S, Math.min(R, S) - 0.6, 0, 2 * Math.PI, false); c.fillStyle = "#000"; c.fill();
            globo.disegni++; globo.somma += Date.now() - t0; if (globo.disegni % 20 === 0) { globo.tempo = globo.somma / 20; globo.somma = 0; }
        }
    }
    property real somma: 0
    Image { anchors.centerIn: parent; width: 2 * Math.min(globo.raggio, globo.meta); height: width; source: "mappamondo/luce.png"; smooth: true; mipmap: true }

    // ── il segnaposto ── compare quando il volo sta arrivando, batte per una ventina di secondi e poi si quieta
    Item {
        id: ping
        readonly property var p: { const l = globo.luogo; if (!l) return [0, 0, -1]; const m = globo.ruota(globo.giro), v = globo.vett(l[2], l[1]); return [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]]; }
        readonly property bool c_: globo.paese !== "" && globo.luogo !== null && p[2] > 0 && (!volo.running || globo.via > 0.86)
        readonly property color onda: globo.paese !== "" && Terra.PAESI[globo.paese] && Terra.PAESI[globo.paese][0].length ? "white" : "#F7902D"
        x: globo.width / 2 + globo.raggio * p[0]; y: globo.height / 2 - globo.raggio * p[1]
        visible: c_; scale: c_ ? 1 : 0; Behavior on scale { NumberAnimation { duration: 420; easing.type: Easing.OutBack; easing.overshoot: 2 } }
        Repeater {
            model: globo.fermo ? 0 : 2
            Rectangle {
                id: eco
                required property int index
                width: 84; height: 84; x: -42; y: -42; radius: 42; color: Theme.alpha(ping.onda, 0.28); border.width: 3; border.color: ping.onda
                scale: 0.18; opacity: 0
                SequentialAnimation {
                    running: ping.visible && globo.attivo; loops: 10       // poi resta il segnaposto e non si ridisegna più niente
                    PauseAnimation { duration: 60 + eco.index * 420 }
                    ParallelAnimation {
                        NumberAnimation { target: eco; property: "scale"; from: 0.18; to: 1; duration: 1300; easing.type: Easing.OutCubic }
                        NumberAnimation { target: eco; property: "opacity"; from: 0.95; to: 0; duration: 1300; easing.type: Easing.InQuad }
                    }
                    PauseAnimation { duration: 1000 - eco.index * 420 }
                }
            }
        }
        Rectangle { x: -13; y: -12; width: 26; height: 26; radius: 13; color: "#0C1E68"; opacity: 0.25 }
        Rectangle { x: -11; y: -11; width: 22; height: 22; radius: 11; color: "white" }
        Rectangle { x: -6; y: -6; width: 12; height: 12; radius: 6; color: "#E9650C" }
    }
}
