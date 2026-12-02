/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: parse forest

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

   The result of a parse: a shared packed parse forest (SPPF), which
   holds all parse trees of the input. A Node is labeled with what it
   derives and the tokens that it spans, and has one family of children
   for each way of deriving it. All nodes of a parse live in a Forest,
   which is deleted as a whole (deleteForest()).

   The parser creates the forest (eparser.cpp); the reducer reads it, and
   attaches its own nodes to those of the forest (ereducer.cpp).

*/

#ifndef EFOREST_H
#define EFOREST_H

#include "ebase.h"
#include "ememory.h"
#include "egrammar.h"


class Node;
class Forest;
class Reducer;
struct RNode;


class Label {

   // A Label is associated with a Node.

   friend class Node;
   friend class Reducer;

private:

   INT m_iNt;
   UINT m_nDot;
   Production* m_pProd;
   UINT m_nI;
   UINT m_nJ;

public:

   Label(INT iNt, UINT nDot, Production* pProd, UINT nI, UINT nJ)
      : m_iNt(iNt), m_nDot(nDot), m_pProd(pProd), m_nI(nI), m_nJ(nJ)
      { }

   // Note: member-wise comparison, rather than memcmp() of the
   // whole struct, which would depend on the absence of padding
   BOOL operator==(const Label& other) const
      {
         return this->m_iNt == other.m_iNt &&
            this->m_nDot == other.m_nDot &&
            this->m_pProd == other.m_pProd &&
            this->m_nI == other.m_nI &&
            this->m_nJ == other.m_nJ;
      }

   // Content-based hash, deliberately independent of memory
   // addresses (the production is represented by its id, not
   // its pointer), so that hash-derived orderings are stable
   // between runs
   UINT getHash(void) const
      {
         UINT h = (UINT)this->m_iNt;
         h = h * 31 + this->m_nDot;
         h = h * 31 + (this->m_pProd ? this->m_pProd->getId() : (UINT)-1);
         h = h * 31 + this->m_nI;
         h = h * 31 + this->m_nJ;
         return h;
      }

};


class Node {

   // A node in the parse forest (SPPF). Nodes are created within
   // a Forest, which owns their storage: they are not deleted
   // individually, but all at once when the Forest is deleted.

   friend class Reducer;

private:

   struct FamilyEntry {
      Production* pProd;
      Node* p1;
      Node* p2;
      FamilyEntry* pNext;
   };

   // Note: the layout of the following three members is known to
   // the Python side (see struct Node in eparser_build.py)
   Label m_label;
   FamilyEntry* m_pHead;
   Forest* m_pForest;      // The forest that owns this node
   // The node of the reducer (see ereducer.cpp) that corresponds
   // to this node, if any
   struct RNode* m_pR;

   static AllocCounter ac;

   void _dump(Grammar*, UINT nIndent);

protected:

public:

   Node(const Label&, Forest*);

   // Account for a batch of node allocations and frees
   // (nodes are not counted individually, for performance reasons)
   static void count(UINT nAllocs, UINT nFrees)
      { Node::ac.add(nAllocs, nFrees); }

   void addFamily(Production*, Node* pW, Node* pV);

   BOOL hasLabel(const Label& label) const
      { return this->m_label == label; }

   // Deterministic content-based hash of this node's label
   UINT getHash(void) const
      { return this->m_label.getHash(); }

   void dump(Grammar*);

   static UINT numCombinations(Node*);

   // Delete the forest that a node belongs to
   static void destroyForest(Node*);

   // Print the line of the allocation report that is about nodes
   static void reportAllocs(void);

};


class Forest {

   // A Forest owns the storage of all tree nodes, and of their families
   // of children, that are created during a parse. Storage is handed
   // out sequentially from large slabs and is never released piecemeal:
   // it is all freed in one go when the Forest is deleted, which happens
   // in deleteForest() - or at the end of the parse, if it fails.

   // Most nodes created during a parse do not end up in the resulting
   // tree. They used to be reference counted and released as soon as
   // possible, at a considerable cost on the hot path of the parser.
   // Now, they simply stay in the Forest until it is deleted, which is
   // typically a few milliseconds after the parse completes.

private:

   // A slab is a block of the shared pool (see BlockPool)
   static const UINT SLAB_ITEMS = (UINT)(BlockPool::BLOCK_SIZE / sizeof(void*)) - 1;

   struct Slab {
      Slab* pNext;
      void* aStorage[SLAB_ITEMS];   // Pointer-aligned storage
   };

   static_assert(sizeof(Slab) == BlockPool::BLOCK_SIZE,
      "A slab of a forest must be a block of the shared pool");

   // A block of storage that is too large for a slab
   struct Large {
      Large* pNext;
   };

   Slab* m_pSlabs;      // List of all slabs, the newest one first
   Large* m_pLarge;     // List of large blocks
   BYTE* m_pFree;       // The first free byte in the newest slab
   BYTE* m_pEnd;        // The end of the newest slab
   UINT m_nNodes;       // The number of nodes allocated
   UINT m_nCounted;     // The number of nodes added to the global counter

   void addSlab(void)
      {
         Slab* pSlab = (Slab*)BlockPool::shared().alloc();
         pSlab->pNext = this->m_pSlabs;
         this->m_pSlabs = pSlab;
         this->m_pFree = (BYTE*)pSlab->aStorage;
         this->m_pEnd = this->m_pFree + sizeof(pSlab->aStorage);
      }

public:

   Forest(void)
      : m_pSlabs(NULL), m_pLarge(NULL), m_pFree(NULL), m_pEnd(NULL),
         m_nNodes(0), m_nCounted(0)
      { }

   ~Forest(void)
      {
         BlockPool& pool = BlockPool::shared();
         Slab* p = this->m_pSlabs;
         while (p) {
            Slab* pNext = p->pNext;
            pool.release((void*)p);
            p = pNext;
         }
         Large* pl = this->m_pLarge;
         while (pl) {
            Large* pNext = pl->pNext;
            ::operator delete((void*)pl);
            pl = pNext;
         }
         // All nodes are hereby freed
         Node::count(this->m_nNodes - this->m_nCounted, this->m_nNodes);
      }

   // Allocate storage; the size is rounded up to a multiple of the pointer size
   void* alloc(size_t nBytes)
      {
         nBytes = (nBytes + sizeof(void*) - 1) & ~(sizeof(void*) - 1);
         if ((size_t)(this->m_pEnd - this->m_pFree) < nBytes) {
            if (nBytes > sizeof(void*) * SLAB_ITEMS / 4) {
               // A large request: give it a block of its own, instead
               // of abandoning what is left of the current slab
               // (or overflowing a new one)
               const size_t nHeader = 2 * sizeof(void*);
               Large* pl = (Large*)::operator new(nHeader + nBytes);
               pl->pNext = this->m_pLarge;
               this->m_pLarge = pl;
               return (void*)((BYTE*)pl + nHeader);
            }
            this->addSlab();
         }
         void* pv = (void*)this->m_pFree;
         this->m_pFree += nBytes;
         return pv;
      }

   // Create a node within the forest
   Node* newNode(const Label& label)
      {
         this->m_nNodes++;
         return new (this->alloc(sizeof(Node))) Node(label, this);
      }

   // Account for the nodes allocated so far in the global counter
   void countNodes(void)
      {
         Node::count(this->m_nNodes - this->m_nCounted, 0);
         this->m_nCounted = this->m_nNodes;
      }

};


// The following are defined here, and not in eforest.cpp, since the
// parser creates a node and adds a family for most of its states

inline Node::Node(const Label& label, Forest* pForest)
   : m_label(label), m_pHead(NULL), m_pForest(pForest), m_pR(NULL)
{
   // Note: nodes are counted in batches, by the Forest
}

inline void Node::addFamily(Production* pProd, Node* pW, Node* pV)
{
   // pW may be NULL, or both may be NULL if epsilon
   FamilyEntry* p = this->m_pHead;
   while (p) {
      if (p->pProd == pProd && p->p1 == pW && p->p2 == pV)
         // We already have the same family entry
         return;
      p = p->pNext;
   }
   // Not already there: create a new entry
   p = (FamilyEntry*)this->m_pForest->alloc(sizeof(FamilyEntry));
   p->pProd = pProd;
   p->p1 = pW;
   p->p2 = pV;
   p->pNext = this->m_pHead;
   this->m_pHead = p;
}


#endif // EFOREST_H
