unit IranSystem;

{ Converts text between Windows-1256 and the Iran System DOS encoding,
  used to exchange files with old DOS accounting programs.
  Expected findings: ENC002, ENC003. }

interface

function IranSystemToWin(const S: AnsiString): AnsiString;

implementation

uses Windows;

const
  IrSysTable: array[$80..$FF] of Byte = (
    $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $A1, $DC, $BF, $C1, $C2, $C3,
    $C4, $C7, $C8, $C9, $CA, $CB, $CC, $CD, $CE, $CF, $D0, $D1, $D2, $D3, $D4, $D5,
    $D6, $D7, $D8, $D9, $DA, $DB, $DD, $DE, $DF, $E1, $E3, $E4, $E5, $E6, $E7, $E8,
    $ED, $EC, $90, $8D, $8E, $98, $81, $8A, $20, $20, $20, $20, $20, $20, $20, $20,
    $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20,
    $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20,
    $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20,
    $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20);

function IranSystemToWin(const S: AnsiString): AnsiString;
var
  I: Integer;
begin
  Result := S;
  SetCodePage(RawByteString(Result), 1256, False);
  for I := 1 to Length(Result) do
    if Ord(Result[I]) >= $80 then
      Result[I] := AnsiChar(IrSysTable[Ord(Result[I])]);
end;

end.
