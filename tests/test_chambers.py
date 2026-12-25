import pytest

from hardwords import chambers

ABACUS = (
    "ABACUS, ab'a-kus, _n._ a counting-frame or table: (_archit._) a level\r\n"
    "tablet on the capital of a column:--_pl._\r\n"
    "AB'AC[=I].--_ns._ ABACIS'CUS, ABAC'ULUS, dims. of ABACUS; AB'ACIST, one who\r\n"
    "counts with the abacus. [L.--Gr. _abax_, _abakos_, a board for reckoning\r\non.]"
)
AMID = (
    "AMID, a-mid', AMIDST, a-midst', _prep._ in the middle or midst:\r\n"
    "among.--_adv._ AMID'MOST (_W. Morris_), in the very middle of.--_adv._ and\r\n"
    "_n._ AMID'SHIPS, half-way between the stem and stern of a ship, [_a_, on,\r\nand MID.]"
)
AMISS = "AMISS, a-mis', _adj._ in error: wrong.--_adv._ in a faulty manner.--_n._\r\nAMISS'IBILITY.--_adjs._ AMISS'IBLE; AMISS'ING."
ABATE = "ABATE, a-b[=a]t', _v.t._ to lessen: to deduct (with _of_): to mitigate.--_v.i._ to grow less.--_v.t._ to beat down."
ABALIENATE = "ABALIENATE, ab-[=a]l'yen-[=a]t, _v.t._ Same as ALIENATE."
AMIR = "AMIR, a-m[=e]r'. Same as AMEER."
FRONT_MATTER = "  _geog._                   geography.\r\n  _geol._                   geology."
HITHER = "HITHER, hi_th_'[.e]r, _adv._ to this place.--_adj._ toward the speaker: nearer."
BOOK = "\r\n\r\n".join([FRONT_MATTER, ABACUS, "[Illustration]", AMID, AMISS, ABATE, ABALIENATE, AMIR, HITHER])


@pytest.mark.parametrize(
    ("written", "expected"),
    [("AB'ACIST", "abacist"), ("AB[=A]'SED", "abased"), ("AMID'MOST (_W. Morris_)", "amidmost"), ("ABAC'ULUS, ", "abaculus")],
)
def test_a_printed_name_is_reduced_to_the_plain_word(written, expected):
    assert chambers.name_of(written) == expected, "stress marks, vowel marks and bracketed notes should be dropped"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a counting-frame or table: (_archit._) a level tablet", "a counting-frame or table, a level tablet"),
        ("to lessen: to deduct (with _of_): to mitigate.", "to lessen, to deduct, to mitigate"),
        ("Same as ALIENATE.", "Same as alienate"),
        ("one who counts; a reckoner", "one who counts, a reckoner"),
    ],
)
def test_a_definition_is_written_as_one_plain_line(text, expected):
    assert chambers.said(text) == expected, "field labels and italics should go, and senses be divided by commas"


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("abacus", "noun: a counting-frame or table, a level tablet on the capital of a column"),
        ("abacist", "noun: one who counts with the abacus"),
        ("abaciscus", "noun: dims. of abacus"),
        ("amid", "prep: in the middle or midst, among"),
        ("amidst", "prep: in the middle or midst, among"),
        ("amidmost", "adv: in the very middle of"),
        ("amidships", "adv: half-way between the stem and stern of a ship"),
        ("amiss", "adj: in error, wrong; adv: in a faulty manner"),
        ("abate", "verb: to lessen, to deduct, to mitigate; verb: to grow less"),
        ("abalienate", "verb: Same as alienate"),
        ("hither", "adv: to this place; adj: toward the speaker, nearer"),
    ],
)
def test_headwords_and_the_words_derived_under_them_are_defined(word, expected):
    assert chambers.meanings([BOOK])[word] == expected, f"{word} should be read out of its entry"


@pytest.mark.parametrize("absent", ["amissibility", "amissible", "amir", "geog", "illustration", "abaci"])
def test_what_has_no_definition_of_its_own_is_left_out(absent):
    assert absent not in chambers.meanings([BOOK]), f"{absent} is only named, never explained"


def test_the_first_part_to_define_a_word_is_kept():
    assert chambers.meanings([AMISS, "AMISS, a-mis', _n._ something else."])["amiss"].startswith("adj"), (
        "a later entry for the same word should not replace the first"
    )
