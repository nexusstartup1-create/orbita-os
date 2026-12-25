#!/usr/bin/env python3
"""Suoni di sistema di Orbita, calcolati da zero (nessun campione preso altrove). Scrive config/.../sounds/orbita/*.wav"""
import math, os, random, struct, wave
R = 44100
OUT = os.path.join(os.path.dirname(__file__), "../config/includes.chroot/usr/share/sounds/orbita")
random.seed(7)
def new(s): return [0.0] * int(R * s)
def bell(b, t, f, d, a, parts=((1, 1), (2.01, .35), (3.02, .12), (4.9, .05))):
    """nota morbida, tipo vetro: ogni parziale si spegne più in fretta di quello sotto"""
    s = int(t * R)
    for m, g in parts:
        for i in range(min(int(d * R), len(b) - s)):
            x = i / R
            b[s + i] += a * g * math.sin(2 * math.pi * f * m * x) * min(1, x / .006) * math.exp(-x * (3.2 + m * 1.6) / d)
def noise(b, t, d, a, lo, hi, env):
    """fruscio filtrato fra due frequenze"""
    s = int(t * R); l = h = 0.0
    kl, kh = 1 - math.exp(-2 * math.pi * hi / R), 1 - math.exp(-2 * math.pi * lo / R)
    for i in range(min(int(d * R), len(b) - s)):
        n = random.uniform(-1, 1); l += kl * (n - l); h += kh * (l - h)
        b[s + i] += a * (l - h) * env(i / (d * R))
def save(n, b, peak):
    m = max(map(abs, b)) or 1; f = int(.01 * R)
    b = [v / m * peak * min(1, (len(b) - i) / f) for i, v in enumerate(b)]
    with wave.open(f"{OUT}/{n}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in b))
b = new(1.1); [bell(b, t, f, .9, .5) for t, f in ((0, 392.0), (.09, 587.33), (.18, 880.0))]; save("sblocco", b, .42)
b = new(.8); bell(b, 0, 783.99, .6, .5); bell(b, .11, 1174.66, .65, .42); save("notifica", b, .4)
b = new(.09); bell(b, 0, 1046.5, .08, .5, ((1, 1), (2, .2))); save("volume", b, .3)
b = new(.5); bell(b, 0, 440, .4, .5); bell(b, .1, 329.63, .4, .45); save("errore", b, .36)
# file nel cestino: carta che si accartoccia
b = new(.35)
for k in range(9): noise(b, .02 + k * .03 + random.uniform(0, .012), .035, random.uniform(.4, 1), 1500, 6500, lambda x: (1 - x) ** 2)
save("cestino", b, .3)
# camion: rovescia i rifiuti nel cassone (tonfo, lattine, cartacce)
b = new(1.25)
noise(b, 0, .5, 1.2, 60, 260, lambda x: math.exp(-6 * x)); noise(b, .02, 1.0, .55, 700, 4200, lambda x: math.sin(math.pi * x) * (.5 + .5 * abs(math.sin(38 * x))))
for k in range(8): bell(b, .06 + k * .1 + random.uniform(0, .05), random.uniform(900, 2100), .13, .11, ((1, 1), (2.76, .6), (5.4, .3)))
save("camion", b, .4)
# due bip della retromarcia, addolciti
b = new(.75)
for t in (0, .38): bell(b, t, 988, .24, .5, ((1, 1), (3, .06)))
save("retromarcia", b, .16)
# otturatore della macchina fotografica: due scatti secchi
b = new(.22)
for t, a in ((0, 1), (.075, .7)): noise(b, t, .03, a, 1800, 7500, lambda x: math.exp(-9 * x)); bell(b, t, 310, .05, .18 * a, ((1, 1), (2.7, .4)))
save("foto", b, .3)
# chiavetta che entra (due note su) e che esce (due note giù)
b = new(.5); noise(b, 0, .02, .5, 900, 4000, lambda x: math.exp(-6 * x)); bell(b, .03, 659.25, .3, .4); bell(b, .12, 987.77, .36, .45); save("collega", b, .34)
b = new(.5); bell(b, 0, 987.77, .3, .4); bell(b, .1, 659.25, .36, .45); save("scollega", b, .3)
