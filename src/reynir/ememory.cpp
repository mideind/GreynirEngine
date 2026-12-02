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

   The pool of blocks that the working memory of a parse and its forest
   come from. See ememory.h.

*/

#include <stdio.h>

#include "ememory.h"


// The most blocks of the shared pool that are kept when they are free
// (16 MB). A sentence of 20 tokens typically needs 25 to 30 blocks.
static const UINT MAX_FREE_BLOCKS = 256;

BlockPool::~BlockPool(void)
{
   this->trim(0);
}

NOINLINE void* BlockPool::alloc(void)
{
   Link* p;
   {
      std::lock_guard<std::mutex> lock(this->m_mutex);
      p = this->m_pFree;
      if (p) {
         this->m_pFree = p->pNext;
         this->m_nFree--;
      }
   }
   void* pv = (void*)p;
   if (!pv) {
      pv = ::operator new(this->m_nSize);
      this->m_ac++;
   }
#if defined(DEBUG) || defined(EPARSER_ASSERT)
   // A block is not initialized, whether it is new or has been used
   // before. Fill it with a pattern, so that code that assumes memory
   // from the heap to be zeroed (as it mostly is when it comes fresh
   // from the operating system) fails in a build with assertions.
   memset(pv, 0xA5, this->m_nSize);
#endif
   return pv;
}

NOINLINE void BlockPool::release(void* pv)
{
   Link* p = (Link*)pv;
   {
      std::lock_guard<std::mutex> lock(this->m_mutex);
      if (this->m_nFree < this->m_nMaxFree) {
         p->pNext = this->m_pFree;
         this->m_pFree = p;
         this->m_nFree++;
         return;
      }
   }
   ::operator delete(pv);
   this->m_ac--;
}

void BlockPool::trim(UINT nKeep)
{
   for (;;) {
      Link* p;
      {
         std::lock_guard<std::mutex> lock(this->m_mutex);
         if (this->m_nFree <= nKeep)
            return;
         p = this->m_pFree;
         this->m_pFree = p->pNext;
         this->m_nFree--;
      }
      ::operator delete((void*)p);
      this->m_ac--;
   }
}

UINT BlockPool::numFree(void)
{
   std::lock_guard<std::mutex> lock(this->m_mutex);
   return this->m_nFree;
}

BlockPool& BlockPool::shared(void)
{
   // The pool is never deleted: a forest may be deleted at any time,
   // also while the process is shutting down
   static BlockPool* pPool = new BlockPool(BlockPool::BLOCK_SIZE, MAX_FREE_BLOCKS);
   return *pPool;
}


void BlockPool::reportAllocs(void)
{
   // The blocks of the shared pool: those that it holds (free or in
   // use) and that it has ever obtained from the heap; and those that
   // are free
   BlockPool& pool = BlockPool::shared();
   printf("Pooled blocks   : %6d %8d\n", pool.numHeld(), pool.numObtained());
   printf("Free blocks     : %6s %8d\n", "", pool.numFree());
}
