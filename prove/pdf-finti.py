"""Fa i PDF per provare Leggio:  python3 -B prove/pdf-finti.py CARTELLA   (serve PySide6 e pikepdf)"""
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import pikepdf
from pikepdf import Array, Dictionary, Name, Pdf, Stream, String
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPageSize, QPdfWriter
D = sys.argv[1]; os.makedirs(D, exist_ok=True); J = lambda n: os.path.join(D, n); app = QGuiApplication([])
PAROLE = "La stampante del secondo piano resta accesa anche di notte perché qualcuno lavora sempre fino a tardi e nessuno vuole aspettare la mattina dopo".split()


def scrivi(f, n, segreto=None, foto=None):
    w = QPdfWriter(f); w.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); w.setResolution(720); w.setTitle("Relazione di Mario Rossi"); p = QPainter(w); a = w.pageLayout().paintRectPixels(720).width()
    for i in range(n):          # senza legature: Manrope ne ha di sue, che nel PDF non si rileggono
        if i: w.newPage()
        q = QFont("Space Grotesk"); q.setPixelSize(240); q.setBold(True); p.setFont(q); p.setPen(QColor("#14286A")); p.drawText(QPointF(0, 300), f"Capitolo {i + 1}")
        q = QFont("Manrope"); q.setPixelSize(115); q.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, .05); p.setFont(q); p.setPen(QColor("#1C2430"))
        for r in range(34):
            t = " ".join(PAROLE[(r * 5 + i + k) % len(PAROLE)] for k in range(11))
            if r == 6: t = f"Segnalibro numero {i + 1} della relazione"
            if segreto and r == 9 and i == 0: t = segreto
            p.drawText(QPointF(0, 700 + r * 185), t)
        if foto and i < 3: p.drawImage(QRectF(0, 7100 - 700, 1600, 900), foto)
    p.end()


scrivi(J("lungo.pdf"), 500); scrivi(J("breve.pdf"), 4, "Codice fiscale RSSMRA80A01H501U di Mario Rossi, telefono 0461 555123")
with Pdf.open(J("lungo.pdf"), allow_overwriting_input=True) as z:          # indice e collegamenti
    with z.open_outline() as o:
        for i in range(0, 500, 25):
            v = pikepdf.OutlineItem(f"Parte {i // 25 + 1}", i)
            if i < 50: v.children.append(pikepdf.OutlineItem("Un dettaglio", i + 3))
            o.root.append(v)
    p = z.pages[0].obj; L = lambda r, **k: z.make_indirect(Dictionary(Type=Name.Annot, Subtype=Name.Link, Rect=Array(r), Border=Array([0, 0, 0]), **k))
    p.Annots = Array([L([28, 780, 260, 815], Dest=Array([z.pages[9].obj, Name.XYZ, 0, 842, 0])), L([28, 720, 400, 750], A=Dictionary(S=Name.URI, URI=String("https://example.org/regolamento"))), L([28, 690, 400, 712], A=Dictionary(S=Name.Launch, F=String("/bin/sh")))])
    z.Root.OpenAction = Dictionary(S=Name.JavaScript, JS=String("app.alert('ciao')")); z.save(J("lungo.pdf"))
with Pdf.open(J("breve.pdf")) as z:
    for i, r in enumerate((0, 90, 180, 270)): z.pages[i].obj.Rotate = r
    z.pages[1].obj.CropBox = Array([12, 60, 560, 800]); z.save(J("girato.pdf"))
with Pdf.open(J("breve.pdf")) as z: z.save(J("protetto.pdf"), encryption=pikepdf.Encryption(owner="padrone-1", user="aprimi-1", R=6, allow=pikepdf.Permissions(extract=False, modify_other=False)))
with Pdf.open(J("breve.pdf")) as z: z.save(J("bloccato.pdf"), encryption=pikepdf.Encryption(owner="padrone-1", user="", R=6, allow=pikepdf.Permissions(extract=False, modify_other=False, modify_annotation=False, modify_form=False, modify_assembly=False)))
b = open(J("breve.pdf"), "rb").read(); open(J("tagliato.pdf"), "wb").write(b[:len(b) // 2]); open(J("rumore.pdf"), "wb").write(b"%PDF-1.7\n" + os.urandom(30000)); open(J("vuoto.pdf"), "wb").close(); open(J("finto.pdf"), "w").write("ciao, sono un testo")
# modulo
z = Pdf.new(); z.add_blank_page(page_size=(595, 842)); z.add_blank_page(page_size=(595, 842)); p = z.pages[0].obj; f = z.make_indirect(Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica, Encoding=Name.WinAnsiEncoding))
def riga(y, t): return f"BT /F 11 Tf 60 {y} Td ({t}) Tj ET "
p.Resources = Dictionary(Font=Dictionary(F=f)); p.Contents = Stream(z, ("BT /F 22 Tf 60 770 Td (Domanda di iscrizione) Tj ET " + riga(716, "Nome e cognome") + riga(676, "Note") + riga(586, "Accetto il regolamento") + riga(556, "Corso") + riga(526, "Turno: mattina        pomeriggio") + riga(486, "Codice") + riga(436, "Firma")).encode())
def W(pg, r, **k): a = z.make_indirect(Dictionary(Type=Name.Annot, Subtype=Name.Widget, Rect=Array(r), F=4, DA=String("0 0 0.4 rg /Helv 0 Tf"), MK=Dictionary(BC=Array([.6, .7, .9])), **k)); a.P = pg; return a
def st(): return z.make_indirect(Stream(z, b"0 0 0.6 rg 3 3 8 8 re f", Type=Name.XObject, Subtype=Name.Form, BBox=Array([0, 0, 14, 14])))
vuoto = z.make_indirect(Stream(z, b"", Type=Name.XObject, Subtype=Name.Form, BBox=Array([0, 0, 14, 14])))
c = [W(p, [200, 708, 500, 730], FT=Name.Tx, T=String("nome"), V=String("")), W(p, [200, 610, 500, 690], FT=Name.Tx, T=String("note"), Ff=4096), W(p, [200, 582, 214, 596], FT=Name.Btn, T=String("accetto"), AS=Name.Off, AP=Dictionary(N=Dictionary(Si=st(), Off=vuoto))),
     W(p, [200, 548, 360, 568], FT=Name.Ch, Ff=131072, T=String("corso"), Opt=Array([Array([String("n"), String("Nuoto")]), Array([String("s"), String("Scherma")])])), W(p, [200, 478, 380, 500], FT=Name.Tx, Ff=1 << 24, MaxLen=8, T=String("codice")), W(p, [200, 420, 400, 462], FT=Name.Sig, T=String("firma"))]
r = z.make_indirect(Dictionary(FT=Name.Btn, Ff=32768, T=String("turno"), V=Name.Off)); k = [W(p, [148, 522, 162, 536], Parent=r, AS=Name.Off, AP=Dictionary(N=Dictionary(M=st(), Off=vuoto))), W(p, [238, 522, 252, 536], Parent=r, AS=Name.Off, AP=Dictionary(N=Dictionary(P=st(), Off=vuoto)))]; r.Kids = Array(k)
q = z.pages[1].obj; c2 = W(q, [60, 700, 300, 722], FT=Name.Tx, T=String("riservato"), V=String("STIPENDIO 4321")); p.Annots = Array(c + k); q.Annots = Array([c2]); z.Root.AcroForm = z.make_indirect(Dictionary(Fields=Array(c + [r, c2]), DR=Dictionary(Font=Dictionary(Helv=f)))); z.save(J("modulo.pdf"))
# foto pesanti e risorse in comune fra le pagine: chi nasconde una pagina non deve lasciarne la foto nell'altra
im = QImage(3000, 2000, QImage.Format.Format_RGB888); g = QPainter(im); s = QLinearGradient(0, 0, 3000, 2000); s.setColorAt(0, QColor("#FFB25A")); s.setColorAt(1, QColor("#14286A")); g.fillRect(im.rect(), s)
for i in range(400): g.setPen(QColor.fromHsv(i * 7 % 360, 180, 220)); g.drawEllipse(QPointF(i * 37 % 3000, i * 91 % 2000), 20 + i % 90, 20 + i % 90)
g.end(); im.save(J("foto.jpg"), "JPG", 95); im.copy(0, 0, 1500, 2000).save(J("alta.png")); raw = bytes(im.constBits()); z = Pdf.new(); X = lambda b: z.make_indirect(Stream(z, b, Type=Name.XObject, Subtype=Name.Image, Width=3000, Height=2000, ColorSpace=Name.DeviceRGB, BitsPerComponent=8))
comuni = z.make_indirect(Dictionary(XObject=Dictionary(A=X(raw), B=X(raw[::-1])), Font=Dictionary(F=z.make_indirect(Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)))))
for n, t in (("A", "Pagina con la foto A"), ("B", "Pagina con la foto B")): z.add_blank_page(page_size=(595, 842)); o = z.pages[-1].obj; o.Resources = comuni; o.Contents = Stream(z, f"q 500 0 0 333 40 400 cm /{n} Do Q BT /F 18 Tf 40 350 Td ({t}) Tj ET".encode())
z.save(J("pesante.pdf"))
z = Pdf.new(); [z.add_blank_page(page_size=(595, 842)) for _ in range(3)]; z.pages[0].obj.MediaBox = Array([0, 0, 200000, 100000]); z.pages[1].obj.MediaBox = Array([0, 0, 3, 3]); z.save(J("enorme.pdf"))
print("fatti:", ", ".join(sorted(os.listdir(D))))
