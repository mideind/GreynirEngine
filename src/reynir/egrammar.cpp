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

   Reading a grammar from its binary file, and analyzing it for the
   lookahead filter of the parser. See egrammar.h.

*/

#include <stdio.h>
#include <vector>

#include "egrammar.h"


AllocCounter Nonterminal::ac;

Nonterminal::Nonterminal(const WCHAR* pwzName)
   : m_pwzName(NULL), m_pProd(NULL), m_pPredictions(NULL), m_nPredictions(0)
{
   Nonterminal::ac++;
   this->m_pwzName = pwzName ? ::wcsdup(pwzName) : NULL;
}

Nonterminal::~Nonterminal(void)
{
   if (this->m_pwzName)
      free(this->m_pwzName);
   if (this->m_pPredictions)
      delete [] this->m_pPredictions;
   // Delete the associated productions
   Production* p = this->m_pProd;
   while (p) {
      Production* pNext = p->getNext();
      delete p;
      p = pNext;
   }
   Nonterminal::ac--;
}

void Nonterminal::addProduction(Production* p)
{
   // Add a production at the head of the linked list
   p->setNext(this->m_pProd);
   this->m_pProd = p;
   // Keep the prediction table in sync with the list. (This makes adding
   // productions quadratic in their number, but a nonterminal only has
   // a handful of them, and they are added once, when a grammar is loaded.)
   this->buildPredictions();
}

void Nonterminal::buildPredictions(void)
{
   // (Re)build the prediction table from the list of productions
   UINT n = 0;
   for (Production* p = this->m_pProd; p; p = p->getNext())
      n++;
   Prediction* pNew = new Prediction[n];
   UINT i = 0;
   for (Production* p = this->m_pProd; p; p = p->getNext(), i++) {
      pNew[i].pProd = p;
      pNew[i].iFirst = (*p)[0];
      pNew[i].nFilter = p->getFilter(0);
   }
   if (this->m_pPredictions)
      delete [] this->m_pPredictions;
   this->m_pPredictions = pNew;
   this->m_nPredictions = n;
}


AllocCounter Production::ac;

Production::Production(UINT nId, UINT nPriority, UINT n, const INT* pList)
   : m_nId(nId), m_nPriority(nPriority), m_n(n), m_pList(NULL), m_pNext(NULL)
{
   Production::ac++;
   // The list of items is terminated by a 0 item, and
   // followed by a lookahead filter for each dot position
   this->m_pList = new INT[2 * (n + 1)];
   if (n > 0)
      ::memcpy((void*)this->m_pList, (void*)pList, n * sizeof(INT));
   this->m_pList[n] = 0;
   // Until the grammar has been analyzed (see Grammar::analyze()),
   // the filters only look at a terminal at the dot
   for (UINT i = 0; i <= n; i++) {
      INT iItem = this->m_pList[i];
      this->setFilter(i, iItem > 0 ? (LF_TERMINAL | ((UINT)iItem << 2)) : LF_ALWAYS);
   }
}

Production::~Production(void) {
   // Destructor
   if (this->m_pList)
      delete [] this->m_pList;
   Production::ac--;
}

class File {

   // Safe wrapper for FILE*

private:

   FILE* m_f;

public:

   File(const CHAR* pszFilename, const CHAR* pszMode)
      { this->m_f = fopen(pszFilename, pszMode); }
   ~File(void)
      { if (this->m_f) fclose(this->m_f); }

   operator FILE*() const
      { return this->m_f; }
   operator BOOL() const
      { return this->m_f != NULL; }

   UINT read(void* pb, UINT nLen)
      { return this->m_f ? (UINT)fread(pb, 1, nLen, this->m_f) : 0; }
   UINT write(void* pb, UINT nLen)
      { return this->m_f ? (UINT)fwrite(pb, 1, nLen, this->m_f) : 0; }

   BOOL read_UINT(UINT& n)
      { return this->read(&n, sizeof(UINT)) == sizeof(UINT); }
   BOOL read_INT(INT& i)
      { return this->read(&i, sizeof(INT)) == sizeof(INT); }

};


AllocCounter Grammar::ac;

Grammar::Grammar(UINT nNonterminals, UINT nTerminals, INT iRoot)
   : m_nNonterminals(nNonterminals), m_nTerminals(nTerminals), m_iRoot(iRoot), m_nts(NULL),
      m_nClasses(0), m_pnClass(NULL), m_pnClassOffset(NULL), m_pnClassData(NULL)
{
   Grammar::ac++;
   this->m_nts = new Nonterminal*[nNonterminals];
   memset(this->m_nts, 0, nNonterminals * sizeof(Nonterminal*));
}

Grammar::Grammar(void)
   : m_nNonterminals(0), m_nTerminals(0), m_iRoot(0), m_nts(NULL),
      m_nClasses(0), m_pnClass(NULL), m_pnClassOffset(NULL), m_pnClassData(NULL)
{
   Grammar::ac++;
}

Grammar::~Grammar(void)
{
   this->reset();
   Grammar::ac--;
}

void Grammar::reset(void)
{
   for (UINT i = 0; i < this->m_nNonterminals; i++)
      if (this->m_nts[i])
         delete this->m_nts[i];
   if (this->m_nts) {
      delete [] this->m_nts;
      this->m_nts = NULL;
   }
   this->m_nNonterminals = 0;
   this->m_nTerminals = 0;
   this->m_iRoot = 0;
   delete [] this->m_pnClass;
   delete [] this->m_pnClassOffset;
   delete [] this->m_pnClassData;
   this->m_nClasses = 0;
   this->m_pnClass = NULL;
   this->m_pnClassOffset = NULL;
   this->m_pnClassData = NULL;
}

void Grammar::analyze(void)
{
   // Calculate what the lookahead filter of the parser needs to know
   // about the grammar: the filters of the productions (see the LF_*
   // constants in egrammar.h) and the classes of nonterminals.
   UINT nNt = this->m_nNonterminals;
   if (!nNt || this->m_pnClass)
      return;

   // Step 1: find the nullable nonterminals, i.e. those that can derive
   // nothing, by iterating until nothing changes
   std::vector<BYTE> nullable(nNt, 0);
   for (BOOL bChanged = true; bChanged; ) {
      bChanged = false;
      for (UINT i = 0; i < nNt; i++) {
         if (nullable[i] || !this->m_nts[i])
            continue;
         for (Production* p = this->m_nts[i]->getHead(); p; p = p->getNext()) {
            UINT n = p->getLength();
            UINT k = 0;
            while (k < n && (*p)[k] < 0 && nullable[~((UINT)(*p)[k])])
               k++;
            if (k == n) {
               // All items are nullable (or there are none)
               nullable[i] = 1;
               bChanged = true;
               break;
            }
         }
      }
   }

   // Step 2: for each nonterminal A, list the nonterminals B that
   // something derived from A can begin with in one step: those that
   // are first in a production of A, or are only preceded there by
   // nullable nonterminals
   std::vector<UINT> edgeStart(nNt + 1, 0);
   std::vector<UINT> edges;
   for (UINT i = 0; i < nNt; i++) {
      edgeStart[i] = (UINT)edges.size();
      if (!this->m_nts[i])
         continue;
      for (Production* p = this->m_nts[i]->getHead(); p; p = p->getNext())
         for (UINT k = 0; (*p)[k] < 0; k++) {
            UINT nB = ~((UINT)(*p)[k]);
            edges.push_back(nB);
            if (!nullable[nB])
               break;
         }
   }
   edgeStart[nNt] = (UINT)edges.size();

   // Step 3: divide the nonterminals into classes, where two nonterminals
   // are in the same class if each can occur at the start of something
   // derived from the other. Such nonterminals can begin with exactly the
   // same tokens. The classes are the strongly connected components of
   // the graph from step 2 (Tarjan's algorithm, without recursion, since
   // the chains in the graph can be long).
   const UINT NONE = (UINT)-1;
   std::vector<UINT> index(nNt, NONE);
   std::vector<UINT> low(nNt, 0);
   std::vector<UINT> cls(nNt, NONE);
   std::vector<BYTE> onStack(nNt, 0);
   std::vector<UINT> stack;
   struct Frame {
      UINT nNt;
      UINT nEdge;
   };
   std::vector<Frame> calls;
   UINT nIndex = 0;
   UINT nClasses = 0;
   for (UINT nRoot = 0; nRoot < nNt; nRoot++) {
      if (index[nRoot] != NONE)
         continue;
      Frame root = { nRoot, edgeStart[nRoot] };
      calls.push_back(root);
      index[nRoot] = low[nRoot] = nIndex++;
      stack.push_back(nRoot);
      onStack[nRoot] = 1;
      while (!calls.empty()) {
         Frame& f = calls.back();
         UINT v = f.nNt;
         if (f.nEdge < edgeStart[v + 1]) {
            UINT w = edges[f.nEdge++];
            if (index[w] == NONE) {
               index[w] = low[w] = nIndex++;
               stack.push_back(w);
               onStack[w] = 1;
               Frame next = { w, edgeStart[w] };
               calls.push_back(next); // Note: this invalidates f
            }
            else
            if (onStack[w] && index[w] < low[v])
               low[v] = index[w];
         }
         else {
            if (low[v] == index[v]) {
               // v is the root of a component
               UINT w;
               do {
                  w = stack.back();
                  stack.pop_back();
                  onStack[w] = 0;
                  cls[w] = nClasses;
               } while (w != v);
               nClasses++;
            }
            calls.pop_back();
            if (!calls.empty()) {
               UINT u = calls.back().nNt;
               if (low[v] < low[u])
                  low[u] = low[v];
            }
         }
      }
   }

   // Step 4: describe each class by the terminals that its nonterminals
   // can begin with directly, and by the other classes that their
   // nonterminals can begin with. This is a graph without cycles.
   std::vector<UINT> memberStart(nClasses + 1, 0);
   std::vector<UINT> members(nNt);
   for (UINT i = 0; i < nNt; i++)
      memberStart[cls[i] + 1]++;
   for (UINT c = 0; c < nClasses; c++)
      memberStart[c + 1] += memberStart[c];
   std::vector<UINT> fill(memberStart.begin(), memberStart.end() - 1);
   for (UINT i = 0; i < nNt; i++)
      members[fill[cls[i]]++] = i;
   std::vector<UINT> seenTerminal(this->m_nTerminals + 1, NONE);
   std::vector<UINT> seenClass(nClasses, NONE);
   std::vector<UINT> offsets(nClasses, 0);
   std::vector<UINT> data;
   std::vector<UINT> terminals;
   std::vector<UINT> classes;
   for (UINT c = 0; c < nClasses; c++) {
      terminals.clear();
      classes.clear();
      for (UINT m = memberStart[c]; m < memberStart[c + 1]; m++) {
         Nonterminal* pnt = this->m_nts[members[m]];
         if (!pnt)
            continue;
         for (Production* p = pnt->getHead(); p; p = p->getNext())
            for (UINT k = 0; ; k++) {
               INT iItem = (*p)[k];
               if (iItem == 0)
                  break;
               if (iItem > 0) {
                  if (seenTerminal[iItem] != c) {
                     seenTerminal[iItem] = c;
                     terminals.push_back((UINT)iItem);
                  }
                  break;
               }
               UINT nB = ~((UINT)iItem);
               UINT nClassB = cls[nB];
               if (nClassB != c && seenClass[nClassB] != c) {
                  seenClass[nClassB] = c;
                  classes.push_back(nClassB);
               }
               if (!nullable[nB])
                  break;
            }
      }
      offsets[c] = (UINT)data.size();
      data.push_back((UINT)terminals.size());
      data.insert(data.end(), terminals.begin(), terminals.end());
      data.push_back((UINT)classes.size());
      data.insert(data.end(), classes.begin(), classes.end());
   }

   // Step 5: set the lookahead filter for each dot position of each
   // production, working from the end of the production
   for (UINT i = 0; i < nNt; i++) {
      if (!this->m_nts[i])
         continue;
      for (Production* p = this->m_nts[i]->getHead(); p; p = p->getNext()) {
         UINT n = p->getLength();
         // Can everything from the dot to the end derive nothing?
         BOOL bNullable = true;
         UINT nNext = LF_ALWAYS; // The filter for the dot one step further
         p->setFilter(n, LF_ALWAYS);
         for (UINT d = n; d-- > 0; ) {
            INT iItem = (*p)[d];
            UINT nFilter;
            if (iItem > 0) {
               nFilter = LF_TERMINAL | ((UINT)iItem << 2);
               bNullable = false;
            }
            else
            if (!nullable[~((UINT)iItem)]) {
               nFilter = LF_START | (cls[~((UINT)iItem)] << 2);
               bNullable = false;
            }
            else
            if (bNullable)
               nFilter = LF_ALWAYS;
            else {
               // A nullable nonterminal, followed by something that
               // is not nullable as a whole: the nonterminal counts,
               // along with the items that count for the next position
               UINT nCount = 1 + ((nNext & 3) == LF_MULTI ? (nNext >> 2) : 1);
               nFilter = LF_MULTI | (nCount << 2);
            }
            p->setFilter(d, nFilter);
            nNext = nFilter;
         }
      }
      // The prediction table has a copy of the filters for the first position
      this->m_nts[i]->buildPredictions();
   }

   // Keep the description of the classes
   UINT* pnClass = NULL;
   UINT* pnClassOffset = NULL;
   UINT* pnClassData = NULL;
   try {
      pnClass = new UINT[nNt];
      pnClassOffset = new UINT[nClasses];
      pnClassData = new UINT[data.size()];
   }
   catch (...) {
      delete [] pnClass;
      delete [] pnClassOffset;
      delete [] pnClassData;
      throw;
   }
   memcpy(pnClass, &cls[0], nNt * sizeof(UINT));
   memcpy(pnClassOffset, &offsets[0], nClasses * sizeof(UINT));
   memcpy(pnClassData, &data[0], data.size() * sizeof(UINT));
   this->m_nClasses = nClasses;
   this->m_pnClass = pnClass;
   this->m_pnClassOffset = pnClassOffset;
   this->m_pnClassData = pnClassData;
}

class GrammarResetter {

   // Resets a grammar to a known zero state unless
   // explicitly disarmed

private:

   Grammar* m_pGrammar;

public:

   GrammarResetter(Grammar* pGrammar)
      : m_pGrammar(pGrammar)
      { }
   ~GrammarResetter(void)
      { if (this->m_pGrammar) this->m_pGrammar->reset(); }

   void disarm(void)
      { this->m_pGrammar = NULL; }

};

BOOL Grammar::readBinary(const CHAR* pszFilename)
{
   // Attempt to read grammar from binary file.
   // Returns true if successful, otherwise false.
#ifdef DEBUG   
   printf("Reading binary grammar file %s\n", pszFilename);
#endif
   this->reset();
   File f(pszFilename, "rb");
   if (!f)
      return false;
   const UINT SIGNATURE_LENGTH = 16;
   BYTE abSignature[SIGNATURE_LENGTH];
   UINT n = f.read(abSignature, sizeof(abSignature));
   if (n < sizeof(abSignature))
      return false;
   // Check the signature - should start with 'Greynir'
   if (memcmp(abSignature, "Greynir", 7) != 0) {
#ifdef DEBUG
      printf("Signature mismatch\n");
#endif      
      return false;
   }
   UINT nNonterminals, nTerminals;
   if (!f.read_UINT(nTerminals))
      return false;
   if (!f.read_UINT(nNonterminals))
      return false;
#ifdef DEBUG
   printf("Reading %u terminals and %u nonterminals\n", nTerminals, nNonterminals);
#endif
   // Sanity check on the counts, to fail cleanly on a corrupt file
   // rather than attempting a huge allocation
   const UINT MAX_SYMBOLS = 1u << 24;
   if (nTerminals > MAX_SYMBOLS || nNonterminals > MAX_SYMBOLS)
      return false;
   if (!nNonterminals)
      // No nonterminals to read: we're done
      return true;
   INT iRoot;
   if (!f.read_INT(iRoot))
      return false;
#ifdef DEBUG
   printf("Root nonterminal index is %d\n", iRoot);
#endif
   // The root must be a valid nonterminal index (negative, within range)
   if (iRoot >= 0 || ~((UINT)iRoot) >= nNonterminals)
      return false;
   // Initialize the nonterminals array
   Nonterminal** ppnts = new Nonterminal*[nNonterminals];
   memset(ppnts, 0, nNonterminals * sizeof(Nonterminal*));
   this->m_nts = ppnts;
   this->m_nNonterminals = nNonterminals;
   this->m_nTerminals = nTerminals;
   this->m_iRoot = iRoot;
   // Ensure we clean up properly in case of exit with error
   GrammarResetter resetter(this);
   // Loop through the nonterminals
   for (n = 0; n < nNonterminals; n++) {
      // How many productions?
      UINT nLenPlist;
      if (!f.read_UINT(nLenPlist))
         return false;
      Nonterminal* pnt = new Nonterminal(L"");
      // Loop through the productions
      for (UINT j = 0; j < nLenPlist; j++) {
         UINT nId;
         if (!f.read_UINT(nId)) {
            delete pnt;
            return false;
         }
         UINT nPriority;
         if (!f.read_UINT(nPriority)) {
            delete pnt;
            return false;
         }
         UINT nLenProd;
         if (!f.read_UINT(nLenProd)) {
            delete pnt;
            return false;
         }
         const UINT MAX_LEN_PROD = 256;
         if (nLenProd > MAX_LEN_PROD) {
            // Production too long
#ifdef DEBUG
            printf("Production too long\n");
#endif
            delete pnt;
            return false;
         }
         // Read the production
         INT aiProd[MAX_LEN_PROD];
         if (f.read(aiProd, nLenProd * sizeof(INT)) != nLenProd * sizeof(INT)) {
            // Truncated file
            delete pnt;
            return false;
         }
         // Validate the production items: a negative item must be a
         // valid nonterminal index and a positive item a valid terminal
         // index (terminals are 1-based); zero items are not allowed
         for (UINT k = 0; k < nLenProd; k++) {
            INT iItem = aiProd[k];
            BOOL bValid = (iItem < 0)
               ? ~((UINT)iItem) < nNonterminals
               : (iItem > 0 && (UINT)iItem <= nTerminals);
            if (!bValid) {
#ifdef DEBUG
               printf("Invalid item %d in production %u\n", iItem, nId);
#endif
               delete pnt;
               return false;
            }
         }
         // Create a fresh production object
         Production* pprod = new Production(nId, nPriority, nLenProd, aiProd);
         // Add it to the nonterminal
         pnt->addProduction(pprod);
      }
      // Add the nonterminal to the grammar
      this->setNonterminal(-1 -(INT)n, pnt);
   }
#ifdef DEBUG   
   printf("Reading completed\n");
   fflush(stdout);
#endif
   // Calculate the lookahead filters
   this->analyze();
   // No error: we disarm the resetter
   resetter.disarm();
   return true;
}

void Grammar::setNonterminal(INT iIndex, Nonterminal* pnt)
{
   // iIndex is negative
   ASSERT(iIndex < 0);
   UINT nIndex = ~((UINT)iIndex); // -1 becomes 0, -2 becomes 1, etc.
   ASSERT(nIndex < this->m_nNonterminals);
   if (nIndex < this->m_nNonterminals)
      this->m_nts[nIndex] = pnt;
}

const WCHAR* Grammar::nameOfNt(INT iNt) const
{
   Nonterminal* pnt = (*this)[iNt];
   return pnt ? pnt->getName() : L"[None]";
}

void Grammar::reportAllocs(void)
{
   printf("Nonterminals    : %6d %8d\n", Nonterminal::ac.getBalance(), Nonterminal::ac.numAllocs());
   printf("Productions     : %6d %8d\n", Production::ac.getBalance(), Production::ac.numAllocs());
   printf("Grammars        : %6d %8d\n", Grammar::ac.getBalance(), Grammar::ac.numAllocs());
}
