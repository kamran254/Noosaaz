unit Clean;

{ A unit with no Persian-specific risk. Expected findings: none. }

interface

function Add(A, B: Integer): Integer;
function Greeting(const Name: string): string;

implementation

function Add(A, B: Integer): Integer;
begin
  Result := A + B;
end;

function Greeting(const Name: string): string;
begin
  Result := 'Hello, ' + Name + '!';
end;

end.
