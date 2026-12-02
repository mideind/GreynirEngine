/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: memory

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

   Where the memory of the parser comes from, and how it is accounted for:

   * BlockPool keeps the large blocks that a parse works in (its states,
     its forest, the arrays of its columns) from one parse to the next.
   * Pool hands out small objects of one type within a single parse.
   * AllocCounter counts the objects of a class that are created and
     destroyed, for the allocation report (printAllocationReport()).

*/

#ifndef EMEMORY_H
#define EMEMORY_H

#include <atomic>
#include <mutex>

#include "ebase.h"


class AllocCounter {

   // A utility class to count allocated instances
   // of an instrumented class. Add this as a static
   // member (named e.g. 'ac') of the class to be watched
   // and call ac++ and ac-- in the constructor and destructor,
   // respectively.

   // The counters are atomic (with relaxed ordering, which is
   // sufficient for statistics) so that concurrent parses in
   // multiple threads do not cause data races.

private:

   std::atomic<UINT> m_nAllocs;
   std::atomic<UINT> m_nFrees;

public:

   AllocCounter(void)
      : m_nAllocs(0), m_nFrees(0)
      { }
   ~AllocCounter(void)
      { }

   void operator++(int)
      { this->m_nAllocs.fetch_add(1, std::memory_order_relaxed); }
   void operator--(int)
      {
         ASSERT(this->numAllocs() > this->numFrees());
         this->m_nFrees.fetch_add(1, std::memory_order_relaxed);
      }
   // Add a batch of allocations and frees in one go. This is used
   // for objects that are created and destroyed at a high rate within
   // a single parse (States in particular): they are counted in plain
   // parse-local counters and added here once per chunk or column, since
   // an atomic increment per object is a measurable cost on the hot path.
   void add(UINT nAllocs, UINT nFrees)
      {
         if (nAllocs)
            this->m_nAllocs.fetch_add(nAllocs, std::memory_order_relaxed);
         if (nFrees)
            this->m_nFrees.fetch_add(nFrees, std::memory_order_relaxed);
      }
   UINT numAllocs(void) const
      { return this->m_nAllocs.load(std::memory_order_relaxed); }
   UINT numFrees(void) const
      { return this->m_nFrees.load(std::memory_order_relaxed); }
   INT getBalance(void) const
      { return (INT)(this->numAllocs() - this->numFrees()); }

};


class BlockPool {

   // A pool of blocks of memory, all of the same size, that are kept
   // between parses.

   // A parse needs a few megabytes of working memory - for its states,
   // for the nodes of the parse forest, and an array of a pointer per
   // nonterminal for every column - and all of it is released again
   // within milliseconds. If that memory comes from the heap each time,
   // and goes back to it, the C library may return it to the operating
   // system in between (glibc does so when more than 128 KB is free at
   // the top of the heap), and every page is then faulted in anew by the
   // next parse. Whether that happens depends on what else is on the
   // heap of the process, so the same program could parse at a different
   // speed from one run to the next, by up to a quarter of the time
   // spent in the parser core.

   // The blocks are not initialized, neither when they are new nor when
   // they are handed out again. The pool is shared by all threads; up to
   // nMaxFree blocks are kept, and the rest go back to the heap.

private:

   struct Link {
      Link* pNext;
   };

   std::mutex m_mutex;
   Link* m_pFree;       // The blocks that are free, most recently released first
   size_t m_nSize;      // The size of each block, in bytes
   UINT m_nFree;        // The number of free blocks
   UINT m_nMaxFree;     // The maximum number of free blocks to keep
   // Statistics: the blocks obtained from the heap and returned to it
   AllocCounter m_ac;

   BlockPool(const BlockPool&);
   BlockPool& operator=(const BlockPool&);

public:

   // The size of the blocks of the pool that is shared by all parsers
   static const size_t BLOCK_SIZE = 64 * 1024;

   BlockPool(size_t nSize, UINT nMaxFree)
      : m_pFree(NULL), m_nSize(nSize < sizeof(Link) ? sizeof(Link) : nSize),
         m_nFree(0), m_nMaxFree(nMaxFree)
      { }
   ~BlockPool(void);

   size_t getSize(void) const
      { return this->m_nSize; }

   // Obtain a block, from the pool or else from the heap
   void* alloc(void);
   // Hand a block back
   void release(void*);
   // Return free blocks to the heap until at most nKeep are left
   void trim(UINT nKeep);
   // The number of free blocks
   UINT numFree(void);
   // The number of blocks that the pool has obtained from the heap and
   // not returned to it (free or in use), and that it has ever obtained
   INT numHeld(void) const
      { return this->m_ac.getBalance(); }
   UINT numObtained(void) const
      { return this->m_ac.numAllocs(); }

   // The pool of blocks of BLOCK_SIZE bytes that all parsers share
   static BlockPool& shared(void);

   // Print the lines of the allocation report that are about that pool
   static void reportAllocs(void);

};


template<class T> class Pool {

   // A simple pool allocator for small objects of a single type that
   // are created and destroyed at a high rate within a parse. Storage
   // for released objects is kept in a free list and handed out again;
   // all memory is returned to the heap when the pool is destroyed.
   // The pool hands out raw storage: use placement new to construct
   // objects in it and call their destructors explicitly, if needed.
   // A pool is owned and used by a single parse, i.e. a single thread.

private:

   static const UINT SLAB_SIZE = 256; // Number of objects in each slab

   union Slot {
      Slot* pNext;            // Next free slot
      void* pAlign;           // Ensure pointer alignment
      BYTE ab[sizeof(T)];     // Storage for an object
   };

   struct Slab {
      Slab* pNext;
      Slot aSlots[SLAB_SIZE];
   };

   Slab* m_pSlabs;   // List of all slabs
   Slot* m_pFree;    // List of free slots
   UINT m_nUsed;     // Number of slots handed out from the newest slab

public:

   Pool(void)
      : m_pSlabs(NULL), m_pFree(NULL), m_nUsed(SLAB_SIZE)
      { }
   ~Pool(void)
      {
         Slab* p = this->m_pSlabs;
         while (p) {
            Slab* pNext = p->pNext;
            delete p;
            p = pNext;
         }
      }

   void* alloc(void)
      {
         Slot* p = this->m_pFree;
         if (p) {
            // Re-use a previously released slot
            this->m_pFree = p->pNext;
            return (void*)p;
         }
         if (this->m_nUsed >= SLAB_SIZE) {
            // The newest slab is exhausted (or there is none): add a slab
            Slab* pSlab = new Slab;
            pSlab->pNext = this->m_pSlabs;
            this->m_pSlabs = pSlab;
            this->m_nUsed = 0;
         }
         return (void*)&this->m_pSlabs->aSlots[this->m_nUsed++];
      }

   void release(void* pv)
      {
         Slot* p = (Slot*)pv;
         p->pNext = this->m_pFree;
         this->m_pFree = p;
      }

};


#endif // EMEMORY_H
