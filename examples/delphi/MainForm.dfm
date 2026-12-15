object frmMain: TfrmMain
  Left = 0
  Top = 0
  BiDiMode = bdRightToLeft
  Caption = #1601#1585#1605' '#1575#1589#1604#1740
  Font.Charset = ARABIC_CHARSET
  Font.Name = 'Tahoma'
  ParentBiDiMode = False
  object lblCity: TLabel
    Caption = #1588#1607#1585' '#1705#1585#1580
  end
  object lblCompany: TLabel
    Caption = #1588#1585#1603#1578' '#1606#1605#1608#1606#1607
  end
  object lstCustomers: TListBox
    Sorted = True
  end
  object qryReport: TADOQuery
    SQL.Strings = (
      'SELECT Name FROM Customers'
      'ORDER BY Name COLLATE Persian_100_CI_AI')
  end
end
