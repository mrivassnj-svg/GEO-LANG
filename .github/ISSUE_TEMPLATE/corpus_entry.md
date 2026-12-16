---
name: Corpus Entry
about: Add or update a language implementation entry in the GEO-LANG corpus
title: "[CORPUS] <impl_id> — <Implementation Name>"
labels: corpus
assignees: ''
---

## Implementation

- **impl_id:** (e.g. `rustc`)
- **Name:** (e.g. `rustc — The Rust Compiler`)
- **Version:** (e.g. `1.78.0`)
- **Primary research focus:** (one sentence)

## Evidence summary

| Dimension | Evidence level | Source |
|-----------|---------------|--------|
| F-PARADIGM | | |
| F-EXECUTION | | |
| F-TYPING | | |
| F-MEMORY | | |
| F-CONCURRENCY | | |
| F-INTEROP | | |
| F-COMPILATION | | |
| F-CONTROL | | |

## Checklist

- [ ] JSON file at `data/corpora/<impl_id>.json` passes `python -m geolang.corpus validate`
- [ ] All set-valued terms are in `taxonomy.py`
- [ ] At least one VERIFIED or DERIVED dimension with a citable source
- [ ] `impl_id` is lowercase, underscore-separated, unique
