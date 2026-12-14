# Notes on the internals

What to know before changing the grammar reader, the C++ parser core,
the matching of tokens with terminals, or the reducer. `CLAUDE.md` has
the overview of the pipeline and the rules that apply everywhere; this
file has the particulars of each part. `earley-core-performance.md`
and `cpp-matching-design.md` go deeper into the core and the native
matching.

## Building the extension

After changing the C++ sources (`src/reynir/e*.cpp` and `e*.h`) or
`eparser_build.py`, force a rebuild of the `_eparser` CFFI
extension with
`uv sync --reinstall-package reynir` (the extension is compiled at install
time; see `setup.py`, which exists only for the `cffi_modules` hook — all
other metadata is in `pyproject.toml`). Extra compiler flags for
such a build (sanitizers, `-DEPARSER_ASSERT -UNDEBUG` to enable the
assertions of the core, `-DDEBUG -UNDEBUG` for a trace of each parse) go
in `CXXFLAGS`, not `CFLAGS`, and need `--no-cache`. `CXXFLAGS` replaces
the flags of the Python build, which has `-O3`: for a build that is to
be timed, pass those along (`sysconfig.get_config_var("CFLAGS")`).

## The binary grammar

`Greynir.grammar` is a ~9,000-line CFG for Icelandic in extended
BNF, read by `grammar.py`. It is compiled to a binary form
(`Greynir.grammar.bin`, gitignored) automatically at runtime whenever the
source grammar file is newer, or the binary is not what the grammar
compiles to (`Grammar._binary_is_current()` compares the two every time
a grammar is read: the binary is not among the installed files, so an
upgrade leaves the old one in place, and an installer may give the new
grammar file an older time stamp than it has). The binary is written
atomically (temp file + `os.replace`), and regeneration is serialized
across processes with a `filelock` lock file next to the binary
(`Greynir.grammar.bin.lock`); acquisition times out with a
`GrammarError` instead of hanging. The lock is only taken when the
binary is missing or older than the grammar file — the warm path is
lock-free, guarded only by an in-process `threading.Lock` protecting the
class-level grammar caches (a newer binary with the wrong content is
replaced without the lock). The binary is a pure function
of the grammar text (`test/test_binary_grammar.py` compiles it under two
hash seeds): nothing in `grammar.py` that decides the order or numbering
of productions may iterate over a set. A rule's free variants (those not
in its nonterminal) expand to productions in order of first appearance,
the first one varying fastest; the lowest production index wins exact
score ties in the reducer.

## The parser and the files of the C++ module

`fastparser.py` (`Fast_Parser`) wraps the C++ Earley-Scott
parser (`eparser.cpp`) through the `_eparser` CFFI extension, producing a
parse forest (SPPF) of all possible parses. `binparser.py` (`BIN_Parser`)
maps BÍN token meanings to grammar terminals (e.g. `no_et_nf_kvk` = noun,
singular, nominative, feminine); terminal matching logic lives here.
`baseparser.py` holds a pure-Python reference parser. `incparser.py`
handles incremental parsing of token streams by paragraph/sentence.
The C++ module is in `src/reynir/e*.cpp` and `e*.h`, a file for each
concern (the top of `eparser.cpp` has the list): `eparser.cpp` is the
algorithm itself (`ParseRun` is one parse, with the predictor, the
completer and the scanner as methods; `Parser` is what parses share),
`egrammar` the grammar and its lookahead tables, `eforest` the parse
forest, `ematcher` native matching (`Matcher`), `ereducer` the
reducer, `ememory` the pools, and `eparser_api.cpp` every function
that Python calls, which the declarations in `eparser_build.py`
mirror. The build has no link-time optimization, so a call into
another file is never inlined: what is called for every state belongs
in `eparser.cpp` or in a header. A new `.cpp` file goes in the
`sources` list of `eparser_build.py`.

## The order of states, the forest and the pools

The core processes the states of an Earley column in the order in
which they are added (`Column::nextState()`), which determines the
order of families in the forest and thereby the outcome of those exact
score ties in the reducer that its content-based family key
(production index and child spans; see `start_family()` in
`reducer.py`) does not settle. A change to the core may alter that
order, but must leave the content of the forest intact: check with
`bench_parse.py --digest --unordered` before and after, and compare
the final trees of a larger sample. Forest nodes live in a per-parse
arena (`Forest`) that is freed as a whole by `deleteForest()`. The
arena, the states and the arrays of the columns are in blocks from
pools that are kept between parses (`BlockPool`; section 13 of the
performance document): a block is never initialized, and code on the
hot path that obtains one must do so in a function of its own
(`StateStore::addChunk()`). The buffers of the tokens that have been seen before
(matching cache, matching data) are handed to the core when it is called
(`ParseJob.known_buffers()`, `earleyParseEx()`); it asks for the
others through callbacks (`alloc_func()`, `meanings_func()`). See
`earley-core-performance.md`; `test/test_earley_core.py` tests the
core in isolation with synthetic grammars.

## Lookahead and native matching

The core has a lookahead filter: a state is only created if what
follows its dot can begin with the current token or derive nothing
(`ParseRun::viable()`; the filters and the classes of nonterminals that
it uses are calculated in `Grammar::analyze()` when a grammar is
loaded). It must not change the content of the forest, nor the token
index that a failed parse reports. Token/terminal matches and
"can this class of nonterminals begin with this token" are cached per
distinct token (by `BIN_Token.key`), two bits each, in
`Fast_Parser._matching_cache`. Nearly all matches of words are decided
natively in the core (`cpp-matching-design.md`, and section 10 of
the performance document), from tables built in `binparser.py`
(`build_matching_table()`, `encode_token_matching_data()`). **The
native matchers replicate the Python ones in `binparser.py`
(`WordMatchers`, `BIN_Token.verb_matches()`): a change to the matching
logic there must be made in `evalMatch()`/`verbMatchMeaning()` in
`ematcher.cpp`, or in the tables, as well.** `GREYNIR_MATCHING_PARITY=1`
compares the two for every match that the parser evaluates, and
`test/test_native_matching.py` for all terminals. Native matching also
applies to parsers whose tokens are of a class derived from `BIN_Token`
that only overrides the hooks that `BIN_Token.verb_matches()` calls, as
in GreynirCorrect (`Fast_Parser._native_token_class()`); the hooks are
consulted when the matching data of a token is created
(`_verb_profile()`), so they must be pure functions of their arguments.

The subject of a verb in the middle voice is that of the middle-voice
verb: `BIN_Token.subject_verb()` gives the name under which a form is
looked up in `[verb_subjects]` of `Verbs.conf` ("takast" for a
middle-voice form of "taka", but the lemma itself for a past
participle), and both `verb_matches()` and `_verb_profile()` use it,
so the native tables follow without a change to the C++ code. BÍN
marks the impersonal finite forms (`OP-ÞGF-MM-...`) but not the
infinitive or the supine, so "Honum mun takast þetta" rests on the
list in `Verbs.conf` alone. A terminal with a subject and an argument
(`so_1_nf_subj_op_þgf`) takes its frame from the middle-voice verb as
well ("takast |nf").

## Threads

Parses run concurrently in threads: the core always did (cffi releases
the GIL around it), and on free-threaded Python the callbacks do too.
The caches of a parser are shared by its parses and the core points into
their buffers, so a buffer must never be replaced while a parse may use
it (`setdefault()` in `ParseJob.alloc_cache()` and
`token_matching_data()`; a full cache is replaced, not cleared).
Grammars are read one at a time (`Grammar._read_lock`), as their items
are numbered from class-level counters. Those counters are
`itertools.count` objects: code that runs per instance or per parse must
not assign to class attributes, as after 1,000 modifications a class
loses CPython's type cache, and on free-threaded Python its attribute
lookups then contend for an interpreter-wide lock (parsing in 16 threads
was slower than in 8). `test/test_threads.py` checks parses in threads
against serial ones.

## The reducer: scoring, and the head noun of a noun phrase

`reducer.py` scores the parse forest and reduces it to the
single most likely tree, using preferences from `config/Prefs.conf`,
production priorities and `$score()` pragmas in the grammar,
verb-preposition matching driven by `config/Verbs.conf`, and
noun-preposition matching driven by `config/NounPredicates.conf` and
`config/NounPrepositions.conf`: a preposition in a phrase attached to
a noun phrase (`FsRunaEftirNl`, tagged `noun_prep_scope`) gets a bonus
if the head noun of that phrase takes it (`noun_prep_bonus()`;
strong entries outweigh a verb that lists the preposition, entries
marked `$weak` do not). The head noun is found as verbs are: a noun
terminal passes its match up the tree, through noun phrase
nonterminals (`Nl*`), those tagged `noun_head` (`Fyrirbæri` and what
is below it) and the nonterminals that the grammar reader makes for
`X?`, `X*` and `X+`; all others drop it, so the noun of a possessor
or a relative clause does not get out. What the children of a family
have yielded so far is the "current noun" of the children that
follow, and a `noun_prep_scope` node makes its bonus zone of it. So
the noun is the word as it is read in that tree ("sig" as a pronoun
yields nothing), and it need not stand directly before the phrase
("áhrif stjórnvalda á málið"). Three rules, set against the gold
standard: only the first phrase of a run is scored against the head
("lögreglan í Mehamn í Noregi": the second belongs to the nearer
noun three times in four); the bonus is one lower when the noun is
not directly before the preposition, so the nearer of two equally
strong nouns wins; and a phrase on a noun phrase without a head noun
(a name, a pronoun) gets a penalty (`_NOUN_PREP_NO_HEAD_PENALTY`).
A new nonterminal on the path from a noun to its noun phrase needs
the `noun_head` tag, or the nouns below it get no bonus.

## The two reducers

`Reducer.parse_and_reduce()` is what `Greynir` and `IncrementalParser`
call: it parses and reduces in one go, with the forest staying in C++
(`ereducer.cpp`) and Python objects only created for the nodes of the
winning tree (`Node.from_serialized()`). The scores of token/terminal
matches are still calculated in Python (`Reducer._score_options()`), as
are the verb/preposition, noun/preposition and verb/particle bonuses,
through callbacks (the noun/preposition bonus goes through the
verb/preposition callback, with the terminal and the token of the
noun in place of the verb's; terminal 0 stands for no head noun).
The older route - `Fast_Parser.go()`, `Fast_Parser.num_combinations()`,
`Reducer.go_with_score()` - does the same in Python on a forest of
`Node` objects; it remains as public API, as the reference
implementation and as the fallback (for forests with cycles or deeper
than 1,000 levels, and when a derived class overrides what the C++
code replicates). **The two must give identical results, down to the
score of each node: a change to the scoring or reduction logic in
`reducer.py`, or to `Node.from_c_node()`, must be made in
`ereducer.cpp` as well.** `test/test_reducer.py` compares them on
pseudo-random grammars; run a larger sample of real text with
`GREYNIR_REDUCER_PARITY=1` after such a change.
