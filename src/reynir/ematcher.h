/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: native matching of tokens with terminals

   Copyright © 2026 Miðeind ehf.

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

   Whether a terminal of the grammar matches a token is decided in Python
   (binparser.py), by matchers that know the vocabulary. The parser asks
   that question about half a million times for a page of new text, so
   most of the answers are worked out here instead, from two kinds of
   data that Python prepares:

   * a table with a TerminalSpec for each terminal of the grammar
     (build_matching_table() in binparser.py), and
   * for each token, a TokenRec with a MeaningRec for each of its meanings
     (encode_token_matching_data() there).

   A Matcher holds the table and answers for a terminal and a token, or
   says that Python must be asked. What it answers must be what the
   Python matchers answer (WordMatchers, BIN_Token.verb_matches()): a
   change to the matching logic there must be made here as well. In parity
   mode both are asked about every match, and differences are counted.

*/

#ifndef EMATCHER_H
#define EMATCHER_H

#include <atomic>
#include <vector>

#include "ebase.h"
#include "ememory.h"


// Provider of packed token matching data (TokenRec header
// followed by MeaningRec entries) for native matching
typedef const BYTE* (*MeaningsFunc)(UINT nHandle, UINT nToken);


// Native token/terminal matching support.
// A table of TerminalSpec entries, built on the Python side by
// build_matching_table() in binparser.py, describes for each terminal
// how the C++ core can decide token/terminal matches natively,
// without calling back into Python. Terminals whose matching semantics
// are not natively encodable are marked T_PYTHON and continue to be
// matched via the MatchingFunc callback. The structure layouts below
// are mirrored byte-for-byte by the Python encoder (little-endian).

// Terminal spec kinds (low byte of TerminalSpec::nKindFlags)
#define T_PYTHON        0  // Always match via the Python callback
#define T_TEXT          1  // Strong literal without category: token text identity
#define T_TEXT_CAT      2  // Strong literal with category
#define T_LEMMA         3  // Lemma literal, with optional category
#define T_CAT_DEFAULT   4  // Category terminal, default matcher semantics
#define T_CAT_MASK      5  // Category terminal, masked fbits test (abfn/pfn)
#define T_CAT_FIRST     6  // Category terminal, category test only (töl)
#define T_CAT_NOUN      7  // Noun terminal (no_...)
#define T_CAT_LO        8  // Adjective terminal (lo_...)
#define T_CAT_AO        9  // Adverb terminal (ao_...)
#define T_CAT_SO       10  // Verb terminal (so_...)

// Terminal spec flags (higher bits of TerminalSpec::nKindFlags)
#define TF_ABBREV        0x0100u  // no_abbrev: matches only meanings without inflection info
#define TF_MM_EXCLUDE    0x0200u  // Verb lemma literal: don't match middle voice (MM)
#define TF_MATCHES_EMPTY 0x0400u  // Terminal matches unknown words (no_..._et_hk without gr)
// The following two flags allow the core to decide that a terminal does
// not match a token, without calling the Python matching function, also
// for terminals that are otherwise matched in Python (T_PYTHON)
#define TF_NO_NONWORD    0x0800u  // Terminal never matches a token that is not a word
#define TF_NEEDS_CAT     0x1000u  // Terminal only matches word meanings of category nCatId
#define TF_SCASE         0x2000u  // Adjective terminal that demands a subject case (nExtra: 0-2)
// For terminals that are matched in Python (T_PYTHON) by a matcher that
// depends on a property of the token (nExtra: its TKF_* flag):
#define TF_NEEDS_FLAG    0x4000u  // Can't match a word with meanings that lacks the flag
#define TF_IS_FLAG       0x8000u  // Matches a word with meanings iff it has the flag
#define TF_NO_ARTICLE    0x10000u // Lemma literal with _ángr: don't match a form with the article

// Verb terminal flags (TerminalSpec::nExtra of a T_CAT_SO terminal)
#define SF_NONE          0x01u  // The terminal has the variant 'none'
#define SF_HAS_NARGS     0x02u  // The first variant is the number of arguments
#define SF_NO_CASES      0x04u  // ...and there are no argument cases (so_0)
#define SF_SUBJ_NARGS    0x08u  // A subj terminal with one argument
#define SF_SUBJ_LAST_EF  0x10u  // The last variant of a subj terminal is 'ef'

// Token header flags (high 16 bits of TokenRec::nCountFlags)
#define TKF_FAST        0x00010000u  // Word token with BÍN meanings: fully matchable natively
#define TKF_EMPTY_WORD  0x00020000u  // Word token without BÍN meanings
#define TKF_NONWORD     0x00040000u  // Not a word token (number, person name, punctuation...)
#define TKF_VERBS       0x00080000u  // The meaning records of verbs have verb profiles
// Properties of a word token with meanings (see _word_token_flags()
// in binparser.py), cf. TF_NEEDS_FLAG and TF_IS_FLAG
#define TKF_PREP        0x00100000u  // Can be a preposition
#define TKF_PROPER      0x00200000u  // Can be a proper name
#define TKF_EO          0x00400000u  // Matches eo terminals
#define TKF_NAME        0x00800000u  // Has a meaning that is a person or family name
#define TKF_PLACE       0x01000000u  // Has a meaning that is a street or place name

// Meaning record flags
#define MF_NO_BEYGING   1u  // Meaning has no inflection info (beyging == "-")
#define MF_NAME_FL      2u  // Meaning fl is 'nafn' or 'ætt' (person names)
#define MF_IS_NOUN      4u  // Meaning ordfl is kk, kvk or hk
#define MF_IS_LO_SO     8u  // Meaning ordfl is lo or so

// Verb meaning flags (MeaningRec::nVerbFlags)
#define VF_STRICTLY_IMPERSONAL   0x01u  // The verb never has a nominative subject
#define VF_CANNOT_BE_IMPERSONAL  0x02u  // The verb form can't match an _op terminal
#define VF_ST                    0x04u  // The inflection string contains 'ST'
#define VF_UNKNOWN               0x08u  // The verb has no frames in Verbs.conf

struct TerminalSpec {
   UINT nKindFlags;    // Kind in low byte, TF_* flags above
   UINT nCatId;        // Category id to compare, or 0
   UINT nLitId;        // Interned literal (lemma/form) id, or 0
   UINT nExtra;        // T_CAT_SO: SF_* flags; T_CAT_LO with TF_SCASE: the subject case
   UINT64 nFbits;      // Required feature bits (T_CAT_SO: all variant bits)
   UINT64 nMask;       // Comparison mask (T_CAT_MASK). T_CAT_SO: the index of
                       // the argument cases in the lowest byte, of the argument
                       // cases of a subj terminal in the next byte, and of
                       // the subject kind in the third byte
};

struct MeaningRec {
   UINT nLemmaId;      // Interned lemma id, or 0
   UINT nCatId;        // Raw category (ordfl) id
   UINT nMappedCatId;  // Terminal-name-mapped category id (kk/kvk/hk -> no)
   UINT nFlags;        // MF_* flags
   UINT64 nFbits;      // Feature bits of this meaning (gender-augmented)
   // The following describe a verb (see _verb_profile() in binparser.py),
   // if the token has TKF_VERBS. For an adjective, nSubjects has a bit
   // for each case (accusative, dative, genitive) that its subject can be in.
   UINT nArgs;         // A bit for each combination of argument cases
                       // that the verb can take, in its voice
   UINT nArgsPlain;    // The same, as subj terminals ask about it
   UINT nSubjects;     // A bit for each kind of subject that the verb can have
   UINT nVerbFlags;    // VF_* flags
};

struct TokenRec {
   UINT nFormId;       // Interned id of the (lower-cased) token text, or 0
   UINT nCountFlags;   // Meaning count in low 16 bits, TKF_* flags above
   // Followed by (nCountFlags & 0xFFFF) MeaningRec entries
};

struct MatchMasks {
   // Bit masks for the feature bit space, passed from Python
   // (the bit layout is defined by BIN_Token.VBIT; see matching_masks()
   // in binparser.py)
   UINT64 genders;
   UINT64 number;
   UINT64 et;
   UINT64 gr;
   UINT64 mm;
   // For verb terminals
   UINT64 ft;
   UINT64 subj;
   UINT64 nh;
   UINT64 gm;
   UINT64 expl;
   UINT64 lhpt;         // Past participle (lhþt)
   UINT64 sagnb;
   UINT64 op;
   UINT64 vb;
   UINT64 bh;
   UINT64 lhnt;         // Present participle: both bits are required
   UINT64 cases;
   UINT64 verbVariants; // Variants of a terminal that the verb form must have
   UINT64 restrictive;  // Variants that the terminal must have if the verb form does
};


class Matcher {

   // Decides whether terminals match tokens, where that can be done
   // without asking Python. A parser has one Matcher, which is shared by
   // its parses in all threads: all that a parse does with it is to read
   // the table, and to count parity mismatches.

private:

   UINT m_nTerminals;          // The number of terminals in the grammar
   TerminalSpec* m_pSpecs;     // Owned copy of the terminal spec table, or NULL
   UINT m_nSpecs;              // Number of entries in m_pSpecs
   MeaningsFunc m_pMeaningsFunc;
   MatchMasks m_masks;
   BOOL m_bParity;             // Parity checking mode
   // Atomic (like the diagnostic allocation counters), since it is
   // incremented from within concurrent parses
   std::atomic<UINT> m_nParityMismatches;
   // Prefilling of the matching cache of a token that is seen for the
   // first time (see prefill()): matching cache contents where the
   // terminals that can't match a word token (resp. a token that is not
   // a word) without further ado are marked as not matching; and an
   // index of the literal terminals by the id of their literal
   std::vector<BYTE> m_prefillWord;
   std::vector<BYTE> m_prefillNonword;
   std::vector<UINT> m_litStart;
   std::vector<UINT> m_litTerminals;

   // Counter of the tables that are installed
   static AllocCounter acTables;

   const TerminalSpec* getSpec(UINT nTerminal) const
      {
         return (this->m_pSpecs && nTerminal < this->m_nSpecs)
            ? &this->m_pSpecs[nTerminal] : NULL;
      }

   // Evaluate a match that can be decided here
   static BOOL evalMatch(const TerminalSpec*, const BYTE* pTokenRec, const MatchMasks&);

   Matcher(const Matcher&);
   Matcher& operator=(const Matcher&);

public:

   Matcher(UINT nTerminals);
   ~Matcher(void);

   // Install a table of nSpecs TerminalSpec entries, indexed by terminal
   // (or remove the table, if pSpecs is NULL). pMasks points to a
   // MatchMasks structure, and fpMeanings is where the matching data of
   // a token is obtained. The table and the masks are copied.
   void setTable(const BYTE* pSpecs, UINT nSpecs,
      MeaningsFunc fpMeanings, const BYTE* pMasks, BOOL bParity);

   // The packed matching data of a token, or NULL if there is no table
   const BYTE* fetchTokenRec(UINT nHandle, UINT nToken) const
      {
         return this->m_pMeaningsFunc
            ? this->m_pMeaningsFunc(nHandle, nToken) : NULL;
      }

   // Decide whether a terminal matches a token, given the packed
   // matching data of the token. Returns true if that could be decided
   // here, with the answer in b; false if Python must be asked.
   BOOL match(UINT nTerminal, const BYTE* pTokenRec, BOOL& b) const;

   // A matching cache has two bits for each terminal of the grammar
   // (which are numbered from 1), that tell whether the terminal matches
   // a given token: 0 for not known yet, 2 for no and 3 for yes. This is
   // the number of bytes that it occupies.
   static UINT cacheSize(UINT nTerminals)
      { return (nTerminals + 1 + 3) / 4; }

   // Mark the terminals that can't match a token, going by its packed
   // matching data alone, in the matching cache of the token. To be
   // called when the token is seen for the first time; the entry of
   // terminal 0, which does not exist, is set to tell that it has been.
   void prefill(BYTE* abCache, const BYTE* pTokenRec) const;

   // Parity mode: both this class and Python are asked about every
   // match that this class can decide, and the differences are counted
   BOOL parityMode(void) const
      { return this->m_bParity; }
   void countParityMismatch(void)
      { this->m_nParityMismatches.fetch_add(1, std::memory_order_relaxed); }
   UINT getParityMismatches(void) const
      { return this->m_nParityMismatches.load(std::memory_order_relaxed); }

   // Print the line of the allocation report that is about matching tables
   static void reportAllocs(void);

};


#endif // EMATCHER_H
