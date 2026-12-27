' Le macro di Orbita: quello che LibreOffice farebbe solo passando dalle sue finestre.
' Ognuna comincia con On Error Resume Next: un errore qui dentro chiuderebbe tutta l'app.
Option Explicit

' ── da qui entrano tutte: nome e argomenti stanno in un file, uno per riga (passati nell'indirizzo si perdono accenti e spazi) ──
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
  Dim d, i, j, k, p, o, f, st, n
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
  For i = 0 To d.DrawPages.Count - 1
    p = d.DrawPages.getByIndex(i)
    p.IsBackgroundVisible = True : If Not IsNull(p.Background) Then p.Background = Campitura(a, b, angolo)
    For j = 0 To p.Count - 1
      o = p.getByIndex(j)
      If o.supportsService("com.sun.star.presentation.TitleTextShape") Then
        o.CharFontName = titoli : o.CharColor = c1 : o.CharWeight = 150
      ElseIf o.supportsService("com.sun.star.presentation.OutlinerShape") Or o.supportsService("com.sun.star.presentation.SubtitleShape") Or o.supportsService("com.sun.star.drawing.TextShape") Then
        o.CharFontName = testo : o.CharColor = c2
      End If
    Next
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
