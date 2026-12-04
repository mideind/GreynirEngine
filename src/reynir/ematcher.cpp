/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: native matching of tokens with terminals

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

   See ematcher.h. The functions that evaluate a match come first; they
   mirror the matchers in binparser.py, and each says which one.

*/

#include <stdio.h>

#include "ematcher.h"


AllocCounter Matcher::acTables;


static inline BOOL defaultMatchMeaning(const TerminalSpec* pSpec,
   const MeaningRec& m, const MatchMasks& mk)
{
   // Mirrors the feature bit logic of WordMatchers.matcher_default()
   // in binparser.py
   if (m.nFlags & MF_NO_BEYGING) {
      if (m.nFlags & MF_IS_LO_SO)
         // Adjective or verb abbreviation: matches irrespective of variants
         return true;
      if (m.nFlags & MF_IS_NOUN)
         // Noun abbreviation: check gender, permit singular forms only
         return (pSpec->nFbits & (mk.genders | mk.number) & ~(m.nFbits | mk.et)) == 0;
      return pSpec->nFbits == 0;
   }
   return (pSpec->nFbits & ~m.nFbits) == 0;
}

static BOOL verbMatchMeaning(const TerminalSpec* pSpec,
   const MeaningRec& m, const MatchMasks& mk)
{
   // Mirrors BIN_Token.verb_matches() in binparser.py: does a verb
   // terminal (so_...) match a meaning of a verb? T has a bit for each
   // variant of the terminal, and F a bit for each variant whose BÍN
   // string occurs in the inflection string of the verb. What the Python
   // method asks other methods about the lemma of the verb has been asked
   // in advance, and is in the meaning record (see _verb_profile()).
   // The order of the tests is that of the Python method.
   const UINT64 T = pSpec->nFbits;
   const UINT64 F = m.nFbits;
   const UINT nFlags = pSpec->nExtra;
   if (T & mk.subj) {
      // A verb whose subject is not in the nominative case
      // ('mig langar', 'Páli þykir')
      if ((T & mk.nh) && !(F & mk.nh))
         return false;
      if (T & mk.mm)
         // For subj_mm, nothing but the middle voice matters
         return (F & mk.mm) != 0;
      if ((T & mk.gm) && !(F & mk.gm))
         return false;
      if ((T & mk.et) && !(F & mk.et))
         return false;
      if ((T & mk.ft) && !(F & mk.ft))
         return false;
      if (F & mk.expl)
         // No expletive forms for subj terminals
         return false;
      const BOOL bFormLh = (F & mk.lhpt) != 0;
      if (T & mk.lhpt)
         // Subject kind 0 is 'lhþt'
         return bFormLh && (m.nSubjects & 1u) != 0;
      if (bFormLh)
         return false;
      const BOOL bFormSagnb = (F & mk.sagnb) != 0;
      if (nFlags & SF_NONE) {
         if (((T & mk.sagnb) != 0) != bFormSagnb)
            return false;
         // Subject kind 1 is 'none'
         return (m.nSubjects & 2u) != 0;
      }
      if (bFormSagnb && !(T & mk.sagnb))
         return false;
      if ((T & mk.op) && (m.nVerbFlags & VF_CANNOT_BE_IMPERSONAL))
         return false;
      if (nFlags & SF_SUBJ_NARGS) {
         // so_1_þf_subj_op_þgf: one argument, in the given case
         if (nFlags & SF_SUBJ_LAST_EF)
            // A genitive subject is not combined with an object
            return false;
         if (!((m.nArgsPlain >> ((pSpec->nMask >> 8) & 0xFFu)) & 1u))
            return false;
      }
      // Finally, the subject case, which is the last variant of the terminal
      return ((m.nSubjects >> ((pSpec->nMask >> 16) & 0xFFu)) & 1u) != 0;
   }
   // Not a subj terminal
   if (m.nVerbFlags & VF_STRICTLY_IMPERSONAL)
      return false;
   if ((T & mk.expl) && !(F & mk.expl))
      return false;
   if ((T & mk.et) && (F & mk.ft))
      return false;
   if ((T & mk.ft) && (F & mk.et))
      return false;
   if (T & mk.verbVariants & ~F)
      // The terminal has a variant (person, mood, voice, etc.)
      // that the verb form does not have
      return false;
   if (F & mk.restrictive & ~T)
      // The verb form has a variant that must be
      // explicitly present in the terminal, but is not
      return false;
   if ((T & mk.lhpt) && (F & mk.vb) && !(T & mk.vb))
      // Only the strong declension of the past participle, unless
      // the weak one is asked for
      return false;
   if ((T & mk.bh) && (m.nVerbFlags & VF_ST))
      // Not the clipped imperative
      return false;
   if (!(nFlags & SF_HAS_NARGS)) {
      // No number of arguments in the terminal: all verbs match,
      // except that a past participle terminal can specify a case
      if ((T & mk.lhpt) && (T & mk.cases & ~F))
         return false;
      return true;
   }
   // Can the verb take arguments in the cases that the terminal has?
   if ((m.nArgs >> (pSpec->nMask & 0xFFu)) & 1u)
      return true;
   // An unknown verb can match a terminal without arguments
   return (nFlags & SF_NO_CASES) && (m.nVerbFlags & VF_UNKNOWN);
}

BOOL Matcher::evalMatch(const TerminalSpec* pSpec, const BYTE* pTokenRec,
   const MatchMasks& mk)
{
   // Native token/terminal matching. This function mirrors, exactly,
   // the semantics of the corresponding Python matchers in binparser.py
   // for the terminal kinds that are encoded natively; parity between
   // the two implementations is asserted by tests (and can be verified
   // at run-time via the parity mode).
   const TokenRec* pHdr = (const TokenRec*)pTokenRec;
   const UINT nKind = pSpec->nKindFlags & 0xFFu;
   if (nKind == T_TEXT)
      // Strong literal without category: pure token text identity,
      // valid for all token kinds (mirrors shortcut_match)
      return pHdr->nFormId != 0 && pHdr->nFormId == pSpec->nLitId;
   if (pHdr->nCountFlags & TKF_EMPTY_WORD)
      // Unknown word without BÍN meanings: per BIN_Token.matches_WORD(),
      // only a no_..._et_hk terminal without 'gr' can match natively
      // (sérnafn terminals are T_PYTHON and don't reach this point)
      return nKind == T_CAT_NOUN && (pSpec->nKindFlags & TF_MATCHES_EMPTY) != 0;
   if (nKind == T_TEXT_CAT && pHdr->nFormId != pSpec->nLitId)
      // Strong literal with category: the token text must be identical
      return false;
   const UINT n = pHdr->nCountFlags & 0xFFFFu;
   const MeaningRec* pm = (const MeaningRec*)(pTokenRec + sizeof(TokenRec));
   for (UINT i = 0; i < n; i++) {
      const MeaningRec& m = pm[i];
      switch (nKind) {
         case T_TEXT_CAT:
            // Token text already matched: require the specified category
            if (m.nCatId == pSpec->nCatId)
               return true;
            break;
         case T_LEMMA:
            // Lemma literal: interned lemma identity, optional category,
            // then default matcher logic, then the middle voice exclusion
            // for verb lemma literals and the exclusion of the definite
            // article for literals with _ángr (matcher_lemma_literal)
            if (m.nLemmaId != 0 && m.nLemmaId == pSpec->nLitId
               && (pSpec->nCatId == 0 || m.nCatId == pSpec->nCatId)
               && defaultMatchMeaning(pSpec, m, mk)
               && (!(pSpec->nKindFlags & TF_MM_EXCLUDE) || !(m.nFbits & mk.mm))
               && (!(pSpec->nKindFlags & TF_NO_ARTICLE) || !(m.nFbits & mk.gr)))
               return true;
            break;
         case T_CAT_DEFAULT:
            if (m.nMappedCatId == pSpec->nCatId
               && defaultMatchMeaning(pSpec, m, mk))
               return true;
            break;
         case T_CAT_MASK:
            // abfn/pfn: masked feature bit test (matcher_abfn/matcher_pfn)
            if (m.nCatId == pSpec->nCatId
               && (pSpec->nFbits & pSpec->nMask & ~m.nFbits) == 0)
               return true;
            break;
         case T_CAT_FIRST:
            // töl: category only, variants don't disqualify (matcher_töl)
            if (m.nMappedCatId == pSpec->nCatId)
               return true;
            break;
         case T_CAT_NOUN:
            // no_...: mirrors matcher_no()
            if (!(m.nFlags & MF_IS_NOUN))
               break;
            if (pSpec->nKindFlags & TF_ABBREV) {
               // no_abbrev: only match meanings without inflection info
               if (m.nFlags & MF_NO_BEYGING)
                  return true;
               break;
            }
            if (m.nFlags & MF_NAME_FL)
               // Person/family names are only matched by person terminals
               break;
            if (m.nFlags & MF_NO_BEYGING) {
               // No case/number info (probably a foreign word):
               // check gender only, and don't match a demand for
               // the definite article ('gr')
               if ((pSpec->nFbits & mk.genders & ~m.nFbits) == 0
                  && (pSpec->nFbits & mk.gr) == 0)
                  return true;
            }
            else {
               if ((pSpec->nFbits & ~m.nFbits) == 0)
                  return true;
            }
            break;
         case T_CAT_LO:
            // lo_... without ending constraints (matcher_lo)
            if (m.nCatId != pSpec->nCatId)
               break;
            if ((pSpec->nKindFlags & TF_SCASE) && !((m.nSubjects >> pSpec->nExtra) & 1u))
               // The terminal demands an adjective that can take a subject
               // in a particular case, and this one can not
               break;
            // Abbreviations match regardless of variants
            if ((m.nFlags & MF_NO_BEYGING) || (pSpec->nFbits & ~m.nFbits) == 0)
               return true;
            break;
         case T_CAT_SO:
            // so_...: mirrors matcher_so()
            if (m.nCatId != pSpec->nCatId)
               break;
            if (m.nFlags & MF_NO_BEYGING) {
               // An abbreviated verb matches all forms
               // except the present participle
               if ((pSpec->nFbits & mk.lhnt) != mk.lhnt)
                  return true;
               break;
            }
            if (verbMatchMeaning(pSpec, m, mk))
               return true;
            break;
         case T_CAT_AO:
            // ao_... without ending constraints (matcher_ao)
            if (m.nCatId == pSpec->nCatId
               && (pSpec->nFbits & ~m.nFbits) == 0)
               return true;
            break;
         default:
            break;
      }
   }
   return false;
}

static inline BOOL hasCategory(const BYTE* pTokenRec, UINT nCatId)
{
   // Return true if any meaning of the token has the given (raw) category
   const TokenRec* pHdr = (const TokenRec*)pTokenRec;
   const UINT n = pHdr->nCountFlags & 0xFFFFu;
   const MeaningRec* pm = (const MeaningRec*)(pTokenRec + sizeof(TokenRec));
   for (UINT i = 0; i < n; i++)
      if (pm[i].nCatId == nCatId)
         return true;
   return false;
}

BOOL Matcher::match(UINT nTerminal, const BYTE* pRec, BOOL& b) const
{
   // Decide whether a terminal matches a token, given the packed
   // matching data of the token, if that can be done without asking
   // Python. Returns true if so, and the answer in b.
   b = false;
   const TerminalSpec* pSpec = this->getSpec(nTerminal);
   if (pSpec == NULL || pRec == NULL)
      return false;
   const UINT nKindFlags = pSpec->nKindFlags;
   const UINT nKind = nKindFlags & 0xFFu;
   const UINT nTokenFlags = ((const TokenRec*)pRec)->nCountFlags;
   if (nKind != T_PYTHON &&
      (nKind == T_TEXT || (nTokenFlags & (TKF_FAST | TKF_EMPTY_WORD)) != 0) &&
      (nKind != T_CAT_SO || (nTokenFlags & (TKF_VERBS | TKF_EMPTY_WORD)) != 0)) {
      // The native fast path can decide T_TEXT terminals for any token,
      // and all non-T_PYTHON terminals for word tokens (TKF_FAST for
      // tokens with BÍN meanings, TKF_EMPTY_WORD for unknown words) -
      // except that verb terminals can only be decided for tokens
      // whose meaning records describe their verbs (TKF_VERBS)
      b = Matcher::evalMatch(pSpec, pRec, this->m_masks);
      return true;
   }
   if ((nKindFlags & TF_NO_NONWORD) != 0 && (nTokenFlags & TKF_NONWORD) != 0)
      // The terminal can only match word tokens, and this is not one
      // (it is a number, a person name, punctuation, etc.): no match
      return true;
   if ((nKindFlags & TF_NEEDS_CAT) != 0 && (nTokenFlags & TKF_FAST) != 0 &&
      !hasCategory(pRec, pSpec->nCatId))
      // The terminal is matched in Python, but it can only match a
      // meaning of its own word category, and the token has none
      // (typically, a verb terminal and a word that is not a verb)
      return true;
   if ((nKindFlags & (TF_NEEDS_FLAG | TF_IS_FLAG)) != 0 && (nTokenFlags & TKF_FAST) != 0) {
      // The terminal is matched in Python, by a matcher that depends
      // on a property of the token which is noted in its flags
      if ((nTokenFlags & pSpec->nExtra) == 0)
         // The token lacks the property: no match (typically,
         // a preposition terminal and a word that is not a preposition)
         return true;
      if (nKindFlags & TF_IS_FLAG) {
         // The property is all that the matcher looks at
         b = true;
         return true;
      }
   }
   return false;
}


Matcher::Matcher(UINT nTerminals)
   : m_nTerminals(nTerminals), m_pSpecs(NULL), m_nSpecs(0), m_pMeaningsFunc(NULL),
      m_bParity(false), m_nParityMismatches(0)
{
   memset(&this->m_masks, 0, sizeof(MatchMasks));
}

Matcher::~Matcher(void)
{
   if (this->m_pSpecs) {
      delete [] this->m_pSpecs;
      Matcher::acTables--;
   }
}

void Matcher::setTable(const BYTE* pSpecs, UINT nSpecs,
   MeaningsFunc fpMeanings, const BYTE* pMasks, BOOL bParity)
{
   // Install (or remove, if pSpecs is NULL) a native matching table.
   // The spec table and mask structure are copied, so the caller's
   // buffers need not outlive this call.
   if (this->m_pSpecs) {
      delete [] this->m_pSpecs;
      this->m_pSpecs = NULL;
      Matcher::acTables--;
   }
   this->m_nSpecs = 0;
   this->m_pMeaningsFunc = NULL;
   this->m_bParity = bParity;
   this->m_nParityMismatches.store(0, std::memory_order_relaxed);
   memset(&this->m_masks, 0, sizeof(MatchMasks));
   this->m_prefillWord.clear();
   this->m_prefillNonword.clear();
   this->m_litStart.clear();
   this->m_litTerminals.clear();
   if (!pSpecs || !nSpecs || !fpMeanings || !pMasks)
      return;
   this->m_pSpecs = new TerminalSpec[nSpecs];
   Matcher::acTables++;
   memcpy(this->m_pSpecs, pSpecs, nSpecs * sizeof(TerminalSpec));
   this->m_nSpecs = nSpecs;
   memcpy(&this->m_masks, pMasks, sizeof(MatchMasks));
   this->m_pMeaningsFunc = fpMeanings;

   // Prepare for prefilling of matching caches (see prefill()).
   // In parity mode, every match is evaluated, so nothing is prefilled.
   if (bParity)
      return;
   UINT nTerminals = this->m_nTerminals;
   UINT nLast = nSpecs - 1 < nTerminals ? nSpecs - 1 : nTerminals;
   UINT nBytes = Matcher::cacheSize(nTerminals);
   std::vector<BYTE> word(nBytes, 0);
   std::vector<BYTE> nonword(nBytes, 0);
   UINT nMaxLit = 0;
   for (UINT t = 1; t <= nLast; t++) {
      const TerminalSpec& spec = this->m_pSpecs[t];
      UINT nKind = spec.nKindFlags & 0xFFu;
      BOOL bLiteral = nKind == T_TEXT || nKind == T_TEXT_CAT || nKind == T_LEMMA;
      // The value 2 in the matching cache means 'known not to match'
      BYTE bNo = (BYTE)(2u << ((t & 3) << 1));
      if (bLiteral) {
         // A literal terminal can't match a word unless the text of
         // the word, or one of its lemmas, is the literal (cf. evalMatch())
         word[t >> 2] |= bNo;
         if (spec.nLitId > nMaxLit)
            nMaxLit = spec.nLitId;
      }
      if (nKind == T_TEXT || (spec.nKindFlags & TF_NO_NONWORD))
         // A strong literal without a category can't match a token that
         // is not a word unless its text is the literal; and some
         // terminals never match such tokens (cf. match())
         nonword[t >> 2] |= bNo;
   }
   // Index the literal terminals by the id of their literal
   std::vector<UINT> start(nMaxLit + 2, 0);
   for (UINT t = 1; t <= nLast; t++) {
      const TerminalSpec& spec = this->m_pSpecs[t];
      UINT nKind = spec.nKindFlags & 0xFFu;
      if (nKind == T_TEXT || nKind == T_TEXT_CAT || nKind == T_LEMMA)
         start[spec.nLitId + 1]++;
   }
   for (UINT i = 0; i <= nMaxLit; i++)
      start[i + 1] += start[i];
   std::vector<UINT> terminals(start[nMaxLit + 1], 0);
   std::vector<UINT> fill(start.begin(), start.end() - 1);
   for (UINT t = 1; t <= nLast; t++) {
      const TerminalSpec& spec = this->m_pSpecs[t];
      UINT nKind = spec.nKindFlags & 0xFFu;
      if (nKind == T_TEXT || nKind == T_TEXT_CAT || nKind == T_LEMMA)
         terminals[fill[spec.nLitId]++] = t;
   }
   this->m_prefillWord.swap(word);
   this->m_prefillNonword.swap(nonword);
   this->m_litStart.swap(start);
   this->m_litTerminals.swap(terminals);
}

void Matcher::prefill(BYTE* abCache, const BYTE* pTokenRec) const
{
   // Called when a token is seen for the first time, i.e. when its
   // matching cache is empty. Most of the terminals of the grammar are
   // literals, which can only match a token if its text or one of its
   // lemmas is that very literal. Rather than finding that out for one
   // terminal at a time, as the parser happens to ask about them (it
   // asks about half of all terminals for every new token), we mark all
   // literal terminals as not matching in one go - except the few whose
   // literal does occur in the token, which are left to be evaluated
   // in the normal way. For a token that is not a word, the same goes
   // for the terminals that never match such tokens.
   const TokenRec* pHdr = (const TokenRec*)pTokenRec;
   const UINT nTokenFlags = pHdr->nCountFlags;
   const std::vector<BYTE>& pattern =
      (nTokenFlags & (TKF_FAST | TKF_EMPTY_WORD)) ? this->m_prefillWord : this->m_prefillNonword;
   if (pattern.empty() || !(nTokenFlags & (TKF_FAST | TKF_EMPTY_WORD | TKF_NONWORD)))
      return;
   std::vector<BYTE> fill(pattern);
   const UINT nLits = (UINT)this->m_litStart.size();
   // Leave the terminals of a literal that occurs in the token alone
   UINT nCount = (nTokenFlags & TKF_FAST) ? (nTokenFlags & 0xFFFFu) : 0;
   const MeaningRec* pm = (const MeaningRec*)(pTokenRec + sizeof(TokenRec));
   for (UINT i = 0; i <= nCount; i++) {
      UINT nLit = i == 0 ? pHdr->nFormId : pm[i - 1].nLemmaId;
      if (!nLit || nLit + 1 >= nLits)
         continue;
      for (UINT k = this->m_litStart[nLit]; k < this->m_litStart[nLit + 1]; k++) {
         UINT t = this->m_litTerminals[k];
         fill[t >> 2] &= (BYTE)~(3u << ((t & 3) << 1));
      }
   }
   // As elsewhere, bits are only ever set in a matching cache, and to
   // the same values by all threads that may be working on the same token
   for (size_t i = 0; i < fill.size(); i++)
      abCache[i] |= fill[i];
   // The entry of terminal 0, which does not exist,
   // tells that the cache has been prefilled
   abCache[0] |= 3;
}

void Matcher::reportAllocs(void)
{
   printf("MatchingTables  : %6d %8d\n", Matcher::acTables.getBalance(), Matcher::acTables.numAllocs());
}
