/*

   Greynir: Natural language processing for Icelandic

   C++ Earley parser module: basic definitions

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

   The types, and the few macros, that all parts of the C++ module use.

*/

#ifndef EBASE_H
#define EBASE_H

#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <assert.h>
#include <new>


// Define DEBUG, here or with -DDEBUG, for a build that writes a trace of
// what it does to stdout: of each parse, and of the reading of a grammar.
// #define DEBUG

// Assert macro. The assertions are enabled in DEBUG builds, or - without
// the trace - by defining EPARSER_ASSERT. Note that NDEBUG must not be
// defined in either case; Python's default compiler flags do define it.
#if defined(DEBUG) || defined(EPARSER_ASSERT)
   #define ASSERT(x) assert(x)
#else
   #define ASSERT(x)
#endif


typedef unsigned int UINT;
typedef int INT;
typedef wchar_t WCHAR;
typedef char CHAR;
typedef unsigned char BYTE;
typedef bool BOOL;
typedef unsigned long long UINT64;


// For functions that are called from the hot path of the parser, but
// seldom: keeping them out of line keeps the hot path small
#if defined(_MSC_VER)
#define NOINLINE __declspec(noinline)
#else
#define NOINLINE __attribute__((noinline))
#endif


#endif // EBASE_H
