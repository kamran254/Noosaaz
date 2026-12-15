unit Customers;

{ Customer search with the classic Arabic/Persian letter problems.
  Expected findings: CHR001, CHR002, ENC002, STR001, CMP001, SQL001. }

interface

uses Classes, SysUtils, ADODB;

function NormalizeName(const Name: AnsiString): AnsiString;
function FindCustomer(Query: TADOQuery; const Name: string): Boolean;
function ShortName(const FullName: AnsiString): AnsiString;

implementation

const
  DefaultCity = 'كرج';
  CompanyName = 'شركت نرم افزاري';
  ZWNJ = #8204;

function NormalizeName(const Name: AnsiString): AnsiString;
begin
  Result := StringReplace(Name, #1610, #1740, [rfReplaceAll]);
  Result := StringReplace(Result, Chr(1603), Chr(1705), [rfReplaceAll]);
end;

function FindCustomer(Query: TADOQuery; const Name: string): Boolean;
begin
  Query.SQL.Text :=
    'SELECT * FROM Customers WHERE Name COLLATE Arabic_CI_AS = :Name ' +
    'ORDER BY Name';
  Query.Parameters.ParamByName('Name').Value := Name;
  Query.Open;
  Result := not Query.IsEmpty;
end;

function ShortName(const FullName: AnsiString): AnsiString;
var
  P: Integer;
begin
  P := Pos(' ', FullName);
  if P > 0 then
    Result := Copy(FullName, 1, P - 1)
  else
    Result := FullName;
  if AnsiCompareText(Result, 'آقای') = 0 then
    Result := FullName;
end;

end.
