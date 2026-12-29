"""Casse e microfono di Onda.  I blocchi li mescola un filo a parte; chi ha l'orologio della finestra (passo) li consegna.
Senza casse il cursore va lo stesso (Muta); senza microfono c'è un messaggio, mai un'attesa."""
import array, collections, sys, threading, time
HZ = 48000; BL = 2048; SCORTA = 14400                       # campioni per blocco, e quanti ne tengono pronti le casse


class NienteMicrofono(Exception): pass


class Muta:
    """nessuna cassa collegata: il tempo passa come se ci fosse"""
    f = "f"; muta = True
    def __init__(self): self.t0 = time.monotonic(); self.scritti = 0
    def suonati(self): return min(self.scritti, int((time.monotonic() - self.t0) * HZ))
    def posto(self): return SCORTA - (self.scritti - self.suonati())
    def scrivi(self, b, n):
        if self.suonati() >= self.scritti: self.t0 = time.monotonic() - self.scritti / HZ
        self.scritti += n
    def volume(self, v): pass
    def ferma(self): pass


class Casse:
    muta = False
    def __init__(self):
        from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSink, QMediaDevices
        d = QMediaDevices.defaultAudioOutput()
        if d.isNull(): raise OSError("casse")
        fm = QAudioFormat(); fm.setSampleRate(HZ); fm.setChannelCount(2); fm.setSampleFormat(QAudioFormat.SampleFormat.Float); self.f = "f"
        if not d.isFormatSupported(fm): fm.setSampleFormat(QAudioFormat.SampleFormat.Int16); self.f = "h"
        self.q = fm.bytesPerFrame(); self.s = QAudioSink(d, fm); self.s.setBufferSize(SCORTA * self.q); self.io = self.s.start(); self.scritti = 0; self.resto = b""
        if not self.io or self.s.error() not in (QAudio.Error.NoError, QAudio.Error.UnderrunError): raise OSError("casse")
    def _dentro(self): return max(0, self.s.bufferSize() - self.s.bytesFree()) // self.q + len(self.resto) // self.q
    def suonati(self): return max(0, self.scritti - self._dentro())
    def posto(self):
        if self.resto: self._versa()
        return 0 if self.resto else self.s.bytesFree() // self.q
    def _versa(self): n = self.io.write(self.resto); self.resto = self.resto[max(0, n):]
    def scrivi(self, b, n): self.resto += b; self.scritti += n; self._versa()
    def volume(self, v):
        from PySide6.QtMultimedia import QAudio
        self.s.setVolume(QAudio.convertVolume(v, QAudio.VolumeScale.CubicVolumeScale, QAudio.VolumeScale.LinearVolumeScale))
    def ferma(self): self.s.reset()


def casse():
    try: return Casse()
    except (ImportError, OSError): return Muta()


class Giro:
    """un ascolto, da quando parte a quando si ferma"""
    def __init__(self, uscita, me, pos, fine, ripeti=None, intreccia=None):
        self.u, self.me, self.gen, self.fine, self.ripeti, self.intreccia = uscita, me, pos, fine, ripeti, intreccia; self.q = collections.deque(); self.v = threading.Condition(); self.vivo = True; self.ver = 0; self.pos = pos; self.usciti = collections.deque(); self.finito = False
        self.filo = threading.Thread(target=self._prepara, daemon=True); self.filo.start()
    def _prepara(self):
        while True:
            with self.v:
                while self.vivo and (len(self.q) >= 4 or (self.q and self.q[-1] is None)): self.v.wait(.5)
                if not self.vivo: return
                me, pos, ver, rip, fine = self.me, self.gen, self.ver, self.ripeti, self.fine
            if rip and not rip[0] <= pos < rip[1]: pos = rip[0]
            z = rip[1] if rip else fine; x = None
            if z is None or pos < z:
                try: n = BL if z is None else min(BL, z - pos); l, r, forti = me.blocco(pos, n); x = (pos, n, self.intreccia(l, r, self.u.f).tobytes(), max(max(l), -min(l)), max(max(r), -min(r)), forti)
                except Exception as e: print("onda, ascolto:", repr(e), file=sys.stderr)          # noqa: un file sparito ferma l'ascolto, non l'app
            with self.v:
                if self.ver == ver: self.q.append(x); self.gen = pos + (x[1] if x else 0)
    def cambia(self, me, fine, ripeti):
        """è cambiato il montaggio: si rifà solo quello che le casse non hanno ancora preso"""
        with self.v:
            if self.q: self.gen = self.q[0][0] if self.q[0] else self.gen
            self.me, self.fine, self.ripeti = me, fine, ripeti; self.ver += 1; self.q.clear(); self.v.notify()
    def passo(self):
        """→ (punto che si sente adesso, sinistra, destra, forti delle tracce)"""
        while self.q and (x := self.q[0]) and self.u.posto() >= x[1]:
            with self.v:
                if not self.q or self.q[0] is not x: break
                self.q.popleft(); self.v.notify()
            self.usciti.append((self.u.scritti, x)); self.u.scrivi(x[2], x[1])
        p = self.u.suonati()
        while len(self.usciti) > 1 and self.usciti[0][0] + self.usciti[0][1][1] <= p: self.usciti.popleft()
        if self.usciti:
            s, x = self.usciti[0]; self.pos = x[0] + max(0, min(x[1], p - s)); self.finito = bool(self.q and self.q[0] is None and p >= self.u.scritti); return self.pos, x[3], x[4], x[5]
        self.finito = bool(self.q and self.q[0] is None); return self.pos, 0.0, 0.0, []
    def ferma(self):
        with self.v: self.vivo = False; self.v.notify()
        self.u.ferma()


def ingressi():
    """[(chiave, nome)], quello di sistema per primo"""
    try: from PySide6.QtMultimedia import QMediaDevices
    except ImportError: return []
    d = bytes(QMediaDevices.defaultAudioInput().id()).decode(errors="replace"); l = [(bytes(x.id()).decode(errors="replace"), x.description()) for x in QMediaDevices.audioInputs()]; return sorted(l, key=lambda x: x[0] != d)


class Microfono:
    def __init__(self, chiave, can, arriva):
        """arriva(array h, intrecciato se can = 2) a ogni pezzetto che entra"""
        try: from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSource, QMediaDevices
        except ImportError: raise NienteMicrofono("Manca il pezzo di Orbita che ascolta il microfono. Aggiorna Orbita e riprova.") from None
        d = next((x for x in QMediaDevices.audioInputs() if bytes(x.id()).decode(errors="replace") == chiave), None) or QMediaDevices.defaultAudioInput()
        if d.isNull(): raise NienteMicrofono("Non trovo nessun microfono. Collegane uno, o accendilo in Impostazioni › Audio, e riprova.")
        fm = QAudioFormat(); fm.setSampleRate(HZ); fm.setSampleFormat(QAudioFormat.SampleFormat.Int16); self.can, self.arriva, self.resto = can, arriva, b""
        for self.veri in (can, 3 - can):
            fm.setChannelCount(self.veri)
            if d.isFormatSupported(fm): break
        else: raise NienteMicrofono("Questo ingresso non va d'accordo con Onda: scegline un altro.")
        self.s = QAudioSource(d, fm); self.io = self.s.start()
        if not self.io or self.s.error() != QAudio.Error.NoError: raise NienteMicrofono("Il microfono non risponde: forse lo sta usando un altro programma.")
        self.io.readyRead.connect(self._leggi)
    def _leggi(self):
        b = self.resto + bytes(self.io.readAll().data()); z = len(b) // (2 * self.veri) * 2 * self.veri; b, self.resto = b[:z], b[z:]; x = array.array("h"); x.frombytes(b)
        if self.veri == 2 and self.can == 1: x = array.array("h", [(a + c) >> 1 for a, c in zip(x[0::2], x[1::2])])
        elif self.veri == 1 and self.can == 2: y = array.array("h", bytes(4 * len(x))); y[0::2] = y[1::2] = x; x = y
        if x: self.arriva(x)
    def ferma(self):
        self._leggi(); self.s.stop()
