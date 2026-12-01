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
   It is designed to be called from Python code via CFFI with
   already parsed and packed grammar structures.

   The Earley parser used here is the improved version described by Scott & Johnstone,
   referencing Tomita. This allows worst-case cubic (O(n^3)) order, where n is the
   length of the input sentence, while still returning all possible parse trees
   for an ambiguous grammar.

   See Elizabeth Scott, Adrian Johnstone:
   "Recognition is not parsing — SPPF-style parsing from cubic recognisers"
   Science of Computer Programming, Volume 75, Issues 1–2, 1 January 2010, Pages 55–70

   This file has the algorithm itself, and nothing else:

   * State, a production with a dot in it, and StateStore, where the
     states of a parse are kept
   * Column, the states that are alive at a token, with the matching
     cache of that token
   * StateSet, HNode and NodeDict, which the algorithm uses to find
     states, nullable nonterminals and tree nodes that it has made
   * ParseRun, a single parse: the algorithm in steps
   * Parser, which is what stays the same between parses

   The other parts of the module are in files of their own:

   * egrammar.h, egrammar.cpp: the grammar, and its lookahead tables
   * eforest.h, eforest.cpp: the parse forest that a parse results in
   * ematcher.h, ematcher.cpp: matching tokens with terminals natively
   * ereducer.h, ereducer.cpp: reducing a forest to its best tree
   * ememory.h, ememory.cpp: pools of memory, and allocation counters
   * ebase.h: basic types and macros
   * eparser_api.cpp: the functions that Python calls

   Nearly all the time of a parse is spent in ParseRun and the classes
   above it in this file. They call each other for every state, and a
   call into another file is not inlined: that is why these classes are
   together here, and why the few functions of the other files that are
   called for every state are defined in headers.

*/

#include <stdio.h>
#include <stdint.h>
#include <memory>
#include <vector>

#include "eparser.h"


// The memory that the free arrays of the columns of a parser may
// occupy, at most (see Parser::m_colPool)
static const size_t MAX_FREE_COLUMN_BYTES = 8 * 1024 * 1024;


class State {

   // Parser state, contained within a Column

friend class Parser;    // Reports on the allocation counter

private:

   INT m_iNt;              // Nonterminal (negative index)
   INT m_iItem;            // The item at the dot, i.e. prod[dot] (0 if at the end)
   Production* m_pProd;    // Production
   UINT m_nDot;            // Dot (position in production)
   UINT m_nStart;          // Start token index
   Node* m_pw;             // Tree node
   State* m_pNext;         // Next state within column
   State* m_pNtNext;       // Next state with same Nt at prod[dot]

   static AllocCounter ac;

protected:

public:

   State(INT iNt, Production* pProd, INT iFirst, UINT nStart);
   State(State*, Node* pw, INT iItem);

   // Account for a batch of state allocations and frees
   // (states are not counted individually, for performance reasons)
   static void count(UINT nAllocs, UINT nFrees)
      { State::ac.add(nAllocs, nFrees); }

   void increment(Node* pwNew, INT iItem);

   void setNext(State*);
   void setNtNext(State*);

   State* getNext(void) const
      { return this->m_pNext; }
   State* getNtNext(void) const
      { return this->m_pNtNext; }

   UINT getHash(void) const
      {
         // Hash for the detection of duplicate states (see StateSet).
         // The states of a column are processed in the order in which
         // they were added to it, so this hash has no influence on the
         // resulting parse forest, and it is fine for it to depend on
         // a memory address (that of the tree node).
         // The nonterminal is implied by the production.
         UINT h = (this->m_pProd ? this->m_pProd->getId() : (UINT)-1) * 0x9E3779B1u;
         h ^= (this->m_nDot + 1) * 0x85EBCA6Bu;
         h ^= (this->m_nStart + 1) * 0xC2B2AE35u;
         h ^= (UINT)(((uintptr_t)this->m_pw) >> 3) * 0x27D4EB2Fu;
         h ^= h >> 15;
         h *= 0x2C1B3C6Du;
         h ^= h >> 13;
         return h;
      }
   BOOL operator==(const State& other) const
      {
         const State& t = *this;
         return t.m_iNt == other.m_iNt &&
            t.m_pProd == other.m_pProd &&
            t.m_nDot == other.m_nDot &&
            t.m_nStart == other.m_nStart &&
            t.m_pw == other.m_pw;
      }

   // Get the terminal or nonterminal at the dot. This is kept in the
   // state itself, to avoid a visit to the production (which is likely
   // to be a cache miss) every time a state is looked at.
   INT prodDot(void) const
      { return this->m_iItem; }
   // Get the terminal or nonterminal after the one at the dot
   INT nextItem(void) const
      { return (*this->m_pProd)[this->m_nDot + 1]; }

   INT getNt(void) const
      { return this->m_iNt; }
   UINT getStart(void) const
      { return this->m_nStart; }
   UINT getDot(void) const
      { return this->m_nDot; }
   Production* getProd(void) const
      { return this->m_pProd; }
   Node* getNode(void) const
      { return this->m_pw; }
   Node* getResult(INT iStartNt) const;

};


class Column {

   // An Earley column
   // A parse has one Column for each token in the input, plus a sentinel

   // The states of a column are kept in a list, in the order in which
   // they were added, and are processed (enumerated) in that order.
   // States can be - and are - added during the enumeration.
   // The column does not check whether a state is already present;
   // that is done by the parser (see StateSet) for the kinds of states
   // that can occur more than once.

   // The states that have a terminal at the dot are not in that list.
   // Those of them whose terminal matches the token of the column wait
   // in a list of their own for the scanner, which moves them on to the
   // next column; the others are never created.

friend class Parser;    // Reports on the allocation counters

private:

   Parser* m_pParser; // The associated parser
   UINT m_nToken; // The input token associated with this column
   UINT m_nHandle; // Identifies the parse to the callbacks
   // States linked by the nonterminal at their prod[dot]: for each
   // nonterminal, the head of a list linked via State::getNtNext().
   // The array of heads is not initialized when the column is created,
   // as only a part of the nonterminals occur in any given column, and
   // clearing an array of several thousand pointers for every column
   // has a noticeable cost. Instead, a bitmap tells which elements of
   // the array are in use.
   State** m_pNtStates;
   UINT64* m_pNtUsed; // Bitmap of the elements of m_pNtStates that are in use
   MatchingFunc m_pMatchingFunc; // Pointer to the token/terminal matching function
   // Matching cache: for every terminal in the grammar, two bits that
   // tell whether the terminal matches the token of the column
   // (0: not known yet; 2: no; 3: yes)
   BYTE* m_abCache;
   // Lookahead cache: for every class of nonterminals in the grammar, two
   // bits that tell whether its nonterminals can begin with the token of
   // the column (0: not known yet; 1: yes; 2: no). It follows the matching
   // cache in the same buffer, and is thus kept with it between parses.
   BYTE* m_abStart;
   BOOL m_bNeedsRelease; // Does the matching cache need to be explicitly released?
   const BYTE* m_pTokenRec; // Packed matching data for this column's token, or NULL
   State* m_pHead; // The first state in the column
   State* m_pTail; // The last state in the column
   State* m_pEnum; // The state most recently returned by nextState()
   State* m_pScan; // The states that wait for the scanner, the newest first
   // Statistics, accumulated locally and added to the (atomic)
   // global counters when the column is done
   mutable UINT m_nMatches; // Calls to the matching function
   mutable UINT m_nNativeMatches; // Native match evaluations

   static AllocCounter ac;
   static AllocCounter acMatches;
   static AllocCounter acNativeMatches;

   // Obtain a matching result that is not in the cache
   BOOL matchUncached(UINT nTerminal) const;

   // Find out whether a class of nonterminals can begin with
   // the token of the column, and note it in the lookahead cache
   BOOL computeStart(UINT nClass);

   UINT getStart(UINT nClass) const
      { return (this->m_abStart[nClass >> 2] >> ((nClass & 3) << 1)) & 3; }
   // Note: the cache can be shared with parses of the same token in
   // other threads, and this is not an atomic update. An update can
   // therefore be lost, in which case the entry stays 'not known' and
   // is simply calculated again; an entry never gets a wrong value.
   void setStart(UINT nClass, UINT nValue)
      { this->m_abStart[nClass >> 2] |= (BYTE)(nValue << ((nClass & 3) << 1)); }

protected:

public:

   Column(Parser*, UINT nToken);
   ~Column(void);

   UINT getToken(void) const
      { return this->m_nToken; }

   // To be called before and after the parser works on the column:
   // the matching cache of its token is only at hand in between
   void startParse(UINT nHandle, BYTE* abCache = NULL, const BYTE* pTokenRec = NULL);
   void stopParse(void);

   // Add a state to the column, at the end of the state list
   void addState(State* p)
      {
         p->setNext(NULL);
         if (this->m_pTail)
            this->m_pTail->setNext(p);
         else
            this->m_pHead = p;
         this->m_pTail = p;
         // Get the item at prod[dot]
         INT iItem = p->prodDot();
         if (iItem < 0) {
            // Nonterminal: add at the head of its linked list
            UINT nIndex = ~((UINT)iItem);
            UINT64& w = this->m_pNtUsed[nIndex >> 6];
            UINT64 bit = ((UINT64)1) << (nIndex & 63);
            if (w & bit)
               p->setNtNext(this->m_pNtStates[nIndex]);
            else {
               // First state for this nonterminal
               w |= bit;
               p->setNtNext(NULL);
            }
            this->m_pNtStates[nIndex] = p;
         }
      }

   // Is the column without states?
   BOOL isEmpty(void) const
      { return this->m_pHead == NULL; }

   // Start a fresh enumeration of the states
   void resetEnum(void)
      { this->m_pEnum = NULL; }

   // Return the next state in the enumeration, or NULL if all states
   // that have been added so far have been returned. After a NULL
   // return, the enumeration continues if more states are added.
   State* nextState(void)
      {
         State* p = this->m_pEnum ? this->m_pEnum->getNext() : this->m_pHead;
         if (p)
            this->m_pEnum = p;
         return p;
      }

   // The first of the states that have the given nonterminal at the dot
   State* getNtHead(INT iNt) const
      {
         UINT nIndex = ~((UINT)iNt);
         if (!((this->m_pNtUsed[nIndex >> 6] >> (nIndex & 63)) & 1))
            // No states for this nonterminal
            return NULL;
         return this->m_pNtStates[nIndex];
      }

   // Add a state to those that wait for the scanner
   void addToScan(State* p)
      {
         p->setNext(this->m_pScan);
         this->m_pScan = p;
      }
   // The first of the states that wait for the scanner
   State* getScan(void) const
      { return this->m_pScan; }
   // Hand the states that wait for the scanner over to it
   State* takeScan(void)
      {
         State* p = this->m_pScan;
         this->m_pScan = NULL;
         return p;
      }

   // Does a terminal match the token of this column?
   BOOL matches(UINT nTerminal) const
      {
         if (this->m_nToken == (UINT)-1)
            // Sentinel token in last column never matches
            return false;
         ASSERT(this->m_abCache != NULL);
         UINT b = this->m_abCache[nTerminal >> 2] >> ((nTerminal & 3) << 1);
         if (b & 2)
            // We already have a cached result for this terminal
            return (BOOL)(b & 1);
         return this->matchUncached(nTerminal);
      }

   // Can the nonterminals of the given class begin with the token
   // of this column, i.e. derive something that starts with it?
   BOOL canStart(UINT nClass)
      {
         if (this->m_nToken == (UINT)-1)
            // Nothing begins with the sentinel token in the last column
            return false;
         UINT nValue = this->getStart(nClass);
         if (nValue)
            return nValue == 1;
         return this->computeStart(nClass);
      }

};


class StateSet {

   // The set of states in the Earley column that is currently being
   // added to, for the detection of duplicate states. This is an open
   // addressing hash table with linear probing. The parser adds states
   // to only one column at a time, so a single table serves the whole
   // parse: it is emptied when the parser moves on to the next column,
   // which only takes incrementing a generation number.

   // States created by the Earley predictor are not added to the set,
   // since they can never be duplicates (see Parser::parse()).

private:

   struct Entry {
      State* pState;
      UINT nHash;
      UINT nGen;     // The entry is in use if this is the current generation
   };

   Entry* m_pEntries;
   UINT m_nSize;     // Number of entries in the table; a power of 2
   UINT m_nCount;    // Number of entries in use
   UINT m_nGen;      // Current generation; never 0

   void grow(void)
      {
         // Double the size of the table
         Entry* pOld = this->m_pEntries;
         UINT nOldSize = this->m_nSize;
         UINT nSize = nOldSize * 2;
         Entry* pNew = new Entry[nSize];
         memset(pNew, 0, nSize * sizeof(Entry));
         UINT nMask = nSize - 1;
         for (UINT i = 0; i < nOldSize; i++)
            if (pOld[i].nGen == this->m_nGen) {
               UINT ix = pOld[i].nHash & nMask;
               while (pNew[ix].nGen == this->m_nGen)
                  ix = (ix + 1) & nMask;
               pNew[ix] = pOld[i];
            }
         this->m_pEntries = pNew;
         this->m_nSize = nSize;
         delete [] pOld;
      }

public:

   StateSet(void)
      : m_pEntries(NULL), m_nSize(4096), m_nCount(0), m_nGen(1)
      {
         this->m_pEntries = new Entry[this->m_nSize];
         memset(this->m_pEntries, 0, this->m_nSize * sizeof(Entry));
      }
   ~StateSet(void)
      { delete [] this->m_pEntries; }

   // Empty the set
   void clear(void)
      {
         this->m_nCount = 0;
         if (++this->m_nGen == 0) {
            // The generation number has wrapped around
            // (after four billion columns): really clear the table
            memset(this->m_pEntries, 0, this->m_nSize * sizeof(Entry));
            this->m_nGen = 1;
         }
      }

   // Add a state to the set. Returns false, and does not add
   // the state, if an identical state is already in the set.
   BOOL add(State* p)
      {
         UINT nHash = p->getHash();
         UINT nMask = this->m_nSize - 1;
         UINT ix = nHash & nMask;
         for (;;) {
            Entry& e = this->m_pEntries[ix];
            if (e.nGen != this->m_nGen) {
               // Free entry: the state is not in the set
               e.pState = p;
               e.nHash = nHash;
               e.nGen = this->m_nGen;
               if (++this->m_nCount * 2 > this->m_nSize)
                  // Keep the table at most half full
                  this->grow();
               return true;
            }
            if (e.nHash == nHash && (*e.pState) == (*p))
               // Identical state
               return false;
            ix = (ix + 1) & nMask;
         }
      }

};

class HNode {

   // Represents an element in the H set,
   // corresponding to a completed nullable
   // production of the associated nonterminal

friend class Parser;    // Reports on the allocation counters

private:

   INT m_iNt;
   Node* m_pv;
   HNode* m_pNext;         // Next element in the H set
   HNode* m_pNtNext;       // Next element in the H set with the same nonterminal

   static AllocCounter ac;

protected:

public:

   HNode(INT iNt, Node* pv)
      : m_iNt(iNt), m_pv(pv), m_pNext(NULL), m_pNtNext(NULL)
      { HNode::ac++; }

   ~HNode()
      { HNode::ac--; }

   INT getNt(void) const
      { return this->m_iNt; }
   Node* getV(void) const
      { return this->m_pv; }
   HNode* getNext(void) const
      { return this->m_pNext; }
   void setNext(HNode* ph)
      { this->m_pNext = ph; }
   HNode* getNtNext(void) const
      { return this->m_pNtNext; }
   void setNtNext(HNode* ph)
      { this->m_pNtNext = ph; }

};

AllocCounter HNode::ac;


class NodeDict {

   // Dictionary to map labels to node pointers.
   // This is a hash table, with the entries in each hash bin chained
   // together. In addition, all entries are linked in a single list,
   // allowing the dictionary to be reset (which happens once for every
   // Earley column) in time proportional to the number of entries,
   // not to the number of hash bins.

friend class Parser;    // Reports on the allocation counters

private:

   static const UINT HASH_BITS = 12;
   static const UINT HASH_BINS = 1u << HASH_BITS;

   struct NdEntry {
      Node* pNode;
      NdEntry* pNext;   // Next entry in the list of all entries
      NdEntry* pChain;  // Next entry in the same hash bin
   };

   Forest* m_pForest;   // The forest in which nodes are created
   NdEntry* m_pHead;    // Head of the list of all entries
   NdEntry** m_ppBins;  // The hash bins
   Pool<NdEntry> m_pool; // Storage for the entries
   UINT m_nLookups;     // Lookups since last reset (statistics)

   static UINT binOf(UINT nHash)
      {
         // Multiplicative (Fibonacci) hashing: spread the label hash
         // and use the most significant bits as a bin index
         return (UINT)((nHash * 2654435761u) & 0xFFFFFFFFu) >> (32 - HASH_BITS);
      }

   static AllocCounter acLookups;

protected:

public:

   NodeDict(Forest*);
   ~NodeDict(void);

   Node* lookupOrAdd(const Label&);

   void reset(void);

};

AllocCounter NodeDict::acLookups;


// States are allocated in chunks, rather than individually (see
// StateStore). A chunk is a block of the shared pool (see BlockPool).
static const UINT CHUNK_SIZE = (UINT)
   ((BlockPool::BLOCK_SIZE - 4 * sizeof(void*)) / sizeof(State) * sizeof(State));

struct StateChunk {

   StateChunk* m_pNext;
   UINT m_nIndex;
   // Statistics, accumulated here (in whichever chunk is at the head
   // of the chunk list at the time) and added to the global counters
   // when the chunks are freed at the end of the parse
   UINT m_nAllocs;      // States allocated
   UINT m_nDiscarded;   // States discarded and their space reclaimed
   // The storage for the states. Note that it must be aligned for
   // State objects, irrespective of the members that precede it.
   alignas(State) BYTE m_ast[CHUNK_SIZE];

   StateChunk(StateChunk* pNext)
      : m_pNext(pNext), m_nIndex(0), m_nAllocs(0), m_nDiscarded(0)
      {
         // Note: the state storage is deliberately left uninitialized.
         // States are constructed in place, and the State constructors
         // initialize all member variables.
      }

};

static_assert(sizeof(StateChunk) <= BlockPool::BLOCK_SIZE,
   "A chunk of states must fit in a block of the shared pool");

static AllocCounter acChunks;

// Counter of states that are allocated and then immediately discarded
// (atomic for the same reason as the AllocCounter members)
static std::atomic<UINT> nDiscardedStates(0);

AllocCounter State::ac;


class StateStore {

   // The storage of the states of a parse: a list of chunks, where
   // states are handed out one after the other from the newest chunk.
   // All of it is released when the parse is over. States have no
   // resources of their own (the tree nodes that they point to are
   // owned by the Forest), so they are not destroyed one by one.

private:

   StateChunk* m_pHead;    // The chunks, the newest one first

   // Put a new chunk at the head of the list. A function of its own,
   // not to be inlined, since alloc() is called for every state and
   // must stay small: with the pool of blocks inlined there, the
   // parser core was 4% slower.
   NOINLINE StateChunk* addChunk(void);

   StateStore(const StateStore&);
   StateStore& operator=(const StateStore&);

public:

   StateStore(void)
      : m_pHead(NULL)
      { }
   ~StateStore(void);

   // Return the place for a new state
   void* alloc(void)
      {
         StateChunk* p = this->m_pHead;
         if (!p || (p->m_nIndex + sizeof(State) >= CHUNK_SIZE))
            p = this->addChunk();
         void* pPlace = (void*)(p->m_ast + p->m_nIndex);
         p->m_nIndex += (UINT)sizeof(State);
         p->m_nAllocs++;
         ASSERT(p->m_nIndex <= CHUNK_SIZE);
         return pPlace;
      }

   // Take back the place of a state that was not put to use after all.
   // Note that the state is not necessarily a newly allocated one: the
   // scanner re-uses states, and the newest chunk can even be empty.
   void discard(State* pState)
      {
         StateChunk* p = this->m_pHead;
         ASSERT(p != NULL);
         if ((BYTE*)pState + sizeof(State) == p->m_ast + p->m_nIndex) {
            // The state is the most recently allocated one in the chunk
            // (a very common case): go back one location in the chunk
            p->m_nIndex -= sizeof(State);
            p->m_nDiscarded++;
         }
      }

};

StateChunk* StateStore::addChunk(void)
{
   this->m_pHead = new (BlockPool::shared().alloc()) StateChunk(this->m_pHead);
   acChunks++;
   return this->m_pHead;
}

StateStore::~StateStore(void)
{
   // Release the chunks, and add the statistics that have
   // accumulated in them to the global counters
   UINT nAllocs = 0, nDiscarded = 0;
   BlockPool& pool = BlockPool::shared();
   StateChunk* pChunk = this->m_pHead;
   while (pChunk) {
      StateChunk* pNext = pChunk->m_pNext;
      nAllocs += pChunk->m_nAllocs;
      nDiscarded += pChunk->m_nDiscarded;
      // (A chunk has nothing to destroy)
      pool.release((void*)pChunk);
      acChunks--;
      pChunk = pNext;
   }
   State::count(nAllocs, nAllocs);
   if (nDiscarded)
      nDiscardedStates.fetch_add(nDiscarded, std::memory_order_relaxed);
}

// A state is created in a store: new (store) State(...)
inline void* operator new(size_t nBytes, StateStore& store)
{
   ASSERT(nBytes == sizeof(State));
   (void)nBytes;
   return store.alloc();
}


State::State(INT iNt, Production* pProd, INT iFirst, UINT nStart)
   : m_iNt(iNt), m_iItem(iFirst), m_pProd(pProd), m_nDot(0), m_nStart(nStart),
      m_pw(NULL), m_pNext(NULL), m_pNtNext(NULL)
{
   // Create a state with the dot at the start of a production,
   // whose first item is iFirst
   // Note: State allocations and frees are not counted here, one by one,
   // but in batches; see StateChunk and StateStore
   ASSERT(iFirst == (*pProd)[0]);
}

State::State(State* ps, Node* pw, INT iItem)
   : m_iNt(ps->m_iNt), m_iItem(iItem), m_pProd(ps->m_pProd), m_nDot(ps->m_nDot + 1),
      m_nStart(ps->m_nStart), m_pw(pw), m_pNext(NULL), m_pNtNext(NULL)
{
   // Create a new state by advancing one item forward from an existing
   // state; iItem is the item at the dot of the new state
   ASSERT(iItem == ps->nextItem());
}

void State::increment(Node* pwNew, INT iItem)
{
   // 'Increment' the state, i.e. move the dot right by one step
   // and put in a new node pointer; iItem is the item at the new dot
   ASSERT(iItem == this->nextItem());
   this->m_nDot++;
   this->m_iItem = iItem;
   this->m_pNext = NULL;
   ASSERT(this->m_pNtNext == NULL);
   this->m_pw = pwNew;
}

void State::setNext(State* p)
{
   this->m_pNext = p;
}

void State::setNtNext(State* p)
{
   this->m_pNtNext = p;
}

Node* State::getResult(INT iStartNt) const
{
   if (this->m_iNt == iStartNt && this->prodDot() == 0 &&
      this->m_nStart == 0)
      return this->m_pw;
   return NULL;
}


AllocCounter Column::ac;
AllocCounter Column::acMatches;
AllocCounter Column::acNativeMatches;

Column::Column(Parser* pParser, UINT nToken)
   : m_pParser(pParser),
      m_nToken(nToken), m_nHandle(0),
      m_pNtStates(NULL), m_pNtUsed(NULL),
      m_pMatchingFunc(pParser->getMatchingFunc()),
      m_abCache(NULL), m_abStart(NULL), m_bNeedsRelease(false),
      m_pTokenRec(NULL),
      m_pHead(NULL), m_pTail(NULL), m_pEnum(NULL), m_pScan(NULL),
      m_nMatches(0), m_nNativeMatches(0)
{
   Column::ac++;
   ASSERT(this->m_pMatchingFunc != NULL);
   UINT nNonterminals = pParser->getNumNonterminals();
   // Obtain the array of linked lists by nonterminal at prod[dot],
   // leaving it uninitialized, and clear the bitmap of elements in use,
   // which follows it in the same block
   this->m_pNtStates = (State**)pParser->getColumnPool().alloc();
   UINT nWords = (nNonterminals + 63) / 64;
   this->m_pNtUsed = (UINT64*)
      ((BYTE*)this->m_pNtStates + Parser::columnArraySize(nNonterminals));
   memset(this->m_pNtUsed, 0, nWords * sizeof(UINT64));
}

Column::~Column(void)
{
   // The states of the column are not destroyed here;
   // their storage is released with the StateStore of the parse
   // Release the array of linked lists by nonterminal at prod[dot],
   // and the bitmap that follows it
   this->m_pParser->getColumnPool().release((void*)this->m_pNtStates);
   // Delete matching cache and seen array, if still allocated
   this->stopParse();
   Column::ac--;
}

void Column::startParse(UINT nHandle, BYTE* abCache, const BYTE* pTokenRec)
{
   // Called when the parser starts processing this column. The caller
   // of the parser may have handed the matching cache of the token of
   // this column over in advance, and likewise its packed matching data;
   // what it did not hand over is asked for here, through the callbacks.
   ASSERT(this->m_abCache == NULL);
   this->m_nHandle = nHandle;
   if (this->m_nToken != (UINT)-1) {
      if (abCache) {
         this->m_abCache = abCache;
         this->m_bNeedsRelease = false;
      }
      else
         // Ask the parser to create a matching cache for us
         // (or eventually re-use a previous one)
         this->m_abCache = this->m_pParser->allocCache(nHandle, this->m_nToken, &this->m_bNeedsRelease);
      // The lookahead cache follows the matching cache
      this->m_abStart = this->m_abCache + Matcher::cacheSize(this->m_pParser->getNumTerminals());
      // Fetch the packed matching data for this column's token,
      // if a native matching table has been installed
      this->m_pTokenRec = pTokenRec ? pTokenRec :
         this->m_pParser->getMatcher().fetchTokenRec(nHandle, this->m_nToken);
      if (this->m_pTokenRec && !(this->m_abCache[0] & 3))
         // The token has not been seen before: mark the terminals
         // that it can't match by the look of it
         this->m_pParser->getMatcher().prefill(this->m_abCache, this->m_pTokenRec);
   }
}

void Column::stopParse(void)
{
   // Called when the parser is finished processing this column
   if (this->m_abCache && this->m_bNeedsRelease)
      // The matching cache needs to be released
      this->m_pParser->releaseCache(this->m_abCache);
   this->m_abCache = NULL;
   this->m_abStart = NULL;
   this->m_pTokenRec = NULL;
   // Flush the locally accumulated matching statistics
   if (this->m_nMatches) {
      Column::acMatches.add(this->m_nMatches, 0);
      this->m_nMatches = 0;
   }
   if (this->m_nNativeMatches) {
      Column::acNativeMatches.add(this->m_nNativeMatches, 0);
      this->m_nNativeMatches = 0;
   }
}

BOOL Column::computeStart(UINT nClass)
{
   // Find out whether the nonterminals of a class can begin with the
   // token of this column: they can if the token matches one of the
   // terminals that they can begin with directly, or if the nonterminals
   // of another class that they can begin with can. The classes form a
   // directed graph without cycles (see Grammar::analyze()), which is
   // searched depth-first here. The answers found on the way are noted in
   // the lookahead cache; a class is never looked into more than once
   // for a given token.
   struct Frame {
      UINT nClass;
      UINT iTerminal;   // The next terminal to look at
      UINT iNext;       // The next class to look at
   };
   std::vector<Frame> stack;
   const Grammar* pGrammar = this->m_pParser->getGrammar();
   Frame first = { nClass, 0, 0 };
   stack.push_back(first);
   while (!stack.empty()) {
      Frame& f = stack.back();
      const UINT* pData = pGrammar->getClassData(f.nClass);
      UINT nTerminals = *pData++;
      const UINT* pTerminals = pData;
      pData += nTerminals;
      UINT nNext = *pData++;
      BOOL bFound = false;
      BOOL bDescend = false;
      while (f.iTerminal < nTerminals)
         if (this->matches(pTerminals[f.iTerminal++])) {
            bFound = true;
            break;
         }
      while (!bFound && f.iNext < nNext) {
         UINT nNextClass = pData[f.iNext++];
         UINT nValue = this->getStart(nNextClass);
         if (nValue == 1)
            bFound = true;
         else
         if (nValue == 0) {
            // Not known: look into that class
            bDescend = true;
            Frame next = { nNextClass, 0, 0 };
            stack.push_back(next); // Note: this invalidates f
            break;
         }
      }
      if (bFound) {
         // The classes on the stack lead to each other, so the
         // nonterminals of all of them can begin with the token
         for (size_t i = 0; i < stack.size(); i++)
            this->setStart(stack[i].nClass, 1);
         return true;
      }
      if (bDescend)
         continue;
      // Neither the terminals of the class nor its other classes
      this->setStart(f.nClass, 2);
      stack.pop_back();
   }
   return false;
}

BOOL Column::matchUncached(UINT nTerminal) const
{
   // Not cached: obtain a result and store it in the cache
   BOOL b = false;
   Matcher& matcher = this->m_pParser->getMatcher();
   BOOL bNative = matcher.match(nTerminal, this->m_pTokenRec, b);
   if (bNative) {
      this->m_nNativeMatches++; // Count native match evaluations
      if (matcher.parityMode()) {
         // Parity mode: also obtain the Python result; count any
         // discrepancy and return the Python (canonical) answer
         BOOL bPy = this->m_pMatchingFunc(this->m_nHandle, this->m_nToken, nTerminal) != 0;
         if ((bPy != 0) != (b != 0))
            matcher.countParityMismatch();
         b = bPy;
      }
   }
   else {
      b = this->m_pMatchingFunc(this->m_nHandle, this->m_nToken, nTerminal) != 0;
   }
   this->m_nMatches++; // Count calls to the matching function
   // Mark our cache
   // Note: as for the lookahead cache (see setStart()), this update is
   // not atomic, and the cache can be shared with other threads. Bits are
   // only ever set, and to the same values by all threads, so an entry
   // can't get a wrong value; if an update is lost, the entry stays
   // 'not known' and the match is simply evaluated again.
   this->m_abCache[nTerminal >> 2] |= (BYTE)((b ? 3u : 2u) << ((nTerminal & 3) << 1));
   return b;
}


NodeDict::NodeDict(Forest* pForest)
   : m_pForest(pForest), m_pHead(NULL), m_ppBins(NULL), m_nLookups(0)
{
   this->m_ppBins = new NdEntry* [HASH_BINS];
   memset(this->m_ppBins, 0, HASH_BINS * sizeof(NdEntry*));
}

NodeDict::~NodeDict(void)
{
   this->reset();
   delete [] this->m_ppBins;
}

Node* NodeDict::lookupOrAdd(const Label& label)
{
   // If the label is already found in the NodeDict,
   // return the corresponding node.
   // Otherwise, create a new node, add it to the dict
   // under the label, and return it.
   this->m_nLookups++;
   NdEntry*& pBin = this->m_ppBins[NodeDict::binOf(label.getHash())];
   NdEntry* p = pBin;
   while (p) {
      if (p->pNode->hasLabel(label))
         return p->pNode;
      p = p->pChain;
   }
   // Not found: add to the dict
   p = (NdEntry*)this->m_pool.alloc();
   p->pNode = this->m_pForest->newNode(label);
   p->pNext = this->m_pHead;
   this->m_pHead = p;
   p->pChain = pBin;
   pBin = p;
   return p->pNode;
}

void NodeDict::reset(void)
{
   NdEntry* p = this->m_pHead;
   while (p) {
      NdEntry* pNext = p->pNext;
      // Clear the hash bin of the entry (this may happen more than
      // once for the same bin, which is harmless)
      this->m_ppBins[NodeDict::binOf(p->pNode->getHash())] = NULL;
      this->m_pool.release(p);
      p = pNext;
   }
   this->m_pHead = NULL;
   // Flush the locally accumulated lookup statistics
   if (this->m_nLookups) {
      NodeDict::acLookups.add(this->m_nLookups, 0);
      this->m_nLookups = 0;
   }
}


class ParseRun {

   // A parse of one sequence of tokens: the working state of the
   // Earley-Scott algorithm. The Parser is shared by all parses, also
   // by those that run at the same time in other threads, and is only
   // read from here. Everything that changes during a parse is in this
   // object, in the forest that it creates, and in the matching caches
   // of the tokens (which are shared as well; see Column).

   // There is an Earley column for each token, and one more at the end.
   // A column has the states - productions with a dot in them - that
   // are alive where its token begins. The columns are worked through
   // from left to right (run()), and for each one:

   // * The states of the column are taken in the order in which they
   //   were added, which adds more of them. A state with a nonterminal
   //   at its dot goes to the predictor (predict()), which adds the
   //   productions of that nonterminal. A state whose dot is at the end
   //   goes to the completer (complete()), which moves the dot of the
   //   states that were waiting for its nonterminal. Both build the
   //   nodes of the forest as they go (makeNode()).
   // * The scanner (scan()) then takes the states that have a terminal
   //   at the dot which matches the token, and moves them on to the
   //   next column.

   // The order in which the states of a column are processed decides the
   // order of the families of children in the forest, which in turn
   // decides ties between parse trees with the same score (see
   // reducer.py). A change here may alter that order, but not the
   // content of the forest.

private:

   // Flags for each nonterminal, valid within the current column
   enum {
      NT_PREDICTED = 1,    // The nonterminal has been predicted
      NT_IN_H = 2          // The nonterminal has elements in the H set
   };

   // What the parse is given
   Parser* m_pParser;
   Grammar* m_pGrammar;
   BOOL m_bLookahead;         // Is the lookahead filter in use?
   UINT m_nHandle;            // Identifies the parse to the callbacks
   INT m_iStartNt;            // The nonterminal to derive
   UINT m_nTokens;
   const UINT* m_pnToklist;   // The tokens, or NULL for 0..m_nTokens-1
   // The matching cache of each token, and its packed matching data,
   // where the caller has handed them over (NULL: nothing handed over)
   BYTE* const* m_ppCaches;
   const BYTE* const* m_ppTokenRecs;

   // The columns: one for each token, and a sentinel at the end
   Column** m_pCol;
   UINT m_nColumns;           // The number of columns that have been created
   // The storage of all states
   StateStore m_store;
   // The forest, which owns all tree nodes created during the parse.
   // It is handed to the caller if the parse succeeds.
   std::unique_ptr<Forest> m_pForest;
   // The states of the column that is being added to, for detecting duplicates
   StateSet m_states;
   // The nodes that end at the column that is being added to, by label
   NodeDict m_ndV;
   // NT_* flags for each nonterminal, valid within the current column
   BYTE* m_pbNtFlags;
   // The H set of the current column: an element for each nullable
   // nonterminal that has been completed in the column without
   // consuming any token. The elements are in a list (m_pH), and also
   // indexed by nonterminal: for each nonterminal, m_ppHByNt has the
   // head of a list of the elements that refer to it, linked via
   // HNode::getNtNext(), most recently added first. This saves the
   // predictor from looking through the entire H set (which can have
   // hundreds of elements in a column) for every state that has a
   // nonterminal at the dot. The array is all NULLs between columns;
   // only the entries used are reset after each column.
   HNode* m_pH;
   HNode** m_ppHByNt;
   Pool<HNode> m_poolH;       // Storage for the elements of the H sets
   // If there is no parse: the index of the token where it failed
   UINT m_nErrorToken;

   // Can a state be of any use in a column?
   BOOL viableMulti(const Production*, UINT nDot, UINT nCount, Column*);
   BOOL viable(UINT nFilter, const Production*, UINT nDot, Column*);
   BOOL canAdvance(State*, Column*, INT& iNext);

   // Create or find the tree node of a state that is being advanced
   Node* makeNode(State* pState, UINT nEnd, Node* pV);

   // Add a state to a column, or to its list of states to be scanned
   void pushNew(State*, Column*);
   void push(State*, Column*);

   void addToH(INT iNt, Node* pW);
   void clearH(void);

   // The steps of the algorithm
   BOOL start(void);
   void predict(State*, INT iItem, UINT i, Column* pEi);
   void complete(State*, UINT i, Column* pEi);
   BOOL scan(UINT i, Column* pEi);

   ParseRun(const ParseRun&);
   ParseRun& operator=(const ParseRun&);

public:

   ParseRun(Parser*, UINT nHandle, INT iStartNt, UINT nTokens,
      const UINT pnToklist[], BYTE* const* ppCaches, const BYTE* const* ppTokenRecs);
   ~ParseRun(void);

   // Do the parse. Returns the root node of the parse forest, which the
   // caller then owns (see Node::destroyForest()), or NULL if there is
   // no parse.
   Node* run(void);

   // After run() has returned NULL: the index of the token where the
   // parse failed
   UINT getErrorToken(void) const
      { return this->m_nErrorToken; }

};

ParseRun::ParseRun(Parser* pParser, UINT nHandle, INT iStartNt, UINT nTokens,
   const UINT pnToklist[], BYTE* const* ppCaches, const BYTE* const* ppTokenRecs)
   : m_pParser(pParser), m_pGrammar(pParser->getGrammar()),
      m_bLookahead(pParser->getLookahead()),
      m_nHandle(nHandle), m_iStartNt(iStartNt), m_nTokens(nTokens),
      m_pnToklist(pnToklist), m_ppCaches(ppCaches), m_ppTokenRecs(ppTokenRecs),
      m_pCol(NULL), m_nColumns(0),
      m_pForest(new Forest()), m_ndV(m_pForest.get()),
      m_pbNtFlags(NULL), m_pH(NULL), m_ppHByNt(NULL),
      m_nErrorToken(0)
{
   // Note: the working memory is obtained in run(), not here, so that
   // the destructor releases what there is of it if memory runs out
}

ParseRun::~ParseRun(void)
{
   // Release the working memory of the parse. The states, the set of
   // states and the node dictionary go with their members - and so does
   // the forest, unless run() has handed it to the caller.
   if (this->m_ppHByNt) {
      this->clearH();
      this->m_pParser->getColumnPool().release((void*)this->m_ppHByNt);
   }
   delete [] this->m_pbNtFlags;
   if (this->m_pCol) {
      for (UINT i = 0; i < this->m_nColumns; i++)
         delete this->m_pCol[i];
      delete [] this->m_pCol;
   }
}

BOOL ParseRun::viableMulti(const Production* pProd, UINT nDot, UINT nCount, Column* pE)
{
   // The dot is followed by nCount items, all of them nullable
   // nonterminals except the last one: can any of them begin with
   // the token of the column?
   for (UINT k = 0; k < nCount; k++) {
      INT iItem = (*pProd)[nDot + k];
      if (iItem > 0) {
         if (pE->matches((UINT)iItem))
            return true;
      }
      else
      if (pE->canStart(this->m_pGrammar->getClass(iItem)))
         return true;
   }
   return false;
}

inline BOOL ParseRun::viable(UINT nFilter, const Production* pProd, UINT nDot, Column* pE)
{
   // Return true if a state of the given production, with the dot at
   // the given position, can be of any use in the column pE. It can be
   // if what follows the dot can begin with the token of the column, or
   // can derive nothing; otherwise the dot can never move, and the state
   // would be dead weight. The filter (see the LF_* constants in
   // egrammar.h) says what needs to be looked at to find that out.

   // Leaving such states out does not alter the resulting parse forest.
   // A state that can't advance is never completed, and the tree nodes
   // that it would refer to (cf. makeNode()) are interior ones, labeled
   // with the production and the dot, that could only be reached from
   // states identical to it.

   // Without the lookahead filter, only a terminal at the dot is looked at.
   UINT nKind = nFilter & 3;
   if (nKind == LF_ALWAYS)
      return true;
   if (nKind == LF_TERMINAL)
      return pE->matches(nFilter >> 2);
   if (!this->m_bLookahead)
      return true;
   if (nKind == LF_START)
      return pE->canStart(nFilter >> 2);
   return this->viableMulti(pProd, nDot, nFilter >> 2, pE);
}

inline BOOL ParseRun::canAdvance(State* pState, Column* pE, INT& iNext)
{
   // Return true if the state that results from moving the dot of pState
   // one step to the right can be pushed to the column pE. If not, we can
   // save the effort of creating the advanced state and its tree node -
   // which is a significant saving, since in a large grammar a majority
   // of candidate states are immediately rejected by the current token.

   // iNext receives the item that will be at the dot of the advanced state.
   const Production* pProd = pState->getProd();
   UINT nDot = pState->getDot() + 1;
   iNext = (*pProd)[nDot];
   return this->viable(pProd->getFilter(nDot), pProd, nDot, pE);
}

Node* ParseRun::makeNode(State* pState, UINT nEnd, Node* pV)
{
   // Return the tree node of the state that results from moving the dot
   // of pState over an item whose own node is pV, and which then spans
   // the tokens up to nEnd
   UINT nDot = pState->getDot() + 1;
   Production* pProd = pState->getProd();
   UINT nLen = pProd->getLength();
   if (nDot == 1 && nLen >= 2)
      return pV;

   INT iNtB = pState->getNt();
   UINT nStart = pState->getStart();
   Node* pW = pState->getNode();
   Production* pProdLabel = pProd;
   if (nDot >= nLen) {
      // Completed production: label by nonterminal only
      nDot = 0;
      pProdLabel = NULL;
   }
   Label label(iNtB, nDot, pProdLabel, nStart, nEnd);
   Node* pY = this->m_ndV.lookupOrAdd(label);
   pY->addFamily(pProd, pW, pV); // pW may be NULL
   return pY;
}

void ParseRun::pushNew(State* pState, Column* pE)
{
   // Push a state that is known not to be in the column already,
   // and whose item at the dot - if it is a terminal - is known to
   // match the current token. This applies to the states that are
   // created by the Earley predictor.
   if (pState->prodDot() <= 0)
      // Nonterminal or epsilon: add state to column
      pE->addState(pState);
   else
      // Terminal: the state waits for the scanner
      pE->addToScan(pState);
}

void ParseRun::push(State* pState, Column* pE)
{
   INT iItem = pState->prodDot();
   if (iItem <= 0) {
      // Nonterminal or epsilon: add state to column,
      // unless an identical state is already there
      if (this->m_states.add(pState)) {
         pE->addState(pState);
         return;
      }
   }
   else
   if (pE->matches((UINT)iItem)) {
      // Terminal matching the current token:
      // the state waits for the scanner
      pE->addToScan(pState);
      return;
   }
   // We did not actually push the state; discard it
   this->m_store.discard(pState);
}

inline void ParseRun::addToH(INT iNt, Node* pW)
{
   // Add an element to the H set of the current column
   HNode* ph = new (this->m_poolH.alloc()) HNode(iNt, pW);
   ph->setNext(this->m_pH);
   this->m_pH = ph;
   // Also link it at the head of the list for its nonterminal
   HNode*& phNtHead = this->m_ppHByNt[~((UINT)iNt)];
   ph->setNtNext(phNtHead);
   phNtHead = ph;
   this->m_pbNtFlags[~((UINT)iNt)] |= NT_IN_H;
}

void ParseRun::clearH(void)
{
   // Empty the H set, when the current column is done
   HNode* pH = this->m_pH;
   while (pH) {
      HNode* ph = pH->getNext();
      this->m_ppHByNt[~((UINT)pH->getNt())] = NULL;
      pH->~HNode();
      this->m_poolH.release(pH);
      pH = ph;
   }
   this->m_pH = NULL;
}

BOOL ParseRun::start(void)
{
   // Put the initial states in the first column: the productions of
   // the root nonterminal. Returns false if the parse fails right here.
   Column* pE0 = this->m_pCol[0];
   pE0->startParse(this->m_nHandle,
      this->m_ppCaches ? this->m_ppCaches[0] : NULL,
      this->m_ppTokenRecs ? this->m_ppTokenRecs[0] : NULL);
   // Would any state have been pushed without the lookahead filter?
   BOOL bOther = false;
   UINT nPred;
   const Prediction* pPred = (*this->m_pGrammar)[this->m_iStartNt]->getPredictions(nPred);
   for (UINT k = 0; k < nPred; k++) {
      if (!this->viable(pPred[k].nFilter, pPred[k].pProd, 0, pE0)) {
         if (pPred[k].iFirst < 0)
            bOther = true;
         continue;
      }
      State* ps = new (this->m_store) State(this->m_iStartNt, pPred[k].pProd, pPred[k].iFirst, 0);
      this->push(ps, pE0);
   }
   if (bOther && !pE0->getScan() && pE0->isEmpty()) {
      // Nothing that the root nonterminal derives begins with the first
      // token. The lookahead filter finds that out one column earlier
      // than it is found out without it; the error is reported at the
      // token where it would have been found without the filter.
      this->m_nErrorToken = 1;
      return false;
   }
   return true;
}

inline void ParseRun::predict(State* pState, INT iItem, UINT i, Column* pEi)
{
   // The Earley predictor, for a state of column i that has the
   // nonterminal iItem at its dot
   UINT nNt = ~((UINT)iItem);
   BYTE* pbNtFlags = this->m_pbNtFlags;
   // Don't push the same nonterminal more than once to the same column
   if (!(pbNtFlags[nNt] & NT_PREDICTED)) {
      // Push all right hand sides of this nonterminal.
      // The states created here are unique within the column:
      // each nonterminal is predicted only once in a column, and
      // all other states in it have the dot past the first item
      // (or, in the first column, belong to the root nonterminal,
      // which is not predicted again). We thus skip looking for
      // identical states, which matters since a large majority
      // of all states are created here.
      pbNtFlags[nNt] |= NT_PREDICTED;
      UINT nPred;
      const Prediction* pPred = (*this->m_pGrammar)[iItem]->getPredictions(nPred);
      for (UINT k = 0; k < nPred; k++) {
         // Only create a state for the production if it is of
         // any use, i.e. if the production can begin with the
         // current token or derive nothing
         if (this->viable(pPred[k].nFilter, pPred[k].pProd, 0, pEi)) {
            State* psNew = new (this->m_store) State(iItem, pPred[k].pProd,
               pPred[k].iFirst, i);
            this->pushNew(psNew, pEi);
         }
      }
   }
   // If the nonterminal has been completed in this column without
   // consuming any token, the dot can move over it right away, once for
   // each element of the H set that refers to it (visited in the same
   // order as they occur in the H set itself, i.e. the most recently
   // added first).
   // NOTE: this must be done for every state, not only for the
   // first one that has the nonterminal at its dot
   if (pbNtFlags[nNt] & NT_IN_H) {
      INT iNext;
      if (this->canAdvance(pState, pEi, iNext)) {
         HNode* ph = this->m_ppHByNt[nNt];
         while (ph) {
            ASSERT(ph->getNt() == iItem);
            Node* pY = this->makeNode(pState, i, ph->getV());
            State* psNew = new (this->m_store) State(pState, pY, iNext);
            this->push(psNew, pEi);
            ph = ph->getNtNext();
         }
      }
   }
}

inline void ParseRun::complete(State* pState, UINT i, Column* pEi)
{
   // The Earley completer, for a state of column i whose dot is at
   // the end of its production: the nonterminal of the state has been
   // derived, from the column where the state started up to this one
   INT iNtB = pState->getNt();
   UINT nStart = pState->getStart();
   Node* pW = pState->getNode();
   if (!pW) {
      Label label(iNtB, 0, NULL, i, i);
      pW = this->m_ndV.lookupOrAdd(label);
      pW->addFamily(pState->getProd(), NULL, NULL); // Epsilon production
   }
   if (nStart == i)
      // Derived without consuming any token: note it in the H set, for
      // the states that are yet to come to this column (see predict())
      this->addToH(iNtB, pW);
   // Move the dot of the states that were waiting for the nonterminal
   State* psNt = this->m_pCol[nStart]->getNtHead(iNtB);
   while (psNt) {
      INT iNext;
      if (this->canAdvance(psNt, pEi, iNext)) {
         Node* pY = this->makeNode(psNt, i, pW);
         State* psNew = new (this->m_store) State(psNt, pY, iNext);
         this->push(psNew, pEi);
      }
      psNt = psNt->getNtNext();
   }
}

BOOL ParseRun::scan(UINT i, Column* pEi)
{
   // The Earley scanner: move the states of column i that have a
   // terminal at the dot which matches the token of the column over to
   // the next column, with the dot past the terminal. Returns false
   // if the parse is thereby found to have failed.
   State* pQ = pEi->takeScan();
   if (!pQ)
      return true;
   ASSERT(i < this->m_nTokens);
   Column* pNext = this->m_pCol[i + 1];
   // The node of the token itself
   Label label(pEi->getToken(), 0, NULL, i, i + 1);
   Node* pV = this->m_pForest->newNode(label);
   // Open up the next column
   // (the last column, at i + 1 == nTokens, has no token)
   BOOL bToken = i + 1 < this->m_nTokens;
   pNext->startParse(this->m_nHandle,
      (bToken && this->m_ppCaches) ? this->m_ppCaches[i + 1] : NULL,
      (bToken && this->m_ppTokenRecs) ? this->m_ppTokenRecs[i + 1] : NULL);
   // Would any state have been moved without the lookahead filter?
   BOOL bOther = false;
   while (pQ) {
      State* psNext = pQ->getNext();
      INT iNext;
      if (this->canAdvance(pQ, pNext, iNext)) {
         Node* pY = this->makeNode(pQ, i + 1, pV);
         // Instead of throwing away the old state and creating
         // a new almost identical one, re-use the old after
         // 'incrementing' it by moving the dot one step to the right
         pQ->increment(pY, iNext);
         this->push(pQ, pNext);
      }
      else
      if (iNext < 0)
         // The state can't be moved to the next column, and is left
         // behind; without the lookahead filter, it would have been
         // moved, as it does not have a terminal at the dot
         bOther = true;
      // Otherwise, the state can't be moved to the next column,
      // and is simply left behind
      pQ = psNext;
   }
   if (bOther && !pNext->getScan() && pNext->isEmpty()) {
      // No state made it to the next column, so the parse fails.
      // Without the lookahead filter, the next column would not be
      // empty, and the failure would be found out one column later
      // (or at the end of the parse, if the next column is the last
      // one): report it accordingly.
      pNext->stopParse();
      this->m_nErrorToken = (i + 1 >= this->m_nTokens) ? this->m_nTokens : i + 2;
      return false;
   }
   return true;
}

Node* ParseRun::run(void)
{
   const UINT nTokens = this->m_nTokens;
   const UINT nNonterminals = this->m_pGrammar->getNumNonterminals();

   // Obtain the working memory: the columns...
   this->m_pCol = new Column* [nTokens + 1];
   for (UINT k = 0; k <= nTokens; k++) {
      // (The token of the sentinel column is -1)
      UINT nToken = k == nTokens ? (UINT)-1 :
         (this->m_pnToklist ? this->m_pnToklist[k] : k);
      this->m_pCol[k] = new Column(this->m_pParser, nToken);
      this->m_nColumns = k + 1;
   }
   // ...the flags of the nonterminals, and the index of the H set
   // (a block of a column has room for a pointer per nonterminal)
   this->m_pbNtFlags = new BYTE[nNonterminals];
   this->m_ppHByNt = (HNode**)this->m_pParser->getColumnPool().alloc();
   memset(this->m_ppHByNt, 0, nNonterminals * sizeof(HNode*));

   // Go through the columns. The loop ends early, with i <= nTokens,
   // if the parse fails.
   UINT i = 0;
   if (this->start())
      for (; i <= nTokens; i++) {

         Column* pEi = this->m_pCol[i];
         State* pState = pEi->nextState();

#ifdef DEBUG
         printf("Column %u, token %d\n", i, pEi->getToken());
#endif

         if (!pState && !pEi->getScan()) {
            // No parse available at token i-1
            this->m_nErrorToken = i;
            break;
         }

         // No nonterminals seen yet
         memset(this->m_pbNtFlags, 0, nNonterminals * sizeof(BYTE));
         if (i == 0)
            // The productions of the root nonterminal are already in the
            // first column: don't let the predictor push them again
            this->m_pbNtFlags[~((UINT)this->m_iStartNt)] = NT_PREDICTED;

         // The predictor and the completer: take the states of the
         // column in turn, including those that are added on the way
         while (pState) {
            INT iItem = pState->prodDot();
            if (iItem < 0)
               this->predict(pState, iItem, i, pEi);
            else
            if (iItem == 0)
               this->complete(pState, i, pEi);
            pState = pEi->nextState();
         }

         // Done processing this column: clean up after it
         this->clearH();
         this->m_ndV.reset();
         pEi->stopParse();
         // From here on, states are added to the next column
         this->m_states.clear();

         // The scanner
         if (!this->scan(i, pEi))
            break;
      }

   Node* pResult = NULL;
   if (i > nTokens) {
      // Completed the token loop
      Column* pLast = this->m_pCol[nTokens];
      pLast->resetEnum();
      State* ps = pLast->nextState();
      while (ps && !pResult) {
         // Look through the end states until we find one that spans the
         // entire parse tree and derives the starting nonterminal
         pResult = ps->getResult(this->m_iStartNt);
         if (!pResult)
            ps = pLast->nextState();
      }
      if (!pResult)
         // No parse available at the last column
         this->m_nErrorToken = nTokens;
   }

   this->m_pForest->countNodes();
   if (pResult) {
#ifdef DEBUG
      pResult->dump(this->m_pGrammar);
#endif
      // The resulting tree lives in the forest, which is deleted when
      // the caller calls deleteForest() on the result node
      this->m_pForest.release();
   }
   return pResult;
}


Parser::Parser(Grammar* p, MatchingFunc pMatchingFunc, AllocFunc pAllocFunc)
   : m_pGrammar(p), m_pMatchingFunc(pMatchingFunc), m_pAllocFunc(pAllocFunc),
      m_matcher(p ? p->getNumTerminals() : 0), m_bLookahead(true),
      m_colPool(Parser::columnBlockSize(p), Parser::maxFreeColumns(p))
{
   ASSERT(this->m_pGrammar != NULL);
   ASSERT(this->m_pMatchingFunc != NULL);
}

size_t Parser::columnArraySize(UINT nNonterminals)
{
   // The size of an array of a pointer for each nonterminal, rounded up
   // so that an array of 64-bit words can follow it
   size_t nBytes = (size_t)nNonterminals * sizeof(State*);
   return (nBytes + sizeof(UINT64) - 1) & ~(sizeof(UINT64) - 1);
}

size_t Parser::columnBlockSize(Grammar* pGrammar)
{
   // The size of the block of a column: a pointer for each nonterminal,
   // and a bit for each nonterminal in whole 64-bit words
   UINT nNonterminals = pGrammar ? pGrammar->getNumNonterminals() : 0;
   return Parser::columnArraySize(nNonterminals) +
      ((size_t)nNonterminals + 63) / 64 * sizeof(UINT64);
}

UINT Parser::maxFreeColumns(Grammar* pGrammar)
{
   // The number of free blocks of columns to keep
   size_t n = MAX_FREE_COLUMN_BYTES / (Parser::columnBlockSize(pGrammar) + 1);
   return n < 16 ? 16 : (n > 1024 ? 1024 : (UINT)n);
}

Parser::~Parser(void)
{
   // A program that deletes its parser wants its memory back: return
   // the free blocks of the shared pool to the heap as well (those of
   // the columns go with m_colPool). Other parsers obtain them anew.
   BlockPool::shared().trim(0);
}

BYTE* Parser::allocCache(UINT nHandle, UINT nToken, BOOL* pbNeedRelease)
{
   // Create a fresh token/terminal matching cache: two bits for each
   // terminal (which are numbered from 1), followed by the lookahead
   // cache, which has two bits for each class of nonterminals
   // (see Column::matches() and Column::canStart())
   UINT nSize = Matcher::cacheSize(this->getNumTerminals()) +
      (this->m_pGrammar->getNumClasses() + 3) / 4;
   BYTE* abCache = NULL;
   *pbNeedRelease = false;
   if (this->m_pAllocFunc)
      // There is a cache allocation function: call it
      abCache = this->m_pAllocFunc(nHandle, nToken, nSize);
   if (!abCache) {
      // Either no cache allocation function, or it returned NULL
      // Allocate our own buffer and initialize it to zero
      abCache = new BYTE[nSize];
      memset(abCache, 0, nSize * sizeof(BYTE));
      *pbNeedRelease = true;
   }
   return abCache;
}

void Parser::releaseCache(BYTE* abCache)
{
   // Release a token/terminal matching cache
   // (Only call if *pbNeedRelease was true after calling allocCache())
   delete [] abCache;
}

Node* Parser::parse(UINT nHandle, INT iStartNt, UINT* pnErrorToken,
   UINT nTokens, const UINT pnToklist[],
   BYTE* const* ppCaches, const BYTE* const* ppTokenRecs)
{
   // Parse a sequence of tokens: see ParseRun, which does the work.
   // If pnToklist is NULL, a sequence of integers 0..nTokens-1 will be used.
   // If ppCaches is given, it has the matching cache of each token (the
   // buffer that the cache allocation callback would return for it), or
   // NULL for the tokens whose cache is to be asked for through the
   // callback. Likewise ppTokenRecs and the packed matching data of the
   // tokens. This saves two calls into the host language for every token
   // that it has seen before.
   if (pnErrorToken)
      *pnErrorToken = 0;
   // Sanity checks
   if (!nTokens)
      return NULL;
   if (!this->m_pGrammar)
      return NULL;
   if (iStartNt >= 0)
      // Root must be nonterminal (index < 0)
      return NULL;
   if (!(*this->m_pGrammar)[iStartNt])
      // No or invalid root nonterminal
      return NULL;
   ParseRun run(this, nHandle, iStartNt, nTokens, pnToklist, ppCaches, ppTokenRecs);
   Node* pResult = run.run();
   if (!pResult && pnErrorToken)
      *pnErrorToken = run.getErrorToken();
   return pResult; // The caller should call Node::destroyForest() on this after using it
}

BOOL defaultMatcher(UINT, UINT nToken, UINT nTerminal)
{
   // The matching function of a parser that is not given one:
   // a token matches the terminal that has its number
   return nToken == nTerminal;
}

void Parser::reportAllocs(void)
{
   printf("States          : %6d %8d\n", State::ac.getBalance(), State::ac.numAllocs());
   printf("...discarded    : %6s %8d\n", "", nDiscardedStates.load(std::memory_order_relaxed));
   printf("StateChunks     : %6d %8d\n", acChunks.getBalance(), acChunks.numAllocs());
   printf("Columns         : %6d %8d\n", Column::ac.getBalance(), Column::ac.numAllocs());
   printf("HNodes          : %6d %8d\n", HNode::ac.getBalance(), HNode::ac.numAllocs());
   printf("NodeDict lookups: %6s %8d\n", "", NodeDict::acLookups.numAllocs());
   printf("Matching calls  : %6s %8d\n", "", Column::acMatches.numAllocs());
   printf("...thereof native: %5s %8d\n", "", Column::acNativeMatches.numAllocs());
}
