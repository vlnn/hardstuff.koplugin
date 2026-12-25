import io
import zipfile

import pytest

from hardwords import wordnet

SENSES = (
    "weary%2:29:00:: 00075021 1 1\n"
    "weary%3:00:00:: 02432428 1 4\n"
    "weary%2:29:01:: 00076114 2 0\n"
    "sallow%1:20:00:: 12728656 1 0\n"
    "sallow%3:00:00:unhealthy:00 02545689 1 0\n"
    "ponder%2:31:00:: 00630380 1 9\n"
    "wear_out%2:29:00:: 00075021 1 0\n"
    "'hood%1:15:00:: 08641944 1 0\n"
)
ADJECTIVES = (
    "  1 This software and database is being provided to you\n"
    '02432428 00 a 02 weary 0 aweary 0 001 & 02431728 a 0000 | physically and mentally fatigued; "you look weary"  \n'
    "02545689 00 s 02 sallow 0 sickly(p) 0 001 & 02545023 a 0000 | unhealthy looking  \n"
)
VERBS = (
    '00075021 29 v 02 tire 1 weary 0 000 02 + 09 00 | exhaust or get tired through overuse; "We wore ourselves out"  \n'
    "00630380 31 v 06 chew_over 0 think_over 0 meditate 0 ponder 0 reflect 2 mull 0 000 02 + 08 00 + 02 00 | "
    'reflect deeply on a subject; "I mulled over the events of the afternoon"  \n'
)
LEVELS = {"weary": 4, "ponder": 4, "reflect": 3, "think": 1, "sickly": 6}


NOUNS = "12728656 20 n 01 sallow 0 000 | a willow of the Old World  \n"


def files() -> dict:
    return {"index.sense": SENSES, "data.adj": ADJECTIVES, "data.verb": VERBS, "data.noun": NOUNS, "data.adv": ""}


def kinds_of(lemma: str) -> list:
    return wordnet.worth_showing(wordnet.ranked_senses(SENSES)[lemma])


def test_the_sense_met_most_often_comes_first():
    assert kinds_of("weary")[0] == ("a", "02432428"), "the sense counted most in tagged text should lead"


def test_other_senses_are_shown_only_when_they_were_ever_met():
    assert kinds_of("weary") == [("a", "02432428"), ("v", "00075021")], "a sense never counted in tagged text should be left out"


def test_a_word_never_counted_shows_its_first_sense_of_each_kind_adjective_first():
    assert kinds_of("sallow") == [("a", "02545689"), ("n", "12728656")], "with no counts to go by, each part of speech should have its say"


def test_no_more_senses_are_shown_than_fit_a_popup():
    senses = [(-count, 1, 0, "n", str(count)) for count in (9, 7, 5, 3, 1)]
    assert len(wordnet.worth_showing(sorted(senses))) == 3, "a footnote should stay short"


@pytest.mark.parametrize("lemma", ["wear_out", "'hood"])
def test_phrases_and_clipped_words_have_no_sense(lemma):
    assert lemma not in wordnet.ranked_senses(SENSES), f"{lemma} is not one plain word and should be left out"


def test_a_synset_is_its_words_and_its_gloss():
    words, gloss = wordnet.synsets(ADJECTIVES)["02545689"]
    assert words == ["sallow", "sickly"], "the words of a synset should be read without their position markers"
    assert gloss.strip() == "unhealthy looking", "what follows the bar should be the gloss"


@pytest.mark.parametrize(
    ("gloss", "expected"),
    [
        ('physically and mentally fatigued; "you look weary"', "physically and mentally fatigued"),
        ("(usually followed by `to') having the means; able", "having the means"),
        ("a strong wind", "a strong wind"),
    ],
)
def test_a_definition_is_the_gloss_without_examples_and_asides(gloss, expected):
    assert wordnet.definition_of(gloss) == expected, "examples, bracketed asides and second definitions should be dropped"


@pytest.mark.parametrize(
    ("definition", "expected"),
    [
        ("laugh boisterously", "laugh boisterously"),
        ("tediously repetitious or lacking in variety", "tediously repetitious"),
        ("a platform built out from the shore into the water", "a platform built out from the shore…"),
        ("someone who travels widely, often on foot, and far", "someone who travels widely"),
    ],
)
def test_a_long_definition_is_cut_at_a_clause_or_marked_as_cut(definition, expected):
    assert wordnet.shortened(definition, 40) == expected, "a definition over the limit should end at a clause, or say it was cut"


def test_a_definition_is_not_cut_down_to_its_first_few_words():
    long = (
        "one of those who celebrated the Paschal festival on the 14th day of Nisan without regard to the day of the week "
        "it fell upon in that year and so differed from the western churches"
    )
    cut = wordnet.shortened(long)
    assert cut.startswith("one of those who celebrated the Paschal festival"), (
        "a clause ending in the first half of the room says too little"
    )
    assert len(cut) >= 70, "so the definition should be cut later than that"


def test_a_definition_that_fits_a_popup_is_kept_whole():
    whole = "a platform built out from the shore into the water and supported by piles"
    assert wordnet.shortened(whole) == whole, "a popup has room for a sentence"


def test_each_hard_word_gets_its_senses_with_their_kinds():
    assert wordnet.glosses(files(), LEVELS) == {
        "weary": "adj: physically and mentally fatigued; verb: exhaust or get tired through overuse",
        "sallow": "adj: unhealthy looking; noun: a willow of the Old World",
        "ponder": "verb: reflect deeply on a subject",
    }, "hard and unlisted words should be explained, most common sense first"


def test_an_easy_word_is_not_explained():
    assert "weary" not in wordnet.glosses(files(), {**LEVELS, "weary": 2}), "words below B1 are never marked, so they need no hint"


def test_the_files_are_read_out_of_the_archive():
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr("wordnet/index.sense", SENSES)
        archive.writestr("wordnet/data.adj", ADJECTIVES)
        archive.writestr("wordnet/README", "not wanted")
    assert wordnet.files_of(packed.getvalue()) == {"index.sense": SENSES, "data.adj": ADJECTIVES}, (
        "only the files that are used should be read"
    )


def test_counts_borrowed_from_an_older_wordnet_rank_the_senses():
    uncounted = "weary%2:29:00:: 00075021 1 0\nweary%3:00:00:: 02432428 1 0\n"
    counts = wordnet.counts_in(SENSES)
    assert counts["weary%3:00:00::"] == 4 and "weary%2:29:01::" not in counts, "only senses that were ever met should be remembered"
    assert wordnet.worth_showing(wordnet.ranked_senses(uncounted, counts)["weary"])[0] == ("a", "02432428"), (
        "a newer wordnet without counts should be ranked by the older one's"
    )
