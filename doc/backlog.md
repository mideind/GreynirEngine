# Backlog and work notes

What has been done to the grammar and the parser since the coverage study
of 2026, what each piece of work taught, and what is left. `CLAUDE.md`
has the rules that apply to all work in the repository and an index of
this file: read the section for an area before working in it, and record
new work here (what was done, the figures before and after, what was
tried and dropped, what is left), not in `CLAUDE.md`.

The items come from the grammar-coverage study (see the release notes
for 3.9.0), from the 3.10.0 work, from the performance work of 4.0.0,
from the free-threading work of 4.1.0 and from the work on parse quality
of 4.2.0, 4.3.0 and 4.4.0. Under each heading, "Left" is what has not
been done.

There are two measurements, both to be repeated before and after a
change to the grammar, the reducer or the configuration: the number of
sentences that do not parse in a fixed sample of 5,000 news sentences,
and the distance of the trees from a hand-corrected gold standard. The
data and the scripts are outside the repository; ask for the coverage
study.

## Measurements

### Sentences that do not parse

404 of a fixed sample of 5,000 news
sentences of 2026 (8.1%) with 4.1.0, 346 (6.9%) with 4.2.0, 326
(6.5%) since the work on dates, numbers and measures and 303 (6.1%)
since that on fixed phrases and verb frames (both December 2026;
4.3.0). These figures are with BinPackage 2.1.0 (islenska-data
5.0.0), which `uv.lock` had until 4.3.0. With BinPackage 2.2.0
(islenska-data 5.0.1) they are 348 for 4.2.0 and 303 for 4.3.0: 32
trees of the sample change, nearly all for names that BÍN has gained,
and two sentences stopped parsing, which both parse again (see
*Names*). BinPackage 2.3.0 (4.4.0) changes no tree of the sample; with
it, 4.4.0 has 298 unparsed (6.0%).
Of the 404, 232 are gaps in the grammar or the
vocabulary, each diagnosed with a minimal failing sentence and a
minimal parsing one. By size: names (43, of which 26 parse since the
work on names described below), dates, numbers and measures (23, of
which 20 parse since the work described below), fixed phrases (20,
of which 15 parse now: "af hálfu", "eitthvað slíkt"),
punctuation (19: a clause in parentheses), verb frames (13, of which
10 parse now), word
order after a fronted element (13: "Þá kasta læknarnir fram tölum",
"Í dag er spáð rigningu"), gapping (12), agreement stricter than usage
(12: "Henni fylgir rigning og snjókoma"), "sem" phrases (11: "Þá
starfaði hann sem kennari").

### Sentences that parse wrongly

Against the hand-corrected gold
standard of GreynirCorpus (4,500 development trees; keep the 500 test
trees for final figures), labelled bracket F1 is 0.75 and 73% of the
prepositional phrases with the same span hang where the gold standard
has them. Largest kinds of difference after PP attachment: an adverb
of the clause read as a modifier of the next phrase ("Þetta er ekki
ljóst", 525), a passive participle read as an adjective (354),
accusative/dative confusion after "í"/"á"/"með" (about 300). The
preposition "á" was read as the verb "eiga" in 136 places and is in 73
(`Reducer._a_verb_adjustment()` lowers the verb where a noun phrase
follows, the word before is not a likely subject and a finite verb
stands earlier in the sentence): what is left has a name or a pronoun
before "á", or no reading with the preposition at all, often because
a subordinate clause may lack its subject ("bundu loksins enda á
taphrinuna" reads "enda" as a conjunction). Part of the difference is
convention, not error (the scorer's `normalise()` lists what it
removes). The subject of a subordinate clause read as a predicate or
an object in front of the verb ("að málið sé í skoðun") is penalised
(SagnfyllingFremst, AndlagFremst); what the scorer still counts there
is mostly convention ("hægt" in "er hægt að" is a subject in the gold
standard), plus "sú sem hún er", where "hún" is the subject of a
relative clause that lacks its predicate.

## Grammar and parse quality, by area

### Names

A capitalized word in the middle of a sentence that BÍN only
knows in lower case ("El Mencho", "Meta", "Pars"; in all capitals also
at the start, "EFLA") can match the bare `sérnafn` terminal
(`matcher_sérnafn()`, `BIN_Token.is_capitalized_common_word`; the
position is set in `BIN_Parser._wrap()` and is part of the token's
key). An
unknown name can have qualifiers in front (EinkunnOgSérnafn: "hinn 29
ára gamli Sanches"), and names outside BÍN no longer count towards a
sentence being foreign (`tokens_are_foreign()`). The sample of 5,000
went from 404 to 351 unparsed. A name that these rules do not reach
goes in the `[static_phrases]` section of `config/Phrases.conf`,
which has lists of people, companies and places: there it is a name
in all cases and at the start of a sentence too ("Adams", otherwise
only the genitive of Adam; "Bondi", a form of a verb; "von der
Leyen" without a first name; "Rolling Stones"). Where one phrase is
the start of another, the longest that matches is taken, and the
shorter one if the rest does not follow ("San Antonio Spurs" and "San
Antonio"; `MatchingStream.process()`). Left: a first name in
a case that BÍN has it in, with an unknown surname ("Carli Kierny
sendi": the dative of Carl), where letting any person name match a
caseless `sérnafn` is known to bring wrong parses (see
`matches_PERSON()`); a single word in the static phrases that BÍN has
as a person name ("í Indíana" stays the woman's name); a word that
BÍN has gained as a gender-neutral first name (islenska-data 5.0.1:
"Vestur", "Lauf", "Regn"), which the tokenizer makes a person token
of in the middle of a sentence, so that its other readings are lost.
A word form in the `[ambiguous_names]` section of `config/Names.conf`
keeps all its meanings there, as any ambiguous word does at the start
of a sentence, and is not a person when it stands alone ("og Vestri
spilar í Lengjudeildinni": the football club, where the dative of
"Vestur" was the only reading; "Ég gaf Vestri bókina" still has the
name, as a neuter noun). Only "Vestri" is there. Person names have
all three genders in the grammar (`Mannsnafn/fall/kyn`): BÍN has 14
first names in the neuter, all but "Regn" since islenska-data 5.0.1,
and "Hún talaði við Regn" did not parse. A neuter first name joins
with a patronym of either gender, which gives the full name its
gender ("Regn Jónsdóttir" is feminine; `_compatible()` in
`bintokenizer.py`). A family name on its own, which BÍN has in the
neuter, matches the masculine and feminine terminals only, as before
(`matcher_person()`). A sample of 203 news sentences with such a name
in the middle went from 119 unparsed to 32. Left: in news text these
names are mostly companies and the like, which are then persons
("Lauf Cycles", "fataappið Regn") and stand uninflected where the
name has an ending ("hjá Lauf", "sögu Lauf Cycles": BÍN has "Laufi",
"Laufs");
a name that is also a word at the very start of a sentence and not in
the list ("El Azizi lék"); a name
directly before a noun, which is read as its prefix also where it is
the subject ("Í júní birti SKE umræðuskjal": SKE umræðuskjal, as with
KSÍ); photo credits ("EPA / Nafn Nafnsson") now parse, as a noun with
a possessor.

### Dates, numbers and measures

A weekday in apposition to "í gær",
"á morgun", "í gærkvöldi" (VikudagurViðurlag); "tímabil" and "leiktíð"
as time nouns, also with a year or two ("tímabilið 2015/16": the
parser never sees a slash, see `BIN_Token._UNDERSTOOD_PUNCTUATION`, so
the rule is a year followed by a number); "allan seinni hálfleikinn";
"lengur en þrjá mánuði", "í meira en 500 daga"; "um það bil" as a
static phrase (with "sem" it is a conjunction, "um það bil sem vélin
lenti": Tíðartenging); "hundrað" where plural number words stand (BÍN has it
in the singular only), "á annað hundrað"; ranges of number words
("þrjár til fjórar bækur", TöluorðBil); fractions ("tveir þriðju
þeirra", NlBrot); "einn og hálfan dag"; a measure in the genitive or a
percentage between a determiner and its noun ("fyrsta tveggja mínútna
brottvísunin", "allan 12% hlut sinn": EfLiðurMagn); an ordinal number
after a determiner ("sitt 24. tímabil"); "á eftir"/"á undan" as one
preposition with the difference in front ("tveimur stigum á eftir
Val", FsÁEftirUndan: only what a difference is measured in may stand
there, MunurNafnorð, or the objects of verbs are taken: "fylgdi
tveimur mönnum á eftir bílnum"); the same difference before a
comparative ("tveimur árum eldri en hann", "sæti ofar", "15 krónum
dýrari": MiðstigMunur, with the same list of units, and any noun
before "fleiri"/"færri": "manni færri"), which was read as a dative
object of the verb. A difference does not have the definite article
(`_ángr` on the units): "lauk leiknum fyrr" and "fagnaði markinu á
undan félögum sínum" have objects, and "frá árinu á undan" is the year
before. The exceptions are "skrefinu" ("skrefinu á undan", "skrefinu
lengra": MunurMeðGreini) and the fixed phrases "árinu eldri",
"deginum eldri", "höfðinu hærri" (MiðstigMeðGreini); a sample of 161
sentences with such a noun has 40 of the former kind and 25 of the
latter. Two number words in a row are no
longer multiplied into one number ("einn þriggja sakborninga" was 3;
`parse_phrases_1()` in `bintokenizer.py`), except after a product,
where the old behaviour remains and the value is wrong ("þrjú hundruð
fjörutíu" is 12,000: numbers written out in full should be added up,
with their "og"). A duration in the bare accusative is a time phrase
only as a last resort (TímabilÍÞolfalli, -36: "var frá þrjá mánuði"),
as it otherwise takes the objects of "taka", "fá" and others. A
range with "til" whose upper bound the tokenizer has joined with its
unit: amounts ("200 til 460 milljónir króna", FjárhæðarBil, also in
the genitive before a noun: "200 til 300 milljóna króna kostnaður"),
percentages ("20 til 30 prósent atkvæða", "5,1 til 5,4 prósenta
verðbólgu": PrósentubilTil, which has the case of the percentage, as a
caseless range becomes a possessor of the noun before it), measures
("40 til 70 km/klst") and "200 til 300 manns"; "á bilinu" is a prefix
of a number. The `amount` and `prósenta` terminals take a case
(`amount_þf_kvk`, `prósenta_ef`). The
targeted samples (17 constructions, 2,016 sentences) went from 398
unparsed to 160, and a sample of 450 ranges with "til" from 80 to 37.
Left: "11 til 13 milljónir rúmmetra", where "til" stays a preposition
(a number token matches a `tala` terminal in any case, whatever case
its number word has, so "13 milljónir" passes for a genitive; a
percentage does the same as `töl`); a number and a unit before a comparative
adverb, after a verb with a dative object, which is read as a
difference ("treysta tveimur flokkum betur en áður"; the object is
right there, but in "kom tveimur dögum fyrr" the difference is);
"F-35 og F-16 orrustuþotur"; a noun phrase
joined with a measure before "síðar" ("tuttugu árum og fjölda
umfjallana síðar"); "milli tveir og þrír að stærð"; a difference
before a comparative that stands alone as a noun phrase ("Valur er
með stigi minna") or after a verb with a dative object ("lék tveimur
mönnum færri"); "Liðið er tveimur leikjum á eftir", where "liðið" is still
the supine of "líða" (Prefs.conf has it as a noun first, which is
enough for "Liðið er í öðru sæti"; the stronger preference loses "Það
hefur liðið langur tími").

### Fixed phrases and verb frames

December 2026; 4.3.0. A genitive phrase
that stands uninflected as a modifier ("ýmiss konar vörur", "alls kyns
fólk", "minni háttar bál": EinkunnKonar, a closed list of words, so
"lítils bónda sonur" stays a possessor) and at the end of a list
("sjampó og þess háttar": OgÞessHáttar, which loses to the modifier
when a noun follows); "af hálfu", "hinum megin" and the like, and
"það sem eftir var" as prepositions with the genitive
(Prepositions.conf; "hinu megin" alone is a static adverb, "hvoru
megin" a question word); "það sem eftir lifði leiks" as an adverbial
of time with any noun phrase, not time nouns only (ÞaðSemEftirLifir,
+48 against the relative clause that "lifa" with a genitive makes of
it; "hélt út það sem eftir lifði leiks" still has it as the object);
"sem fyrr", "sem áður" (SemFyrr, -16, as
"sem" is a conjunction when a clause follows: "þar sem áður var
þyrlupallur"); "nú þegar" as a conjunction, but only before a clause
that has its subject first (TíðartengingNúÞegar: in "Nú þegar hefur
hann heimsótt 25 skóla" the two are adverbs; of 60 sentences that
begin with them, 51 are read right, 23 before); "að meginstefnu
til", "að mestu leyti" as static adverbs (not "að stórum hluta",
which took "að stórum hluta verksins" apart); "eitthvað slíkt",
"öðru slíku" (SlíkurForskeyti); "flestir hverjir", "flestir
litblindir" (MargirLo), "hver og einn hópur", "flestöll þeirra";
"alls óvíst"; "fólk víðs vegar um landið" (VíðsVegar, -8, as the
adverb mostly belongs to the clause: "eiga sér stað víðs vegar um
heiminn"); a difference before
"yfir"/"undir" ("tveimur mörkum yfir", "þremur höggum undir pari":
in FsÁEftirUndan). Verbs: "heyra" with an accusative and an
infinitive (those verbs are a closed list of lemma literals, in three
places: So_1_þf_nh); "meta" with an object and its predicate ("mat
svörin ótrúverðug"); "lifa" with a genitive ("þegar mínúta lifði
leiks"); "rústa" with a dative is no longer an `$error` (about 50 of
60 examples in news text have the dative, one the accusative), so
GreynirCorrect no longer suggests the accusative; a dative experiencer
with one of 17 adjectives ("Honum er ómögulegt að ...":
LoÞgfNhAlgeng); verbs that BÍN has and Verbs.conf did not (dekka,
einkavæða, kortleggja, útvista, stórfjölga and others). The
targeted samples (23 constructions, 1,355 sentences) went from 213
unparsed to 107. What this taught about the configuration:
- A verb that is not in Verbs.conf only matches terminals without
  arguments. There are 13 such tokens in the 5,000 sentences, so the
  verbs were added one by one and no fallback was made.
- A frame without arguments lets the `-andi` form of the verb be read
  as a present participle (the reducer's +12): with a bare "leigja",
  "Leigjandi greiðir" needed `leigjandi so <<< no` in Prefs.conf.
  Such a frame also competes with the transitive one where the object
  is elsewhere ("sem auðvelt er að leiðrétta"): a bare "leiðrétta" was
  tried and dropped, a bare "leigja" has -4.
- A frame with a fixed noun ("lifa |líf_hk_et_þgf") or a clause
  (`nh`, `nhx`) is not used by the parser
  (`VerbFrame.create_from_config()` skips it): "lifa góðu lífi" did
  not parse until "lifa" got a plain dative frame.
- A static phrase is taken before the grammar sees the words, so it
  must be right wherever it occurs: "hinu megin" as an adverb cost
  "refsaði hinu megin" its reading until "refsa" got a frame without
  an object, and "það sem eftir lifir" as a static preposition took
  the words from the rule that the grammar has for them.
- Giving an adjective the dative in AdjectivePredicates.conf opens
  `lo_..._sþgf` terminals for it everywhere ("um mögulega uppbyggingu"
  became an adjective with a dative argument): tried for the
  experiencer adjectives and reverted, hence the closed list in the
  grammar. Its subject may not be neuter singular, as "Því er
  nauðsynlegt að ..." is "þess vegna"; "Fólki er ómögulegt að ..." is
  thereby not covered.
Left: "upplifa sig öruggan" (the frame `upplifa þf |þf` took
the adverbs and nouns after other objects of "upplifa" as predicates;
"telja" has the same weakness: "telja sig öruggt heima"); "margar
hverjar" between an object and its predicate ("segir afurðirnar
margar hverjar góðar"); "eitthvað" as an adverb of degree ("eitthvað
slasaður": as a modifier it made predicates of subjects like
"eitthvað gruggugt"); "norðan hvassviðri"; "eiga ekki annars kost";
"sem minnst um" with a stranded preposition; "sögðu óþarfi að fara";
"ýmislegt þess háttar" after its noun.

### Misread phrases, the adverb "þá" and missing patterns

December 2026; 4.4.0, from GreynirCorrect's issues #77 and #78. The
sentences parsed, but wrongly, and a correct sentence then got a warning or a
wrong one got none.
- An adjective with a dative argument in AdjectivePredicates.conf
  took the noun after it as the argument where the noun has the same
  form in the dative ("þetta er gott lið"), and "því" before it ("það
  er því ljóst að ..."). `$score(n)` on a line there is a score for
  the reading with an argument (eight adjectives have -75). It
  applies in full when nothing that can be the argument stands before
  the adjective, and is capped at -20 when something does ("er öllum
  ljóst"), unless the word after the adjective can be the argument
  too ("Hún er því góð fyrirmynd annarra": `Reducer._argument_before()`,
  `_argument_after()`).
- `<<<<` in Prefs.conf is `<<<` with a penalty of 250 on the worse
  reading, for the noun "þá", which was the reading in 336 of 12,000
  news sentences with the word (119 now), mostly because the sentence
  had no parse with the adverb.
- "þá" is an adverb in named positions (`ÞáAtv`, -24, in some 45
  productions): between a finite verb and its subject, between the
  subject and a predicate or an object when the verb is first, and
  between "vera" and a predicate. Other adverbs are `eo` in the next
  phrase there; "þá" as `eo` was tried and became part of the phrase
  after it everywhere ("Er þá kostnaður við þetta innifalinn"). A
  sentence with "þá" there now parses as it does without "þá".
- Ambiguous phrases in Phrases.conf for "þess vegna", "enn þá" (two
  adverbs, as "ennþá", except before "sem" and "tíð"), "á leið",
  "eins gott", "voða góður", "því búinn að" (the adverb) and "við því
  búinn að" (the preposition, the pronoun and the adjective; after a
  verb in the first person plural "við" is the subject, unless "við"
  or "sem" stands before the verb). The matcher takes the leftmost
  match and then the longest, so an entry that starts a word earlier
  wins over a shorter one, and a phrase that starts inside a failed
  partial match is found (`MatchingStream.process()`).
- New patterns: the reciprocal "hvor/hver ... annar" (NlGagnkvæmt,
  FsGagnkvæmt, also as the argument of an adjective, "hvor öðrum
  líkir"; "hjálpuðu hvorum öðrum" and "töluðu við hvorn annan" are
  tagged as errors for GreynirCorrect, AðvörunGagnkvæmt), "hver
  annar" in questions (SpurnHverAnnar), clefts with an adverb or a
  prepositional phrase ("Það var þá sem ...", KlofinSetning), the
  impersonal passive with an object after the verb ("Á morgun er
  spáð rigningu", ÞolmyndMeðAndlagi, with a wind direction before the
  object: Vindátt), an adverb before prepositional phrases after the
  verb, "hvað þá" (HvaðÞá), "vegna" as the adjective "veginn" only as
  a last resort.
- `Grammar._binary_is_current()` (see `internals.md`) came from this
  work too: an upgrade with uv left the binary grammar of the old
  version in use.
The news sample went from 303 unparsed to 298, the development set
from 235 to 230 (46 trees closer to the gold standard, 13 further),
and a sample of 2,627 sentences with these constructions from 215 to
205. Left:
- "Þess vegna" (or any fronted adverbial) before a clause without a
  nominative subject first: "Þess vegna skiptir jafnmiklu máli að
  ...", "Af þeim sökum gleður mig að sjá þetta" have no parse, and
  "Nú skiptir miklu máli að ..." has "miklu máli" as the subject.
  4.3.0 parsed the first kind with "þess vegna" as the subject; one
  sentence of the news sample lost that parse. The pattern (fronted
  phrase, verb, oblique object, then the subject or a clause) is
  worth doing first.
- "þá" where only `eo` reached: appositions (", þá 25 ára gömul"),
  ", þá sérstaklega X" without "og", after a fronted element that is
  not a clause ("Samandregið þá er ..."), after the verb in a clause
  without a nominative subject ("Skiptir þá engu máli hvort ..."),
  "spurði hann þá hvort ...", "staðan þá var ...".
- Misreadings that "þá" used to block, each the reading of the
  sentence without it: "Er (þá) átt við úrslit forsetakjörs" ("við
  úrslit" as a pronoun and a noun); "Þá/Einnig var tilkynnt um
  innbrot" ("tilkynnt um innbrot" as one noun phrase; right with "um
  þjófnað", which cannot be a nominative); "Hófst (þá) eftirför
  lögreglu" (a dative subject of the middle voice); "Þeir leggja
  (enn þá) meiri áherslu á þetta" (a dative object, and "á þetta" as
  a noun and a pronoun).
- "við því búinn að" inside an infinitive clause ("Við þurfum að
  vera við því búin að þetta geti gerst", half of 33 news sentences
  with the phrase): the adjective hangs outside the clause and the
  "að" clause is a main clause of its own; "Ég og þú erum við því
  búin að ..." has "við" as the subject.
- "Það er (því) gott lið sem mætir til leiks" has "lið sem mætir" and
  "til leiks" as one prepositional phrase (the rule for "máli sínu
  til stuðnings"); "á leið" leaves out the noun "á" ("Þessi á leið
  hægt til sjávar"); "hvað þá" before an infinitive ("hvað þá að
  kaupa sér íbúð"); a wind direction before a noun outside the
  impersonal passive ("Hún veldur norðan hvassviðri"); an apposition
  to the fronted adverbial ("Á morgun, frídag verslunarmanna, er
  spáð ..."); "Hún tók þá ákvörðun að hætta" has "þá" as the adverb;
  "Hún taldi mig hlynntan Framsóknarflokknum" has no parse.

### "til stuðnings sjúklingum" and the prepositions of passive participles

December 2026, after 4.4.0. A noun in the genitive
after "til" that takes the one who benefits in the dative
(FsTilÞgf, which had three nouns and no score, so that the dative
became an object of a verb earlier in the sentence, or the sentence
did not parse). Two closed lists, from a census of 60,000 news
articles: FsTilÞgfOrð (+10: "til stuðnings", "til styrktar", "til
heiðurs", "til handa", "til höfuðs", "til varnar", "til verndar",
"til aðstoðar", "til grundvallar" and others), after which a form
that is both a dative and a genitive is a dative ("til stuðnings
Úkraínu"; the possessor reading ties with the rule at +8), and
FsTilÞgfEfOrð (+4: "til eflingar", "til tryggingar", "til
undirbúnings" ...), nouns that as often take the genitive of what
the action is directed at, after which such a form stays a genitive
("til eflingar lögreglu") and only a clear dative is taken ("til
eflingar atvinnulífi"). The tree has the noun and its dative as one
noun phrase, as the gold standard does. Not in the lists: "til
viðbótar" and "til hliðar", where the dative is mostly the object of
the verb ("beita þrjár til viðbótar ofbeldi"). In the reducer, a
past participle has the prepositions of the verb with an accusative
object (`verb_prep_bonus()`: "gefinn til sjóðsins" as "gefa |þf /til
ef"; its terminal has no arguments, so only frames without an object
matched, and the phrase got the penalty). A sample of 2,157 sentences
with "til" and one of 50 such nouns went from 172 unparsed to 136,
and of the 245 with a clear dative after the noun, 220 have it in the
phrase (36 before). The news sample has 298 unparsed as before (64
trees change), the development set 230 (35 trees closer to the gold
standard, 7 further; F1 0.7473 to 0.7481). Left:
- "hafði sér til fulltingis Daníellu Weiss": the phrase is "sér til
  fulltingis" and the name the object, but a name with the same form
  in the accusative and the dative is taken into the phrase. A rule
  for "sér til" + noun was tried: it fixed the plain cases, not those
  with a relative clause on the name, and changed the shape of 25
  trees that were right.
- "til heiðurs Jota á 20. mínútu" has "Jota á" as a name and the
  noun "á", as "með Jota á 20. mínútu" has: an unknown name before
  "á".
- A caseless name after "til" as the object of a verb, with "til"
  as an adverb or a particle ("færi til NHS Lothian Charity", "mun
  halda til Tórínó"; 3 of 5,000 news sentences). `til ao < fs` in
  Prefs.conf was tried: it makes "til að" + infinitive a
  prepositional phrase, which the gold standard has (7 trees closer,
  3 further), but 11 of 66 sentences with "leggur til að ..." lost
  the particle and the clause as the object. Not done.
- The verb's bonus still goes to every phrase with the preposition:
  with the participles, "lögð fram tillaga ..., sem miðaði að því
  að ná fram lausn fyrir félagið" hangs "fyrir félagið" on "lögð"
  ("leggja e-ð fyrir e-n"). See *PP attachment, what is left*.

### Imperatives: "vinsamlegast", a clause in front, and "endurræsa"

December 2026, after 4.4.0; from GreynirCorrect, where "Vinsamlegast
lokaðu dyrunum" got E001 and "Endurræstu tölvuna" the suggestion
"Endurreistu". The adverb before an imperative was "endilega" only
(BhAtviksliður): "vinsamlegast" and "vinsamlega" are there now, with
+8, so that the adverb is not the end of a clause before it. An
imperative can follow an adverbial clause ("Ef þú ert í vafa, [þá]
hafðu samband", "Þegar klukkan hringir, opnaðu augun": AtvSetning),
but only after a comma or with the adverb ("Ef þið komið endilega
látið okkur vita"). Without either, a form that can be an imperative
in the plural or the first person plural was read as one in three of
5,000 news sentences and two of the development set ("þar sem
forsetanum er haldið föngnum", "því hvílir mikið á herðum
veðurfræðinga", "þótt þeir hafi verið leiðinlegir"); a penalty of 20
on that reading was not enough. "endurræsa" was not in Verbs.conf: it
has an accusative frame, and a bare one with -8 ("þá þarf að
endurræsa"; at -4 the bare frame took the infinitive from its object
in "ástæða til að endurræsa þetta samband"). A sample of 606 news
sentences with these words went from 100 unparsed to 56
("vinsamlegast" 43 of 145 to 14, "endurræsa" 11 of 33 to 2), and one
of 1,170 sentences with a singular imperative from 284 to 261; the
news sample and the development set have no tree changed. Left, by
what the 261 show (imperatives fail four times as often as news
sentences in general: the rules for them, Sögn_bh and BhBotn, are a
small grammar of their own beside that of other verb phrases):
- No comma after the clause ("Ef þú ert ekki viss skoðaðu salernið",
  seven of the sample). The singular forms with "-ðu" are not
  ambiguous, but the terminals of imperatives with an object have no
  number (`so_1_þf_bh`, where those without have: `so_0_bh_et`), so a
  rule cannot ask for the singular. Giving Sögn_1_bh and Sögn_2_bh
  the variant /tala would allow it, and changes the names of those
  terminals in the trees.
- A word before the imperative that is not one of the three adverbs:
  "svo" and "þannig" after a statement ("..., svo taktu stökkið"),
  "bara" ("Bara haltu áfram"), a prepositional phrase ("Í hlaupinu
  sjálfu notaðu orkugel"), "Vinsamlegast," with a comma.
- "Láttu þér líða vel", "Láttu í þér heyra", "láttu mýkjast": "láta"
  with a dative, a phrase or nothing before the infinitive.
- The one addressed, after the imperative ("Komdu hingað, Jón" has no
  parse) or before it ("Jón, komdu hingað" is a heading with a
  sentence inside).
- A phrase of the verb after its object where the phrase cannot
  belong to the object ("Sendið póst á okkur til að bóka" has no
  parse; with "Sendu" it has the noun "senda").
- "Vinsamlegast ekki reykja hér" (an infinitive) is a heading;
  "Reyndu aftur seinna" has "aftur seinna" as a predicate.
- "Svo er þetta alltaf presenterað, fyrirgefðu íslenskuna, ..." now
  has "svo" as the conjunction of a clause before the imperative.

### PP attachment, what is left

"til", "með", "eftir" and
"vegna" phrases on a noun are right about one time in three; where
a possessor stands between a noun and a phrase and both nouns take
the preposition equally strongly, the nearer one gets it ("skýrsla
nefndarinnar um málið" hangs the phrase on "nefnd"); a name that
BÍN has as one word gets no bonus through its last part
("Ingunnarskóli í Grafarholti"); a personal pronoun with a phrase
is penalised twice (`FsEftirPfn` and the reducer's penalty for a
phrase without a head noun), which could be one; a verb
gives its preposition bonus to every phrase with that preposition,
not to one; a phrase at the end of a subordinate clause goes to the
verb of the main clause if only that verb lists its preposition in
that case ("kom í ljós að leikarinn væri á bak við aðganginn").

### The noun/preposition table

NounPrepositions.conf was audited in
November 2026 and 374 of its 6,992 entries were removed (see the head
of the file): those on words that are seldom nouns ("ekki /í",
"sig /á"), which came from misparses and rewarded them; those of
nouns whose forms are mostly verb forms ("vera /í", "koma /á",
"taka /á"), which costs the noun its phrase where it is one ("við
komu skipsins í Hvalfjörð"); those of time nouns with "í"/"á"; those
of nouns in fixed phrases ("ljós /í"); and 202 that could never match
(8 names got their capital letter instead, "Íslandsmót /í"; people
and parties with a phrase of place did not). Tried and not done, as
the figures got worse: weakening the strong entries where the
preposition is no more common after the noun than after nouns in
general, and dropping the weak ones where it is rarer. The generator
is not in the repository (`harvest.py`, `mktable.py` and
`np_prune.py`, with the coverage study): a regenerated file has to
be pruned again.

### Coverage clusters

Auxiliary/copula gapping in a second conjunct
("höfðu dáið og 23 særst"); smaller items — "var lýst sem" passives,
"hann/hún" + name, repeated "sem", þykja-subject-first; the pronoun
"hinn" cluster ("allir hinir", "okkur hinum"); "Ætli …?" questions.

### Relative clauses

Left over from 3.10.0: stranded preposition
after "vera" ("húsið sem hann hefur verið í"); multi-word stranded
prepositions ("sem hún tók á móti"); "fundurinn sem halda á í dag";
locative "þar sem" clauses ("Þar sem hann fór var mér kalt"); "kerfið
sem til stendur að hjálpa/breyta" (dative/genitive object: the
subject-gap reading still wins).

### Question clauses

Left over from the work on joined question
clauses, "hvar hann býr og hvenær hún fór", and on a noun phrase joined
with a question clause, "um líðan mannsins eða hvort einhver hefði
verið handtekinn": two verb-first questions that share a question
mark ("Fór hann í varðhald eða var hann settur í farbann?") are read
as one question, as SpurnarsetningSögnFremst has no score beyond that
of a single question (with one, the last verb of "Viljum við fara og
klára þetta?" becomes a question of its own); the score of
Spurnarsetning (+32) in turn splits a verb-first "question" off the
end of a few statements that end with a question mark ("Jón ... og
spurði hvaðan þetta hefði komið?"); a noun phrase followed by a list of
clauses ("deila um fundi, hverjir voru boðaðir og hvernig hlutirnir
voru": a rule for it, with the scores of FsNlOgSpurn/NlOgSpurn, took
the second and third clause of plain three-clause lists); "hvorki X né
hvernig ..."; clauses with a fronted object and a verb that requires
one ("hvaða kunnáttu störfin krefjast"), with an oblique subject
("hvernig ávinnslu réttinda er háttað") or with the verb second ("hvar
hefur barnið verið"); headings that are a bare question clause ("Hvar
áhrifin verða minnst"), which no longer parse as statements; "og hvað
þá X". Seen on the way, older than that work: "Ekki er ljóst hvort ..."
has "ljóst" as the subject and the clause as an object; "Ég veit að
hann kom og að hún fór" reads "að hún" as a prepositional phrase.
The scores of these rules were set against five samples of news
sentences (general, with "og/eða" + question word, with a question
word, direct questions) and some 90 sentences with a known structure:
when one of them is changed, check both the reading it competes with
(a second main clause with the question clause as its subject) and
the attachment of the clause (to the nearest noun phrase, or to the
clause before it).

### Reflexive agreement

Left over from the `_sjálfur` rules, which
make "sjálfa sig"/"sjálfum sér" agree with the subject where the verb
phrase nonterminals carry /tala/kyn: infinitive clauses with "að"
("hún er að skaða sjálfa sig", NhLiður has no variants); PPs attached
to a noun ("þeir birtu myndir af sjálfum sér") or to an adjective
inside such a clause ("að vera ósamkvæmir sjálfum sér"). Also seen:
"sjálft sig" with "sig" read as a noun, "sjálfu sér" as noun + verb.

### Ties left to the family order

When two derivations of one
production have the same score and spans but fill different optional
items, the reducer falls back on the family order, which shifts when
nonterminals are added. Fix in the grammar (as done for NlTöluorð,
"f. 1985"). Seen in news text: EfLiðurForskeyti ("eins árs"), NlKjarni
(NlViðbót?/Númer?), NlEind (relative clause/NlSkýring?),
BeygingarliðurMeðUmröðun (Upptalning?/KommaAtvikssetning?), SögnMeðF_0.

### Scoring

The reducer's flat +12 for present participles
(`reducer.py`) is why -andi nouns needed per-word Prefs.conf entries;
a generic fix would cover the rest of the class.

### Grammar hygiene, round 2

Inline ~60 thin single-production
wrappers; consider a /kyn variant diet like the /pers one; score or
drop sentence-initial SamkvæmtHeimild; run a second usage census over
headings/non-news text before touching rules that only win in other
text types.

### Method note

A "never wins in N sentences" census verdict is not
proof of dead grammar — always re-probe a rule with the construction
it actually targets before deleting (news-corpus frequency ≠ reachability).

## Other open items

### Performance

See "What remains" in sections 9 to 11 of
`earley-core-performance.md`, and sections 12 and 13. The core is the
largest part of a warm parse again (precomputed nullability; a memo of
the predictions per distinct token);
the scoring of terminals in Python; tokenization would need fewer
passes over the tokens; matching of tokens that are not words.
4.2.0 does 6% more work than 4.1.0 on a warm pass over 1,000 news
sentences (1.65 s against 1.56 s), with 14 more of them parsed; over
half of it came with the head noun of a noun phrase (the second
phase of the C++ reducer is 30% slower, and the bonus callbacks went
from 7,900 to 13,800), and next to none with the scoring of "á" or
the static phrases. Section 13 has the figures, what was tried (a
bonus cache that outlives the sentence gains 2% in the benchmark and
1% in new text: not done) and what is left in the reducer
(`contextSig()` and `addChild()` inline again, a memo without an
allocation per entry: about 1%). **When comparing the speed of two
versions**, use the same Python for both, run several processes of
each and pin them to a core: see the end of that section, and
`~/greynir-coverage/perf/` for the scripts.
GreynirServer's query module still calls
`go()` + `num_combinations()` + `Reducer.go()`, and could use
`Reducer.parse_and_reduce()` (which handles `no_reduce`).

### Threads

`Fast_Parser._load_binary_grammar()` (when the binary
grammar has a new timestamp) and `Greynir.cleanup()` free the shared C++
grammar while other threads may be parsing with it; the README tells
users to call `cleanup()` only when no other thread is parsing.

### Python 3.10

End of life since October 2026. filelock has no
release for it with the security fixes of 4.2.1, so `pyproject.toml`
has two filelock requirements and `uv.lock` two versions (4.1.0 for
3.10), and the Dependabot alerts for filelock stay open. Dropping 3.10
(`requires-python`, the `cp310` abi3 tag in `setup.py`,
`eparser_build.py` and `wheels.yml`, the CI matrix) removes both.
