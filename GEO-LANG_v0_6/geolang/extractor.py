"""
extractor.py — Concept extractor for GEO-LANG v0.6.

Given a paper (plain text, PDF-extracted text, or HTML stripped text),
identifies which GEO-LANG dimensions it covers and suggests _tm() entries
for the nomenclature notebook based on keyword/phrase matching.

This is a lightweight heuristic extractor — it uses a keyword index
(no ML model required) so it works offline and is fully auditable.
Every suggestion is returned with the exact sentence that triggered it,
so the researcher can verify against the original text before accepting.

Usage:
    from geolang.extractor import ConceptExtractor

    ex = ConceptExtractor()
    result = ex.extract_from_text(text, entry_id="hindley-milner-1978")
    result.print_suggestions()
    # → copy _tm() lines into the notebook
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Keyword index — maps (dimension_id, canonical_term) → trigger phrases
# ---------------------------------------------------------------------------
# Each trigger phrase is a regex fragment.  When found in a sentence,
# the extractor suggests mapping the native phrase to the canonical term.

KEYWORD_INDEX: Dict[Tuple[str, str], List[str]] = {

    # F-EXECUTION ─────────────────────────────────────────────────────────────
    ("F-EXECUTION", "ahead_of_time_compiler"): [
        r"ahead.of.time", r"native code generator", r"compiles to native",
        r"static compilation", r"natively compiled",
    ],
    ("F-EXECUTION", "bytecode_interpreter"): [
        r"bytecode interpreter", r"bytecode evaluator", r"interprets bytecode",
        r"virtual machine.*interpret", r"eval.apply.*interpreter",
        r"bytecode.*execut",
    ],
    ("F-EXECUTION", "WAM_bytecode_interpreter"): [
        r"warren abstract machine", r"\bWAM\b", r"abstract prolog machine",
        r"prolog bytecode",
    ],
    ("F-EXECUTION", "JIT_compiler"): [
        r"just.in.time", r"\bJIT\b", r"tracing.*compil", r"hot.*spot.*compil",
        r"dynamic compilation", r"on.stack replacement", r"\bOSR\b",
    ],
    ("F-EXECUTION", "tree_walking_interpreter"): [
        r"tree.walking", r"AST.walk.*interpret", r"interpret.*abstract syntax tree",
        r"term rewriting.*evaluat",
    ],

    # F-COMPILATION ───────────────────────────────────────────────────────────
    ("F-COMPILATION", "HIR"): [
        r"\bCore\b.*(?:GHC|Haskell)", r"(?:GHC|Haskell).*\bCore\b",
        r"\bLambda\b.*(?:OCaml|ML)", r"(?:OCaml|ML).*\bLambda\b",
        r"high.level IR", r"high.level intermediate",
        r"\bHIR\b",
    ],
    ("F-COMPILATION", "MIR"): [
        r"\bGIMPLE\b", r"gimple.*IR", r"mid.level IR",
        r"middle.end.*IR", r"\bMIR\b(?!.*rust)",
        r"SSA.*intermediate", r"intermediate.*SSA",
    ],
    ("F-COMPILATION", "LIR"): [
        r"\bRTL\b.*(?:GCC|register)", r"register transfer language",
        r"\bCmm\b", r"C minus minus", r"low.level IR",
        r"machine.*intermediate",
    ],
    ("F-COMPILATION", "optimizer"): [
        r"optimis(?:er|ation)\b", r"simplifier\b", r"core.to.core",
        r"inliner\b", r"dead code elimin", r"constant folding",
        r"peephole.*optim", r"\bFlambda\b",
    ],
    ("F-COMPILATION", "lowering"): [
        r"\bSTG\b.*(?:GHC|Haskell)", r"spineless tagless",
        r"lower(?:ing)?\b.*IR", r"IR.*lower(?:ing)?\b",
        r"\bcmmgen\b",
    ],
    ("F-COMPILATION", "type_checker"): [
        r"type.check(?:er|ing)\b", r"type.*inferenc",
        r"elaborat(?:ion|or)\b.*type", r"type.*elaborat",
    ],
    ("F-COMPILATION", "proof_checker"): [
        r"proof.*check(?:er|ing)", r"CIC.*kernel", r"kernel.*CIC",
        r"type.*theor(?:y|etic).*check", r"certified.*kernel",
    ],
    ("F-COMPILATION", "bytecode_emitter"): [
        r"bytecode.*emit", r"emit.*bytecode", r"bytecode.*generat",
        r"compile.*bytecode", r"\.pyc\b", r"class.*file.*emit",
        r"\bjavac\b",
    ],
    ("F-COMPILATION", "trace_recorder"): [
        r"trace.*record", r"record.*trace", r"tracing JIT",
        r"hot.*trace", r"trace.*compilation",
    ],
    ("F-COMPILATION", "jit_compiler"): [
        r"JIT.*compil", r"compil.*JIT", r"HotSpot.*compil",
        r"native code.*emit", r"machine code.*generat",
    ],
    ("F-COMPILATION", "assembler"): [
        r"\bassembl(?:er|y)\b", r"assembly.*output", r"emit.*assembly",
        r"\.s\b.*file",
    ],
    ("F-COMPILATION", "linker"): [
        r"\blink(?:er|ing)\b", r"link.*object", r"dynamic.*link",
        r"static.*link",
    ],
    ("F-COMPILATION", "elaborator"): [
        r"\belaborat(?:or|ion)\b", r"implicit.*argument.*resolv",
        r"coercion.*insert", r"universe.*constraint.*infer",
    ],

    # F-TYPING ────────────────────────────────────────────────────────────────
    ("F-TYPING", "inferred_Hindley_Milner"): [
        r"Hindley.Milner", r"Damas.Milner", r"HM.*type.*inferenc",
        r"principal.*type.*schem", r"let.*polymorphism",
    ],
    ("F-TYPING", "dependent"): [
        r"dependent.*type", r"type.*depend.*term",
        r"CIC\b", r"calculus.*inductive.*construct",
        r"martin.löf", r"martin.lof",
    ],
    ("F-TYPING", "static"): [
        r"static.*typing", r"statically.*typed", r"compile.time.*type",
    ],
    ("F-TYPING", "dynamic"): [
        r"dynamic.*typing", r"dynamically.*typed", r"runtime.*type.*check",
    ],
    ("F-TYPING", "structural"): [
        r"structural.*(?:typing|subtyping)", r"duck.*typing",
        r"row.*polymorphism",
    ],
    ("F-TYPING", "proof_term"): [
        r"propositions.as.types", r"proofs.as.programs",
        r"curry.howard", r"type.*proposition.*proof",
    ],
    ("F-TYPING", "unification_based"): [
        r"unification.based", r"prolog.*unif", r"unif.*prolog",
        r"term.*unif(?:ication)?",
    ],

    # F-MEMORY ────────────────────────────────────────────────────────────────
    ("F-MEMORY", "generational_gc"): [
        r"generational.*(?:GC|garbage|collector)",
        r"minor.*heap", r"major.*heap", r"nursery.*generation",
        r"young.*generation", r"old.*generation",
    ],
    ("F-MEMORY", "copying_collector"): [
        r"copying.*collector", r"semi.space", r"cheney.*algorithm",
        r"from.space.*to.space",
    ],
    ("F-MEMORY", "mark_sweep"): [
        r"mark.and.sweep", r"mark.sweep", r"boehm.*gc",
        r"conservative.*gc",
    ],
    ("F-MEMORY", "reference_counting"): [
        r"reference count(?:ing)?", r"ref.*count(?:ing)?",
        r"retain.*release",
    ],
    ("F-MEMORY", "manual"): [
        r"manual.*memory", r"malloc.*free", r"\bfree\(\b",
        r"explicit.*dealloc",
    ],
    ("F-MEMORY", "trail_stack"): [
        r"trail.*stack", r"backtrack.*trail", r"undo.*binding",
        r"trail.*backtrack",
    ],

    # F-CONCURRENCY ───────────────────────────────────────────────────────────
    ("F-CONCURRENCY", "STM"): [
        r"software transactional memory", r"\bSTM\b",
        r"transactional.*memory", r"atomic.*transaction",
    ],
    ("F-CONCURRENCY", "lightweight_threads"): [
        r"green thread", r"lightweight.*thread", r"virtual thread",
        r"fiber\b", r"M:N.*thread", r"user.space.*thread",
    ],
    ("F-CONCURRENCY", "actors"): [
        r"actor.*model", r"actor.*message", r"erlang.*process",
        r"mailbox.*message",
    ],
    ("F-CONCURRENCY", "async_await"): [
        r"async.*await", r"asyncio\b", r"coroutine.*async",
        r"event.*loop.*async",
    ],
    ("F-CONCURRENCY", "channels"): [
        r"CSP\b", r"communicating.*sequential",
        r"channel.*message", r"go.*chan\b",
    ],
    ("F-CONCURRENCY", "os_threads"): [
        r"pthread", r"POSIX.*thread", r"OS.*thread",
        r"kernel.*thread", r"java\.lang\.Thread",
    ],

    # F-CONTROL ───────────────────────────────────────────────────────────────
    ("F-CONTROL", "continuations"): [
        r"continuation\b", r"first.class.*continuation",
        r"call/cc\b", r"callcc\b",
    ],
    ("F-CONTROL", "CPS_transform"): [
        r"continuation.passing style", r"\bCPS\b.*transform",
        r"transform.*CPS", r"CPS.*convert",
    ],
    ("F-CONTROL", "backtracking"): [
        r"backtrack(?:ing)?\b", r"depth.first.*search",
        r"choice.*point", r"undo.*on.*failure",
    ],
    ("F-CONTROL", "lazy_evaluation"): [
        r"lazy.*evaluat", r"non.strict.*evaluat",
        r"thunk\b", r"call.by.need",
    ],
    ("F-CONTROL", "effect_handlers"): [
        r"algebraic.*effect", r"effect.*handler",
        r"perform.*effect", r"effect.*continuation",
    ],
    ("F-CONTROL", "pattern_matching"): [
        r"pattern.*matching\b", r"match.*expression\b",
        r"case.*expression.*pattern", r"algebraic.*data.*type.*match",
    ],
    ("F-CONTROL", "tail_call_optimisation"): [
        r"tail.*call.*optim", r"tail.*recursion.*optim",
        r"proper.*tail.*call", r"\bTCO\b",
    ],
    ("F-CONTROL", "unification"): [
        r"unif(?:ication|y)\b.*prolog", r"prolog.*unif",
        r"unification.*algorithm", r"robinson.*unif",
    ],

    # F-PARADIGM ──────────────────────────────────────────────────────────────
    ("F-PARADIGM", "purely_functional"): [
        r"purely functional", r"pure.*functional",
        r"referential.*transparent", r"no.*side.*effect",
    ],
    ("F-PARADIGM", "logic"): [
        r"logic.*programming", r"prolog\b", r"horn.*clause",
        r"resolution.*proof",
    ],
    ("F-PARADIGM", "proof_assistant"): [
        r"proof.*assistant", r"interactive.*theorem.*prov",
        r"coq\b", r"agda\b", r"lean\b",
    ],
    ("F-PARADIGM", "meta_programming"): [
        r"meta.programming\b", r"macro.*system", r"quasi.quot",
        r"template.*metaprogramm",
    ],
}


# ---------------------------------------------------------------------------
# ExtractionSuggestion — one suggested _tm() call
# ---------------------------------------------------------------------------

@dataclass
class ExtractionSuggestion:
    dimension_id: str
    canonical: str
    native_phrase: str           # the phrase found in the text
    trigger_sentence: str        # the sentence that triggered this suggestion
    confidence: str              # "high" | "medium" | "low"

    def to_tm_call(self, source_citation: str = "TODO: add citation") -> str:
        """Format as a _tm() call for the notebook."""
        note = f"Found in: {self.trigger_sentence[:80].strip()}..."
        return (
            f'_tm("{self.canonical}", "{self.native_phrase}", '
            f'"{source_citation}", "{note}")'
        )

    def __str__(self) -> str:
        return (
            f"  [{self.confidence:6s}] {self.dimension_id}/{self.canonical}\n"
            f"           native: {self.native_phrase!r}\n"
            f"           from  : {self.trigger_sentence[:100].strip()!r}"
        )


# ---------------------------------------------------------------------------
# ExtractionResult — all suggestions from one paper
# ---------------------------------------------------------------------------

@dataclass
class ExtractionResult:
    entry_id: str
    title: str
    text_length: int
    suggestions: List[ExtractionSuggestion] = field(default_factory=list)

    def by_dimension(self) -> Dict[str, List[ExtractionSuggestion]]:
        out: Dict[str, List[ExtractionSuggestion]] = {}
        for s in self.suggestions:
            out.setdefault(s.dimension_id, []).append(s)
        return out

    def print_suggestions(self) -> None:
        print(f"\n{'='*72}")
        print(f"  Extraction: {self.entry_id}")
        print(f"  Text length: {self.text_length} chars  |  "
              f"Suggestions: {len(self.suggestions)}")
        print(f"{'='*72}")
        if not self.suggestions:
            print("  No suggestions found.")
            return
        for dim_id, subs in sorted(self.by_dimension().items()):
            print(f"\n  ── {dim_id}")
            for s in subs:
                print(s)
        print()

    def to_notebook_cells(self, source_citation: str = "TODO") -> str:
        """Return Python code you can paste into the notebook."""
        lines = [f"# Suggested _tm() calls from: {self.entry_id}"]
        for dim_id, subs in sorted(self.by_dimension().items()):
            lines.append(f'\n_builder["{dim_id}"] = [')
            for s in subs:
                lines.append(f"    {s.to_tm_call(source_citation)},")
            lines.append("]")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# ConceptExtractor
# ---------------------------------------------------------------------------

class ConceptExtractor:
    """
    Heuristic concept extractor.

    Scans plain text for phrases from the KEYWORD_INDEX and returns
    ExtractionSuggestion objects with the triggering sentence.
    """

    def __init__(self) -> None:
        # Pre-compile all patterns for speed
        self._compiled: Dict[Tuple[str, str], List[re.Pattern]] = {
            key: [re.compile(p, re.IGNORECASE) for p in patterns]
            for key, patterns in KEYWORD_INDEX.items()
        }

    def extract_from_text(
        self,
        text: str,
        entry_id: str = "unknown",
        title: str = "",
    ) -> ExtractionResult:
        """
        Extract concept suggestions from raw text.

        Parameters
        ----------
        text:
            Plain text of the paper (stripped HTML or PDF-extracted text).
        entry_id:
            The bibliography entry id (for the report).
        title:
            Human-readable title.
        """
        sentences = self._split_sentences(text)
        seen: set = set()  # (dim_id, canonical, native) — deduplicate
        suggestions: List[ExtractionSuggestion] = []

        for sent in sentences:
            for (dim_id, canonical), patterns in self._compiled.items():
                for pat in patterns:
                    m = pat.search(sent)
                    if m:
                        native_phrase = m.group(0).strip()
                        key = (dim_id, canonical, native_phrase.lower())
                        if key not in seen:
                            seen.add(key)
                            # Confidence: high if pattern is long/specific
                            confidence = (
                                "high" if len(pat.pattern) > 15
                                else "medium" if len(pat.pattern) > 8
                                else "low"
                            )
                            suggestions.append(ExtractionSuggestion(
                                dimension_id=dim_id,
                                canonical=canonical,
                                native_phrase=native_phrase,
                                trigger_sentence=sent.strip(),
                                confidence=confidence,
                            ))
                        break  # one pattern match per (dim, canonical) per sentence

        # Sort: by dimension, then confidence (high first)
        order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda s: (s.dimension_id, order[s.confidence]))

        return ExtractionResult(
            entry_id=entry_id,
            title=title,
            text_length=len(text),
            suggestions=suggestions,
        )

    def extract_from_file(self, path: Path, entry_id: str = "") -> ExtractionResult:
        """
        Extract from a local text file.
        For PDFs: pass the path to a .txt file extracted from the PDF.
        """
        path = Path(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        return self.extract_from_text(
            text,
            entry_id=entry_id or path.stem,
            title=path.name,
        )

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        """
        Simple sentence splitter.  Good enough for academic text —
        splits on period/question/exclamation followed by whitespace+capital.
        """
        # Normalise whitespace
        text = re.sub(r"\s+", " ", text)
        # Split on sentence boundaries
        raw = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
        # Also split on newlines that look like paragraph breaks
        sentences = []
        for chunk in raw:
            sentences.extend(chunk.split("\n"))
        return [s.strip() for s in sentences if len(s.strip()) > 20]


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _cli() -> None:
    import sys
    from pathlib import Path as P

    if len(sys.argv) < 2:
        print("Usage: python -m geolang.extractor <text_file> [entry_id]")
        print("       Extracts GEO-LANG concept suggestions from a plain-text file.")
        sys.exit(1)

    path = P(sys.argv[1])
    entry_id = sys.argv[2] if len(sys.argv) > 2 else path.stem

    ex = ConceptExtractor()
    result = ex.extract_from_file(path, entry_id=entry_id)
    result.print_suggestions()

    out = P(path.stem + "_suggestions.py")
    out.write_text(result.to_notebook_cells(), encoding="utf-8")
    print(f"Notebook cells written → {out}")


if __name__ == "__main__":
    _cli()
