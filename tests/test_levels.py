import io
import zipfile

import pytest

from hardwords import levels as hardwords

CEFRJ = (
    "headword,pos,CEFR,CoreInventory 1,CoreInventory 2,Threshold\n"
    "a.m./A.M./am/AM,adverb,A1,,,\n"
    "according to,preposition,A2,,,\n"
    "bear,noun,A2,,,\n"
    "bear,verb,B2,,,\n"
    "big,adjective,A1,,,\n"
    "color/colour,noun,A1,,,\n"
    "go,verb,A1,,,\n"
    "seek,verb,B2,,,\n"
    "soon,adverb,A1,,,\n"
    "weary,adjective,B2,,,\n"
)
OCTANOVE = "headword,pos,CEFR,notes\ncloak,noun,C1,\nlaud ,verb,C2,\nseek,verb,C1,\nbeautiful,adjective,C1,\n"


@pytest.mark.parametrize(
    ("headword", "expected"),
    [
        ("abandon", ["abandon"]),
        ("color/colour", ["color", "colour"]),
        ("a.m./A.M./am/AM", ["am"]),
        ("according to", ["according", "to"]),
        ("check-in desk/check-in", ["check-in", "desk"]),
        ("laud ", ["laud"]),
        ("brother-in-law", ["brother-in-law"]),
        ("cafe/café", ["cafe", "café"]),
        ("CD-ROM", ["cd-rom"]),
    ],
)
def test_a_headword_gives_each_one_word_spelling(headword, expected):
    assert hardwords.spellings(headword) == expected, "spellings should be split at the slash and lowered, and a phrase gives its words"


@pytest.mark.parametrize(
    ("adjective", "expected"),
    [
        ("big", ("bigger", "biggest")),
        ("large", ("larger", "largest")),
        ("weary", ("wearier", "weariest")),
        ("narrow", ("narrower", "narrowest")),
        ("grey", ("greyer", "greyest")),
        ("new", ("newer", "newest")),
        ("beautiful", ()),
    ],
)
def test_a_short_adjective_is_graded(adjective, expected):
    assert hardwords.graded(adjective) == expected, "short adjectives should take -er and -est; long ones take more and most"


@pytest.mark.parametrize(
    ("lemma", "form"),
    [("go", "went"), ("seek", "sought"), ("be", "were"), ("child", "children"), ("good", "better"), ("old", "eldest")],
)
def test_irregular_forms_are_known_by_their_lemma(lemma, form):
    assert form in hardwords.irregular()[lemma], f"{form} should be listed as a form of {lemma}"


@pytest.mark.parametrize(
    ("form", "level"),
    [
        ("bear", 2),
        ("bore", 2),
        ("seek", 4),
        ("sought", 4),
        ("went", 1),
        ("bigger", 1),
        ("weariest", 4),
        ("colour", 1),
        ("cloak", 5),
        ("laud", 6),
        ("am", 1),
        ("according", 2),
        ("sooner", 1),
        ("cannot", 1),
        ("fourth", 1),
    ],
)
def test_a_form_is_as_easy_as_its_easiest_reading(form, level):
    assert hardwords.levels_of([CEFRJ, OCTANOVE])[form] == level, f"{form} should carry the lowest level any of its lemmas has"


@pytest.mark.parametrize("absent", ["according to", "beautifuler", "headword"])
def test_phrases_and_made_up_forms_stay_out(absent):
    assert absent not in hardwords.levels_of([CEFRJ, OCTANOVE]), f"{absent} should not be a row of the table"


def test_the_table_is_one_sorted_row_per_form():
    assert hardwords.table({"seek": 4, "am": 1, "cloak": 5}) == "am\t1\ncloak\t5\nseek\t4\n", "rows should be form, tab, level, in order"


def test_the_words_file_is_made_from_what_was_fetched(tmp_path):
    answers = {hardwords.SOURCES[0]: CEFRJ, hardwords.SOURCES[1]: OCTANOVE}
    written = hardwords.made(tmp_path / "plugin" / "words.tsv", answers.__getitem__)
    rows = dict(line.split("\t") for line in written.read_text(encoding="utf-8").splitlines())
    assert rows["sought"] == "4" and rows["cloak"] == "5", "both lists should end up in the one file the plugin reads"


def test_local_lists_are_read_in_place_of_the_download(tmp_path):
    (tmp_path / "mine.csv").write_text(OCTANOVE, encoding="utf-8")
    chosen = hardwords.arguments(["--from", str(tmp_path / "mine.csv"), "--to", str(tmp_path / "words.tsv"), "--no-definitions"])
    hardwords.main_with(chosen)
    assert "cloak\t5" in (tmp_path / "words.tsv").read_text(encoding="utf-8"), "a list given by path should be used as it is"
    assert not (tmp_path / "glosses.tsv").exists(), "no hints should be made when they are not wanted"


def wordnet_archive() -> bytes:
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr(
            "wordnet/index.sense", "cloak%1:06:00:: 03045337 1 2\nzephyr%1:19:00:: 11525955 1 0\ngo%2:38:00:: 01835496 1 500\n"
        )
        archive.writestr(
            "wordnet/data.noun",
            "03045337 06 n 01 cloak 0 000 | anything that covers or conceals  \n11525955 19 n 01 zephyr 0 000 | a slight wind  \n",
        )
        archive.writestr("wordnet/data.verb", "01835496 38 v 01 go 0 000 | change location  \n")
    return packed.getvalue()


def test_definitions_are_written_beside_the_levels_in_byte_order(tmp_path):
    words = hardwords.written(tmp_path / "words.tsv", "cloak\t5\ngo\t1\n")
    hints = hardwords.explained(words, wordnet_archive())
    assert hints == tmp_path / "glosses.tsv", "the hints should sit beside the levels"
    assert hints.read_text(encoding="utf-8") == "cloak\tnoun: anything that covers or conceals\nzephyr\tnoun: a slight wind\n", (
        "hard and unlisted words should get a definition, easy ones none, sorted so the plugin can find them"
    )


@pytest.mark.parametrize(
    ("lemma", "expected"),
    [
        ("seek", ("sought",)),
        ("behold", ("beheld",)),
        ("foresee", ("foresaw", "foreseen")),
        ("waylay", ("waylaid",)),
        ("repay", ("repaid",)),
        ("understand", ("understood",)),
        ("believe", ()),
        ("walk", ()),
    ],
)
def test_a_compound_of_an_irregular_verb_bends_the_same_way(lemma, expected):
    assert hardwords.strong_forms(lemma, hardwords.irregular()) == expected, f"{lemma} should give {expected}"


def test_an_irregular_form_points_to_the_word_that_is_defined():
    glosses = {"goose": "noun: a web-footed bird", "behold": "verb: see with attention", "wind": "verb: coil", "wound": "noun: an injury"}
    assert hardwords.aliases(glosses) == {"geese": "=goose", "beheld": "=behold"}, (
        "each irregular form should lead to its lemma, unless the form has a definition of its own"
    )


def test_aliases_are_written_among_the_definitions(tmp_path):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr("oewn/index.sense", "goose%1:05:00:: 01858313 1 0\n")
        archive.writestr("oewn/data.noun", "01858313 05 n 01 goose 0 000 | a web-footed long-necked bird  \n")
    words = hardwords.written(tmp_path / "words.tsv", "bird\t1\n")
    assert hardwords.explained(words, packed.getvalue()).read_text(encoding="utf-8") == (
        "geese\t=goose\ngoose\tnoun: a web-footed long-necked bird\n"
    ), "the plugin should find geese beside goose"


LEVELLED = {"sheet": 2, "bear": 4}


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("futtock", "sea: a crooked timber of a ship"),
        ("bear", "verb: carry; sea: to bear up is to put the helm up"),
        ("sheet", None),
    ],
)
def test_another_dictionary_adds_its_sense_after_the_others(word, expected):
    meanings = {"futtock": "a crooked timber of a ship", "bear": "to bear up is to put the helm up", "sheet": "a rope fastened to a sail"}
    added = hardwords.with_more({"bear": "verb: carry"}, meanings, "sea", LEVELLED)
    assert added.get(word) == expected, f"{word} should give {expected!r}: an easy word is never marked, so it needs no sense"


def test_more_dictionaries_are_named_with_their_labels(tmp_path):
    (tmp_path / "sea.zip").write_bytes(b"zipped")
    assert hardwords.labelled([f"sea={tmp_path / 'sea.zip'}"]) == [("sea", b"zipped")], (
        "each should be read under the label before the equals sign"
    )


@pytest.mark.parametrize(
    ("word", "expected"),
    [("amid", "prep: in the middle"), ("bear", "verb: carry"), ("sheet", None)],
)
def test_an_older_dictionary_defines_only_what_is_still_undefined(word, expected):
    older = {"amid": "prep: in the middle", "bear": "verb: to carry or support", "sheet": "noun: a large, thin piece of anything"}
    assert hardwords.with_fallback({"bear": "verb: carry"}, older, LEVELLED).get(word) == expected, (
        f"{word} should give {expected!r}: the wordnet comes first, and easy words need nothing"
    )


def test_the_fallback_reaches_the_definitions_file(tmp_path):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr("oewn/index.sense", "goose%1:05:00:: 01858313 1 0\n")
        archive.writestr("oewn/data.noun", "01858313 05 n 01 goose 0 000 | a web-footed long-necked bird  \n")
    words = hardwords.written(tmp_path / "words.tsv", "bird\t1\n")
    older = ["AMID, a-mid', _prep._ in the middle or midst: among."]
    assert "amid\tprep: in the middle or midst, among\n" in hardwords.explained(words, packed.getvalue(), fallback=older).read_text(
        encoding="utf-8"
    ), "a word only the older dictionary knows should be defined from it"
