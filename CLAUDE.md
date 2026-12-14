# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

GreynirEngine (PyPI package name: `reynir`, imported as `reynir`) is an NLP engine
for parsing Icelandic text into sentence trees. It combines a hand-written
context-free grammar for Icelandic with a C++ Earley-Scott parser core, wrapped
via CFFI. Source lives in `src/reynir/`. Supports CPython 3.10+ (free-threaded
from 3.14t) and PyPy 3.11+.

## Commands

The project uses [uv](https://docs.astral.sh/uv/) with a committed `uv.lock`.
The dev dependencies (pytest, ruff, mypy, ...) are in `pyproject.toml` twice,
with the same content: as the `dev` dependency group, which a plain `uv sync`
installs, and as the `dev` extra, for `uv sync --extra dev` and
`pip install -e ".[dev]"`. Keep the two lists in step.

```sh
# Set up the dev environment (installs dev deps from uv.lock and
# compiles the C++ parser extension via CFFI)
uv sync

# Run all tests
uv run pytest

# Run a single test file / single test
uv run pytest test/test_parse.py
uv run pytest test/test_parse.py::test_long_parse

# Lint (CI runs this)
uv run ruff check src/reynir

# Type check (config in pyproject.toml [tool.mypy]; runs as a CI gate
# on non-PyPy jobs, so it must stay clean)
uv run mypy src/reynir

# Run each test in 8 threads at once on free-threaded Python, as CI does
# on 3.14t and 3.15t (tests that use monkeypatch or capfd, or are marked
# thread_unsafe, run in one thread)
UV_PROJECT_ENVIRONMENT=.venv-3.14t uv run --python 3.14t pytest --parallel-threads=8

# Benchmark parsing speed (total and C++ core time, cold and warm)
uv run python benchmarks/bench_parse.py

# Digest of the parse forest of each sentence, for verifying that a
# change to the C++ core leaves its output unchanged (run before and
# after, and diff the outputs). With --unordered, the digests don't
# depend on the order of the families of children of each node.
uv run python benchmarks/bench_parse.py --digest
uv run python benchmarks/bench_parse.py --digest --unordered

# Build the documentation in doc/ (Sphinx, Python 3.11+; not a CI job).
# greynir.is/doc/ is such a build, served by GreynirServer's nginx
uv run --no-project --with sphinx python -m sphinx -W -b html doc /tmp/reynir-doc
```

After changing the C++ sources (`src/reynir/e*.cpp` and `e*.h`) or
`eparser_build.py`, force a rebuild of the `_eparser` CFFI extension with
`uv sync --reinstall-package reynir` (it is compiled at install time; see
`setup.py`, which exists only for the `cffi_modules` hook — all other
metadata is in `pyproject.toml`). For builds with sanitizers, assertions
or a trace, and for builds that are to be timed, see `doc/internals.md`.

Environment variables that switch the C++ fast paths off or check them
against the Python implementations (all results must be the same either
way; only the speed differs):

| Variable | Effect |
|---|---|
| `GREYNIR_DISABLE_CPP_MATCHING` | Match tokens with terminals in Python only |
| `GREYNIR_MATCHING_PARITY` | Match both ways; count differences in `Fast_Parser.parity_mismatches` |
| `GREYNIR_DISABLE_CPP_REDUCER` | Convert and reduce the parse forest in Python |
| `GREYNIR_REDUCER_PARITY` | Reduce both ways; count differences in `Reducer.parity_mismatches` |
| `GREYNIR_DISABLE_LOOKAHEAD` | Turn off the lookahead filter of the parser core |

## Where the detail is

This file is loaded into every session, so it has the overview and the
rules that always apply. The particulars are in `doc/`. **Read the
matching file before working in its area**; do not guess from the
summary here.

| File in `doc/` | Read it before |
|---|---|
| `internals.md` | changing `grammar.py` or the binary grammar, the C++ core (`e*.cpp`), the matching of tokens with terminals (`binparser.py`, `ematcher.cpp`), the caches of the parser, anything that touches threads, or the reducer (`reducer.py`, `ereducer.cpp`) |
| `backlog.md` | changing the grammar, `config/*.conf` or the scoring: what has been done in each area and what it taught, with figures, what was tried and dropped, and what is left (the index is below) |
| `earley-core-performance.md` | performance work on the core, the reducer or the matching; comparing the speed of two versions (end of section 13) |
| `cpp-matching-design.md` | changing native matching |

**Keeping them current:** record finished work in `doc/backlog.md` (what
was done, the figures before and after, what was tried and dropped, what
is left) and particulars of the implementation in `doc/internals.md`.
Change this file only for a rule that every session needs, a command or
the index.

## Architecture

The parsing pipeline, orchestrated by the `Greynir` class in `reynir.py`
(`parse()`, `parse_single()`, `submit()`):

1. **Tokenization** — the external `tokenizer` package splits text into tokens;
   `bintokenizer.py` is a dictionary-aware layer that annotates each token with
   its possible meanings from BÍN (the Database of Icelandic Morphology), via
   `bindb.py`, which wraps the external `islenska`/BinPackage vocabulary database.
   `GreynirBin.lookup_g()` caches its results (up to 20,000 words), as the
   lookup of a word is much more work than fetching its entries; the
   cached tuples are shared between callers.

2. **Grammar** — `Greynir.grammar` is a ~9,000-line CFG for Icelandic in extended
   BNF, read by `grammar.py`. It is compiled to a binary form
   (`Greynir.grammar.bin`, gitignored) automatically at runtime, whenever
   the grammar file is newer or the binary is not what the grammar
   compiles to. The binary is a pure function of the grammar text: nothing
   in `grammar.py` that decides the order or numbering of productions may
   iterate over a set. The lowest production index wins exact score ties
   in the reducer.

3. **Parsing** — `fastparser.py` (`Fast_Parser`) wraps the C++ Earley-Scott
   parser (`eparser.cpp`) through the `_eparser` CFFI extension, producing a
   parse forest (SPPF) of all possible parses. `binparser.py` (`BIN_Parser`)
   maps BÍN token meanings to grammar terminals (e.g. `no_et_nf_kvk` = noun,
   singular, nominative, feminine); terminal matching logic lives here.
   `baseparser.py` holds a pure-Python reference parser. `incparser.py`
   handles incremental parsing of token streams by paragraph/sentence.
   The C++ module is in `src/reynir/e*.cpp` and `e*.h`, a file for each
   concern (the top of `eparser.cpp` has the list); `eparser_api.cpp` has
   every function that Python calls, which the declarations in
   `eparser_build.py` mirror, and a new `.cpp` file goes in the `sources`
   list there. `test/test_earley_core.py` tests the core in isolation
   with synthetic grammars.
   - A change to the core may alter the order of the families in the
     forest, but must leave its content intact, as must the lookahead
     filter: check with `bench_parse.py --digest --unordered` before and
     after, and compare the final trees of a larger sample.
   - Nearly all matches of words are decided natively in the core. **The
     native matchers replicate the Python ones in `binparser.py`
     (`WordMatchers`, `BIN_Token.verb_matches()`): a change to the matching
     logic there must be made in `evalMatch()`/`verbMatchMeaning()` in
     `ematcher.cpp`, or in the tables, as well.** `GREYNIR_MATCHING_PARITY=1`
     compares the two for every match that the parser evaluates, and
     `test/test_native_matching.py` for all terminals. The hooks that a
     class derived from `BIN_Token` overrides (as in GreynirCorrect) must
     be pure functions of their arguments.
   - Parses run concurrently in threads and share the caches of their
     parser, into whose buffers the core points: a buffer must never be
     replaced while a parse may use it, and code that runs per instance
     or per parse must not assign to class attributes.
     `test/test_threads.py` checks parses in threads against serial ones.

4. **Reduction** — `reducer.py` scores the parse forest and reduces it to the
   single most likely tree, using preferences from `config/Prefs.conf`,
   production priorities and `$score()` pragmas in the grammar,
   verb-preposition matching driven by `config/Verbs.conf`, and
   noun-preposition matching driven by `config/NounPredicates.conf` and
   `config/NounPrepositions.conf` (a preposition in a phrase attached to
   a noun phrase gets a bonus if the head noun of that phrase takes it).
   `Reducer.parse_and_reduce()` is what `Greynir` and `IncrementalParser`
   call: it parses and reduces in one go, with the forest staying in C++
   (`ereducer.cpp`). The scores of token/terminal matches and the
   verb/preposition, noun/preposition and verb/particle bonuses are
   still calculated in Python, through callbacks. The older route -
   `Fast_Parser.go()`, `Fast_Parser.num_combinations()`,
   `Reducer.go_with_score()` - does the same in Python on a forest of
   `Node` objects; it remains as public API, as the reference
   implementation and as the fallback. **The two must give identical
   results, down to the score of each node: a change to the scoring or
   reduction logic in `reducer.py`, or to `Node.from_c_node()`, must be
   made in `ereducer.cpp` as well.** `test/test_reducer.py` compares them
   on pseudo-random grammars; run a larger sample of real text with
   `GREYNIR_REDUCER_PARITY=1` after such a change.

5. **Output/API** — `simpletree.py` provides `SimpleTree`, the simplified tree
   API users interact with (`.tree.S.IP.NP_SUBJ`, `.lemmas`, `.nouns`, `.flat`,
   etc.). `matcher.py` implements pattern matching over these trees.
   `nounphrase.py` provides the `NounPhrase` class with case inflection through
   `__format__` (e.g. `f"{np:þgf}"`). `lemmatize.py`, `verbframe.py` and
   `ifdtagger.py` provide lemmatization, verb frames and IFD-style POS tagging.

Supporting data:

- `src/reynir/config/*.conf` — linguistic configuration (verbs with their
  argument cases and prepositions, phrase preferences, name preferences,
  adjective/noun predicates, etc.), loaded by `settings.py`.
- `src/reynir/resources/ord*.csv` — vocabulary additions layered on top of BÍN.

The public API is defined by the exports in `src/reynir/__init__.py`.
`Reynir` is retained as a compatibility alias for `Greynir`.

## Conventions

- Grammar terminal and category names are Icelandic abbreviations (`no`=noun,
  `so`=verb, `nf`/`þf`/`þgf`/`ef`=cases, `et`/`ft`=number, `kk`/`kvk`/`hk`=gender);
  these appear throughout the code, tests and grammar files.
- In the grammar, single-value variants ("eins gildis tilbrigði", e.g.
  `/p3 = p3`, `/et = et`) pin a nonterminal reference to one fixed variant
  value: `Tilvísunarsetning/tala/p3/kyn` unifies with the `p3` slice of a
  `/tala/pers/kyn` definition, since variant expansion is purely textual
  name generation. The value must be declared as a variant first.
- A lemma literal with the variant `_ángr` (`'stig:hk'_et_þgf_ángr`) does
  not match a form with the definite article ("stigi", not "stiginu");
  without it, and without `_gr`, both match. Only lemma literals take it
  (a `GrammarError` otherwise). It is matched natively (`TF_NO_ARTICLE`)
  and is not in the terminal names of the simple tree
  (`simplify_terminal()`).
- Ruff line length is 88; `E731` (lambda assignment) is ignored.
- CI (`.github/workflows/python-package.yml`) runs ruff + pytest via
  `uv sync --locked` on Python 3.10–3.15, free-threaded 3.14t and 3.15t
  (also with `--parallel-threads=8`) and PyPy 3.11 on Linux, plus one
  job each on Windows and macOS. Wheels are built on tag push via pinned
  cibuildwheel versions (`cp310` abi3 wheel for CPython, version-specific
  for free-threaded CPython and for PyPy, as both pp73 and pp80; no PyPy
  wheels for x86_64 macOS). Check a change to `wheels.yml` by pushing a
  tag that contains `test`: the wheels are built and tested, but not
  published.
- The `old/` and `build/` directories contain legacy/build artifacts — do not
  edit code there.

## Working on the grammar and the configuration

- Measure before and after a change, on text that the change was not
  written for: the sentences that do not parse and the trees that change
  in the fixed sample of 5,000 news sentences, the distance from the gold
  standard of GreynirCorpus (the 4,500 development trees; keep the 500
  test trees for final figures), and a sample of sentences with the
  construction itself. The data and the scripts are outside the
  repository; ask for the coverage study.
- A score that ties exactly is settled by the lowest production index
  and then by the order of the families in the forest, which shifts when
  nonterminals are added: give the reading that should win a score.
- A verb that is not in `Verbs.conf` only matches terminals without
  arguments. A frame without arguments competes with the transitive one
  and lets the `-andi` form be read as a present participle; a frame
  with a fixed noun or a clause is not used by the parser.
- A static phrase (`Phrases.conf`) is taken before the grammar sees the
  words, so it must be right wherever the words occur.
- A new nonterminal that is to be a node of the simple tree needs an
  entry in `_DEFAULT_NT_MAP` in `simpletree.py`; one on the path from a
  noun to its noun phrase needs the `noun_head` tag, or the nouns below
  it get no noun/preposition bonus.
- A census verdict that a rule "never wins in N sentences" is not proof
  of dead grammar: probe the rule with the construction that it targets
  before deleting it.

## Backlog: the sections of `doc/backlog.md`

*Measurements*

- Sentences that do not parse — the figures per version, and the kinds
  of gaps behind them.
- Sentences that parse wrongly — the gold standard, the largest kinds of
  difference, "á" as a verb.
- greynir.is as it counts — the held-out sample, the rate in
  production and what its failures are, a diagnosis of 400 of them.
- What GreynirCorrect's annotations show — the tree-based annotations
  of the sample judged, and the gaps of this grammar behind them.

*Grammar and parse quality, by area*

- Names — capitalized words, static phrases, neuter first names,
  `[ambiguous_names]`.
- Dates, numbers and measures — ranges, fractions, differences before
  "á eftir" and comparatives, amounts and percentages.
- Fixed phrases and verb frames — and what the work taught about
  `Verbs.conf`, `Phrases.conf` and `AdjectivePredicates.conf`.
- Misread phrases, the adverb "þá" and missing patterns — `<<<<` in
  `Prefs.conf`, `ÞáAtv`, ambiguous phrases, reciprocals, clefts.
- "til stuðnings sjúklingum" and the prepositions of passive participles.
- Imperatives — "vinsamlegast", a clause in front, "endurræsa".
- Oblique subjects, verbs without a subject, "sjálfur", dash and
  colon — the middle voice as a verb of its own in `[verb_subjects]`.
- PP attachment, what is left.
- The noun/preposition table — the audit of `NounPrepositions.conf`.
- Coverage clusters; Relative clauses; Question clauses; Reflexive
  agreement; Ties left to the family order; Scoring (present
  participles); Grammar hygiene, round 2; Method note.

*Other open items*

- Performance — what remains, and how to compare two versions.
- Threads — freeing the shared grammar while other threads parse.
- Python 3.10 — two filelock versions until it is dropped.
