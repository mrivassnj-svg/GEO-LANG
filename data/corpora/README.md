# GEO-LANG — Language Corpus Files

This directory holds individual JSON corpus files for each encoded language
implementation, one file per implementation.

## File naming

```
data/corpora/<impl_id>.json
```

where `impl_id` is the lowercase, underscore-separated implementation
identifier used in `FeatureRecord.impl_id` (e.g. `rustc`, `erlang_otp`).

## Current entries

The v0.6 pilot corpus is loaded from `GEO-LANG_v0_6/data/pilot_corpus.json`
(a single bundled file for the reference implementation).  As the corpus
expands beyond the initial 10 implementations, individual files should be
added here and merged into the main corpus file via `Corpus.merge()`.

## Schema

Each file must conform to the `FeatureRecord` schema (see
`GEO-LANG_v0_6/geolang/model.py`).  Validate before committing:

```bash
cd GEO-LANG_v0_6
python -m geolang.corpus validate ../data/corpora/<impl_id>.json
```

## Adding a new entry

See [CONTRIBUTING.md](../CONTRIBUTING.md) — "Adding a corpus entry".
