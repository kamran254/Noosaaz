program Project1;

uses
  Forms,
  ShamsiDate in 'ShamsiDate.pas',
  Customers in 'Customers.pas',
  IranSystem in 'IranSystem.pas',
  Clean in 'Clean.pas',
  Legacy1256 in 'Legacy1256.pas';

{$R *.res}

begin
  Application.Initialize;
  Application.BiDiMode := bdRightToLeft;
  Application.Run;
end.
