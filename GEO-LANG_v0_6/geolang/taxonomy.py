"""
taxonomy.py — Canonical term registry for GEO-LANG v0.6.

Each set-valued dimension has a fixed vocabulary of canonical terms.
Using canonical terms is what makes Jaccard similarity meaningful across
implementations: "dynamic" in CPython and "dynamic" in SWI-Prolog refer to
the same ontological node, not coincidentally identical strings.

Corpus entries MUST use only terms present in the relevant taxonomy.  The
corpus validator issues a warning for every unknown term so that new additions
can be consciously promoted into the registry rather than silently accumulating.

F-EXECUTION is Categorical — its taxonomy is an exhaustive closed set of
execution model names.

F-COMPILATION uses PipelineGraph (see model.py) rather than a term set —
its taxonomy defines the canonical stage names used as graph nodes.
"""

from __future__ import annotations

from typing import Dict, FrozenSet


# ---------------------------------------------------------------------------
# Term sets per dimension
# ---------------------------------------------------------------------------

# F-PARADIGM — programming paradigm membership
F_PARADIGM: FrozenSet[str] = frozenset({
    "imperative",
    "structured",
    "object_oriented",
    "functional",
    "purely_functional",
    "lazy",                      # lazy-by-default evaluation strategy
    "strict",                    # strict (eager) evaluation strategy
    "declarative",
    "logic",
    "constraint",
    "generic",                   # generics / parametric polymorphism
    "type_class_polymorphism",   # Haskell-style type classes
    "meta_programming",
    "concurrent",                # concurrency as a first-class paradigm
    "reactive",
    "proof_assistant",           # interactive theorem proving (Coq, Agda, Lean)
    "scripting",                 # lightweight embeddable scripting (Lua, Tcl)
    "embeddable",                # designed to be embedded in a host application
    "stack_based",               # stack-machine execution model (WebAssembly, JVM)
})

# F-EXECUTION — execution architecture (Categorical: exactly one per entry)
F_EXECUTION: FrozenSet[str] = frozenset({
    "ahead_of_time_compiler",    # compiles to native code before run
    "bytecode_interpreter",      # interprets bytecode at runtime
    "WAM_bytecode_interpreter",  # Warren Abstract Machine variant
    "tree_walking_interpreter",  # interprets AST directly
    "JIT_compiler",              # just-in-time compilation to native
    "transpiler",                # source-to-source translation
    "hybrid_AOT_JIT",            # e.g. Java HotSpot
})

# F-TYPING — type system characteristics
F_TYPING: FrozenSet[str] = frozenset({
    # Discipline
    "static",
    "dynamic",
    # Strength
    "strong",
    "weak",
    # Annotation style
    "manifest",                  # types must be written explicitly
    "inferred",                  # types deduced by compiler (Hindley-Milner etc.)
    "inferred_Hindley_Milner",   # specifically HM inference
    # Polymorphism
    "parametric",
    "higher_kinded",
    "type_classes",
    # Structural vs nominal
    "nominative",
    "structural",
    "duck_typing",               # structural / behavioural, runtime-checked
    # Special systems
    "unification_based",         # Prolog-style unification
    "untyped_terms",             # untyped term language (Prolog terms)
    "dependent",                 # full dependent types
    "dependent_via_GADTs",       # dependent-style via GHC GADTs
    "linear",                    # linear / affine types
    # Proof-theoretic
    "proof_term",                # types ARE propositions; terms ARE proofs (CIC)
    "universe_polymorphism",     # Coq/Agda universe hierarchy
    "coercions",                 # implicit type coercions (Coq coercion mechanism)
    "subtyping",                 # structural or nominal subtype relation
    # Gradual / optional
    "optional_gradual",          # e.g. Python type hints
    "optional_type_checking",    # opt-in checker (e.g. Mavis for Prolog)
    "gradual",
})

# F-MEMORY — memory management model
F_MEMORY: FrozenSet[str] = frozenset({
    # Management strategy
    "manual",                    # explicit malloc/free or equivalent
    "reference_counting",        # ref-count GC (may coexist with cycle GC)
    "cyclic_gc",                 # separate cycle collector
    "generational_gc",           # generational garbage collector
    "incremental_gc",            # incremental / concurrent GC (low pause)
    "copying_collector",         # semi-space / Cheney-style copying
    "mark_sweep",
    "no_gc",                     # no GC at all (fully manual)
    # Allocation sites
    "stack_allocated",
    "heap_allocated",
    "heap_allocated_thunks",     # lazy thunks on heap (GHC-specific concept)
    "private_heap",              # runtime manages its own heap arena
    "fixed_size_allocator",      # allocator optimised for fixed-size objects (LuaJIT)
    "bump_allocator",            # sequential bump-pointer allocator (MicroPython, arenas)
    "linear_memory",             # flat contiguous byte array (WebAssembly linear memory)
    # Special structures
    "global_stack",              # Prolog global stack
    "local_stack",               # Prolog local (environment) stack
    "trail_stack",               # Prolog trail for backtracking
    # Other
    "pinned_memory",             # memory that must not be moved by GC
    "region_based",
    "ownership",                 # Rust-style ownership
    "custom_allocator",          # pluggable allocator (e.g. pymalloc)
    "minor_heap",                # OCaml-style minor/major heap split
    "major_heap",                # OCaml major heap
    "process_isolation",         # Erlang/OTP per-process heap — no shared GC pause
})

# F-CONCURRENCY — concurrency and parallelism model
F_CONCURRENCY: FrozenSet[str] = frozenset({
    # Thread models
    "os_threads",                # maps 1:1 to OS threads (pthreads etc.)
    "lightweight_threads",       # M:N green threads
    "GIL_threads",               # threads with Global Interpreter Lock
    "cooperative_threads",
    "no_native_threads",         # no built-in threading (Lua base, Coq)
    "single_threaded",           # execution model is inherently single-threaded
    # Parallelism
    "shared_memory_parallelism", # OpenMP, fork/join, etc.
    "data_parallelism",
    "work_stealing",
    "sparks",                    # Haskell par/seq spark model
    # Communication / synchronisation
    "message_passing",
    "message_queues",
    "shared_memory_mutexes",
    "atomic_operations",
    "STM",                       # software transactional memory
    "MVars",                     # Haskell MVar
    "channels",                  # CSP-style channels
    # Async / event
    "async_await",               # async/await coroutine model
    "event_loop",
    "actors",
    # Other
    "thread_local_storage",
    "coroutines",
    "engines",                   # Prolog engine/thread model
    "tabling",                   # Prolog tabling for concurrent eval
    "multiprocessing",           # separate processes (not threads)
    "domain_parallelism",        # OCaml 5 domains (shared-memory parallel)
    "virtual_threads",           # JVM virtual threads / Project Loom (JEP 444)
    "preemptive_scheduling",     # preemptive reduction-count scheduling (Erlang)
    "process_isolation",         # Erlang/OTP per-process heap isolation
})

# F-INTEROP — interoperability mechanisms
F_INTEROP: FrozenSet[str] = frozenset({
    # ABI / calling conventions
    "C_ABI",                     # compatible with C calling convention
    "system_V_ABI",
    "Windows_ABI",
    # FFI mechanisms
    "C_FFI",                     # generic C FFI
    "C_plus_plus_FFI",
    "Java_interop",              # JPL, JNI, etc.
    "ctypes",                    # Python ctypes
    "cffi",                      # Python cffi
    "SWIG",                      # SWIG binding generator
    "Lua_C_API",                 # Lua/LuaJIT stack-based C API
    # Compiler-level
    "plugin_API",                # compiler plugin interface
    "LTO_IR",                    # link-time optimisation IR (GCC/LLVM)
    "stable_pointers",           # GHC stable pointer mechanism
    "OCaml_C_FFI",               # OCaml foreign function interface to C
    # Network / HTTP
    "HTTP_server",               # built-in HTTP server library
    # Embedding
    "embeddable_runtime",        # runtime can be embedded in host process
    "reflection",
    "extraction",                # Coq code extraction to OCaml/Haskell/Scheme
    "JNI",                       # Java Native Interface (JVM ↔ C/C++)
    "Erlang_NIF",                # Erlang NIF (Native Implemented Functions, C extension)
    "Erlang_port",               # Erlang port (external OS process bridge)
    # WebAssembly
    "WASI",                      # WebAssembly System Interface (capability-based OS API)
})

# F-CONTROL — control flow mechanisms
F_CONTROL: FrozenSet[str] = frozenset({
    # Exceptions
    "exceptions",                # structured exception handling
    "imprecise_exceptions",      # Haskell-style async/imprecise exceptions
    "setjmp_longjmp",            # C non-local jumps
    "signals",                   # POSIX signal handling
    # Continuation / CPS
    "continuations",             # first-class continuations
    "CPS_transform",             # CPS used internally by compiler
    "delimited_continuations",
    # Generators / coroutines
    "generators",
    "coroutines",
    "async_coroutines",
    # Lazy / thunk
    "lazy_evaluation",           # lazy-by-default thunk evaluation
    # Logic control
    "unification",               # Prolog unification
    "backtracking",              # depth-first backtracking
    "cut",                       # Prolog cut (!)
    "if_then_else",              # if-then-else with determinism
    "assert_retract",            # dynamic clause manipulation
    "constraints",               # CLP constraint solving
    # Proof / tactic control
    "tactics",                   # Coq/Lean tactic language for proof construction
    "proof_search",              # automated/guided proof search (auto, eauto, etc.)
    "tactic_monad",              # monadic tactic sequencing (Coq Ltac/Ltac2)
    # Pattern matching
    "pattern_matching",          # algebraic data type pattern matching (OCaml, Coq, GHC)
    # Tail calls
    "tail_call_optimisation",    # TCO guaranteed
    "tail_call_absent",          # TCO explicitly not guaranteed
    # Other
    "computed_goto",             # GCC computed goto
    "context_managers",          # Python with-statement
    "STM_retry",                 # STM retry/orElse
    "effect_handlers",           # algebraic effect handlers (OCaml 5)
})

# F-COMPILATION canonical stage names (used as graph nodes)
F_COMPILATION_STAGES: FrozenSet[str] = frozenset({
    # Lexical / parse
    "tokenizer",
    "lexer",
    "parser",
    "macro_expansion",
    # AST / IR construction
    "AST",
    "HIR",                       # high-level IR (GHC Core, etc.)
    "MIR",                       # mid-level IR
    "LIR",                       # low-level IR
    # Semantic analysis
    "renamer",
    "type_checker",
    "desugarer",
    "elaborator",                # Coq elaborator (implicit arg resolution, coercions)
    "borrow_checker",            # Rust borrow/lifetime checker (runs after type_checker)
    # Proof-specific
    "proof_checker",             # Coq kernel proof checker (CIC type theory)
    "term_normaliser",           # reduction to normal form (Coq reduction)
    # Optimisation
    "optimizer",
    "simplifier",
    "peephole_optimizer",
    "inliner",
    "dead_code_eliminator",
    # JIT-specific
    "trace_recorder",            # LuaJIT trace recording
    "jit_compiler",              # JIT native code compilation stage
    "guard_checker",             # JIT guard/side-exit management
    "profiler",                  # HotSpot tiered profiler (C1/C2 tier selection)
    # Lowering / backend
    "lowering",                  # HIR → MIR, Core → STG, etc.
    "instruction_selector",
    "register_allocator",
    "code_generator",
    # Output
    "assembler",
    "linker",
    "bytecode_emitter",
    "object_file_emitter",
    # Serialisation
    "marshal",                   # .pyc marshal, etc.
    # Dynamic
    "dynamic_loader",
    "assert_retract_engine",     # Prolog dynamic clause store
    "indexer",                   # Prolog first-argument indexing
    # Extraction (Coq)
    "extractor",                 # Coq extraction to target language
})

# ---------------------------------------------------------------------------
# Registry — maps dimension ID → frozenset of canonical terms
# ---------------------------------------------------------------------------

TAXONOMY: Dict[str, FrozenSet[str]] = {
    "F-PARADIGM":    F_PARADIGM,
    "F-EXECUTION":   F_EXECUTION,
    "F-TYPING":      F_TYPING,
    "F-MEMORY":      F_MEMORY,
    "F-CONCURRENCY": F_CONCURRENCY,
    "F-INTEROP":     F_INTEROP,
    "F-COMPILATION": F_COMPILATION_STAGES,  # stage names only
    "F-CONTROL":     F_CONTROL,
}


def get_vocabulary_for_dimension(dimension_id: str) -> tuple:
    """
    Return an OrderedVocabulary (sorted tuple) for the given dimension ID.

    Used by embed.encode_record when no explicit vocabulary is provided.
    Returns an empty tuple if the dimension has no taxonomy entry.
    """
    vocab = TAXONOMY.get(dimension_id)
    if vocab is None:
        return ()
    return tuple(sorted(vocab))


def unknown_terms(dimension_id: str, terms) -> list[str]:
    """
    Return any terms not present in the canonical taxonomy for a dimension.

    ``terms`` may be a list, set, frozenset, or single string.
    Returns an empty list if the dimension has no taxonomy or all terms match.
    """
    vocab = TAXONOMY.get(dimension_id)
    if vocab is None:
        return []
    if isinstance(terms, str):
        terms = [terms]
    return [t for t in terms if t not in vocab]
