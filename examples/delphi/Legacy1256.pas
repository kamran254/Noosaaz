unit Legacy1256;

{ Saved in Windows-1256, as Delphi 7 does on a Persian Windows.
  Expected findings: ENC001, CHR001, DATE001. }

interface

function TodayShamsiCaption: string;

implementation

function TodayShamsiCaption: string;
begin
  Result := ' «—ÌŒ «„—Ê“';
end;

end.
