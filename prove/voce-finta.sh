#!/usr/bin/python3 -I
# al posto di pw-record: manda /tmp/parla.wav alla velocità del parlato, poi un filo di fruscio
import os, random, struct, sys, time, wave
try: w = wave.open("/tmp/parla.wav"); d = w.readframes(w.getnframes())
except OSError: d = None
i = 0; t = time.monotonic()
while True:
    p = b"" if d is None else d[i:i + 3200]; i += 3200
    if d is None: p = bytes(3200)
    elif len(p) < 3200: p += b"".join(struct.pack("<h", random.randint(-25, 25)) for _ in range((3200 - len(p)) // 2))
    sys.stdout.buffer.write(p); sys.stdout.flush(); t += .1; time.sleep(max(0, t - time.monotonic()))
