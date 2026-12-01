/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: the interface to Python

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

   Everything that Python can call in the C++ module, through CFFI. These
   functions, and no others, are what eparser_build.py declares; a change
   to one of them must be made there as well.

   The functions are thin. They check their arguments, call into the
   classes of the module, and catch all C++ exceptions: an exception (out
   of memory, in practice) must never propagate through the C ABI boundary
   into the CFFI caller, which would be undefined behavior. What a function
   returns in that case is NULL or false, and its caller in Python then
   does without: no parse, no native matching, or reduction in Python.

*/

#include <stdio.h>

#include "eparser.h"


extern "C" {


// Grammars and parsers

// Read a grammar from a binary file, as written by grammar.py.
// Returns NULL if the file can't be read or is not a valid grammar.
Grammar* newGrammar(const CHAR* pszGrammarFile)
{
   if (!pszGrammarFile)
      return NULL;
   try {
      // Read grammar from binary file
      Grammar* pGrammar = new Grammar();
      if (!pGrammar->readBinary(pszGrammarFile)) {
#ifdef DEBUG
         printf("Unable to read binary grammar file %s\n", pszGrammarFile);
#endif
         delete pGrammar;
         return NULL;
      }
      return pGrammar;
   }
   catch (...) {
      return NULL;
   }
}

void deleteGrammar(Grammar* pGrammar)
{
   if (pGrammar)
      delete pGrammar;
}

// Create a parser for a grammar, which must outlive it. fpMatcher is
// asked whether a terminal matches a token, and fpAlloc (which may be
// NULL) for the matching cache of a token.
Parser* newParser(Grammar* pGrammar, MatchingFunc fpMatcher, AllocFunc fpAlloc)
{
   if (!pGrammar || !fpMatcher)
      return NULL;
   try {
      return new Parser(pGrammar, fpMatcher, fpAlloc);
   }
   catch (...) {
      return NULL;
   }
}

void deleteParser(Parser* pParser)
{
   if (pParser)
      delete pParser;
}

// Turn the lookahead filter of the parser on (the default) or off
void setLookahead(Parser* pParser, BOOL bLookahead)
{
   if (pParser)
      pParser->setLookahead(bLookahead);
}


// Parsing

// Parse a token stream. The tokens are known by their indices,
// 0..nTokens-1, which the callbacks of the parser are given, along with
// nHandle. iRoot is the nonterminal to derive, or 0 for the root of the
// grammar. Returns the root node of the parse forest, to be deleted with
// deleteForest(); or NULL if there is no parse, with the index of the
// token where the parse failed in *pnErrorToken.
// If ppCaches is given, it has an entry for each token: the matching
// cache of the token, i.e. what the cache allocation callback would
// return for it, or NULL to have the callback asked. Likewise
// ppTokenRecs and the packed matching data of the tokens.
Node* earleyParseEx(Parser* pParser, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken,
   BYTE* const* ppCaches, const BYTE* const* ppTokenRecs)
{
   // Preparation and sanity checks
   if (!nTokens)
      return NULL;
   if (!pParser)
      return NULL;
   Grammar* pGrammar = pParser->getGrammar();
   if (!pGrammar)
      return NULL;
   if (iRoot == 0)
      // Root not specified: Run parser from the default root
      iRoot = pGrammar->getRoot();
   if (iRoot >= 0)
      return NULL; // Root must be a nonterminal (i.e. have a negative index)
   if (pnErrorToken)
      *pnErrorToken = 0;

#ifdef DEBUG
   printf("Calling pParser->parse()\n"); fflush(stdout);
#endif
   Node* pNode;
   try {
      pNode = pParser->parse(nHandle, iRoot, pnErrorToken, nTokens, NULL,
         ppCaches, ppTokenRecs);
   }
   catch (...) {
      // If an exception (most likely out-of-memory) is thrown
      // mid-parse, the working memory of the parse is not reclaimed,
      // but that is preferable to undefined behavior at the C ABI
      // boundary
      return NULL;
   }
#ifdef DEBUG
   printf("Back from pParser->parse()\n"); fflush(stdout);
#endif

   return pNode;
}

// Parse a token stream, with nothing handed over in advance
Node* earleyParse(Parser* pParser, UINT nTokens, INT iRoot, UINT nHandle, UINT* pnErrorToken)
{
   return earleyParseEx(pParser, nTokens, iRoot, nHandle, pnErrorToken, NULL, NULL);
}


// Parse forests

// Delete the forest that a node belongs to, with all that the
// reducer has made of it
void deleteForest(Node* pNode)
{
   Node::destroyForest(pNode);
}

// Print a forest to stdout
void dumpForest(Node* pNode, Grammar* pGrammar)
{
   if (pNode && pGrammar)
      pNode->dump(pGrammar);
}

// The number of trees in a forest. Note that this visits a node once
// for every tree that it is in; see Node::numCombinations().
UINT numCombinations(Node* pNode)
{
   return pNode ? Node::numCombinations(pNode) : 0;
}


// Native matching of tokens with terminals (see ematcher.h)

// Install a native matching table (see Matcher::setTable())
void setMatchingTable(Parser* pParser, const BYTE* pSpecs, UINT nSpecs,
   MeaningsFunc fpMeanings, const BYTE* pMasks, BOOL bParity)
{
   if (!pParser)
      return;
   Matcher& matcher = pParser->getMatcher();
   try {
      matcher.setTable(pSpecs, nSpecs, fpMeanings, pMasks, bParity);
   }
   catch (...) {
      // Out of memory here simply means no native matching
      // table, i.e. Python matching throughout
      matcher.setTable(NULL, 0, NULL, NULL, false);
   }
}

// Return the number of native/Python matching discrepancies
// detected while running in parity mode
UINT getParityMismatches(Parser* pParser)
{
   return pParser ? pParser->getMatcher().getParityMismatches() : 0;
}

// For testing: decide natively whether a terminal matches a token, given
// its packed matching data. Returns 1 or 0, or -1 if Python must be asked.
INT nativeMatch(Parser* pParser, const BYTE* pTokenRec, UINT nTerminal)
{
   if (!pParser || !pTokenRec)
      return -1;
   BOOL b;
   if (!pParser->getMatcher().match(nTerminal, pTokenRec, b))
      return -1;
   return b ? 1 : 0;
}

// For testing: prefill a matching cache (see Matcher::prefill());
// the cache must have Matcher::cacheSize() bytes
void prefillMatchCache(Parser* pParser, BYTE* abCache, const BYTE* pTokenRec)
{
   if (!pParser || !abCache || !pTokenRec)
      return;
   try {
      pParser->getMatcher().prefill(abCache, pTokenRec);
   }
   catch (...) {
   }
}


// Reduction of a parse forest to its best tree (see ereducer.h)

// Install the tables and callbacks that the reducer needs. The tables
// have one entry per nonterminal, and one per terminal (1-based, so
// nTerminals is the number of terminals in the grammar plus one).
void setReducerTables(Parser* pParser,
   const UINT* pnNtFlags, const INT* pnNtScores, UINT nNonterminals,
   const BYTE* pbTermFlags, UINT nTerminals,
   PrepBonusFunc fpPrepBonus, ParticleBonusFunc fpParticleBonus,
   INT nPrepBonus, INT nLengthFactor)
{
   if (!pParser)
      return;
   ReducerTables rt;
   rt.nNonterminals = nNonterminals;
   rt.pnNtFlags = const_cast<UINT*>(pnNtFlags);
   rt.pnNtScores = const_cast<INT*>(pnNtScores);
   rt.nTerminals = nTerminals;
   rt.pbTermFlags = const_cast<BYTE*>(pbTermFlags);
   rt.fpPrepBonus = fpPrepBonus;
   rt.fpParticleBonus = fpParticleBonus;
   rt.nPrepBonus = nPrepBonus;
   rt.nLengthFactor = nLengthFactor;
   try {
      pParser->getReducerSetup().set(&rt, pParser->getGrammar());
   }
   catch (...) {
      // Out of memory here simply means that the reducer
      // has no tables, and reduction is left to Python
   }
}

// Begin the reduction of a parse forest: analyze it, count its trees
// and list its token/terminal matches. Returns NULL if the forest
// can't be handled here; the caller then falls back on doing things
// by itself. The returned object is deleted by deleteForest().
Reduction* reduceStart(Parser* pParser, Node* pRoot)
{
   try {
      return startReduction(pParser, pRoot);
   }
   catch (...) {
      return NULL;
   }
}

// Complete the reduction, given the scores of the token/terminal
// matches (in the order of Reduction::pnOptions), and serialize the
// resulting tree. If pnScores is NULL, the forest is not reduced, but
// serialized as it is. Returns false if the reduction could not
// be completed.
BOOL reduceFinish(Reduction* pRed, const INT* pnScores, UINT nHandle)
{
   try {
      return finishReduction(pRed, pnScores, nHandle);
   }
   catch (...) {
      return false;
   }
}


// Diagnostics

// Print a report on memory allocation: for each kind of object, the
// number that is allocated now and the number that has ever been (or,
// where only one number is given, how often something has been done).
// A debugging aid, to diagnose memory leaks; each module prints the
// lines that are about its own objects.
void printAllocationReport(void)
{
   printf("\nMemory allocation status\n");
   printf("------------------------\n");
   Grammar::reportAllocs();
   Node::reportAllocs();
   Parser::reportAllocs();
   Matcher::reportAllocs();
   BlockPool::reportAllocs();
   fflush(stdout);
}


} // extern "C"
