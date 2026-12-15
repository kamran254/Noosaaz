# Contributing to Nowsaz

Thank you for helping. Issues and pull requests are welcome in English or
Persian.

## Ways to help

- **Real Delphi samples.** Anonymized snippets from real Persian software are
  the most valuable contribution: they show which risks actually occur.
- **False positives and negatives.** Use the "Rule proposal / false positive"
  issue form and include the smallest snippet that shows the problem.
- **New rules.** Open an issue first so the rule's ID, severity and scope can be
  agreed before code is written.

## Development setup

```bash
git clone https://github.com/kamran254/Noosaaz
cd Noosaaz
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pre-commit install   # optional: pip install pre-commit first
```

## Quality bar

Every pull request must pass, and CI enforces:

```bash
ruff check .          # lint, with every ruff rule enabled
ruff format --check . # formatting
mypy                  # strict type checking of src and tests
pytest                # tests, with a 95% branch-coverage floor
```

CI runs the tests on Linux, Windows and macOS with Python 3.12 and 3.13.

## Conventions

- **Rules.** A rule lives in `src/nowsaz/analyzer/rules.py`: a `check_<id>`
  function plus its entry in `RULES`. Every rule needs positive and negative
  tests in `tests/test_rules.py`, a sample in `examples/delphi/`, and a section
  in `docs/rules.md`.
- **Rule IDs are permanent.** Never reuse or renumber an ID; retire it instead.
- **Fixtures are byte-exact.** Files in `examples/` keep their original encoding
  and line endings (see `.gitattributes`). Do not re-save them in an editor
  that converts encodings.
- **No runtime dependencies** in the analyzer without prior discussion.
- **Changelog.** Add user-visible changes to `CHANGELOG.md` under "Unreleased".
- **Commits.** Small, focused commits with messages in the imperative mood.

## License

By contributing you agree that your contributions are licensed under the
[Apache License 2.0](LICENSE).
