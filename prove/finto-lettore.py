"""Lettore musicale finto (MPRIS) per le prove: un brano inventato, con copertina. Annota i comandi in /tmp/chiamate."""
import dbus, dbus.service, dbus.mainloop.glib, sys, time
from gi.repository import GLib
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True); bus = dbus.SessionBus(); name = dbus.service.BusName("org.mpris.MediaPlayer2.finto", bus)
PL, PR = "org.mpris.MediaPlayer2.Player", "org.freedesktop.DBus.Properties"
T0 = time.time() - 95
class L(dbus.service.Object):
    st = "Playing"; n = 0
    def meta(self): return dbus.Dictionary({"mpris:trackid": dbus.ObjectPath("/brano/%d" % self.n), "mpris:length": dbus.Int64(228000000), "mpris:artUrl": "file://" + sys.argv[1],
        "xesam:title": ["Onde sul lago", "Un titolo molto lungo che non ci sta tutto"][self.n % 2], "xesam:artist": dbus.Array(["I Satelliti"], signature="s")}, signature="sv")
    def all(self, i):
        if i != PL: return {"Identity": "Finto", "CanQuit": False, "CanRaise": True, "HasTrackList": False, "DesktopEntry": "", "SupportedUriSchemes": dbus.Array([], signature="s"), "SupportedMimeTypes": dbus.Array([], signature="s")}
        return {"PlaybackStatus": self.st, "Metadata": self.meta(), "Position": dbus.Int64((time.time() - T0) * 1e6), "Rate": 1.0, "MinimumRate": 1.0, "MaximumRate": 1.0, "Volume": 1.0,
                "CanGoNext": True, "CanGoPrevious": True, "CanPlay": True, "CanPause": True, "CanSeek": True, "CanControl": True}
    @dbus.service.method(PR, "ss", "v")
    def Get(self, i, p): return self.all(i)[p]
    @dbus.service.method(PR, "s", "a{sv}")
    def GetAll(self, i): return self.all(i)
    @dbus.service.signal(PR, "sa{sv}as")
    def PropertiesChanged(self, i, c, v): pass
    def fa(self, c):
        open("/tmp/chiamate", "a").write("lettore %s\n" % c)
        if c in ("Pause", "Play", "PlayPause"): self.st = {"Pause": "Paused", "Play": "Playing"}.get(c) or ("Paused" if self.st == "Playing" else "Playing")
        else: self.n += 1
        self.PropertiesChanged(PL, {"PlaybackStatus": self.st, "Metadata": self.meta()}, [])
for c in ("Pause", "Play", "PlayPause", "Next", "Previous"):
    f = (lambda c: lambda self: self.fa(c))(c); f.__name__ = c; setattr(L, c, dbus.service.method(PL)(f))
L = type("L2", (L,), {k: v for k, v in vars(L).items() if k in ("Pause", "Play", "PlayPause", "Next", "Previous")})
@dbus.service.method("org.mpris.MediaPlayer2")
def Raise(self): open("/tmp/chiamate", "a").write("lettore Raise\n")
L(bus, "/org/mpris/MediaPlayer2"); GLib.MainLoop().run()
