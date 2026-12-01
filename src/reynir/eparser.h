/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module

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

   This module implements an optimized Earley parser in C++.
   It is designed to be called from Python code with
   already parsed and packed grammar structures.

   The Earley parser used here is the improved version described by Scott & Johnstone,
   referencing Tomita. This allows worst-case cubic (O(n^3)) order, where n is the
   length of the input sentence, while still returning all possible parse trees
   for an ambiguous grammar.

   See Elizabeth Scott, Adrian Johnstone:
   "Recognition is not parsing — SPPF-style parsing from cubic recognisers"
   Science of Computer Programming, Volume 75, Issues 1–2, 1 January 2010, Pages 55–70

*/

#ifndef EPARSER_H
#define EPARSER_H

#include <atomic>
#include <vector>

#include "ebase.h"
#include "ememory.h"
#include "egrammar.h"
#include "eforest.h"
#include "ematcher.h"


class Parser;
class State;
class Column;
class NodeDict;
class StateSet;
struct StateChunk;


// Token-terminal matching function
typedef BOOL (*MatchingFunc)(UINT nHandle, UINT nToken, UINT nTerminal);

// Allocator for token/terminal matching cache
typedef BYTE* (*AllocFunc)(UINT nHandle, UINT nToken, UINT nTerminals);

// Default matching function that simply
// compares the token value with the terminal number
BOOL defaultMatcher(UINT nHandle, UINT nToken, UINT nTerminal);


// Support for reducing a parse forest to its highest-scoring tree
// within the C++ module (see ereducer.cpp). The reduction follows the
// algorithm of the ParseForestReducer class in reducer.py to the letter;
// the two tables below, and the two callbacks, give it the parts of the
// grammar and of the vocabulary that the algorithm consults.

// Nonterminal flags for the reducer (one UINT per nonterminal)
#define RN_ENABLE_PREP_BONUS     0x0001u  // Tag enable_prep_bonus
#define RN_BEGIN_PREP_SCOPE      0x0002u  // Tag begin_prep_scope
#define RN_NOUN_PHRASE           0x0004u  // The nonterminal is a noun phrase (Nl*)
#define RN_VERB_PARTICLE         0x0008u  // Tag verb_particle
#define RN_APPLY_PARTICLE_BONUS  0x0010u  // Tag apply_particle_bonus
#define RN_APPLY_LENGTH_BONUS    0x0020u  // Tag apply_length_bonus
#define RN_APPLY_PREP_BONUS      0x0040u  // Tag apply_prep_bonus
#define RN_PICK_UP_VERB          0x0080u  // Tag pick_up_verb
#define RN_PURGE_VERB            0x0100u  // Tag purge_verb
#define RN_NO_REDUCE             0x0200u  // Tag no_reduce
#define RN_NOUN_PREP_SCOPE       0x0400u  // Tag noun_prep_scope
#define RN_NOUN_HEAD             0x0800u  // Tag noun_head
#define RN_INHERIT_NOUN          0x1000u  // Tag inherit_noun

// Terminal flags for the reducer (one BYTE per terminal, 1-based)
#define RT_AO_LITERAL   0x01u  // Literal terminal of the adverb category
#define RT_FS           0x02u  // Preposition terminal
#define RT_SO           0x04u  // Verb terminal
#define RT_NO           0x08u  // Noun terminal

// Return the bonus (or penalty) for a preposition terminal, matching
// a token, in the context of a verb terminal matching another token.
// The 'verb' may be a noun (a terminal with RT_NO): the preposition is
// then in a phrase that is attached to a noun phrase (tag
// noun_prep_scope), and the noun is the head of that noun phrase. A
// terminal of 0 stands for a noun phrase without a head noun.
typedef INT (*PrepBonusFunc)(UINT nHandle, UINT nPrepTerminal, UINT nPrepToken,
   UINT nVerbTerminal, UINT nVerbToken);

// Return the bonus (or penalty) for a verb particle, i.e. the token
// with the given index, in the context of a list of verbs. The list
// consists of nVerbs pairs of (terminal index, token index).
typedef INT (*ParticleBonusFunc)(UINT nHandle, UINT nParticleToken,
   const UINT* pnVerbs, UINT nVerbs);

struct ReducerTables {
   UINT nNonterminals;
   UINT* pnNtFlags;        // RN_* flags of each nonterminal
   INT* pnNtScores;        // Score adjustment of each nonterminal
   UINT nTerminals;        // Number of terminals + 1, as they are 1-based
   BYTE* pbTermFlags;      // RT_* flags of each terminal
   PrepBonusFunc fpPrepBonus;
   ParticleBonusFunc fpParticleBonus;
   INT nPrepBonus;         // Bonus for nonterminals tagged apply_prep_bonus
   INT nLengthFactor;      // Factor for nonterminals tagged apply_length_bonus
};

struct Reduction {

   // The state of the reduction of a parse forest, which is done
   // in two steps: reduceStart() and reduceFinish(). The object
   // lives in the Forest that it describes, and is deleted with it.

   // Note: the layout of the first part of this structure is known
   // to the Python side (see struct Reduction in eparser_build.py)

   // Available after reduceStart():
   UINT nStart;            // The span of the root node
   UINT nEnd;
   UINT nOptions;          // The number of distinct token/terminal matches
   const INT* pnOptions;   // nOptions pairs of (token index, terminal index)
   UINT nCombBytes;        // The number of trees in the forest, as an
   const BYTE* pbComb;     // unsigned little-endian integer of nCombBytes bytes
   // Available after reduceFinish():
   INT nScore;             // The score of the root node
   UINT nOut;              // The resulting tree (or forest), serialized as
   const INT* pnOut;       // nOut integers; see Reducer::emit()

   // The following members are private to the C++ side
   Parser* pParser;
   Forest* pForest;
   struct RNode* pRoot;

};


class Parser {

   // Earley-Scott parser for a given Grammar

   friend class Column;

private:

   // Grammar pointer, not owned by the Parser
   Grammar* m_pGrammar;
   MatchingFunc m_pMatchingFunc;
   AllocFunc m_pAllocFunc;

   // Native matching of tokens with terminals (it has no table,
   // and leaves everything to m_pMatchingFunc, until it is given one)
   Matcher m_matcher;

   // Tables for the reducer (may be absent)
   ReducerTables m_rt;

   // Is the lookahead filter in use?
   BOOL m_bLookahead;

   // The pool of the arrays of a pointer per nonterminal that each
   // column of a parse needs, each followed by a bitmap of a bit per
   // nonterminal (see Column, and BlockPool)
   BlockPool m_colPool;

   // Add a state to a column, or to the list of states to be scanned
   void pushNew(State*, Column*, State*& pQ);
   void push(UINT nHandle, State*, Column*, State*& pQ, StateChunk*, StateSet&);

   BOOL viableMulti(const Production*, UINT nDot, UINT nCount, Column*, UINT nHandle);
   BOOL viable(UINT nFilter, const Production*, UINT nDot, Column*, UINT nHandle);
   BOOL canAdvance(State*, Column*, UINT nHandle, INT& iNext);

   Node* makeNode(State* pState, UINT nEnd, Node* pV, NodeDict& ndV);

   // Internal token/terminal matching cache management
   BYTE* allocCache(UINT nHandle, UINT nToken, BOOL* pbNeedsRelease);
   void releaseCache(BYTE* abCache);

   static size_t columnArraySize(UINT nNonterminals);
   static size_t columnBlockSize(Grammar*);
   static UINT maxFreeColumns(Grammar*);

protected:

public:

   Parser(Grammar*, MatchingFunc = defaultMatcher, AllocFunc = NULL);
   ~Parser(void);

   UINT getNumTerminals(void) const
      { return this->m_pGrammar->getNumTerminals(); }
   UINT getNumNonterminals(void) const
      { return this->m_pGrammar->getNumNonterminals(); }
   MatchingFunc getMatchingFunc(void) const
      { return this->m_pMatchingFunc; }
   Grammar* getGrammar(void) const
      { return this->m_pGrammar; }
   BlockPool& getColumnPool(void)
      { return this->m_colPool; }

   // Native matching of tokens with terminals
   Matcher& getMatcher(void)
      { return this->m_matcher; }

   // Turn the lookahead filter on (the default) or off. It has no
   // effect on the content of the parse forest, only on the amount of
   // work that it takes to create it.
   void setLookahead(BOOL b)
      { this->m_bLookahead = b; }
   BOOL getLookahead(void) const
      { return this->m_bLookahead; }

   // Reducer support: the tables are copied
   void setReducerTables(const ReducerTables*);
   const ReducerTables* getReducerTables(void) const
      { return this->m_rt.pnNtFlags ? &this->m_rt : NULL; }

   // If pnToklist is NULL, a sequence of integers 0..nTokens-1 will be used
   // If ppCaches and/or ppTokenRecs are given, they have an entry
   // for each token; see Parser::parse()
   Node* parse(UINT nHandle, INT iStartNt, UINT* pnErrorToken,
      UINT nTokens, const UINT pnToklist[] = NULL,
      BYTE* const* ppCaches = NULL, const BYTE* const* ppTokenRecs = NULL);

   // Print the lines of the allocation report that are about the
   // working memory of parses
   static void reportAllocs(void);

};

// Print a report on memory allocation: for each kind of object, the
// number that is allocated now and the number that has ever been (or,
// where only one number is given, how often something has been done).
// A debugging aid, to diagnose memory leaks; each module prints the
// lines that are about its own objects.
extern "C" void printAllocationReport(void);

// Parse a token stream
extern "C" Node* earleyParse(Parser*, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken);

// Parse a token stream, with the matching caches and/or the packed
// matching data of the tokens handed over in advance: arrays with an
// entry for each token, or NULL. An entry is what the cache allocation
// callback (resp. the matching data callback) would return for that
// token, or NULL to have the callback asked.
extern "C" Node* earleyParseEx(Parser*, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken,
   BYTE* const* ppCaches, const BYTE* const* ppTokenRecs);

extern "C" Grammar* newGrammar(const CHAR* pszGrammarFile);

extern "C" void deleteGrammar(Grammar*);

extern "C" Parser* newParser(Grammar*, MatchingFunc fpMatcher = defaultMatcher, AllocFunc fpAlloc = NULL);

extern "C" void deleteParser(Parser*);

// Install a native matching table (see Matcher::setTable())
extern "C" void setMatchingTable(Parser*, const BYTE* pSpecs, UINT nSpecs,
   MeaningsFunc fpMeanings, const BYTE* pMasks, BOOL bParity);

// Return the number of native/Python matching discrepancies
// detected while running in parity mode
extern "C" UINT getParityMismatches(Parser*);

// Turn the lookahead filter of the parser on (the default) or off
extern "C" void setLookahead(Parser*, BOOL);

// For testing: decide natively whether a terminal matches a token, given
// its packed matching data. Returns 1 or 0, or -1 if Python must be asked.
extern "C" INT nativeMatch(Parser*, const BYTE* pTokenRec, UINT nTerminal);

// For testing: prefill a matching cache (see Matcher::prefill());
// the cache must have Matcher::cacheSize() bytes
extern "C" void prefillMatchCache(Parser*, BYTE* abCache, const BYTE* pTokenRec);

// Install the tables and callbacks that the reducer needs. The tables
// have one entry per nonterminal, and one per terminal (1-based, so
// nTerminals is the number of terminals in the grammar plus one).
extern "C" void setReducerTables(Parser*,
   const UINT* pnNtFlags, const INT* pnNtScores, UINT nNonterminals,
   const BYTE* pbTermFlags, UINT nTerminals,
   PrepBonusFunc fpPrepBonus, ParticleBonusFunc fpParticleBonus,
   INT nPrepBonus, INT nLengthFactor);

// Begin the reduction of a parse forest: analyze it, count its trees
// and list its token/terminal matches. Returns NULL if the forest
// can't be handled here; the caller then falls back on doing things
// by itself. The returned object is deleted by deleteForest().
extern "C" Reduction* reduceStart(Parser*, Node* pRoot);

// Complete the reduction, given the scores of the token/terminal
// matches (in the order of Reduction::pnOptions), and serialize the
// resulting tree. If pnScores is NULL, the forest is not reduced, but
// serialized as it is. Returns false if the reduction could not
// be completed.
extern "C" BOOL reduceFinish(Reduction*, const INT* pnScores, UINT nHandle);

extern "C" void deleteForest(Node*);

extern "C" void dumpForest(Node*, Grammar*);

extern "C" UINT numCombinations(Node*);


#endif // EPARSER_H
