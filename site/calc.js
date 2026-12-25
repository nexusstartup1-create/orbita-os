// La calcolatrice di Orbita, la stessa di usr/lib/orbita/app/Calcolatrice.qml: pixel per pixel, ma su una tela del browser.
function calcolatrice(tela) {
const gw = 144, gh = 248, top = 46, rad = false, width = gw, height = gh, isOp = "+−×÷";
let expr = "", line = "", done = false, bad = false, memory = 0, down = "", over = "", tape = [], roll = 36, back = 0, blink = true, active = false;
const cache = {}, today = new Date(), inglese = () => document.documentElement.lang !== "it";
const font = ({ ".": "00000000000000000000000000110001100",
        "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
        "3": "11111000100010000010000011000101110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
        "6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
        "9": "01110100011000101111000010001001100", "+": "00000001000010011111001000010000000", "−": "00000000000000011111000000000000000",
        "×": "00000100010101000100010101000100000", "÷": "00000001000000011111000000010000000", "=": "00000000001111100000111110000000000",
        ",": "00000000000000000000001100010001000", "%": "11000110010001000100010001001100011", "(": "00010001000100001000010000010000010",
        ")": "01000001000001000010000100010001000", "√": "00111001000010000100101000110000100", "e": "00000000000111010001111111000001110",
        "A": "01110100011000111111100011000110001", "C": "01110100011000010000100001000101110", "M": "10001110111010110101100011000110001",
        "R": "11110100011000111110101001001010001", "E": "11111100001000011110100001000011111", "O": "01110100011000110001100011000101110",
        "B": "11110100011000111110100011000111110", "I": "01110001000010000100001000010001110", "T": "11111001000010000100001000010000100",
        "⌫": "00000001000100011111010000010000000", " ": "00000000000000000000000000000000000",
        "S": "01111100001000001110000010000111110", "N": "10001110011100110101100111001110001", "G": "01110100011000010111100011000101110", "L": "10000100001000010000100001000011111", "D": "11110100011000110001100011000111110", "X": "10001100010101000100010101000110001", "Y": "10001100010101000100001000010000100", "²": "01100100100010001000111100000000000", "π": "00000111110101001010010100101010011", "!": "00100001000010000100001000000000100", "^": "00100010101000100000000000000000000", "ƒ": "00110010010100011100010000100010000", "/": "00001000010001000100010001000010000", "ʸ": "10010100100111000010011000000000000"
    });
const seg = ({ "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "−": "g" });
const keys = [["AC", "()", "%", "÷"], ["7", "8", "9", "×"], ["4", "5", "6", "−"], ["1", "2", "3", "+"], ["0", ",", "√", "="]];
const spots = [];
["π", "MC", "MR", "M+", "⌫"].forEach((k, i) => spots.push({ k, x: 11 + i * 25, y: 111, w: 22, h: 13, t: "piccolo" }));
keys.forEach((r, j) => r.forEach((k, i) => spots.push({ k, x: 11 + i * 31, y: 128 + j * 22, w: 29, h: 20, t: /^[\d,]$/.test(k) ? "numero" : k === "=" ? "uguale" : k === "AC" ? "cancella" : "segno" })));
const preview = () => {
    if (done || bad || !/[\d)%²!π]$/.test(expr) || !/[+−×÷√%(²!π^]/.test(expr.slice(1) + (expr[0] === "√" ? "√" : ""))) return "";
    try { return "=" + fmt(calc(expr)); } catch (e) { return ""; }
};
function fmt(v) {
        if (!isFinite(v)) return "";
        let s = String(Number(v.toPrecision(12)));
        if (s.length > 14) { const p = String(Number(v.toPrecision(Math.abs(v) < 1 ? 10 : 11))); s = p.length <= 14 ? p : v.toExponential(v < 0 && Math.abs(v) < 1 ? 7 : 8); }
        s = s.replace(/\.?0+e/, "e").replace("e+", "e");
        return s.replace(".", ",").replace("-", "−");
    }
function calc(src) {
        const t = src.replace(/,/g, ".").replace(/−/g, "-");
        let i = 0;
        function peek() { return t[i]; }
        function sum() {
            let v = prod();
            for (;;) {
                const c = peek();
                if (c !== "+" && c !== "-") return v;
                i++;
                const from = i, r = prod();
                // 200 + 10% = 220, come sulle calcolatrici vere
                const p = /^\(?-?[\d.]+%$/.test(t.slice(from, i)) ? v * r : r;
                v = c === "+" ? v + p : v - p;
            }
        }
        function prod() {
            let v = unary();
            for (;;) {
                const c = peek();
                if (c === "×") { i++; v *= unary(); }
                else if (c === "÷") { i++; const d = unary(); if (d === 0) throw 0; v /= d; }
                else if (c && /[(√πSCTL]/.test(c)) v *= unary();
                else return v;
            }
        }
        function unary() {
            if (peek() === "-") { i++; return -unary(); }
            if (peek() === "√") { i++; const v = unary(); if (v < 0) throw 0; return Math.sqrt(v); }
            const v = post();
            if (peek() === "^") { i++; return Math.pow(v, unary()); }
            return v;
        }
        function post() {
            let v;
            const fn = /^(SIN|COS|TAN|LN|LOG)/.exec(t.slice(i));
            if (fn) {
                i += fn[0].length; const a = unary(), k = rad ? 1 : Math.PI / 180, clean = q => Math.abs(q) < 1e-14 ? 0 : q;
                if (fn[0] === "SIN") v = clean(Math.sin(a * k)); else if (fn[0] === "COS") v = clean(Math.cos(a * k));
                else if (fn[0] === "TAN") { if (clean(Math.cos(a * k)) === 0) throw 0; v = clean(Math.tan(a * k)); }
                else { if (a <= 0) throw 0; v = fn[0] === "LN" ? Math.log(a) : Math.log10(a); }
            }
            else if (peek() === "π") { i++; v = Math.PI; }
            else if (peek() === "(") { i++; v = sum(); if (peek() === ")") i++; }
            else {
                const m = /^\d*\.?\d*(e[+-]?\d+)?/.exec(t.slice(i))[0];
                if (m === "" || m === ".") throw 0;
                i += m.length; v = Number(m);
            }
            for (;;) {
                if (peek() === "%") v /= 100;
                else if (peek() === "²") v *= v;
                else if (peek() === "!") { if (v < 0 || v > 170 || v !== Math.floor(v)) throw 0; let f = 1; for (let n = 2; n <= v; n++) f *= n; v = f; }
                else break;
                i++;
            }
            return v;
        }
        const v = sum();
        if (i < t.length || !isFinite(v)) throw 0;
        return v;
    }
function press(k) {
        if (bad && k !== "AC") { bad = false; expr = ""; line = ""; }
        const last = expr.slice(-1);
        if (k === "AC") { expr = ""; line = ""; done = false; bad = false; }
        else if (k === "⌫") { if (done) { expr = ""; done = false; } else expr = expr.replace(/((SIN|COS|TAN|LN|LOG)\(|.)$/, ""); }
        else if (k === "=") {
            if (expr === "" || done) return;
            try { const v = calc(expr); line = expr + "="; expr = fmt(v); done = true; printed(line, expr); }
            catch (e) { line = expr; expr = inglese() ? "ERROR" : "ERRORE"; bad = true; }
        }
                        else if (/^(SIN|COS|TAN|LN|LOG)$/.test(k)) { if (done) { expr = k + "(" + expr + ")"; done = false; } else if (expr.length < 36) expr += k + "("; }
        else if (k === "π") { if (done) { expr = ""; done = false; } expr += k; }
        else if (k === "X²" || k === "XY" || k === "N!") { if (/[\d)%²!π]$/.test(expr)) { expr += k === "X²" ? "²" : k === "XY" ? "^" : "!"; done = false; } }
        else if (k === "1/X") { if (expr !== "" && !/[+−×÷(^√]$/.test(expr)) { expr = "1÷(" + expr + ")"; done = false; } }
        else if (k === "MC") memory = 0;
        else if (k === "M+" || k === "MR") {
            if (k === "MR") { if (memory !== 0) { if (done || expr === "") expr = ""; if (!/[\d,%)²!π]$/.test(expr)) expr += fmt(memory); done = false; } }
            else try { memory += calc(expr); } catch (e) {}
        }
        else if (isOp.indexOf(k) >= 0) {
            done = false;
            if (expr === "") { if (k === "−") expr = k; return paint(); }
            if (isOp.indexOf(last) >= 0) expr = (k === "−" && (last === "×" || last === "÷")) ? expr + k : expr.replace(/[+−×÷]+$/, "") + k;
            else if (last !== "(" || k === "−") expr += k;
        }
        else if (k === "()") {
            if (done) { expr = ""; done = false; }
            const open = expr.split("(").length - expr.split(")").length;
            expr += open > 0 && /[\d)%,²!π]$/.test(expr) ? ")" : "(";
        }
        else if (k === "%") { if (/[\d)²!π]$/.test(expr)) { expr += k; done = false; } }
        else if (expr.length < 40) {
            if (done) { expr = ""; line = ""; done = false; }
            if (/[²!π)%]$/.test(expr)) expr += "×";
            if (k === ",") { const n = /[\d,]*$/.exec(expr)[0]; if (n.indexOf(",") >= 0) return; if (n === "") expr += "0"; }
            expr += k;
        }
        paint();
    }
function big(ch) {
        if (cache[ch]) return cache[ch];
        const g = font[ch] || font[" "], at = (x, y) => x >= 0 && x < 5 && y >= 0 && y < 7 && g[y * 5 + x] === "1", o = [];
        for (let y = 0; y < 7; y++) for (let x = 0; x < 5; x++) {
            const e = at(x, y), b = at(x, y - 1), h = at(x, y + 1), d = at(x - 1, y), f = at(x + 1, y), k = b !== h && d !== f;
            if (k && d === b ? d : e) o.push([x * 2, y * 2]);
            if (k && b === f ? f : e) o.push([x * 2 + 1, y * 2]);
            if (k && d === h ? d : e) o.push([x * 2, y * 2 + 1]);
            if (k && h === f ? f : e) o.push([x * 2 + 1, y * 2 + 1]);
        }
        return cache[ch] = o;
    }
let feed = 0;
function printed(e, r) { tape = tape.concat([{ e, r }]).slice(-40); back = 0; roll = Math.min(40, roll + 20); esce(); }
function esce() { clearInterval(feed); feed = setInterval(() => { if (roll > 0) roll--; else clearInterval(feed); paint(); }, 28); }
function reuse(v) {
    if (bad || done || !/[+−×÷(√^]$/.test(expr)) { expr = ""; bad = false; }
    line = ""; done = false; expr += v[0] === "−" && expr !== "" ? "(" + v + ")" : v; paint();
}
// tele: la cassa si disegna una volta, il resto a ogni cambiamento
const c0 = tela.getContext("2d"), cassa = document.createElement("canvas"); cassa.width = gw; cassa.height = gh;
let c = c0;
function f(col, x, y, w, h) { c.fillStyle = col; c.fillRect(x, y, w, h); }
function box(col, x, y, w, h, r) { for (let i = 0; i < r; i++) { const k = r - i - (r > 2 && i > 0 ? 1 : 0); f(col, x + k, y + i, w - 2 * k, 1); f(col, x + k, y + h - 1 - i, w - 2 * k, 1); } f(col, x, y + r, w, h - 2 * r); }
function text(s, x, y, col) { if (inglese()) s = s.replace(/,/g, "."); c.fillStyle = col; for (let n = 0; n < s.length; n++) { const g = font[s[n]] || font[" "]; for (let i = 0; i < 35; i++) if (g[i] === "1") c.fillRect(x + n * 6 + i % 5, y + Math.floor(i / 5), 1, 1); } }
function text2(s, x, y, col) { if (inglese()) s = s.replace(/,/g, "."); c.fillStyle = col; for (let n = 0; n < s.length; n++) for (const p of big(s[n])) c.fillRect(x + n * 12 + p[0], y + p[1], 1, 1); }
function tasto(r) {
            const lab = r.l || r.k;
            // faccia chiara, faccia scura, luce, fianco, fianco in ombra, scritta, ombra della scritta
            const pal = {
                numero: ["#3B342E", "#2A2521", "#6A5F55", "#15110F", "#0A0807", "#FFFFFF", "#0E0B09"], segno: ["#8F5A35", "#754727", "#C08A5C", "#46280F", "#2E1909", "#FFFFFF", "#46280F"],
                uguale: ["#DB8436", "#BF6A24", "#FFBE7A", "#7C3F0E", "#552906", "#FFFFFF", "#7C3F0E"], cancella: ["#B8442F", "#983220", "#EA8369", "#5E170C", "#3E0D06", "#FFFFFF", "#5E170C"],
                piccolo: ["#5B3A24", "#49301F", "#8C5F3F", "#2A180D", "#190D06", "#F6E6D2", "#2A180D"]
            };

                const p = pal[r.t], S = r.t === "piccolo" ? 2 : 3, on = down === r.k, d = on ? S - 1 : 0, fh = r.h - S - 1;
                box("#000000", r.x - 1, r.y - 1, r.w + 2, r.h + 2, 3);
                box(p[4], r.x, r.y + d + 1, r.w, r.h - d - 1, 2); box(p[3], r.x, r.y + d + 1, r.w, r.h - d - 2, 2);        // fianco
                box(p[0], r.x, r.y + d, r.w, fh, 2); dither(p[0], p[1], r.x + 1, r.y + d + 2, r.w - 2, fh - 3);
                f(on ? p[0] : p[2], r.x + 2, r.y + d, r.w - 4, 1); f(on ? p[1] : p[2], r.x, r.y + d + 2, 1, fh - 5); f(p[3], r.x + 2, r.y + d + fh - 1, r.w - 4, 1);
                if (!on) { f(p[2], r.x + 3, r.y + d + 2, 3, 1); f(p[2], r.x + 2, r.y + d + 3, 1, 1); }                       // puntino di luce
                if (over === r.k && !on) { c.fillStyle = "rgba(255,235,205,0.10)"; c.fillRect(r.x + 1, r.y + d + 1, r.w - 2, fh - 2); }
                if (r.t === "piccolo" || r.small) { const x = r.x + Math.floor((r.w - lab.length * 6 + 1) / 2), y = r.y + d + (r.small ? 4 : 1); text(lab, x, y + 1, p[6]); text(lab, x, y, p[5]); }
                else { const x = r.x + Math.floor((r.w - r.k.length * 12 + 2) / 2), y = r.y + d + 1; text2(r.k, x, y + 1, p[6]); text2(r.k, x, y, p[5]); }
        }
function dither(a, b, x, y, w, h) {
            const B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
            f(a, x, y, w, h); c.fillStyle = b;
            for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if ((j + 0.5) / h * 16 > B[(j % 4) * 4 + i % 4]) c.fillRect(x + i, y + j, 1, 1);
        }
function carta() {
            
            const X = 24, L = 96, T = top, n = tape.length, shown = Math.max(0, n - back);
            const full = shown * 20 + 36, h = Math.min(T, full - roll), y0 = T - h;      // 36: intestazione con nome e data
            f("#0A0806", X + 2, y0 + 3, L, h);                                   // ombra
            dither("#F6F1E3", "#DDD5C0", X, y0, L, h); f("#FFFDF5", X, y0, 1, h); f("#C9BFA6", X + L - 1, y0, 1, h);
            if (h < T) for (let i = 0; i < L; i += 4) { c.clearRect(X + i, y0, 1, 2); c.clearRect(X + i + 1, y0, 1, 1); c.clearRect(X + i + 3, y0, 1, 1); }   // bordo strappato
            const yh = T - full + roll + 6;
            if (yh > -30) {
                text("ORBITA", X + 30, yh, "#2A231A"); f("#B4552A", X + 14, yh + 3, 10, 1); f("#B4552A", X + L - 24, yh + 3, 10, 1);
                const d = [today.getDate(), today.getMonth() + 1, today.getFullYear()].map(n => String(n).padStart(2, "0")).join("−"); text(d, X + Math.floor((L - d.length * 6 + 1) / 2), yh + 12, "#8A7F6A");
            }
            for (let i = 0; i < 3; i++) {
                const t = tape[shown - 1 - i]; if (!t) break;
                const y = T - 20 - i * 20 + roll + 1;
                let e = t.e; if (e.length > 15) e = "…" + e.slice(-14);
                text(e.replace("…", " "), X + 4, y, "#8A7F6A"); text(t.r, X + L - 4 - t.r.length * 6, y + 9, "#2A231A");
                for (let k = 4; k < L - 4; k += 3) f("#C2B89E", X + k, y - 3, 1, 1);
            }
        }
function disegnaCassa() {
            
            const T = top, BH = gh - T - 1;
            box("#000000", 3, T + 1, 138, BH, 5);                                // contorno
            box("#5B3821", 4, T + 2, 136, BH - 2, 4);
            // legno: venature ondulate in cinque marroni
            const wood = ["#4A2C19", "#53321D", "#5B3821", "#653F26", "#70482C"];
            for (let y = T + 4; y < T + BH - 3; y++) for (let x = 5; x < 139; x++) {
                if (x > 11 && x < 132 && y > T + 9 && y < T + BH - 9) continue;
                const v = Math.sin(y * 0.55 + 2.2 * Math.sin(x * 0.045) + Math.sin(x * 0.21 + y * 0.08)) + 0.55 * Math.sin(y * 1.9 + x * 0.06);
                f(wood[Math.max(0, Math.min(4, Math.round(v * 1.25 + 2)))], x, y, 1, 1);
            }
            // spigoli: luce in alto a sinistra, ombra in basso a destra
            f("#A9764A", 8, T + 2, 128, 1); f("#8C5D38", 6, T + 3, 132, 1); f("#8C5D38", 4, T + 6, 1, BH - 12); f("#754B2C", 5, T + 5, 1, BH - 9);
            f("#24130A", 8, T + BH - 2, 128, 1); f("#2F1A0E", 6, T + BH - 3, 132, 1); f("#24130A", 139, T + 6, 1, BH - 12); f("#2F1A0E", 138, T + 5, 1, BH - 9);
            // fessura da cui esce la carta
            box("#000000", 19, T, 106, 5, 1); f("#6F655B", 20, T + 4, 104, 1); f("#2B2622", 20, T + 3, 104, 1);
            // pannello nero incassato nel legno
            box("#000000", 8, T + 7, 128, BH - 14, 3); box("#1B1714", 9, T + 8, 126, BH - 16, 2);
            f("#332C26", 11, T + 8, 122, 1); f("#0E0B09", 11, T + BH - 9, 122, 1);
            c.fillStyle = "#211C18"; for (let y = T + 10; y < T + BH - 10; y += 2) for (let x = 10 + y % 4; x < 134; x += 4) c.fillRect(x, y, 1, 1);
            for (const q of [[5, T + 14], [137, T + 14], [5, T + BH - 18], [137, T + BH - 18]]) { f("#D2A15E", q[0], q[1], 2, 2); f("#6E4A22", q[0] + 1, q[1] + 1, 1, 1); }
            // marchio, spia e cella solare
            text("ORBITA", 12, T + 11, "#0A0806"); text("ORBITA", 12, T + 10, "#D9A066");
            box("#000000", 86, T + 9, 46, 10, 1);
            for (let i = 0; i < 4; i++) {
                const x = 88 + i * 11; dither("#5A3522", "#2A160C", x, T + 10, 10, 8);
                f("#8A5A3C", x, T + 10, 10, 1); f("#8A5A3C", x, T + 10, 1, 8); for (let k = 0; k < 4; k++) f("#A87450", x + 7 - k, T + 11 + k, 1, 1);
            }
            // cornice dello schermo
            box("#000000", 10, 67, 124, 40, 3); box("#2A2520", 11, 68, 122, 38, 2); f("#4A423A", 13, 105, 118, 1); box("#000000", 12, 69, 120, 36, 2);
        }
function schermo() {
            
            const ink = "#1B2710", mid = "#50622F", sh = "#8FA55F", ghost = "#A0B46D", R = 129;
            dither("#A3B870", "#B4C881", 13, 70, 118, 34);
            f("#6E8447", 13, 70, 118, 1); f("#879C58", 13, 71, 118, 1); f("#6E8447", 13, 70, 1, 34); f("#879C58", 14, 72, 1, 32); f("#C6D896", 15, 103, 116, 1);
            // riga piccola: a sinistra memoria, a destra il conto appena fatto o l'anteprima
            let small = line !== "" && (done || bad) ? line : preview();
            const room = 16; if (small.length > room) small = small.slice(-room);
            if (memory !== 0) text("M", 16, 74, ink);
            text(small, R - small.length * 6, 74, mid);
            // riga grande
            const s = expr === "" ? "0" : expr;
            // misura: segmenti grandi se ci sta tutto, se no piccoli
            const wide = (S, ch) => ch === "," ? S.d : seg[ch] || S.big ? S.p : 7;
            const len = (S, q) => { let n = 0; for (const ch of q) n += wide(S, ch); return n; };
            const G = { big: true, w: 10, h: 19, t: 2, p: 12, d: 4 }, P = { big: false, w: 6, h: 15, t: 1, p: 8, d: 3 };
            const S = len(G, s) <= 112 ? G : P;
            let q = s, cut = false; while (len(S, q) > 112) { q = q.slice(1); cut = true; }
            const digit = (on, x, y, col) => {
                const w = S.w, h = S.h, t = S.t, m = Math.floor((h - t) / 2);
                c.fillStyle = col;
                const hz = yy => { for (let i = 0; i < t; i++) c.fillRect(x + 1 + (t > 1 ? 1 : 0), yy + i, w - 2 - (t > 1 ? 2 : 0), 1); };
                const vt = (xx, a, b) => c.fillRect(xx, y + a, t, b - a);
                if (on.indexOf("a") >= 0) hz(y);
                if (on.indexOf("g") >= 0) hz(y + m);
                if (on.indexOf("d") >= 0) hz(y + h - t);
                if (on.indexOf("f") >= 0) vt(x, 1, m); if (on.indexOf("b") >= 0) vt(x + w - t, 1, m);
                if (on.indexOf("e") >= 0) vt(x, m + t, h - 1); if (on.indexOf("c") >= 0) vt(x + w - t, m + t, h - 1);
            };
            const y = S.big ? 83 : 86;
            for (let x = R - S.p; x >= 15; x -= S.p) digit("abcdefg", x, y, ghost);                     // segmenti spenti
            for (const pass of [[1, sh], [0, ink]]) {                                                     // prima l'ombra, poi l'inchiostro
                let x = R - len(S, q), d = pass[0];
                for (const ch of q) {
                    const k = wide(S, ch);
                    if (seg[ch]) digit(seg[ch], x + d, y + d, pass[1]);
                    else {
                        if (!d) dither("#A9BE76", "#B2C67F", x - 1, y, k, S.h + 1);                       // sotto un segno niente segmenti spenti
                        if (ch === ",") { f(pass[1], x + d, y + S.h - 2 + d, S.t, S.t); if (!inglese()) f(pass[1], x + d, y + S.h + d - 2 + S.t, 1, 2); }
                        else if (S.big) text2(ch, x + d, y + 3 + d, pass[1]); else text(ch, x + d, y + 4 + d, pass[1]);
                    }
                    x += k;
                }
            }
            if (cut) text("(", 14, 90, mid);
            if (blink && !done && !bad && active) f(ink, R, y + S.h - 1, 1, 2);
            // vetro: riflesso in diagonale
            c.fillStyle = "rgba(255,255,255,0.13)";
            for (let j = 0; j < 34; j++) { c.fillRect(13 + Math.max(0, 40 - j), 70 + j, Math.min(16, 56 - j), 1); c.fillRect(13 + Math.max(0, 62 - j), 70 + j, 4, 1); }
        }

function paint() {
    c = c0; c.clearRect(0, 0, gw, gh); carta(); c.drawImage(cassa, 0, 0); schermo(); for (const r of spots) tasto(r);
}
function punto(e) { const b = tela.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * gw, (e.clientY - b.top) / b.height * gh]; }
function hit([x, y]) { const r = spots.find(r => x >= r.x - 1 && x < r.x + r.w + 1 && y >= r.y - 1 && y < r.y + r.h + 1); return r ? r.k : ""; }
function onTape([x, y]) { return x < 24 || x >= 120 || y < 0 || y >= top ? null : tape[tape.length - 1 - Math.floor((top - 1 - y) / 20)] || null; }
tela.addEventListener("pointermove", e => { const p = punto(e), k = hit(p); tela.style.cursor = k || onTape(p) ? "pointer" : ""; if (k !== over) { over = k; paint(); } });
tela.addEventListener("pointerleave", () => { over = ""; paint(); });
tela.addEventListener("pointerdown", e => { down = hit(punto(e)); paint(); });
tela.addEventListener("pointerup", e => { const p = punto(e), k = down, t = onTape(p); down = ""; if (k && hit(p) === k) press(k); else if (!k && t) reuse(t.r); paint(); });
tela.addEventListener("pointercancel", () => { down = ""; paint(); });
let su = 0;
function type(k) { down = k; press(k); clearTimeout(su); su = setTimeout(() => { down = ""; paint(); }, 110); paint(); }
tela.addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const m = { "*": "×", x: "×", "/": "÷", "-": "−", ".": ",", "(": "()", ")": "()", r: "√", p: "π", Enter: "=", "=": "=", Backspace: "⌫", Escape: "AC", Delete: "AC" }[e.key] || (/^[\d,+%]$/.test(e.key) ? e.key : "");
    if (m) { e.preventDefault(); type(m); }
});
tela.addEventListener("focus", () => { active = true; paint(); });
tela.addEventListener("blur", () => { active = false; paint(); });
setInterval(() => { if (active) { blink = !blink; paint(); } }, 530);
c = cassa.getContext("2d"); disegnaCassa(); paint();
return { type, paint, esce };
}
