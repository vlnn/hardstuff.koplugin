import gzip
import io
import struct
import zipfile

import pytest

from hardwords import stardict

ARTICLES = [
    ("ABAFT", "<b>ABAFT</b> This word, generally distinguished by <i>aft</i>, is the hinder part of a ship; or towards the stern."),
    ("COOP, OR FISH-COOP", "<b>COOP, OR FISH-COOP</b> A hollow vessel made with twigs, with which fish are taken. (<i>See</i> HEN-COOP.)"),
    ("COOTH", "<b>COOTH</b> <i>See</i> CUTH."),
    ("FUTTOCK", "<b>FUTTOCK</b> One of the crooked timbers &amp; ribs of a ship."),
    ("FUTTOCK", "<b>FUTTOCK</b> A second article under the same word."),
    ('"A', '<b>"A</b> gallant curtle-ax upon my thigh."'),
]
SYNONYMS = [("FOOTHOOK", 3)]


def packed(articles=ARTICLES, synonyms=SYNONYMS) -> bytes:
    body, index, at = b"", b"", 0
    for word, text in articles:
        raw = text.encode("utf-8")
        index += word.encode("utf-8") + b"\0" + struct.pack(">II", at, len(raw))
        body, at = body + raw, at + len(raw)
    also = b"".join(word.encode("utf-8") + b"\0" + struct.pack(">I", number) for word, number in synonyms)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as made:
        made.writestr("book/book.ifo", "StarDict's dict ifo file\nsametypesequence=h\n")
        made.writestr("book/book.idx", index)
        made.writestr("book/book.dict.dz", gzip.compress(body))
        made.writestr("book/book.syn", also)
    return archive.getvalue()


def test_articles_are_read_in_the_order_of_the_index():
    read = stardict.articles(packed())
    assert [word for word, _ in read][:3] == ["ABAFT", "COOP, OR FISH-COOP", "COOTH"], "each index entry should give its headword"
    assert read[3][1] == ARTICLES[3][1], "and the text its offset and size point at"


def test_synonyms_point_at_their_article():
    assert stardict.synonyms(packed()) == [("FOOTHOOK", 3)], "a synonym should name the article it stands for by its number"


@pytest.mark.parametrize(
    ("headword", "expected"),
    [("ABAFT", ["abaft"]), ("COOP, OR FISH-COOP", ["coop"]), ("MIZEN, OR MIZZEN", ["mizen", "mizzen"]), ('"A', []), ("ABOUT SHIP", [])],
)
def test_a_headword_gives_the_plain_words_it_can_be_found_by(headword, expected):
    assert stardict.names(headword) == expected, "only one-word, lower-cased names can be tapped on a page"


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        (ARTICLES[0][1], "This word, generally distinguished by aft, is the hinder part of a ship, or towards the stern."),
        (ARTICLES[1][1], "A hollow vessel made with twigs, with which fish are taken."),
        (ARTICLES[3][1], "One of the crooked timbers & ribs of a ship."),
        (ARTICLES[2][1], ""),
        (
            "<b>CAPSTAN, CABESTAN,</b> &amp;c. A mechanical arrangement for lifting great weights.",
            "A mechanical arrangement for lifting great weights.",
        ),
    ],
)
def test_an_article_becomes_one_plain_line(html, expected):
    assert stardict.meaning(html) == expected, "the headword, tags, cross-references and semicolons should be gone"


def test_each_word_gets_the_first_article_written_for_it():
    assert stardict.meanings(packed()) == {
        "abaft": "This word, generally distinguished by aft, is the hinder part of a ship, or towards the stern.",
        "coop": "A hollow vessel made with twigs, with which fish are taken.",
        "futtock": "One of the crooked timbers & ribs of a ship.",
        "foothook": "One of the crooked timbers & ribs of a ship.",
    }, "bare cross-references and quotations should be left out, and a synonym should share its article"


def test_a_long_article_is_cut_to_fit_a_footnote():
    long = [("XEBEC", "<b>XEBEC</b> " + "A small three-masted vessel of the Mediterranean distinguished by its rig " * 4)]
    assert len(stardict.meanings(packed(long, []))["xebec"]) <= 141, "a footnote line should stay short"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "The left side of a ship. The Italians derive starboard from questa borda.",
            "The left side of a ship. The Italians derive starboard from questa borda.",
        ),
        ("The lowest deck of a ship of war. It was formerly called over-lop.", "The lowest deck of a ship of war."),
        (
            "A rating for a petty officer, who repairs casks, &c. He also makes them.",
            "A rating for a petty officer, who repairs casks, &c.",
        ),
        ("One sentence only", "One sentence only"),
    ],
)
def test_a_footnote_takes_the_opening_of_an_article(text, expected):
    assert stardict.opening(text) == expected, "the first sentence should do, unless it is too short to say anything"
