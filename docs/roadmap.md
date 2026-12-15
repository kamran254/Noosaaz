# Roadmap

| Phase | Deliverable | Status |
| --- | --- | --- |
| 1 | **Risk analyzer** for Delphi: `nowsaz scan` with the 12 rules in [rules.md](rules.md) | In progress |
| 2 | **Persian evaluation benchmark** (`persian_eval`): edge cases for encodings, Shamsi leap years, «ي/ی», digits; old and new code run on the same inputs and their outputs compared | Planned |
| 3 | **Migrator**: split Delphi units into functions with tree-sitter and translate each with Claude, pointing the model at the risks phase 1 found | Planned |
| 4 | **Web interface** (FastAPI) and paid risk reports | Planned |

Phases 2 and 3 depend on each other: without the benchmark there is no way to
prove a migration is correct.

## Phase 1 is done when

- the tests pass on every supported platform (CI enforces this), and
- a scan of a real open-source Delphi project gives a report whose findings
  are mostly right on manual review.

## Open questions

- Migration target: Python or C#?
- Which real project should be the first test case?
