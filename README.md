# Nowsaz (نوساز)

[![CI](https://github.com/kamran254/Noosaaz/actions/workflows/ci.yml/badge.svg)](https://github.com/kamran254/Noosaaz/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

**Nowsaz finds the Persian-specific risks in legacy Delphi code before you
migrate it**, and will go on to migrate that code with AI and prove, with
characterization tests, that its Persian behavior did not change.

[فارسی](README.fa.md)

## Why

Thousands of Iranian businesses still run software written 10–20 years ago in
Delphi, VB6 or Access. Migrating it is risky, and most of the risk is Persian:

- **Legacy encodings.** Windows-1256 and Iran System text gets corrupted on the
  way to UTF-8.
- **Shamsi dates.** Hand-written calendar conversions and leap-year logic often
  hide bugs that the new code must reproduce, or knowingly fix.
- **Arabic vs. Persian letters.** «ي/ی» and «ك/ک» look the same and break
  search, comparison and sorting.
- **Digits and right-to-left layout.** Persian digits, digit-conversion loops,
  and RTL forms and reports.

General-purpose migration tools know nothing about this layer. Nowsaz does.

## Status

Phase 1 of 4: the **risk analyzer** is usable today. Migration and the Persian
evaluation benchmark come next; see the [roadmap](docs/roadmap.md).

## Install

```bash
pip install git+https://github.com/kamran254/Noosaaz
```

Python 3.12 or newer. The analyzer has no runtime dependencies.

## Usage

```console
$ nowsaz scan path/to/delphi-project
Customers.pas:17: HIGH   CHR001  Arabic Kaf 'ك' (U+0643) in string; Persian uses ی and ک
    DefaultCity = 'كرج';
Customers.pas:30: MEDIUM SQL001  Arabic/Persian SQL collation: Arabic_CI_AS
    'SELECT * FROM Customers WHERE Name COLLATE Arabic_CI_AS = :Name ' +
...
Scanned 7 file(s): 51 finding(s) (high: 30, medium: 17, low: 4)
```

It reads every `.pas`, `.dpr` and `.dfm` file under the folder, whatever its
encoding (UTF-8, UTF-16 or Windows-1256).

| Option | Meaning |
| --- | --- |
| `--json` | Machine-readable report ([format](docs/json-format.md)) |
| `--lang fa` | Persian rule titles in the text report |
| `--min-severity {low,medium,high}` | Hide findings below this severity |
| `--fail-on {low,medium,high,never}` | Exit with status 1 if a finding at or above this severity exists (for CI) |

`nowsaz rules` lists every rule. Exit status is 0 on success, 1 when
`--fail-on` trips, and 2 on a usage error or a missing path.

## Rules

| ID | Finds | Severity |
| --- | --- | --- |
| ENC001 | File is not UTF-8 (read as Windows-1256) | high |
| ENC002 | Reference to a legacy code page: `1256`, `CP_ACP`, `AnsiString`, `SetCodePage` | medium |
| ENC003 | Iran System conversion table or function | high |
| CHR001 | Arabic «ي» or «ك» in strings | high |
| CHR002 | Persian/Arabic character built from `#NNNN` or `Chr()` | medium |
| DATE001 | Shamsi date function or variable (`Shamsi`, `Jalali`, `MiladiTo…`) | high |
| DATE002 | Leap-year logic (`mod 33`, `mod 4` near dates) or Shamsi month names | high |
| NUM001 | Persian/Arabic digits or digit-conversion code | medium |
| STR001 | `Length`/`Copy`/`Pos` on `AnsiString` in a file with Persian text | medium |
| CMP001 | Text comparison or sorting (`CompareStr`, `AnsiCompareText`) | low |
| RTL001 | `BiDiMode` / `bdRightToLeft` settings | low |
| SQL001 | Arabic or Persian SQL collation (`Arabic_CI_AS`, `Persian_100_…`) | medium |

Each rule, with examples and known limits, is described in
[docs/rules.md](docs/rules.md).

## Contributing

Contributions are welcome, especially real-world Delphi samples (anonymized)
and reports of false positives. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.
This project follows the [Code of Conduct](CODE_OF_CONDUCT.md); report security
issues as described in [SECURITY.md](SECURITY.md).

## License

[Apache License 2.0](LICENSE).
