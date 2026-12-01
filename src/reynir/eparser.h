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
#include "ereducer.h"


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

// The matching function of a parser that is not given one:
// a token matches the terminal that has its number
BOOL defaultMatcher(UINT nHandle, UINT nToken, UINT nTerminal);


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

   // The tables of the reducer (empty until they are installed)
   ReducerSetup m_reducerSetup;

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

   // The tables of the reducer
   ReducerSetup& getReducerSetup(void)
      { return this->m_reducerSetup; }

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


#endif // EPARSER_H
