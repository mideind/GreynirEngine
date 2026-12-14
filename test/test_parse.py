# type: ignore
"""

    test_parse.py

    Tests for Greynir module

    Copyright © 2026 by Miðeind ehf.
    Original author: Vilhjálmur Þorsteinsson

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

"""

from typing import List, cast

from collections import defaultdict

import pytest

from tokenizer.definitions import AmountTuple, DateTimeTuple

from reynir import Greynir
from reynir.reynir import Terminal


@pytest.fixture(scope="module")
def r():
    """Provide a module-scoped Greynir instance as a test fixture"""
    r = Greynir()
    yield r
    # Do teardown here
    r.__class__.cleanup()


def test_parse(r: Greynir, verbose: bool = False) -> None:
    sentences = [
        # 0
        "Hér er verið að gera tilraunir með þáttun.",
        # 1
        "Margar málsgreinar koma hér fyrir.",
        # 2
        "Þetta takast ekki að þáttar.",  # Error sentence
        # 3
        "Fjórða málsgreinin er síðust.",
        # 4
        "Hitastig vatnsins var 30,5 gráður og ég var ánægð með það.",
        # 5
        "Hún skuldaði mér 1.000 dollara.",
        # 6
        "Ég hitti hana þann 17. júní árið 1944 á Þingvöllum.",
        # 7
        "Hann eignaðist hús við ströndina og henni tókst að mála það.",
        # 8
        "Barnið fór í augnrannsóknina eftir húsnæðiskaupin.",
        # 9
        "Barnið fór í loðfílarannsókn.",  # Test composite words
        # 10
        "Eðlisfræðingurinn Stephen Hawking lést í dag, á pí-deginum.",
        # 11
        "Löngu áður en Jón borðaði ísinn sem hafði bráðnað hratt "
        "í hádeginu fór ég á veitingastaðinn á horninu og keypti mér rauðvín "
        "með hamborgaranum sem ég borðaði í gær með mikilli ánægju.",
        # 12
        "Ég horfði á Pál borða kökuna.",
        # 13
        "Fyrir Pál eru þetta góð tíðindi.",
        # 14
        "Ég hef unnið og þrælað alla mína tíð.",
        # 15
        "Jón borðaði ísinn um svipað leyti og Gunna skrifaði bréfið.",
        # 16
        "Það að þau viðurkenna ekki að þjóðin er ósátt við gjörðir þeirra er alvarlegt.",
        # 17
        "Hann hefur nú viðurkennt að hafa ákveðið sjálfur að birta "
        "hvorki almenningi né Alþingi skýrsluna.",
        # 18
        "Ríkissjóður stendur í blóma ef 27 milljarða "
        "arðgreiðsla Íslandsbanka er talin með.",
        # 19
        "Auk alls þessa þá getum við líka einfaldlega vandað okkur meira.",
        # 20
        "Það er óskandi að gripið verði til margfalt öflugri aðgerða "
        "en verið hefur á liðnum árum og áratugum.",
        # 21
        "Eftir vanfjármögnun úrbóta sl. kjörtímabil, í margyfirlýstu góðæri "
        "þar sem fjárlagafrumvarp 2017 var samt undir núlli tekjumegin, "
        "er deginum ljósara að mikla viðbótarfjármögnun þarf svo koma megi "
        "mörgu í betra horf á næstu 1 - 2 árum.",
        # 22
        "Lögreglan fer ekki nánar ofan í það hvaða skemmdir það voru.",
        # 23
        "Ég leyfði þeim að taka allt sitt inn í veturinn.",
        # 24
        "Það sem þeir vilja berjast fyrir er ekki loforð, heldur áherslur.",
        # 25
        "Mér finnst í sjálfu sér slæmt að það skyldi hafa verið þannig.",
        # 26
        "Jón hefur aðgang að gögnum þeirra starfssviða sem eiga að vera aðskilin.",
        # 27
        "Fréttaveiturnar Reuters og Bloomberg fengu að vera viðstaddar fundinn.",
        # 28
        "Samtök ferðaþjónustunnar eru fylgjandi virðisaukandi þjónustu "
        "þar með talið bílastæðagjöldum.",
        # 29
        "Starfsmenn hans voru ekki á eitt sáttir.",
        # 30
        "Það var ekki bara á þann hátt að glútenið vantaði.",
        # 31
        "Slökkviliðið var á sama tíma í óðaönn við að slökkva eld "
        "sem kom upp í húsnæði við Bauganes í Skerjafirði.",
        # 32
        "Gömul mynd sem fannst nýlega í Þjóðskjalasafni Bandaríkjanna "
        "er sögð gefa í skyn að frægasti kvenkyns flugmaður sögunnar, "
        "Amelia Earhart, hafi ekki dáið í flugslysi í Kyrrahafinu.",
        # 33
        "Sams konar mál var svo höfðað í tvígang fyrir dómi, annars vegar "
        "með stefnu í apríl fyrir sex árum sem var felld niður og hins vegar "
        "í júlí ári seinna.",
        # 34
        "Lögreglan á Suðurlandi rannsakar nú hvort að maður um tvítugt "
        "hafi brotið kynferðislega gegn unglingsstúlku í liðinni viku.",
        # 35
        "Þetta hefur alltaf verið svona, að mér skilst.",
        # 36
        "Árásin átti sér stað um klukkan fimm aðfaranótt síðastliðins sunnudags "
        "þegar karlmaður var stunginn ítrekað í kviðinn með hnífi.",
    ]
    job = r.submit(" ".join(sentences))

    results = list(job.sentences())

    for i, sent in enumerate(results):
        if verbose:
            print("Sentence {0}: {1}".format(i, sent.tidy_text))
        assert sent.tidy_text == sentences[i], "'{0}' != '{1}'".format(
            sent.tidy_text, sentences[i]
        )
        assert not sent.is_foreign()
        if sent.parse():
            # Sentence parsed successfully
            assert i != 2
            if verbose:
                print("Successfully parsed")
        else:
            # An error occurred in the parse
            # The error token index is at sent.err_index
            assert i == 2
            assert sent.err_index == 5
            if verbose:
                print("Error in parse at token {0}".format(sent.err_index))

    assert job.num_sentences == len(sentences)
    assert job.num_parsed == len(sentences) - 1

    if verbose:
        print("Number of sentences : {0}".format(job.num_sentences))
        print("Thereof parsed      : {0}".format(job.num_parsed))
        print("Ambiguity           : {0:.2f}".format(job.ambiguity))
        print("Parsing time        : {0:.2f}".format(job.parse_time))
        print("Reduction time      : {0:.2f}".format(job.reduce_time))

    # Test that the parser finds the correct nouns
    assert results[0].tree.nouns == ["tilraun", "þáttun"]
    assert results[1].tree.nouns == ["málsgrein"]
    assert results[2].tree is None  # Error sentence
    assert results[3].tree.nouns == ["málsgrein"]
    assert results[4].tree.nouns == [
        "hitastig",
        "vatn",
        "gráða",
    ]
    assert results[5].tree.nouns == ["1.000 dollara"]
    # 'árið 1944' er tímaliður en ekki nafnliður
    assert results[6].tree.nouns == ["Þingvellir"]
    assert results[7].tree.nouns == ["hús", "strönd"]
    assert results[8].tree.nouns == ["barn", "augnrannsókn", "húsnæðiskaup"]
    assert results[9].tree.nouns == ["barn", "loðfíla-rannsókn"]
    assert results[10].tree.nouns == [
        "eðlisfræðingur",
        "Stephen Hawking",
        "dagur",
        "pí-dagur",
    ]
    assert results[11].tree.nouns == [
        "Jón",
        "ís",
        "hádegi",
        "veitingastaður",
        "horn",
        "rauðvín",
        "hamborgari",
        "ánægja",
    ]
    assert results[12].tree.nouns == ["Páll", "kaka"]

    assert results[22].tree.nouns == ["lögregla", "skemmd"]
    assert results[23].tree.nouns == ["vetur"]
    assert results[24].tree.nouns == ["loforð", "áhersla"]
    assert results[32].tree.nouns == [
        "mynd",
        "þjóðskjalasafn",
        "Bandaríki",
        "skyn",
        "flugmaður",
        "saga",
        "Amelia Earhart",
        "flugslys",
        "Kyrrahaf",
    ]

    # Test that the parser finds the correct verbs
    assert results[0].tree.verbs == ["vera", "vera", "gera"]
    assert results[1].tree.verbs == ["koma"]
    assert results[2].tree is None  # Error sentence
    assert results[3].tree.verbs == ["vera"]
    assert results[4].tree.verbs == ["vera", "vera"]
    assert results[5].tree.verbs == ["skulda"]
    assert results[6].tree.verbs == ["hitta"]
    assert results[7].tree.verbs == ["eigna", "taka", "mála"]
    assert results[8].tree.verbs == ["fara"]
    assert results[9].tree.verbs == ["fara"]
    assert results[10].tree.verbs == ["láta"]
    assert results[11].tree.verbs == [
        "borða",
        "hafa",
        "bráðna",
        "fara",
        "kaupa",
        "borða",
    ]
    assert results[12].tree.verbs == ["horfa", "borða"]
    # 'er sögð gefa í skyn' is a raising construction: vera + sögð + gefa
    assert results[32].tree.verbs == ["finna", "vera", "segja", "gefa", "hafa", "deyja"]
    # Test that the parser finds the correct word lemmas
    assert results[0].tree.lemmas == [
        "hér",
        "vera",
        "vera",
        "að",
        "gera",
        "tilraun",
        "með",
        "þáttun",
        ".",
    ]
    assert results[1].tree.lemmas == [
        "margur",
        "málsgrein",
        "koma",
        "hér",
        "fyrir",
        ".",
    ]
    assert results[2].tree is None  # Error sentence
    assert results[3].tree.lemmas == ["fjórði", "málsgrein", "vera", "síðari", "."]
    assert results[4].tree.lemmas == [
        "hitastig",
        "vatn",
        "vera",
        "30,5",
        "gráða",
        "og",
        "ég",
        "vera",
        "ánægður",
        "með",
        "það",
        ".",
    ]
    assert results[5].tree.lemmas == ["hún", "skulda", "ég", "1.000 dollara", "."]
    assert results[6].tree.lemmas == [
        "ég",
        "hitta",
        "hún",
        "sá",
        "17. júní árið 1944",
        "á",
        "Þingvellir",
        ".",
    ]
    assert results[7].tree.lemmas == [
        "hann",
        "eigna",
        "hús",
        "við",
        "strönd",
        "og",
        "hún",
        "taka",
        "að",
        "mála",
        "það",
        ".",
    ]
    assert results[8].tree.lemmas == [
        "barn",
        "fara",
        "í",
        "augnrannsókn",
        "eftir",
        "húsnæðiskaup",
        ".",
    ]
    assert results[9].tree.lemmas == ["barn", "fara", "í", "loðfíla-rannsókn", "."]
    assert results[10].tree.lemmas == [
        "eðlisfræðingur",
        "Stephen Hawking",
        "láta",
        "í",
        "dagur",
        ",",
        "á",
        "pí-dagur",
        ".",
    ]
    assert results[11].tree.lemmas == [
        "löngu",
        "áður",
        "en",
        "Jón",
        "borða",
        "ís",
        "sem",
        "hafa",
        "bráðna",
        "hratt",
        "í",
        "hádegi",
        "fara",
        "ég",
        "á",
        "veitingastaður",
        "á",
        "horn",
        "og",
        "kaupa",
        "ég",
        "rauðvín",
        "með",
        "hamborgari",
        "sem",
        "ég",
        "borða",
        "í gær",
        "með",
        "mikill",
        "ánægja",
        ".",
    ]
    assert results[12].tree.lemmas == ["ég", "horfa", "á", "Páll", "borða", "kaka", "."]
    assert results[36].tree.lemmas == [
        "árás",
        "eiga",
        "sig",
        "staður",
        "um",
        "klukkan fimm",
        "aðfaranótt",
        "síðastliðinn",
        "sunnudagur",
        "þegar",
        "karlmaður",
        "vera",
        "stinga",
        "ítrekað",
        "í",
        "kviður",
        "með",
        "hnífur",
        ".",
    ]

    def num_pp(s):
        """Count the prepositional phrases in the parse tree for sentence s"""
        return len([t for t in s.tree.descendants if t.match("PP")])

    # Test that the correct number of prepositional phrases (PPs) is generated
    assert num_pp(results[8]) == 2
    assert num_pp(results[9]) == 1
    assert num_pp(results[10]) == 1
    assert num_pp(results[11]) == 4
    assert num_pp(results[12]) == 0


def test_consistency(r, verbose=False):
    """Check that multiple parses of the same sentences yield exactly
    the same preposition counts, and also identical scores. This is
    inter alia to guard agains nondeterminism that may arise from
    Python's random hash seeds."""

    sent15 = [
        "Barnið fór í augnrannsóknina eftir húsnæðiskaupin.",
        "Ég sendi póstinn frá Ísafirði með kettinum",
    ]
    sent45 = [
        "Barnið fór í augnrannsóknina fyrir húsnæðiskaupin.",
        "Ég sendi póstinn með kettinum til Ísafjarðar",
    ]
    for tc15, tc45 in zip(sent15, sent45):
        cnt = defaultdict(int)
        scores = defaultdict(int)
        ptime = 0.0

        ITERATIONS = 60
        if verbose:
            print(
                "Consistency test, {0} iterations:\n   {1}\n   {2}".format(
                    ITERATIONS, tc15, tc45
                )
            )

        for i in range(ITERATIONS):
            # The following two sentences have different scores
            if i % 5 == 4:
                # One fifth of the test cases
                j = r.submit(tc15)
            else:
                # Four fifths of the test cases
                j = r.submit(tc45)
            s = next(iter(j))
            s.parse()
            ptime += j.parse_time
            pp = [t.text for t in s.tree.descendants if t.match("PP")]
            cnt[len(pp)] += 1
            scores[s.score] += 1

        if verbose:
            print(
                "Parse time for {0} iterations was {1:.2f} seconds".format(
                    ITERATIONS, ptime
                )
            )

        # There should be 2 prepositions in all parse trees
        assert len(cnt) == 1
        assert 2 in cnt
        assert cnt[2] == ITERATIONS

        # The sum of all counts should be the number of iterations
        assert sum(scores.values()) == ITERATIONS
        if verbose:
            print(
                "There are {0} different scores in consistency check".format(
                    len(scores)
                )
            )
        # There should only be two different scores
        assert len(scores) == 2
        sc_set = set(scores.values())
        # The count for the scores should be 1/5 and 4/5 of the total, respectively
        assert ITERATIONS * 1 // 5 in sc_set
        assert ITERATIONS * 4 // 5 in sc_set


def test_long_parse(r, verbose=False):
    if verbose:
        print("Long parse test")
    txt = """[[Reynt er að efla áhuga ungs fólks á borgarstjórnarmálum með
        framboðsfundum og skuggakosningum en þótt kjörstaðirnir í þeim séu færðir
        inn í framhaldsskólana er þátttakan lítil. Dagur B. Eggertsson nýtur mun
        meira fylgis í embætti borgarstjóra en fylgi Samfylkingarinnar gefur til
        kynna samkvæmt könnun Fréttablaðsins.]][[Eins og fram kom í fréttum okkar
        í gær stefnir í met í fjölda framboða fyrir komandi borgarstjórnarkosningar
        í vor og gætu þau orðið að minnsta kosti fjórtán. Þá þarf minna fylgi nú en áður
        til að ná inn borgarfulltrúa, því borgarfulltrúum verður fjölgað úr fimmtán
        í tuttugu og þrjá.]][[Kosningabaráttan fyrir borgarstjórnarkosningarnar
        í vor er hafin í framhaldsskólum borgarinnar. Samhliða framboðskynningum fara
        fram skuggakosningar til borgarstjórnar í skólunum.]][[„Þetta er eiginlega
        æfing í því að taka þátt í lýðræðislegum kosningum. Við reynum að herma eftir því
        hvernig raunverulegar kosningar fara fram,“ segir Róbert Ferdinandsson
        kennari á félagsfræðibraut Fjölbrautaskólans við Ármúla.]]"""
    job = r.submit(txt)
    pg_count = 0
    sent_count = 0
    persons = []
    for pg in job.paragraphs():
        pg_count += 1
        if verbose:
            print("Paragraph {0}".format(pg_count))
        for sent in pg:
            sent_count += 1
            assert not sent.is_foreign()
            assert sent.parse(), "Could not parse sentence {0}".format(sent_count)
            persons.extend(sent.tree.persons)
    assert pg_count == 4
    assert sent_count == 8
    assert persons == ["Dagur B. Eggertsson", "Róbert Ferdinandsson"]

    if verbose:
        print("Number of sentences : {0}".format(job.num_sentences))
        print("Thereof parsed      : {0}".format(job.num_parsed))
        print("Ambiguity           : {0:.2f}".format(job.ambiguity))
        print("Parsing time        : {0:.2f}".format(job.parse_time))
        print("Reduction time      : {0:.2f}".format(job.reduce_time))


def test_properties(r):
    s = r.parse("Þetta er prófun.")["sentences"][0]
    _ = s.score
    _ = s.tokens
    _ = s.tree.view  # Should not raise exception
    try:
        _ = s.tree.tree
        assert False, "Should have raised exception"
    except AttributeError:
        pass


def test_foreign(r):
    s = r.parse_single(
        "Linie lotnicze WOW Air ogłosiły wznowienie lotów, "
        "ale tym razem firma będzie zajmowała się przewozem towarowym "
        "w ramach usługi cargo."
    )
    assert s.is_foreign()
    s = r.parse_single("Linie lotnicze")
    assert not s.is_foreign()
    s = r.parse_single("Linie lotnicze WOW Air ogłosiły")
    assert s.is_foreign()


def test_edge_cases(r):
    # Test that the parser does not crash on these edge cases
    r.parse_single("(x)")


def check_terminal(t, text, lemma, category, variants):
    assert t.text == text
    assert t.lemma == lemma
    assert t.category == category
    assert set(t.variants) == set(variants)


def check_terminals(t):
    assert len(t) == 7
    check_terminal(
        t[0], text="Jón", lemma="Jón", category="person", variants=["nf", "kk"]
    )
    check_terminal(
        t[1],
        text="greiddi",
        lemma="greiða",
        category="so",
        variants=["2", "þgf", "þf", "et", "p3", "fh", "gm", "þt"],
    )
    check_terminal(
        t[2],
        text="bænum",
        lemma="bær",
        category="no",
        variants=["et", "þgf", "kk", "gr"],
    )
    check_terminal(
        t[3],
        text="10 milljónir króna",
        lemma="10 milljónir króna",
        category="no",
        variants=["ft", "þf", "kvk"],
    )
    check_terminal(t[4], text="í", lemma="í", category="fs", variants=["þf"])
    check_terminal(
        t[5],
        text="skaðabætur",
        lemma="skaðabót",
        category="no",
        variants=["ft", "þf", "kvk"],
    )
    check_terminal(t[6], text=".", lemma=".", category="", variants=[])


def test_terminals(r):
    s = r.parse("Jón greiddi bænum 10 milljónir króna í skaðabætur.")["sentences"][0]
    check_terminals(s.terminals)


def test_amounts(r: Greynir) -> None:
    s = r.parse_single("Tjónið nam 10 milljörðum króna.")
    assert s is not None
    t: List[Terminal] = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="10 milljörðum króna",
        lemma="10 milljörðum króna",
        category="no",
        variants=["ft", "þgf", "kk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 10e9
    assert iso == "ISK"

    s = r.parse_single("Tjónið þann 22. maí nam einum milljarði króna.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 6
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1], text="þann", lemma="sá", category="fn", variants=["et", "kk", "þf"]
    )
    check_terminal(
        t[2], text="22. maí", lemma="22. maí", category="dagsafs", variants=[]
    )
    check_terminal(
        t[3],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[4],
        text="einum milljarði króna",
        lemma="einum milljarði króna",
        category="no",
        variants=["ft", "þgf", "kk"],
    )
    check_terminal(t[5], text=".", lemma=".", category="", variants=[])
    dt = cast(DateTimeTuple, s.tokens[2].val)
    assert dt == (0, 5, 22)
    num, iso, _, _ = cast(AmountTuple, s.tokens[4].val)
    assert num == 1e9
    assert iso == "ISK"

    s = r.parse_single("Tjónið þann 19. október 1983 nam 4,8 milljörðum dala.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 6
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1], text="þann", lemma="sá", category="fn", variants=["et", "kk", "þf"]
    )
    check_terminal(
        t[2],
        text="19. október 1983",
        lemma="19. október 1983",
        category="dagsföst",
        variants=[],
    )
    check_terminal(
        t[3],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[4],
        text="4,8 milljörðum dala",
        lemma="4,8 milljörðum dala",
        category="no",
        variants=["ft", "þgf", "kk"],
    )
    check_terminal(t[5], text=".", lemma=".", category="", variants=[])
    dt = cast(DateTimeTuple, s.tokens[2].val)
    assert dt == (1983, 10, 19)
    num, iso, _, _ = cast(AmountTuple, s.tokens[4].val)
    assert num == 4.8e9
    assert iso == "USD"

    s = r.parse_single("Tjónið nam sautján milljörðum breskra punda.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="sautján milljörðum breskra punda",
        lemma="sautján milljörðum breskra punda",
        category="no",
        variants=["ft", "þgf", "kk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 17e9
    assert iso == "GBP"

    s = r.parse_single("Tjónið nam 17 breskum pundum.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="17 breskum pundum",
        lemma="17 breskum pundum",
        category="no",
        variants=["ft", "þgf", "hk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 17
    assert iso == "GBP"

    s = r.parse_single("Tjónið nam tólf hundruð pundum.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="tólf hundruð pundum",
        lemma="tólf hundruð pundum",
        category="no",
        variants=["ft", "þgf", "hk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 1200
    assert iso == "GBP"

    s = r.parse_single("Tjónið nam 17 pólskum zloty.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="17 pólskum zloty",
        lemma="17 pólskum zloty",
        category="no",
        variants=["ft", "þgf", "hk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 17
    assert iso == "PLN"

    s = r.parse_single("Tjónið nam 101 indverskri rúpíu.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="101 indverskri rúpíu",
        lemma="101 indverskri rúpíu",
        category="no",
        variants=["et", "þgf", "kvk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 101
    assert iso == "INR"

    s = r.parse_single("Tjónið nam 17 milljónum indónesískra rúpía.")
    assert s is not None
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[0],
        text="Tjónið",
        lemma="tjón",
        category="no",
        variants=["et", "nf", "hk", "gr"],
    )
    check_terminal(
        t[1],
        text="nam",
        lemma="nema",
        category="so",
        variants=["1", "þgf", "et", "p3", "gm", "þt", "fh"],
    )
    check_terminal(
        t[2],
        text="17 milljónum indónesískra rúpía",
        lemma="17 milljónum indónesískra rúpía",
        category="no",
        variants=["ft", "þgf", "kvk"],
    )
    check_terminal(t[3], text=".", lemma=".", category="", variants=[])
    num, iso, _, _ = cast(AmountTuple, s.tokens[2].val)
    assert num == 17e6
    assert iso == "IDR"


def test_year_range(r):
    s = r.parse_single("Jón var Íslandsmeistari árin 1944-50.")
    t = s.terminals or []
    assert len(t) == 8
    check_terminal(
        t[0], text="Jón", lemma="Jón", category="person", variants=["nf", "kk"]
    ),
    check_terminal(
        t[1],
        text="var",
        lemma="vera",
        category="so",
        variants=["1", "nf", "et", "p3", "þt", "fh", "gm"],
    ),
    check_terminal(
        t[2],
        text="Íslandsmeistari",
        lemma="Íslandsmeistari",
        category="no",
        variants=["et", "nf", "kk"],
    ),
    check_terminal(
        t[3], text="árin", lemma="ár", category="no", variants=["hk", "gr", "ft", "þf"]
    ),
    check_terminal(t[4], text="1944", lemma="1944", category="ártal", variants=[]),
    check_terminal(t[5], text="–", lemma="–", category="", variants=[]),
    check_terminal(t[6], text="50", lemma="50", category="tala", variants=[]),
    check_terminal(t[7], text=".", lemma=".", category="", variants=[])


def test_terminal_types(r):
    # tölvupóstfang = email
    s = r.parse_single("Netfangið er valid@my-domain.reallylongtld.")
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[2],
        text="valid@my-domain.reallylongtld",
        lemma="valid@my-domain.reallylongtld",
        category="tölvupóstfang",
        variants=["nf"],
    ),
    s = r.parse_single("Vefslóðin er http://www.vefur.is.")
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[2],
        text="http://www.vefur.is",
        lemma="http://www.vefur.is",
        category="vefslóð",
        variants=["nf"],
    )
    s = r.parse_single("@notandi2 er betri en @notandi1.")
    t = s.terminals or []
    assert len(t) == 6
    check_terminal(
        t[0],
        text="@notandi2",
        lemma="@notandi2",
        category="notandanafn",
        variants=["nf"],
    )
    check_terminal(
        t[4],
        text="@notandi1",
        lemma="@notandi1",
        category="notandanafn",
        variants=["nf"],
    )
    s = r.parse_single("@UserTest.1 er betri en @UserTest.2, að mínu mati.")
    t = s.terminals or []
    assert len(t) == 10
    check_terminal(
        t[0],
        text="@UserTest.1",
        lemma="@UserTest.1",
        category="notandanafn",
        variants=["nf"],
    )
    check_terminal(
        t[4],
        text="@UserTest.2",
        lemma="@UserTest.2",
        category="notandanafn",
        variants=["nf"],
    )
    s = r.parse_single("Hér er H2SO4.")
    t = s.terminals or []
    assert len(t) == 4
    check_terminal(
        t[2],
        text="H2SO4",
        lemma="H2SO4",
        category="sameind",
        variants=["nf"],
    )
    s = r.parse_single("570607-6859 er kennitala fyrirtækisins.")
    t = s.terminals or []
    assert len(t) == 5
    check_terminal(
        t[0],
        text="570607-6859",
        lemma="570607-6859",
        category="kennitala",
        variants=["nf"],
    )
    s = r.parse_single("867-6998 er símanúmerið hans.")
    t = s.terminals or []
    assert len(t) == 5
    check_terminal(
        t[0],
        text="867-6998",
        lemma="867-6998",
        category="símanúmer",
        variants=["nf"],
    )


def test_single(r):
    s = r.parse_single("Jón greiddi bænum 10 milljónir króna í skaðabætur.")
    check_terminals(s.terminals)
    try:
        s = r.parse_single("")
        assert s is None
    except StopIteration:
        assert False, "Should not have raised StopIteration"
    s = r.parse_single("kötturinn lömdu hesturinn")
    assert s.combinations == 0
    assert s.tree is None


def test_complex(r, verbose=False):
    if verbose:
        print("Complex, sentence 1", end="")
    d = r.parse(
        "ákæran var þingfest en fréttastofu er kunnugt um að maðurinn "
        "játaði þar sem þinghaldið er lokað"
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )
        print("Complex, sentence 2", end="")
    d = r.parse(
        "Viðar Garðarsson, sem setti upp vefsíður fyrir Sigmund Davíð "
        "Gunnlaugsson í kjölfar birtingu Panamaskjalanna, segist ekki vita "
        "hvers vegna ákveðið var að segja að vefjunum væri haldið úti af "
        "stuðningsmönnum Sigmundar."
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )
        print("Complex, sentence 3", end="")
    d = r.parse(
        "Ákæran var þingfest í Héraðsdómi Reykjaness í dag "
        "en fréttastofu er ekki kunnugt um hvort maðurinn játaði eða neitaði "
        "sök þar sem þinghaldið í málinu er lokað."
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )
        print("Complex, sentence 4", end="")
    d = r.parse(
        "Út úr stílfærðri túlkun listamannsins á gamla , litla og mjóa "
        "prófessornum kom búlduleitur beljaki sem þess vegna hefði getað verið "
        "trökkdræver að norðan."
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )
        print("Complex, sentence 5", end="")
    d = r.parse(
        "Rétt hjá anddyrinu var ein af þessum höggnu andlitsmyndum "
        "af þjóðfrægum mönnum þar sem listamaðurinn hafði gefist upp við að ná "
        "svipnum og ákveðið að hafa þetta í staðinn stílfærða mynd sem túlkaði "
        "fremur innri mann fyrirmyndarinnar en þá ásjónu sem daglega blasti við "
        "samferðamönnum."
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )
        print("Complex, sentence 6", end="")
    d = r.parse(
        "Sú fullyrðing byggist á því að ef hlutverk skólastarfs er eingöngu til þess "
        "að undirbúa nemendur fyrir skilvirka og afkastamikla þátttöku í atvinnu- og "
        "viðskiptalífi, skerðist það rými sem einstaklingar fá í gegnum menntun til "
        "þess að rækta með sér þá flóknu hæfni sem þarf til að lifa í lýðræðissamfélagi; "
        "að móta eigin skoðanir, þjálfa gagnrýna hugsun og læsi, læra að lifa í "
        "margbreytilegu samfélagi, mynda tengsl við aðra, mótast sem einstaklingur "
        "í hnattrænu samfélagi, og takast á við ólík viðhorf, skoðanir og gildi — svo "
        "fátt eitt sé nefnt.",
        max_sent_tokens=None,
    )
    assert d["num_parsed"] == 1
    if verbose:
        print(
            ", parsing: {:.2f} seconds, reduction: {:.2f} seconds".format(
                d["parse_time"], d["reduce_time"]
            )
        )


def test_measurements(r):
    s = r.parse_single(
        "Ég vildi leggja rúm 220 tonn en hann vildi kaupa "
        "tæplega 3,8 km af efninu í yfir 32°F frosti."
    )
    assert (
        s.tree.flat == "S0 S-MAIN IP NP-SUBJ pfn_et_nf /NP-SUBJ "
        "VP VP-AUX so_et_p1 /VP-AUX VP so_1_þf_nh /VP NP-OBJ "
        "lo_þf_ft_hk tala_ft_þf_hk no_ft_þf_hk /NP-OBJ /VP "
        "/IP /S-MAIN C st /C S-MAIN IP NP-SUBJ pfn_kk_et_nf "
        "/NP-SUBJ VP VP-AUX so_et_p3 /VP-AUX VP so_1_þf_nh "
        "/VP NP-OBJ NP-MEASURE ao tala mælieining /NP-MEASURE "
        "PP P fs_þgf /P NP no_et_þgf_hk PP P fs_þgf "
        "/P NP NP-POSS ao mælieining "
        "/NP-POSS no_et_þgf_hk /NP /PP /NP /PP /NP-OBJ /VP "
        "/IP /S-MAIN p /S0"
    )


def test_abbreviations(r):
    s = r.parse_single("Ég borða köku BHM á laugard. í okt. nk. og mun þykja hún vond.")
    assert (
        s.tree.flat == "S0 S-MAIN IP NP-SUBJ pfn_et_nf /NP-SUBJ VP VP "
        "so_1_þf_et_p1 /VP NP-OBJ no_et_þf_kvk NP-POSS no_et_ef_hk "
        "/NP-POSS /NP-OBJ ADVP-DATE-REL P fs_þf /P no_kk_þf_et "
        "/ADVP-DATE-REL ADVP-DATE-REL P fs_þgf /P dagsafs lo_þgf_et_kk "
        "/ADVP-DATE-REL /VP C st /C VP VP-AUX so_et_p1 /VP-AUX VP "
        "so_1_nf_nh /VP NP-OBJ pfn_kvk_et_nf /NP-OBJ NP-PRD "
        "lo_sb_nf_et_kvk /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    # The following also tests augmented variants for personal pronouns,
    # i.e. pfn_et_nf_p1 for 'ég' and pfn_et_kvk_nf_p3 for 'hún'
    # (the person is added; it's not included in BÍN)
    assert (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_nf_p1 "
        "/NP-SUBJ VP VP so_1_þf_et_fh_gm_nt_p1 /VP NP-OBJ no_et_kvk_þf "
        "NP-POSS no_ef_et_hk /NP-POSS /NP-OBJ ADVP-DATE-REL P fs_þf "
        "/P no_et_kk_þf /ADVP-DATE-REL ADVP-DATE-REL P fs_þgf /P dagsafs "
        "lo_et_kk_þgf /ADVP-DATE-REL /VP C st /C VP VP-AUX so_et_fh_gm_nt_p1 "
        "/VP-AUX VP so_1_nf_gm_nh /VP NP-OBJ pfn_et_kvk_nf_p3 /NP-OBJ "
        "NP-PRD lo_et_kvk_nf_sb /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "T.d. var bréfið til KPMG dags. 10. júlí en hr. Friðgeir vildi senda það "
        "til ASÍ eða SÁÁ o.s.frv. áður en það birtist á mbl.is."
    )
    # TODO Doesn't work for some reason; 'birtist' takes a NP-PRD instead of NP-SUBJ.
    # assert (
    #     s.tree.flat_with_all_variants == "S0 S-MAIN IP ADVP ao /ADVP VP VP "
    #     "so_et_fh_gm_p3_þt /VP NP-SUBJ no_et_gr_hk_nf PP P fs_ef /P NP no_ef_et_hk /NP "
    #     "/PP /NP-SUBJ NP-PRD VP so_et_hk_lhþt_nf_sb /VP "
    #     "ADVP-DATE-REL raðnr no_et_kk_þf /ADVP-DATE-REL /NP-PRD /VP /IP /S-MAIN "
    #     "C st /C S-MAIN IP NP-SUBJ no_et_kk_nf person_kk_nf /NP-SUBJ VP "
    #     "VP-AUX so_et_fh_gm_p3_þt /VP-AUX VP so_1_þf_gm_nh /VP "
    #     "NP-OBJ pfn_et_hk_p3_þf /NP-OBJ PP P fs_ef /P "
    #     "NP no_ef_et_hk C st /C no_ef_et_hk ao /NP /PP /VP CP-ADV-TEMP "
    #     "C ao st /C IP NP-SUBJ pfn_et_hk_nf_p3 /NP-SUBJ VP VP so_0_et_fh_mm_nt_p3 /VP "
    #     "PP P fs_þgf /P NP lén_þgf /NP /PP /VP /IP /CP-ADV-TEMP /IP /S-MAIN p /S0"
    # ) or (
    #     s.tree.flat_with_all_variants == "S0 S-MAIN IP ADVP ao /ADVP VP VP "
    #     "so_et_fh_gm_p3_þt /VP NP-SUBJ no_et_gr_hk_nf PP P fs_ef /P NP no_ef_et_hk /NP "
    #     "/PP /NP-SUBJ NP-PRD VP so_et_hk_lhþt_nf_sb /VP "
    #     "ADVP-DATE-REL raðnr no_et_kk_þf /ADVP-DATE-REL /NP-PRD /VP /IP /S-MAIN "
    #     "C st /C S-MAIN IP NP-SUBJ no_et_kk_nf person_kk_nf /NP-SUBJ VP "
    #     "VP-AUX so_et_fh_gm_p3_þt /VP-AUX VP so_1_þf_gm_nh /VP "
    #     "NP-OBJ pfn_et_hk_p3_þf /NP-OBJ PP P fs_ef /P "
    #     "NP no_ef_et_hk C st /C no_ef_et_hk ao /NP /PP CP-ADV-TEMP "
    #     "C ao st /C IP NP-SUBJ pfn_et_hk_nf_p3 /NP-SUBJ VP VP so_0_et_fh_mm_nt_p3 /VP "
    #     "PP P fs_þgf /P NP lén_þgf /NP /PP /VP /IP /CP-ADV-TEMP /VP /IP /S-MAIN p /S0"
    # )


def test_attachment(r, verbose=False):
    """Test attachment of prepositions to nouns and verbs"""
    if verbose:
        print("Testing attachment of prepositions")
    # s = r.parse_single("Páll talaði við Pál um málið")
    # assert s.tree.flat == ""
    for _ in range(20):
        # Test consistency for 20 iterations
        s = r.parse_single("Ég setti dæmi um þetta í bókina mína.")
        assert (
            s.tree.flat == "S0 S-MAIN IP NP-SUBJ pfn_et_nf /NP-SUBJ "  # Ég
            "VP VP so_1_þf_et_p1 /VP NP-OBJ no_et_þf_hk "  # setti dæmi
            "PP P fs_þf /P NP fn_et_þf_hk /NP /PP "  # um þetta
            "/NP-OBJ PP P fs_þf /P NP no_et_þf_kvk fn_et_þf_kvk /NP /PP /VP "  # í bókina mína
            "/IP /S-MAIN p /S0"  # .
        )
        s = r.parse_single("Ég setti dæmi í bókina mína um þetta.")
        assert (
            s.tree.flat == "S0 S-MAIN IP NP-SUBJ pfn_et_nf /NP-SUBJ "  # Ég
            "VP VP so_1_þf_et_p1 /VP NP-OBJ no_et_þf_hk "  # setti dæmi
            "/NP-OBJ PP P fs_þf /P NP no_et_þf_kvk fn_et_þf_kvk "  # í bókina mína
            "PP P fs_þf /P NP fn_et_þf_hk /NP /PP /NP /PP /VP /IP /S-MAIN p /S0"  # um þetta .
        )


def test_nominative(r: Greynir) -> None:
    """Test conversion of noun phrases to nominative/indefinite/canonical forms"""

    s = r.parse_single("Frábærum bílskúrum þykir þetta leiðinlegt.")
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1}".format(subj[0].nominative, subj[1].nominative) == "Frábærir bílskúrar"
    )
    assert (
        "{0} {1}".format(subj[0].indefinite, subj[1].indefinite) == "Frábærir bílskúrar"
    )
    assert "{0} {1}".format(subj[0].canonical, subj[1].canonical) == "Frábær bílskúr"
    assert subj.nominative_np == "Frábærir bílskúrar"
    assert subj.indefinite_np == "Frábærir bílskúrar"
    assert subj.canonical_np == "Frábær bílskúr"

    s = r.parse_single("Frábærari bílskúrum þykir þetta leiðinlegt.")
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1}".format(subj[0].nominative, subj[1].nominative)
        == "Frábærari bílskúrar"
    )
    assert (
        "{0} {1}".format(subj[0].indefinite, subj[1].indefinite)
        == "Frábærari bílskúrar"
    )
    assert "{0} {1}".format(subj[0].canonical, subj[1].canonical) == "Frábærari bílskúr"
    assert subj.nominative_np == "Frábærari bílskúrar"
    assert subj.indefinite_np == "Frábærari bílskúrar"
    assert subj.canonical_np == "Frábærari bílskúr"

    s = r.parse_single("Frábærustum bílskúrum þykir þetta leiðinlegt.")
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1}".format(subj[0].nominative, subj[1].nominative)
        == "Frábærastir bílskúrar"
    )
    assert (
        "{0} {1}".format(subj[0].indefinite, subj[1].indefinite)
        == "Frábærastir bílskúrar"
    )
    assert (
        "{0} {1}".format(subj[0].canonical, subj[1].canonical) == "Frábærastur bílskúr"
    )
    assert subj.nominative_np == "Frábærastir bílskúrar"
    assert subj.indefinite_np == "Frábærastir bílskúrar"
    assert subj.canonical_np == "Frábærastur bílskúr"

    s = r.parse_single("Frábæru bílskúrunum þykir þetta leiðinlegt.")
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1}".format(subj[0].nominative, subj[1].nominative)
        == "Frábæru bílskúrarnir"
    )
    assert (
        "{0} {1}".format(subj[0].indefinite, subj[1].indefinite) == "Frábærir bílskúrar"
    )
    assert "{0} {1}".format(subj[0].canonical, subj[1].canonical) == "Frábær bílskúr"
    assert subj.nominative_np == "Frábæru bílskúrarnir"
    assert subj.indefinite_np == "Frábærir bílskúrar"
    assert subj.canonical_np == "Frábær bílskúr"

    s = r.parse_single("Frábærari bílskúrunum þykir þetta leiðinlegt.")
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1}".format(subj[0].nominative, subj[1].nominative)
        == "Frábærari bílskúrarnir"
    )
    assert (
        "{0} {1}".format(subj[0].indefinite, subj[1].indefinite)
        == "Frábærari bílskúrar"
    )
    assert "{0} {1}".format(subj[0].canonical, subj[1].canonical) == "Frábærari bílskúr"
    assert subj.nominative_np == "Frábærari bílskúrarnir"
    assert subj.indefinite_np == "Frábærari bílskúrar"
    assert subj.canonical_np == "Frábærari bílskúr"

    s = r.parse_single(
        "Ótrúlega frábærustu bílskúrunum þriggja góðglöðu alþingismannanna "
        "sem fóru út þykir þetta leiðinlegt."
    )
    subj = s.tree.S_MAIN.IP.NP_SUBJ
    assert (
        "{0} {1} {2}".format(subj[0].nominative, subj[1].nominative, subj[2].nominative)
        == "Ótrúlega frábærustu bílskúrarnir"
    )
    assert (
        "{0} {1} {2}".format(subj[0].indefinite, subj[1].indefinite, subj[2].indefinite)
        == "Ótrúlega frábærastir bílskúrar"
    )
    assert (
        "{0} {1} {2}".format(subj[0].canonical, subj[1].canonical, subj[2].canonical)
        == "Ótrúlega frábærastur bílskúr"
    )
    assert (
        subj.nominative_np
        == "Ótrúlega frábærustu bílskúrarnir þriggja góðglöðu alþingismannanna sem fóru út"
    )
    assert (
        subj.indefinite_np
        == "Ótrúlega frábærastir bílskúrar þriggja góðglöðu alþingismannanna sem fóru út"
    )
    assert subj.canonical_np == "Ótrúlega frábærastur bílskúr"
    subj = subj.NP_POSS
    assert subj.nominative_np == "þrír góðglöðu alþingismennirnir sem fóru út"
    assert subj.indefinite_np == "þrír góðglaðir alþingismenn sem fóru út"
    assert subj.canonical_np == "góðglaður alþingismaður"

    s = r.parse_single("Ég var í Hinu íslenska bókmenntafélagi.")
    subj = s.tree.S_MAIN.IP.VP.PP.NP
    assert subj.nominative_np == "Hið íslenska bókmenntafélag"
    assert subj.indefinite_np == "íslenskt bókmenntafélag"
    assert subj.canonical_np == "íslenskt bókmenntafélag"

    s = r.parse_single("Ég var með Páli Húnfjörð Jónssyni.")
    subj = s.tree.S_MAIN.IP.VP.PP.NP
    assert subj.nominative_np == "Páll Húnfjörð Jónsson"
    assert subj.indefinite_np == "Páll Húnfjörð Jónsson"
    assert subj.canonical_np == "Páll Húnfjörð Jónsson"

    s = r.parse_single("Ég var með Sigríði Sölku Kristínardóttur.")
    subj = s.tree.S_MAIN.IP.VP.PP.NP
    assert subj.nominative_np == "Sigríður Salka Kristínardóttir"
    assert subj.indefinite_np == "Sigríður Salka Kristínardóttir"
    assert subj.canonical_np == "Sigríður Salka Kristínardóttir"

    s = r.parse_single("Kristín málaði hús Hönnu Önfjörð Álfhildardóttur")
    assert (
        s.tree.first_match("NP-POSS").nominative_np == "Hanna Önfjörð Álfhildardóttir"
    )

    s = r.parse_single(
        "Stóri feiti Jólasveinninn beislaði "
        "fjögur sætustu hreindýrin og ók rauða VAGNINUM "
        "með fjölda gjafa til spenntu barnanna sem biðu "
        "milli vonar og ótta."
    )
    assert len(list(s.tree.all_matches("NP"))) == 6
    assert (
        len(list(s.tree.top_matches("NP"))) == 3
        or len(list(s.tree.top_matches(("NP")))) == 4
    )

    assert list(n.text for n in s.tree.all_matches("( no | lo)")) == [
        "Stóri",
        "feiti",
        "Jólasveinninn",
        "sætustu",
        "hreindýrin",
        "rauða",
        "VAGNINUM",
        "fjölda",
        "gjafa",
        "spenntu",
        "barnanna",
    ]
    assert list(n.nominative for n in s.tree.all_matches("( no | lo)")) == [
        "Stóri",
        "feiti",
        "Jólasveinninn",
        "sætustu",
        "hreindýrin",
        "rauði",
        "VAGNINN",
        "fjöldi",
        "gjafir",
        "spenntu",
        "börnin",
    ]
    assert list(n.canonical for n in s.tree.all_matches("( no | lo)")) == [
        "Stór",
        "feitur",
        "Jólasveinn",
        "sætast",
        "hreindýr",
        "rauður",
        "VAGN",
        "fjöldi",
        "gjöf",
        "spennt",
        "barn",
    ]
    assert list(
        n.canonical for t in s.tree.top_matches("NP") for n in t.all_matches("no")
    ) == ["Jólasveinn", "hreindýr", "VAGN", "fjöldi", "gjöf", "barn"]


def test_ifd_tag(r: Greynir) -> None:
    """Test IFD tagging"""
    s = r.parse_single(
        "Að minnsta kosti stal Guðbjörn J. Óskarsson 200 krónum þann 19. júní 2003 "
        "og þyngdist um 300 kg."
    )
    assert s.ifd_tags == [
        "aþ",
        "lkeþve",
        "nkeþ",
        "sfg3eþ",
        "nken-m",
        "nken-m",
        "nken-m",  # Guðbjörn J. Óskarsson
        "tfvfþ",
        "nvfþ",  # 200 krónum
        "fakeo",
        "ta",
        "nkeo",
        "ta",  # 19. júní 2003
        "c",
        "sfm3eþ",
        "ao",
        "ta",
        "x",  # 300 kg
        ".",
    ]
    s = r.parse_single(
        "Vestur-Þýskalandi bar blátt áfram að bjarga a.m.k. 284,47 börnum "
        "kl. 11:45 árið 374 f.Kr."
    )
    assert s.ifd_tags == [
        "nheþ-ö",
        "sfg3eþ",
        "lhensf",
        "aa",
        "cn",
        "sng",
        "aa",
        "tfkfn",  # 284,47
        "nhfþ",
        "nven",
        "ta",  # kl. 11:45
        "nheo",
        "ta",
        "aa",  # árið 374 f.Kr.
    ]


def test_tree_flat(r: Greynir, verbose=False):
    AMOUNTS = {
        "þf": [
            ("13", "þf", "tala"),
            ("1.234,5", "þf", "tala"),
            ("1,234.5", "þf", "tala"),
            ("13 þúsund", "þf", "tala töl"),
            ("13 þús.", "þf", "tala töl"),
            ("13 millj.", "þf", "tala töl"),
            ("13 mrð.", "þf", "tala töl"),
            ("3 þúsundir", "ef", "tala no_ft_kvk_þf"),
            ("1.234,5 milljónir", "ef", "tala no_ft_kvk_þf"),
            ("1.234,5 milljarða", "ef", "tala no_ft_kk_þf"),
            ("1,234.5 milljónir", "ef", "tala no_ft_kvk_þf"),
            ("1,234.5 milljarða", "ef", "tala no_ft_kk_þf"),
        ],
        "þgf": [
            ("13", "þgf", "tala"),
            ("1.234,5", "þgf", "tala"),
            ("1,234.5", "þgf", "tala"),
            ("13 þúsund", "þgf", "tala töl"),
            ("13 þús.", "þgf", "tala töl"),
            ("13 millj.", "þgf", "tala töl"),
            ("13 mrð.", "þgf", "tala töl"),
            ("3 þúsundum", "ef", "tala no_ft_hk_þgf"),
            ("1.234,5 milljónum", "ef", "tala no_ft_kvk_þgf"),
            ("1.234,5 milljörðum", "ef", "tala no_ft_kk_þgf"),
            ("1,234.5 milljónum", "ef", "tala no_ft_kvk_þgf"),
            ("1,234.5 milljörðum", "ef", "tala no_ft_kk_þgf"),
        ],
    }

    CURRENCIES = {
        "þf": (
            ("ISK", "no_ft_kvk_þf"),
            ("krónur", "no_ft_kvk_þf"),
            ("íslenskar krónur", "lo_ft_kvk_sb_þf no_ft_kvk_þf"),
            ("bresk pund", "lo_ft_hk_sb_þf no_ft_hk_þf"),
            ("danskar krónur", "lo_ft_kvk_sb_þf no_ft_kvk_þf"),
            ("bandaríkjadali", "no_ft_kk_þf"),
            ("bandaríska dali", "lo_ft_kk_sb_þf no_ft_kk_þf"),
            ("indónesískar rúpíur", "lo_ft_kvk_sb_þf no_ft_kvk_þf"),
            ("indverskar rúpíur", "lo_ft_kvk_sb_þf no_ft_kvk_þf"),
        ),
        "þgf": (
            ("ISK", "no_ft_kvk_þgf"),
            ("krónum", "no_ft_kvk_þgf"),
            ("íslenskum krónum", "lo_ft_kvk_sb_þgf no_ft_kvk_þgf"),
            ("breskum pundum", "lo_ft_hk_sb_þgf no_ft_hk_þgf"),
            ("dönskum krónum", "lo_ft_kvk_sb_þgf no_ft_kvk_þgf"),
            ("bandaríkjadölum", "no_ft_kk_þgf"),
            ("bandarískum dölum", "lo_ft_kk_sb_þgf no_ft_kk_þgf"),
            ("indónesískum rúpíum", "lo_ft_kvk_sb_þgf no_ft_kvk_þgf"),
            ("indverskum rúpíum", "lo_ft_kvk_sb_þgf no_ft_kvk_þgf"),
        ),
        "ef": (
            ("ISK", "no_ef_ft_kvk"),
            ("króna", "no_ef_ft_kvk"),
            ("íslenskra króna", "lo_ef_ft_kvk_sb no_ef_ft_kvk"),
            ("breskra punda", "lo_ef_ft_hk_sb no_ef_ft_hk"),
            ("danskra króna", "lo_ef_ft_kvk_sb no_ef_ft_kvk"),
            ("bandaríkjadala", "no_ef_ft_kk"),
            ("bandarískra dala", "lo_ef_ft_kk_sb no_ef_ft_kk"),
            ("indónesískra rúpía", "lo_ef_ft_kvk_sb no_ef_ft_kvk"),
            ("indverskra rúpía", "lo_ef_ft_kvk_sb no_ef_ft_kvk"),
        ),
    }

    no_mul_numbers = r._options.get("no_multiply_numbers") or False
    for verb_case, amounts in AMOUNTS.items():
        for amount, currency_case, t1 in amounts:
            if no_mul_numbers and " " in amount:
                # Different behaviour when the no_multiply_numbers
                # flag is set for '[number] [word]' combinations
                continue
            for currency, t2 in CURRENCIES[currency_case]:
                if verb_case == "þf":
                    sent = "Hann skuldaði mér " + amount + " " + currency + "."
                elif verb_case == "þgf":
                    sent = "Hann tapaði " + amount + " " + currency + "."
                else:
                    assert False  # Unknown verb case
                if verbose:
                    print(sent)
                s = r.parse_single(sent)
                np_obj = s.tree.S.IP.VP.NP_OBJ.flat_with_all_variants
                expected = "NP-OBJ " + t1 + " " + t2 + " /NP-OBJ"
                if np_obj != expected:
                    print(np_obj, expected)
                assert np_obj == expected


def test_noun_lemmas(r):
    """Test abbreviation lemmas ('Schengen' is an abbreviation), proper name
    lemmas ('Ísland'), and lemmas of literal terminals in the grammar
    ('munur:kk' in this case)"""
    sent = "Schengen rekur mun öflugri gagnagrunn en Ísland gæti gert."
    s = r.parse_single(sent)
    assert s.tree.nouns == ["Schengen", "munur", "gagnagrunnur", "Ísland"]
    s = r.parse_single("Maður kom út úr húsinu.")
    leaves = list(s.tree.leaves)
    assert len(leaves) == len(s.tokens)
    assert leaves[0].fl == "alm"  # Not örn
    s = r.parse_single("Húsið var til sölu.")
    leaves = list(s.tree.leaves)
    assert len(leaves) == len(s.tokens)
    assert leaves[0].fl == "alm"  # Not göt
    s = r.parse_single("Ég keypti Húsið.")
    leaves = list(s.tree.leaves)
    assert len(leaves) == len(s.tokens)
    assert leaves[2].fl == "göt"  # In this case it's not alm


def test_composite_words(r):
    s = r.parse_single("Hann var mennta- og menningarmálaráðherra.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP so_1_nf_et_fh_gm_p3_þt /VP "
        "NP-PRD no_et_kk_nf st no_et_kk_nf /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hann var dómsmála-, mennta- og menningarmálaráðherra.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP so_1_nf_et_fh_gm_p3_þt /VP "
        "NP-PRD no_et_kk_nf no_et_kk_nf st no_et_kk_nf /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "Hann var dómsmála- ferðamála- mennta- og menningarmálaráðherra."
    )
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP so_1_nf_et_fh_gm_p3_þt /VP "
        "NP-PRD no_et_kk_nf no_et_kk_nf no_et_kk_nf st no_et_kk_nf /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hann var hálf-þýskur og fæddist í Vestur-Þýskalandi.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP-AUX so_et_fh_gm_p3_þt /VP-AUX "
        "NP-PRD lo_et_kk_nf_sb /NP-PRD /VP C st /C VP VP so_0_et_fh_mm_p3_þt /VP "
        "PP P fs_þgf /P NP no_et_hk_þgf /NP /PP /VP /IP /S-MAIN p /S0"
    )
    # Note that 'hálf - þýskur' is not the same as 'hálf-þýskur'
    # and 'Vestur  -  Þýskaland' is not the same as 'Vestur-Þýskaland'
    s = r.parse_single("Ég borðaði sykursaltan fiskinn")
    assert s.lemmas == ["ég", "borða", "sykur-saltur", "fiskur"]
    s = r.parse_single("Ég borðaði sykurinnsaltan fiskinn")
    assert s.lemmas == ["ég", "borða", "sykur-inn-saltur", "fiskur"]
    s = r.parse_single("Ég borðaði sykrisaltan fiskinn")
    # 'sykrisaltan' is not a valid composite word, so this should get parsed
    # as an unknown noun - causing 'fiskinn' to be parsed as an adjective
    assert s.lemmas == ["ég", "borða", "sykrisaltan", "fiskinn"]
    s = r.parse_single("Hann hjólaði kattspenntur á kvenbretti niður brekkuna")
    assert s.lemmas == [
        "hann",
        "hjóla",
        "katt-spenntur",
        "á",  # "á",
        "kven-bretti",  # "kven-bretti", # 'ær' is said to be the direct object!
        "niður",
        "brekka",
    ]
    s = r.parse_single(
        "Málfræði-reglurnar sögðu að hann væri frá Vestur-Þýskalandi "
        "og Ytri-Hnausi í Þingvalla-sveit."
    )
    assert s.tree.nouns == [
        "Málfræði-regla",
        "Vestur-Þýskaland",
        "Ytri-Hnaus",
        "Þingvalla-sveit",
    ]
    s = r.parse_single("Þing-konur og -menn dvöldu í þingvalla-sveitinni.")
    assert s.tree.nouns == ["Þing-kona", "maður", "þingvalla-sveit"]


def test_foreign_names(r):
    s = r.parse_single("Aristóteles uppgötvaði þyngdarlögmálið.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ person_kk_nf /NP-SUBJ VP VP so_1_þf_et_fh_gm_p3_þt /VP "
        "NP-OBJ no_et_gr_hk_þf /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    # Test to check whether 'Hafstein' works as a family name in nominative case
    s = r.parse_single(
        "Þetta voru Ólafur Ísleifsson, Júlíus Hafstein og Ingibjörg Sólrún Gísladóttir."
    )
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_hk_nf /NP-SUBJ VP VP so_1_nf_fh_ft_gm_p3_þt /VP NP-PRD "
        "person_kk_nf person_kk_nf p person_kk_nf person_kk_nf C st /C person_kvk_nf person_kvk_nf person_kvk_nf "
        "/NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "Þetta voru Ólafur Ísleifsson, Bára Hafstein og Ingibjörg Sólrún Gísladóttir."
    )
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_hk_nf /NP-SUBJ VP VP so_1_nf_fh_ft_gm_p3_þt /VP NP-PRD "
        "person_kk_nf person_kk_nf p person_kvk_nf person_kvk_nf C st /C person_kvk_nf person_kvk_nf person_kvk_nf "
        "/NP-PRD /VP /IP /S-MAIN p /S0"
    )


def test_vocabulary(r):
    """Test words that should be in the vocabulary, coming from
    ord.auka.csv or ord.add.csv"""
    s = r.parse_single(
        """
        Í gær gekk ég út frá ströndum og fékk mér ís.
        """
    )
    assert s.tree is not None
    assert "strönd" in s.tree.nouns
    s = r.parse_single(
        """
        Rekjanleikinn var enginn þegar ég spurði um hann.
        """
    )
    assert s.tree is not None
    assert "rekjanleiki" in s.tree.nouns
    s = r.parse_single(
        """
        Jón hafði áhyggjur af seljanleika bréfanna.
        """
    )
    assert s.tree is not None
    assert "seljanleiki" in s.tree.nouns
    s = r.parse_single(
        """
        Tvískráning bréfanna er á döfinni.
        """
    )
    assert s.tree is not None
    assert "tvískráning" in s.tree.nouns
    s = r.parse_single(
        """
        Hann vanrækti börnin alla tíð.
        """
    )
    assert s.tree is not None
    assert "vanrækja" in s.tree.verbs
    s = r.parse_single(
        """
        Milli deildanna voru kínamúrar en starfsandi var góður.
        """
    )
    assert s.tree is not None
    assert "kínamúr" in s.tree.nouns
    assert "starfsandi" in s.tree.nouns

    j = r.submit(
        "Ég fór í Landmannalaugar. Það var gaman í Landmannalaugum.", parse=True
    )
    cnt = 0
    for sent in j:
        assert sent.tree is not None
        lemma_set = set([lemma.replace("-", "") for lemma in sent.lemmas])
        assert "Landmannalaugar" in lemma_set
        cnt += 1
    assert cnt == 2

    s = r.parse_single("Ég veipaði af miklum krafti og fór á marga vegu.")
    assert s.tree.flat_with_all_variants == (
        "S0 S-MAIN IP NP-SUBJ pfn_et_nf_p1 /NP-SUBJ VP VP so_0_et_fh_gm_p1_þt /VP "
        "PP P fs_þgf /P NP lo_et_kk_sb_þgf no_et_kk_þgf /NP /PP /VP C st /C VP "
        "VP so_0_et_fh_gm_p1_þt /VP PP P fs_þf /P NP lo_ft_kk_sb_þf no_ft_kk_þf "
        "/NP /PP /VP /IP /S-MAIN p /S0"
    )


def test_adjective_predicates(r):
    """Test adjectives with an associated predicate"""

    # Accusative case (þolfall)
    s = r.parse_single(
        """
        Hundurinn var viðstaddur sýninguna sem fjallaði um hann.
        """
    )
    assert "NP-PRD lo_sb_nf_sþf_et_kk NP-ADP no_et_þf_kvk" in s.tree.flat

    # Dative case (þágufall)
    s = r.parse_single(
        """
        Hundurinn var málkunnugur kettinum frá fyrri tíð.
        """
    )
    assert (
        "NP-PRD lo_sb_nf_sþgf_et_kk NP-ADP no_et_þgf_kk /NP-ADP /NP-PRD" in s.tree.flat
    )

    # Possessive case (eignarfall)
    s = r.parse_single(
        """
        Kötturinn þóttist vera frjáls ferða sinna.
        """
    )
    assert (
        "NP-PRD lo_sb_nf_sef_et_kk NP-ADP no_ft_ef_kvk fn_ft_ef_kvk /NP-ADP /NP-PRD"
        in s.tree.flat
    )
    s = r.parse_single(
        """
        Kötturinn hafði verið fullur sjálfstrausts.
        """
    )
    assert "NP-PRD lo_sb_nf_sef_et_kk NP-ADP no_et_ef_hk /NP-ADP /NP-PRD" in s.tree.flat
    s = r.parse_single(
        """
        Verkamaðurinn er verður launa sinna.
        """
    )
    assert (
        "NP-PRD lo_sb_nf_sef_et_kk NP-ADP no_ft_ef_hk fn_ft_ef_hk /NP-ADP /NP-PRD"
        in s.tree.flat
    )


def test_subj_op(r):
    """Test impersonal verbs"""
    # langa
    s = r.parse_single("hestinn langaði í brauð")
    assert s.tree is not None
    assert s.tree.nouns == ["hestur", "brauð"]
    assert s.tree.verbs == ["langa"]
    s = r.parse_single("hesturinn langaði í brauð")
    assert s.tree is None
    s = r.parse_single("hestinum langaði í brauð")
    assert s.tree is None
    s = r.parse_single("hestsins langaði í brauð")
    assert s.tree is None
    # dreyma e-ð
    s = r.parse_single("hestinn dreymdi köttinn")
    assert s.tree is not None
    assert s.tree.nouns == ["hestur", "köttur"]
    assert s.tree.verbs == ["dreyma"]
    s = r.parse_single("hesturinn dreymdi köttinn")
    assert s.tree is None
    s = r.parse_single("hestinum dreymdi köttinn")
    assert s.tree is None
    s = r.parse_single("hestsins dreymdi köttinn")
    assert s.tree is None
    s = r.parse_single("hestinn dreymdi kettinum")
    assert s.tree is None
    s = r.parse_single("hestinn dreymdi kattarins")
    assert s.tree is None
    # hraka
    s = r.parse_single("hestinum hrakaði hratt")
    assert s.tree is not None
    assert s.tree.nouns == ["hestur"]
    assert s.tree.verbs == ["hraka"]
    s = r.parse_single("hesturinn hrakaði hratt")
    assert s.tree is None
    s = r.parse_single("hestinn hrakaði hratt")
    assert s.tree is None
    s = r.parse_single("hestsins hrakaði hratt")
    assert s.tree is None
    # blöskra e-ð
    s = r.parse_single("hestinum blöskraði vitleysan í Páli")
    assert s.tree is not None
    assert s.tree.nouns == ["hestur", "vitleysa", "Páll"]
    assert s.tree.verbs == ["blöskra"]
    s = r.parse_single("hesturinn blöskraði vitleysan í Páli")
    assert s.tree is None
    s = r.parse_single("hestinn blöskraði vitleysan í Páli")
    assert s.tree is None
    s = r.parse_single("hestsins blöskraði vitleysan í Páli")
    assert s.tree is None
    s = r.parse_single("mér blöskraði vitleysuna í Páli")
    assert s.tree is None
    s = r.parse_single("mér blöskraði vitleysunni í Páli")
    assert s.tree is None
    s = r.parse_single("mér blöskraði vitleysunnar í Páli")
    assert s.tree is None


def test_names(r):
    s = r.parse_single("Sýningarnar voru í Gamla bíói á þriðjudagskvöldum.")
    assert s.tree is not None
    assert s.tree.persons == []
    assert s.tree.nouns == ["sýning", "bíó", "þriðjudagskvöld"]
    s = r.parse_single("Ruud van Nistelrooy og Thomas de Broglie komu í heimsókn.")
    assert "Thomas de Broglie" in s.tree.persons
    assert "Ruud van Nistelrooy" in s.tree.entities

    s = r.parse_single("Tómas Í. Guðmundsson og Guðfinna Á. Ákadóttir komu í heimsókn.")
    assert (
        "Tómas Í. Guðmundsson" in s.tree.persons
        and "Guðfinna Á. Ákadóttir" in s.tree.persons
    )

    s = r.parse_single("Tómas Í. og Guðfinna Á. komu í heimsókn.")
    assert "Tómas Í." in s.tree.persons and "Guðfinna Á." in s.tree.persons

    s = r.parse_single("Tómas Í Guðmundsson og Guðfinna Á Ákadóttir komu í heimsókn.")
    assert (
        "Tómas Í Guðmundsson" in s.tree.persons
        and "Guðfinna Á Ákadóttir" in s.tree.persons
    )

    s = r.parse_single("Tómas Í og Guðfinna Á komu í heimsókn.")
    assert "Tómas Í" in s.tree.persons and "Guðfinna Á" in s.tree.persons

    s = r.parse_single("Ég sá Jónínu Á í svifflugi.")
    assert "Jónína Á" in s.tree.persons
    s = r.parse_single("Ég sá Jónínu Á á Eyrarbakka.")
    assert "Jónína Á" in s.tree.persons
    s = r.parse_single("Við mættum Þorsteini Í í fallhlífarstökki.")
    assert "Þorsteinn Í" in s.tree.persons
    s = r.parse_single("Við mættum Þorsteini Í á Borðeyri.")
    assert "Þorsteinn Í" in s.tree.persons
    s = r.parse_single("Halldór Á Í Jónsson er stór maður")
    assert "Halldór Á Í Jónsson" in s.tree.persons
    s = r.parse_single("Halldór Á. Í. Jónsson er stór maður")
    assert "Halldór Á. Í. Jónsson" in s.tree.persons
    s = r.parse_single("Við hringdum í Hafstein Í.")
    assert "Hafsteinn Í." in s.tree.persons
    s = r.parse_single("Við hringdum í Hafstein Á.")
    assert "Hafsteinn Á." in s.tree.persons
    s = r.parse_single("Við hringdum í Hafstein B Guðmundsson")
    assert "Hafsteinn B Guðmundsson" in s.tree.persons
    s = r.parse_single("Við hringdum í Hafstein B. Guðmundsson")
    assert "Hafsteinn B. Guðmundsson" in s.tree.persons

    s = r.parse_single("Við hringdum í Guðna Th.")
    assert "Guðni Th." in s.tree.persons
    s = r.parse_single("Við hringdum í Baldvin Kr. Magnússon")
    assert "Baldvin Kr. Magnússon" in s.tree.persons
    s = r.parse_single("Við hringdum í Baldvin Kr.")
    assert "Baldvin Kr." in s.tree.persons

    s = r.parse(
        "Við vitum ekki hvaða hesta Jón á. Hann hefur verið bóndi í langan tíma."
    )
    assert len(s["sentences"]) == 2
    assert "Jón" in s["sentences"][0].tree.persons


def test_prepositions(r):
    s = r.parse_single("Ég fór niðrá bryggjuna.")
    assert s.tree is not None
    assert s.tree.match(
        "S0 >>> { IP > { VP > { PP > { P > { fs_þf } NP > { no_þf } } } } } "
    )
    s = r.parse_single("Ég var fjarri bílnum.")
    assert s.tree is not None
    assert s.tree.match(
        "S0 >>> { IP > { VP > { PP > { P > { fs_þgf } NP > { no_þgf } } } } } "
    )
    s = r.parse_single("Ég var víðsfjarri bílnum.")
    assert s.tree is not None
    assert s.tree.match(
        "S0 >>> { IP > { VP > { PP > { P > { fs_þgf } NP > { no_þgf } } } } } "
    )
    s = r.parse_single("Ég var allfjarri bílnum.")
    assert s.tree is not None
    assert s.tree.match(
        "S0 >>> { IP > { VP > { PP > { P > { fs_þgf } NP > { no_þgf } } } } } "
    )


def test_personally(r):
    s = r.parse_single("Mér persónulega þótti þetta ekki flott.")
    assert s.tree is not None
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_p1_þgf ao /NP-SUBJ VP VP so_subj_op_þgf_et_fh_gm_þt /VP "
        "NP fn_et_hk_nf /NP NP-PRD eo lo_et_hk_nf_sb /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Þessi samningur varðar þig persónulega.")
    assert s.tree is not None
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_kk_nf no_et_kk_nf /NP-SUBJ VP VP "
        "so_1_þf_et_fh_gm_nt_p3 /VP NP-OBJ pfn_et_p2_þf ao /NP-OBJ /VP /IP /S-MAIN p /S0"
    ) or (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_kk_nf no_et_kk_nf /NP-SUBJ VP VP "
        "so_1_þf_subj_op_þf_et_fh_gm_nt /VP NP-OBJ pfn_et_p2_þf ao /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Þetta kom illa við þær persónulega.")
    assert s.tree is not None
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_hk_nf /NP-SUBJ VP VP so_0_et_fh_gm_p3_þt /VP "
        "ADVP ao /ADVP PP P fs_þf /P NP pfn_ft_kvk_p3_þf ao /NP /PP /VP /IP /S-MAIN p /S0"
    )


def test_adjectives(r):
    sents = [
        "Páll er skemmtilegur.",
        "Páll varð skemmtilegur.",
        "Páll má vera skemmtilegur.",
        "Páll mætti verða skemmtilegur.",
        "Páll skyldi vera skemmtilegur.",
        "Páll skal verða skemmtilegur.",
        "Páll hefur verið skemmtilegur.",
        "Páll hefur orðið skemmtilegur.",
        "Páll hefði viljað vera skemmtilegur.",
        "Páll hefði viljað verða skemmtilegur.",
        "Páll hefði getað verið skemmtilegur.",
        "Páll hefði getað orðið skemmtilegur.",
        # Of mikið af því góða?
        # "Páll hefði getað átt að vera skemmtilegur.",
        # "Páll hafði getað átt að verða skemmtilegur.",
        "Páll mætti hafa verið skemmtilegur.",
        "Páll má hafa orðið skemmtilegur.",
        "Páll skal hafa verið skemmtilegur.",
        "Páll skyldi hafa orðið skemmtilegur.",
        "Páll gæti hafa verið skemmtilegur.",
        "Páll gæti hafa orðið skemmtilegur.",
        "Páll ætti að vera skemmtilegur.",
        "Páll ætti að hafa verið skemmtilegur.",
        "Páll átti að verða skemmtilegur.",
        "Páll á að hafa orðið skemmtilegur.",
        "Páll gæti hafa átt að vera skemmtilegur.",
        "Páll getur hafa átt að verða skemmtilegur.",
    ]
    for sent in sents:
        s = r.parse_single(sent)
        assert s.tree is not None
        assert s.tree.nouns == ["Páll"]
        assert s.tree.S_MAIN.IP.VP.NP_PRD.lemmas == ["skemmtilegur"]


def test_all_mine(r):
    s = r.parse_single("Ég setti allt mitt í hlutabréfin.")
    assert s.tree is not None
    assert s.tree.nouns == ["hlutabréf"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "minn"]
    s = r.parse_single("Ég tapaði öllu mínu í spilakössum.")
    assert s.tree is not None
    assert s.tree.nouns == ["spilakassi"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "minn"]
    s = r.parse_single("Þú settir allt þitt í hlutabréfin.")
    assert s.tree is not None
    assert s.tree.nouns == ["hlutabréf"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "þinn"]
    s = r.parse_single("Þú tapaðir öllu þínu í spilakössum.")
    assert s.tree is not None
    assert s.tree.nouns == ["spilakassi"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "þinn"]
    s = r.parse_single("Hann setti allt sitt í hlutabréfin.")
    assert s.tree is not None
    assert s.tree.nouns == ["hlutabréf"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "sinn"]
    s = r.parse_single("Hún tapaði öllu sínu í spilakössum.")
    assert s.tree is not None
    assert s.tree.nouns == ["spilakassi"]
    assert s.tree.S.IP.VP.NP_OBJ.lemmas == ["allur", "sinn"]


def test_company(r):
    s = r.parse_single("Hands ASA er dótturfyrirtæki Celestial Inc.")
    assert s.tree is not None
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fyrirtæki fyrirtæki /NP-SUBJ "
        "VP VP so_1_nf_et_fh_gm_nt_p3 /VP NP-PRD no_et_hk_nf NP-POSS "
        "fyrirtæki fyrirtæki /NP-POSS /NP-PRD /VP /IP /S-MAIN /S0"
    )

    # NP-COMPANY is no longer in the SimpleTree format
    # assert [t.lemma for t in s.tree.all_matches("NP-COMPANY")] == [
    #    "Hands ASA",
    #    "Celestial Inc.",
    # ]
    s = r.parse_single("Hann réðst inn á skrifstofu Samherja hf. og rændi gögnum.")
    assert s.tree is not None
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP so_0_et_fh_mm_p3_þt "
        "/VP PP ADVP-DIR ao /ADVP-DIR P fs_þf /P NP no_et_kvk_þf NP-POSS "
        "fyrirtæki fyrirtæki /NP-POSS /NP /PP /VP C st /C VP VP "
        "so_1_þgf_et_fh_gm_p3_þt /VP NP-OBJ no_ft_hk_þgf /NP-OBJ /VP /IP /S-MAIN p /S0"
    )

    # !!! Note that lemmas of words found in BÍN are in lower case
    # assert [t.lemma for t in s.tree.all_matches("NP-COMPANY")] == ["Samherja hf."]


def test_kludgy_ordinals():
    from reynir import Greynir

    r2 = Greynir()
    s = r2.parse_single(
        "Hann keypti 3ja herbergja íbúð á 1stu hæðinni "
        "en hún átti 2ja strokka mótorhjól af 4ðu kynslóð."
    )
    assert s.tree is not None
    # þriggja herbergja
    assert "NP-POSS to_ft_ef_hk no_ft_ef_hk /NP-POSS" in s.tree.flat
    # á fyrstu hæðinni
    assert "PP P fs_þgf /P NP lo_þgf_et_kvk no_et_þgf_kvk /NP /PP" in s.tree.flat
    # tveggja strokka
    assert "NP-POSS to_ft_ef_kk no_ft_ef_kk /NP-POSS" in s.tree.flat
    # af fjórðu kynslóð
    assert "PP P fs_þgf /P NP lo_þgf_et_kvk no_et_þgf_kvk /NP /PP" in s.tree.flat


def test_adjective_dative(r):
    s = r.parse_single(
        "Páli er í grundvallaratriðum óheimilt að gegna öðrum störfum "
        "meðan hann er þingmaður."
    )
    assert (
        s.tree.flat == "S0 S-MAIN IP IP NP-SUBJ person_þgf_kk /NP-SUBJ VP "
        "so_et_p3 /VP PP P fs_þgf /P NP no_ft_þgf_hk /NP /PP NP-PRD lo_nf_et_hk_sb "
        "/NP-PRD /IP IP-INF TO nhm /TO VP VP so_1_þgf_nh /VP "
        "NP-OBJ fn_ft_þgf_hk no_ft_þgf_hk /NP-OBJ /VP /IP-INF CP-ADV-TEMP "
        "C st /C IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP VP so_1_nf_et_p3 /VP "
        "NP-PRD no_et_nf_kk /NP-PRD /VP /IP /CP-ADV-TEMP /IP /S-MAIN p /S0"
    )


def test_ambig_phrases(r):
    def has_verbs(s, v):
        return set(s.tree.verbs) == set(v)

    s = r.parse_single("Hann var sá sem ég treysti best.")
    assert has_verbs(s, ("vera", "treysta"))
    s = r.parse_single("Hún hefur verið sú sem ég treysti best.")
    assert has_verbs(s, ("hafa", "vera", "treysta"))
    s = r.parse_single("Hún væri sú sem ég treysti best.")
    assert has_verbs(s, ("vera", "treysta"))
    s = r.parse_single("Ég fór að kaupa inn en hún var að selja eignir.")
    assert has_verbs(s, ("vera", "fara", "kaupa", "selja"))
    s = r.parse_single("Ég setti gleraugun ofan á kommóðuna.")
    assert has_verbs(s, ("setja",))
    s = r.parse_single("Hugmynd Jóns varð ofan á í umræðunni.")
    assert has_verbs(s, ("verða",))
    s = r.parse_single("Efsta húsið er það síðasta sem var lokið við.")
    assert (has_verbs(s, ("vera", "ljúka"))) or (has_verbs(s, ("vera", "lúka")))
    s = r.parse_single("Hún var fljót að fara út.")
    assert has_verbs(s, ("vera", "fara"))
    s = r.parse_single("Það var forsenda þess að hún var fljót að maturinn var góður.")
    assert has_verbs(s, ("vera",))
    s = r.parse_single("Peningarnir verða nýttir til uppbyggingar.")
    assert has_verbs(s, ("verða", "nýta"))
    s = r.parse_single("Ég vildi ekki segja neitt sem ræðan stangaðist á við.")
    assert has_verbs(s, ("vilja", "segja", "stanga"))
    s = r.parse_single("Reglurnar stönguðust á við raunveruleikann.")
    assert has_verbs(s, ("stanga",))
    s = r.parse_single("Hann braut gegn venju með því að hnerra.")
    assert has_verbs(s, ("brjóta", "hnerra"))
    s = r.parse_single("Hann braut gegn venju með því að ræðan var óhefðbundin.")
    assert has_verbs(s, ("brjóta", "vera"))


def test_relative_clause(r):
    s = r.parse_single("Þetta eru lausnirnar sem kallað hefur verið eftir.")
    # Impersonal passive with a stranded preposition: 'kallað' is the
    # participle, not a subject or a predicative adjective
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ fn_et_hk_nf /NP-SUBJ VP VP "
        "so_1_nf_fh_ft_gm_nt_p3 /VP NP-PRD no_ft_gr_kvk_nf CP-REL C stt /C "
        "IP VP so_0_gm_sagnb /VP VP-AUX so_et_fh_gm_nt_p3 /VP-AUX "
        "VP so_gm_sagnb /VP ADVP ao /ADVP /IP /CP-REL /NP-PRD /VP /IP "
        "/S-MAIN p /S0"
    )


def test_neutral_pronoun(r):
    s = r.parse_single("Hán var ánægt með hest háns.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 /NP-SUBJ "
        "VP VP-AUX so_et_fh_gm_p3_þt /VP-AUX NP-PRD lo_et_hk_nf_sb /NP-PRD "
        "PP P fs_þf /P NP no_et_kk_þf NP-POSS pfn_ef_et_hk_p3 /NP-POSS /NP /PP "
        "/VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hán langaði að tala við hán um málið.")
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_p3_þf /NP-SUBJ VP "
        "VP so_1_þf_subj_op_þf_et_fh_gm_þt /VP IP-INF-OBJ TO nhm /TO VP VP so_0_gm_nh "
        "/VP PP P fs_þf /P NP pfn_et_hk_p3_þf /NP /PP PP P fs_þf /P NP no_et_gr_hk_þf "
        "/NP /PP /VP /IP-INF-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hán Alda var ánægt.")
    assert (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 "
        "person_kvk_nf /NP-SUBJ VP VP-AUX so_et_fh_gm_p3_þt /VP-AUX NP-PRD lo_et_hk_nf_sb "
        "/NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hán Halldór var ánægt.")
    assert (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 "
        "person_kk_nf /NP-SUBJ VP VP-AUX so_et_fh_gm_p3_þt /VP-AUX NP-PRD lo_et_hk_nf_sb "
        "/NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hán Auður leitaði álits háns Ilmar.")
    # 'Auður' er bæði í kk og kvk í BÍN
    assert (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 "
        "person_kvk_nf /NP-SUBJ VP VP so_1_ef_et_fh_gm_p3_þt /VP NP-OBJ "
        "no_ef_et_hk NP-POSS pfn_ef_et_hk_p3 person_ef_kvk /NP-POSS /NP-OBJ "
        "/VP /IP /S-MAIN p /S0"
    ) or (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 "
        "person_kk_nf /NP-SUBJ VP VP so_1_ef_et_fh_gm_p3_þt /VP NP-OBJ "
        "no_ef_et_hk NP-POSS pfn_ef_et_hk_p3 person_ef_kvk /NP-POSS /NP-OBJ "
        "/VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Háni féll illa að talað var af vanvirðingu um hán.")
    assert (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_p3_þgf "
        "/NP-SUBJ VP VP so_1_nf_subj_op_þgf_et_fh_gm_þt /VP NP-OBJ eo CP-THT "
        "C st /C IP VP VP so_gm_sagnb /VP VP so_et_fh_gm_p3_þt /VP PP P fs_þgf "
        "/P NP no_et_kvk_þgf /NP /PP PP P fs_þf /P NP pfn_et_hk_p3_þf /NP /PP "
        "/VP /IP /CP-THT /NP-OBJ /VP /IP /S-MAIN p /S0"
    ) or (
        s.tree.flat_with_all_variants == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_p3_þgf "
        "/NP-SUBJ VP VP so_1_nf_subj_op_þgf_et_fh_gm_þt /VP CP-THT-OBJ ADVP eo "
        "/ADVP C st /C IP VP VP so_et_hk_lhþt_nf_sb /VP VP-AUX so_et_fh_gm_p3_þt /VP-AUX "
        "PP P fs_þgf /P NP no_et_kvk_þgf /NP /PP PP P fs_þf /P NP "
        "pfn_et_hk_p3_þf /NP /PP /VP /IP /CP-THT-OBJ /VP /IP /S-MAIN p /S0"
    )


def test_þess_getið(r):
    s = r.parse_single("Ég lét þess ekki getið að Jón væri frábær.")
    assert s is not None
    assert s.tree is not None
    assert "láta" in s.tree.verbs
    assert "geta" in s.tree.verbs
    s = r.parse_single("Ég mun galvaskur láta þess getið að Jón sé frábær.")
    assert s is not None
    assert s.tree is not None
    assert "láta" in s.tree.verbs
    assert "geta" in s.tree.verbs
    s = r.parse_single("Ég hef ætíð látið þess getið að Jón sé frábær.")
    assert s is not None
    assert s.tree is not None
    assert "láta" in s.tree.verbs
    assert "geta" in s.tree.verbs
    s = r.parse_single("Ég sagðist hafa látið þess getið að Jón sé frábær.")
    assert s is not None
    assert s.tree is not None
    assert "segja" in s.tree.verbs
    assert "hafa" in s.tree.verbs
    assert "láta" in s.tree.verbs
    assert "geta" in s.tree.verbs


def test_þau(r):
    s = r.parse_single("Ég sá þau Margréti áður en þau hlupust á brott.")
    assert s and s.tree
    assert s.tree.S.IP.VP.NP_OBJ.tidy_text == "þau Margréti"
    s = r.parse_single("Þær Þórhildur urðu aldrei sáttar eftir þetta.")
    assert s and s.tree
    assert s.tree.S.IP.NP_SUBJ.tidy_text == "Þær Þórhildur"
    s = r.parse_single("Ég fór til þeirra Sigurjóns.")
    assert s and s.tree
    assert s.tree.S.IP.VP.PP.NP.tidy_text == "þeirra Sigurjóns"
    s = r.parse_single("Mér leiddust stælarnir í þeim Gunnlaugi.")
    # The argument frames have been tighened, when the subject frames are
    # merged with the object frames this should work for 'leiðast'.
    # assert s and s.tree
    # assert s.tree.S.IP.NP_SUBJ.PP.NP.tidy_text == "þeim Gunnlaugi"


def test_deterministic_reduction(r):
    """Repeated parses of the same sentence must yield the same tree,
    even when the parse forest contains subtrees with exactly equal
    scores. The ambiguous sentences below used to come out differently
    between runs when the C++ parser's Earley state hash included
    memory addresses, making the family order in the forest - and
    thereby the reducer's tie-breaking - nondeterministic."""
    sentences = [
        "Ása sá sól.",
        "Konan sem kom í heimsókn í gær ætlar að kaupa nýja íbúð í miðbænum.",
        "Hr. Jón Jónsson býr á Laugavegi 26 og á 3,4 milljónir króna í banka.",
        "Það rignir sjaldan í Reykjavík í júlí en þó gerist það stundum.",
        "Tuttugu og þrír hestar, fimm kýr og tólf kindur voru á bænum.",
    ]
    for sent in sentences:
        flats = set()
        for _ in range(5):
            s = r.parse_single(sent)
            assert s is not None and s.tree is not None
            flats.add(s.tree.flat)
        assert len(flats) == 1, f"Nondeterministic parse of '{sent}': {flats}"


def test_abbreviated_adjective_before_number(r):
    """An abbreviated adjective has no inflection info and thus matches
    every adjective terminal: in 'f. 1985', 'f.' fits both as a prefix of
    the number (TöluorðForskeyti) and as its adjective (TöluorðLo), with
    exactly equal scores. The grammar has those as two rules of NlTöluorð,
    so that the first one wins. They used to be two optional items of one
    rule; then the choice fell to the order of the families in the parse
    forest, which changes when nonterminals are added to the grammar."""
    s = r.parse_single("Diana Burkot, f. 1985 í Rússlandi.")
    assert s and s.tree
    terminals = [leaf.terminal for leaf in s.tree.leaves if leaf.text == "f."]
    assert terminals == ["lo_sb_et_nf_hk"]
    # The adjective slot proper still works
    s = r.parse_single("Hann valdi efstu tvo.")
    assert s and s.tree
    assert "lo_evb_nf_hk_ft" in [leaf.terminal for leaf in s.tree.leaves]


def test_aukafall(r):
    s = r.parse_single("Mér blöskrar framkoma Páls.")
    assert s and s.tree
    s = r.parse_single("Mig brestur þolinmæði.")
    assert s and s.tree
    s = r.parse_single("Mig grípur mikill geigur.")
    assert s and s.tree
    s = r.parse_single("Mig þvarr allur máttur.")
    assert s and s.tree
    s = r.parse_single("Mig þraut örendið.")
    assert s and s.tree


def test_impersonal_passive_prep(r):
    """The 'vera* bent á' ambiguous phrase must retain the preposition
    meaning of 'á', so that 'er bent á' + Nl parses"""
    s = r.parse_single("Í skýrslunni er bent á kostina.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP PP P fs_þgf /P NP no_et_gr_kvk_þgf /NP /PP "
        "VP VP-AUX so_et_fh_gm_nt_p3 /VP-AUX VP so_gm_sagnb /VP "
        "PP P fs_þf /P NP no_ft_gr_kk_þf /NP /PP /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Í skýrslunni er bent á kosti og galla upptöku evru.")
    assert s and s.tree
    # 'bent á' followed by a subordinate clause must still work
    s = r.parse_single("Í skýrslunni er bent á að vandinn sé mikill.")
    assert s and s.tree
    s = r.parse_single(
        "Í nýrri ársskýrslu sjóðsins um Ísland er bent á kosti og galla "
        "upptöku evru og varað við því að verðtrygging í íslensku "
        "efnahagslífi geti viðhaldið verðbólgu."
    )
    assert s and s.tree


def test_uninflected_genitive_names(r):
    """Non-inflecting (foreign) person names, i.e. names having identical
    forms in nf/þf/þgf, should also be accepted in genitive contexts"""
    s = r.parse_single("Samtök Paul Watson mótmæltu hvalveiðum.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ no_ft_hk_nf NP-POSS person_ef_kk person_ef_kk "
        "/NP-POSS /NP-SUBJ VP VP so_1_þgf_fh_ft_gm_p3_þt /VP "
        "NP-OBJ no_ft_kvk_þgf /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Ég las bók John Lennon.")
    assert s and s.tree
    s = r.parse_single(
        "Samtök Paul Watson leiða líkur að því að þau hafi með aðgerðum "
        "sínum frá því að hvalveiðitímabilið hófst bjargað lífi "
        "allt að þrjátíu langreyða."
    )
    assert s and s.tree
    # Inflecting Icelandic names must not gain a genitive interpretation
    s = r.parse_single("Samtök Guðmundur Jónsson eru góð.")
    assert s.tree is None
    # Token-level check of person name cases
    from reynir.bintokenizer import tokenize

    toks = [t for t in tokenize("Samtök Paul Watson mótmæltu hvalveiðum.")]
    pw = next(t for t in toks if t.txt == "Paul Watson")
    assert set(pn.case for pn in pw.person_names) == {"nf", "þf", "þgf", "ef"}
    toks = [t for t in tokenize("Þarna gengur Jón.")]
    jon = next(t for t in toks if t.txt == "Jón")
    assert "ef" not in set(pn.case for pn in jon.person_names)


def test_sem_role_relative_clause(r):
    """A 'sem' + Nl_nf role complement ('starfar sem sérfræðingur')
    must be allowed inside a subject-gap relative clause"""
    s = r.parse_single("Konan, sem starfar sem sérfræðingur hjá bankanum, er glöð.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ no_et_gr_kvk_nf p CP-REL C stt /C "
        "IP VP so_0_et_fh_gm_nt_p3 /VP CP-ADV-CMP C st /C NP no_et_kk_nf "
        "PP P fs_þgf /P NP no_et_gr_kk_þgf /NP /PP /NP /CP-ADV-CMP /IP "
        "/CP-REL p /NP-SUBJ VP VP-AUX so_et_fh_gm_nt_p3 /VP-AUX "
        "NP-PRD lo_et_kvk_nf_sb /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "Doktor Stefán Ólafsson, sem starfar sem sérfræðingur hjá Eflingu, "
        "gefur ekki mikið fyrir myljandi hagnað bankanna."
    )
    assert s and s.tree


def test_oblique_subject_infinitive(r):
    """Oblique subject + perfect infinitive ('hafa' + supine) in the
    complement of segja/telja: 'segir Spáni hafa mistekist'"""
    s = r.parse_single("Hún segir Spáni hafa mistekist að vernda landamærin.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kvk_nf_p3 /NP-SUBJ VP VP "
        "so_1_þf_et_fh_gm_nt_p3 /VP IP NP no_et_kk_þgf /NP VP so_0_gm_nh /VP "
        "VP so_mm_sagnb /VP IP-INF TO nhm /TO VP VP so_1_þf_gm_nh /VP "
        "NP-OBJ no_ft_gr_hk_þf /NP-OBJ /VP /IP-INF /IP /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hún segir mig hafa dreymt vel.")
    assert s and s.tree
    s = r.parse_single("Hún telur Spáni hafa mistekist.")
    assert s and s.tree
    s = r.parse_single(
        "Hún segir Spáni hafa mistekist að vernda ytri landamæri "
        "Schengen-svæðisins gegn innrás."
    )
    assert s and s.tree


def test_postposed_vegna(r):
    """A genitive Nl preceding 'vegna' ('sýningarinnar vegna')
    should parse as a prepositional phrase"""
    s = r.parse_single("Sýningarinnar vegna ákvað hann þetta.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP PP NP no_ef_et_gr_kvk /NP P fs_ef /P /PP "
        "VP VP so_1_þf_et_fh_gm_p3_þt /VP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ "
        "NP-OBJ fn_et_hk_þf /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hann gerði þetta mín vegna.")
    assert s and s.tree
    s = r.parse_single("Hann gerði þetta veðursins vegna.")
    assert s and s.tree
    # Normal (preposed) order must be unaffected
    s = r.parse_single("Hann gerði þetta vegna veðursins.")
    assert s and s.tree
    s = r.parse_single("Trén standa beggja vegna vegarins.")
    assert s and s.tree
    s = r.parse_single(
        "Umboðsmaður Boy George sagði að sýningarinnar vegna hefði hann "
        "ákveðið að söngvarinn yrði ekki með í henni."
    )
    assert s and s.tree


def test_vegna_not_adjective(r):
    """'vegna' before a noun phrase is the preposition, not a form of the
    adjective 'veginn' agreeing with the noun (Prefs.conf)"""
    for txt in (
        "Því er eðlilegt að spyrja hvers vegna þróunin er ekki hraðari.",
        "Ekki er ljóst hvers vegna lögreglustöðin var skotmark.",
        "Hann spurði hvers vegna Carrington væri að koma.",
    ):
        s = r.parse_single(txt)
        assert s and s.tree
        assert [t.category for t in s.terminals if t.text == "vegna"] == ["fs"]


def test_pronoun_postposed_adjective(r):
    """A personal pronoun followed by an agreeing adjective phrase
    should form a noun phrase: '(með) hann fremstan (í fararbroddi)'"""
    s = r.parse_single("Með hann fremstan í fararbroddi vann liðið leikinn.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP PP P fs_þf /P NP pfn_et_kk_p3_þf lo_esb_et_kk_þf "
        "PP P fs_þgf /P NP no_et_kk_þgf /NP /PP /NP /PP "
        "VP VP so_1_þf_et_fh_gm_p3_þt /VP NP-SUBJ no_et_gr_hk_nf /NP-SUBJ "
        "NP-OBJ no_et_gr_kk_þf /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Ég hitti hana glaða.")
    assert s and s.tree
    s = r.parse_single(
        "Með hann fremstan í fararbroddi tókst liði Levante "
        "að bjarga sér frá falli."
    )
    assert s and s.tree


def test_designation_numeral(r) -> None:
    """An uninflected neuter nominative numeral used as a designation
    after a noun: '(lögreglu)stöð tvö', 'stofa fimm'"""
    s = r.parse_single("Hann býr í umdæmi lögreglustöðvar tvö.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_kk_nf_p3 /NP-SUBJ VP VP so_0_et_fh_gm_nt_p3 /VP "
        "PP P fs_þgf /P NP no_et_hk_þgf NP-POSS no_ef_et_kvk to_ft_hk_nf "
        "/NP-POSS /NP /PP /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hann býr í stofu fimm.")
    assert s and s.tree
    s = r.parse_single(
        "Það átti sér stað í umdæmi lögreglustöðvar tvö, "
        "sem sér um Hafnarfjörð og Garðabæ."
    )
    assert s and s.tree
    # An agreeing numeral must still be preferred where possible
    s = r.parse_single("Ég sá mennina þrjá.")
    assert s and s.tree
    assert "to_ft_kk_þf" in s.tree.flat_with_all_variants


def test_skommu_eftir_ad(r) -> None:
    """'skömmu eftir' is merged into a single preposition token in
    Phrases.conf; it must also work as a temporal conjunction head:
    '(svona) skömmu eftir að X gerðist'"""
    s = r.parse_single("Við hittumst skömmu eftir að atburðirnir áttu sér stað.")
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_ft_nf_p1 /NP-SUBJ VP VP "
        "so_0_fh_ft_mm_nt_p1 /VP CP-ADV-TEMP C P ao fs /P st /C "
        "IP NP-SUBJ no_ft_gr_kk_nf /NP-SUBJ VP VP so_2_þgf_þf_fh_ft_gm_p3_þt /VP "
        "NP-IOBJ abfn_þgf /NP-IOBJ NP-OBJ no_et_kk_þf /NP-OBJ /VP /IP "
        "/CP-ADV-TEMP /VP /IP /S-MAIN p /S0"
    )
    # With a preceding degree adverb
    s = r.parse_single("Við hittumst svona skömmu eftir að atburðirnir áttu sér stað.")
    assert s and s.tree
    s = r.parse_single("Við hittumst örskömmu eftir að atburðirnir áttu sér stað.")
    assert s and s.tree
    # The plain prepositional use must still work
    s = r.parse_single("Við hittumst skömmu eftir fundinn.")
    assert s and s.tree
    # The original full sentence
    s = r.parse_single(
        "„Það var mikilvægt að koma saman svona skömmu eftir að þessir "
        "atburðir áttu sér stað, og fara yfir staðreyndir málsins og hvað "
        "við getum lært af þessu,“ segir Þorbjörg Sigríður Gunnlaugsdóttir "
        "dómsmálaráðherra, um fjarfund ráðherra Schengen ríkjanna sem "
        "haldinn var í morgun."
    )
    assert s and s.tree


def _rel_clause_pp(r, sentence: str) -> str:
    """Parse and return the contents of the first CP-REL in flat form"""
    s = r.parse_single(sentence)
    assert s and s.tree
    flat = s.tree.flat
    assert "CP-REL" in flat
    return flat[flat.index("CP-REL") : flat.index("/CP-REL")]


def test_rel_clause_pp_attachment(r) -> None:
    """A PP that matches the relative clause verb ('sjá um X') must stay
    inside the relative clause instead of escaping to the main clause.
    This used to fail when a shared preposition subtree was scored in
    one verb context and the memoized score reused in another."""
    for sentence in (
        "Það átti sér stað í umdæmi lögreglustöðvar tvö, "
        "sem sér um Hafnarfjörð og Garðabæ.",
        "Slysið varð í umdæmi stöðvarinnar, sem sér um Hafnarfjörð og Garðabæ.",
        "Hún las bókina um konuna, sem sér um Hafnarfjörð.",
    ):
        assert "fs_þf" in _rel_clause_pp(r, sentence), sentence
    # Exact tree for the sentence from greynir.is that exposed the bug
    s = r.parse_single(
        "Það átti sér stað í umdæmi lögreglustöðvar tvö, "
        "sem sér um Hafnarfjörð og Garðabæ."
    )
    assert s and s.tree
    assert (
        s.tree.flat_with_all_variants
        == "S0 S-MAIN IP NP-SUBJ pfn_et_hk_nf_p3 /NP-SUBJ VP VP "
        "so_2_þgf_þf_et_fh_gm_p3_þt /VP NP-IOBJ abfn_þgf /NP-IOBJ "
        "NP-OBJ no_et_kk_þf PP P fs_þgf /P NP no_et_hk_þgf "
        "NP-POSS no_ef_et_kvk to_ft_hk_nf p "
        "CP-REL C stt /C IP VP VP so_0_et_fh_gm_nt_p3 /VP "
        "PP P fs_þf /P NP no_et_kk_þf C st /C no_et_kk_þf /NP /PP "
        "/VP /IP /CP-REL /NP-POSS /NP /PP /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    # The relative clause attaches to the nearest noun (lögreglustöðvar)
    # A preposition that matches the main verb (fresta e-u vegna e-s)
    # must still attach to the verb phrase, not the object noun phrase
    s = r.parse_single("Dómarinn frestaði mótinu vegna veðurs.")
    assert s and s.tree
    assert (
        s.tree.flat
        == "S0 S-MAIN IP NP-SUBJ no_et_nf_kk /NP-SUBJ VP VP so_1_þgf_et_p3 /VP "
        "NP-OBJ no_et_þgf_hk /NP-OBJ PP P fs_ef /P NP no_et_ef_kk /NP /PP "
        "/VP /IP /S-MAIN p /S0"
    )


def test_reflexive_verb_frames(r) -> None:
    """Verb frames in Verbs.conf whose object is a reflexive pronoun
    ('átta |sig /á þgf', 'tryggja sér |þf') used to be dropped entirely,
    leaving verbs such as 'átta' unknown to the parser. They are now
    registered under the pronoun's case, so that 1st and 2nd person
    objects ('áttaði mig') as well as non-reflexive objects in the same
    frame ('tryggði gestunum sigur') parse."""
    for sentence, verb in (
        ("Ég áttaði mig á þessu.", "átta"),
        ("Hann áttaði sig á villu síns vegar.", "átta"),
        ("Við áttuðum okkur ekki á því hvað þetta var erfitt.", "átta"),
        ("Liðið tryggði gestunum sigur.", "tryggja"),
        ("Hún ímyndaði sér þetta.", "ímynda"),
        ("Hún furðaði sig á þessu.", "furða"),
        ("Hann notfærði sér aðstöðuna.", "notfæra"),
        ("Hann faðmaði hana.", "faðma"),
        ("Þau minnka losun.", "minnka"),
        ("Þau trúlofuðu sig árið 2011 og gengu í hjónaband árið 2013.", "trúlofa"),
    ):
        s = r.parse_single(sentence)
        assert s is not None and s.tree is not None, sentence
        assert verb in s.tree.verbs, sentence
    # A verb reading that is only licensed by a reflexive frame
    # ('eiga sér |þf') must not displace a preposition reading
    s = r.parse_single("Eðlisfræðingurinn lést í dag, á pí-deginum.")
    assert s is not None and s.tree is not None
    assert s.tree.verbs == ["láta"]


def test_verb_particle_before_object(r) -> None:
    """A verb particle may precede the object ('bjó til hús',
    'kastaði upp boltanum'); the particle is accepted if Verbs.conf lists
    it for the verb (*til, *upp), and the object is parsed as a direct
    object rather than as the object of a preposition."""
    for sentence, pattern in (
        ("Hann bjó til hús.", "VP so_1_þf_et_p3 /VP ao NP-OBJ no_et_þf_hk /NP-OBJ"),
        ("Hann tók upp bókina.", "VP so_1_þf_et_p3 /VP ao NP-OBJ no_et_þf_kvk /NP-OBJ"),
        ("Hann kastaði upp boltanum.", "VP so_1_þgf_et_p3 /VP ao NP-OBJ no_et_þgf_kk /NP-OBJ"),
        ("Hann skilaði inn skýrslunni.", "VP so_1_þgf_et_p3 /VP ao NP-OBJ no_et_þgf_kvk /NP-OBJ"),
        ("Hann sagði upp störfum.", "VP so_1_þgf_et_p3 /VP ao NP-OBJ no_ft_þgf_hk /NP-OBJ"),
        ("Hún hefur búið til mat.", "VP so_1_þf_sagnb /VP ao NP-OBJ no_et_þf_kk /NP-OBJ"),
        ("Hún ætlar að búa til mat.", "VP so_1_þf_nh /VP ao NP-OBJ no_et_þf_kk /NP-OBJ"),
        ("Hann ætlar að skila inn skýrslunni.", "VP so_1_þgf_nh /VP ao NP-OBJ no_et_þgf_kvk /NP-OBJ"),
        ("Búðu til mat!", "VP so_1_þf_bh /VP ao NP-OBJ no_et_þf_kk /NP-OBJ"),
    ):
        s = r.parse_single(sentence)
        assert s is not None and s.tree is not None, sentence
        assert pattern in s.tree.flat, (sentence, s.tree.flat)
    # Prepositional phrases are still preferred where the verb
    # does not take the particle
    for sentence in (
        "Hann bjó í húsinu.",
        "Hann kastaði upp á þakið.",
        "Hann ætlar að kasta upp á þakið.",
    ):
        s = r.parse_single(sentence)
        assert s is not None and s.tree is not None, sentence
        assert " PP " in s.tree.flat and "NP-OBJ" not in s.tree.flat, (sentence, s.tree.flat)


def test_deterministic_tie_break() -> None:
    """Equally scored families of children are resolved by the position
    of the production in the grammar (first alternative wins) and then
    by the spans of the child nodes, never by the order in which the
    parser happened to complete the derivations."""
    from reynir.reducer import _ReductionScope

    class FakeReducer:
        """Stand-in for ParseForestReducer with no verb or noun context"""

        def get_current_verb(self):
            return None

        def set_current_verb(self, verb):
            pass

        def push_current_verb(self, verb):
            pass

        def pop_current_verb(self):
            pass

        get_current_noun = get_current_verb
        set_current_noun = set_current_verb
        push_current_noun = push_current_verb
        pop_current_noun = pop_current_verb

    class FakeNode:
        is_completed = False
        nonterminal = None
        start = 0
        end = 3

        def __init__(self, start=0, end=3):
            self.start = start
            self.end = end

    class FakeProd:
        priority = 0

        def __init__(self, index):
            self.index = index

    def choose(families):
        """families: list of (prod, children); all scored equally.
        Returns the index of the winning family."""
        reducer = FakeReducer()
        scope = _ReductionScope(reducer, FakeNode())  # type: ignore
        for ix, (prod, children) in enumerate(families):
            scope.start_family(ix, prod, children)  # type: ignore
            for _ in children:
                scope.add_child(ix, {"sc": 1})  # type: ignore
        _, chosen = scope.process(FakeNode())  # type: ignore
        return chosen

    a, b = FakeNode(0, 1), FakeNode(1, 3)
    # The production appearing first in the grammar wins,
    # regardless of family order
    assert choose([(FakeProd(10), [a, b]), (FakeProd(5), [a, b])]) == 1
    assert choose([(FakeProd(5), [a, b]), (FakeProd(10), [a, b])]) == 0
    # Same production: the derivation whose first child spans more wins
    p = FakeProd(7)
    left_heavy = [FakeNode(0, 2), FakeNode(2, 3)]
    right_heavy = [FakeNode(0, 1), FakeNode(1, 3)]
    assert choose([(p, right_heavy), (p, left_heavy)]) == 1
    assert choose([(p, left_heavy), (p, right_heavy)]) == 0
    # A better score still beats a better key
    reducer = FakeReducer()
    scope = _ReductionScope(reducer, FakeNode())  # type: ignore
    scope.start_family(0, FakeProd(5), [a, b])  # type: ignore
    scope.add_child(0, {"sc": 1})  # type: ignore
    scope.start_family(1, FakeProd(10), [a, b])  # type: ignore
    scope.add_child(1, {"sc": 2})  # type: ignore
    assert scope.process(FakeNode())[1] == 1  # type: ignore


def test_locative_i_prefers_dative(r) -> None:
    """When the noun form is the same in accusative and dative, 'í' is
    read as locative (dative) unless a verb frame says otherwise"""
    for sentence in (
        "Áfram óvissa meðan ástandið er svona í Úkraínu.",
        "Regína er sviðsstjóri velferðarsviðs í Reykjavík.",
        "Samkomulagið er í höfn.",
        "Slysið varð í umdæmi lögreglunnar.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert "P fs_þgf /P" in s.tree.flat, sentence
        assert "P fs_þf /P" not in s.tree.flat, sentence
    # Directional readings governed by the verb frame stay accusative
    for sentence in (
        "Chelsea kom í heimsókn.",
        "Hann fór í bæinn.",
        "Hún setti bókina í hillu.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert "P fs_þf /P" in s.tree.flat, sentence
        assert "P fs_þgf /P" not in s.tree.flat, sentence


def test_verb_with_clitic_subject(r) -> None:
    """Interrogative verb forms with a cliticized second person subject
    ('ertu', 'viltu', 'geturðu') parse as verbs with an included subject"""
    for sentence, lemma in (
        ("Ertu búinn?", "vera"),
        ("Viltu koma út að leika?", "vilja"),
        ("Geturðu hjálpað mér?", "geta"),
        ("Veistu hvað klukkan er?", "vita"),
        ("Hefurðu heyrt eitthvað frá íbúunum?", "hafa"),
        ("Ertu duglegur að hreyfa þig?", "vera"),
        ("Hvernig komstu í kynni við vinnuna?", "koma"),
        ("Ferðu á ballið?", "fara"),
        ("Áttu einhverja sögu af vandræðalegu stefnumóti?", "eiga"),
        ("Þá viltu það ekki.", "vilja"),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        flat = s.tree.flat
        assert "NP-SUBJ" not in flat, sentence
        assert "_sp" in flat, sentence
        assert lemma in s.tree.verbs, sentence
    # The clitic form is not an imperative of 'erta'
    s = r.parse_single("Ertu búinn?")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-QUE IP VP VP-AUX so_et_sp /VP-AUX VP so_lhþt_sb_nf_et_kk /VP "
        "/VP /IP p /S-QUE /S0"
    )
    # A regular second person form does not get an implied subject
    s = r.parse_single("Ert búinn?")
    assert s and s.tree is None
    # An explicit subject still parses normally
    s = r.parse_single("Ert þú búinn?")
    assert s and s.tree
    assert "NP-SUBJ pfn_et_nf /NP-SUBJ" in s.tree.flat


def test_article_with_nominalized_adjective(r) -> None:
    """The free article 'hinn/hin/hið' followed by an adjective forms
    a noun phrase on its own ('hið sama', 'hið opinbera', 'hið versta'),
    or an adverbial phrase with certain superlatives ('hið fyrsta')"""
    for sentence, phrase in (
        ("Hið sama á við um starfsfólk deildarinnar.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk /NP-SUBJ"),
        ("Hið rétta er að það kviknaði í bátnum.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk /NP-SUBJ"),
        # 'sama gildir' is disambiguated in Phrases.conf; the adjective
        # reading must survive so that the article can attach to it
        ("Hið sama gildir um fleiri tegundir.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk /NP-SUBJ"),
        ("Hið opinbera greiðir kostnaðinn.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk /NP-SUBJ"),
        ("Björgunarsveitir óttast hið versta.", "NP-OBJ gr_et_þf_hk lo_þf_et_hk /NP-OBJ"),
        ("Eftir útskýringar kom hið sanna í ljós.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk /NP-SUBJ"),
        ("Hann sá hið góða og hið illa.", "gr_et_þf_hk lo_þf_et_hk C st /C gr_et_þf_hk lo_þf_et_hk"),
        ("Verkefnið þarf að leysa hið fyrsta.", "ADVP gr_et_þf_hk lo_vb_et_þf_hk /ADVP"),
        ("Íbúum var gert að yfirgefa heimili sín hið snarasta.", "ADVP gr_et_þf_hk lo_vb_et_þf_hk /ADVP"),
        # The article still attaches to a following noun
        ("Hið nýja hús er stórt.", "NP-SUBJ gr_et_nf_hk lo_nf_et_hk no_et_nf_hk /NP-SUBJ"),
        ("Hann fékk hið fyrsta verkefni.", "NP-OBJ gr_et_þf_hk lo_þf_et_hk no_et_þf_hk /NP-OBJ"),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert phrase in s.tree.flat, (sentence, s.tree.flat)


def test_quoted_question_attribution(r) -> None:
    """A quoted question or exclamation followed directly by an
    attribution ('spyr hann', 'sagði hún', 'bætir hún við') without
    an intervening comma"""
    for sentence, attr in (
        ("„Komst hann ekki í hópinn?“ sagði hann.", "segja"),
        ("„Við erum að falla á tíma!“ skrifar Limbourg.", "skrifa"),
        ("„Áttu mynd?“ spyr sá þriðji.", "spyrja"),
        ("„Er þetta verk dagskrárstjórans?“ spyr hann.", "spyrja"),
        ("„Er það ekki bara flott fyrirsögn?“ svarar Ottó hlæjandi.", "svara"),
        ("„Hvað er það sem Miðflokkurinn er að gera?“ bætir hún við.", "bæta"),
        ("„Er þetta gott?“ sagði Sindri og bætti við: „Þetta er mjög gott.“", "segja"),
        ("„Er þátturinn ekki að verða búinn?“ spurði Þorgerður og hló.", "hlæja"),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        flat = s.tree.flat
        assert flat.startswith("S0 S-QUOTE IP CP-QUOTE "), (sentence, flat)
        assert attr in s.tree.verbs, sentence
    # A proper noun as the attributed source is third person singular
    s = r.parse_single("„Við erum að falla á tíma!“ skrifar Limbourg.")
    assert s and s.tree
    assert "VP so_0_gm_fh_et_p3 /VP sérnafn" in s.tree.flat
    s = r.parse_single("„Þetta er gott,“ segir Limbourg.")
    assert s and s.tree
    assert "VP so_0_gm_fh_et_p3 /VP sérnafn" in s.tree.flat


def test_thess_i_stad(r) -> None:
    """'þess í stað' is a fixed adverbial phrase"""
    for sentence in (
        "Þess í stað fór hann heim.",
        "Hann fór þess í stað í bæinn.",
        "Þess í stað hafi flugfélagið fengið leiguvélar.",
        "Það er ekki rétt, þess í stað er loftinu hleypt úr dekkjunum.",
        "Hann gaf upp ferilinn og fór þess í stað að læra.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert any(
            t.text.lower() == "þess í stað" and t.terminal == "ao"
            for t in s.tree.leaves
        ), sentence


def test_sagdur_hafa(r) -> None:
    """Raising construction: X er sagður/talinn (ekki) hafa gert Y / vera Z"""
    for sentence, verbs in (
        ("Maðurinn er sagður hafa stolið bílnum.", ["vera", "segja", "hafa", "stela"]),
        ("Konan er sögð hafa stolið bílnum.", ["vera", "segja", "hafa", "stela"]),
        ("Mennirnir eru sagðir hafa stolið bílnum.", ["vera", "segja", "hafa", "stela"]),
        ("Maðurinn er talinn hafa stolið bílnum.", ["vera", "telja", "hafa", "stela"]),
        ("Því var hann ekki talinn hafa misnotað aðstöðu sína.", ["vera", "telja", "hafa", "misnota"]),
        ("Hann er sagður vera í haldi lögreglu.", ["vera", "segja", "vera"]),
        ("Hún er sögð hafa verið í haldi lögreglu.", ["vera", "segja", "hafa", "vera"]),
        ("Hann er sagður búa í Reykjavík.", ["vera", "segja", "búa"]),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert s.tree.verbs == verbs, (sentence, s.tree.verbs)
        assert "lhþt" in s.tree.flat, sentence


def test_never_winning_constructions(r) -> None:
    """Constructions that a grammar usage census showed never won a parse,
    because of a dead terminal ('sem:ao' does not exist in BÍN), a missing
    subject in a production, or losing on score"""
    # sem stendur / sem jöfnustu: 'sem' is a conjunction in BÍN, not an adverb
    s = r.parse_single("Sem stendur er hann ekki viðlátinn.")
    assert s and s.tree and "ADVP st VP so_0" in s.tree.flat, s.tree.flat if s.tree else None
    s = r.parse_single("Stuðla skal að sem jöfnustu hlutfalli.")
    assert s and s.tree and "st lo_" in s.tree.flat, s.tree.flat if s.tree else None
    # undir eins: a fixed phrase, not 'undir' + a comparison
    s = r.parse_single("Ég fór undir eins og kannaði málið.")
    assert s and s.tree and "CP-ADV-CMP" not in s.tree.flat, s.tree.flat if s.tree else None
    assert any(t.text.lower() == "undir eins" for t in s.tree.leaves)
    # Nú fer hælisleitendum fækkandi: dative subject after the auxiliary
    s = r.parse_single("Nú fer hælisleitendum fækkandi.")
    assert s and s.tree and "NP-SUBJ no_ft_þgf_kk /NP-SUBJ" in s.tree.flat, (
        s.tree.flat if s.tree else None
    )
    assert "subj_op" not in s.tree.flat
    # Okkur þótti vanta mýkt: 'vanta' is the infinitive, 'mýkt' its object
    s = r.parse_single("Okkur þótti vanta mýkt í rödd hennar.")
    assert s and s.tree and "vanta" in s.tree.verbs, s.tree.flat if s.tree else None
    assert "NP-OBJ no_et_þf_kvk" in s.tree.flat
    # Apposition in the wrong case parses via the error fallback
    s = r.parse_single("Ég ræddi við forsætisráðherra (Sigmundur Davíð) um málið.")
    assert s and s.tree and "person_nf_kk person_nf_kk" in s.tree.flat
    # Constitution, article 68: topicalized object of the infinitive
    # in the 'gera e-m að gera e-ð' construction
    s = r.parse_single("Nauðungarvinnu skal engum gert að leysa af hendi.")
    assert s and s.tree, "constitutional sentence must parse"
    assert "NP-IOBJ fn_et_þgf_kk /NP-IOBJ VP so_gm_sagnb" in s.tree.flat, s.tree.flat
    assert "leysa" in s.tree.verbs


if __name__ == "__main__":
    # When invoked as a main module, do a verbose test
    from reynir import Greynir

    g = Greynir()
    test_parse(g, verbose=True)
    test_properties(g)
    test_long_parse(g, verbose=True)
    try:
        test_consistency(g, verbose=True)
    except Exception as e:
        print(e)
    test_terminals(g)
    test_single(g)
    test_year_range(g)
    test_amounts(g)
    test_complex(g, verbose=True)
    test_attachment(g, verbose=True)
    test_measurements(g)
    test_abbreviations(g)
    try:
        test_nominative(g)
    except Exception as e:
        print(e)
    test_ifd_tag(g)
    test_tree_flat(g, verbose=True)
    test_noun_lemmas(g)
    test_composite_words(g)
    test_foreign_names(g)
    test_vocabulary(g)
    test_adjective_predicates(g)
    test_subj_op(g)
    test_names(g)
    test_prepositions(g)
    test_personally(g)
    test_company(g)
    test_adjectives(g)
    test_all_mine(g)
    try:
        test_kludgy_ordinals()
    except Exception as e:
        print(e)
    test_adjective_dative(g)
    test_ambig_phrases(g)
    test_relative_clause(g)
    try:
        test_neutral_pronoun(g)
    except Exception as e:
        print(e)
    test_foreign(g)
    test_aukafall(g)
    test_impersonal_passive_prep(g)
    test_uninflected_genitive_names(g)
    test_sem_role_relative_clause(g)
    test_oblique_subject_infinitive(g)
    test_postposed_vegna(g)
    test_vegna_not_adjective(g)
    test_pronoun_postposed_adjective(g)
    test_designation_numeral(g)
    test_skommu_eftir_ad(g)
    test_rel_clause_pp_attachment(g)
    test_reflexive_verb_frames(g)
    test_verb_particle_before_object(g)
    test_deterministic_tie_break()
    test_locative_i_prefers_dative(g)
    test_verb_with_clitic_subject(g)
    test_article_with_nominalized_adjective(g)
    test_quoted_question_attribution(g)
    test_thess_i_stad(g)
    test_sagdur_hafa(g)
    test_never_winning_constructions(g)
    g.__class__.cleanup()


def test_genitive_subject_kenna(r):
    """'kenna' as an impersonal verb with a genitive subject:
    'Þar kennir ýmissa grasa'"""
    s = r.parse_single("Í Paradísarskjölunum kennir ýmissa grasa.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP PP P fs_þgf /P NP no_ft_þgf_kvk /NP /PP "
        "VP VP so_subj_op_ef /VP NP-SUBJ lo_ef_ft_hk no_ft_ef_hk /NP-SUBJ /VP "
        "/IP /S-MAIN p /S0"
    )
    assert s.tree.verbs == ["kenna"]
    s = r.parse_single("Þar kennir margra grasa.")
    assert s and s.tree
    assert s.tree.verbs == ["kenna"]
    assert s.tree.S.IP.VP.NP_SUBJ.text == "margra grasa"
    # A genitive subject must not combine with the verb's object frames
    # ('kenna e-ð', 'gæta e-s')
    s = r.parse_single("Í bókinni kennir Páls grös.")
    assert s.tree is None
    s = r.parse_single("Í bókinni gætir Páls misskilning.")
    assert s.tree is None
    s = r.parse_single("Misskilnings gætir í bókinni.")
    assert s and s.tree
    assert s.tree.verbs == ["gæta"]
    # Wrong case or number on the subject
    s = r.parse_single("Í bókinni kennir ýmsum grösum.")
    assert s.tree is None
    s = r.parse_single("Í bókinni kenna ýmissa grasa.")
    assert s.tree is None
    # Ordinary transitive uses of 'kenna' must be unaffected
    s = r.parse_single("Hann kenndi mér íslensku.")
    assert s and s.tree
    assert s.tree.verbs == ["kenna"]
    assert s.tree.S.IP.NP_SUBJ.text == "Hann"


def test_er_að_finna(r):
    """The 'X_þf er að finna' construction with a fronted adverbial,
    prepositional phrase or expletive subject instead of the object"""
    s = r.parse_single(
        "Þar af leiðandi er tiltölulega fáa Íslendinga að finna í skjölunum."
    )
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP ADVP ao ao ao /ADVP VP so_0_gm_fh_p3_et /VP "
        "NP-OBJ eo lo_þf_ft_kk no_ft_þf_kk /NP-OBJ TO nhm /TO "
        "VP so_0_gm_nh /VP PP P fs_þgf /P NP no_ft_þgf_kvk /NP /PP "
        "/IP /S-MAIN p /S0"
    )
    assert s.tree.S.IP.NP_OBJ.text == "tiltölulega fáa Íslendinga"
    s = r.parse_single("Í skjölunum er marga Íslendinga að finna.")
    assert s and s.tree
    assert s.tree.S.IP.NP_OBJ.text == "marga Íslendinga"
    s = r.parse_single("Það er fáa Íslendinga að finna í skjölunum.")
    assert s and s.tree
    assert s.tree.S.IP.NP_ES is not None
    assert s.tree.S.IP.NP_OBJ.text == "fáa Íslendinga"
    # The original object-first order must still work
    s = r.parse_single("Nöfn ráðherra var ekki að finna í Panamaskjölunum.")
    assert s and s.tree
    assert s.tree.S.IP.NP_OBJ.text == "Nöfn ráðherra"


def test_infinitive_list_shared_object(r):
    """Comma-separated lists of infinitives sharing a single object,
    both after 'til að'/'að' and directly after a modal verb"""
    s = r.parse_single(
        "Lesskilningur er skilgreindur sem hæfni til að skilja, nota, meta, "
        "ígrunda og ástunda lestur texta í þeim tilgangi að ná markmiðum, "
        "þroska þekkingu og hæfileika og taka þátt í samfélaginu."
    )
    assert s and s.tree
    inf = s.tree.S.IP.CP_ADV_CMP.NP.PP.IP_INF
    assert inf.VP.NP_OBJ.text == "lestur texta"
    assert [c.text for c in inf.VP.children if c.tag == "VP"] == [
        "skilja",
        "nota",
        "meta",
        "ígrunda",
        "ástunda",
    ]
    s = r.parse_single("Hann ætlar að skilja, nota og meta texta.")
    assert s and s.tree
    assert s.tree.S.IP.VP.IP_INF.VP.NP_OBJ.text == "texta"
    # Directly after a modal verb
    s = r.parse_single("Hann vill lesa, skrifa og reikna.")
    assert s and s.tree
    assert s.tree.verbs == ["vilja", "lesa", "skrifa", "reikna"]
    s = r.parse_single("Hann vill skilja, nota, meta, ígrunda og ástunda lestur texta.")
    assert s and s.tree
    assert s.tree.S.IP.VP.NP_OBJ.text == "lestur texta"
    assert s.tree.verbs == ["vilja", "skilja", "nota", "meta", "ígrunda", "ástunda"]
    # A comma list must be closed by a conjunction
    s = r.parse_single("Hann ætlar að skilja, nota, meta texta.")
    assert s.tree is None
    s = r.parse_single("Hann vill lesa, skrifa.")
    assert s.tree is None


def test_til_stendur_relative(r):
    """Relative clauses with the object of an infinitive gapped after
    impersonal 'til stendur'/'stendur til': 'kerfi sem til stendur að innleiða'"""
    s = r.parse_single(
        "Menntamálaráðuneytið hyggst ekki fresta innleiðingu nýs einkunnakerfis "
        "sem til stendur að innleiða á næsta ári."
    )
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ no_et_nf_hk /NP-SUBJ VP VP so_mm_et_p3 /VP "
        "ADVP ao /ADVP VP so_1_þgf_nh /VP NP-OBJ no_et_þgf_kvk "
        "NP-POSS lo_ef_et_hk no_et_ef_hk CP-REL C stt /C ao "
        "VP so_0_gm_p3_et /VP TO nhm /TO VP so_1_þf_nh /VP "
        "ADVP-DATE-REL P fs_þgf /P lo_evb_þgf_et_hk no_hk_þgf_et /ADVP-DATE-REL "
        "/CP-REL /NP-POSS /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    rel = s.tree.S.IP.VP.NP_OBJ.NP_POSS.CP_REL
    assert rel.text == "sem til stendur að innleiða á næsta ári"
    assert s.tree.verbs == ["hyggja", "fresta", "standa", "innleiða"]
    # 'stendur til', with and without expletive 'það'
    s = r.parse_single(
        "Ráðuneytið frestar innleiðingu kerfis sem stendur til að innleiða í haust."
    )
    assert s and s.tree
    assert s.tree.S.IP.VP.NP_OBJ.NP_POSS.CP_REL.text == (
        "sem stendur til að innleiða í haust"
    )
    # With 'það', as in main clauses, 'það' is the subject of 'standa'
    s = r.parse_single("Ráðuneytið kynnir kerfið sem það stendur til að innleiða.")
    assert s and s.tree
    assert s.tree.S.IP.VP.NP_OBJ.CP_REL.IP.NP_SUBJ.text == "það"
    s = r.parse_single("Kerfið sem til stóð ekki að innleiða er gott.")
    assert s and s.tree
    assert s.tree.S.IP.NP_SUBJ.CP_REL.text == "sem til stóð ekki að innleiða"
    # Main-clause 'til stendur' with an overt object is unaffected
    s = r.parse_single("Til stendur að innleiða kerfið á næsta ári.")
    assert s and s.tree
    assert s.tree.S.IP.IP_INF.VP.NP_OBJ.text == "kerfið"


def test_gapped_infinitive_object_relative(r):
    """Relative clauses with a subject, a verb taking an infinitive and the
    infinitive's object gapped: 'kerfið sem við ætlum að innleiða'"""
    s = r.parse_single("Ráðuneytið frestar kerfinu sem við ætlum að innleiða.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ no_et_nf_hk /NP-SUBJ VP VP so_1_þgf_et_p3 /VP "
        "NP-OBJ no_et_þgf_hk CP-REL C stt /C IP NP-SUBJ pfn_ft_nf /NP-SUBJ "
        "VP VP so_0_ft_p1 /VP TO nhm /TO VP so_1_þf_nh /VP /VP /IP /CP-REL "
        "/NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    # The gap's case (þgf for 'hjálpa') is independent of the antecedent's (nf)
    s = r.parse_single("Mennirnir sem við reyndum að hjálpa eru farnir.")
    assert s and s.tree
    rel = s.tree.S.IP.NP_SUBJ.CP_REL
    assert rel.IP.NP_SUBJ.text == "við"
    assert s.tree.verbs == ["reyna", "hjálpa", "vera", "fara"]
    # 'þurfa/eiga/verða að', bare-infinitive modals and perfect tense
    for sent, subj in (
        ("Kerfið sem við þurfum að innleiða er dýrt.", "við"),
        ("Hún las bókina sem kennarinn átti að lesa.", "kennarinn"),
        ("Ráðuneytið kynnir kerfið sem ráðherrann vill ekki innleiða.", "ráðherrann"),
        ("Ráðuneytið kynnir kerfið sem við munum innleiða í haust.", "við"),
        ("Hún las bókina sem kennarinn hafði ákveðið að lesa.", "kennarinn"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert s.tree.first_match("CP-REL").IP.NP_SUBJ.text == subj, sent
    # A noun phrase that can be nf or þf is read as the subject of the
    # relative clause, not as a fronted object with a gapped subject
    s = r.parse_single(
        "Ráðuneytið frestar innleiðingu kerfis sem ráðherrann hyggst innleiða."
    )
    assert s and s.tree
    rel = s.tree.S.IP.VP.NP_OBJ.NP_POSS.CP_REL
    assert rel.IP.NP_SUBJ.text == "ráðherrann"
    # Subject gaps and fronted objects are unaffected
    s = r.parse_single("Maðurinn sem ætlar að innleiða kerfið er ráðherra.")
    assert s and s.tree
    assert s.tree.S.IP.NP_SUBJ.CP_REL.IP.VP.IP_INF.VP.NP_OBJ.text == "kerfið"
    s = r.parse_single("Þann auð munum við ekki nýta.")
    assert s and s.tree
    assert s.tree.S.IP.NP_OBJ.text == "Þann auð"


def test_inverted_dative_subject_adjective(r):
    """A dative subject with an adjective and an infinitive or 'að' clause,
    after the verb when something else is fronted:
    '[Þar sem ...] var nefndinni óheimilt að taka málið fyrir'"""
    s = r.parse_single(
        "Þar sem kvartandi hefði ekki haft aðild var úrskurðarnefndinni "
        "óheimilt að taka málið til efnismeðferðar."
    )
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP CP-ADV-CAUSE C ao st /C IP NP-SUBJ no_et_nf_kk /NP-SUBJ "
        "VP VP-AUX so_et_p3 /VP-AUX ADVP ao /ADVP VP so_1_þf_sagnb /VP "
        "NP-OBJ no_et_þf_kvk /NP-OBJ /VP /IP /CP-ADV-CAUSE "
        "VP VP so_et_p3 /VP NP-SUBJ no_et_þgf_kvk /NP-SUBJ "
        "NP-PRD lo_nf_et_hk_sb /NP-PRD IP-INF TO nhm /TO VP VP so_1_þf_nh /VP "
        "NP-OBJ no_et_þf_hk /NP-OBJ PP P fs_ef /P NP no_et_ef_kvk /NP /PP "
        "/VP /IP-INF /VP /IP /S-MAIN p /S0"
    )
    assert s.tree.S.IP.VP.NP_SUBJ.text == "úrskurðarnefndinni"
    # Fronted adverb or prepositional phrase
    for sent, subj in (
        ("Vegna þessa var nefndinni óheimilt að taka málið til meðferðar.", "nefndinni"),
        ("Þá var Jóni frjálst að fara.", "Jóni"),
        ("Samkvæmt lögunum er forseta óheimilt að hafa önnur störf.", "forseta"),
        ("Í gær var mér ljóst að málið var tapað.", "mér"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert s.tree.S.IP.VP.NP_SUBJ.text == subj, sent
        assert s.tree.S.IP.VP.NP_PRD.tag == "NP-PRD", sent
    # The dative-first order and nominative inversion are unaffected
    s = r.parse_single("Nefndinni var óheimilt að taka málið til meðferðar.")
    assert s and s.tree
    assert s.tree.S.IP.IP.NP_SUBJ.text == "Nefndinni"
    s = r.parse_single("Þar sem hann fór var veðrið gott.")
    assert s and s.tree
    assert s.tree.S.IP.VP.NP_SUBJ.text == "veðrið"


def test_andi_agent_nouns(r):
    """Agent nouns in -andi ('kvartandi', 'kærandi') whose nominative singular
    coincides with a present participle: the noun reading should win as subject,
    while genuine participle uses keep the verb reading"""
    s = r.parse_single("Kvartandi hefði ekki haft aðild.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ no_et_nf_kk /NP-SUBJ VP VP-AUX so_et_p3 /VP-AUX "
        "ADVP ao /ADVP VP so_1_þf_sagnb /VP NP-OBJ no_et_þf_kvk /NP-OBJ /VP "
        "/IP /S-MAIN p /S0"
    )
    for w in (
        "Kærandi", "Ákærandi", "Kaupandi", "Seljandi", "Stefnandi", "Áfrýjandi",
        "Beiðandi", "Greiðandi", "Framleiðandi", "Umbjóðandi",
    ):
        s = r.parse_single(f"{w} kvartaði yfir niðurstöðunni.")
        assert s and s.tree, w
        assert s.tree.S.IP.NP_SUBJ.text == w, w
    s = r.parse_single("Nefndin taldi að kærandi hefði ekki aðild.")
    assert s and s.tree
    assert s.tree.S.IP.VP.CP_THT_OBJ.IP.NP_SUBJ.text == "kærandi"
    # 'hafði' is the verb 'hafa', not the weak form of the adjective 'hafður'
    s = r.parse_single(
        "Þar sem kvartandinn hafði ekki aðild var nefndinni óheimilt "
        "að taka málið til meðferðar."
    )
    assert s and s.tree
    assert s.tree.S.IP.CP_ADV_CAUSE.IP.NP_SUBJ.text == "kvartandinn"
    assert s.tree.S.IP.VP.NP_SUBJ.text == "nefndinni"
    # Genuine present participles
    s = r.parse_single("Hann sat þar kvartandi yfir veðrinu.")
    assert s and s.tree
    assert "so_0_lh_nt" in s.tree.flat
    s = r.parse_single("Greiðandi farþegar fá afslátt.")
    assert s and s.tree
    assert s.tree.S.IP.NP_SUBJ.text == "Greiðandi farþegar"
    # The participle reading of a lone sentence-initial -andi noun must lose
    # also when 'hafa' can be read intransitively with a following subject
    for w in ("Eigandi", "Nemandi", "Lesandi", "Gerandi", "Þolandi", "Notandi"):
        s = r.parse_single(f"{w} hefur samband við blaðið.")
        assert s and s.tree, w
        assert s.tree.S.IP.NP_SUBJ.text == w, w
    # 'gerandi' and 'þolandi' are far more common as nouns than adjectives
    s = r.parse_single("Hann var þolandi í málinu.")
    assert s and s.tree
    assert "NP-PRD no_et_nf_kk" in s.tree.flat
    s = r.parse_single("Maðurinn var gerandi.")
    assert s and s.tree
    assert "NP-PRD no_et_nf_kk" in s.tree.flat
    # ... and 'þolandi' is masculine, not the rare feminine noun
    s = r.parse_single("Nefndin taldi að þolandi hefði ekki aðild.")
    assert s and s.tree
    assert s.tree.S.IP.VP.CP_THT_OBJ.IP.NP_SUBJ.text == "þolandi"
    # Other -andi nouns keep their predicative adjective reading
    s = r.parse_single("Þetta er ekki lesandi.")
    assert s and s.tree
    assert "lo_sb_nf_et_hk" in s.tree.flat
    s = r.parse_single("Hann var varla mælandi.")
    assert s and s.tree
    assert "NP-PRD no_et_nf_kk" not in s.tree.flat


def test_gapped_object_relative(r):
    """Relative clauses with a subject and a gapped verb object:
    'bókin sem hann skrifaði', not 'hann' as a fronted object"""
    s = r.parse_single("Hún las bókina sem hann skrifaði.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "NP-OBJ no_et_þf_kvk CP-REL C stt /C IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ "
        "VP so_1_þf_et_p3 /VP /IP /CP-REL /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    for sent, subj, verb in (
        ("Ráðuneytið kynnir kerfið sem við innleiðum.", "við", "so_1_þf"),
        ("Ráðuneytið frestar kerfinu sem ráðuneytið innleiddi í fyrra.",
         "ráðuneytið", "so_1_þf"),
        ("Hún las bókina sem hann hafði skrifað í fyrra.", "hann", "so_1_þf_sagnb"),
        ("Konan hjálpaði manninum sem lögreglan leitaði.", "lögreglan", "so_1_ef"),
        ("Bókin sem ég keypti í gær er góð.", "ég", "so_1_þf"),
        ("Bókin sem hann gaf út í fyrra er góð.", "hann", "so_1_þf"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        rel = s.tree.first_match("CP-REL")
        assert rel.IP.NP_SUBJ.text == subj, sent
        assert verb in rel.flat, sent
    # The infinitive stays inside the relative clause
    s = r.parse_single("Ég gleymdi bókinni sem ég ætlaði að lesa.")
    assert s and s.tree
    assert s.tree.first_match("CP-REL").text == "sem ég ætlaði að lesa"
    s = r.parse_single("Ég gleymdi bókinni sem ég var að lesa.")
    assert s and s.tree
    assert s.tree.first_match("CP-REL").text == "sem ég var að lesa"
    # Subject gaps are unaffected
    s = r.parse_single("Maðurinn sem sá konuna kom heim.")
    assert s and s.tree
    assert s.tree.S.IP.NP_SUBJ.CP_REL.IP.VP.NP_OBJ.text == "konuna"


def test_stranded_preposition_relative(r):
    """Relative clauses where the gap is the object of a preposition,
    which is left stranded as an adverb: 'málið sem nefndin fjallaði um'"""
    s = r.parse_single("Maðurinn sem hún talaði við er læknir.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ no_et_nf_kk CP-REL C stt /C IP NP-SUBJ "
        "pfn_kvk_et_nf /NP-SUBJ VP VP so_0_et_p3 /VP ADVP ao /ADVP /VP /IP "
        "/CP-REL /NP-SUBJ VP VP so_1_nf_et_p3 /VP NP-PRD no_et_nf_kk /NP-PRD "
        "/VP /IP /S-MAIN p /S0"
    )
    for sent, subj, prep in (
        ("Húsið sem hann bjó í var gamalt.", "hann", "í"),
        ("Málið sem nefndin fjallaði um er flókið.", "nefndin", "um"),
        ("Málið sem nefndin hefur fjallað um er flókið.", "nefndin", "um"),
        ("Málið sem nefndin mun fjalla um er flókið.", "nefndin", "um"),
        ("Málið sem við ætlum að fjalla um er flókið.", "við", "um"),
        ("Málið sem nefndin þarf að fjalla um er flókið.", "nefndin", "um"),
        ("Markmiðið sem við stefnum að er skýrt.", "við", "að"),
        ("Myndin sem við horfðum á var löng.", "við", "á"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        rel = s.tree.first_match("CP-REL")
        assert rel.IP.NP_SUBJ.text == subj, sent
        assert rel.flat.endswith(" ADVP ao /ADVP /VP /IP /CP-REL"), sent
        assert rel.text.endswith(" " + prep), sent
    # With an object before the stranded preposition
    s = r.parse_single("Þetta er staðurinn sem ég sagði þér frá.")
    assert s and s.tree
    rel = s.tree.first_match("CP-REL")
    assert rel.IP.VP.NP_OBJ.text == "þér"
    # Impersonal passive, in both word orders
    for sent in (
        "Lausnin sem kallað var eftir kom ekki.",
        "Lausnin sem var kallað eftir kom ekki.",
        "Þetta eru lausnirnar sem hefur verið kallað eftir.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        rel = s.tree.first_match("CP-REL")
        assert rel.flat.endswith(" ADVP ao /ADVP /IP /CP-REL"), sent
        assert "NP-SUBJ" not in rel.flat, sent


def test_stada_noun_not_adjective(r):
    """The forms 'staða' and 'stöðu' are the noun 'staða' (position, state),
    not the rare adjective 'staður' (said of a horse that refuses to move),
    also when followed by a noun that could agree with the adjective:
    'stöðu mála' is a noun with a genitive, not an adjective with the
    accusative plural of 'máli'"""
    for sent, genitive in (
        ("Ég mun upplýsa hann um stöðu mála í viðræðunum.", "no_ft_ef_hk"),
        ("Hann spurði um stöðu mála.", "no_ft_ef_hk"),
        ("Þeir ræddu stöðu mála á fundinum.", "no_ft_ef_hk"),
        ("Staða mála er góð.", "no_ft_ef_hk"),
        ("Hann sótti um stöðu forstjóra.", "no_et_ef_kk"),
        ("Ríkið þarf að styrkja stöðu bandarískra framleiðenda.", "lo_ef_ft_kk"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        leaves = list(s.tree.leaves)
        ix = next(i for i, leaf in enumerate(leaves) if leaf.lemma == "staða")
        # The noun 'staða' in the singular, followed by a genitive
        assert leaves[ix].terminal.startswith("no_et_"), sent
        assert leaves[ix].terminal.endswith("_kvk"), sent
        assert leaves[ix + 1].terminal == genitive, sent
    # The adjective is still available where the noun does not fit
    s = r.parse_single("Hesturinn er staður.")
    assert s and s.tree
    assert [leaf.terminal for leaf in s.tree.leaves][2] == "lo_sb_nf_et_kk"


def test_reflexive_agreement(r):
    """'sjálfur' with a reflexive pronoun ('sjálfa sig', 'sjálfum sér') agrees
    in number and gender with the subject of its verb. Several forms of
    'sjálfur' are ambiguous ('sjálfa' is both feminine singular and
    masculine plural), so the subject has to decide"""
    for sent, variants in (
        # Direct object
        ("Hún skammaði sjálfa sig.", "et_þf_kvk"),
        ("Þeir skömmuðu sjálfa sig.", "ft_þf_kk"),
        ("Hann treystir sjálfum sér.", "et_þgf_kk"),
        ("Þær treysta sjálfum sér.", "ft_þgf_kvk"),
        ("Þau treysta sjálfum sér.", "ft_þgf_hk"),
        ("Þær nutu sjálfra sín.", "ft_ef_kvk"),
        # Perfect and infinitive
        ("Hún hefur skammað sjálfa sig.", "et_þf_kvk"),
        ("Þeir hafa skammað sjálfa sig.", "ft_þf_kk"),
        ("Hún vill ekki skamma sjálfa sig.", "et_þf_kvk"),
        # Subject after the verb, and in a relative clause
        ("Í gær skammaði hún sjálfa sig.", "et_þf_kvk"),
        ("Skammaði hún sjálfa sig?", "et_þf_kvk"),
        ("Konan sem skammaði sjálfa sig fór heim.", "et_þf_kvk"),
        ("Mennirnir sem skömmuðu sjálfa sig fóru heim.", "ft_þf_kk"),
        # Indirect object
        ("Þeir gáfu sjálfum sér gjöf.", "ft_þgf_kk"),
        ("Börnin gáfu sjálfum sér gjöf.", "ft_þgf_hk"),
        # Prepositional phrase following the verb
        ("Hún talaði við sjálfa sig.", "et_þf_kvk"),
        ("Þeir töluðu við sjálfa sig.", "ft_þf_kk"),
        ("Hún hugsar bara um sjálfa sig.", "et_þf_kvk"),
        ("Þeir hlógu að sjálfum sér.", "ft_þgf_kk"),
        ("Hún er ánægð með sjálfa sig.", "et_þf_kvk"),
        # Second clause of a sentence, with a subject of its own
        (
            "Hann meiddi sig illa og hún skammaði sjálfa sig fyrir það.",
            "et_þf_kvk",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        leaves = list(s.tree.leaves)
        ix = next(i for i, leaf in enumerate(leaves) if leaf.lemma == "sjálfur")
        assert leaves[ix].terminal == "fn_" + variants, sent
        assert leaves[ix + 1].tcat == "abfn", sent
    # The agreeing reading has the same shape as any other object
    # or prepositional phrase
    s = r.parse_single("Hún skammaði sjálfa sig.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "NP-OBJ fn_et_þf_kvk abfn_þf_et_kvk /NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hún talaði við sjálfa sig.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_0_et_p3 /VP "
        "PP P fs_þf /P NP fn_et_þf_kvk abfn_þf_et_kvk /NP /PP /VP /IP /S-MAIN p /S0"
    )


def test_reciprocal(r):
    """The reciprocal 'hvor/hver ... annar': 'hvor' agrees with the subject,
    'annar' has the case that the verb or the preposition governs, and a
    preposition stands between them"""

    def nonterminals(node, names):
        if node is None:
            return names
        if node.nonterminal is not None and not node.is_interior:
            names.add(node.nonterminal.name.split("_")[0])
        for ch in node.enum_child_nodes():
            nonterminals(ch, names)
        return names

    # Object of the verb: 'hvor' in the nominative, 'annar' in the case
    # of the object; both in one noun phrase
    for sent, obj in (
        ("Jón og Gunnar hjálpuðu hvor öðrum með verkefnið.", "fn_nf_et_kk fn_þgf_et_kk"),
        ("Anna og Sigga sakna hvor annarrar.", "fn_nf_et_kvk fn_ef_et_kvk"),
        ("Vinirnir tveir treysta hvor öðrum.", "fn_nf_et_kk fn_þgf_et_kk"),
        # 'hver' is not the noun (a hot spring)
        ("Þeir hjálpuðu hver öðrum.", "fn_nf_et_kk fn_þgf_et_kk"),
        # 'hvort' is not the conjunction
        ("Þau elska hvort annað.", "fn_nf_et_hk fn_þf_et_hk"),
        ("Þær elska hvor aðra.", "fn_nf_et_kvk fn_þf_et_kvk"),
        # Plural, of groups
        ("Hóparnir hjálpuðu hvorir öðrum.", "fn_nf_ft_kk fn_þgf_ft_kk"),
        ("Þau hafa alltaf hjálpað hvort öðru.", "fn_nf_et_hk fn_þgf_et_hk"),
        ("Þau ætla að hjálpa hvort öðru.", "fn_nf_et_hk fn_þgf_et_hk"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert f"NP-OBJ {obj} /NP-OBJ" in s.tree.flat, (sent, s.tree.flat)
    # Indirect object and possessive
    s = r.parse_single("Gestir sýndu hver öðrum virðingu.")
    assert s and s.tree
    assert "NP-IOBJ fn_nf_et_kk fn_þgf_et_kk /NP-IOBJ NP-OBJ" in s.tree.flat
    s = r.parse_single("Þeir lásu bækur hvor annars.")
    assert s and s.tree
    assert "NP-POSS fn_nf_et_kk fn_ef_et_kk /NP-POSS" in s.tree.flat
    # With a preposition between them: 'hvor' is a noun phrase of its own,
    # beside the prepositional phrase
    for sent, pp in (
        (
            "Tvíburarnir töluðu hvor við annan allt kvöldið.",
            "NP fn_nf_et_kk /NP PP P fs_þf /P NP fn_þf_et_kk /NP /PP",
        ),
        (
            "Systurnar tvær horfðu hvor á aðra og hlógu.",
            "NP fn_nf_et_kvk /NP PP P fs_þf /P NP fn_þf_et_kvk /NP /PP",
        ),
        (
            "Liðin kepptu hvort á móti öðru.",
            "NP fn_nf_et_hk /NP PP ao P fs_þgf /P NP fn_þgf_et_hk /NP /PP",
        ),
        (
            "Þeir lágu hver um annan þveran.",
            "NP fn_nf_et_kk /NP PP P fs_þf /P NP fn_þf_et_kk lo_þf_et_kk /NP /PP",
        ),
        # 'hvor' agreeing with an object, or with a subject in the dative
        (
            "Ég kynnti mennina hvorn fyrir öðrum.",
            "NP fn_þf_et_kk /NP PP P fs_þgf /P NP fn_þgf_et_kk /NP /PP",
        ),
        (
            "Þeim líkar vel hvorum við annan.",
            "NP fn_þgf_et_kk /NP PP P fs_þf /P NP fn_þf_et_kk /NP /PP",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert pp in s.tree.flat, (sent, s.tree.flat)
        assert "FsGagnkvæmt" in nonterminals(s.deep_tree, set()), sent
    # The common non-standard forms parse as reciprocals too, with error
    # nonterminals that GreynirCorrect annotates: 'hvor' in the case of
    # 'annar', and the preposition in front
    for sent, nt in (
        ("Jón og Gunnar hjálpuðu hvorum öðrum með verkefnið.", "AðvörunGagnkvæmt"),
        ("Anna og Sigga sakna hvorrar annarrar.", "AðvörunGagnkvæmt"),
        ("Þeir þekkja hvorn annan vel.", "AðvörunGagnkvæmt"),
        ("Tvíburarnir töluðu við hvorn annan allt kvöldið.", "AðvörunGagnkvæmtFs"),
        ("Systurnar tvær horfðu á hvora aðra og hlógu.", "AðvörunGagnkvæmtFs"),
        ("Þau töluðu við hvort annað.", "AðvörunGagnkvæmtFs"),
        ("Þeir kepptu á móti hvor öðrum.", "AðvörunGagnkvæmtFs"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert nt in nonterminals(s.deep_tree, set()), (sent, s.tree.flat)
    s = r.parse_single("Tvíburarnir töluðu við hvorn annan allt kvöldið.")
    assert s and s.tree
    assert "PP P fs_þf /P NP fn_et_kk fn_þf_et_kk /NP /PP" in s.tree.flat
    # A verb particle is not taken for a preposition
    s = r.parse_single("Menn eru tilbúnir að bakka upp hvern annan.")
    assert s and s.tree
    assert "ao NP-OBJ fn_þf_et_kk fn_þf_et_kk /NP-OBJ" in s.tree.flat, s.tree.flat
    # Not reciprocals: 'annar hvor' in the opposite order, questions
    for sent, flat in (
        ("Annar hvor þeirra kom.", "NP-SUBJ fn_et_nf_kk fn_et_nf_kk NP-POSS"),
        ("Hann kemur annan hvern dag.", "NP-OBJ fn_et_þf_kk fn_et_þf_kk no_et_þf_kk"),
        ("Hvor ykkar kom?", "S-QUE NP fn_et_nf_kk NP pfn_ft_ef /NP /NP"),
        ("Ég veit ekki hvor kom.", "CP-QUE-OBJ"),
        # 'hver annar' is 'who else', 'what else' at the start of a question
        ("Hver annar gæti gert þetta?", "S-QUE NP fn_et_nf_kk fn_et_nf_kk /NP IP"),
        ("Hvað annað gat hann gert?", "S-QUE NP fn_et_nf_hk fn_et_nf_hk /NP IP"),
        ("Hverjum öðrum sagðir þú frá?", "S-QUE NP fn_et_þgf_kk fn_et_þgf_kk /NP"),
        ("Við hverju öðru var að búast?", "S-QUE PP P fs_þgf /P NP fn_et_þgf_hk"),
        ("Við hvern annan talaðir þú?", "S-QUE PP P fs_þf /P NP fn_et_þf_kk"),
        ("Um hvað annað ættum við að tala?", "S-QUE PP P fs_þf /P NP fn_et_þf_hk"),
        (
            "Hann spurði hvern annan hún hefði hitt.",
            "CP-QUE-OBJ NP fn_et_þf_kk fn_et_þf_kk /NP IP",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert flat in s.tree.flat, (sent, s.tree.flat)
        assert not {
            "NlGagnkvæmt",
            "FsGagnkvæmt",
            "AðvörunGagnkvæmt",
            "AðvörunGagnkvæmtFs",
        } & nonterminals(s.deep_tree, set()), sent
    # Before an adjective, the reciprocal is its argument, not an object
    # of the verb
    for sent, flat in (
        (
            "Myndirnar eru hver annarri fallegri.",
            "VP-AUX so_ft_p3 /VP-AUX NP-PRD fn_nf_et_kvk fn_þgf_et_kvk lo_mst_nf_ft_kvk",
        ),
        (
            "Þeir eru hvor öðrum líkir.",
            "NP-PRD NP-ADP fn_nf_et_kk fn_þgf_et_kk /NP-ADP lo_sb_nf_sþgf_ft_kk /NP-PRD",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert flat in s.tree.flat, (sent, s.tree.flat)
        assert "NlGagnkvæmt" in nonterminals(s.deep_tree, set()), sent


def test_noun_phrase_and_question_clause_after_um(r):
    """The preposition 'um' can govern a noun phrase and a question clause
    joined by a conjunction: 'upplýsingar um líðan mannsins eða hvort
    einhver hefði verið handtekinn'. This is one prepositional phrase;
    without the rule FsUmNlOgSpurn, the conjunction could only begin a new
    main clause that had the question clause as its subject, and the
    sentence did not parse unless a verb happened to follow."""
    s = r.parse_single(
        "Ekki höfðu borist frekari upplýsingar um líðan mannsins eftir komuna "
        "á sjúkrahús eða hvort einhver hefði verið handtekinn vegna árásarinnar."
    )
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP ADVP ao /ADVP VP VP-AUX so_ft_p3 /VP-AUX VP so_sagnb /VP "
        "NP-SUBJ lo_nf_ft_kvk no_ft_nf_kvk PP P fs_þf /P NP no_et_þf_kvk NP-POSS "
        "no_et_ef_kk PP P fs_þf /P NP no_et_þf_kvk PP P fs_þf /P NP no_et_þf_hk "
        "/NP /PP /NP /PP /NP-POSS /NP C st /C CP-QUE C st /C IP NP-SUBJ "
        "fn_et_nf_kk /NP-SUBJ VP VP-AUX VP so_et_p3 /VP VP so_sagnb /VP /VP-AUX "
        "VP so_lhþt_sb_nf_et_kk /VP PP P fs_ef /P NP no_et_ef_kvk /NP /PP /VP "
        "/IP /CP-QUE /PP /NP-SUBJ /VP /IP /S-MAIN p /S0"
    )
    # The same reading is preferred where the two-main-clause reading
    # is also available ('hvenær varan' as a subject, 'hvort Ísland'
    # as 'which Iceland')
    pp = "PP P fs_þf /P NP no_et_þf_hk /NP C st /C CP-QUE "
    s = r.parse_single("Hún spurði um verðið og hvenær varan kæmi.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_0_et_p3 /VP "
        + pp
        + "ADVP ao /ADVP IP NP-SUBJ no_et_nf_kvk /NP-SUBJ VP so_0_et_p3 /VP "
        "/IP /CP-QUE /PP /VP /IP /S-MAIN p /S0"
    )
    for sent in (
        "Engar upplýsingar bárust um líðan mannsins og hvort einhver hefði "
        "verið handtekinn.",
        "Upplýsingar um líðan mannsins eða hvort einhver hefði verið "
        "handtekinn höfðu ekki borist.",
        "Þau deildu um verðið og hver ætti að borga.",
        "Hún talaði um bókina, og hvers vegna hún skrifaði hana.",
        "Mikil umræða hefur verið um óvissu í efnahagsmálum og hvort Ísland "
        "sé orðið of dýrt fyrir ferðamenn.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count("S-MAIN") == 2, sent  # One main clause: S-MAIN, /S-MAIN
        assert "/NP C st /C CP-QUE " in flat or "/NP p C st /C CP-QUE " in flat, sent
        assert "CP-QUE-SUBJ" not in flat, sent
    # A lone question phrase after the conjunction is not drawn into
    # the prepositional phrase: it is a question of its own
    for sent in (
        "Þeir hugsa bara um sinn eigin hag, eða hvað?",
        "Hvers konar sögur segjum við um mold og af hverju?",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert "CP-QUE" not in s.tree.flat, sent
        assert "S-QUE" in s.tree.flat, sent
    # A question clause that is the subject of a second main clause
    s = r.parse_single(
        "Þeir töluðu um veðrið og hver þeirra var bestur kom í ljós síðar."
    )
    assert s and s.tree
    assert "/S-MAIN C st /C S-MAIN IP CP-QUE-SUBJ" in s.tree.flat
    # Other objects of 'um' are as before
    s = r.parse_single("Hún spurði um verðið og gæðin.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_0_et_p3 /VP PP P "
        "fs_þf /P NP no_et_þf_hk C st /C no_ft_þf_hk /NP /PP /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "Ekki höfðu borist upplýsingar um hvort einhver hefði verið handtekinn."
    )
    assert s and s.tree
    assert "PP P fs_þf /P CP-QUE C st /C IP " in s.tree.flat


def test_noun_phrase_and_question_clause(r):
    """A noun phrase and a question clause can also be joined as the
    objects of a verb, and after other prepositions than 'um'"""
    s = r.parse_single("Hún veit nafn mannsins og hvar hann býr.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "NP-OBJ no_et_þf_hk NP-POSS no_et_ef_kk /NP-POSS C st /C CP-QUE ADVP ao "
        "/ADVP IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP so_0_et_p3 /VP /IP /CP-QUE "
        "/NP-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Þau segja frá stemningunni og hvar skyggnið var best.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_hk_ft_nf /NP-SUBJ VP VP so_0_ft_p3 /VP PP P "
        "fs_þgf /P NP no_et_þgf_kvk /NP C st /C CP-QUE ADVP ao /ADVP IP NP-SUBJ "
        "no_et_nf_hk /NP-SUBJ VP VP-AUX so_et_p3 /VP-AUX NP-PRD lo_sb_nf_et_hk "
        "/NP-PRD /VP /IP /CP-QUE /PP /VP /IP /S-MAIN p /S0"
    )
    for sent in (
        "Lögreglan rannsakar tildrög slyssins og hvort ökumaðurinn hafi verið "
        "ölvaður.",
        "Hann útskýrði reglurnar og hvernig leikurinn færi fram.",
        "Hann nefnir glugga og gler og hvort rakablettir séu þar í kring.",
        "Hún var spurð út í viðbrögð stuðningsmannanna og hvort hún hefði "
        "rætt þau við leikmenn.",
        "Í dag er ég ánægð með mína sjálfsmynd og hvað ég stend fyrir.",
        # More than one noun phrase before the clause
        "Við vitum mikið um Evrópusambandið, regluverk þess og hvernig fyrri "
        "samningar hafa verið gerðir.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count("S-MAIN") == 2, sent
        assert " C st /C CP-QUE " in flat, sent
        assert "CP-QUE-SUBJ" not in flat, sent
    # A question clause that is the subject or the object of a second
    # main clause is not drawn into the first one
    for sent in (
        "Hún keypti bókina og hvort hann las hana veit ég ekki.",
        "Hún las bókina og hvenær hann kemur er óvíst.",
        "Orð hafa áhrif og hvernig við notum þau getur haft jákvæð áhrif á "
        "líf okkar.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert "/S-MAIN C st /C S-MAIN " in s.tree.flat, sent
        assert " C st /C CP-QUE " not in s.tree.flat, sent
    # 'hver' and 'hvert' in the sense 'each', after a conjunction
    s = r.parse_single(
        "Öll ráðuneyti eiga aðkomu að áætluninni og hvert þeirra ber ábyrgð "
        "á einni aðgerð."
    )
    assert s and s.tree
    assert "/S-MAIN C st /C S-MAIN IP NP-SUBJ fn_et_nf_hk " in s.tree.flat
    assert "CP-QUE" not in s.tree.flat
    # Where 'um' and another preposition could both govern the question
    # clause, it is 'um' that does (see also the test above)
    s = r.parse_single(
        "Engar upplýsingar bárust um ástandið í húsinu eða hvort einhver "
        "hefði slasast."
    )
    assert s and s.tree
    assert "PP P fs_þgf /P NP no_et_þgf_hk /NP /PP /NP C st /C CP-QUE " in s.tree.flat


def test_coordinated_question_clauses(r):
    """Question clauses can be joined by a conjunction, wherever a
    question clause can stand. The second one used to be read as the
    subject of a new main clause, or as something worse"""
    s = r.parse_single("Ég veit hvar hann býr og hvenær hún fór.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_et_nf /NP-SUBJ VP VP so_1_þf_et_p1 /VP "
        "CP-QUE-OBJ ADVP ao /ADVP IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP "
        "so_0_et_p3 /VP /IP C st /C ADVP ao /ADVP IP NP-SUBJ pfn_kvk_et_nf "
        "/NP-SUBJ VP so_0_et_p3 /VP /IP /CP-QUE-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Hvar hann býr og hvenær hún fór er óljóst.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP CP-QUE-SUBJ ADVP ao /ADVP IP NP-SUBJ pfn_kk_et_nf "
        "/NP-SUBJ VP so_0_et_p3 /VP /IP C st /C ADVP ao /ADVP IP NP-SUBJ "
        "pfn_kvk_et_nf /NP-SUBJ VP so_0_et_p3 /VP /IP /CP-QUE-SUBJ VP VP-AUX "
        "so_et_p3 /VP-AUX NP-PRD lo_sb_nf_et_hk /NP-PRD /VP /IP /S-MAIN p /S0"
    )
    for sent, clauses in (
        ("Þau vita hvar þau eiga skjól og hvert þau geta leitað.", 2),
        ("Ekki er ljóst hvað olli sprengingunni né hvort fleiri hafi slasast.", 2),
        (
            "Því skiptir máli hvað ráðherrann vissi, hvenær hann vissi það og "
            "hvers vegna svör hans urðu afdráttarlaus.",
            3,
        ),
        # After 'um', and after 'það'
        ("Hún spurði um hvort hann kæmi eða hvenær hún færi.", 2),
        (
            "Ég var stöðugt að hugsa um hvernig hárið lægi og hvort einhver "
            "sæi blettina.",
            2,
        ),
        (
            "Þetta snýst um það hvernig ákvarðanir eru teknar og hvort þær "
            "séu teknar með nægilegu gagnsæi.",
            2,
        ),
        # The first clause ends with a noun phrase, which is not joined
        # with the second clause
        ("Ekki er vitað hvort hann bjó í húsinu eða hvar hann hélt til.", 2),
        ("Ég veit ekki hvort hann keypti bílinn eða hvort hann leigði hann.", 2),
        (
            "Ekki er ljóst hvort hann hafi fallið fyrir eigin hendi eða hvort "
            "lögreglan hafi drepið hann.",
            2,
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count("S-MAIN") == 2, sent  # One main clause
        # The clauses are in one CP-QUE, each with an IP of its own
        que = flat[flat.index("CP-QUE") : flat.rindex("/CP-QUE")]
        assert que.count(" IP ") == clauses, sent
        assert "C st /C CP-QUE" not in flat, sent
    # A second main clause, with a question clause as its object
    s = r.parse_single("Ég veit hvar hann býr og hvenær hún fór veit enginn.")
    assert s and s.tree
    assert "/S-MAIN C st /C S-MAIN IP VP CP-QUE-OBJ " in s.tree.flat
    # Question words joined in front of one clause
    for sent in (
        "Ég veit ekki hvort eða hvenær hann kemur.",
        "Það verður að koma í ljós hvort og hvenær það verður.",
        "Enginn veit hvar og hvenær þetta gerðist.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        que = flat[flat.index("CP-QUE") : flat.rindex("/CP-QUE")]
        assert " C st /C ADVP ao /ADVP IP NP-SUBJ " in que, sent
        assert que.count(" IP ") == 1, sent


def test_question_clause_after_preposition(r):
    """Prepositions other than 'um' can also govern a question clause,
    without 'það/því': 'sáttur við hvernig okkur hefur gengið'"""
    s = r.parse_single("Ég er mjög sáttur við hvernig okkur hefur gengið.")
    assert s and s.tree
    assert "PP P fs_þf /P CP-QUE ADVP ao /ADVP IP NP-SUBJ pfn_ft_þgf " in s.tree.flat
    s = r.parse_single("Það fer eftir hvort veðrið verður gott.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_hk_et_nf /NP-SUBJ VP VP so_0_et_p3 /VP PP P "
        "fs_þgf /P CP-QUE C st /C IP NP-SUBJ no_et_nf_hk /NP-SUBJ VP VP-AUX "
        "so_et_p3 /VP-AUX NP-PRD lo_sb_nf_et_hk /NP-PRD /VP /IP /CP-QUE /PP /VP "
        "/IP /S-MAIN p /S0"
    )
    s = r.parse_single(
        "Ég er sáttur við hvernig okkur hefur gengið og hvernig þetta hefur þróast."
    )
    assert s and s.tree
    flat = s.tree.flat
    assert "PP P fs_þf /P CP-QUE ADVP ao /ADVP IP " in flat
    assert flat[flat.index("CP-QUE") : flat.rindex("/CP-QUE")].count(" IP ") == 2
    # A question pronoun after the preposition belongs to the clause
    s = r.parse_single("Ég veit ekki við hvern hún talaði.")
    assert s and s.tree
    assert "PP P fs_þf /P NP fn_et_þf_kk /NP /PP IP NP-SUBJ " in s.tree.flat
    # 'við' is the subject here, not a preposition
    s = r.parse_single("Vitum við hvort hann kemur?")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-QUE IP VP VP so_1_þf_ft_p1 /VP NP-SUBJ pfn_ft_nf /NP-SUBJ "
        "CP-QUE-OBJ C st /C IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP so_0_et_p3 /VP "
        "/IP /CP-QUE-OBJ /VP /IP p /S-QUE /S0"
    )
    # 'hvert' after a preposition is a pronoun
    s = r.parse_single("Húðin roðnar í hvert skipti sem hún þvær sér.")
    assert s and s.tree
    assert "PP P fs_þf /P NP fn_et_þf_hk no_et_þf_hk CP-REL " in s.tree.flat
    assert "CP-QUE" not in s.tree.flat


def test_prepositional_phrase_after_pronoun(r):
    """A prepositional phrase is not attached to a personal pronoun
    when it can belong to the verb"""
    s = r.parse_single("Hann hitti hana í viðtalinu.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "NP-OBJ pfn_kvk_et_þf /NP-OBJ PP P fs_þgf /P NP no_et_þgf_hk /NP /PP "
        "/VP /IP /S-MAIN p /S0"
    )
    # 'þess' is not what the phrase belongs to
    s = r.parse_single("Hann er markahæsti leikmaður þess frá upphafi.")
    assert s and s.tree
    assert "NP-POSS pfn_hk_et_ef /NP-POSS PP " in s.tree.flat
    # Where there is no verb for it, the phrase stays with the pronoun
    s = r.parse_single("Þeir í nefndinni vildu það ekki.")
    assert s and s.tree
    assert s.tree.flat.startswith(
        "S0 S-MAIN IP NP-SUBJ pfn_kk_ft_nf PP P fs_þgf /P NP no_et_þgf_kvk /NP "
        "/PP /NP-SUBJ VP "
    )
    # The phrase after pronoun + adjective belongs to the adjective
    # (see also test_pronoun_postposed_adjective)
    s = r.parse_single("Með hann fremstan í fararbroddi vann liðið leikinn.")
    assert s and s.tree
    assert "lo_þf_et_kk PP P fs_þgf /P NP no_et_þgf_kk /NP /PP /NP /PP " in s.tree.flat


def test_noun_prepositions(r):
    """A prepositional phrase that directly follows a noun is attached
    to the noun if the noun takes that preposition (NounPredicates.conf,
    NounPrepositions.conf), also when the verb lists it too"""
    from reynir.settings import NounPredicates

    assert NounPredicates.strength("áhrif", "á", "þf") == 2
    assert NounPredicates.strength("áhrif", "á", None) == 2
    assert NounPredicates.strength("bók", "í", "þgf") == 1
    assert NounPredicates.strength("áhrif", "undir", "þf") == 0
    assert NounPredicates.strength("ekkiorð", "á", "þf") == 0
    # An entry with $error() is not a preference
    assert NounPredicates.strength("áhyggjur", "að", "þgf") == 0

    for sentence, inside in (
        ("Hún hefur mikil áhrif á hana.", "no_ft_þf_hk PP P fs_þf /P NP "),
        ("Hann tók þátt í keppninni.", "no_et_þf_kk PP P fs_þgf /P NP "),
        ("Þau lýstu áhyggjum af stöðunni.", "no_ft_þgf_kvk PP P fs_þgf /P NP "),
        # The last part of a compound word decides
        (
            "Þau ræddu um langtímaáhrif á heilsuna.",
            "NP no_ft_þf_hk PP P fs_þf /P NP no_et_þf_kvk /NP /PP /NP /PP ",
        ),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert inside in s.tree.flat, sentence
        assert "/NP-OBJ PP " not in s.tree.flat, sentence
    # A weak entry ('bók /í') does not outweigh a verb that takes
    # the preposition
    s = r.parse_single("Hún setti bókina í hillu.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "NP-OBJ no_et_þf_kvk /NP-OBJ PP P fs_þf /P NP no_et_þf_kvk /NP /PP /VP "
        "/IP /S-MAIN p /S0"
    )
    # Without an entry, the phrase goes to a verb that takes it
    s = r.parse_single("Hún lagði blaðið á borðið.")
    assert s and s.tree
    assert "/NP-OBJ PP P fs_þf /P " in s.tree.flat


def test_noun_prepositions_head_noun(r):
    """The noun that decides is the head of the noun phrase that the
    prepositional phrase hangs on, as it is read in that tree: not any
    word before the preposition that could have been a noun"""
    for sentence, inside in (
        # 'sig' is a pronoun here, not the noun 'sig' ('landsig á Reykjanesi')
        (
            "Hann hafði ekki áttað sig á því.",
            "NP-OBJ abfn_þf /NP-OBJ PP P fs_þgf /P ",
        ),
        # 'ekki' is not the noun 'ekki'
        ("Fundirnir eru ekki í lagi.", "ADVP ao /ADVP PP P fs_þgf /P "),
        # The head noun takes the preposition, the possessor in between
        # does not: the phrase hangs on the outer noun phrase
        (
            "Þau ræddu áhrif stjórnvalda á málið.",
            "NP-POSS no_ft_ef_hk /NP-POSS PP P fs_þf /P NP no_et_þf_hk /NP /PP "
            "/NP-OBJ ",
        ),
        (
            "Liðið fagnaði sigri Íslands á Úkraínu.",
            "/NP-POSS PP P fs_þgf /P NP no_et_þgf_kvk /NP /PP /NP-OBJ ",
        ),
        (
            "Aðild nýrra ríkja að samtökunum krefst samþykkis.",
            "/NP-POSS PP P fs_þgf /P NP no_ft_þgf_hk /NP /PP /NP-SUBJ ",
        ),
        # The second phrase of a run belongs to the noun of the first one,
        # also when the first noun takes its preposition ('lögregla í')
        (
            "Lögreglan í Mehamn í Noregi fékk tilkynningu.",
            "NP-SUBJ no_et_nf_kvk PP P fs_þgf /P NP no_et_þgf_hk PP P fs_þgf /P "
            "NP no_et_þgf_kk /NP /PP /NP /PP /NP-SUBJ ",
        ),
        # A phrase after a name goes to the verb
        ("Hún hitti Jón í búðinni.", "NP-OBJ person_þf_kk /NP-OBJ PP P fs_þgf /P "),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert inside in s.tree.flat, sentence


def test_a_medal(r):
    """In 'á meðal' and 'á milli', the word 'á' is not the noun
    (a river, or a form of 'ær'); it may still be the verb 'eiga'"""
    for sentence, inside in (
        (
            "Þeir voru ekki á meðal markaskorara.",
            "ADVP ao /ADVP PP ao P fs_ef /P NP no_et_ef_kk /NP /PP /VP ",
        ),
        ("Hún er á meðal þeirra bestu.", "VP so_0_et_p3 /VP PP ao P fs_ef /P "),
        ("Einstaklingar falla á milli kerfa.", "/VP PP ao P fs_ef /P NP no_ft_ef_hk "),
        ("Þar á meðal eru þrjú börn.", "S-PREFIX C ao ao ao /C /S-PREFIX "),
        ("Hún á meðal annars þrjá hesta.", "VP so_1_þf_et_p3 /VP NP-OBJ "),
        ("Hann á meðal við því.", "VP so_1_þf_et_p3 /VP NP-OBJ no_et_þf_hk /NP-OBJ "),
        (
            "Fólkið vann myrkranna á milli við erfiðar aðstæður.",
            "/VP ADVP ao ao ao /ADVP PP P fs_þf /P ",
        ),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert inside in s.tree.flat, sentence


def test_subject_before_verb_in_subordinate_clause(r):
    """A nominative noun phrase before the verb of a subordinate clause
    is its subject, also when what follows the verb is not a noun
    phrase or an adjective. It used to be read as a predicate (or, where
    nominative and accusative are the same, an object) that had been
    moved in front of the verb in a clause without a subject."""
    for sentence, clause in (
        (
            "Ég held að fjölskyldan sé að brenna inni.",
            "CP-THT-OBJ C st /C IP NP-SUBJ no_et_nf_kvk /NP-SUBJ VP VP so_0_et_p3 /VP ",
        ),
        (
            "Hann kom þeim yfir þegar hálf mínúta var eftir.",
            "CP-ADV-TEMP C st /C IP NP-SUBJ lo_nf_et_kvk no_et_nf_kvk /NP-SUBJ VP ",
        ),
        (
            "Svo getur verið að breyting verði þar á.",
            "C st /C IP NP-SUBJ no_et_nf_kvk /NP-SUBJ VP VP so_0_et_p3 /VP ",
        ),
        (
            "Hef ég trú á því að eitthvað batni eftir kosningar?",
            "CP-THT C st /C IP NP-SUBJ fn_et_nf_hk /NP-SUBJ VP ",
        ),
        (
            "Það er mikilvægt að samskiptin verði í báðar áttir.",
            "CP-THT C st /C IP NP-SUBJ no_ft_nf_hk /NP-SUBJ VP ",
        ),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert clause in s.tree.flat, sentence
    # In a relative clause, where the subject is what is missing,
    # the readings with a predicate or an object first remain
    s = r.parse_single("Konurnar sem leikarar voru komu.")
    assert s and s.tree
    assert "CP-REL C stt /C IP VP NP-PRD no_ft_nf_kk /NP-PRD VP " in s.tree.flat
    s = r.parse_single("Konurnar sem matinn borðuðu fóru heim.")
    assert s and s.tree
    assert "CP-REL C stt /C IP VP NP-OBJ no_et_þf_kk /NP-OBJ VP " in s.tree.flat
    # A clause that does lack a subject
    s = r.parse_single("Ég taldi að sést hefði til himins.")
    assert s and s.tree
    assert "NP-SUBJ" not in s.tree.flat.split("CP-THT-OBJ", 1)[1]


def test_a_preposition_or_verb(r):
    """The word 'á' is the preposition and not the verb 'eiga' where a
    noun phrase follows it, the word before it is not a likely subject
    and the sentence has a finite verb earlier on"""
    # These had a second clause with 'á' as its verb
    for sentence in (
        "Píratar ræða vaxtarverki og viðburðaríkt ár á aðalfundi.",
        "Hann réðst fyrst á stúlkurnar tvær.",
        "Þá horfir Depp heldur ekki á sjálfan sig.",
        "Vantrausti var lýst í yfirlýsingu sem birt var á vefsíðu samtakanna.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        flat = s.tree.flat
        assert flat.count("S-MAIN") == 2, sentence  # One main clause
        assert "CP-ADV" not in flat, sentence
        assert " so_1_þf_et_p3 " not in flat, sentence
        assert "P fs_" in flat, sentence
    # The verb 'eiga', also with a noun as its subject
    for sentence in (
        "Hann á bíl.",
        "Jón á tvo hunda.",
        "Fyrirtækið á húsið.",
        "Fyrirtækið á húsið en leigir það út.",
        "Konan á þrjú börn og býr í Reykjavík.",
        "Maðurinn sem á bílinn kom.",
        "Þar sem liðið á þrjá leiki eftir getur það unnið.",
        "Hann sagði að félagið á tvo leiki inni.",
        "Þegar fyrirtækið á eignir getur það tekið lán.",
        "Ríkið á stóran hlut í bankanum og vill selja hann.",
        "Forstjórinn á stóran hlut í félaginu sem hann stýrir.",
        "Þó að bærinn á landið má hann ekki selja það.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert " so_1_þf_et_p3 " in s.tree.flat, sentence
    s = r.parse_single("Hún á að fara heim.")
    assert s and s.tree
    assert "VP VP so_0_et_p3 /VP IP-INF TO nhm /TO " in s.tree.flat
    # After a question pronoun, 'á' is the verb: these were
    # questions with no verb
    for sentence, verb in (
        ("Hver á bílinn?", "IP VP VP so_1_þf_et_p3 /VP NP-OBJ no_et_þf_kk /NP-OBJ"),
        ("Hver á þetta hús?", "IP VP VP so_1_þf_et_p3 /VP NP-OBJ "),
        ("Hvað á að gera við landamærin?", "IP VP VP so_0_et_p3 /VP IP-INF TO nhm"),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert s.tree.flat.startswith("S0 S-QUE NP fn_et_nf_"), sentence
        assert verb in s.tree.flat, sentence
    # ... unless what follows can only be the object of a preposition
    s = r.parse_single("Hver á fundinum sagði þetta?")
    assert s and s.tree
    assert s.tree.flat.startswith("S0 S-QUE NP fn_et_nf_kk /NP PP P fs_þgf /P ")


def test_names_that_are_also_words(r):
    """A capitalized word in the middle of a sentence that BÍN only knows
    in lower case can be a name: 'El' is a form of the verb 'ala', 'Pars'
    of the noun 'par', 'ske' and 'efla' are verbs"""
    for sentence, name in (
        ("Herinn felldi El Mencho.", "NP-OBJ sérnafn sérnafn /NP-OBJ"),
        ("Þeir réðust á Pars.", "PP P fs_þf /P NP sérnafn /NP /PP"),
        (
            "Hann vinnur hjá dagblaðinu El País.",
            "NP no_gr_et_þgf_hk sérnafn sérnafn /NP",
        ),
        ("Árás var gerð á eyjuna Sitra.", "NP no_gr_et_þf_kvk sérnafn /NP"),
        ("Þau sömdu við Meta í gær.", "PP P fs_þf /P NP sérnafn /NP /PP"),
        # In all capitals, also at the start of a sentence
        ("EFLA hækkaði gjaldið.", "S0 S-MAIN IP NP-SUBJ sérnafn /NP-SUBJ VP "),
        ("SKE hækkaði gjaldið.", "S0 S-MAIN IP NP-SUBJ sérnafn /NP-SUBJ VP "),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert name in s.tree.flat, sentence
    # The first word of a sentence has a capital letter anyway
    for sentence in (
        "Íbúum New York fannst þetta óþægilegt.",
        "Meta þarf tíma til að meta þetta.",
        "Efla þarf varnirnar.",
        "Hann sagði: Efla þarf varnirnar.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert "sérnafn" not in s.tree.flat, sentence
    # A word that BÍN knows with a capital letter is not affected
    s = r.parse_single("Hún fór til Íslands í gær.")
    assert s and s.tree and "sérnafn" not in s.tree.flat


def test_names_in_static_phrases(r):
    """Names listed in the [static_phrases] section of Phrases.conf are
    names in all cases, also where BÍN has the word form as something
    else: 'Adams' is the genitive of Adam, 'Bondi' a form of a verb,
    'von' a noun"""
    for sentence, name in (
        ("Adams kom í gær.", "S0 S-MAIN IP NP-SUBJ person_nf_kk /NP-SUBJ VP "),
        ("Jacobs hljóp.", "S0 S-MAIN IP NP-SUBJ person_nf_kk /NP-SUBJ VP "),
        ("Bondi kom heim.", "S0 S-MAIN IP NP-SUBJ person_nf_kvk /NP-SUBJ VP "),
        (
            "Hann hitti von der Leyen.",
            "NP-OBJ person_þf_kvk person_þf_kvk person_þf_kvk /NP-OBJ",
        ),
        (
            "Von der Leyen varpaði fram hugmyndinni um aukaaðild.",
            "S0 S-MAIN IP NP-SUBJ person_nf_kvk person_nf_kvk person_nf_kvk /NP-SUBJ",
        ),
        ("Rolling Stones eru hér.", "S0 S-MAIN IP NP-SUBJ entity entity /NP-SUBJ VP "),
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
        assert name in s.tree.flat, sentence
    # The genitive of Adam is still there
    s = r.parse_single("Hún las bók Adams.")
    assert s and s.tree
    assert "NP-OBJ no_et_þf_kvk NP-POSS person_ef_kk /NP-POSS /NP-OBJ" in s.tree.flat


def test_longest_static_phrase(r):
    """Where one static phrase is the start of another, the longest one
    that matches is taken, and the shorter one if the rest does not
    follow: 'San Antonio' and 'San Antonio Spurs', 'New York' and 'New
    York Times', 'þvert á' and 'þvert á móti'"""

    def words(sentence):
        s = r.parse_single(sentence)
        assert s is not None and s.tree is not None, sentence
        return [t.txt for t in s.tokens]

    assert "San Antonio Spurs" in words("Leikur San Antonio Spurs fór fram í gær.")
    assert "San Antonio" in words("Hann býr í San Antonio.")
    assert "San Antonio" in words("Hann býr í San Antonio og vinnur þar.")
    assert "San Antonio Spurs" in words("Hann sá San Antonio Spurs")
    assert "New York Times" in words("Hann las New York Times í gær.")
    assert "New York" in words("Hún býr í New York.")
    assert "Manchester United" in words("Manchester United vann leikinn.")
    assert "Manchester" in words("Hann fór til Manchester.")
    assert "Þvert á móti" in words("Þvert á móti er þetta gott.")
    w = words("Þetta er þvert á það sem sagt var.")
    assert "þvert á" in w and "það" in w
    assert "Elvis Presley" in words("Elvis Presley söng.")
    assert "Elvis" in words("Elvis söng.")


def test_unknown_name_after_adjective(r):
    """An unknown name can have a determiner, an age and adjectives in
    front of it, as a known person name can"""
    s = r.parse_single("Hann hitti hinn franska Bardella.")
    assert s and s.tree
    assert "NP-OBJ gr_et_þf_kk lo_þf_et_kk sérnafn /NP-OBJ" in s.tree.flat
    s = r.parse_single("Hinn 29 ára gamli Sanches varð Evrópumeistari.")
    assert s and s.tree
    assert s.tree.flat.startswith(
        "S0 S-MAIN IP NP-SUBJ fn_et_nf_kk NP-AGE tala_ft_ef_hk no_hk_ef_ft "
        "/NP-AGE lo_nf_et_kk sérnafn /NP-SUBJ VP "
    )
    for sentence in (
        "Hann hitti fyrrnefndan Ziko.",
        "Hinn 28 ára gamli Hadi Matar var í dag sakfelldur.",
        "Stuðningsmenn halda hópinn í risastóru Fan Zone.",
    ):
        s = r.parse_single(sentence)
        assert s and s.tree, sentence
    # A known name goes the same way as before
    s = r.parse_single("Hinn 28 ára gamli Jón var sakfelldur.")
    assert s and s.tree and "person_nf_kk" in s.tree.flat


def test_names_and_foreign_sentences(r):
    """Names that are not in BÍN do not make a sentence foreign"""
    for sentence in (
        "Manchester United og Chelsea fylgjast vel með Tomas Araujo.",
        "Skoðaðu Adidas Handball Spezial hér.",
        "Forsíða Daily Mirror.",
    ):
        s = r.parse_single(sentence)
        assert s and not s.is_foreign(), sentence
        assert s.tree, sentence
    # Sentences in other languages are still left alone
    for sentence in (
        "The record belongs to Curaçao.",
        "Live casino med ekte dealere.",
        "RICE DRAGS MAVROPANOS INTO THE GOAL AFTER A BEAR HUG.",
        "Owing to the urgency, the case was dealt with by order of its President.",
    ):
        s = r.parse_single(sentence)
        assert s and s.is_foreign(), sentence
        assert s.tree is None, sentence


def test_question_clause_without_subject(r):
    """Question clauses, and direct questions, with an impersonal verb
    and no subject: 'hvernig megi koma til móts við þá'"""
    s = r.parse_single("Hún spurði hvernig mætti koma í veg fyrir fleiri slys.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "CP-QUE-OBJ ADVP ao /ADVP IP VP VP-AUX so_et_p3 /VP-AUX VP so_0_nh /VP "
        "PP P fs_þf /P NP no_et_þf_kk PP P fs_þf /P NP lo_þf_ft_hk "
        "no_ft_þf_hk /NP /PP /NP /PP /VP /IP /CP-QUE-OBJ /VP /IP /S-MAIN p /S0"
    )
    for sent in (
        "Hann spurði hvenær ætti að flagga.",
        "Ekki er ljóst hvernig eigi að vinna þessi mál.",
        "Þau ræddu um slysið og hvernig mætti koma í veg fyrir fleiri slys.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count("S-MAIN") == 2, sent
        assert " ADVP ao /ADVP IP VP " in flat[flat.index("CP-QUE") :], sent
    s = r.parse_single("Hvernig stendur á því að verðið hækkar?")
    assert s and s.tree
    assert s.tree.flat.startswith(
        "S0 S-QUE ADVP ao /ADVP IP VP VP so_0_et_p3 /VP PP P fs_þgf /P NP "
        "fn_et_þgf_hk CP-THT "
    )
    # A nominative after the verb is its subject where that is possible
    s = r.parse_single("Hvar er draumurinn?")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-QUE ADVP ao /ADVP IP VP VP so_0_et_p3 /VP NP-SUBJ no_et_nf_kk "
        "/NP-SUBJ /VP /IP p /S-QUE /S0"
    )


def test_question_adverb_and_noun(r):
    """Question adverbs do not modify the noun that follows them:
    'hvenær varan (kæmi)' is not a noun phrase. 'hvernig' can ask about
    the kind of a noun ('hvernig bíl'), but that is the less likely
    reading where the noun can be the subject of the clause"""
    s = r.parse_single("Hún spurði hvenær varan kæmi.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ pfn_kvk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
        "CP-QUE-OBJ ADVP ao /ADVP IP NP-SUBJ no_et_nf_kvk /NP-SUBJ VP "
        "so_0_et_p3 /VP /IP /CP-QUE-OBJ /VP /IP /S-MAIN p /S0"
    )
    s = r.parse_single("Tíminn leiðir í ljós hvernig aðrir flokkar stíga fram.")
    assert s and s.tree
    assert (
        "CP-QUE-OBJ ADVP ao /ADVP IP NP-SUBJ fn_ft_nf_kk no_ft_nf_kk /NP-SUBJ "
        in s.tree.flat
    )
    s = r.parse_single("Hún veit hvernig bíl hann á.")
    assert s and s.tree
    assert "CP-QUE-OBJ NP ao NP no_et_þf_kk /NP /NP IP NP-SUBJ " in s.tree.flat
    # 'víðast hvar' is a fixed phrase
    s = r.parse_single("Vegir eru víðast hvar opnir.")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-MAIN IP NP-SUBJ no_ft_nf_kk /NP-SUBJ VP VP-AUX so_ft_p3 /VP-AUX "
        "NP-PRD eo eo lo_sb_nf_ft_kk /NP-PRD /VP /IP /S-MAIN p /S0"
    )


def test_direct_questions(r):
    """A sentence that ends with a question mark, and can be a question,
    is one. Many of these used to be read as statements"""
    for sent, start in (
        ("Þarf að ferðast svona langt?", "S0 S-QUE IP VP VP so_1_þf_et_p3 "),
        ("Hver veit allt um ömmu?", "S0 S-QUE NP fn_et_nf_kk /NP IP VP "),
        (
            "Hvaða tækifæri hefðu skapast á Húsavík?",
            "S0 S-QUE NP fn_ft_nf_hk NP no_ft_nf_hk /NP /NP IP VP ",
        ),
        ("Verður farið gegn stjórnarskránni?", "S0 S-QUE IP VP "),
        ("Hvar er draumurinn?", "S0 S-QUE ADVP ao /ADVP IP VP "),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert s.tree.flat.startswith(start), sent
        assert s.tree.flat.endswith(" p /S-QUE /S0"), sent
    # A question tag after a statement
    s = r.parse_single("Þeir hugsa bara um sinn eigin hag, eða hvað?")
    assert s and s.tree
    assert s.tree.flat.endswith(
        "/S-MAIN p C st /C S-QUE NP fn_et_nf_hk /NP p /S-QUE /S0"
    )


def test_joined_direct_questions(r):
    """Two or more direct questions can share one question mark:
    'Hverjir móta reglurnar og hverjir hagnast á þeim?'. Each of them
    is a question clause of its own, as when a question follows a
    statement"""
    s = r.parse_single("Hvað kostar þetta og hvar fæst það?")
    assert s and s.tree
    assert s.tree.flat == (
        "S0 S-QUE NP fn_et_nf_hk /NP IP VP VP so_1_þf_et_p3 /VP NP-OBJ "
        "fn_et_þf_hk /NP-OBJ /VP /IP /S-QUE C st /C S-QUE ADVP ao /ADVP IP VP "
        "VP so_0_et_p3 /VP NP-SUBJ pfn_hk_et_nf /NP-SUBJ /VP /IP p /S-QUE /S0"
    )
    for sent, questions in (
        (
            "Hverjir móta leikreglurnar og hverjir hagnast mest á því að þær "
            "haldist óbreyttar?",
            2,
        ),
        ("Áttu eitthvað eftirminnilegt tískuslys og hvernig var það?", 2),
        (
            "Hvenær á að kalla eftir vottorðum og hvaða áhrif hefur það á "
            "þjónustuna?",
            2,
        ),
        ("Hver á húsið, hver leigir það og hver borgar viðhaldið?", 3),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count(" S-QUE ") == questions, sent
        assert "/S-QUE C st /C S-QUE " in flat, sent
        assert "S-MAIN" not in flat and "CP-QUE" not in flat, sent
        assert flat.endswith(" p /S-QUE /S0"), sent
    # A statement followed by a question is as before
    s = r.parse_single("Hann fór heim og hvað gerði hann þá?")
    assert s and s.tree
    assert "/S-MAIN C st /C S-QUE NP fn_et_nf_hk /NP IP " in s.tree.flat
    # Joined question clauses within one question
    for sent in (
        "Veistu hvar hann býr og hvenær hún fór?",
        "Hver veit hvar hann býr og hvenær hún fór?",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        flat = s.tree.flat
        assert flat.count(" S-QUE ") == 1, sent
        assert "/IP C st /C ADVP ao /ADVP IP " in flat, sent
    # A verb after the conjunction usually belongs to the same question
    s = r.parse_single(
        "Viljum við fara og sprengja þá í tætlur og klára þá fyrir fullt og allt?"
    )
    assert s and s.tree
    assert s.tree.flat.count(" S-QUE ") == 1 and "S-MAIN" not in s.tree.flat


def test_weekday_after_day_reference(r):
    """A weekday in apposition to 'í gær', 'á morgun', 'í gærkvöldi':
    'Hann kom í gær, sunnudag'"""
    for sent, phrase in (
        ("Hann kom í gær, sunnudag.", "ADVP-DATE-REL ao ao p no_kk_þf_et /ADVP-DATE-REL"),
        (
            "Mótmælin verða á morgun, föstudag.",
            "ADVP-DATE-REL ao ao p no_kk_þf_et /ADVP-DATE-REL",
        ),
        (
            "Tónleikarnir voru í gærkvöldi, laugardag.",
            "ADVP-TIMESTAMP-REL ao ao p no_kk_þf_et /ADVP-TIMESTAMP-REL",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent


def test_season_as_time_noun(r):
    """'tímabil' and 'leiktíð' are time nouns, also with a year or with
    the two years that a season spans"""
    for sent, phrase in (
        ("Tímabilið eftir var kostnaðurinn hár.", "IP ADVP-DUR-REL no_hk_þf_et ao /ADVP-DUR-REL VP "),
        (
            "Napoli varð meistari tímabilið 2024.",
            "ADVP-DATE-REL no_hk_gr_þf_et ártal_þf_et /ADVP-DATE-REL",
        ),
        (
            # The parser does not see the slash
            "Leicester varð Englandsmeistari tímabilið 2015/16.",
            "ADVP-DATE-REL no_hk_gr_þf_et ártal_þf_et tala /ADVP-DATE-REL",
        ),
        (
            "Á síðustu leiktíð endaði liðið í öðru sæti.",
            "IP ADVP-DUR-REL P fs_þgf /P NP lo_evb_þgf_et_kvk no_kvk_þgf_et /NP /ADVP-DUR-REL VP ",
        ),
        (
            "Sætið var öruggt allan seinni hálfleikinn.",
            "ADVP-DUR-REL fn_þf_et_kk lo_mst_þf_et_kk no_kk_þf_et /ADVP-DUR-REL",
        ),
        (
            "Úrræðið varir lengur en þrjá mánuði.",
            "ADVP-DUR-REL ao st NP to_þf_ft_kk no_kk_þf_ft /NP /ADVP-DUR-REL",
        ),
        (
            "Hann hefur verið frá keppni í meira en 500 daga.",
            "ADVP-DUR-REL P fs_þf /P ao st NP tala_þf_ft_kk no_kk_þf_ft /NP /ADVP-DUR-REL",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent
    s = r.parse_single("Þeir munu stýra liðinu það sem eftir lifir tímabils.")
    assert s and s.tree
    # A duration in the bare accusative is a time phrase where it has
    # to be, and the object of the verb otherwise
    s = r.parse_single("Hann var frá þrjá mánuði.")
    assert s and s.tree
    assert "ADVP-DUR-REL to_þf_ft_kk no_kk_þf_ft /ADVP-DUR-REL" in s.tree.flat
    s = r.parse_single("Það tók tvö ár.")
    assert s and s.tree
    assert "NP-OBJ to_ft_þf_hk no_ft_þf_hk /NP-OBJ" in s.tree.flat


def test_number_words(r):
    """Approximate numbers, ranges of number words, fractions, and
    'hundrað' where plural number words stand"""
    for sent, phrase in (
        (
            "Um það bil fimm hundruð farþegar yfirgáfu lestina.",
            "NP-SUBJ ao ao ao tala_ft_nf_kk tala_ft_nf_kk no_ft_nf_kk /NP-SUBJ",
        ),
        ("Yfir hundrað skjálftar mældust.", "NP-SUBJ ao to_et_nf_kk no_ft_nf_kk /NP-SUBJ"),
        (
            "Hjá Hörpu starfa tæplega hundrað manns.",
            "NP-SUBJ ao to_et_nf_kk no_kk /NP-SUBJ",
        ),
        (
            "Á annað hundrað skólar taka þátt.",
            "NP-SUBJ P fs_þf /P lo_þf_et_hk no_hk_þf_et no_ft_nf_kk /NP-SUBJ",
        ),
        (
            "Hann las þrjár til fjórar bækur.",
            "NP-OBJ to_ft_þf_kvk ao to_ft_þf_kvk no_ft_þf_kvk /NP-OBJ",
        ),
        (
            "Tveir þriðju þeirra eru viðstaddir.",
            "NP-SUBJ to_ft_nf_kk lo_nf_ft_kk NP-POSS pfn_kk_ft_ef /NP-POSS /NP-SUBJ",
        ),
        (
            "Vatnsdalsá hafði gefið fimm laxa eftir einn og hálfan dag.",
            "NP to_et_þf_kk C st /C lo_sb_et_þf_kk no_kk_þf_et /NP",
        ),
        # 'um það bil' is a fixed phrase, before a number...
        (
            "Þar voru um það bil þrjátíu gestir.",
            "NP-SUBJ ao ao ao töl_ft_nf_kk no_ft_nf_kk /NP-SUBJ",
        ),
        # ...and with 'sem' it is a conjunction
        (
            "Um það bil sem vélin lenti hófst rigningin.",
            "CP-ADV-TEMP C ao ao ao st /C IP NP-SUBJ no_et_nf_kvk /NP-SUBJ "
            "VP so_0_et_p3 /VP /IP /CP-ADV-TEMP VP ",
        ),
        (
            "Hann kom um það bil sem fundurinn hófst.",
            "VP so_0_et_p3 /VP CP-ADV-TEMP C ao ao ao st /C IP NP-SUBJ ",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent
    for sent in (
        "Tvær fyrstu þeirra voru tilnefndar.",
        "Sá stærsti var af stærðinni þrír komma tveir.",
        "Tuttugu árum og þremur dögum síðar hefur myndbandið farið í dreifingu.",
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent


def test_measure_before_noun(r):
    """A measure in the genitive, or a percentage, between a determiner
    and its noun: 'fyrsta tveggja mínútna brottvísunin', 'allan 12% hlut
    sinn'. Two number words in a row are not multiplied: 'einn þriggja
    sakborninga'"""
    for sent, phrase in (
        (
            "Fyrsta tveggja mínútna brottvísunin var dæmd.",
            "NP-SUBJ lo_nf_et_kvk NP-POSS to_ft_ef_kvk no_ef_ft_kvk /NP-POSS "
            "no_et_nf_kvk /NP-SUBJ",
        ),
        (
            "Þeir gáfu margar tveggja mínútna brottvísanir.",
            "NP-OBJ lo_þf_ft_kvk NP-POSS to_ft_ef_kvk no_ef_ft_kvk /NP-POSS "
            "no_ft_þf_kvk /NP-OBJ",
        ),
        (
            "Heiðar seldi allan 12% hlut sinn.",
            "NP-OBJ fn_et_þf_kk NP-POSS prósenta /NP-POSS no_et_þf_kk fn_et_þf_kk /NP-OBJ",
        ),
        (
            "Skipið fór í eina fjögurra klukkustunda siglingu.",
            "NP fn_et_þf_kvk NP-POSS to_ft_ef_kvk no_ef_ft_kvk /NP-POSS no_et_þf_kvk /NP",
        ),
        (
            "Hann er einn þriggja sakborninga.",
            "NP-PRD lo_sb_nf_et_kk NP-POSS to_ft_ef_kk no_ft_ef_kk /NP-POSS /NP-PRD",
        ),
        # An ordinal number after a determiner
        ("Hann hóf sitt 24. tímabil.", "NP-OBJ fn_et_þf_hk raðnr_þf_hk no_et_þf_hk /NP-OBJ"),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent
    # A number word after 'hundrað', 'þúsund' etc. is joined with the
    # number before it, as it was
    s = r.parse_single("Tjónið nam tólf hundruðum punda.")
    assert s and s.tree
    assert "tólf hundruðum punda" in [t.text for t in s.terminals]


def test_behind_and_ahead(r):
    """'á eftir' and 'á undan' are prepositions, and may have a measure
    of the difference in front: 'tveimur stigum á eftir Val'"""
    for sent, phrase in (
        (
            "Liðið er í 2. sæti, tveimur stigum á eftir Val.",
            "p PP to_þgf_ft_hk no_hk_ft_þgf ao P fs_þgf /P NP person_þgf_kk /NP /PP",
        ),
        (
            "Fram er í fjórða sætinu, níu stigum á eftir.",
            "PP töl_þgf_ft_hk no_hk_ft_þgf ao ao /PP",
        ),
        (
            # The expected string ends before 'Þrótti', which is a noun
            # or the name of a person, depending on the version of BÍN
            "ÍBV er núna aðeins stigi á undan Þrótti.",
            "PP ao no_hk_et_þgf ao P fs_þgf /P NP ",
        ),
        ("Hún gekk á undan honum.", "VP PP ao P fs_þgf /P NP pfn_kk_et_þgf /NP /PP /VP"),
        # Only what a difference is measured in belongs to the phrase
        (
            "Hann fylgdi tveimur mönnum á eftir bílnum.",
            "NP-OBJ to_ft_þgf_kk no_ft_þgf_kk PP ao P fs_þgf /P ",
        ),
        # A difference does not have the definite article: 'markinu'
        # is the object of the verb, although 'mark' is such a unit
        (
            "Hann fagnaði markinu á undan félögum sínum.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ no_et_þgf_hk PP ao P fs_þgf /P ",
        ),
        (
            "Hún fylgdi leiknum á eftir með sigri.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ no_et_þgf_kk /NP-OBJ ADVP ao /ADVP ",
        ),
        # ...and 'árinu á undan' is the year before
        (
            "Tilkynningum fjölgaði um 8,2% frá árinu á undan.",
            "PP P fs_þgf /P NP no_et_þgf_hk /NP /PP",
        ),
        # The exception is 'skrefinu'
        (
            "Valur var skrefinu á undan allan leikinn.",
            "VP so_0_et_p3 /VP PP no_hk_et_þgf_gr ao ao /PP ",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent
    # 'Liðið' at the start of a sentence is the team, not the supine of 'líða'
    s = r.parse_single("Liðið er í öðru sæti.")
    assert s and s.tree
    assert s.tree.flat.startswith("S0 S-MAIN IP NP-SUBJ no_et_nf_hk /NP-SUBJ VP ")
    s = r.parse_single("Það hefur liðið langur tími.")
    assert s and s.tree
    assert " VP so_sagnb /VP NP-SUBJ lo_nf_et_kk no_et_nf_kk /NP-SUBJ" in s.tree.flat


def test_measure_before_comparative(r):
    """The difference, in the dative, before a comparative adjective or
    adverb belongs to its phrase: 'tveimur árum eldri en hann'. It used
    to be read as an object of the verb"""
    for sent, phrase in (
        (
            "Hún er tveimur árum eldri en hann.",
            "VP-AUX so_et_p3 /VP-AUX NP-PRD to_þgf_ft_hk no_hk_ft_þgf "
            "lo_mst_nf_et_kvk CP-ADV-CMP ",
        ),
        (
            "Tveimur árum eldri systir hans kom.",
            "NP-SUBJ to_þgf_ft_hk no_hk_ft_þgf lo_mst_nf_et_kvk no_et_nf_kvk NP-POSS ",
        ),
        (
            "Húsið er þremur metrum hærra.",
            "NP-PRD to_þgf_ft_kk no_kk_ft_þgf lo_mst_nf_et_hk /NP-PRD",
        ),
        (
            "Hann hljóp tveimur sekúndum hraðar.",
            "ADVP to_þgf_ft_kvk no_kvk_ft_þgf ao_mst /ADVP",
        ),
        (
            "Bayern er með tveimur mörkum betri markatölu.",
            "PP P fs_þf /P NP to_þgf_ft_hk no_hk_ft_þgf lo_mst_þf_et_kvk "
            "no_et_þf_kvk /NP /PP",
        ),
        ("KA er sæti ofar.", "ADVP no_hk_et_þgf ao_mst /ADVP"),
        (
            "Evran er fimm prósentum ódýrari í dag.",
            "NP-PRD prósenta prósenta lo_mst_nf_et_kvk /NP-PRD",
        ),
        (
            "Það er 1,8 milljörðum króna minna en í fyrra.",
            "NP-PRD tala no_ft_kk_þgf no_ef_ft_kvk lo_mst_nf_et_hk /NP-PRD",
        ),
        # With 'fleiri' and 'færri', the difference is counted in anything
        ("Þeir voru manni færri.", "NP-PRD no_et_þgf_kk lo_mst_nf_ft_kk /NP-PRD"),
        ("Þeir voru einum færri.", "NP-PRD to_þgf_et_kk lo_mst_nf_ft_kk /NP-PRD"),
        # Only a unit of measure is a difference: other nouns in the
        # dative are objects of the verb
        (
            "Hann gaf tveimur börnum stærri gjafir.",
            "NP-IOBJ to_ft_þgf_hk no_ft_þgf_hk /NP-IOBJ NP-OBJ lo_þf_ft_kvk ",
        ),
        (
            "Þeir fylgdu þremur reglum betur en áður.",
            "NP-OBJ to_ft_þgf_kk no_ft_þgf_kk /NP-OBJ ADVP ao_mst ",
        ),
        # ...and so is a unit with the definite article, which a
        # difference does not have ('leik fyrr', but not 'leiknum fyrr')
        (
            "Hann lauk leiknum fyrr en hinir.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ no_et_þgf_kk /NP-OBJ ADVP ao_mst ",
        ),
        (
            "Kjósendur treysta flokknum betur en áður.",
            "VP so_1_þgf_ft_p3 /VP NP-OBJ no_et_þgf_kk /NP-OBJ ADVP ao_mst ",
        ),
        (
            "Hún gaf leiknum hærri einkunn en ég.",
            "NP-IOBJ no_et_þgf_kk /NP-IOBJ NP-OBJ lo_þf_et_kvk no_et_þf_kvk /NP-OBJ",
        ),
        (
            "Þeir luku umferðunum betur en við.",
            "VP so_1_þgf_ft_p3 /VP NP-OBJ no_ft_þgf_kvk /NP-OBJ ADVP ao_mst ",
        ),
        (
            "Hann hélt höfðinu hærra en áður.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ no_et_þgf_hk /NP-OBJ ADVP ao_mst ",
        ),
        # ...except in a few fixed phrases
        ("Hún gekk skrefinu lengra og hætti.", "ADVP no_hk_et_þgf_gr ao_mst /ADVP"),
        (
            "Söngkonan varð árinu eldri í gær.",
            "VP-AUX so_et_p3 /VP-AUX NP-PRD no_hk_et_þgf_gr lo_mst_nf_et_kvk /NP-PRD",
        ),
        (
            "Þær þýsku voru höfðinu hærri en stelpurnar okkar.",
            "NP-PRD no_hk_et_þgf_gr lo_mst_nf_ft_kvk CP-ADV-CMP ",
        ),
    ):
        s = r.parse_single(sent)
        assert s and s.tree, sent
        assert phrase in s.tree.flat, sent


def test_ranges_with_til(r):
    """A range of amounts, percentages or measures written with 'til':
    the tokenizer joins the upper bound with its unit ('460 milljónir
    króna', '30 prósent', '70 km/klst'), so the lower bound stands alone
    in front of 'til', which used to be read as a preposition"""
    for sent, phrase in (
        (
            "Kostnaðurinn er 200 til 460 milljónir króna.",
            "NP-PRD tala_nf ao tala no_ft_kvk_nf no_et_kvk_nf /NP-PRD",
        ),
        # The first number need not have the gender of the amount
        (
            "Kostnaðurinn er tvö til þrjú hundruð milljónir króna.",
            "NP-PRD to_nf ao to_ft_hk_nf no_ft_hk_nf no_ft_kvk_nf no_et_kvk_nf "
            "/NP-PRD",
        ),
        (
            "Þetta skilar um 140 til 150 milljónum króna á ári.",
            "NP-OBJ eo tala_þgf ao tala no_ft_kvk_þgf no_ef_ft_kvk /NP-OBJ",
        ),
        (
            "Tveir til þrír milljarðar króna fóru í verkið.",
            "NP-SUBJ to_nf ao to_ft_kk_nf no_ft_kk_nf no_et_kvk_nf /NP-SUBJ",
        ),
        # In the genitive before a noun, and after a determiner
        (
            "Þetta er 200 til 300 milljóna króna kostnaður.",
            "NP-PRD NP-POSS tala_ef ao tala no_ef_ft_kvk no_ef_ft_kvk /NP-POSS "
            "no_et_nf_kk /NP-PRD",
        ),
        (
            "Þessi 300 milljóna króna kostnaður er mikill.",
            "NP-SUBJ fn_et_nf_kk NP-POSS tala no_ef_ft_kvk no_ef_ft_kvk /NP-POSS "
            "no_et_nf_kk /NP-SUBJ",
        ),
        (
            "Hann fékk 20 til 30 prósent atkvæða.",
            "NP-OBJ tala ao prósenta_þf prósenta_þf NP-POSS no_ft_ef_hk /NP-POSS "
            "/NP-OBJ",
        ),
        (
            "Þeir höfðu spáð 5,1 til 5,4 prósenta verðbólgu.",
            "NP-OBJ NP-POSS tala ao prósenta_ef prósenta_ef /NP-POSS no_et_þgf_kvk "
            "/NP-OBJ",
        ),
        # The range has the case of the percentage, so it is not
        # a possessor of the noun in front of it
        (
            "Verð til neytenda lækkaði um 25 til 30 prósent.",
            "PP P fs_ef /P NP no_ft_ef_kk /NP /PP /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
            "NP-OBJ ao tala ao prósenta_þf prósenta_þf /NP-OBJ",
        ),
        (
            "Hraðinn er 40 til 70 km/klst.",
            "NP-PRD NP-MEASURE tala ao tala mælieining /NP-MEASURE /NP-PRD",
        ),
        ("Þar voru 200 til 300 manns.", "NP-SUBJ tala ao tala_ft_kk_nf no_kk /NP-SUBJ"),
        (
            "Hitinn verður á bilinu 1 til 8 stig.",
            "NP-PRD ao ao tala_et_nf_hk ao tala_ft_nf_hk no_ft_nf_hk /NP-PRD",
        ),
        # 'til' is still a preposition where the cases do not agree
        # or no amount follows
        (
            "Hann sendi 20 til útlanda.",
            "NP-OBJ tala_ft_þf_kk /NP-OBJ PP P fs_ef /P NP no_ft_ef_hk /NP /PP",
        ),
        (
            "Þeir fluttu 20 til 50 milljóna króna hússins.",
            "NP-OBJ tala_ft_þf_kk /NP-OBJ PP P fs_ef /P NP tala no_ef_ft_kvk ",
        ),
        (
            "Hann hækkaði verðið úr 200 krónum til 300 króna.",
            "PP P fs_þgf /P NP tala no_ft_kvk_þgf PP P fs_ef /P NP tala "
            "no_ef_ft_kvk /NP /PP /NP /PP",
        ),
    ):
        s = r.parse_single(sent)
        assert s is not None and s.tree is not None, sent
        assert phrase in s.tree.flat, (sent, s.tree.flat)


def test_fixed_phrases(r):
    """Fixed phrases and small words that had no analysis, or only one
    by chance"""
    for sent, phrase in (
        # 'af hálfu' is a preposition with the genitive
        (
            "Þessu var hafnað af hálfu stjórnvalda.",
            "PP P ao fs_ef /P NP no_ft_ef_hk /NP /PP",
        ),
        # A genitive phrase as a modifier: 'ýmiss konar', 'alls kyns',
        # 'minni háttar'
        (
            "Hún selur ýmiss konar vörur.",
            "NP-OBJ lo_sb_ef_et_kk ao no_ft_þf_kvk /NP-OBJ",
        ),
        (
            "Alls kyns fólk kom á fundinn.",
            "NP-SUBJ fn_ef_et_kk no_hk_ef_et no_et_nf_hk /NP-SUBJ",
        ),
        (
            "Minni háttar bál logaði í íbúðinni.",
            "NP-SUBJ lo_mst_ef_et_kk no_kk_ef_et no_et_nf_hk /NP-SUBJ",
        ),
        # A genitive is still a possessor where the words are not the fixed ones
        (
            "Hann er sonur lítils bónda.",
            "NP-PRD no_et_nf_kk NP-POSS lo_ef_et_kk no_et_ef_kk /NP-POSS /NP-PRD",
        ),
        # 'og þess háttar' ends a list, unless a noun follows
        (
            "Hann selur sjampó og þess háttar.",
            "NP-OBJ no_et_þf_hk st fn_ef_et_kk no_kk_ef_et /NP-OBJ",
        ),
        (
            "Hann selur sjampó og þess háttar vörur.",
            "NP-OBJ no_et_þf_hk C st /C fn_ef_et_kk no_kk_ef_et no_ft_þf_kvk /NP-OBJ",
        ),
        # 'hinum megin', 'beggja megin': adverbs, and prepositions with
        # the genitive; 'hvoru megin' is a question word
        (
            "Hann býr hinum megin götunnar.",
            "PP P ao fs_ef /P NP no_et_ef_kvk /NP /PP",
        ),
        (
            "Þeir stóðu beggja megin við borðið.",
            "VP so_0_ft_p3 /VP ADVP ao ao /ADVP PP P fs_þf /P NP no_et_þf_hk /NP /PP",
        ),
        (
            "Ég veit hvoru megin ég ætla að sitja.",
            "CP-QUE-OBJ ADVP ao ao /ADVP IP NP-SUBJ pfn_et_nf /NP-SUBJ",
        ),
        # After a noun and before its verb, where an adverb that is also
        # a preposition cannot otherwise stand
        (
            "Húsin hinum megin eru gömul.",
            "NP-SUBJ no_ft_nf_hk ao ao /NP-SUBJ VP VP-AUX so_ft_p3 /VP-AUX",
        ),
        (
            "Vegskálar beggja megin eru alls 342 m.",
            "NP-SUBJ no_ft_nf_kk ao ao /NP-SUBJ VP VP so_1_nf_ft_p3 /VP",
        ),
        (
            "Húsin beggja megin götunnar eru gömul.",
            "NP-SUBJ no_ft_nf_hk PP P ao fs_ef /P NP no_et_ef_kvk /NP /PP /NP-SUBJ",
        ),
        # The adverb belongs to the clause where it can
        (
            "Þeir sáu húsin hinum megin.",
            "NP-OBJ no_ft_þf_hk /NP-OBJ ADVP ao ao /ADVP",
        ),
        # 'sem fyrr', 'sem áður' as adverbials; 'sem' is still a
        # relative pronoun where a clause follows
        (
            "Íranir hafna því sem fyrr.",
            "NP-OBJ pfn_hk_et_þgf /NP-OBJ ADVP st ao /ADVP",
        ),
        (
            "Maðurinn sem áður var nefndur kom aftur.",
            "NP-SUBJ no_et_nf_kk CP-REL C stt /C IP ADVP ao /ADVP",
        ),
        # 'nú þegar' as a conjunction, and as an adverb
        (
            "Nú þegar hann er farinn kemur nýr leikmaður.",
            "CP-ADV-TEMP C ao st /C IP NP-SUBJ pfn_kk_et_nf /NP-SUBJ",
        ),
        (
            "Hann er nú þegar farinn.",
            "NP-PRD eo eo lo_sb_nf_et_kk /NP-PRD",
        ),
        (
            "Slík miðlun er að meginreglu til ekki leyfileg.",
            "NP-PRD eo eo eo eo lo_sb_nf_et_kvk /NP-PRD",
        ),
        (
            "Þetta kom að mestu leyti frá þeim.",
            "VP so_0_et_p3 /VP ADVP ao ao ao /ADVP PP",
        ),
        # A pronoun or a quantifier with 'slíkur', 'hver' or an adjective
        ("Hann sá eitthvað slíkt.", "NP-OBJ fn_et_þf_hk fn_et_þf_hk /NP-OBJ"),
        ("Hann beitti öðru slíku.", "NP-OBJ fn_et_þgf_hk fn_et_þgf_hk /NP-OBJ"),
        (
            "Flestir hverjir stunda útflutning.",
            "NP-SUBJ lo_sb_ft_nf_kk fn_ft_nf_kk /NP-SUBJ",
        ),
        (
            "Flestir litblindir sjá liti.",
            "NP-SUBJ lo_sb_ft_nf_kk lo_nf_ft_kk /NP-SUBJ",
        ),
        (
            "Hver og einn hópur fær dómara.",
            "NP-SUBJ fn_et_nf_kk st fn_et_nf_kk no_et_nf_kk /NP-SUBJ",
        ),
        (
            "Flestöll þeirra koma.",
            "NP-SUBJ fn_ft_nf_hk NP-POSS pfn_hk_ft_ef /NP-POSS /NP-SUBJ",
        ),
        (
            "Það er alls óvíst hvort hann kemur.",
            "NP-PRD ao lo_sb_nf_et_hk /NP-PRD CP-QUE",
        ),
        (
            "Fréttaritarar vítt og breitt um landið hafa sent okkur myndir.",
            "NP-SUBJ no_ft_nf_kk ao st ao PP P fs_þf /P NP no_et_þf_hk /NP /PP "
            "/NP-SUBJ",
        ),
        # 'það sem eftir lifði' with any noun phrase is an adverbial of
        # time, not a relative clause or the object of the verb
        (
            "Liðið hélt forystunni það sem eftir lifði leiks.",
            "ADVP-TIMESTAMP-REL pfn_hk_nf_et st ao VP so_0_gm_et_p3 /VP "
            "NP no_et_ef_kk /NP /ADVP-TIMESTAMP-REL",
        ),
        (
            "Hann sat inni það sem eftir lifði dags.",
            "ADVP-TIMESTAMP-REL pfn_hk_nf_et st ao VP so_0_gm_et_p3 /VP "
            "no_kk_ef_et /ADVP-TIMESTAMP-REL",
        ),
        # 'það sem eftir var' is a preposition, as 'það sem eftir er'
        (
            "Hann spilar ekki það sem eftir var tímabils.",
            "PP P ao ao ao fs_ef /P NP no_et_ef_hk /NP /PP",
        ),
        # A difference before 'yfir' and 'undir', as before 'á eftir'
        (
            "Stjarnan komst tveimur mörkum yfir.",
            "VP so_0_et_p3 /VP PP to_þgf_ft_hk no_hk_ft_þgf ao /PP",
        ),
        (
            "Hitinn var tveimur gráðum yfir meðallagi.",
            "PP to_þgf_ft_kvk no_kvk_ft_þgf P fs_þgf /P NP no_et_þgf_hk /NP /PP",
        ),
        # Without a difference, 'yfir' is the preposition it was
        (
            "Fáninn blakti yfir húsinu.",
            "VP so_0_et_p3 /VP PP P fs_þgf /P NP no_et_þgf_hk /NP /PP",
        ),
    ):
        s = r.parse_single(sent)
        assert s is not None and s.tree is not None, sent
        assert phrase in s.tree.flat, (sent, s.tree.flat)


def test_verb_and_adjective_frames(r):
    """Verbs that lacked a frame in Verbs.conf, and adjectives with a
    dative experiencer and an infinitive"""
    for sent, phrase in (
        # 'heyra' takes an accusative with an infinitive, as 'sjá' does
        (
            "Ég heyrði hann syngja.",
            "VP so_1_þf_gm_et_p1 /VP IP NP pfn_kk_et_þf /NP VP so_0_nh /VP /IP",
        ),
        # An object and its predicate, as with 'telja'
        (
            "Dómari mat svör þeirra ótrúverðug.",
            "VP so_2_þf_þf_et_p3 /VP NP-IOBJ no_ft_þf_hk NP-POSS pfn_kk_ft_ef "
            "/NP-POSS /NP-IOBJ NP-OBJ lo_sb_ft_þf_hk /NP-OBJ",
        ),
        (
            "Stjórnin rústaði landinu.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ no_et_þgf_hk /NP-OBJ",
        ),
        (
            "Þeim hefur stórfjölgað.",
            "NP-SUBJ pfn_kk_ft_þgf /NP-SUBJ VP-AUX so_et_p3 /VP-AUX VP "
            "so_subj_sagnb_þgf /VP",
        ),
        (
            "Dómstóllinn skilorðsbatt dóminn.",
            "VP so_1_þf_et_p3 /VP NP-OBJ no_et_þf_kk /NP-OBJ",
        ),
        (
            "Þeir vilja einkavæða bankann.",
            "VP so_1_þf_nh /VP NP-OBJ no_et_þf_kk /NP-OBJ",
        ),
        ("Það verður að forgangsraða.", "IP-INF TO nhm /TO VP so_0_nh /VP /IP-INF"),
        ("Hann er að leigja.", "IP-INF TO nhm /TO VP so_0_nh /VP /IP-INF"),
        # 'leigjandi' is still a noun
        (
            "Leigjandi greiðir kostnaðinn.",
            "NP-SUBJ no_et_nf_kk /NP-SUBJ VP VP so_1_þf_et_p3 /VP",
        ),
        (
            "Staðan var jöfn þegar ein mínúta lifði leiks.",
            "VP so_1_ef_et_p3 /VP NP-OBJ no_et_ef_kk /NP-OBJ",
        ),
        ("Hann lifði stríðið.", "VP so_1_þf_et_p3 /VP NP-OBJ no_et_þf_hk /NP-OBJ"),
        (
            "Hann lifði góðu lífi.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ lo_þgf_et_hk no_et_þgf_hk /NP-OBJ",
        ),
        # A dative experiencer with an adjective and an infinitive
        (
            "Honum er ómögulegt að sjá áhættuna.",
            "IP NP-SUBJ pfn_kk_et_þgf /NP-SUBJ VP so_et_p3 /VP NP-PRD "
            "lo_nf_et_hk_sb /NP-PRD /IP IP-INF TO nhm /TO",
        ),
        (
            "Okkur var nauðsynlegt að fara.",
            "IP NP-SUBJ pfn_ft_þgf /NP-SUBJ VP so_et_p3 /VP NP-PRD lo_nf_et_hk_sb "
            "/NP-PRD /IP IP-INF",
        ),
        # 'Því' at the start of such a sentence is 'therefore', not
        # an experiencer
        (
            "Því er ómögulegt að segja til um það.",
            "S-PREFIX C st /C /S-PREFIX S-MAIN IP VP VP so_0_et_p3 /VP",
        ),
    ):
        s = r.parse_single(sent)
        assert s is not None and s.tree is not None, sent
        assert phrase in s.tree.flat, (sent, s.tree.flat)


def test_ambiguous_names(r: Greynir) -> None:
    """A word form in [ambiguous_names] keeps all its meanings in the
    middle of a sentence, where a capitalized word is otherwise a person
    if BÍN has it as a first name"""
    # 'Vestri' is the dative of the first name 'Vestur' (islenska-data
    # 5.0.1), and a football club
    s = r.parse_single("Qarabag komst áfram og Vestri spilar í Lengjudeildinni.")
    assert s is not None and s.tree is not None
    assert (
        "IP NP-SUBJ no_et_nf_kk /NP-SUBJ VP VP so_0_et_p3 /VP PP P fs_þgf /P"
        in s.tree.flat
    )
    s = r.parse_single("Ég gaf Vestri bókina.")
    assert s is not None and s.tree is not None
    assert "NP-IOBJ no_et_þgf_hk /NP-IOBJ NP-OBJ no_et_þf_kvk /NP-OBJ" in s.tree.flat
    # Another name is still a person in the same place
    s = r.parse_single("Qarabag komst áfram og Valur spilar í Lengjudeildinni.")
    assert s is not None and s.tree is not None
    assert "NP-SUBJ person_nf_kk /NP-SUBJ" in s.tree.flat


def test_neuter_person_names(r: Greynir) -> None:
    """BÍN has gender-neutral first names, in the neuter ('Regn',
    'Logn', 'Lauf'): they are person names as others are"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None, text
        return s.tree.flat

    assert "PP P fs_þf /P NP person_þf_hk /NP /PP" in flat("Hún talaði við Regn.")
    assert "NP-SUBJ person_nf_hk /NP-SUBJ" in flat("Í gær kom Regn heim.")
    assert "no_et_nf_kvk NP-POSS person_ef_hk /NP-POSS" in flat("Bók Regns er góð.")
    # The predicate agrees with the name
    assert (
        "IP NP-SUBJ person_nf_hk /NP-SUBJ VP VP-AUX so_et_p3 /VP-AUX "
        "NP-PRD lo_sb_nf_et_hk /NP-PRD"
    ) in flat("Hún sagði að Regn væri ánægt.")
    assert "NP-SUBJ pfn_hk_et_nf person_nf_hk /NP-SUBJ" in flat("Hán Regn er ánægt.")
    # As before, 'hán' can stand with a name of another gender
    assert "NP-SUBJ pfn_hk_et_nf person_nf_kvk /NP-SUBJ" in flat("Hán Alda er ánægt.")
    # A title after the name
    assert "NP-OBJ person_þf_hk p no_et_þf_kk" in flat(
        "Hún hitti Regn, formann félagsins."
    )
    # A patronym of either gender joins a gender-neutral first name,
    # and gives the full name its gender; an unknown surname does not
    s = r.parse_single("Í gær kom Regn Jónsdóttir heim.")
    assert s is not None and s.tree is not None
    assert "NP-SUBJ person_nf_kvk person_nf_kvk /NP-SUBJ" in s.tree.flat
    assert s.tree.persons == ["Regn Jónsdóttir"]
    assert "NP-SUBJ person_nf_kk person_nf_kk /NP-SUBJ" in flat(
        "Í gær kom Regn Jónsson heim."
    )
    assert "NP-SUBJ person_nf_hk person_nf_hk /NP-SUBJ" in flat(
        "Í gær kom Regn Jónsbur heim."
    )
    # At the start of a sentence, where a single ambiguous name is a word
    assert "NP-SUBJ person_nf_kvk person_nf_kvk /NP-SUBJ" in flat(
        "Regn Jónsdóttir kom í gær."
    )
    assert "NP-SUBJ no_et_nf_hk /NP-SUBJ" in flat("Regn féll í gær.")


def test_lookup_cache(r: Greynir, monkeypatch) -> None:
    """GreynirBin.lookup_g() caches its results; callers get lists of
    their own, and the cache is emptied when it is full"""
    from reynir import bindb
    from reynir.bindb import GreynirBin

    db = GreynirBin.get_db()
    words = ["hestur", "Hestur", "borðaði", "síamskattarkjóll", "xyzzyqq", "á"]
    first = [
        db.lookup_g(w, at_sentence_start=start, auto_uppercase=upper)
        for w in words
        for start in (False, True)
        for upper in (False, True)
    ]
    assert any(m for _, m in first)
    assert not db.lookup_g("xyzzyqq")[1]
    # A caller can do what it likes with the list that it gets
    w, m = db.lookup_g("á")
    assert w == "á" and len(m) > 1
    saved = list(m)
    m.clear()
    w, m2 = db.lookup_g("á")
    assert m2 is not m and m2 == saved
    assert any(mm.ordfl == "fs" for mm in m2)
    # The same results again, now from the cache
    again = [
        db.lookup_g(w, at_sentence_start=start, auto_uppercase=upper)
        for w in words
        for start in (False, True)
        for upper in (False, True)
    ]
    assert again == first
    # The flags are part of the key
    assert ("Hestur", True, False) in db._lookup_cache
    assert ("Hestur", False, False) in db._lookup_cache
    # When the cache is full, it is emptied
    monkeypatch.setattr(bindb, "_LOOKUP_CACHE_SIZE", len(db._lookup_cache))
    db.lookup_g("fjall")
    assert list(db._lookup_cache) == [("fjall", False, False)]
    assert db.lookup_g("á")[1] == m2
    # Parsing is not affected by the state of the cache
    s = r.parse_single("Hesturinn borðaði grasið á fjallinu.")
    assert s is not None and s.tree is not None
    flat = s.tree.flat
    db._lookup_cache = dict()
    s = r.parse_single("Hesturinn borðaði grasið á fjallinu.")
    assert s is not None and s.tree is not None and s.tree.flat == flat


def test_simplifier_navigation(r: Greynir) -> None:
    """The Simplifier class walks the tree by itself, instead of through
    the general ParseForestNavigator. The result must be the same."""
    from reynir.simpletree import Simplifier

    class GeneralSimplifier(Simplifier):
        """A derived class is navigated in the general way"""

    sentences = [
        "Konan sem kom í heimsókn í gær ætlar að kaupa nýja íbúð í miðbænum.",
        "Jón Jónsson, sem býr á Laugavegi 26, á 3,4 milljónir króna í banka.",
        "Hún sagði að þau hefðu ekki tekið eftir neinu óvenjulegu 17. júní 2019.",
        "Hvað kostar miðinn?",
    ]
    for text in sentences:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        fast = Simplifier(s.tokens)
        fast.go(s.deep_tree)
        general = GeneralSimplifier(s.tokens)
        general.go(s.deep_tree)
        assert fast.result == general.result
        assert fast.tree.flat == s.tree.flat


def test_adjective_argument_score(r: Greynir) -> None:
    """Adjectives that take a dative argument, and those of them that have
    a $score() in AdjectivePredicates.conf because they are much more
    often attributes of the noun that follows"""
    from reynir.settings import AdjectivePredicates

    assert "þgf" in AdjectivePredicates.ARGUMENTS["vanur"]
    assert "vanur" not in AdjectivePredicates.SCORES
    assert AdjectivePredicates.SCORES["góður"] < 0

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    # The dative is the argument of the adjective
    for text in (
        "Hann er vanur þessu.",
        "Landið er nátengt Evrópusambandinu.",
        "Hún er háð því.",
        "Hann er því samþykkur.",
        "Hann er sammála ráðherra.",
        # Adjectives with a score, with the argument before them...
        "Þetta er Íslandi mikilvægt.",
        "Hún var mér alltaf góð.",
        "Þetta er öllum ljóst.",
        # ...or with an unambiguous dative after them
        "Vísindin eru mikilvæg öllu samfélaginu.",
    ):
        f = flat(text)
        assert "sþgf" in f and "NP-ADP" in f, text
    # The noun is not a dative argument of the adjective before it,
    # although it has the same form in the dative...
    for text in (
        "Þetta er gott lið.",
        "Ferðaþjónusta er mikilvæg atvinnugrein.",
        "Þetta eru erfið verkefni.",
    ):
        f = flat(text)
        assert "sþgf" not in f and "NP-PRD lo_nf" in f, text
    # ...and 'því' is an adverb here
    for text in (
        "Það er því mikilvægt að byrja vel.",
        "Það er því ljóst að þetta gengur ekki.",
    ):
        f = flat(text)
        assert "sþgf" not in f and "NP-PRD eo lo_sb_nf" in f, text
    # 'voða' before a form of 'góður' is an adverb, not a form of the noun
    # 'voði' in the dative (an entry in [ambiguous_phrases])
    f = flat("Þetta er voða gott útivistarsvæði.")
    assert "sþgf" not in f and "NP-PRD eo lo_nf_et_hk no_et_nf_hk" in f
    assert "PP P fs_þgf /P NP no_et_þgf_kk /NP /PP" in flat("Þau voru í voða.")
    # Other entries in Phrases.conf that keep a fixed phrase from being
    # read as the argument of an adjective, or as a noun phrase
    f = flat("Hún var á leið heim.")
    assert "sþgf" not in f and "PP P fs_þgf /P NP no_et_þgf_kvk /NP /PP" in f
    f = flat("Þess vegna er komin krafa um breytingar.")
    assert f.startswith("S0 S-MAIN IP PP NP pfn_hk_et_ef /NP P fs_ef /P /PP")
    f = flat("Það er þess vegna mikilvægt að byrja vel.")
    assert "sþgf" not in f and "PP NP pfn_hk_et_ef /NP P fs_ef /P /PP" in f
    assert "S0-X" not in flat("Það er þess vegna sem ég styð hana.")
    # The score applies in full where the noun after the adjective could be
    # its argument: the noun is the head, also with a dative before
    f = flat("Hún er því góð fyrirmynd annarra.")
    assert "NP-PRD eo lo_nf_et_kvk no_et_nf_kvk NP-POSS" in f and "sþgf" not in f
    assert "NP-PRD eo eo lo_sb_nf_sþgf_et_kk NP-ADP no_et_þgf_hk /NP-ADP" in flat(
        "Brasilíumaðurinn er því afar mikilvægur liðinu."
    )
    # 'þá' after 'enn' is the adverb ('ennþá')...
    assert "NP-PRD eo eo lo_sb_nf_et_kvk /NP-PRD" in flat("Hún er enn þá föst.")
    assert "NP-PRD eo eo no_et_nf_kk /NP-PRD" in flat("Hann er enn þá meðlimur.")
    assert "NP-OBJ eo eo lo_þf_et_kvk no_et_þf_kvk" in flat(
        "Þeir leggja enn þá meiri áherslu á vörnina."
    )
    # ...but not before a relative clause, or in 'enn þá tíð'
    assert "fn_ft_þf_kk CP-REL C stt /C IP" in flat(
        "Hún styður enn þá sem minna mega sín."
    )
    assert "NP-OBJ eo fn_ft_þf_kk CP-REL" in flat(
        "Við þekkjum enn þá sem stóðu að þessu."
    )
    assert "NP-OBJ eo fn_et_þf_kvk no_et_þf_kvk /NP-OBJ" in flat(
        "Ég man enn þá tíð þegar allt var lokað."
    )
    f = flat("Það er eins gott að fara.")
    assert "sþgf" not in f and "NP-PRD eo lo_sb_nf_et_hk /NP-PRD" in f
    f = flat("Hann er því búinn að bæta metið.")
    assert "sþgf" not in f and "NP-PRD eo lo_sb_nf_et_kk /NP-PRD" in f
    # 'hún' is the pronoun, not the noun 'húnn' as the argument of 'búinn'
    # (a preference in Prefs.conf)
    f = flat("Þá er hún búin að finna sér mann.")
    assert "sþgf" not in f and "NP-SUBJ pfn_kvk_et_nf /NP-SUBJ" in f
    # ...but in 'við því búinn að', 'því' is the pronoun and 'við' the preposition
    for text in (
        "Hann er við því búinn að þurfa að fara með skömmum fyrirvara.",
        "Bændur voru samt við því búnir að þurfa að taka féð niður.",
    ):
        f = flat(text)
        assert "sþgf" not in f
        # 'búinn' is the adjective, after the prepositional phrase
        assert "PP P fs_þgf /P NP pfn_hk_et_þgf /NP /PP NP-PRD lo_sb_" in f
    # ...and after a verb in the first person plural, 'við' is the subject
    for text in (
        "Nú erum við því búin að ákveða þetta.",
        "Á morgun verðum við því búin að klára þetta.",
    ):
        f = flat(text)
        assert (
            "VP so_0_ft_p1 /VP NP-SUBJ pfn_ft_nf /NP-SUBJ NP-PRD eo lo_sb_ft_nf_hk"
            in f
        )
    # ...unless the subject is before the verb: then the 'við' after the
    # verb is the preposition
    for text in (
        "Við erum við því búin að þetta verði erfitt.",
        "Þau sögðu að við værum við því búin að tapa.",
        "Við verðum við því búin að þetta verði erfitt.",
    ):
        f = flat(text)
        assert "sþgf" not in f and "NP-SUBJ pfn_ft_nf /NP-SUBJ VP VP so_" in f
        assert "PP P fs_þgf /P NP pfn_hk_et_þgf /NP /PP NP-PRD lo_sb_" in f
    # ...or the clause is a relative clause without its subject
    f = flat("Við sem erum við því búin að fara út bíðum hér.")
    assert "sþgf" not in f
    assert "PP P fs_þgf /P NP pfn_hk_et_þgf /NP /PP NP-PRD lo_sb_ft_nf_hk" in f
    # 'þá' is not the noun 'þá' (a preference with '<<<<' in Prefs.conf)
    for text in (
        "Þá var komin ró á hlutina.",
        "Þá var einnig tilkynnt um slagsmál í miðborginni.",
        "Þá er líka rétt að hafa þetta í huga.",
    ):
        assert flat(text).startswith("S0 S-MAIN IP ADVP ao /ADVP VP")


def test_tha(r: Greynir) -> None:
    """The adverb 'þá' in positions where the sentence had no parse
    unless 'þá' was read as the noun 'þá'"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    def no_noun(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        assert s.terminals is not None
        cats = [t.category for t in s.terminals if t.text.lower() == "þá"]
        assert cats and "no" not in cats
        return s.tree.flat

    # After the verb and its subject, and before a predicate or an object:
    # an adverb of the clause, not a part of the phrase after it
    adv = "ADVP ao /ADVP "
    assert "NP-SUBJ no_ft_nf_kk /NP-SUBJ " + adv + "NP-PRD no_ft_nf_kk /NP-PRD" in (
        no_noun("Eru læknar þá sjúkdómafræðingar?")
    )
    assert adv + "NP-PRD no_et_nf_hk /NP-PRD" in no_noun("Árið 2021 var hann þá barn.")
    assert adv + "NP-OBJ no_et_þf_hk /NP-OBJ" in no_noun(
        "Þar notaði blaðamaður þá tækifærið."
    )
    # After the verb and before its subject
    for text, subj in (
        ("Var þá flokkurinn í skjölunum?", "no_et_nf_kk"),
        ("Er þá kostnaður við Loftbrúna innifalinn.", "no_et_nf_kk"),
        ("Voru þá um 70 hælisleitendur í húsinu.", "ao tala_ft_nf_kk no_ft_nf_kk"),
        ("Geta þá íbúar kynnt sér málið.", "no_ft_nf_kk"),
        ("Höfðu þá tröllin hrellt gesti.", "no_ft_nf_hk"),
        ("Hver var þarna, spurði þá Valur.", "person_nf_kk"),
    ):
        assert adv + "NP-SUBJ " + subj in no_noun(text), text
    # Between 'vera' and an adjective: not one of the adverbs of the adjective
    assert "/VP-AUX " + adv + "NP-PRD lo_sb_nf_et_kk /NP-PRD" in no_noun(
        "Hann var þá ungur."
    )
    assert "/VP-AUX " + adv + "NP-PRD eo eo lo_sb_nf_et_kk /NP-PRD PP P fs_þf" in (
        no_noun("Ég var þá ekki nógu meðvitaður um þetta.")
    )
    assert "/VP-AUX " + adv + "NP-PRD eo lo_sb_nf_et_hk /NP-PRD" in no_noun(
        "Það er þá einkar persónulegt."
    )
    # In a list of noun phrases: 'og þá (einkum) ...'
    assert "C st /C " + adv + "eo person_þf_kk person_þf_kk /NP-OBJ" in no_noun(
        "Hann gagnrýndi ráðamenn, og þá einkum Boris Johnson."
    )
    # 'þá' is the pronoun where it is one
    assert "NP-OBJ fn_ft_þf_kk no_ft_þf_kk /NP-OBJ" in flat("Í gær sá hann þá mennina.")
    # After a comparison phrase at the start of the sentence
    assert "/CP-ADV-CMP ao VP VP so_0_et_p1 /VP NP-SUBJ" in no_noun(
        "Sem varnarmaður þá er ég á því máli."
    )
    no_noun("Líkt og toppliðið þá hefur liðið ekki tapað leik.")
    # 'þess þá heldur' is a phrase
    assert flat("Þess þá heldur er ég þakklát.").startswith(
        "S0 S-MAIN IP ADVP ao ao ao /ADVP"
    )
    # 'þá' as a determiner is still that
    assert "NP fn_et_þf_kvk no_et_þf_kvk" in flat(
        "Hann minnti á þá samþykkt í viðtalinu."
    )
    # Clefts with an adverb or a prepositional phrase
    cleft = "IP NP-SUBJ pfn_hk_nf_et /NP-SUBJ VP so_0_gm_et_p3 /VP "
    assert cleft + "ADVP ao /ADVP CP-REL C st /C IP NP-SUBJ" in flat(
        "Það var þá sem hún kynntist honum."
    )
    assert cleft + "ADVP ao ao /ADVP CP-REL C st /C IP NP-SUBJ" in flat(
        "Það er einmitt þá sem stríðið hefst."
    )
    for text in (
        "Það var þannig sem þetta gerðist.",
        "Það var þar sem hann lærði iðnina.",
        "Það er hér sem við búum.",
    ):
        assert cleft + "ADVP ao /ADVP CP-REL C st /C IP NP-SUBJ" in flat(text), text
    # ...but 'þar sem' and 'þannig' are not clefts elsewhere
    assert "CP-ADV-CAUSE C ao st /C IP" in flat("Það er gott þar sem hann býr.")
    assert "NP-PRD lo_sb_nf_et_hk /NP-PRD CP-THT" in flat(
        "Það var þannig að hann kom ekki."
    )
    assert cleft + "PP NP pfn_hk_et_ef /NP P fs_ef /P /PP CP-REL" in flat(
        "Það er þess vegna sem ég styð hana."
    )
    assert cleft + "PP P fs_þgf /P NP no_et_þgf_hk /NP /PP CP-REL" in flat(
        "Það var hjá fyrirtækinu sem hann lærði iðnina."
    )
    # ...but not where the phrase belongs to a noun phrase
    assert "NP-PRD no_et_nf_kk PP P fs_þgf /P NP no_et_þgf_hk CP-REL" in flat(
        "Það var maður í húsinu sem hún þekkti."
    )


def test_phrase_after_partial_match(r: Greynir) -> None:
    """A phrase that starts inside a failed partial match of another
    phrase is found ('er við' starts 'vera* við hlið' in Phrases.conf)"""
    s = r.parse_single("Hann er hér fyrir neðan.")
    assert s is not None and s.tree is not None
    # 'fyrir neðan' is a static phrase: a single token
    assert any(t.txt == "fyrir neðan" for t in s.tokens)
    s = r.parse_single("Liðið er við því búið að missa leikmenn.")
    assert s is not None and s.tree is not None
    assert "PP P fs_þgf /P NP pfn_hk_et_þgf /NP /PP" in s.tree.flat


def test_impersonal_passive_with_object(r: Greynir) -> None:
    """Impersonal passive where an object in the dative or genitive follows
    the verb, and an adverbial or an expletive is first in the sentence"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    passive = "VP VP-AUX so_et_p3 /VP-AUX VP so_1_þgf_sagnb /VP NP-OBJ "
    for text in (
        "Á morgun er spáð rigningu.",
        "Þá er spáð rigningu.",
        "Samkvæmt kortinu er spáð rigningu.",
        "Í dag var mótmælt hækkunum.",
        "Veðurstofan segir að á morgun sé spáð rigningu.",
    ):
        assert passive + "no_" in flat(text), text
    assert "NP-ES pfn_hk_nf_et /NP-ES " + passive in flat("Það var spáð rigningu.")
    f = flat("Í dag var hent rusli.")
    assert passive + "no_et_þgf_kk /NP-OBJ" in f and "NP-SUBJ" not in f
    assert "VP so_1_ef_sagnb /VP NP-OBJ no_et_ef_hk /NP-OBJ" in flat(
        "Í gær var beðið svars."
    )
    # A noun phrase before the verb is the subject, as before
    assert "NP-SUBJ no_et_þgf_kvk /NP-SUBJ" in flat("Rigningu er spáð á morgun.")
    # A prepositional phrase after the verb is not read as an object
    f = flat("Ekki er vitað nánar um líðan konunnar.")
    assert "NP-OBJ" not in f and "PP P fs_þf /P NP no_et_þf_kvk" in f
    # A wind direction before the object
    wind = "VP so_1_þgf_sagnb /VP ADVP-DIR ao /ADVP-DIR NP-OBJ "
    assert wind + "no_et_þgf_kk /NP-OBJ" in flat("Á morgun er spáð norðan strekkingi.")
    assert wind + "tala_ft_þgf_kk ao tala_ft_þgf_kk no_ft_þgf_kk /NP-OBJ" in flat(
        "Á morgun er spáð norðan 8 til 15 metrum á sekúndu."
    )
    assert wind + "NP-POSS tala p tala mælieining /NP-POSS" in flat(
        "Á morgun er spáð austan 8-13 m/s."
    )
    assert "ADVP-DIR ao st ao /ADVP-DIR NP-OBJ no_et_þgf_kk C st /C no_et_þgf_kk" in flat(
        "Á morgun er spáð vestan og suðvestan kalda eða strekkingi."
    )
    # ...and the same words as prepositions, here and elsewhere
    assert "NP-OBJ no_et_þgf_kvk PP P fs_ef /P NP no_ft_ef_kk /NP /PP /NP-OBJ" in flat(
        "Þá er spáð rigningu sunnan jökla."
    )
    for text, pp in (
        ("Hann býr norðan heiða.", "PP P fs_ef /P NP no_ft_ef_kvk /NP /PP"),
        ("Bærinn er rétt austan Selfoss.", "PP P fs_ef /P NP no_et_ef_kk /NP /PP"),
        ("Þau búa í löndum sunnan Sahara.", "PP P fs_ef /P NP no_et_ef_kvk /NP /PP"),
        ("Hann býr vestan við Hellu.", "PP ao P fs_þf /P NP"),
    ):
        f = flat(text)
        assert pp in f and "eo" not in f, text


def test_adverb_before_prepositional_phrase(r: Greynir) -> None:
    """An adverb and a prepositional phrase between a verb and its complement"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    mid = "/VP ADVP ao /ADVP PP P fs_þgf /P NP no_et_þgf_kvk /NP /PP NP-PRD "
    assert mid + "no_ft_nf_kk /NP-PRD" in flat("Þeir voru þá í raun Þjóðverjar.")
    assert mid + "no_ft_nf_kk /NP-PRD" in flat("Þeir voru nú í raun Þjóðverjar.")
    assert mid + "no_et_nf_kk /NP-PRD" in flat("Hann er líka í raun forstjóri.")
    assert mid + "no_et_nf_kk /NP-PRD" in flat("Hann er ekki í raun forstjóri.")
    assert (
        "VP so_1_þf_et_p3 /VP ADVP ao /ADVP PP P fs_þgf /P NP no_et_þgf_kk /NP /PP "
        "NP-OBJ no_et_þf_kk /NP-OBJ" in flat("Hún borðaði líka í flýti matinn.")
    )


def test_hvad_tha(r: Greynir) -> None:
    """'hvað þá' ('let alone') at the end of a clause"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    assert "CP-ADV-CMP C p fn ao /C NP lo_nf_ft_kk no_ft_nf_kk /NP /CP-ADV-CMP" in flat(
        "Vika er langur tími í pólitík, hvað þá margir mánuðir."
    )
    assert "CP-ADV-CMP C p fn ao /C NP no_et_nf_hk /NP /CP-ADV-CMP" in flat(
        "Hann á ekki bíl, hvað þá hús."
    )
    assert "CP-ADV-CMP C p fn ao /C PP P fs_þgf /P NP no_et_þgf_hk" in flat(
        "Það er erfitt að stofna fyrirtæki, hvað þá í landi sem maður er ekki frá."
    )
    assert "CP-ADV-CMP C p fn ao /C CP-ADV-TEMP C st /C IP" in flat(
        "Þetta er ekkert smáræði, hvað þá þegar kjörsóknin er lítil."
    )
    # 'hvað' is still a question word before 'þá'
    assert "CP-QUE-OBJ NP fn_et_nf_hk /NP IP ADVP ao /ADVP" in flat(
        "Hann spurði hvað þá yrði eftir."
    )



def test_til_with_dative(r: Greynir) -> None:
    """'til stuðnings sjúklingum': a noun in the genitive after 'til' that
    takes the one who benefits in the dative"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    # The dative is not an object of the verb of the main clause
    assert (
        "VP so_lhþt_sb_nf_et_kk /VP PP P fs_ef /P NP no_kk_ef_et "
        "NP no_ft_þgf_kk p no_ft_þgf_kvk C st /C no_et_þgf_hk /NP /NP /PP "
        "/VP /IP /CP-THT"
        in flat(
            "Hún bætti við að hluti ágóðans yrði gefinn til stuðnings "
            "sjúklingum, fjölskyldum og starfsfólki."
        )
    )
    for sent, phrase in (
        (
            "Tónleikar til styrktar fjölskyldunni verða haldnir á morgun.",
            "NP-SUBJ no_ft_nf_kk PP P fs_ef /P NP no_kvk_ef_et "
            "NP no_et_þgf_kvk /NP /NP /PP /NP-SUBJ",
        ),
        (
            "Hann krafðist bóta til handa drengnum.",
            "PP P fs_ef /P NP no_kvk_ef_ft NP no_et_þgf_kk /NP /NP /PP",
        ),
        (
            "Skýrslan liggur til grundvallar frumvarpinu.",
            "VP so_0_et_p3 /VP PP P fs_ef /P NP no_kk_ef_et "
            "NP no_et_þgf_hk /NP /NP /PP",
        ),
        (
            "Flokkurinn bauð fram til höfuðs Gunnari Smára.",
            "PP P fs_ef /P NP no_hk_ef_et NP person_þgf_kk person_þgf_kk /NP /NP /PP",
        ),
        (
            "Lögin voru sett til verndar fiskistofnum.",
            "PP P fs_ef /P NP no_kvk_ef_et NP no_ft_þgf_kk /NP /NP /PP",
        ),
        # A form that is both a dative and a genitive is a dative here...
        (
            "Þeir mótmæltu til stuðnings Úkraínu.",
            "PP P fs_ef /P NP no_kk_ef_et NP no_et_þgf_kvk /NP /NP /PP",
        ),
        # ...but a genitive after a noun that takes the genitive of what
        # the action is directed at ('efling lögreglunnar')
        (
            "Margt hefur verið gert til eflingar lögreglu.",
            "PP P fs_ef /P NP no_et_ef_kvk NP-POSS no_et_ef_kvk /NP-POSS /NP /PP",
        ),
        # Such a noun does take a form that can only be a dative
        (
            "Sjóðurinn var stofnaður til eflingar atvinnulífi í sveitum landsins.",
            "PP P fs_ef /P NP no_kvk_ef_et NP no_et_þgf_hk PP P fs_þgf /P",
        ),
        # A genitive is still a possessor
        (
            "Þetta var gert til stuðnings ríkisstjórnarinnar.",
            "PP P fs_ef /P NP no_et_ef_kk NP-POSS no_et_ef_kvk /NP-POSS /NP /PP",
        ),
        # The dative in front
        (
            "Hún nefndi dæmi máli sínu til stuðnings.",
            "PP NP no_et_þgf_hk fn_et_þgf_hk /NP P fs_ef /P NP no_et_ef_kk /NP /PP",
        ),
        # A time phrase in the dative is not taken
        (
            "Hann kom til aðstoðar tveimur dögum síðar.",
            "PP P fs_ef /P NP no_et_ef_kvk /NP /PP ADVP-DATE-REL "
            "NP to_þgf_ft_kk no_kk_þgf_ft /NP ao /ADVP-DATE-REL",
        ),
    ):
        assert phrase in flat(sent), sent


def test_preposition_of_passive_participle(r: Greynir) -> None:
    """A past participle in the passive has the prepositions of the
    transitive verb: 'gefinn til' as 'gefa e-ð til e-s'"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None
        return s.tree.flat

    # The name is not an object of 'bætti', with 'til' left behind as an adverb
    assert (
        "VP so_0_et_p3 /VP PP P fs_nh /P CP-THT C st /C IP NP-SUBJ no_et_nf_kk "
        "NP-POSS no_et_ef_kk /NP-POSS /NP-SUBJ VP VP-AUX so_et_p3 /VP-AUX "
        "VP so_lhþt_sb_nf_et_kk /VP PP P fs_ef /P NP entity entity entity /NP /PP"
        in flat("Hún bætti við að hluti ágóðans yrði gefinn til NHS Lothian Charity.")
    )
    # The sentence that this came from: three phrases on the participle
    assert (
        "VP so_lhþt_sb_nf_et_kk /VP PP P fs_ef /P NP entity entity entity /NP /PP "
        "PP P ao fs_ef /P NP NP-PREFIX sérnafn /NP-PREFIX no_et_ef_hk /NP /PP "
        "PP P fs_ef /P NP no_kk_ef_et NP no_ft_þgf_kk p no_ft_þgf_kvk C st /C "
        "no_et_þgf_hk /NP /NP /PP /VP /IP /CP-THT"
        in flat(
            "Uppboðshúsið bætti við að hluti ágóðans yrði gefinn til NHS Lothian "
            "Charity fyrir hönd Royal Edinburgh-sjúkrahússins til stuðnings "
            "sjúklingum, fjölskyldum og starfsfólki."
        )
    )
    # In a simple sentence
    assert "VP so_lhþt_sb_nf_et_kk /VP PP P fs_ef /P NP no_et_ef_kk /NP /PP" in flat(
        "Ágóðinn var gefinn til sjóðsins."
    )
    # A verb that takes 'til' as a particle before a clause keeps it
    assert "VP so_1_þf_et_p3 /VP ao CP-THT-OBJ C st /C IP" in flat(
        "Hann lagði til að fundinum yrði frestað."
    )


def test_imperative_with_adverb_or_clause(r: Greynir) -> None:
    """'Vinsamlegast lokaðu dyrunum', and an imperative after a fronted
    adverbial clause: 'Ef þú ert í vafa, hafðu samband'"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None, text
        return s.tree.flat

    for sent, phrase in (
        (
            "Vinsamlegast lokaðu dyrunum.",
            "IP VP ao VP so_1_þgf_bh /VP NP-OBJ no_ft_þgf_kvk /NP-OBJ /VP /IP",
        ),
        (
            "Vinsamlegast bittu hana fast.",
            "IP VP ao VP so_1_þf_bh /VP NP-OBJ pfn_kvk_et_þf /NP-OBJ "
            "ADVP ao /ADVP /VP /IP",
        ),
        (
            "Vinsamlega hafið samband við okkur.",
            "IP VP ao VP so_1_þf_bh /VP NP-OBJ no_et_þf_hk",
        ),
        (
            "Vinsamlegast athugið að lokað er á morgun.",
            "IP VP ao VP so_1_þf_bh /VP CP-THT-OBJ C st /C IP",
        ),
        # After a clause and a comma; the adverb belongs to the imperative
        (
            "Ef þú ert í vafa, vinsamlegast hafðu samband við okkur.",
            "PP P fs_þgf /P NP no_et_þgf_kk /NP /PP /VP /IP /CP-ADV-COND p "
            "VP ao VP so_1_þf_bh /VP NP-OBJ no_et_þf_hk",
        ),
        (
            "Þegar klukkan hringir, opnaðu augun hægt.",
            "S-MAIN IP CP-ADV-TEMP C st /C IP NP-SUBJ no_et_nf_kvk /NP-SUBJ "
            "VP so_0_et_p3 /VP /IP /CP-ADV-TEMP p VP VP so_1_þf_bh /VP "
            "NP-OBJ no_ft_þf_hk /NP-OBJ ADVP ao /ADVP /VP /IP /S-MAIN",
        ),
        (
            "Ef þú ert í efa, þá lofaðu mér því.",
            "/CP-ADV-COND p ao VP VP so_2_þgf_þgf_bh /VP NP-IOBJ pfn_et_þgf /NP-IOBJ",
        ),
        # Without a comma, after the adverb only
        (
            "Ef þið komið endilega látið okkur vita.",
            "VP so_0_ft_p2 /VP /IP /CP-ADV-COND VP ao VP so_bh /VP "
            "NP-OBJ pfn_ft_þf /NP-OBJ VP so_0_nh /VP /VP /IP",
        ),
        # The adverb elsewhere is as it was
        (
            "Þeir eru vinsamlegast beðnir að fylla út eyðublað.",
            "VP-AUX so_ft_p3 /VP-AUX NP-PRD eo lo_sb_nf_ft_kk /NP-PRD IP-INF",
        ),
    ):
        assert phrase in flat(sent), sent

    # A form that can be an imperative in the plural is not one after a clause
    # without a comma
    assert "_bh" not in flat(
        "Mótmælt var við fangelsið, þar sem forsetanum er haldið föngnum."
    )


def test_endurraesa(r: Greynir) -> None:
    """The verb 'endurræsa' takes an object, or none"""

    def flat(text: str) -> str:
        s = r.parse_single(text)
        assert s is not None and s.tree is not None, text
        return s.tree.flat

    for sent, phrase in (
        (
            "Endurræstu tölvuna.",
            "IP VP VP so_1_þf_bh /VP NP-OBJ no_et_þf_kvk /NP-OBJ /VP /IP",
        ),
        (
            "Hann endurræsti tölvuna í gær.",
            "VP VP so_1_þf_et_p3 /VP NP-OBJ no_et_þf_kvk /NP-OBJ",
        ),
        # The object stays with the verb where the bare frame also fits
        (
            "Það er ástæða til að endurræsa þetta samband.",
            "IP-INF TO nhm /TO VP VP so_1_þf_nh /VP "
            "NP-OBJ fn_et_þf_hk no_et_þf_hk /NP-OBJ /VP /IP-INF",
        ),
        ("Nú þarf að endurræsa.", "TO nhm /TO VP so_0_nh /VP"),
        ("Tölvan endurræstist.", "NP-SUBJ no_et_nf_kvk /NP-SUBJ VP so_0_et_p3 /VP"),
    ):
        assert phrase in flat(sent), sent


def test_adjective_predicates_pragmas() -> None:
    """$score() and $error() cannot be combined in AdjectivePredicates.conf,
    in either order"""
    from reynir.basics import ConfigError
    from reynir.settings import AdjectivePredicates, Settings

    for line in (
        "prófaður þgf $error(X) $score(-5)",
        "prófaður þgf $score(-5) $error(X)",
        "prófaður þgf $score(mínus)",
        "prófaður $score(-5)",
    ):
        with pytest.raises(ConfigError):
            Settings._handle_adjective_predicates(line)
    assert "prófaður" not in AdjectivePredicates.ARGUMENTS
    assert "prófaður" not in AdjectivePredicates.SCORES
    assert "prófaður" not in AdjectivePredicates.ERROR_PREPOSITIONS


def _flat(r: Greynir, text: str) -> str:
    s = r.parse_single(text)
    assert s is not None and s.tree is not None, text
    return s.tree.flat


def test_oblique_subjects(r: Greynir) -> None:
    """A subject in an oblique case: with a verb in the middle voice
    ('Honum tókst þetta'), after an auxiliary ('Honum mun takast þetta'),
    in the genitive ('Skjálftans varð vart') and with 'muna'"""
    for sent, phrase in (
        (
            "Honum tókst þetta vel.",
            "NP-SUBJ pfn_kk_et_þgf /NP-SUBJ VP VP so_1_nf_subj_op_þgf /VP "
            "NP-OBJ fn_et_nf_hk /NP-OBJ ADVP ao /ADVP",
        ),
        # The verb agrees with a nominative object in the plural
        (
            "Lögreglu bárust upplýsingar um málið.",
            "NP-SUBJ no_et_þgf_kvk /NP-SUBJ VP so_1_nf_mm_ft_p3 /VP "
            "NP-OBJ no_ft_nf_kvk",
        ),
        (
            "Þeim buðust góðir kostir.",
            "NP-SUBJ pfn_kk_ft_þgf /NP-SUBJ VP so_1_nf_mm_ft_p3 /VP "
            "NP-OBJ lo_nf_ft_kk no_ft_nf_kk /NP-OBJ",
        ),
        (
            "Honum þóttu þeir óþægilegir.",
            "NP-SUBJ pfn_kk_et_þgf /NP-SUBJ VP so_ft_subj_þgf /VP "
            "NP pfn_kk_ft_nf /NP NP-PRD lo_sb_nf_ft_kk /NP-PRD",
        ),
        # After an auxiliary verb: the infinitive decides the case
        (
            "Honum mun takast þetta.",
            "NP-SUBJ pfn_kk_et_þgf /NP-SUBJ VP-AUX so_et_p3 /VP-AUX "
            "VP so_1_nf_subj_nh_þgf /VP NP-OBJ fn_et_nf_hk /NP-OBJ",
        ),
        (
            # 'Þeim mun' is not a noun phrase here
            "Þeim mun bjóðast að koma.",
            "NP-SUBJ pfn_kk_ft_þgf /NP-SUBJ VP-AUX so_et_p3 /VP-AUX "
            "VP so_1_nf_subj_nh_þgf /VP IP-INF-OBJ",
        ),
        (
            "Honum virðist líða vel.",
            "NP-SUBJ pfn_kk_et_þgf /NP-SUBJ VP so_mm_p3_et /VP "
            "VP so_subj_nh_þgf /VP ADVP ao /ADVP",
        ),
        (
            "Mig fór að gruna þetta.",
            "NP-SUBJ pfn_et_þf /NP-SUBJ VP so_gm_p3_et /VP TO nhm /TO "
            "VP so_1_nf_subj_nh_þf /VP",
        ),
        # A subject in the genitive
        (
            "Skjálftans varð vart víða.",
            "NP-SUBJ no_et_ef_kk /NP-SUBJ VP so_gm_p3_et /VP "
            "NP-PRD lo_sb_nf_et_hk /NP-PRD ADVP ao /ADVP",
        ),
        (
            "Í gær varð skjálftans vart víða um land.",
            "VP so_gm_p3_et /VP NP-SUBJ no_et_ef_kk /NP-SUBJ "
            "NP-PRD lo_sb_nf_et_hk /NP-PRD",
        ),
        # 'muna' with the difference as a dative subject
        ("Mjóu munaði.", "NP-SUBJ lo_sb_et_þgf_hk /NP-SUBJ VP so_subj_op_þgf /VP"),
        (
            "Þar munaði litlu að illa færi.",
            "NP-SUBJ lo_sb_et_þgf_hk /NP-SUBJ CP-THT-OBJ C st /C IP",
        ),
        # Verbs that are not oblique-subject verbs are as before
        (
            "Hann undrast þetta.",
            "NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP "
            "NP-OBJ fn_et_þf_hk /NP-OBJ",
        ),
        (
            "Hann virðist glaður.",
            "NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP VP so_mm_et_p3 /VP "
            "NP-PRD lo_sb_nf_et_kk /NP-PRD",
        ),
        (
            "Bréfið barst honum í gær.",
            "NP-SUBJ no_et_nf_hk /NP-SUBJ VP VP so_1_þgf_et_p3 /VP "
            "NP-OBJ pfn_kk_et_þgf /NP-OBJ",
        ),
        (
            "Þetta nægir mér.",
            "NP-SUBJ fn_et_nf_hk /NP-SUBJ VP VP so_1_þgf_et_p3 /VP "
            "NP-OBJ pfn_et_þgf /NP-OBJ",
        ),
        (
            "Hann þarf að fara.",
            "NP-SUBJ pfn_kk_et_nf /NP-SUBJ VP VP so_1_þf_et_p3 /VP IP-INF-OBJ",
        ),
    ):
        assert phrase in _flat(r, sent), sent


def test_clause_without_subject(r: Greynir) -> None:
    """'ef þarf', 'þegar rignir': a clause of a verb alone"""
    for sent, phrase in (
        (
            "Við hjálpum ef þarf.",
            "CP-ADV-COND C st /C IP VP so_gm_p3_et /VP /IP /CP-ADV-COND",
        ),
        (
            "Við komum ef rignir.",
            "CP-ADV-COND C st /C IP VP so_gm_p3_et /VP /IP /CP-ADV-COND",
        ),
        # With an infinitive, 'þurfa' is an ordinary verb
        (
            "Þetta er það sem þarf að gera strax.",
            "CP-REL C stt /C IP VP VP so_1_þf_et_p3 /VP IP-INF-OBJ TO nhm /TO",
        ),
    ):
        assert phrase in _flat(r, sent), sent
    for sent in (
        "Hann gerði það sem þurfti.",
        "Hann hjálpar eins og þarf.",
        "Þegar kólnar fara fuglarnir.",
    ):
        _flat(r, sent)


def test_pronoun_with_sjalfur(r: Greynir) -> None:
    """'hann sjálfur', 'hana sjálfa', 'mig allan'"""
    for sent, phrase in (
        ("Hann sjálfur kom.", "NP-SUBJ pfn_kk_et_nf fn_et_nf_kk /NP-SUBJ"),
        (
            "Ég talaði við hana sjálfa.",
            "PP P fs_þf /P NP pfn_kvk_et_þf fn_et_þf_kvk /NP /PP",
        ),
        (
            "Ég legg mig allan fram.",
            "NP-OBJ pfn_et_þf fn_et_þf_kk /NP-OBJ ADVP ao /ADVP",
        ),
    ):
        assert phrase in _flat(r, sent), sent
    _flat(r, "Bréfið var honum sjálfum ætlað.")


def test_dash_and_colon_before_phrase(r: Greynir) -> None:
    """A dash or a colon before a prepositional phrase that adds to the
    one before it, and a noun phrase with a colon before a sentence"""
    for sent, phrase in (
        (
            "Hann býr á Íslandi - í Reykjavík.",
            "PP P fs_þgf /P NP no_et_þgf_hk /NP /PP p "
            "PP P fs_þgf /P NP no_et_þgf_kvk /NP /PP /VP",
        ),
        (
            "Þetta gerðist á einum stað: í Reykjavík.",
            "NP fn_et_þgf_kk no_et_þgf_kk /NP /PP p "
            "PP P fs_þgf /P NP no_et_þgf_kvk /NP /PP /VP",
        ),
        (
            "Niðurstaða dómsins: Maðurinn var sýknaður.",
            "S-PREFIX no_et_nf_kvk NP-POSS no_et_ef_kk /NP-POSS p /S-PREFIX "
            "S-MAIN IP NP-SUBJ no_et_nf_kk /NP-SUBJ",
        ),
    ):
        assert phrase in _flat(r, sent), sent
    _flat(r, "Þetta er bíll hennar - og hans.")


def test_passive_infinitive_and_small_gaps(r: Greynir) -> None:
    """'að vera settur í bann', 'slíkt hið sama', 'Dagný' with a family
    name, 'nokkru síðar'"""
    for sent, phrase in (
        (
            "Hann óttast að vera settur í bann.",
            "IP-INF TO nhm /TO VP VP so_nh /VP VP so_lhþt_sb_nf_et_kk /VP "
            "PP P fs_þf /P NP no_et_þf_hk /NP /PP /VP /IP-INF",
        ),
        (
            "Hann gerði slíkt hið sama.",
            "NP-OBJ fn_et_hk_þf gr_et_þf_hk fn_et_þf_hk /NP-OBJ",
        ),
        (
            "Dagný Heiðdal kom í gær.",
            "NP-SUBJ person_nf_kvk person_nf_kvk /NP-SUBJ",
        ),
        # The difference before a comparative or 'áður'
        (
            "Nokkru síðar kom hann.",
            "IP ADVP fn_et_þgf_hk ao_mst /ADVP VP VP so_0_et_p3 /VP "
            "NP-SUBJ pfn_kk_et_nf /NP-SUBJ",
        ),
        (
            "Hann er litlu eldri en ég.",
            "VP-AUX so_et_p3 /VP-AUX NP-PRD lo_sb_hk_þgf_et lo_mst_nf_et_kk",
        ),
        ("Hann kom nokkru áður.", "VP so_0_et_p3 /VP ADVP fn_et_þgf_hk ao /ADVP"),
        # 'vel' is an adverb, not the noun
        (
            "Hann gerði þetta vel.",
            "NP-OBJ fn_et_þf_hk /NP-OBJ ADVP ao /ADVP",
        ),
        # A dative object stays one
        (
            "Hann breytti litlu.",
            "VP so_1_þgf_et_p3 /VP NP-OBJ lo_sb_et_þgf_hk /NP-OBJ",
        ),
    ):
        assert phrase in _flat(r, sent), sent
