unit ShamsiDate;

{ Hand-written Shamsi (Jalali) calendar helpers, the kind found in most
  Iranian business software from the 2000s.
  Expected findings: DATE001, DATE002, NUM001. }

interface

function MiladiToShamsi(Year, Month, Day: Integer): string;
function IsKabise(ShamsiYear: Integer): Boolean;
function ToPersianDigits(const S: string): string;
function ShamsiMonthName(Month: Integer): string;

implementation

uses SysUtils;

const
  MonthNames: array[1..12] of string = (
    'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
    'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند');

function IsKabise(ShamsiYear: Integer): Boolean;
begin
  // 33-year cycle approximation; wrong for some years.
  Result := (ShamsiYear mod 33) in [1, 5, 9, 13, 17, 22, 26, 30];
end;

function MiladiToShamsi(Year, Month, Day: Integer): string;
var
  DayOfYear, SYear: Integer;
begin
  DayOfYear := Trunc(EncodeDate(Year, Month, Day) - EncodeDate(Year, 1, 1)) + 1;
  if (Year mod 4 = 0) and (DayOfYear > 79) then
    Dec(DayOfYear);
  SYear := Year - 621;
  Result := IntToStr(SYear) + '/' + IntToStr(Month) + '/' + IntToStr(Day);
end;

function ToPersianDigits(const S: string): string;
var
  I: Integer;
begin
  Result := S;
  for I := 1 to Length(Result) do
    if CharInSet(Result[I], ['0'..'9']) then
      Result[I] := Chr(Ord(Result[I]) + 1728);
end;

function ShamsiMonthName(Month: Integer): string;
begin
  if (Month < 1) or (Month > 12) then
    Result := '۰'
  else
    Result := MonthNames[Month];
end;

end.
