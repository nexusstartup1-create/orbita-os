// Il cervello condiviso di Astro: risponde a chi usa Orbita e non ha una chiave sua.
// Le chiavi NON sono qui: stanno nelle variabili d'ambiente di Vercel, le mette solo chi gestisce il sito.
//   GROQ_API_KEY, OPENROUTER_API_KEY   almeno una; senza, il servizio dice che è spento
//   ORBITA_ASTRO=spento                lo ferma subito
//   UPSTASH_REDIS_REST_URL e _TOKEN    (facoltative) i conti dei limiti valgono per tutti i server; senza, ogni server tiene i suoi
// Si chiamano solo modelli gratuiti: al massimo finiscono le richieste, non arriva un conto.
// Domande e risposte non si scrivono da nessuna parte. Degli indirizzi si tiene solo un'impronta, che cambia ogni giorno.
import { createHmac } from "node:crypto";

export const maxDuration = 60;
const POSTI = [["groq", "openai/gpt-oss-120b"], ["groq", "qwen/qwen3.8-27b"], ["openrouter", "z-ai/glm-5.3:free"], ["groq", "openai/gpt-oss-20b"], ["openrouter", "prime-intellect/intellect-4:free"], ["openrouter", "openrouter/free"]];
const DOVE = { groq: ["https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"], openrouter: ["https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"] };
const AL_GIORNO = { computer: 25, casa: 60, tutti: 2000 }, AL_MINUTO = 10;
const MASSIMO = { sistema: 14000, testo: 24000, schema: 6000, scrive: 2500 };
const CHI = "Sei Astro, l'assistente del sistema operativo Orbita. Non aiutare a fare del male a qualcuno. ";
const fermi = new Map(), conti = new Map();

const chiave = s => process.env[DOVE[s][1]] || "";
const acceso = () => process.env.ORBITA_ASTRO !== "spento" && POSTI.some(p => chiave(p[0]));
const dico = (stato, x, testa = {}) => new Response(JSON.stringify(x), { status: stato, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...testa } });
const male = (stato, message, fra) => dico(stato, { error: { message } }, fra ? { "retry-after": String(Math.ceil(fra)) } : {});

async function conta(nome, secondi) {      // quante volte in questo giorno o in questo minuto
    const u = process.env.UPSTASH_REDIS_REST_URL, t = process.env.UPSTASH_REDIS_REST_TOKEN;
    if (u && t) try {
        const r = await fetch(u + "/pipeline", { method: "POST", headers: { authorization: "Bearer " + t }, body: JSON.stringify([["INCR", nome], ["EXPIRE", nome, secondi]]), signal: AbortSignal.timeout(2000) });
        const n = (await r.json())[0].result; if (typeof n === "number") return n;
    } catch { /* si conta qui */ }
    const ora = Date.now(); if (conti.size > 20000) for (const [k, v] of conti) if (v.fine < ora) conti.delete(k);
    const c = conti.get(nome); if (!c || c.fine < ora) { conti.set(nome, { n: 1, fine: ora + secondi * 1000 }); return 1; }
    return ++c.n;
}

export function GET() { return dico(200, { acceso: acceso(), alGiorno: AL_GIORNO.computer }); }

export async function POST(richiesta) {
    if (!acceso()) return male(503, "spento", 3600);
    const crudo = await richiesta.text(); if (crudo.length > 60000) return male(413, "troppo lungo");
    let x; try { x = JSON.parse(crudo); } catch { return male(400, "non è JSON"); }
    if (!x || typeof x !== "object") return male(400, "non è JSON");
    const { sistema = "", testo, schema = null, computer } = x;
    if (typeof testo !== "string" || !testo.trim() || typeof sistema !== "string" || typeof computer !== "string" || !/^[0-9a-f]{32}$/.test(computer)) return male(400, "manca qualcosa");
    if (sistema.length > MASSIMO.sistema || testo.length > MASSIMO.testo || (schema && (typeof schema !== "object" || JSON.stringify(schema).length > MASSIMO.schema))) return male(413, "troppo lungo");
    const quanto = Math.max(50, Math.min(MASSIMO.scrive, Number(x.quanto) || 1000)), giorno = new Date().toISOString().slice(0, 10), domani = (Date.parse(giorno) + 864e5 - Date.now()) / 1000;
    const impronta = t => createHmac("sha256", (chiave("groq") || chiave("openrouter")) + giorno).update(t).digest("hex").slice(0, 24);
    const ip = (richiesta.headers.get("x-vercel-forwarded-for") || richiesta.headers.get("x-real-ip") || "?").split(",")[0].trim();
    if (await conta("m:" + impronta(ip) + Math.floor(Date.now() / 60000), 90) > AL_MINUTO) return male(429, "troppo in fretta", 60);
    if (await conta("c:" + impronta(computer), 90000) > AL_GIORNO.computer || await conta("i:" + impronta(ip), 90000) > AL_GIORNO.casa) return male(429, "finite per oggi (per day)", domani);
    if (await conta("tutti:" + giorno, 90000) > AL_GIORNO.tutti) return male(429, "finite per tutti (per day)", domani);
    const fine = Date.now() + 52000;
    for (const [s, modello] of POSTI) {
        const k = chiave(s), qui = s + modello; if (!k || (fermi.get(qui) || 0) > Date.now()) continue;
        const resta = fine - Date.now(); if (resta < 4000) break;
        const corpo = { model: modello, messages: [{ role: "system", content: CHI + sistema }, { role: "user", content: testo }], [s === "groq" ? "max_completion_tokens" : "max_tokens"]: quanto };
        if (schema) corpo.response_format = { type: "json_schema", json_schema: { name: "passo", strict: true, schema } };
        if (modello.includes("gpt-oss")) corpo.reasoning_effort = "low";
        try {
            const r = await fetch(DOVE[s][0], { method: "POST", headers: { "content-type": "application/json", authorization: "Bearer " + k }, body: JSON.stringify(corpo), signal: AbortSignal.timeout(Math.min(resta, 30000)) }), y = await r.json().catch(() => ({}));
            const t = r.ok && !y.error ? String(y.choices?.[0]?.message?.content || "").replace(/<think>[\s\S]*?<\/think>/g, "").trim() : "";
            if (t) return dico(200, { testo: t, chi: s });
            fermi.set(qui, Date.now() + (r.status === 429 ? Math.min(3600, Math.max(20, Number(r.headers.get("retry-after")) || 60)) : r.status === 401 || r.status === 402 || r.status === 403 || r.status === 404 ? 3600 : 20) * 1000);
        } catch { fermi.set(qui, Date.now() + 20000); }
    }
    return male(429, "finite per tutti", 900);
}
