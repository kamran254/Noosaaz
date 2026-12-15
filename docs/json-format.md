# JSON report format

`nowsaz scan --json` prints one JSON object, UTF-8 encoded:

```json
{
  "schema_version": 1,
  "tool": "nowsaz",
  "version": "0.1.0",
  "root": "path/as/given",
  "files_scanned": 7,
  "skipped": [{"path": "Old.dfm", "reason": "binary DFM; convert it to text with Delphi's convert.exe"}],
  "summary": {"high": 30, "medium": 17, "low": 4, "total": 51},
  "findings": [
    {
      "path": "Customers.pas",
      "line": 17,
      "rule": "CHR001",
      "severity": "high",
      "message": "Arabic Kaf 'ك' (U+0643) in string; Persian uses ی and ک",
      "title_fa": "«ي» یا «ك» عربی در رشته‌ها",
      "snippet": "DefaultCity = 'كرج';"
    }
  ]
}
```

- `path` is relative to the scanned folder, with `/` separators.
- `line` is 1-based.
- `severity` is `low`, `medium` or `high`.
- `findings` are sorted by path, line and rule.
- `summary` counts the findings after `--min-severity` is applied.

## Compatibility

`schema_version` changes only on a breaking change (a field removed, renamed or
given a different meaning). New fields may be added within a version, so
consumers should ignore fields they do not know.
