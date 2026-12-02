/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: grammar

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

   A grammar as the parser sees it: nonterminals, each with its
   productions, read from the binary file that grammar.py writes. Items
   are integers: a negative one is a nonterminal, a positive one a
   terminal.

   When a grammar is read, it is also analyzed for the lookahead filter of
   the parser (Grammar::analyze()): which nonterminals can derive nothing,
   and what each position in each production can begin with. The parser
   only reads the tables that come out of that.

*/

#ifndef EGRAMMAR_H
#define EGRAMMAR_H

#include "ebase.h"
#include "ememory.h"


class Production;


// Lookahead filters. A state can only ever advance if what follows its
// dot can either begin with the current token, or derive nothing at all.
// For each position of the dot in each production, a filter tells how to
// find that out; it is calculated when the grammar is loaded (see
// Grammar::analyze()). The kind of the filter is in its two lowest bits
// and its argument in the bits above them.
#define LF_ALWAYS    0u  // What follows the dot can derive nothing: always viable
#define LF_TERMINAL  1u  // A terminal follows: does it match? (arg: the terminal)
#define LF_START     2u  // A nonterminal that can't derive nothing follows:
                         // can it begin with the token? (arg: its class)
#define LF_MULTI     3u  // One or more nonterminals that can derive nothing
                         // follow, and then an item that can't: can any of
                         // them begin with the token? (arg: their number)

struct Prediction {

   // An entry in the prediction table of a nonterminal:
   // one of its productions, along with the first item of the production
   // (a negative nonterminal index, a positive terminal index,
   // or 0 if the production is empty) and the lookahead filter
   // for the dot at the start of the production

   Production* pProd;
   INT iFirst;
   UINT nFilter;

};


class Nonterminal {

   // A Nonterminal has an associated list of owned Productions

   friend class Grammar;   // Reports on the allocation counter

private:

   WCHAR* m_pwzName;
   Production* m_pProd;
   // The prediction table: the productions of the nonterminal in a
   // contiguous array, in the same order as in the list of productions,
   // for the Earley predictor to go through. Most predicted productions
   // are rejected on their first item alone, and the table allows that
   // without visiting the productions themselves, which are scattered
   // around in memory.
   Prediction* m_pPredictions;
   UINT m_nPredictions;

   static AllocCounter ac;

protected:

public:

   Nonterminal(const WCHAR* pwzName);

   void buildPredictions(void);

   ~Nonterminal(void);

   void addProduction(Production* p);

   // Get the first right-hand-side production of this nonterminal
   Production* getHead(void) const
      { return this->m_pProd; }

   // Get the prediction table of this nonterminal
   const Prediction* getPredictions(UINT& n) const
      {
         n = this->m_nPredictions;
         return this->m_pPredictions;
      }

   WCHAR* getName(void) const
      { return this->m_pwzName; }

};


class Production {

   // A Production owns a local copy of an array of items,
   // where each item is a negative nonterminal index, or
   // positive terminal index. The array is terminated by a 0 item,
   // so indexing just past the end of the production yields 0.
   // The items are followed, in the same block of memory, by the
   // lookahead filters of the production: one for each position
   // of the dot, including the one at the end.

   friend class Grammar;   // Reports on the allocation counter

private:

   // Note: the layout of the following four members is known to
   // the Python side (see struct Production in eparser_build.py)
   UINT m_nId;             // Unique integer id (0-based) of this production
   UINT m_nPriority;       // Relative priority of this production
   UINT m_n;               // Number of items in production
   INT* m_pList;           // List of items in production
   Production* m_pNext;    // Next production of same nonterminal

   static AllocCounter ac;

protected:

public:

   Production(UINT nId, UINT nPriority, UINT n, const INT* pList);

   ~Production(void);

   void setNext(Production* p)
      { this->m_pNext = p; }
   Production* getNext(void) const
      { return this->m_pNext; }

   UINT getId(void) const
      { return this->m_nId; }
   UINT getLength(void) const
      { return this->m_n; }
   BOOL isEpsilon(void) const
      { return this->m_n == 0; }
   UINT getPriority(void) const
      { return this->m_nPriority; }

   // Get the item at the dot position within the production,
   // or 0 if the dot is at the end of the production
   INT operator[] (UINT nDot) const
      {
         ASSERT(nDot <= this->m_n);
         return this->m_pList[nDot];
      }

   // Get or set the lookahead filter for the given dot position
   UINT getFilter(UINT nDot) const
      {
         ASSERT(nDot <= this->m_n);
         return (UINT)this->m_pList[this->m_n + 1 + nDot];
      }
   void setFilter(UINT nDot, UINT nFilter)
      {
         ASSERT(nDot <= this->m_n);
         this->m_pList[this->m_n + 1 + nDot] = (INT)nFilter;
      }

};


class Grammar {

   // A Grammar is a collection of Nonterminals
   // with their Productions.

private:

   // Note: the layout of the following three members is known to
   // the Python side (see struct Grammar in eparser_build.py)
   UINT m_nNonterminals;   // Number of nonterminals
   UINT m_nTerminals;      // Number of terminals (indexed from 1)
   INT m_iRoot;            // Index of root nonterminal (negative)
   Nonterminal** m_nts;    // Array of Nonterminal pointers, owned by the Grammar class

   // Lookahead support, calculated by analyze(). The nonterminals are
   // divided into classes, such that the nonterminals of a class can all
   // begin with exactly the same tokens (each of them can occur at the
   // start of something derived from any other). A class is described by
   // the terminals that its nonterminals can begin with directly, and by
   // the other classes whose nonterminals they can begin with.
   UINT m_nClasses;        // Number of classes
   UINT* m_pnClass;        // The class of each nonterminal
   UINT* m_pnClassOffset;  // For each class, the index of its data in m_pnClassData
   UINT* m_pnClassData;    // For each class: the number of terminals, the
                           // terminals, the number of classes, the classes

   void analyze(void);

   static AllocCounter ac;

protected:

public:

   Grammar(UINT nNonterminals, UINT nTerminals, INT iRoot = -1);
   Grammar(void);
   ~Grammar(void);

   void reset(void);

   BOOL readBinary(const CHAR* pszFilename);

   // Lookahead support
   UINT getNumClasses(void) const
      { return this->m_nClasses; }
   UINT getClass(INT iNt) const
      { return this->m_pnClass[~((UINT)iNt)]; }
   const UINT* getClassData(UINT nClass) const
      { return this->m_pnClassData + this->m_pnClassOffset[nClass]; }

   UINT getNumNonterminals(void) const
      { return this->m_nNonterminals; }
   UINT getNumTerminals(void) const
      { return this->m_nTerminals; }
   INT getRoot(void) const
      { return this->m_iRoot; }

   void setNonterminal(INT iIndex, Nonterminal*);

   // Return the nonterminal with the given (negative) index.
   // (Inline, as the parser calls it for every nonterminal it predicts.)
   Nonterminal* operator[] (INT iIndex) const
      {
         ASSERT(iIndex < 0);
         UINT nIndex = ~((UINT)iIndex); // -1 becomes 0, -2 becomes 1, etc.
         return (nIndex < this->m_nNonterminals) ? this->m_nts[nIndex] : NULL;
      }

   const WCHAR* nameOfNt(INT iNt) const;

   // Print the lines of the allocation report (see
   // printAllocationReport()) that are about grammars
   static void reportAllocs(void);

};


#endif // EGRAMMAR_H
