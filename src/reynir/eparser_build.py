"""

    Greynir: Natural language processing for Icelandic

    CFFI builder for _eparser module

    Copyright © 2026 Miðeind ehf.
    Author: Vilhjálmur Þorsteinsson

    This software is licensed under the MIT License:

        Permission is hereby granted, free of charge, to any person
        obtaining a copy of this software and associated documentation
        files (the "Software"), to deal in the Software without restriction,
        including without limitation the rights to use, copy, modify, merge,
        publish, distribute, sublicense, and/or sell copies of the Software,
        and to permit persons to whom the Software is furnished to do so,
        subject to the following conditions:

        The above copyright notice and this permission notice shall be
        included in all copies or substantial portions of the Software.

        THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
        EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
        MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
        IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
        CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
        TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
        SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

    This module only runs at setup/installation time. It is invoked
    from setup.py as requested by the cffi_modules=[] parameter of the
    setup() function. It causes the _eparser.*.so CFFI wrapper library
    to be built from the C++ sources in this directory (eparser.cpp has
    an overview of them). The declarations below are those of the
    functions in eparser_api.cpp, and must be kept in step with them.

"""

import os
import platform
import sysconfig
import cffi

# Don't change the name of this variable unless you
# change it in setup.py as well
ffibuilder = cffi.FFI()

WINDOWS = platform.system() == "Windows"
MACOS = platform.system() == "Darwin"
IMPLEMENTATION = platform.python_implementation()
FREE_THREADED = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))

# What follows is the actual Python-wrapped C interface to eparser.*.so

declarations = """

    typedef unsigned int UINT;
    typedef int INT;
    typedef int BOOL; // Different from C++
    typedef char CHAR;
    typedef unsigned char BYTE;

    struct Grammar {
        UINT nNonterminals;   // Number of nonterminals
        UINT nTerminals;      // Number of terminals (indexed from 1)
        INT iRoot;            // Index of root nonterminal (negative)
    };

    struct Parser {
        struct Grammar* pGrammar;
    };

    struct Production {
        UINT nId;
        UINT nPriority;
        UINT n;
        INT* pList;
    };

    struct Label {
        INT iNt;
        UINT nDot;
        struct Production* pProd;
        UINT nI;
        UINT nJ;
    };

    struct FamilyEntry {
        struct Production* pProd;
        struct Node* p1;
        struct Node* p2;
        struct FamilyEntry* pNext;
    };

    struct Node {
        struct Label label;
        struct FamilyEntry* pHead;
        void* pForest;
    };

    struct Reduction {
        UINT nStart;
        UINT nEnd;
        UINT nOptions;
        const INT* pnOptions;
        UINT nCombBytes;
        const BYTE* pbComb;
        INT nScore;
        UINT nOut;
        const INT* pnOut;
        // (Further members are private to the C++ side)
    };

    typedef BOOL (*MatchingFunc)(UINT nHandle, UINT nToken, UINT nTerminal);
    typedef BYTE* (*AllocFunc)(UINT nHandle, UINT nToken, UINT nSize);
    typedef const BYTE* (*MeaningsFunc)(UINT nHandle, UINT nToken);
    typedef INT (*PrepBonusFunc)(UINT nHandle, UINT nPrepTerminal, UINT nPrepToken,
        UINT nVerbTerminal, UINT nVerbToken);
    typedef INT (*ParticleBonusFunc)(UINT nHandle, UINT nParticleToken,
        const UINT* pnVerbs, UINT nVerbs);

    struct Node* earleyParse(struct Parser*, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken);
    struct Node* earleyParseEx(struct Parser*, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken,
        BYTE* const* ppCaches, const BYTE* const* ppTokenRecs);
    struct Grammar* newGrammar(const CHAR* pszGrammarFile);
    void deleteGrammar(struct Grammar*);
    struct Parser* newParser(struct Grammar*, MatchingFunc fpMatcher, AllocFunc fpAlloc);
    void deleteParser(struct Parser*);
    void deleteForest(struct Node*);
    void dumpForest(struct Node*, struct Grammar*);
    UINT numCombinations(struct Node*);

    void setMatchingTable(struct Parser*, const BYTE* pSpecs, UINT nSpecs,
        MeaningsFunc fpMeanings, const BYTE* pMasks, BOOL bParity);
    UINT getParityMismatches(struct Parser*);
    void setLookahead(struct Parser*, BOOL);
    INT nativeMatch(struct Parser*, const BYTE* pTokenRec, UINT nTerminal);
    void prefillMatchCache(struct Parser*, BYTE* abCache, const BYTE* pTokenRec);

    void setReducerTables(struct Parser*,
        const UINT* pnNtFlags, const INT* pnNtScores, UINT nNonterminals,
        const BYTE* pbTermFlags, UINT nTerminals,
        PrepBonusFunc fpPrepBonus, ParticleBonusFunc fpParticleBonus,
        INT nPrepBonus, INT nLengthFactor);
    struct Reduction* reduceStart(struct Parser*, struct Node* pRoot);
    BOOL reduceFinish(struct Reduction*, const INT* pnScores, UINT nHandle);

    void printAllocationReport(void);

"""

# Declare the Python callbacks from fastparser.py that will be called by the C code
# See: https://cffi.readthedocs.io/en/latest/using.html#extern-python-new-style-callbacks

callbacks = """

    extern "Python" BOOL matching_func(UINT, UINT, UINT);
    extern "Python" BYTE* alloc_func(UINT, UINT, UINT);
    extern "Python" const BYTE* meanings_func(UINT, UINT);
    extern "Python" INT prep_bonus_func(UINT, UINT, UINT, UINT, UINT);
    extern "Python" INT particle_bonus_func(UINT, UINT, const UINT*, UINT);

"""

# Do the magic CFFI incantations necessary to get CFFI and setuptools
# to compile the C++ sources at setup time, generate a .so library and
# wrap it so that it is callable from Python and PyPy as _eparser

if WINDOWS:
    extra_compile_args = ["/Zc:offsetof-"]
elif MACOS:
    os.environ["CFLAGS"] = "-stdlib=libc++"  # Fixes PyPy build on macOS 10.15.6+
    os.environ["MACOSX_DEPLOYMENT_TARGET"] = "10.9"
    extra_compile_args = ["-mmacosx-version-min=10.9", "-stdlib=libc++", "-std=c++11"]
else:
    # -fno-semantic-interposition: in a shared library, GCC must otherwise
    # assume that any function with external linkage can be replaced at
    # load time (ELF symbol interposition), which keeps it from inlining
    # the small functions on the hot path of the parser core, or even
    # calling them directly. This flag alone makes the core about a fifth
    # faster; see doc/earley-core-performance.md.
    extra_compile_args = ["-std=c++11", "-fno-semantic-interposition"]

if not WINDOWS:
    # setuptools compiles C++ with CXXFLAGS, or else the CFLAGS of the Python
    # build, plus CPPFLAGS. Without an optimization level there (e.g. on
    # Gentoo, or with CXXFLAGS set), the parser core would be built at -O0.
    _flags = " ".join(
        (
            # (An interpreter may have no CFLAGS on record)
            os.environ.get("CXXFLAGS", sysconfig.get_config_var("CFLAGS") or ""),
            os.environ.get("CPPFLAGS", ""),
        )
    )
    if not any(f.startswith("-O") for f in _flags.split()):
        extra_compile_args.append("-O2")

# On some systems, the linker needs to be told to use the C++ compiler
# due to changes in the default behaviour of distutils/setuptools, which
# otherwise link the C++ extension with the C driver and omit libstdc++,
# causing an "undefined symbol: __gxx_personality_v0" ImportError at runtime.
if IMPLEMENTATION == "PyPy":
    os.environ["LDCXXSHARED"] = "c++ -shared"
elif not WINDOWS and not MACOS:
    os.environ.setdefault("LDSHARED", "c++ -shared")
    os.environ.setdefault("LDCXXSHARED", "c++ -shared")

# Compile the extension against the stable ABI (Py_LIMITED_API) on
# CPython, producing an _eparser.abi3.so module usable on any CPython
# version >= 3.10. The matching cp310-abi3 wheel tag is set via the
# bdist_wheel py_limited_api option in setup.py. Neither PyPy nor
# free-threaded CPython supports the stable ABI.
py_limited_api = "cp310" if IMPLEMENTATION == "CPython" and not FREE_THREADED else False

ffibuilder.cdef(declarations + callbacks)

ffibuilder.set_source(
    "reynir._eparser",
    # The module is written in C++ but must export a pure C interface
    # (eparser_api.cpp). This is the reason for the "extern 'C' { ... }" wrapper.
    'extern "C" {\n' + declarations + "\n}\n",
    source_extension=".cpp",
    sources=[
        "src/reynir/eparser_api.cpp",
        "src/reynir/eparser.cpp",
        "src/reynir/ememory.cpp",
        "src/reynir/egrammar.cpp",
        "src/reynir/eforest.cpp",
        "src/reynir/ematcher.cpp",
        "src/reynir/ereducer.cpp",
    ],
    extra_compile_args=extra_compile_args,
    py_limited_api=py_limited_api,
)

if __name__ == "__main__":
    ffibuilder.compile(verbose=True)
