# Maintenance checks

Every scheduled maintenance run answers each check yes or no and writes the answers to `docs/maintenance_log.md`. A run that cannot answer yes to all of them commits nothing and reports why.

| # | Check | How |
| :-: | --- | --- |
| 1 | All tests pass on Python 3.14 | `uv run pytest` |
| 2 | Lint is clean | `uv run ruff check src tests` |
| 3 | Every dataset used has a complete catalogue entry with a licence | `atlas.catalog.load()` |
| 4 | Every new download has a provenance record (URL, SHA-256, licence, date) | file beside the download |
| 5 | A changed source format fails loudly instead of being guessed | parser tests |
| 6 | The pages in `web/` are the ones the tables give, in both languages | `uv run pytest tests/test_web.py` |
| 7 | Nothing looks ahead: a study is dated after its data, the rules it mentions and the studies it links to; what explains an outcome was known before it | `uv run pytest tests/test_web.py`, and reading the design table of each study |
| 8 | Nothing from a client or employer engagement, and no client named | review of `git diff` |
