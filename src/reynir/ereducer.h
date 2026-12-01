/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: reduction of parse forests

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

   What the reducer (ereducer.cpp) needs from outside to reduce a parse
   forest to its highest-scoring tree, and what it gives back. The
   reduction follows the algorithm of the ParseForestReducer class in
   reducer.py to the letter; the two tables of ReducerTables, and its two
   callbacks, give it the parts of the grammar and of the vocabulary that
   the algorithm consults.

*/

#ifndef EREDUCER_H
#define EREDUCER_H

#include "ebase.h"
#include "egrammar.h"
#include "eforest.h"


class Parser;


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


class ReducerSetup {

   // The tables and callbacks that the reducer works with for the
   // grammar of a parser: an owned copy of a ReducerTables structure.
   // A parser has one, which is empty until tables are installed.

private:

   ReducerTables m_rt;

   ReducerSetup(const ReducerSetup&);
   ReducerSetup& operator=(const ReducerSetup&);

public:

   ReducerSetup(void);
   ~ReducerSetup(void);

   // Install the tables (or remove them, if prt is NULL). They are
   // copied, so the caller's buffers need not outlive this call, and
   // they are only installed if they fit the grammar.
   void set(const ReducerTables* prt, const Grammar*);

   // The tables, or NULL if none are installed
   const ReducerTables* get(void) const
      { return this->m_rt.pnNtFlags ? &this->m_rt : NULL; }

};


// The two steps of a reduction; see reduceStart() and reduceFinish() in
// eparser_api.cpp, which call these and say what they do. They throw
// if memory runs out.
Reduction* startReduction(Parser*, Node* pRoot);
BOOL finishReduction(Reduction*, const INT* pnScores, UINT nHandle);


#endif // EREDUCER_H
