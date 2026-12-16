# Contributing to GEO-LANG

Thank you for contributing to the GEO-LANG research project.
This guide covers the most common contribution workflows.

---

## Table of Contents

1. [Adding a corpus entry](#1-adding-a-corpus-entry)
2. [Promoting a new taxonomy term](#2-promoting-a-new-taxonomy-term)
3. [Adding a new feature dimension](#3-adding-a-new-feature-dimension)
4. [Fixing a bug in the reference implementation](#4-fixing-a-bug)
5. [Proposing a phase deliverable](#5-proposing-a-phase-deliverable)
6. [Code style](#6-code-style)

---

## 1. Adding a corpus entry

A corpus entry is a JSON object in `data/corpora/<impl_id>.json` that fully
describes one language implementation.

**Requirements:**
- All 8 dimensions must have an entry (use `EvidenceLevel.UNKNOWN` where
  evidence is not yet available — do not omit a dimension).
- At least one dimension must be `VERIFIED` or `DERIVED` with a citable source.
- Every `VERIFIED` or `DERIVED` value must include a non-empty `source` field.
- All terms in set-valued dimensions must appear in `taxonomy.py`.
  Run the validator before opening a PR:
  ```bash
  cd GEO-LANG_v0_6
  python -m geolang.corpus validate data/corpora/<impl_id>.json
  ```

**Checklist:**
- [ ] JSON is valid and passes schema validation
- [ ] All set-valued terms are in `taxonomy.py`
- [ ] At least one VERIFIED or DERIVED dimension
- [ ] `impl_id` is lowercase, underscore-separated, unique
- [ ] A one-line `research_focus` is included

---

## 2. Promoting a new taxonomy term

Taxonomy terms are in `GEO-LANG_v0_6/geolang/taxonomy.py`.

**Before proposing:**
- Confirm the term is not already present (or reachable via an alias).
- Provide a one-line inline comment explaining the term.
- Link to at least one authoritative source.

**Process:**
1. Add the term to the appropriate frozenset with an explanatory comment.
2. Add it to any corpus entry that uses it.
3. Update the `taxonomy.py` docstring if the new term changes the semantics
   of the dimension.

---

## 3. Adding a new feature dimension

New dimensions must be justified against the invariants in Phase V.

**Requirements:**
- Formal justification: why is this dimension orthogonal to all 8 existing ones?
- A `MathRepr` type assignment with justification.
- A closed initial taxonomy (even if small).
- At least one pilot corpus entry updated with a value for the new dimension.
- A failing test added to `tests/test_v06.py` before the implementation.

Open an issue using the **Feature Dimension Proposal** template before coding.

---

## 4. Fixing a bug

- Write a failing test first (`tests/test_v06.py`).
- Fix the bug in the minimal way that makes the test pass.
- Do not refactor unrelated code in the same PR.
- Run the full suite: `python -m pytest tests/ -v`

---

## 5. Proposing a phase deliverable

Each phase has a `phases/<ROMAN>/README.md` with a deliverables checklist.

To propose a deliverable:
1. Open an issue using the **Phase Deliverable** template.
2. Reference the phase number and checklist item.
3. When the work is merged, check the box in the phase README and
   update `PHASES.md`.

---

## 6. Code style

- Python 3.10+, no third-party runtime dependencies.
- `dataclasses` and `enum` from the standard library only.
- Type annotations on all public functions and dataclass fields.
- Docstrings in numpy/Google style on all public classes and functions.
- `pytest` for tests; no `unittest.TestCase` in new tests.
- Line length: 88 characters (Black-compatible).
