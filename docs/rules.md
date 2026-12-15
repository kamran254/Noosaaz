# Rules

Every rule reports at most one finding per line. Rules look at the lexer's
split of the file: **code** (with strings and comments blanked out),
**strings** (decoded, with `#NNNN` codes resolved) and **comments**. Compiler
directives such as `{$CODEPAGE 1256}` count as code.

Severity is about migration risk: **high** means Persian behavior is very
likely to change unless someone acts; **medium** means it may change; **low**
means a reviewer should look.

## Encoding

### ENC001: file is not UTF-8 (high)

The file's bytes are not valid UTF-8, so it was decoded as Windows-1256, the
ANSI code page of Persian Windows. The finding points at the first non-ASCII
line. Convert the file to UTF-8 before migrating, and check that the text
survived.

*Limit:* a file in another single-byte code page, or in Iran System, is also
decoded as Windows-1256; its text will look wrong in the report.

### ENC002: legacy code page reference (medium)

Code mentions `1256`, `CP1256`, `CP_ACP`, `ARABIC_CHARSET`, `AnsiString` or
`SetCodePage`, or a string names `windows-1256` / `cp1256`. Code like this
assumes one byte per character in a specific code page.

```pascal
S := AnsiString(Edit1.Text);
SetCodePage(RawByteString(S), 1256, False);
```

### ENC003: Iran System conversion (high)

An identifier contains `IranSystem`, `Iran_Sys` or `IrSys`, or a string or
comment mentions "Iran System" / «ایران سیستم». Iran System is a DOS-era
Persian encoding with contextual letter forms; its conversion tables almost
always need a dedicated test set.

## Characters

### CHR001: Arabic Yeh or Kaf in strings (high)

A string contains Arabic «ي» (U+064A) or «ك» (U+0643) instead of Persian «ی»
(U+06CC) or «ک» (U+06A9). Data typed on Arabic keyboard layouts mixes the two,
and search, comparison and sorting then disagree.

```pascal
CompanyName = 'شركت نرم افزاري';   // CHR001
```

### CHR002: character built from its code (medium)

A Persian/Arabic character, or ZWNJ/ZWJ, is built from `#NNNN`, `#$HHHH`,
`Chr()`, `Char()` or `WideChar()`. Such code usually normalizes letters by hand
and must behave identically after migration. Off in `.dfm` files, where `#NNNN`
is simply how the form format stores non-ASCII text.

```pascal
Result := StringReplace(Name, #1610, #1740, [rfReplaceAll]);   // CHR002
```

## Dates

### DATE001: Shamsi date function or variable (high)

An identifier contains `Shamsi`, `Jalali`, `Miladi`, `Hijri`, `Khorshidi`,
`PersianDate` or `SolarDate`. Hand-written calendar code is the most common
source of hidden bugs; the migrated code must reproduce its results, or the
team must decide to fix them knowingly.

### DATE002: leap-year logic or month names (high)

Code with `mod 33` (the Shamsi 33-year cycle), `mod 4` within two lines of a
date-related word, identifiers such as `IsKabise`, Finglish month names
(`Farvardin`, `Esfand`), or strings with Persian month names. The three month
names that are also everyday words (تیر، مهر، دی) count only when at least two
appear together.

## Numbers

### NUM001: Persian or Arabic-Indic digits (medium)

A string contains Persian (۰–۹) or Arabic-Indic (٠–٩) digits, or code uses a
digit-conversion constant such as `1776` (U+06F0, Persian zero) or `1632`
(U+0660). Digit conversion must round-trip exactly.

## Strings

### STR001: byte-based string function on AnsiString (medium)

In a file that contains Persian text, `Length`, `Copy`, `Pos`, `Delete`,
`Insert`, `LeftStr`, `RightStr` or `MidStr` is called on a variable declared
`AnsiString`. These count bytes. In Windows-1256 one byte is one letter, so
the code works today, but positions and lengths change as soon as the text is
UTF-8 or UTF-16.

*Limit:* only variables declared in the same file are tracked.

### CMP001: text comparison or sorting (low)

`CompareStr`, `CompareText`, `SameText`, `AnsiCompare…`, `StrComp`,
`Sorted := True` or `.Sort`. The order of Persian text depends on collation and
on the «ي/ی» issue above; migrated code may sort differently.

## Layout and data

### RTL001: right-to-left settings (low)

`BiDiMode` or `bdRightToLeft…` in code or forms. The new UI must reproduce the
right-to-left layout.

### SQL001: Arabic or Persian SQL collation (medium)

A string (typically SQL) contains a collation such as `Arabic_CI_AS` or
`Persian_100_CI_AI`. Moving the database or changing the collation changes how
Persian text is compared and sorted.
