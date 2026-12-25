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
        ("composed of INDU'SIA, or the petrified larva-cases of insects", "composed of indusia, or the petrified larva-cases of insects"),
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
        ("hither", "adv: to this place; adj: toward the speaker, nearer"),
    ],
)
def test_headwords_and_the_words_derived_under_them_are_defined(word, expected):
    assert chambers.meanings([BOOK])[word] == expected, f"{word} should be read out of its entry"


@pytest.mark.parametrize("absent", ["amissibility", "amissible", "amir", "geog", "illustration", "abaci", "abalienate"])
def test_what_has_no_definition_of_its_own_is_left_out(absent):
    assert absent not in chambers.meanings([BOOK]), f"{absent} is only named, never explained"


def test_words_spelt_alike_share_one_footnote():
    sallow = "\r\n\r\n".join(
        [
            "SALLOW, sal'[=o], _n._ a tree or low shrub of the willow kind--(_Scot._)\r\nSAUCH.--_adj._ SALL'OWY, abounding in sallows.",
            "SALLOW, sal'[=o], _adj._ of a pale, yellowish colour.--_v.t._ to tinge with\r\na sallow colour.",
        ]
    )
    assert chambers.meanings([sallow])["sallow"] == (
        "noun: a tree or low shrub of the willow kind; adj: of a pale, yellowish colour; verb: to tinge with a sallow colour"
    ), "each entry for a spelling should add its senses, up to three, without the notes after a dash"


def test_a_word_named_under_another_entry_is_defined_there():
    whiles = "WHILE, hw[=i]l, _n._ a space of time.--_conjs._ WHILE, WHILST, as long as: at\r\nthe same time that."
    found = chambers.meanings([whiles])
    assert found["whilst"] == "conj: as long as, at the same time that", "whilst has no entry of its own"
    assert found["while"] == "noun: a space of time; conj: as long as, at the same time that", "and while gains the sense"


@pytest.mark.parametrize(
    ("name", "meaning", "expected"),
    [
        ("unfelt", "adj: not felt", True),
        ("impolite", "adj: not polite", True),
        ("snagger", "noun: the tool for this", True),
        ("abactor", "noun: one who does this", True),
        ("quayd", "adj: the same, quelled", True),
        ("gamester", "noun: one viciously addicted to gambling, a gambler", False),
        ("unkempt", "adj: not combed, rough", False),
        ("gratulation", "noun: congratulation", False),
        ("hither", "adv: to this place", False),
    ],
)
def test_a_definition_that_tells_nothing_on_its_own_is_recognised(name, meaning, expected):
    assert chambers.says_nothing(name, meaning) is expected, f"{name}: {meaning!r} should {'be' if expected else 'not be'} dropped"


def test_a_cross_reference_points_at_the_entry_it_names():
    book = "\r\n\r\n".join([ABALIENATE, "ALIENATE, [=a]l'yen-[=a]t, _v.t._ to transfer a right or title to another."])
    assert chambers.meanings([book])["abalienate"] == "=alienate", "'Same as' should lead to the word that is defined"


def test_a_cross_reference_to_nothing_is_dropped():
    chain = "\r\n\r\n".join([ABALIENATE, "ALIENATE, [=a]l'yen-[=a]t, _v.t._ Same as ESTRANGE."])
    assert chambers.meanings([chain]) == {}, "a reference to an undefined word, or to another reference, explains nothing"


def test_trivial_entries_are_left_out_of_the_meanings():
    book = "\r\n\r\n".join(["UNFELT, un-felt', _adj._ not felt.", "SNAG, snag, _n._ a sharp point.--_n._ SNAG'GER, the tool for this."])
    assert chambers.meanings([book]) == {"snag": "noun: a sharp point"}, "only entries that say something should be kept"
