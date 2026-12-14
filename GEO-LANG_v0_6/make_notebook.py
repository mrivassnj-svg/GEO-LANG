"""
Generates GEO-LANG_nomenclature_builder.ipynb
Run once: python make_notebook.py
"""
import nbformat as nbf
import sys, os
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
nb = nbf.v4.new_notebook()

# ── helpers ──────────────────────────────────────────────────────────────────
def md(src): return nbf.v4.new_markdown_cell(src)
def code(src): return nbf.v4.new_code_cell(src)

# ── cells ─────────────────────────────────────────────────────────────────────
nb.cells = [

# ── 0  Title ──────────────────────────────────────────────────────────────────
md("""\
# GEO-LANG v0.6 — Nomenclature Builder
### Construct the term provenance of a program from the literature

This notebook walks you through **one implementation at a time**.  
For each feature dimension you fill in what the *literature* (manual, paper, source) calls the internal concept,  
and the notebook maps it to the **canonical GEO-LANG term**.

**Workflow**
1. Run **Section 1** once to load the framework.  
2. Fill in **Section 2** with your implementation's basic identity.  
3. Work through **Sections 3–10**, one dimension per section.  
4. Run **Section 11** to see the full provenance table and validate.  
5. Run **Section 12** to export a JSON block you can paste into `pilot_corpus.json`.
"""),

# ── 1  Setup ──────────────────────────────────────────────────────────────────
md("## Section 1 — Load GEO-LANG"),
code("""\
import sys, os, json, textwrap
from pathlib import Path

# Point at the package root (works whether you run from the notebook dir or the repo root)
_ROOT = Path.cwd()
if (_ROOT / "geolang").exists():
    pass
elif (_ROOT.parent / "geolang").exists():
    _ROOT = _ROOT.parent
sys.path.insert(0, str(_ROOT))

from geolang.taxonomy import TAXONOMY, F_COMPILATION_STAGES, unknown_terms
from geolang.provenance import TermMapping, ProvenanceIndex
from geolang.corpus import Corpus
from geolang.evidence import EvidenceLevel

# ── pretty-printer helpers ───────────────────────────────────────────────────
def _term_list(dim_id, cols=4):
    \"\"\"Print the canonical vocabulary for a dimension in columns.\"\"\"
    terms = sorted(TAXONOMY.get(dim_id, []))
    if not terms:
        print(f"  (no fixed vocabulary for {dim_id})")
        return
    w = max(len(t) for t in terms) + 2
    for i, t in enumerate(terms):
        end = "\\n" if (i + 1) % cols == 0 or i == len(terms) - 1 else ""
        print(f"  {t:<{w}}", end=end)

def _validate_term(dim_id, canonical):
    \"\"\"Warn if canonical is not in the taxonomy for dim_id.\"\"\"
    bad = unknown_terms(dim_id, [canonical])
    if bad:
        print(f"  ⚠  '{canonical}' is NOT in the {dim_id} taxonomy.")
        print(f"     Either correct the spelling or add it to taxonomy.py.")
        return False
    return True

def _tm(canonical, native, source, note=""):
    \"\"\"Shorthand TermMapping constructor with inline validation.\"\"\"
    ok = _validate_term(_current_dim, canonical)
    tm = TermMapping(canonical=canonical, native=native, source=source, note=note)
    status = "✓" if ok else "⚠"
    print(f"  {status}  {tm}")
    return tm

_current_dim = None          # set by each section
_builder     = {}            # {dim_id: [TermMapping, ...]}
_impl_meta   = {}            # filled in Section 2

print("✓  GEO-LANG loaded.  Canonical vocabulary ready.")
print(f"   Dimensions: {list(TAXONOMY.keys())}")
"""),

# ── 2  Identity ───────────────────────────────────────────────────────────────
md("""\
## Section 2 — Implementation identity

Fill in the four strings below and run the cell.  
`impl_id` must be a short slug (no spaces): e.g. `"rustc"`, `"v8"`, `"mlton"`.
"""),
code('''\
# ── EDIT THESE ───────────────────────────────────────────────────────────────
impl_id        = "my_impl"
name           = "My Implementation"
research_focus = "One-line description of what makes this implementation interesting"
url            = "https://example.com"
version        = "x.y"
# ─────────────────────────────────────────────────────────────────────────────

_impl_meta = dict(impl_id=impl_id, name=name,
                  research_focus=research_focus,
                  url=url, version=version)

print(f"Implementation  : {name}  ({impl_id})")
print(f"Research focus  : {research_focus}")
print(f"Reference       : {url}  v{version}")
'''),

# ── 3  F-PARADIGM ─────────────────────────────────────────────────────────────
md("""\
## Section 3 — F-PARADIGM (Paradigm characteristics)

**How to use this section**

1. Run the first cell to see the canonical vocabulary.
2. In the second cell, write one `_tm(...)` call for each paradigm term where your implementation
   uses a **different name** in its own literature.  
   If the literature already uses the canonical name, you do NOT need a mapping.
3. If the literature uses a term that is not in the vocabulary, leave a comment — it may need
   to be promoted to `taxonomy.py`.
"""),
code("""\
_current_dim = "F-PARADIGM"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim)
"""),
code('''\
# Add a TermMapping for every native→canonical rename you found in the literature.
# Pattern: _tm(canonical, native_name_from_literature, "source citation", "optional note")
#
# Example (delete or replace):
#   _tm("imperative", "procedural", "Language Reference Manual §1.2")
#
# If the implementation uses the canonical terms directly, leave this cell empty
# (or just keep the comment).

_builder["F-PARADIGM"] = [
    # _tm("imperative", "procedural", "source"),
]
_builder["F-PARADIGM"] = [t for t in _builder["F-PARADIGM"] if t is not None]
print(f"F-PARADIGM: {len(_builder['F-PARADIGM'])} mapping(s) recorded.")
'''),

# ── 4  F-EXECUTION ────────────────────────────────────────────────────────────
md("""\
## Section 4 — F-EXECUTION (Execution architecture)

This dimension is **Categorical** — the implementation has exactly one execution model,
or it is CONFLICTING (dual-mode systems like GHC / LuaJIT).

The vocabulary is small and exhaustive:
"""),
code("""\
_current_dim = "F-EXECUTION"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=2)
"""),
code('''\
# Record the execution model.  Usually no mapping needed unless the literature
# uses a non-standard name.
#
# Example: Java HotSpot calls itself a "mixed-mode VM" → maps to "hybrid_AOT_JIT"
#   _tm("hybrid_AOT_JIT", "mixed-mode VM", "JVM Specification §1")

_builder["F-EXECUTION"] = [
    # _tm("ahead_of_time_compiler", "native compiler", "source"),
]
_builder["F-EXECUTION"] = [t for t in _builder["F-EXECUTION"] if t is not None]
print(f"F-EXECUTION: {len(_builder['F-EXECUTION'])} mapping(s) recorded.")
'''),

# ── 5  F-TYPING ───────────────────────────────────────────────────────────────
md("""\
## Section 5 — F-TYPING (Type-system characteristics)
"""),
code("""\
_current_dim = "F-TYPING"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=3)
"""),
code('''\
_builder["F-TYPING"] = [
    # _tm("inferred_Hindley_Milner", "Damas-Milner inference", "Damas & Milner 1982"),
]
_builder["F-TYPING"] = [t for t in _builder["F-TYPING"] if t is not None]
print(f"F-TYPING: {len(_builder['F-TYPING'])} mapping(s) recorded.")
'''),

# ── 6  F-MEMORY ───────────────────────────────────────────────────────────────
md("""\
## Section 6 — F-MEMORY (Memory model)
"""),
code("""\
_current_dim = "F-MEMORY"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=3)
"""),
code('''\
_builder["F-MEMORY"] = [
    # _tm("generational_gc", "generational garbage collector", "Runtime docs §4"),
]
_builder["F-MEMORY"] = [t for t in _builder["F-MEMORY"] if t is not None]
print(f"F-MEMORY: {len(_builder['F-MEMORY'])} mapping(s) recorded.")
'''),

# ── 7  F-CONCURRENCY ──────────────────────────────────────────────────────────
md("""\
## Section 7 — F-CONCURRENCY (Concurrency model)
"""),
code("""\
_current_dim = "F-CONCURRENCY"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=3)
"""),
code('''\
_builder["F-CONCURRENCY"] = [
    # _tm("os_threads", "pthreads", "POSIX spec"),
]
_builder["F-CONCURRENCY"] = [t for t in _builder["F-CONCURRENCY"] if t is not None]
print(f"F-CONCURRENCY: {len(_builder['F-CONCURRENCY'])} mapping(s) recorded.")
'''),

# ── 8  F-INTEROP ──────────────────────────────────────────────────────────────
md("""\
## Section 8 — F-INTEROP (Interoperability)
"""),
code("""\
_current_dim = "F-INTEROP"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=3)
"""),
code('''\
_builder["F-INTEROP"] = [
    # _tm("C_FFI", "foreign function interface", "Manual §19"),
]
_builder["F-INTEROP"] = [t for t in _builder["F-INTEROP"] if t is not None]
print(f"F-INTEROP: {len(_builder['F-INTEROP'])} mapping(s) recorded.")
'''),

# ── 9  F-COMPILATION ──────────────────────────────────────────────────────────
md("""\
## Section 9 — F-COMPILATION (Translation pipeline)

The pipeline is a **directed graph** of stage nodes.  
This section maps native stage names to canonical node names.

**Tip:** think of each stage as a box in a compiler block diagram from the manual or paper.  
Common renames found in past work:

| Native name | Canonical |
|---|---|
| `GIMPLE` (GCC) | `MIR` |
| `Core` (GHC) | `HIR` |
| `Lambda` (OCaml) | `HIR` |
| `RTL` (GCC) | `LIR` |
| `Cmm` (GHC/OCaml) | `LIR` |
| `STG` (GHC) | `lowering` |
"""),
code("""\
_current_dim = "F-COMPILATION"
print(f"Canonical stage names for {_current_dim}:")
_term_list(_current_dim, cols=4)
"""),
code('''\
_builder["F-COMPILATION"] = [
    # _tm("HIR",  "Core",        "GHC commentary §compiler/core2core"),
    # _tm("LIR",  "RTL",         "GCC internals §17"),
    # _tm("MIR",  "GIMPLE",      "GCC internals §12"),
    # _tm("lowering", "STG",     "Peyton Jones 1992"),
]
_builder["F-COMPILATION"] = [t for t in _builder["F-COMPILATION"] if t is not None]
print(f"F-COMPILATION: {len(_builder['F-COMPILATION'])} mapping(s) recorded.")
'''),

# ── 10  F-CONTROL ─────────────────────────────────────────────────────────────
md("""\
## Section 10 — F-CONTROL (Control mechanisms)
"""),
code("""\
_current_dim = "F-CONTROL"
print(f"Canonical terms for {_current_dim}:")
_term_list(_current_dim, cols=3)
"""),
code('''\
_builder["F-CONTROL"] = [
    # _tm("exceptions", "structured_exceptions", "ISO C++ §15"),
]
_builder["F-CONTROL"] = [t for t in _builder["F-CONTROL"] if t is not None]
print(f"F-CONTROL: {len(_builder['F-CONTROL'])} mapping(s) recorded.")
'''),

# ── 11  Review ────────────────────────────────────────────────────────────────
md("""\
## Section 11 — Review & validate

Run this cell to see the full provenance table and check for any warnings.
"""),
code('''\
print("=" * 72)
print(f"  Nomenclature record for: {_impl_meta.get('name', '(unnamed)')}")
print("=" * 72)

total = 0
warnings = []
for dim_id, mappings in sorted(_builder.items()):
    if not mappings:
        continue
    print(f"\\n  {dim_id}")
    print(f"  {'-' * len(dim_id)}")
    for tm in mappings:
        total += 1
        flag = ""
        if unknown_terms(dim_id, [tm.canonical]):
            flag = "  ← ⚠ NOT IN TAXONOMY"
            warnings.append((dim_id, tm.canonical))
        if not tm.source:
            flag += "  ← ⚠ NO SOURCE"
            warnings.append((dim_id, "missing source"))
        eq = "=" if tm.canonical == tm.native else "≅"
        print(f"    {tm.native!r:35s} {eq}  {tm.canonical!r}{flag}")
        if tm.note:
            print(f"    {'':37s}   note: {tm.note}")

print()
print(f"  Total mappings : {total}")
if warnings:
    print(f"  ⚠  {len(warnings)} warning(s) — fix before exporting.")
    for dim_id, term in warnings:
        print(f"     {dim_id}: {term!r}")
else:
    print("  ✓  No warnings — ready to export.")
'''),

# ── 12  Export ────────────────────────────────────────────────────────────────
md("""\
## Section 12 — Export

Run this cell to produce a JSON block you can paste into `pilot_corpus.json`  
under the matching `impl_id` entry as the `"term_maps"` key.

If you want to **add this as a new corpus entry**, the cell also prints a  
minimal skeleton `FeatureRecord` stub.
"""),
code('''\
import json

# ── Build term_maps dict ─────────────────────────────────────────────────────
term_maps_export = {}
for dim_id, mappings in sorted(_builder.items()):
    if not mappings:
        continue
    term_maps_export[dim_id] = [tm.to_dict() for tm in mappings]

print("# ── Paste this into your pilot_corpus.json entry ──────────────────")
print(json.dumps({"term_maps": term_maps_export}, indent=2, ensure_ascii=False))
print()
print("# ── Minimal corpus entry skeleton (fill in features manually) ─────")
skeleton = {
    "impl_id": _impl_meta.get("impl_id", "my_impl"),
    "name": _impl_meta.get("name", "My Implementation"),
    "research_focus": _impl_meta.get("research_focus", ""),
    "metadata": {
        "url": _impl_meta.get("url", ""),
        "version_reference": _impl_meta.get("version", ""),
    },
    "features": {
        dim_id: {
            "level": "VERIFIED",
            "value": "TODO",
            "source": "TODO"
        }
        for dim_id in TAXONOMY
    },
    "term_maps": term_maps_export,
}
print(json.dumps(skeleton, indent=2, ensure_ascii=False))
'''),

# ── 13  Save to file ──────────────────────────────────────────────────────────
md("""\
## Section 13 — Save to file  *(optional)*

Run this cell to write the full provenance record to  
`data/<impl_id>_nomenclature.json` inside the GEO-LANG directory.
"""),
code('''\
out_path = _ROOT / "data" / f"{_impl_meta.get(\'impl_id\', \'my_impl\')}_nomenclature.json"

payload = {
    "geolang_version": "0.6",
    "impl_id": _impl_meta.get("impl_id"),
    "name": _impl_meta.get("name"),
    "research_focus": _impl_meta.get("research_focus"),
    "metadata": {
        "url": _impl_meta.get("url"),
        "version_reference": _impl_meta.get("version"),
    },
    "term_maps": {
        dim_id: [tm.to_dict() for tm in mappings]
        for dim_id, mappings in sorted(_builder.items())
        if mappings
    },
}

out_path.parent.mkdir(parents=True, exist_ok=True)
with open(out_path, "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2, ensure_ascii=False)

print(f"✓  Saved → {out_path}")
'''),

# ── 14  Reference card ────────────────────────────────────────────────────────
md("""\
## Reference card — all canonical terms

Run the cell below to print the complete vocabulary for every dimension.  
Use this while reading the literature to find the right canonical term for a native name.
"""),
code("""\
for dim_id in TAXONOMY:
    print(f"\\n{'─' * 60}")
    print(f"  {dim_id}")
    print(f"{'─' * 60}")
    _term_list(dim_id, cols=3)
"""),

]  # end nb.cells

# ── Write the file ────────────────────────────────────────────────────────────
OUT = Path(__file__).parent / "GEO-LANG_nomenclature_builder.ipynb"
nbf.write(nb, str(OUT))
print(f"Written: {OUT}")
