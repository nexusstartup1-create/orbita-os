
' ── solo per strumenti/modelli.py: costruisce un modello da un elenco di istruzioni, una per riga, pezzi separati da tabulazioni ──
Function Geometria(quale)
  Dim v(0) As New com.sun.star.beans.PropertyValue
  v(0).Name = "Type" : v(0).Value = "" & quale : Geometria = v()
End Function

Sub Costruisci(dove As String)
  On Error Goto Male
  Dim f, r, a, d, t, cur, k, o, i, j, n, z, sz, pt, righe, b, par, prima, fog, g, rg, m, q, w, pag, seg
  d = Doc() : prima = True
  f = CreateUnoService("com.sun.star.io.TextInputStream") : f.setInputStream(CreateUnoService("com.sun.star.ucb.SimpleFileAccess").openFileRead(ConvertToURL(dove))) : f.setEncoding("UTF-8")
  Do While Not f.isEOF()
    r = f.readLine() : a = Split(r & Chr(9) & Chr(9) & Chr(9) & Chr(9) & Chr(9) & Chr(9) & Chr(9) & Chr(9) & Chr(9), Chr(9))
    Select Case a(0)
      ' Scrivi
      Case "p"
        t = d.Text : cur = t.createTextCursorByRange(t.End)
        If Not prima Then t.insertControlCharacter(cur, 0, False)
        prima = False
        cur = t.createTextCursorByRange(t.End) : cur.gotoStartOfParagraph(False) : cur.gotoEndOfParagraph(True) : cur.setAllPropertiesToDefault()
        cur.BreakType = 0 : cur.ParaStyleName = a(1) : t.insertString(t.End, Join(Split(a(2), "|"), Chr(10)), False)
        cur = t.createTextCursorByRange(t.End) : cur.gotoStartOfParagraph(True)
      Case "set" : cur.setPropertyValue(a(1), IIf(a(2) = "n", Val(a(3)), a(3)))
      Case "corto" : cur.setPropertyValue(a(1), CInt(a(2)))
      Case "lungo" : cur.setPropertyValue(a(1), CLng(a(2)))
      Case "salto" : cur.BreakType = 4
      Case "tab"      ' colonne, righe, celle separate da |, larghezze relative, "bella" o "nuda"
        t = d.Text : t.insertControlCharacter(t.End, 0, False)
        cur = t.createTextCursorByRange(t.End) : cur.setAllPropertiesToDefault() : cur.ParaStyleName = "Text body"
        o = d.createInstance("com.sun.star.text.TextTable") : o.initialize(CInt(a(2)), CInt(a(1))) : t.insertTextContent(t.End, o, False)
        k = Split(a(3), "|") : n = o.CellNames
        For i = 0 To UBound(n)
          If i <= UBound(k) Then
            o.getCellByName(n(i)).String = Join(Split(k(i), "~"), Chr(13))
          End If
        Next
        If a(4) <> "" Then
          k = Split(a(4), ",") : seg = o.TableColumnSeparators : z = 0
          For i = 0 To UBound(seg) : z = z + CLng(k(i)) : seg(i).Position = z * 100 : Next
          o.TableColumnSeparators = seg
        End If
        b = o.TableBorder2 : m = CreateUnoStruct("com.sun.star.table.BorderLine2")
        If a(5) = "bella" Then m.Color = RGB(208,219,233) : m.OuterLineWidth = 18 : m.LineWidth = 18
        b.TopLine = m : b.BottomLine = m : b.LeftLine = m : b.RightLine = m : b.HorizontalLine = m : b.VerticalLine = m : b.Distance = IIf(a(5) = "bella", 180, 60)
        b.IsTopLineValid = True : b.IsBottomLineValid = True : b.IsLeftLineValid = True : b.IsRightLineValid = True : b.IsHorizontalLineValid = True : b.IsVerticalLineValid = True : b.IsDistanceValid = True
        o.TableBorder2 = b
        If a(5) = "bella" Then
          For i = 0 To CInt(a(1)) - 1 : o.getCellByName(n(i)).BackColor = RGB(237,244,253) : z = o.getCellByName(n(i)).createTextCursor() : z.gotoEnd(True) : z.CharWeight = 150 : Next
        End If
      Case "cella"    ' stile e colore di una cella della tabella appena messa: nome, proprietà, valore
        z = o.getCellByName(a(1)) : If a(2) = "BackColor" Then z.BackColor = CLng(a(3)) Else z = z.createTextCursor() : z.gotoStart(False) : z.gotoEnd(True) : z.setPropertyValue(a(2), IIf(IsNumeric(a(3)), Val(a(3)), a(3)))
      ' Fogli
      Case "foglio" : fog = d.Sheets.getByIndex(0) : fog.Name = a(1)
      Case "v" : fog.getCellRangeByName(a(1)).String = a(2)
      Case "n" : fog.getCellRangeByName(a(1)).Value = Val(a(2))
      Case "f" : fog.getCellRangeByName(a(1)).FormulaLocal = "" : fog.getCellRangeByName(a(1)).Formula = a(2)
      Case "num"
        z = CreateUnoStruct("com.sun.star.lang.Locale") : z.Language = a(3) : z.Country = IIf(a(3) = "it", "IT", "US") : n = d.NumberFormats.queryKey(a(2), z, False) : If n = -1 Then n = d.NumberFormats.addNew(a(2), z)
        fog.getCellRangeByName(a(1)).NumberFormat = n
      Case "sfondo" : fog.getCellRangeByName(a(1)).CellBackColor = CLng(a(2))
      Case "car" : z = fog.getCellRangeByName(a(1)) : z.CharFontName = a(2) : z.CharHeight = Val(a(3)) : z.CharColor = CLng(a(4)) : z.CharWeight = Val(a(5))
      Case "all" : z = fog.getCellRangeByName(a(1)) : z.HoriJustify = CInt(a(2)) : z.VertJustify = 2
      Case "largo" : fog.Columns.getByName(a(1)).Width = CLng(a(2))
      Case "alto" : rg = fog.getCellRangeByName(a(1)).Rows : rg.OptimalHeight = False : rg.Height = CLng(a(2))
      Case "unisci" : fog.getCellRangeByName(a(1)).merge(True)
      Case "riga" : m = CreateUnoStruct("com.sun.star.table.BorderLine2") : m.Color = CLng(a(2)) : m.OuterLineWidth = 18 : m.LineWidth = 18 : z = fog.getCellRangeByName(a(1)) : b = z.TableBorder2 : b.HorizontalLine = m : b.IsHorizontalLineValid = True : b.BottomLine = m : b.IsBottomLineValid = True : z.TableBorder2 = b
      Case "acapo" : fog.getCellRangeByName(a(1)).IsTextWrapped = True
      Case "margine" : z = fog.getCellRangeByName(a(1)) : z.ParaIndent = CInt(a(2))
      Case "scegli" : d.CurrentController.select(fog.getCellRangeByName(a(1)))
      Case "grafico" : Grafico(a(1), a(2)) : z = fog.DrawPage.getByIndex(fog.DrawPage.Count - 1) : pt = CreateUnoStruct("com.sun.star.awt.Point") : pt.X = CLng(a(3)) : pt.Y = CLng(a(4)) : z.Position = pt : sz = CreateUnoStruct("com.sun.star.awt.Size") : sz.Width = CLng(a(5)) : sz.Height = CLng(a(6)) : z.Size = sz
      Case "vista" : d.CurrentController.ShowGrid = (a(1) = "1") : d.CurrentController.select(fog.getCellRangeByName(a(2)))
      ' Presenta
      Case "dia" : If a(2) = "" Then d.DrawPages.insertNewByIndex(d.DrawPages.Count - 1)
        pag = d.DrawPages.getByIndex(d.DrawPages.Count - 1) : pag.Layout = CInt(a(1)) : j = 0
      Case "scrivi" : z = pag.getByIndex(j) : z.IsEmptyPresentationObject = False : z.String = Join(Split(a(1), "|"), Chr(13)) : j = j + 1
      Case "posto" : z = pag.getByIndex(CInt(a(1))) : pt = CreateUnoStruct("com.sun.star.awt.Point") : pt.X = CLng(a(2)) : pt.Y = CLng(a(3)) : z.Position = pt : sz = CreateUnoStruct("com.sun.star.awt.Size") : sz.Width = CLng(a(4)) : sz.Height = CLng(a(5)) : z.Size = sz
        If a(6) <> "" Then z.ParaAdjust = CInt(a(6))
        If a(7) <> "" Then z.CharHeight = Val(a(7))
        If a(8) <> "" Then z.TextVerticalAdjust = CInt(a(8))
      Case "forma"   ' quale x y w h colore testo colore-testo corpo
        o = d.createInstance("com.sun.star.drawing.CustomShape") : pag.add(o)
        sz = CreateUnoStruct("com.sun.star.awt.Size") : sz.Width = CLng(a(4)) : sz.Height = CLng(a(5)) : o.Size = sz : pt = CreateUnoStruct("com.sun.star.awt.Point") : pt.X = CLng(a(2)) : pt.Y = CLng(a(3)) : o.Position = pt
        o.CustomShapeGeometry = Geometria(a(1))
        o.TextAutoGrowHeight = False : o.TextVerticalAdjust = 1 : Colora(o, a(6)) : o.LineStyle = 0
        If a(7) <> "" Then o.String = Join(Split(a(7), "|"), Chr(13)) : o.CharFontName = "Manrope" : o.CharColor = CLng(a(8)) : o.CharHeight = Val(a(9)) : o.TextWordWrap = True : o.CharWeight = 150
      Case "prima" : d.CurrentController.setCurrentPage(d.DrawPages.getByIndex(0))
    End Select
  Loop
  f.closeInput()
  Exit Sub
Male:
  Open "/tmp/male" For Append As #9 : Print #9, Error$ & " (" & Erl & "): " & r : Close #9
  Resume Next
End Sub
