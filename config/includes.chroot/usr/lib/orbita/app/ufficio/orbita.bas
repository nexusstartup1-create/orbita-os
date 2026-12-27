' Le macro di Orbita: quello che LibreOffice farebbe solo passando dalle sue finestre.
' Ognuna comincia con On Error Resume Next: un errore qui dentro chiuderebbe tutta l'app.
Option Explicit

' ── da qui entrano tutte: nome e argomenti stanno in un file, uno per riga (passati nell'indirizzo si perdono accenti e spazi) ──
Global gScelta As Object      ' l'oggetto scelto, mentre si dipinge altro
Sub Fai(dove As String)
  On Error Resume Next
  Dim f, i, v(12) As String, n
  f = CreateUnoService("com.sun.star.io.TextInputStream") : f.setInputStream(CreateUnoService("com.sun.star.ucb.SimpleFileAccess").openFileRead(ConvertToURL(dove))) : f.setEncoding("UTF-8")
  Do While Not f.isEOF() And n < 12 : v(n) = f.readLine() : n = n + 1 : Loop
  f.closeInput()
  Select Case v(0)
    Case "ApriCsv" : ApriCsv(v(1), v(2), v(3))
    Case "SalvaChiuso" : SalvaChiuso(v(1), v(2), v(3))
    Case "Pulito" : Pulito()
    Case "Grafico" : Grafico(v(1), v(2))
    Case "Tabella" : Tabella(CLng(v(1)), CLng(v(2)), CLng(v(3)))
    Case "Adatta" : Adatta()
    Case "Pagina" : Pagina(CLng(v(1)), CLng(v(2)), CLng(v(3)), CLng(v(4)))
    Case "Aspetto" : Aspetto(v(1), v(2), CLng(v(3)), Val(v(4)), CInt(v(5)), Val(v(6)))
    Case "Stili" : Stili(v(1))
    Case "Stile" : Stile(v(1))
    Case "LeggiAppunti" : LeggiAppunti(CInt(v(1)), v(2))
    Case "TabellaTesto" : TabellaTesto()
    Case "Vuoto" : Vuoto(v(1))
    Case "Stacca" : Stacca()
    Case "Struttura" : Struttura(v(1))
    Case "Vai" : Vai(CLng(v(1)))
    Case "Sfondo" : Sfondo(CLng(v(1)), CLng(v(2)), CInt(v(3)))
    Case "Tema" : Tema(CLng(v(1)), CLng(v(2)), CInt(v(3)), v(4), v(5), CLng(v(6)), CLng(v(7)))
    Case "Appunti" : Appunti(CInt(v(1)), v(2))
    Case "CasellaTesto" : CasellaTesto(v(1), Val(v(2)), CLng(v(3)))
    Case "Forma" : Forma(v(1), CLng(v(2)))
    Case "Riempi" : Riempi(CLng(v(1)))
    Case "Ricorda" : gScelta = Doc().CurrentSelection
    Case "Ritorna" : If Not IsNull(gScelta) Then Doc().CurrentController.select(gScelta)
    Case "Composta" : Composta(v(1), v(2), v(3), v(4))
    Case "StileTutto" : StileTutto(v(1), v(2))
    Case "Anima" : Anima(v(1), v(2), Val(v(3)), v(4))
    Case "Cambio" : Cambio(v(1), Val(v(2)), v(3))
    Case "Sfuma" : Sfuma(CLng(v(1)), CLng(v(2)), CInt(v(3)))
    Case "Vesti" : Vesti(v(1), v(2))
    Case "FotoIn" : FotoIn(v(1), v(2), v(3))
    Case "EstraiFoto" : EstraiFoto(v(1))
    Case "Blocco" : Blocco(v(1), v(2), v(3))
    Case "StileCella" : StileCella(v(1))
    Case "Condiziona" : Condiziona(v(1))
    Case "Totali" : Totali(v(1))
    Case "Quadro" : Quadro(v(1), v(2))
  End Select
End Sub

Function Doc() As Object
  Doc = ThisComponent
End Function

' il motore finisce quello che ha in coda (vedi quiete in motore.py)
Sub Avanti()
  Dim i
  For i = 1 To 4 : DoEvents : Next
End Sub

Sub Pulito()
  On Error Resume Next
  Doc().setModified(False)
End Sub

Function Tinta(i)
  Dim c : c = Array(RGB(31,124,240), RGB(255,138,42), RGB(18,52,140), RGB(122,184,255), RGB(20,153,90), RGB(118,82,240))
  Tinta = c(i Mod 6)
End Function

' ── Fogli ──
Function Scelte() As Object
  Dim s : s = Doc().CurrentSelection
  If s.supportsService("com.sun.star.sheet.SheetCellRanges") Then s = s.getByIndex(0)
  ' una cella sola: prende tutto il blocco intorno
  If s.supportsService("com.sun.star.sheet.SheetCell") Or s.supportsService("com.sun.star.table.Cell") Then
    Dim k : k = Doc().CurrentController.ActiveSheet.createCursorByRange(s)
    k.collapseToCurrentRegion()
    s = k
  End If
  Scelte = s
End Function

Sub Grafico(tipo As String, titolo As String)
  On Error Resume Next
  Dim s, f, r, n, i, g, d, dia, vicino, colonne, a, nome, asse
  s = Scelte() : a = s.RangeAddress
  n = LCase(s.getCellByPosition(0, s.Rows.Count - 1).String)
  If s.Rows.Count > 3 And (Left(n, 5) = "total" Or Left(n, 5) = "somma" Or Left(n, 3) = "sum") Then a.EndRow = a.EndRow - 1
  f = Doc().CurrentController.ActiveSheet
  colonne = a.EndColumn - a.StartColumn : n = f.Charts.Count + 1
  nome = "Grafico " & n
  Do While f.Charts.hasByName(nome) : n = n + 1 : nome = "Grafico " & n : Loop
  vicino = f.getCellByPosition(a.EndColumn + 1, a.StartRow).Position
  r = CreateUnoStruct("com.sun.star.awt.Rectangle")
  r.X = vicino.X + 600 : r.Y = vicino.Y + 300 + (n - 1) * 600 : r.Width = 12500 : r.Height = 7600
  f.Charts.addNewByName(nome, r, Array(a), True, True)
  g = f.Charts.getByName(nome).EmbeddedObject
  g.lockControllers()
  Select Case tipo
    Case "linee", "area" : dia = g.createInstance("com.sun.star.chart." & IIf(tipo = "area", "AreaDiagram", "LineDiagram"))
    Case "torta", "anello" : dia = g.createInstance("com.sun.star.chart." & IIf(tipo = "anello", "DonutDiagram", "PieDiagram"))
    Case Else : dia = g.createInstance("com.sun.star.chart.BarDiagram")
  End Select
  g.Diagram = dia
  dia = g.Diagram
  If tipo = "barre" Then dia.Vertical = True
  g.HasMainTitle = (titolo <> "")
  If titolo <> "" Then
    g.Title.String = titolo : g.Title.CharFontName = "Space Grotesk" : g.Title.CharHeight = 15 : g.Title.CharWeight = 150 : g.Title.CharColor = RGB(19,26,38)
  End If
  g.HasLegend = (colonne > 1 Or tipo = "torta" Or tipo = "anello")
  g.Legend.CharFontName = "Manrope" : g.Legend.CharHeight = 10 : g.Legend.CharColor = RGB(75,86,104)
  g.Legend.LineStyle = 0 : g.Legend.FillStyle = 0
  g.Area.LineStyle = 0 : g.Area.FillStyle = 1 : g.Area.FillColor = RGB(255,255,255)
  dia.Wall.FillStyle = 0 : dia.Wall.LineStyle = 0
  dia.YMainGrid.LineColor = RGB(223,232,243) : dia.YMainGrid.LineWidth = 0
  For Each asse In Array(dia.XAxis, dia.YAxis)
    asse.CharFontName = "Manrope" : asse.CharHeight = 10 : asse.CharColor = RGB(75,86,104) : asse.LineColor = RGB(223,232,243)
  Next
  dia.YAxis.LineStyle = 0
  dia.XAxis.GapWidth = 60 : dia.YAxis.GapWidth = 60
  If tipo = "torta" Or tipo = "anello" Then
    For i = 0 To a.EndRow - a.StartRow - 1
      dia.getDataPointProperties(i, 0).FillColor = Tinta(i) : dia.getDataPointProperties(i, 0).LineStyle = 1 : dia.getDataPointProperties(i, 0).LineColor = RGB(255,255,255) : dia.getDataPointProperties(i, 0).LineWidth = 60
    Next
  Else
    For i = 0 To colonne - 1
      With dia.getDataRowProperties(i)
        .FillColor = Tinta(i) : .LineStyle = IIf(tipo = "linee", 1, 0) : .LineColor = Tinta(i) : .LineWidth = 90
        If tipo = "area" Then .FillTransparence = 35
        If tipo = "linee" Then .SymbolType = 0
      End With
    Next
  End If
  g.unlockControllers()
End Sub

Sub Tabella(testa As Long, riga As Long, testo As Long)
  On Error Resume Next
  Dim s, r, i, l, v
  s = Scelte() : r = s.Rows.Count
  Doc().addActionLock()
  l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.OuterLineWidth = 0
  v = CreateUnoStruct("com.sun.star.table.BorderLine2") : v.Color = RGB(223,232,243) : v.OuterLineWidth = 18 : v.LineWidth = 18
  s.CharFontName = "Manrope"
  For i = 0 To IIf(r > 2000, 2000, r) - 1
    With s.getCellRangeByPosition(0, i, s.Columns.Count - 1, i)
      If i = 0 Then
        .CellBackColor = testa : .CharColor = testo : .CharWeight = 150 : .VertJustify = 2
      Else
        .CellBackColor = IIf(i Mod 2 = 0, riga, -1) : .CharColor = -1 : .CharWeight = 100
      End If
      .BottomBorder = v : .TopBorder = v : .LeftBorder = l : .RightBorder = l
    End With
  Next
  If s.Rows.getByIndex(0).Height < 750 Then s.Rows.getByIndex(0).Height = 750
  Doc().removeActionLock()
End Sub

' un documento nuovo: carattere e misure come se li aspetta chi viene da Word, Excel e PowerPoint
Sub Vuoto(foglio As String)
  On Error Resume Next
  Dim d, s : d = Doc()
  If d.supportsService("com.sun.star.text.TextDocument") Then
    Aspetto("Calibri", "Calibri", RGB(18,52,140), 11, 115, 26)
  ElseIf d.supportsService("com.sun.star.sheet.SpreadsheetDocument") Then
    d.Sheets.getByIndex(0).Name = foglio
    s = d.StyleFamilies.getByName("CellStyles").getByName("Default") : s.CharFontName = "Calibri" : s.CharHeight = 11 : s.VertJustify = 2
    d.Sheets.getByIndex(0).Rows.Height = 600
  Else
    Tema(RGB(255,255,255), RGB(255,255,255), 0, "Calibri", "Calibri", RGB(19,26,38), RGB(75,86,104))
  End If
  d.UndoManager.clear()
End Sub


Sub Adatta()
  On Error Resume Next
  Scelte().Columns.OptimalWidth = True
End Sub

' ── Scrivi ──
Sub Pagina(w As Long, h As Long, su As Long, lato As Long)
  On Error Resume Next
  Dim p : p = Doc().StyleFamilies.getByName("PageStyles").getByName(Doc().CurrentController.ViewCursor.PageStyleName)
  p.IsLandscape = (w > h) : p.Width = w : p.Height = h
  If su >= 0 Then p.TopMargin = su : p.BottomMargin = su : p.LeftMargin = lato : p.RightMargin = lato
End Sub

' come si presenta tutto il documento: titoli, testo, distanze
Sub Aspetto(titoli As String, testo As String, colore As Long, corpo As Double, interlinea As Integer, primo As Double)
  On Error Resume Next
  Dim st, n, i, s, k, l, l2
  st = Doc().StyleFamilies.getByName("ParagraphStyles")
  l = CreateUnoStruct("com.sun.star.style.LineSpacing") : l.Mode = 0 : l.Height = interlinea
  l2 = CreateUnoStruct("com.sun.star.style.LineSpacing") : l2.Mode = 0 : l2.Height = 100
  For Each n In Array("Standard", "Text body")
    s = st.getByName(n) : s.CharFontName = testo : s.CharHeight = corpo : s.ParaLineSpacing = l
  Next
  st.getByName("Text body").ParaBottomMargin = 280
  k = Array("Title", 1.0, "Subtitle", 0.5, "Heading 1", 0.72, "Heading 2", 0.56, "Heading 3", 0.46, "Heading 4", 0.42)
  For i = 0 To UBound(k) Step 2
    s = st.getByName(k(i))
    s.CharFontName = titoli : s.CharHeight = Int(primo * k(i + 1)) : s.CharPosture = 0 : s.ParaAdjust = 0 : s.ParaLineSpacing = l2
    s.CharWeight = IIf(k(i) = "Subtitle", 100, 150) : s.CharColor = IIf(k(i) = "Subtitle", RGB(75,86,104), colore)
    s.ParaTopMargin = IIf(i < 4, 0, 600) : s.ParaBottomMargin = IIf(i = 0, 150, 220)
  Next
End Sub

' la tabella appena messa: righe sottili e prima riga in evidenza
Sub TabellaTesto()
  On Error Resume Next
  Dim t, b, v, i, n, c
  t = Doc().CurrentController.ViewCursor.TextTable
  v = CreateUnoStruct("com.sun.star.table.BorderLine2") : v.Color = RGB(208,219,233) : v.OuterLineWidth = 18 : v.LineWidth = 18
  b = t.TableBorder2
  b.TopLine = v : b.BottomLine = v : b.LeftLine = v : b.RightLine = v : b.HorizontalLine = v : b.VerticalLine = v : b.Distance = 180
  b.IsTopLineValid = True : b.IsBottomLineValid = True : b.IsLeftLineValid = True : b.IsRightLineValid = True : b.IsHorizontalLineValid = True : b.IsVerticalLineValid = True : b.IsDistanceValid = True
  t.TableBorder2 = b
  n = t.CellNames
  For i = 0 To UBound(n)
    c = t.getCellByName(n(i)) : c.VertOrient = 2
    If i < t.Columns.Count Then
      c.BackColor = RGB(237,244,253) : c.createTextCursor().CharWeight = 150
    End If
  Next
End Sub

Sub Stile(nome As String)
  On Error Resume Next
  Dim s, i
  s = Doc().CurrentSelection
  If s.supportsService("com.sun.star.text.TextRanges") Then
    For i = 0 To s.Count - 1 : s.getByIndex(i).ParaStyleName = nome : Next
  Else
    s.ParaStyleName = nome
  End If
End Sub

' come si chiamano gli stili nella lingua del motore: nome interno, nome che si vede
Sub Stili(dove As String)
  On Error Resume Next
  Dim f, n, st
  st = Doc().StyleFamilies.getByName("ParagraphStyles")
  f = CreateUnoService("com.sun.star.io.TextOutputStream") : f.setOutputStream(CreateUnoService("com.sun.star.ucb.SimpleFileAccess").openFileWrite(ConvertToURL(dove))) : f.setEncoding("UTF-8")
  For Each n In Array("Standard", "Text body", "Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3", "Quotations")
    f.writeString(n & Chr(9) & st.getByName(n).DisplayName & Chr(10))
  Next
  f.closeOutput()
End Sub

' i titoli del documento, uno per riga: livello, numero del paragrafo, testo
Sub Struttura(dove As String)
  On Error Resume Next
  Dim e, p, i, f
  Kill dove
  f = CreateUnoService("com.sun.star.io.TextOutputStream") : f.setOutputStream(CreateUnoService("com.sun.star.ucb.SimpleFileAccess").openFileWrite(ConvertToURL(dove))) : f.setEncoding("UTF-8")
  f.writeString("-1" & Chr(9) & Doc().WordCount & Chr(9) & Doc().CharacterCount & Chr(10))
  e = Doc().Text.createEnumeration() : i = 0
  Do While e.hasMoreElements()
    p = e.nextElement()
    If p.supportsService("com.sun.star.text.Paragraph") Then
      If p.OutlineLevel > 0 And p.String <> "" Then f.writeString(p.OutlineLevel & Chr(9) & i & Chr(9) & p.String & Chr(10))
      If p.ParaStyleName = "Title" And p.String <> "" Then f.writeString("0" & Chr(9) & i & Chr(9) & p.String & Chr(10))
    End If
    i = i + 1
  Loop
  f.closeOutput()
End Sub

Sub Vai(n As Long)
  On Error Resume Next
  Dim e, p, i
  e = Doc().Text.createEnumeration()
  For i = 0 To n
    If Not e.hasMoreElements() Then Exit Sub
    p = e.nextElement()
  Next
  Doc().CurrentController.ViewCursor.gotoRange(p.Start, False)
End Sub

' ── Presenta ──
Function Campitura(a As Long, b As Long, angolo As Integer) As Object
  Dim f, g, t, n
  f = Doc().createInstance("com.sun.star.drawing.Background")
  If a = b Then
    f.FillStyle = 1 : f.FillColor = a
  Else
    g = CreateUnoStruct("com.sun.star.awt.Gradient")
    g.Style = 0 : g.StartColor = a : g.EndColor = b : g.Angle = angolo * 10 : g.StartIntensity = 100 : g.EndIntensity = 100 : g.Border = 0
    ' con un nome suo nella tabella delle sfumature: senza, nei file OpenDocument non resta
    n = "Orbita " & Hex(a) & " " & Hex(b) & " " & angolo : t = Doc().createInstance("com.sun.star.drawing.GradientTable")
    If Not t.hasByName(n) Then t.insertByName(n, g)
    f.FillStyle = 2 : f.FillGradient = g : f.FillGradientName = n
  End If
  Campitura = f
End Function

Sub Sfondo(a As Long, b As Long, angolo As Integer)
  On Error Resume Next
  Doc().CurrentController.CurrentPage.Background = Campitura(a, b, angolo)
End Sub

' il tema: sfondo, caratteri e colori vanno negli schemi, così valgono anche per le diapositive che verranno
Sub Tema(a As Long, b As Long, angolo As Integer, titoli As String, testo As String, c1 As Long, c2 As Long)
  On Error Resume Next
  Dim i : Maestre(a, b, angolo, titoli, testo, c1, c2)
  For i = 0 To Doc().DrawPages.Count - 1 : TemaPagina(Doc().DrawPages.getByIndex(i), a, b, angolo, titoli, testo, c1, c2) : Next
End Sub

Sub Maestre(a, b, angolo, titoli, testo, c1, c2)
  On Error Resume Next
  Dim d, i, j, p, o, st, n
  d = Doc()
  For i = 0 To d.MasterPages.Count - 1
    p = d.MasterPages.getByIndex(i)
    p.Background = Campitura(a, b, angolo)
    st = d.StyleFamilies.getByName(p.Name)
    For j = 0 To st.Count - 1
      o = st.getByIndex(j) : n = o.Name
      If n = "title" Then
        o.CharFontName = titoli : o.CharColor = c1 : o.CharWeight = 150
      ElseIf Left(n, 7) = "outline" Or n = "subtitle" Then
        o.CharFontName = testo : o.CharColor = c2
      End If
    Next
  Next
End Sub

Sub TemaPagina(p, a, b, angolo, titoli, testo, c1, c2)
  On Error Resume Next
  Dim j, o
  p.IsBackgroundVisible = True : If Not IsNull(p.Background) Then p.Background = Campitura(a, b, angolo)
  For j = 0 To p.Count - 1
    o = p.getByIndex(j)
    If o.supportsService("com.sun.star.presentation.TitleTextShape") Then
      o.CharFontName = titoli : o.CharColor = c1 : o.CharWeight = 150
    ElseIf o.supportsService("com.sun.star.presentation.OutlinerShape") Or o.supportsService("com.sun.star.presentation.SubtitleShape") Or o.supportsService("com.sun.star.drawing.TextShape") Then
      o.CharFontName = testo : o.CharColor = c2
    End If
  Next
End Sub

Sub LeggiAppunti(n As Integer, dove As String)
  On Error Resume Next
  Dim p, i, o, f
  f = CreateUnoService("com.sun.star.io.TextOutputStream") : f.setOutputStream(CreateUnoService("com.sun.star.ucb.SimpleFileAccess").openFileWrite(ConvertToURL(dove))) : f.setEncoding("UTF-8")
  p = Doc().DrawPages.getByIndex(n).NotesPage
  For i = 0 To p.Count - 1
    o = p.getByIndex(i)
    If o.ShapeType = "com.sun.star.presentation.NotesShape" Then
      If Not o.IsEmptyPresentationObject Then f.writeString(o.String)
    End If
  Next
  f.closeOutput()
End Sub

Sub Appunti(n As Integer, testo As String)
  On Error Resume Next
  Dim p, i, o
  p = Doc().DrawPages.getByIndex(n).NotesPage
  For i = 0 To p.Count - 1
    o = p.getByIndex(i)
    If o.ShapeType = "com.sun.star.presentation.NotesShape" Then o.IsEmptyPresentationObject = False : o.String = Join(Split(testo, "¶"), Chr(10)) : Exit Sub
  Next
End Sub

Sub CasellaTesto(testo As String, corpo As Double, colore As Long)
  On Error Resume Next
  Dim d, p, o, q, m
  d = Doc() : p = d.CurrentController.CurrentPage
  o = d.createInstance("com.sun.star.drawing.TextShape") : p.add(o)
  o.String = testo : o.TextAutoGrowWidth = False : o.TextAutoGrowHeight = True : o.TextWordWrap = True
  q = CreateUnoStruct("com.sun.star.awt.Size") : q.Width = p.Width / 2.6 : q.Height = 1500 : o.Size = q
  m = CreateUnoStruct("com.sun.star.awt.Point") : m.X = (p.Width - q.Width) / 2 : m.Y = p.Height / 2 - 750 : o.Position = m
  o.CharFontName = "Manrope" : o.CharHeight = corpo : o.CharColor = colore
  d.CurrentController.select(o)
End Sub

' ── forme (Presenta e Fogli) ──
Sub Forma(quale As String, colore As Long)
  On Error Resume Next
  Dim d, p, o, q, m, v(0) As New com.sun.star.beans.PropertyValue
  d = Doc()
  If d.supportsService("com.sun.star.sheet.SpreadsheetDocument") Then p = d.CurrentController.ActiveSheet.DrawPage Else p = d.CurrentController.CurrentPage
  o = d.createInstance("com.sun.star.drawing.CustomShape") : p.add(o)
  q = CreateUnoStruct("com.sun.star.awt.Size") : q.Width = IIf(quale = "right-arrow", 6000, 5000) : q.Height = IIf(quale = "right-arrow", 2600, IIf(quale = "round-rectangle" Or quale = "rectangle", 3200, 5000)) : o.Size = q
  m = CreateUnoStruct("com.sun.star.awt.Point") : m.X = 4000 : m.Y = 3000
  If d.supportsService("com.sun.star.presentation.PresentationDocument") Then m.X = (p.Width - q.Width) / 2 : m.Y = (p.Height - q.Height) / 2
  o.Position = m
  v(0).Name = "Type" : v(0).Value = quale : o.CustomShapeGeometry = v()
  Colora(o, colore) : o.LineStyle = 0 : o.CharColor = RGB(255,255,255) : o.CharFontName = "Manrope" : o.CharHeight = 18 : o.TextAutoGrowHeight = False : o.TextVerticalAdjust = 1
  d.CurrentController.select(o)
End Sub

Sub Riempi(colore As Long)
  On Error Resume Next
  Dim s, i : s = Doc().CurrentSelection
  For i = 0 To s.Count - 1
    Colora(s.getByIndex(i), colore)
  Next
End Sub

Function PV(n, v)
  Dim p As New com.sun.star.beans.PropertyValue
  p.Name = n : p.Value = v : PV = p
End Function

' un CSV non si apre da solo senza la sua finestra di domande: qui diventa un foglio, con le risposte già date
Sub ApriCsv(da, a, opz)
  On Error Resume Next
  Dim d
  d = StarDesktop.loadComponentFromURL(ConvertToURL(da), "_blank", 0, Array(PV("Hidden", True), PV("FilterName", "Text - txt - csv (StarCalc)"), PV("FilterOptions", opz)))
  If Not IsNull(d) Then d.storeToURL(ConvertToURL(a), Array(PV("FilterName", "calc8"))) : d.close(True)
End Sub

' un documento aperto con una password si salva con la stessa password
Sub SalvaChiuso(a, filtro, chiave)
  On Error Resume Next
  Doc().storeToURL(ConvertToURL(a), Array(PV("FilterName", filtro), PV("Password", chiave)))
End Sub

' il colore di una forma. FillColor da solo lascia attaccato il colore del tema, e in PowerPoint uscirebbe quello: ci va un colore senza tema, preso in prestito dal testo
Sub Colora(o, colore)
  On Error Resume Next
  Dim c : c = o.CharColor
  o.FillStyle = 1 : o.CharColor = CLng(colore) : o.FillComplexColor = o.CharComplexColor : o.FillColor = CLng(colore) : o.CharColor = c
End Sub

' nei file OpenDocument tutte le forme ereditano il colore del tema: qui ognuna si tiene il suo, quello che si vede
Sub Stacca()
  On Error Resume Next
  Dim d, i : d = Doc()
  For i = 0 To d.DrawPages.Count - 1 : StaccaIn(d.DrawPages.getByIndex(i)) : Next
  For i = 0 To d.MasterPages.Count - 1 : StaccaIn(d.MasterPages.getByIndex(i)) : Next
  d.UndoManager.clear()
End Sub

Sub StaccaIn(g)
  On Error Resume Next
  Dim j, o
  For j = 0 To g.Count - 1
    o = g.getByIndex(j)
    If o.supportsService("com.sun.star.drawing.GroupShape") Then
      StaccaIn(o)
    ElseIf o.FillStyle = 1 Then
      Colora(o, o.FillColor)
    End If
  Next
End Sub


' ══ Strumenti di grafica ══
' uno stile arriva come "caratteri titoli|caratteri testo|fondo|carta|inchiostro|tenue|colore|secondo|scuro|maiuscolo", i colori come numeri
Function Pezzi(t)
  Pezzi = Split(t, "|")
End Function

Function Dim2(w, h)
  Dim q : q = CreateUnoStruct("com.sun.star.awt.Size") : q.Width = CLng(w) : q.Height = CLng(h) : Dim2 = q
End Function

Function Punto(x, y)
  Dim q : q = CreateUnoStruct("com.sun.star.awt.Point") : q.X = CLng(x) : q.Y = CLng(y) : Punto = q
End Function

' una sagoma sulla diapositiva: misure in millesimi della larghezza
Function Sagoma(p, tipo, x, y, w, h, colore, Optional nome)
  On Error Resume Next
  Dim o, u, v(0) As New com.sun.star.beans.PropertyValue : u = p.Width / 1000
  o = Doc().createInstance("com.sun.star.drawing.CustomShape") : p.add(o)
  o.Size = Dim2(w * u, h * u) : o.Position = Punto(x * u, y * u) : v(0).Name = "Type" : v(0).Value = tipo : o.CustomShapeGeometry = v()
  Colora(o, colore) : o.LineStyle = 0 : o.TextAutoGrowHeight = False
  If Not IsMissing(nome) Then o.Name = nome
  Sagoma = o
End Function

' un testo in un riquadro fermo; corpo in millesimi della larghezza
Function Testo(p, t, x, y, w, h, font, corpo, colore, forte, Optional vert, Optional lato)
  On Error Resume Next
  Dim o, u : u = p.Width / 1000
  o = Doc().createInstance("com.sun.star.drawing.TextShape") : p.add(o)
  o.TextAutoGrowWidth = False : o.TextAutoGrowHeight = False : o.TextWordWrap = True
  o.Size = Dim2(w * u, h * u) : o.Position = Punto(x * u, y * u) : o.String = t : o.Size = Dim2(w * u, h * u) : o.Position = Punto(x * u, y * u)
  Scritto(o, font, corpo * u / 35.28, colore, forte)
  o.TextVerticalAdjust = IIf(IsMissing(vert), 0, vert) : o.ParaAdjust = IIf(IsMissing(lato), 0, lato)
  Testo = o
End Function

Sub Scritto(o, font, corpo, colore, forte)
  On Error Resume Next
  Dim l
  o.TextLeftDistance = 0 : o.TextRightDistance = 0 : o.TextUpperDistance = 0 : o.TextLowerDistance = 0
  o.CharFontName = font : o.CharHeight = Int(corpo) : o.CharColor = colore : o.CharWeight = IIf(forte, 150, 100)
  l = CreateUnoStruct("com.sun.star.style.LineSpacing") : l.Mode = 0 : l.Height = IIf(corpo > 24, 92, 122) : o.ParaLineSpacing = l
  If corpo > 30 And font <> "Bebas Neue" Then o.CharKerning = -Int(corpo * 0.7)
End Sub

' il titolo vero della diapositiva, messo dove serve: così resta nell'elenco a sinistra e lo legge chi non vede
Function Titolo(p, t, x, y, w, h, st, corpo, colore, Optional vert)
  On Error Resume Next
  Dim i, o, u : u = p.Width / 1000
  For i = 0 To p.Count - 1
    If p.getByIndex(i).supportsService("com.sun.star.presentation.TitleTextShape") Then o = p.getByIndex(i) : Exit For
  Next
  If IsEmpty(o) Or IsNull(o) Then
    o = Doc().createInstance("com.sun.star.presentation.TitleTextShape") : p.add(o)
  End If
  o.IsEmptyPresentationObject = False : o.TextAutoGrowHeight = False : o.TextFitToSize = 0
  o.String = IIf(st(9) = "1", UCase(t), t) : o.Size = Dim2(w * u, h * u) : o.Position = Punto(x * u, y * u)
  Scritto(o, st(0), corpo * u / 35.28, colore, True)
  o.TextVerticalAdjust = IIf(IsMissing(vert), 0, vert) : o.ParaAdjust = 0
  o.ZOrder = p.Count - 1
  Titolo = o
End Function

' il posto di una foto: si sceglie e si preme «Metti una foto»
Function PostoFoto(p, x, y, w, h, st, parola)
  On Error Resume Next
  Dim o : o = Sagoma(p, "rectangle", x, y, w, h, CLng(st(3)), "Foto") : o.String = parola
  o.CharFontName = st(1) : o.CharHeight = Int(13 * p.Width / 33867) : o.CharColor = CLng(st(5)) : o.TextVerticalAdjust = 1 : o.ParaAdjust = 3
  PostoFoto = o
End Function

' un velo che scurisce il fondo di una foto, perché sopra si legga
Sub Velo(p, y, h, colore)
  On Error Resume Next
  Dim o, g, t : o = Sagoma(p, "rectangle", 0, y, 1000, h, colore, "Velo")
  g = CreateUnoStruct("com.sun.star.awt.Gradient") : g.Style = 0 : g.StartColor = RGB(255,255,255) : g.EndColor = RGB(38,38,38) : g.StartIntensity = 100 : g.EndIntensity = 100
  t = Doc().createInstance("com.sun.star.drawing.TransparencyGradientTable") : If Not t.hasByName("Orbita velo") Then t.insertByName("Orbita velo", g)
  o.FillTransparenceGradient = g : o.FillTransparenceGradientName = "Orbita velo"
End Sub

' una diapositiva già composta, dopo quella di adesso (o al posto suo, se è vuota)
Sub Composta(quale As String, stile As String, parole As String, prima As String)
  On Error Resume Next
  Dim d, p, st, t, i, o, H, n, vuota, a, b, cin, cte, cac, cdu, csc, cca, bi, x, y
  d = Doc() : st = Pezzi(stile) : t = Pezzi(parole) : p = d.CurrentController.CurrentPage : bi = RGB(255,255,255)
  vuota = True
  For i = 0 To p.Count - 1
    If Not p.getByIndex(i).IsEmptyPresentationObject Then vuota = False
  Next
  If Not vuota Then
    n = p.Number : d.DrawPages.insertNewByIndex(n - 1) : p = d.DrawPages.getByIndex(n)
  End If
  p.Layout = 19
  For i = p.Count - 1 To 0 Step -1
    If Not p.getByIndex(i).supportsService("com.sun.star.presentation.TitleTextShape") Then p.remove(p.getByIndex(i))
  Next
  H = 1000 * p.Height / p.Width : a = st(0) : b = st(1) : cca = CLng(st(3)) : cin = CLng(st(4)) : cte = CLng(st(5)) : cac = CLng(st(6)) : cdu = CLng(st(7)) : csc = CLng(st(8))
  p.Background = Campitura(CLng(st(2)), CLng(st(2)), 0) : p.IsBackgroundVisible = True
  Select Case quale
    Case "copertina"
      p.Background = Campitura(csc, csc, 0)
      PostoFoto(p, 560, 0, 440, H, st, t(2)) : Sagoma(p, "rectangle", 60, H * 0.3, 60, 7, IIf(cdu = csc, cac, cdu), "Segno")
      Titolo(p, t(0), 60, H * 0.35, 460, H * 0.34, st, IIf(st(9) = "1", 84, 58), bi) : Testo(p, t(1), 60, H * 0.72, 420, H * 0.16, b, 21, RGB(205,215,232), False)
    Case "capitolo"
      p.Background = Campitura(cac, cac, 0)
      o = Testo(p, "01", 560, H * 0.02, 420, H * 0.7, a, 260, bi, True, 0, 1) : o.CharTransparence = 72
      Sagoma(p, "rectangle", 60, H * 0.56, 60, 7, bi, "Segno") : Titolo(p, t(0), 60, H * 0.6, 900, H * 0.22, st, IIf(st(9) = "1", 88, 66), bi) : Testo(p, t(1), 60, H * 0.84, 640, H * 0.1, b, 21, bi, False)
    Case "foto"
      PostoFoto(p, 0, 0, 1000, H, st, t(2)) : Velo(p, H * 0.35, H * 0.65, RGB(6,9,16))
      Titolo(p, t(0), 60, H * 0.62, 820, H * 0.2, st, IIf(st(9) = "1", 84, 54), bi, 2) : Testo(p, t(1), 60, H * 0.84, 640, H * 0.1, b, 21, RGB(226,232,243), False)
    Case "numero"
      Titolo(p, t(0), 60, H * 0.1, 800, H * 0.1, st, IIf(st(9) = "1", 40, 28), cte)
      Testo(p, "72%", 56, H * 0.22, 600, H * 0.52, a, 220, cac, True, 1) : Sagoma(p, "rectangle", 660, H * 0.3, 3, H * 0.38, cdu, "Segno") : Testo(p, t(1), 690, H * 0.3, 250, H * 0.4, b, 24, cin, False)
    Case "citazione"
      p.Background = Campitura(csc, csc, 0)
      Testo(p, "“", 52, H * 0.06, 200, H * 0.4, a, 260, cac, True) : Titolo(p, t(1), 150, H * 0.3, 720, H * 0.36, st, IIf(st(9) = "1", 62, 44), bi, 1) : Sagoma(p, "rectangle", 150, H * 0.75, 40, 5, IIf(cdu = csc, cac, cdu), "Segno") : Testo(p, t(3), 205, H * 0.735, 600, H * 0.08, b, 20, RGB(205,215,232), True)
    Case "confronto"
      Titolo(p, t(0), 60, H * 0.09, 880, H * 0.14, st, IIf(st(9) = "1", 60, 42), cin)
      For i = 0 To 1
        x = 60 + i * 450 : Sagoma(p, "rectangle", x, H * 0.29, 430, H * 0.6, IIf(i = 0, cca, csc), "Riquadro")
        Testo(p, t(4 + i), x + 32, H * 0.36, 366, H * 0.12, a, 30, IIf(i = 0, cac, bi), True) : Testo(p, t(1), x + 32, H * 0.5, 366, H * 0.34, b, 21, IIf(i = 0, cin, RGB(216,224,238)), False)
      Next
    Case "tre"
      Titolo(p, t(0), 60, H * 0.09, 880, H * 0.14, st, IIf(st(9) = "1", 60, 42), cin)
      For i = 0 To 2
        x = 60 + i * 300 : Sagoma(p, "rectangle", x, H * 0.3, 280, H * 0.58, cca, "Riquadro") : Sagoma(p, "rectangle", x, H * 0.3, 280, 6, IIf(i = 1, cdu, cac), "Segno")
        Testo(p, "0" & (i + 1), x + 26, H * 0.36, 120, H * 0.13, a, 44, IIf(i = 1, cdu, cac), True) : Testo(p, t(6), x + 26, H * 0.52, 228, H * 0.08, a, 23, cin, True) : Testo(p, t(1), x + 26, H * 0.62, 228, H * 0.22, b, 18, cte, False)
      Next
    Case "linea"
      Titolo(p, t(0), 60, H * 0.09, 880, H * 0.14, st, IIf(st(9) = "1", 60, 42), cin) : Sagoma(p, "rectangle", 60, H * 0.53, 940, 3, cac, "Filo")
      For i = 0 To 3
        x = 60 + i * 226 : Sagoma(p, "ellipse", x, H * 0.53 - 10, 22, 22, IIf(i = 3, cdu, cac), "Punto") : Testo(p, CStr(Year(Now) - 3 + i), x, H * 0.36, 210, H * 0.11, a, 40, IIf(i = 3, cdu, cac), True) : Testo(p, t(1), x, H * 0.6, 196, H * 0.26, b, 18, cin, False)
      Next
    Case "mosaico"
      PostoFoto(p, 0, 0, 560, H, st, t(2)) : PostoFoto(p, 568, 0, 432, H * 0.48, st, t(2)) : Sagoma(p, "rectangle", 568, H * 0.48 + 8, 432, H * 0.52 - 8, csc, "Riquadro")
      Titolo(p, t(0), 602, H * 0.58, 364, H * 0.17, st, IIf(st(9) = "1", 50, 34), bi) : Testo(p, t(1), 602, H * 0.77, 364, H * 0.17, b, 19, RGB(205,215,232), False)
  End Select
  d.CurrentController.CurrentPage = p
End Sub

' lo stile su tutta la presentazione. Le pagine composte (da qui o da Astro) cambiano colore per colore, ognuno con lo stesso compito; le altre prendono sfondo, caratteri e colori dei testi
Sub StileTutto(stile As String, tutti As String)
  On Error Resume Next
  Dim st, v, i, p, k, q, j : st = Pezzi(stile) : q = Split(tutti, "~") : Dim w(UBound(q))
  For i = 0 To UBound(q) : w(i) = Pezzi(q(i)) : Next
  Maestre(CLng(st(2)), CLng(st(2)), 0, st(0), st(1), CLng(st(4)), CLng(st(5)))
  For i = 0 To Doc().DrawPages.Count - 1
    p = Doc().DrawPages.getByIndex(i) : k = DiChi(p, w)
    If k < 0 Then
      TemaPagina(p, CLng(st(2)), CLng(st(2)), 0, st(0), st(1), CLng(st(4)), CLng(st(5)))
    Else
      j = Ruolo(p.Background.FillColor, w(k), Array(2, 8, 6, 3)) : If j > 0 Then p.Background = Campitura(CLng(st(j)), CLng(st(j)), 0)
      For j = 0 To p.Count - 1 : Ricolora(p.getByIndex(j), w(k), st) : Next
    End If
  Next
End Sub

' di quale stile è una pagina: quello con più colori in comune (-1 = di nessuno)
Function DiChi(p, w)
  On Error Resume Next
  Dim k, j, n, m, o : m = 1 : DiChi = -1
  For k = 0 To UBound(w)
    n = 0
    If Not IsNull(p.Background) Then
      If p.Background.FillStyle = 1 And p.Background.FillColor <> RGB(255,255,255) And Ruolo(p.Background.FillColor, w(k), Array(2, 6, 8)) > 0 Then n = 2
    End If
    For j = 0 To p.Count - 1
      o = p.getByIndex(j)
      If o.supportsService("com.sun.star.drawing.CustomShape") Then
        If o.FillStyle = 1 And Ruolo(o.FillColor, w(k), Array(3, 6, 7, 8)) > 0 Then n = n + 1
      End If
      If Ruolo(o.CharColor, w(k), Array(4, 5, 6, 7)) > 0 Then n = n + 1
    Next
    If n > m Then m = n : DiChi = k
  Next
End Function

Function Ruolo(c, w, quali)
  Dim q : Ruolo = 0
  For Each q In quali
    If CLng(w(q)) = c Then Ruolo = q : Exit Function
  Next
End Function

Sub Ricolora(o, w, st)
  On Error Resume Next
  Dim j, e, f, x, z
  If o.supportsService("com.sun.star.drawing.GroupShape") Then
    For j = 0 To o.Count - 1 : Ricolora(o.getByIndex(j), w, st) : Next
    Exit Sub
  End If
  If o.FillStyle = 1 Then
    j = Ruolo(o.FillColor, w, Array(3, 6, 7, 8, 2)) : If j > 0 Then o.FillColor = CLng(st(j))
  End If
  If o.LineStyle = 1 Then
    j = Ruolo(o.LineColor, w, Array(6, 7, 3, 8)) : If j > 0 Then o.LineColor = CLng(st(j))
  End If
  If Not HasUnoInterfaces(o, "com.sun.star.container.XEnumerationAccess") Then Exit Sub
  e = o.createEnumeration()
  Do While e.hasMoreElements()
    f = e.nextElement().createEnumeration()
    Do While f.hasMoreElements()
      x = f.nextElement() : j = Ruolo(x.CharColor, w, Array(4, 5, 6, 7)) : If j > 0 Then x.CharColor = CLng(st(j))
      z = x.CharFontName : If z = w(0) Then x.CharFontName = st(0) Else If z = w(1) Then x.CharFontName = st(1)
    Loop
  Loop
End Sub

' ── animazioni ──
Function NV(n, x)
  Dim q As New com.sun.star.beans.NamedValue
  q.Name = n : q.Value = x : NV = q
End Function

Function Contenitore(inizio, dati)
  Dim c : c = CreateUnoService("com.sun.star.animations.ParallelTimeContainer")
  c.Begin = inizio : c.Fill = 3 : If IsArray(dati) Then c.UserData = dati
  Contenitore = c
End Function

Function Principale(p)
  On Error Resume Next
  Dim r, e, n, i, u, m
  r = p.AnimationNode : If Not HasUnoInterfaces(r, "com.sun.star.container.XEnumerationAccess") Then Exit Function
  e = r.createEnumeration()
  Do While e.hasMoreElements()
    n = e.nextElement() : u = n.UserData
    For i = 0 To UBound(u)
      If u(i).Name = "node-type" Then
        If u(i).Value = 4 Then Principale = n : Exit Function
      End If
    Next
  Loop
  m = CreateUnoService("com.sun.star.animations.SequenceTimeContainer") : m.UserData = Array(NV("node-type", CInt(4)))
  r.appendChild(m) : Principale = m
End Function

' di chi è l'effetto: il primo pezzo che ha un bersaglio
Function Bersaglio(n)
  On Error Resume Next
  Dim e, k, t : Bersaglio = Null
  If Not IsNull(n.Target) Then
    If Not IsEmpty(n.Target) Then Bersaglio = n.Target : Exit Function
  End If
  If Not HasUnoInterfaces(n, "com.sun.star.container.XEnumerationAccess") Then Exit Function
  e = n.createEnumeration()
  Do While e.hasMoreElements()
    k = e.nextElement() : t = Bersaglio(k)
    If Not IsNull(t) Then Bersaglio = t : Exit Function
  Loop
End Function

Function Miei(p)
  On Error Resume Next
  Dim s, i, v(), n : s = Doc().CurrentSelection : n = 0
  If Not IsNull(s) Then
    For i = 0 To s.Count - 1 : ReDim Preserve v(n) : v(n) = s.getByIndex(i) : n = n + 1 : Next
  End If
  Miei = v
End Function

' come: appare, sale, cresce, scopre, vola, niente   quando: clic, solo, insieme   chi: scelto, tutto
Sub Anima(come As String, quando As String, durata As Double, chi As String)
  On Error Resume Next
  Dim p, m, v, i, j, o, t, k, q, e, n, dentro, passo, gruppo, ritardo, x
  p = Doc().CurrentController.CurrentPage : m = Principale(p)
  If chi = "tutto" Then
    v = Ordinati(p)
    e = m.createEnumeration() : k = Array()
    Do While e.hasMoreElements() : ReDim Preserve k(UBound(k) + 1) : k(UBound(k)) = e.nextElement() : Loop
    For i = 0 To UBound(k) : m.removeChild(k(i)) : Next
  Else
    v = Miei(p)
    For i = 0 To UBound(v) : Togli(m, v(i)) : Next
  End If
  If come = "niente" Or UBound(v) < 0 Then Exit Sub
  ritardo = 0
  For i = 0 To UBound(v)
    o = v(i)
    If quando = "clic" Or i = 0 Then
      If quando = "clic" Then
        passo = Contenitore(Indefinito(), Null)
      Else
        passo = Contenitore(Indefinito(), Null)
        If m.hasElements() = False Or quando = "solo" Then passo.Begin = 0.0
      End If
      gruppo = Contenitore(0.0, Null) : passo.appendChild(gruppo) : m.appendChild(passo) : ritardo = 0
    End If
    gruppo.appendChild(Effetto(o, come, ritardo, durata, IIf(quando = "clic", 1, IIf(i = 0, 3, 2))))
    If quando = "solo" Then ritardo = ritardo + IIf(chi = "tutto", 0.12, durata)
  Next
  Doc().setModified(True)
End Sub

Function Indefinito()
  Dim q As Object
  Indefinito = com.sun.star.animations.Timing.INDEFINITE
End Function

Sub Togli(m, o)
  On Error Resume Next
  Dim e, k(), i, n, t
  n = 0 : e = m.createEnumeration()
  Do While e.hasMoreElements()
    ReDim Preserve k(n) : k(n) = e.nextElement() : n = n + 1
  Loop
  For i = 0 To n - 1
    t = Bersaglio(k(i))
    If Not IsNull(t) Then
      If EqualUnoObjects(t, o) Then m.removeChild(k(i))
    End If
  Next
End Sub

' i pezzi della diapositiva dall'alto in basso, senza i fondi grandi quanto la pagina
Function Ordinati(p)
  On Error Resume Next
  Dim i, j, v(), n, o, t : n = 0
  For i = 0 To p.Count - 1
    o = p.getByIndex(i)
    If o.Size.Width < p.Width * 0.97 And Not o.IsEmptyPresentationObject Then ReDim Preserve v(n) : v(n) = o : n = n + 1
  Next
  For i = 1 To n - 1
    o = v(i) : j = i - 1
    Do While j >= 0
      If Int(v(j).Position.Y / 1500) * 100000 + v(j).Position.X <= Int(o.Position.Y / 1500) * 100000 + o.Position.X Then Exit Do
      v(j + 1) = v(j) : j = j - 1
    Loop
    v(j + 1) = o
  Next
  Ordinati = v
End Function

Function Effetto(o, come, ritardo, durata, tipo)
  On Error Resume Next
  Dim c, s, f, a, id, verso
  Select Case come
    Case "sale" : id = "ooo-entrance-ascend"
    Case "cresce" : id = "ooo-entrance-zoom" : verso = "in"
    Case "scopre" : id = "ooo-entrance-wipe" : verso = "from-left"
    Case "vola" : id = "ooo-entrance-fly-in" : verso = "from-bottom"
    Case Else : id = "ooo-entrance-fade-in"
  End Select
  c = CreateUnoService("com.sun.star.animations.ParallelTimeContainer")
  c.Begin = CDbl(ritardo) : c.Fill = 3 : c.Decelerate = 1.0
  c.UserData = Array(NV("node-type", CInt(tipo)), NV("preset-id", id), NV("preset-class", CInt(1)), NV("preset-sub-type", verso))
  s = CreateUnoService("com.sun.star.animations.AnimateSet") : s.Target = o : s.AttributeName = "Visibility" : s.To = True : s.Begin = 0.0 : s.Duration = 0.001 : s.Fill = 3 : c.appendChild(s)
  Select Case come
    Case "sale", "appare", "cresce"
      f = CreateUnoService("com.sun.star.animations.TransitionFilter") : f.Target = o : f.Transition = 37 : f.Subtype = 101 : f.Mode = True : f.Duration = CDbl(durata) : f.Begin = 0.0 : c.appendChild(f)
    Case "scopre"
      f = CreateUnoService("com.sun.star.animations.TransitionFilter") : f.Target = o : f.Transition = 1 : f.Subtype = 1 : f.Mode = True : f.Duration = CDbl(durata) : f.Begin = 0.0 : c.appendChild(f)
  End Select
  If come = "sale" Then
    c.appendChild(Mossa(o, "X", "x", "x", durata)) : c.appendChild(Mossa(o, "Y", "y+0.06", "y", durata))
  ElseIf come = "vola" Then
    c.appendChild(Mossa(o, "X", "x", "x", durata)) : c.appendChild(Mossa(o, "Y", "1+height/2", "y", durata))
  ElseIf come = "cresce" Then
    c.appendChild(Mossa(o, "Width", "width*0.8", "width", durata)) : c.appendChild(Mossa(o, "Height", "height*0.8", "height", durata))
  End If
  Effetto = c
End Function

Function Mossa(o, che, da, a, durata)
  Dim m : m = CreateUnoService("com.sun.star.animations.Animate")
  m.Target = o : m.AttributeName = che : m.Values = Array(da, a) : m.KeyTimes = Array(0.0, 1.0) : m.CalcMode = 1 : m.Duration = CDbl(durata) : m.Begin = 0.0 : m.Fill = 3 : m.Additive = 0
  Mossa = m
End Function

' il passaggio da una diapositiva all'altra
Sub Cambio(quale As String, durata As Double, chi As String)
  On Error Resume Next
  Dim i, p, d : d = Doc()
  For i = 0 To d.DrawPages.Count - 1
    p = d.DrawPages.getByIndex(i)
    If chi = "tutte" Or EqualUnoObjects(p, d.CurrentController.CurrentPage) Then
      Select Case quale
        Case "dissolvi" : p.TransitionType = 37 : p.TransitionSubtype = 101
        Case "spingi" : p.TransitionType = 35 : p.TransitionSubtype = 100
        Case "scopri" : p.TransitionType = 1 : p.TransitionSubtype = 1
        Case "nero" : p.TransitionType = 37 : p.TransitionSubtype = 104 : p.TransitionFadeColor = 0
        Case Else : p.TransitionType = 0 : p.TransitionSubtype = 0
      End Select
      p.TransitionDirection = True : p.TransitionDuration = durata
    End If
  Next
End Sub

' ── vestire gli oggetti scelti ──
Sub Sfuma(a As Long, b As Long, angolo As Integer)
  On Error Resume Next
  Dim s, i, o, g : s = Doc().CurrentSelection
  g = CreateUnoStruct("com.sun.star.awt.Gradient") : g.Style = 0 : g.StartColor = a : g.EndColor = b : g.Angle = angolo * 10 : g.StartIntensity = 100 : g.EndIntensity = 100
  For i = 0 To s.Count - 1
    o = s.getByIndex(i) : o.FillStyle = 2 : o.FillGradient = g
  Next
End Sub

Sub Vesti(che As String, v As String)
  On Error Resume Next
  Dim s, i, o, q, g, k, n, u : s = Doc().CurrentSelection
  For i = 0 To s.Count - 1
    o = s.getByIndex(i)
    Select Case che
      Case "velo" : o.FillTransparence = CInt(v)
      Case "ombra"
        o.Shadow = (v <> "0")
        If v <> "0" Then o.ShadowColor = RGB(10,20,45) : o.ShadowTransparence = 72 : o.ShadowBlur = 500 * CInt(v) : o.ShadowXDistance = 0 : o.ShadowYDistance = 160 * CInt(v)
      Case "contorno"
        If v = "" Then o.LineStyle = 0 Else o.LineStyle = 1 : o.LineColor = CLng(v) : If o.LineWidth < 50 Then o.LineWidth = 80
      Case "spessore" : o.LineStyle = 1 : o.LineWidth = CLng(v)
      Case "angoli"
        g = CreateUnoStruct("com.sun.star.drawing.EnhancedCustomShapeAdjustmentValue") : g.Value = CLng(v) : g.State = 0
        o.CustomShapeGeometry = Array(PV("Type", IIf(v = "0", "rectangle", "round-rectangle")), PV("AdjustmentValues", Array(g)))
      Case "forma" : o.CustomShapeGeometry = Array(PV("Type", v))
      Case "spazio"
        o.CharKerning = CInt(v)
      Case "gira" : o.RotateAngle = ((360 - CLng(v)) Mod 360) * 100
    End Select
  Next
End Sub

' una foto dentro la forma scelta (già tagliata a misura), oppure al posto di un'altra foto con una sagoma nuova
Sub FotoIn(dove As String, sagoma_ As String, dice As String)
  On Error Resume Next
  Dim d, o, n, p, g : d = Doc() : If IsNull(d.CurrentSelection) Or IsEmpty(d.CurrentSelection) Then Exit Sub
  o = d.CurrentSelection.getByIndex(0)
  g = CreateUnoService("com.sun.star.graphic.GraphicProvider").queryGraphic(Array(PV("URL", ConvertToURL(dove))))
  If IsNull(g) Then Exit Sub
  If sagoma_ <> "" And o.supportsService("com.sun.star.drawing.GraphicObjectShape") Then
    If d.supportsService("com.sun.star.sheet.SpreadsheetDocument") Then p = d.CurrentController.ActiveSheet.DrawPage Else p = d.CurrentController.CurrentPage
    n = d.createInstance("com.sun.star.drawing.CustomShape") : p.add(n) : n.Size = o.Size : n.Position = o.Position : n.CustomShapeGeometry = Array(PV("Type", sagoma_)) : n.LineStyle = 0 : n.ZOrder = o.ZOrder : p.remove(o) : o = n
  ElseIf sagoma_ <> "" Then
    o.CustomShapeGeometry = Array(PV("Type", sagoma_))
  End If
  o.FillStyle = 4 : o.FillBitmap = g : o.FillBitmapMode = 1 : o.String = ""
  If dice <> "" Then o.Description = dice
  d.CurrentController.select(o)
End Sub

' la foto della forma scelta, in un file
Sub EstraiFoto(dove As String)
  On Error Resume Next
  Dim o, g : If IsNull(Doc().CurrentSelection) Or IsEmpty(Doc().CurrentSelection) Then Exit Sub
  o = Doc().CurrentSelection.getByIndex(0)
  If o.supportsService("com.sun.star.drawing.GraphicObjectShape") Then g = o.Graphic Else If o.FillStyle = 4 Then g = o.FillBitmap Else Exit Sub
  CreateUnoService("com.sun.star.graphic.GraphicProvider").storeGraphic(g, Array(PV("URL", ConvertToURL(dove)), PV("MimeType", "image/png")))
End Sub

' ── Scrivi: i pezzi di una rivista ──
Sub Blocco(quale As String, stile As String, parole As String)
  On Error Resume Next
  Dim d, c, k, st, t, a, b, l, q, s, pr, w, i, o, sty, col : d = Doc() : st = Pezzi(stile) : t = Pezzi(parole) : k = d.CurrentController.ViewCursor : c = k.Text.createTextCursorByRange(k)
  a = st(0) : b = st(1)
  Select Case quale
    Case "capolettera"
      q = CreateUnoStruct("com.sun.star.style.DropCapFormat") : q.Lines = 3 : q.Count = 1 : q.Distance = 250
      If c.DropCapFormat.Lines > 1 Then q.Lines = 1 : q.Count = 0
      c.gotoStartOfParagraph(False) : c.gotoEndOfParagraph(True) : c.DropCapFormat = q
    Case "col1", "col2", "col3"
      i = CInt(Right(quale, 1))
      If Not IsNull(k.TextSection) Then
        If Not IsEmpty(k.TextSection) Then
          If i = 1 Then k.TextSection.dispose() : Exit Sub
          col = k.TextSection.TextColumns : col.setColumnCount(i) : col.AutomaticDistance = 700 : k.TextSection.TextColumns = col : Exit Sub
        End If
      End If
      If i = 1 Then Exit Sub
      c = k.Text.createTextCursorByRange(d.CurrentSelection.getByIndex(0))
      If c.isCollapsed() Then c.gotoStartOfParagraph(False) : c.gotoEndOfParagraph(True)
      s = d.createInstance("com.sun.star.text.TextSection") : col = d.createInstance("com.sun.star.text.TextColumns") : col.setColumnCount(i) : col.AutomaticDistance = 700 : s.TextColumns = col
      c.Text.insertTextContent(c, s, True)
    Case "citazione"
      c = Paragrafo(k, t(0)) : Veste(c, a, 22, CLng(st(6)), True, 118) : c.ParaLeftMargin = 900 : c.ParaRightMargin = 900 : c.ParaTopMargin = 700 : c.ParaBottomMargin = 700
      l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = CLng(st(7)) : l.OuterLineWidth = 105 : l.LineWidth = 105 : c.LeftBorder = l : c.LeftBorderDistance = 500
    Case "numero"
      c = Paragrafo(k, "72%") : Veste(c, a, 72, CLng(st(6)), True, 90) : c.ParaTopMargin = 500 : c.ParaBottomMargin = 0
      c = Paragrafo(k, t(1)) : Veste(c, b, 11, CLng(st(5)), False, 130) : c.ParaBottomMargin = 600
    Case "riquadro"
      c = Paragrafo(k, t(2)) : Veste(c, a, 13, CLng(st(6)), True, 110) : Fascia(c, CLng(st(3)))
      c = Paragrafo(k, t(1)) : Veste(c, b, 11, CLng(st(4)), False, 135) : Fascia(c, CLng(st(3))) : c.ParaBottomMargin = 500
    Case "capitolo"
      c = Paragrafo(k, "01") : c.BreakType = 4 : Veste(c, a, 80, CLng(st(6)), True, 90) : c.ParaBottomMargin = 0
      c = Paragrafo(k, t(3)) : c.ParaStyleName = "Heading 1" : Veste(c, a, 34, CLng(st(4)), True, 95) : c.ParaBottomMargin = 300
      l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = CLng(st(7)) : l.OuterLineWidth = 80 : l.LineWidth = 80 : c.BottomBorder = l : c.BottomBorderDistance = 350
      c = Paragrafo(k, t(1)) : Veste(c, b, 14, CLng(st(5)), False, 135) : c.ParaTopMargin = 300 : c.ParaBottomMargin = 500
    Case "copertina"
      sty = d.StyleFamilies.getByName("PageStyles").getByName(k.PageStyleName) : w = sty.Width : i = sty.TopMargin
      d.Text.insertControlCharacter(d.Text.Start, 0, False) : d.Text.insertControlCharacter(d.Text.Start, 0, False)
      c = d.Text.createTextCursorByRange(d.Text.Start) : c.ParaStyleName = "Title" : c.BreakType = 0 : d.Text.insertString(c, IIf(st(9) = "1", UCase(t(3)), t(3)), False) : c.gotoStartOfParagraph(False) : c.gotoEndOfParagraph(True)
      Veste(c, a, IIf(st(9) = "1", 80, 54), RGB(255,255,255), True, 94) : c.ParaTopMargin = sty.Height * 0.65 - i : c.ParaBottomMargin = 500 : pr = c.End
      c.gotoNextParagraph(False) : c.ParaStyleName = "Subtitle" : c.BreakType = 0 : d.Text.insertString(c, t(1), False) : c.gotoStartOfParagraph(False) : c.gotoEndOfParagraph(True) : Veste(c, b, 14, RGB(205,215,232), False, 130) : c.ParaRightMargin = w * 0.25
      c.gotoNextParagraph(False) : c.BreakType = 4
      Foglio(d, pr, 0, 0, w, sty.Height, CLng(st(8)), "Fondo") : Foglio(d, pr, w * 0.36, 0, w * 0.64, sty.Height * 0.56, CLng(st(6)), "Foto") : Foglio(d, pr, sty.LeftMargin, sty.Height * 0.615, 1500, 180, IIf(st(7) = st(8), CLng(st(6)), CLng(st(7))), "Segno")
      k.gotoRange(d.Text.Start, False)
    Case "fascia"
      sty = d.StyleFamilies.getByName("PageStyles").getByName(k.PageStyleName) : c = Paragrafo(k, "") : c.ParaBottomMargin = 0
      o = Foglio(d, c, 0, 0, sty.Width, 8000, CLng(st(6)), "Foto") : o.VertOrientRelation = 0 : o.Surround = 0
    Case "filo"
      c = Paragrafo(k, "") : l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = CLng(st(6)) : l.OuterLineWidth = 53 : l.LineWidth = 53 : c.BottomBorder = l : c.ParaTopMargin = 200 : c.ParaBottomMargin = 500 : c.CharHeight = 4
  End Select
End Sub

' un paragrafo nuovo sotto a dove si sta scrivendo, e il cursore ci va dentro
Function Paragrafo(k, t)
  On Error Resume Next
  Dim c, x : x = k.Text : c = x.createTextCursorByRange(k) : c.gotoEndOfParagraph(False)
  c.gotoStartOfParagraph(True)
  If c.String <> "" Then
    c.collapseToEnd() : x.insertControlCharacter(c, 0, False)
  End If
  c.collapseToEnd() : c.ParaStyleName = "Text body" : c.setPropertyToDefault("LeftBorder") : c.setPropertyToDefault("BottomBorder") : c.setPropertyToDefault("ParaBackColor") : c.setPropertyToDefault("ParaLeftMargin") : c.setPropertyToDefault("ParaRightMargin") : c.setPropertyToDefault("ParaTopMargin")
  x.insertString(c, t, False) : c.gotoStartOfParagraph(False) : c.gotoEndOfParagraph(True) : k.gotoRange(c.End, False)
  Paragrafo = c
End Function

Sub Veste(c, font, corpo, colore, forte, interlinea)
  On Error Resume Next
  Dim l : l = CreateUnoStruct("com.sun.star.style.LineSpacing") : l.Mode = 0 : l.Height = interlinea
  c.CharFontName = font : c.CharHeight = corpo : c.CharColor = colore : c.CharWeight = IIf(forte, 150, 100) : c.ParaLineSpacing = l
End Sub

Sub Fascia(c, colore)
  On Error Resume Next
  Dim l : l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = colore : l.OuterLineWidth = 18 : l.LineWidth = 18
  c.ParaBackColor = colore : c.LeftBorder = l : c.RightBorder = l : c.TopBorder = l : c.BottomBorder = l : c.BorderDistance = 400 : c.ParaLeftMargin = 450 : c.ParaRightMargin = 450 : c.ParaIsConnectBorder = True
End Sub

' una sagoma attaccata alla pagina, dietro al testo
Function Foglio(d, c, x, y, w, h, colore, nome)
  On Error Resume Next
  Dim o : o = d.createInstance("com.sun.star.drawing.CustomShape") : o.Size = Dim2(w, h) : o.Position = Punto(x, y) : o.AnchorType = 4 : d.Text.insertTextContent(c, o, False)
  o.CustomShapeGeometry = Array(PV("Type", "rectangle")) : o.Size = Dim2(w, h) : o.HoriOrient = 0 : o.HoriOrientRelation = 7 : o.VertOrient = 0 : o.VertOrientRelation = 7 : o.HoriOrientPosition = CLng(x) : o.VertOrientPosition = CLng(y)
  Colora(o, colore) : o.FillStyle = 1 : o.FillColor = colore : o.LineStyle = 0 : o.Surround = 1 : o.Opaque = False : o.Name = nome
  Foglio = o
End Function

' ── Fogli: celle vestite come fa chi ci lavora ──
Sub StileCella(quale As String)
  On Error Resume Next
  Dim s, l, l0, b : s = Doc().CurrentSelection
  l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = RGB(223,232,243) : l.OuterLineWidth = 18 : l.LineWidth = 18
  l0 = CreateUnoStruct("com.sun.star.table.BorderLine2")
  s.CharFontName = "Manrope" : s.CharHeight = 11 : s.CharWeight = 100 : s.CharColor = RGB(19,26,38) : s.CellBackColor = -1 : s.TopBorder = l0 : s.BottomBorder = l
  Select Case quale
    Case "titolo" : s.CharFontName = "Space Grotesk" : s.CharHeight = 22 : s.CharWeight = 150 : s.CharColor = RGB(18,52,140) : s.BottomBorder = l0 : s.Rows.OptimalHeight = True
    Case "testa" : s.CharWeight = 150 : s.CharColor = RGB(255,255,255) : s.CellBackColor = RGB(18,52,140) : s.VertJustify = 2 : s.IsTextWrapped = True
    Case "scrivi" : s.CharColor = RGB(11,95,208) : s.CellBackColor = RGB(248,251,255)
    Case "totale" : s.CharWeight = 150 : s.CharColor = RGB(18,52,140) : s.CellBackColor = RGB(237,244,253) : b = CreateUnoStruct("com.sun.star.table.BorderLine2") : b.Color = RGB(31,124,240) : b.OuterLineWidth = 53 : b.LineWidth = 53 : s.TopBorder = b
    Case "altro" : s.CharColor = RGB(14,122,69)
    Case "nota" : s.CharColor = RGB(90,102,121) : s.CharHeight = 10 : s.BottomBorder = l0
    Case "chiave" : s.CharFontName = "Space Grotesk" : s.CharHeight = 20 : s.CharWeight = 150 : s.CharColor = RGB(18,52,140) : s.CellBackColor = RGB(237,244,253) : s.VertJustify = 2 : s.Rows.OptimalHeight = True
    Case "bene" : s.CharWeight = 150 : s.CharColor = RGB(14,122,69) : s.CellBackColor = RGB(228,245,236)
    Case "male" : s.CharWeight = 150 : s.CharColor = RGB(179,38,30) : s.CellBackColor = RGB(253,232,230)
  End Select
End Sub

' i numeri che si vedono: barrette, scala di colori, i più alti, sotto zero, doppioni
Sub Condiziona(tipo As String)
  On Error Resume Next
  Dim f, s, r, id, c, e, n, i, st, k, v
  s = Doc().CurrentSelection : f = Doc().CurrentController.ActiveSheet
  If s.supportsService("com.sun.star.sheet.SheetCell") Then     ' una cella sola: tutta la sua colonna di numeri
    k = Scelte() : i = s.CellAddress.Column - k.RangeAddress.StartColumn : s = k.getCellRangeByPosition(i, IIf(k.getCellByPosition(i, 0).Type = 2, 1, 0), i, k.Rows.Count - 1)
  End If
  r = Doc().createInstance("com.sun.star.sheet.SheetCellRanges") : r.addRangeAddress(s.RangeAddress, False)
  c = f.ConditionalFormats
  For Each e In c.getConditionalFormats()
    If r.queryIntersection(e.Range.getRangeAddresses()(0)).Count > 0 Then c.removeByID(e.ID)
  Next
  If tipo = "togli" Then Exit Sub
  st = Doc().StyleFamilies.getByName("CellStyles")
  For Each n In Array("Orbita bene", "Orbita male")
    If Not st.hasByName(n) Then
      v = Doc().createInstance("com.sun.star.style.CellStyle") : st.insertByName(n, v) : v.CharWeight = 150
      If n = "Orbita bene" Then v.CharColor = RGB(14,122,69) : v.CellBackColor = RGB(228,245,236) Else v.CharColor = RGB(179,38,30) : v.CellBackColor = RGB(253,232,230)
    End If
  Next
  id = c.createByRange(r)
  For Each e In c.getConditionalFormats()
    If e.ID = id Then
      Select Case tipo
        Case "barre"
          e.createEntry(2, 0) : n = e.getByIndex(0) : n.Color = RGB(169,205,251) : n.UseGradient = False : n.UseNegativeColor = True : n.NegativeColor = RGB(255,180,171)
          v = n.DataBarEntries : v(0).setType(3) : v(0).setFormula("0") : v(1).setType(2)
        Case "scala"
          e.createEntry(1, 0) : n = e.getByIndex(0) : v = n.ColorScaleEntries
          v(0).setColor(RGB(255,255,255)) : v(UBound(v)).setColor(RGB(31,124,240)) : If UBound(v) > 1 Then v(1).setColor(RGB(196,221,252))
        Case "alti", "bassi", "doppi", "zero"
          e.createEntry(0, 0) : n = e.getByIndex(0)
          n.Operator = Choose(1 + InStr("abdz", Left(tipo, 1)), 0, 11, 12, 17, 3) : n.Formula1 = IIf(tipo = "zero", "0", IIf(tipo = "doppi", "", "3")) : n.StyleName = IIf(tipo = "alti", "Orbita bene", "Orbita male")
      End Select
    End If
  Next
End Sub

Function Numeri(z)
  Numeri = z.computeFunction(com.sun.star.sheet.GeneralFunction.COUNTNUMS)
End Function

Function Pieni(z)
  Pieni = z.computeFunction(com.sun.star.sheet.GeneralFunction.COUNT)
End Function

' un formato generico diventa 1.234 (o 1.234,5); se la cella ne ha già uno suo resta quello
Function Cifre(d, fmt, dec)
  On Error Resume Next
  Dim l, k : Cifre = fmt : k = d.NumberFormats
  If fmt <> 0 And (k.getByKey(fmt).Type And 16) = 0 Then Exit Function
  If fmt <> 0 And k.getByKey(fmt).FormatString <> "General" And k.getByKey(fmt).FormatString <> "Standard" Then Exit Function
  l = Doc().StyleFamilies.getByName("CellStyles").getByName("Default").CharLocale
  Cifre = k.getFormatIndex(IIf(dec = 1, 4, 3), l)      ' con i separatori della lingua del foglio
End Function

' la riga dei totali in fondo alla tabella dove si sta
Sub Totali(parola As String)
  On Error Resume Next
  Dim s, a, f, i, r, z, p, c
  s = Scelte() : a = s.RangeAddress : f = Doc().CurrentController.ActiveSheet : r = a.EndRow + 1 : p = True
  If Left(LCase(f.getCellByPosition(a.StartColumn, a.EndRow).String), 4) = "tota" Then Exit Sub
  For i = a.StartColumn To a.EndColumn
    z = f.getCellRangeByPosition(i, a.StartRow + 1, i, a.EndRow) : c = f.getCellByPosition(i, r)
    If Numeri(z) = Pieni(z) And Numeri(z) > 0 And i > a.StartColumn Then
      c.Formula = "=SUM(" & Join(Split(Mid(z.AbsoluteName, InStr(z.AbsoluteName, ".") + 1), "$"), "") & ")" : c.NumberFormat = f.getCellByPosition(i, a.EndRow).NumberFormat
    ElseIf p Then
      c.String = parola : p = False
    End If
  Next
  Doc().CurrentController.select(f.getCellRangeByPosition(a.StartColumn, r, a.EndColumn, r)) : StileCella("totale")
End Sub

' il quadro d'insieme della tabella: un foglio nuovo, davanti, con i numeri chiave e il grafico, tutto legato ai dati
Sub Quadro(nome As String, parole As String)
  On Error Resume Next
  Dim d, s, a, f, q, i, j, t, z, zn, n, col, k, c, r, g, b, nm, usate, l
  d = Doc() : s = Scelte() : a = s.RangeAddress : f = d.CurrentController.ActiveSheet : t = Pezzi(parole)
  If a.EndRow - a.StartRow < 2 Then Exit Sub
  Dim v(20) As Integer : n = 0
  For i = a.StartColumn + 1 To a.EndColumn
    z = f.getCellRangeByPosition(i, a.StartRow + 1, i, a.EndRow)
    If Numeri(z) * 2 > a.EndRow - a.StartRow And n < 6 Then v(n) = i : n = n + 1
  Next
  If n = 0 Then Exit Sub
  l = a.EndRow : nm = LCase(f.getCellByPosition(a.StartColumn, l).String) : If Left(nm, 4) = "tota" Then l = l - 1
  nm = nome : i = 2
  Do While d.Sheets.hasByName(nm) : nm = nome & " " & i : i = i + 1 : Loop
  d.addActionLock() : d.Sheets.insertNewByName(nm, 0) : q = d.Sheets.getByName(nm)
  q.Columns.Width = 3600 : q.Columns.getByIndex(0).Width = 4400
  c = d.StyleFamilies.getByName("PageStyles")
  If Not c.hasByName("Orbita quadro") Then
    g = d.createInstance("com.sun.star.style.PageStyle") : c.insertByName("Orbita quadro", g)
    g.IsLandscape = True : g.Width = 29700 : g.Height = 21000 : g.HeaderIsOn = False : g.FooterIsOn = False : g.ScaleToPagesX = 1 : g.ScaleToPagesY = 1 : g.CenterHorizontally = True
  End If
  q.PageStyle = "Orbita quadro"
  zn = f.getCellRangeByPosition(a.StartColumn, a.StartRow + 1, a.StartColumn, l).AbsoluteName : z = f.getCellRangeByPosition(v(0), a.StartRow + 1, v(0), l).AbsoluteName : b = f.getCellByPosition(v(0), a.StartRow).String
  c = q.getCellByPosition(0, 0) : c.String = f.Name : c.CharFontName = "Space Grotesk" : c.CharHeight = 24 : c.CharWeight = 150 : c.CharColor = RGB(18,52,140) : q.Rows.getByIndex(0).Height = 1400
  Carta(q, 0, t(0), "=COUNTA(" & zn & ")", 0, True)
  Carta(q, 2, b & ", " & t(1), "=SUM(" & z & ")", Cifre(d, f.getCellByPosition(v(0), l).NumberFormat, 0), False)
  Carta(q, 4, "=""" & t(2) & ": ""&INDEX(" & zn & ";MATCH(MAX(" & z & ");" & z & ";0))", "=MAX(" & z & ")", Cifre(d, f.getCellByPosition(v(0), l).NumberFormat, 0), False)
  Carta(q, 6, "=""" & t(3) & ": ""&INDEX(" & zn & ";MATCH(MIN(" & z & ");" & z & ";0))", "=MIN(" & z & ")", Cifre(d, f.getCellByPosition(v(0), l).NumberFormat, 0), False)
  q.Rows.getByIndex(2).Height = 850 : q.Rows.getByIndex(3).Height = 1300
  r = 22
  For i = 0 To n : q.getCellByPosition(i, r).String = IIf(i = 0, "", f.getCellByPosition(v(IIf(i = 0, 0, i - 1)), a.StartRow).String) : Next
  k = Array(t(4), "SUM", t(5), "AVERAGE", t(2), "MAX", t(3), "MIN")
  For j = 0 To 3
    q.getCellByPosition(0, r + 1 + j).String = k(j * 2)
    For i = 0 To n - 1
      c = q.getCellByPosition(i + 1, r + 1 + j) : c.setFormula("=" & k(j * 2 + 1) & "(" & f.getCellRangeByPosition(v(i), a.StartRow + 1, v(i), l).AbsoluteName & ")") : c.NumberFormat = Cifre(d, f.getCellByPosition(v(i), l).NumberFormat, IIf(j = 1, 1, 0))
    Next
  Next
  d.CurrentController.select(q.getCellRangeByPosition(0, r, n, r)) : StileCella("testa") : d.CurrentController.select(q.getCellRangeByPosition(1, r + 1, n, r + 4)) : StileCella("altro") : d.CurrentController.select(q.getCellRangeByPosition(0, r + 1, 0, r + 4)) : StileCella("nota")
  q.Rows.getByIndex(r).Height = 850 : For i = r + 1 To r + 4 : q.Rows.getByIndex(i).Height = 700 : q.getCellRangeByPosition(0, i, n, i).VertJustify = 2 : Next : q.getCellRangeByPosition(1, r, n, r).HoriJustify = 3
  ' il grafico guarda i dati veri: al massimo le prime 14 righe
  g = CreateUnoStruct("com.sun.star.table.CellRangeAddress") : c = CreateUnoStruct("com.sun.star.table.CellRangeAddress")
  g.Sheet = a.Sheet + 1 : g.StartColumn = a.StartColumn : g.EndColumn = a.StartColumn : g.StartRow = a.StartRow : g.EndRow = IIf(l - a.StartRow > 14, a.StartRow + 14, l)
  c.Sheet = g.Sheet : c.StartColumn = v(0) : c.EndColumn = v(0) : c.StartRow = g.StartRow : c.EndRow = g.EndRow
  Disegna(q, Array(g, c), b, Punto(0, q.getCellByPosition(0, 5).Position.Y), Dim2(q.getCellByPosition(8, 0).Position.X, q.getCellByPosition(0, r - 1).Position.Y - q.getCellByPosition(0, 5).Position.Y))
  d.removeActionLock() : d.CurrentController.ActiveSheet = q : d.CurrentController.select(q.getCellByPosition(0, 0)) : d.CurrentController.ShowGrid = False
End Sub

Sub Carta(q, col, nome, formula, fmt, scura)
  On Error Resume Next
  Dim a, b, z, l, m : a = q.getCellRangeByPosition(col, 2, col + 1, 2) : b = q.getCellRangeByPosition(col, 3, col + 1, 3) : a.merge(True) : b.merge(True)
  a.getCellByPosition(0, 0).setFormula(nome) : b.getCellByPosition(0, 0).setFormula(formula) : If fmt <> 0 Then b.NumberFormat = fmt
  l = CreateUnoStruct("com.sun.star.table.BorderLine2") : l.Color = RGB(255,255,255) : l.OuterLineWidth = 105 : l.LineWidth = 105 : m = CreateUnoStruct("com.sun.star.table.BorderLine2") : m.Color = RGB(31,124,240) : m.OuterLineWidth = 53 : m.LineWidth = 53
  For Each z In Array(a, b)
    z.CellBackColor = IIf(scura, RGB(18,52,140), RGB(237,244,253)) : z.RightBorder = l : z.HoriJustify = 1 : z.ParaIndent = 300 : z.VertJustify = 2 : z.CharWeight = 150
  Next
  a.TopBorder = m : a.CharFontName = "Manrope" : a.CharHeight = 9 : a.CharColor = IIf(scura, RGB(191,208,245), RGB(90,102,121)) : a.ShrinkToFit = True
  b.CharFontName = "Space Grotesk" : b.CharHeight = 20 : b.CharColor = IIf(scura, RGB(255,255,255), RGB(18,52,140)) : b.ShrinkToFit = True
End Sub

Sub Disegna(q, dove, titolo, pos, dimm)
  On Error Resume Next
  Dim r, g, dia, asse : r = CreateUnoStruct("com.sun.star.awt.Rectangle") : r.X = pos.X : r.Y = pos.Y : r.Width = dimm.Width : r.Height = dimm.Height
  q.Charts.addNewByName("Quadro", r, dove, True, True) : g = q.Charts.getByName("Quadro").EmbeddedObject : g.lockControllers()
  g.Diagram = g.createInstance("com.sun.star.chart.BarDiagram") : dia = g.Diagram : g.HasLegend = False : g.HasMainTitle = True : g.Title.String = titolo
  g.Title.CharFontName = "Space Grotesk" : g.Title.CharHeight = 13 : g.Title.CharWeight = 150 : g.Title.CharColor = RGB(18,52,140)
  g.Area.LineStyle = 0 : g.Area.FillStyle = 1 : g.Area.FillColor = RGB(255,255,255) : dia.Wall.FillStyle = 0 : dia.Wall.LineStyle = 0 : dia.YMainGrid.LineColor = RGB(223,232,243)
  For Each asse In Array(dia.XAxis, dia.YAxis) : asse.CharFontName = "Manrope" : asse.CharHeight = 10 : asse.CharColor = RGB(75,86,104) : asse.LineColor = RGB(223,232,243) : Next
  dia.YAxis.LinkNumberFormatToSource = False : dia.YAxis.NumberFormat = Cifre(g, 0, 0) : dia.YAxis.LineStyle = 0 : dia.XAxis.GapWidth = 45 : dia.YAxis.GapWidth = 45 : dia.getDataRowProperties(0).FillColor = RGB(31,124,240) : dia.getDataRowProperties(0).LineStyle = 0
  g.unlockControllers()
End Sub
