from pathlib import Path

import pytest

lupa = pytest.importorskip("lupa.luajit21", reason="the KOReader plugin is tested under LuaJIT")

PLUGIN = Path(__file__).parent.parent
STUBS = (Path(__file__).parent / "lua" / "koreader_stubs.lua").read_text(encoding="utf-8")
READER = (Path(__file__).parent / "lua" / "reader.lua").read_text(encoding="utf-8")
WORDS_FILE = "/plugins/hardstuff.koplugin/words.tsv"
GLOSSES_FILE = "/plugins/hardstuff.koplugin/glosses.tsv"
GLOSSES = (
    "cloak\tnoun: anything that covers or conceals\n"
    "cower\tverb: crouch in fear\n"
    "geese\t=goose\n"
    "goose\tnoun: a web-footed bird\n"
    "guffaw\tverb: laugh boisterously\n"
    "vile\tadj: morally reprehensible\n"
    "wander\tverb: move about aimlessly\n"
    "weary\tadj: physically and mentally fatigued; verb: exhaust through overuse\n"
    "zephyr\tnoun: a slight wind\n"
)


B1, B2, C1, C2, UNLISTED = 3, 4, 5, 6, 7
HEADWORD = "<div style=\"font-family:'Noto Sans'; font-weight:bold; font-size:1.15em\">"
LEVELS = {
    "the": 1,
    "and": 1,
    "said": 1,
    "old": 1,
    "man": 1,
    "men": 1,
    "go": 1,
    "went": 1,
    "walk": 1,
    "make": 1,
    "stop": 1,
    "happy": 1,
    "die": 1,
    "wife": 1,
    "watch": 1,
    "miss": 1,
    "add": 1,
    "known": 1,
    "well": 1,
    "basic": 2,
    "gentle": 3,
    "grace": 3,
    "wander": 5,
    "weary": 5,
    "bare": 4,
    "bar": 3,
    "cloak": 6,
    "laud": 6,
    "self-conscious": 5,
    "cow": 1,
    "handsome": 3,
    "seek": 5,
    "sought": 5,
    "time": 1,
    "times": 4,
    "stand": 1,
    "standing": 6,
    "gentleman": 2,
}
WORDS = "".join(f"{form}\t{level}\n" for form, level in LEVELS.items())
PAGE = ["The", "old", "man", "wandered,", "weary", "and", "cloaked.", "“Livia!”", "said", "Livia."]


@pytest.fixture
def lua():
    runtime = lupa.LuaRuntime(unpack_returned_tuples=True)
    runtime.execute(f"package.path = '{PLUGIN.as_posix()}/?.lua;' .. package.path")
    return runtime


@pytest.fixture
def core(lua):
    return lua.require("hardstuff_core")


@pytest.fixture
def levels(core):
    return core.parse_words(WORDS)[0]


def test_the_words_file_is_read_line_by_line(core):
    levels, count = core.parse_words("cloak\t5\nbroken line\nwander\t4\n")
    assert (levels["cloak"], levels["wander"], count) == (5, 4, 2), "each line should be a form and its level; anything else is skipped"


@pytest.mark.parametrize(
    ("language", "expected"),
    [(None, True), ("", True), ("en", True), ("en-GB", True), ("EN", True), ("uk", False), ("de-DE", False)],
)
def test_only_english_books_are_read(core, language, expected):
    assert core.is_english(language) is expected, f"a book in {language!r} should {'be' if expected else 'not be'} read for hard words"


@pytest.mark.parametrize(
    ("chunk", "expected"),
    [
        ("wandered, ", ["wandered"]),
        ("“Guffaw!” ", ["Guffaw"]),
        ("mother—wearily ", ["mother", "wearily"]),
        ("Livia’s ", ["Livia's"]),
        ("well-known. ", ["well-known"]),
        ("goin’ ", ["goin"]),
        ("1984 ", []),
        ("café ", ["café"]),
    ],
)
def test_a_chunk_of_the_page_is_cut_into_words(core, chunk, expected):
    assert list(core.pieces(chunk).values()) == expected, "punctuation and dashes should fall away; apostrophes and hyphens stay"


@pytest.mark.parametrize(
    ("word", "base"),
    [
        ("wandered", "wander"),
        ("wandering", "wander"),
        ("wanders", "wander"),
        ("stopped", "stop"),
        ("making", "make"),
        ("makes", "make"),
        ("watches", "watch"),
        ("missed", "miss"),
        ("added", "add"),
        ("bared", "bare"),
        ("dying", "die"),
        ("wives", "wife"),
        ("happily", "happy"),
        ("wearily", "weary"),
        ("basically", "basic"),
        ("gently", "gentle"),
        ("cloaks", "cloak"),
        ("went", "went"),
        ("times", "time"),
        ("standing", "stand"),
        ("gentlemen", "gentleman"),
        ("men", "men"),
    ],
)
def test_an_inflected_word_is_known_by_its_base(core, levels, word, base):
    assert core.listed(word, levels)[0] == base, f"{word} should be found in the list as {base}"


@pytest.mark.parametrize("word", ["guffaw", "wither", "abyss", "mis"])
def test_a_word_with_no_listed_base_is_not_listed(core, levels, word):
    assert core.listed(word, levels) is None, f"{word} should not be taken for a form of some listed word"


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("wandered", ("wander", C1)),
        ("Wandered", ("wander", C1)),
        ("the", ("the", 1)),
        ("times", ("time", 1)),
        ("Standing", ("stand", 1)),
        ("guffawed", ("guffawed", UNLISTED)),
        ("Livia", (None, None)),
        ("Livia's", (None, None)),
        ("Grace", ("grace", B1)),
        ("cloak's", ("cloak", C2)),
        ("didn't", (None, None)),
        ("hmm", (None, None)),
        ("ox", (None, None)),
        ("self-conscious", ("self-conscious", C1)),
        ("well-known", ("well", 1)),
        ("weary-eyed", ("eyed", UNLISTED)),
        ("XIV", (None, None)),
    ],
)
def test_a_word_is_judged_by_the_list_and_by_its_capital(core, levels, token, expected):
    key, level = core.judged(token, levels) or (None, None)
    assert (key, level) == expected, f"{token} should be judged {expected}: names and negations are never hard, unlisted words are hardest"


@pytest.mark.parametrize(
    ("chunk", "least", "with_unlisted", "expected"),
    [
        ("wandered, ", B2, True, "wander"),
        ("wandered, ", C2, True, None),
        ("cloaked. ", C1, True, "cloak"),
        ("“Guffaw!” ", B2, True, None),
        ("guffawed ", B2, True, "guffawed"),
        ("guffawed ", B2, False, None),
        ("the ", B1, True, None),
        ("mother—wearily ", B2, True, "mother"),
        ("old—wearily ", B2, True, "weary"),
    ],
)
def test_a_chunk_is_hard_when_a_word_in_it_reaches_the_level(core, levels, chunk, least, with_unlisted, expected):
    found = core.hard_in(chunk, levels, least, with_unlisted)
    key = found[0] if isinstance(found, tuple) else found
    assert key == expected, f"{chunk!r} at level {least} should give {expected}"


def page_of(lua, words, shown=None):
    shown = len(words) if shown is None else shown
    world = lua.globals()
    world.PAGE_WORDS = lua.table_from(words)
    return lua.eval(
        """function(shown)
            local function at(pointer) return tonumber(pointer:match("%d+")) end
            return {
                first = "s1", last = "e" .. shown,
                next_start = function(pointer) return at(pointer) < #PAGE_WORDS and "s" .. (at(pointer) + 1) or nil end,
                word_end = function(pointer) return "e" .. at(pointer) end,
                follows = function(one, other)
                    return at(other) > at(one) or (at(other) == at(one) and one:sub(1, 1) == "s" and other:sub(1, 1) == "e")
                end,
                text = function(one, other) return PAGE_WORDS[at(one)] end,
            }
        end"""
    )(shown)


def hard_with(core, levels, least=B2, with_unlisted=True):
    return lambda chunk, opening=None: core.hard_in(chunk, levels, least, with_unlisted, None, opening)


def marks_of(table) -> list:
    return [(mark.key, mark.pos0, mark.pos1) for mark in table.values()]


def test_each_hard_word_on_the_page_is_marked_from_its_start_to_its_end(lua, core, levels):
    marks, words = core.walk(page_of(lua, PAGE), hard_with(core, levels), 500)
    assert marks_of(marks) == [("wander", "s4", "e4"), ("weary", "s5", "e5"), ("cloak", "s7", "e7")], "listed hard words should be marked"
    assert words == len(PAGE), "every word shown should be read once"


def test_the_walk_stops_where_the_page_ends(lua, core, levels):
    marks, words = core.walk(page_of(lua, PAGE, shown=4), hard_with(core, levels), 500)
    assert (marks_of(marks), words) == ([("wander", "s4", "e4")], 4), "words on the next page should not be read"


def test_the_walk_reads_no_more_words_than_allowed(lua, core, levels):
    marks, words = core.walk(page_of(lua, PAGE), hard_with(core, levels), 4)
    assert (marks_of(marks), words) == ([("wander", "s4", "e4")], 4), "a very full page should be cut off at the limit"


@pytest.fixture
def shelves(core):
    return core.shelved(GLOSSES)


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("cloak", "noun: anything that covers or conceals"),
        ("weary", "adj: physically and mentally fatigued; verb: exhaust through overuse"),
        ("zephyr", "noun: a slight wind"),
        ("wand", None),
        ("cloaks", None),
        ("xylem", None),
        ("éclair", None),
        ("geese", "noun: a web-footed bird"),
    ],
)
def test_a_definition_is_found_by_the_whole_word_only(core, shelves, word, expected):
    assert core.gloss_of(shelves, word) == expected, f"{word} should give {expected!r}: a definition belongs to one exact entry"


def test_no_definitions_file_means_no_definitions(core):
    assert core.gloss_of(None, "cloak") is None, "without the file every word should go undefined"


@pytest.mark.parametrize(
    ("chunk", "expected"),
    [
        ("wandered,", ("wander", C1, "verb: move about aimlessly")),
        ("guffawed", ("guffaw", UNLISTED, "verb: laugh boisterously")),
        ("frabjous", ("frabjous", UNLISTED, None)),
        ("geese", ("goose", UNLISTED, "noun: a web-footed bird")),
        ("vilest", ("vile", UNLISTED, "adj: morally reprehensible")),
        ("cower", ("cower", UNLISTED, "verb: crouch in fear")),
        ("cloaks", ("cloak", C2, "noun: anything that covers or conceals")),
        ("lauded", ("laud", C2, None)),
    ],
)
def test_a_hard_word_comes_with_its_definition(core, levels, shelves, chunk, expected):
    assert tuple(core.hard_in(chunk, levels, B2, True, shelves)) == expected, (
        f"{chunk} should be known by its base and carry that base's definition when there is one"
    )


@pytest.mark.parametrize(
    ("chunk", "least", "expected"),
    [
        ("handsomest", B1, "handsome"),
        ("handsomer", B1, "handsome"),
        ("handsomest", B2, None),
        ("handsomer", B2, None),
        ("cower", B1, "cower"),
    ],
)
def test_a_graded_form_is_as_hard_as_its_adjective_unless_it_is_a_word_of_its_own(core, levels, shelves, chunk, least, expected):
    found = core.hard_in(chunk, levels, least, True, shelves)
    assert (found[0] if found else None) == expected, f"{chunk} at level {least} should give {expected}"


@pytest.mark.parametrize(
    ("chunk", "expected"),
    [
        ("oldman", None),
        ("wiseheads", None),
        ("cloakman", ("cloak", C2, "noun: anything that covers or conceals")),
        ("manwander", ("wander", C1, "verb: move about aimlessly")),
        ("frabjous", ("frabjous", UNLISTED, None)),
        ("guffawman", ("guffawman", UNLISTED, None)),
        ("thego", ("thego", UNLISTED, None)),
    ],
)
def test_an_undefined_word_made_of_two_listed_words_is_as_hard_as_the_harder_one(core, shelves, chunk, expected):
    levels = core.parse_words(WORDS + "wise\t2\nhead\t1\n")[0]
    found = core.hard_in(chunk, levels, C1, True, shelves)
    assert (tuple(found) if found else None) == expected, (
        f"{chunk} should give {expected}: two easy words run together are easy, and parts shorter than three letters do not count"
    )


def test_a_word_the_dictionary_defines_is_never_taken_apart(core, levels, shelves):
    assert tuple(core.hard_in("goose", levels, C1, True, shelves))[0] == "goose", "goose is a word, not go and ose"


def test_an_irregular_form_of_a_listed_word_borrows_its_definition(core, levels):
    shelves = core.shelved("seek\tverb: try to find\nsought\t=seek\n")
    assert tuple(core.hard_in("sought", levels, B2, True, shelves)) == ("seek", C1, "verb: try to find"), (
        "sought should be explained as seek"
    )


@pytest.mark.parametrize(
    ("chunk", "expected"),
    [
        ("stopped.", True),
        ("why?”", True),
        ("no!’)", True),
        ("went,", False),
        ("Mr.", False),
        ("Mrs.", False),
        ("J.", False),
        ("etc.", True),
        ("said", False),
    ],
)
def test_a_sentence_ends_at_a_full_stop_but_not_at_a_title(core, chunk, expected):
    assert core.ends_sentence(chunk) is expected, f"after {chunk!r} a new sentence should {'begin' if expected else 'not begin'}"


@pytest.mark.parametrize(
    ("chunk", "expected"), [("“Guffawing", True), ("‘Preposterous!’", True), ('"Vile', True), ("(Wearily", True), ("Guffawing", False)]
)
def test_speech_and_brackets_open_a_sentence_of_their_own(core, chunk, expected):
    assert core.opens_speech(chunk) is expected, f"{chunk!r} should {'open' if expected else 'not open'} a sentence"


HARD_AT_C1 = (
    "function(core, levels, shelves) return function(chunk, opening) return core.hard_in(chunk, levels, 5, true, shelves, opening) end end"
)


def walked(lua, core, levels, shelves, words, names=None):
    names = lua.table_from(names or {})
    marks, _ = core.walk(page_of(lua, words), lua.eval(HARD_AT_C1)(core, levels, shelves), 500, names)
    return [mark.key for mark in marks.values()], names


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        (["The", "man", "stopped.", "Guffawing,", "the", "man", "went."], ["guffaw"]),
        (["The", "man", "said,", "“Guffaw", "and", "go!”"], ["guffaw"]),
        (["The", "man", "and", "Guffaw", "went."], []),
        (["Guffawing,", "the", "man", "went."], []),
        (["The", "man", "stopped.", "Livia", "went."], []),
        (["The", "man", "stopped.", "Frabjous", "man."], []),
        (["The", "man", "stopped.", "Cloaked,", "the", "man", "went."], ["cloak"]),
        (["Mr.", "Guffaw", "went."], []),
    ],
)
def test_a_rare_word_that_opens_a_sentence_is_marked(lua, core, levels, shelves, words, expected):
    assert walked(lua, core, levels, shelves, words)[0] == expected, (
        f"{words} should mark {expected}: a capital that only opens a sentence hides a hard word when the dictionary knows it; "
        "elsewhere, or undefined, it is a name"
    )


def test_a_name_met_inside_a_sentence_is_not_taken_for_a_word_when_it_opens_one(lua, core, levels, shelves):
    words = ["The", "man", "and", "Guffaw", "went.", "Guffaw", "stopped."]
    marks, names = walked(lua, core, levels, shelves, words)
    assert marks == [], "Guffaw, seen capitalised mid-sentence, is somebody's name on this page"
    assert names["guffaw"], "and should be remembered as one"


def test_names_are_remembered_from_page_to_page(lua, core, levels, shelves):
    assert walked(lua, core, levels, shelves, ["The", "man", "went.", "Guffaw", "stopped."], names={"guffaw": True})[0] == [], (
        "a name learned on an earlier page should still be a name"
    )


def box(lua, x=100, y=60, w=40, h=36):
    return lua.table_from({"x": x, "y": y, "w": w, "h": h})


@pytest.mark.parametrize(("spacing", "expected"), [(180, (140, 60 + 8 + 3)), (100, (140, 60 + 5)), (None, (140, 60 + 5))])
def test_the_marker_sits_at_the_upper_right_of_its_word(lua, core, spacing, expected):
    marker = core.marker(box(lua), spacing, 4)
    assert (marker.x, marker.y, marker.w, marker.h) == (*expected, 4, 4), (
        "the marker should follow the last letter, level with the capitals"
    )


def test_a_word_broken_over_two_lines_is_marked_at_its_end(lua, core):
    broken = lua.table_from({"boxes": [box(lua, x=500), box(lua, x=70, y=96), box(lua, w=0)]}, recursive=True)
    assert core.last_box(broken).x == 70, "the marker belongs after the last letters that are really drawn"


def marked(lua, key, x, y=60):
    return lua.table_from({"key": key, "boxes": [{"x": x, "y": y, "w": 40, "h": 36}]}, recursive=True)


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [(120, 70, "weary"), (100, 60, "weary"), (146, 70, "weary"), (160, 70, None), (120, 59, None), (310, 80, "cloak"), (310, 130, None)],
)
def test_a_tap_finds_the_hard_word_under_it(lua, core, x, y, expected):
    found = core.hit(lua.table_from([marked(lua, "weary", 100), marked(lua, "cloak", 300)]), x, y, 8)
    assert (found.key if found else None) == expected, f"a tap at {x},{y} should reach {expected}: on the word or its marker, not beside it"


@pytest.mark.parametrize(
    ("gloss", "expected"),
    [
        ("noun: a slight wind", [("noun", "a slight wind")]),
        ("adj: tired; verb: exhaust through overuse", [("adj", "tired"), ("verb", "exhaust through overuse")]),
        ("a plain line", [(None, "a plain line")]),
    ],
)
def test_a_definition_is_one_sense_after_another(core, gloss, expected):
    assert [(sense.kind, sense.meaning) for sense in core.senses(gloss).values()] == expected, (
        "senses are divided by semicolons, each led by its kind"
    )


@pytest.mark.parametrize(
    ("chunk", "expected"), [("wandered,", "wandered"), ("“Guffawing", "Guffawing"), ("mother—wearily", "mother"), ("1984", "1984")]
)
def test_the_hint_names_the_word_as_the_page_prints_it(core, chunk, expected):
    assert core.as_printed(chunk) == expected, "the reader should see the very word to tap, without the punctuation around it"


def test_a_footnote_can_end_with_a_hint(core):
    assert core.footnote("weary", "adj: tired", "Know it? Tap the word again.").endswith(
        '<div style="font-size:0.6em"><i>Know it? Tap the word again.</i></div>'
    ), "the hint should be the last, small line of the popup"


def test_a_footnote_names_the_word_and_lists_its_senses(core):
    assert core.footnote("weary", "adj: tired & worn; verb: exhaust") == (
        HEADWORD + "<b>weary</b></div><div><i>adj</i> tired &amp; worn</div><div><i>verb</i> exhaust</div>"
    ), "the popup should show the base word in bold and one line per sense, safely escaped"


@pytest.fixture
def reader(lua):
    world = lua.globals()
    world.FILES, world.MTIMES, world.WRITES = lua.table_from({WORDS_FILE: WORDS}), lua.table_from({}), 0
    world.SETTINGS = lua.table_from({})
    world.FOOTNOTES, world.EVENTS = lua.table_from([]), lua.table_from([])
    painted, shown, saved = lua.execute(STUBS)
    world.PAINTED = painted
    plugin_class = lua.execute((PLUGIN / "main.lua").read_text(encoding="utf-8"))
    make = lua.eval(READER)

    def opened(words=PAGE, language="en", kept=None, level=C1, glosses=GLOSSES, spacing=100, keys=True):
        world.SETTINGS["hardstuff_level"] = level
        world.FILES[GLOSSES_FILE] = glosses
        world.PAGE_WORDS = lua.table_from(words)
        world.SPACING = spacing
        world.HAS_KEYS = keys
        world.WALKS, world.CLOSED = 0, 0
        return (*make(plugin_class, painted, saved, language, lua.table_from(kept or {}, recursive=True)), saved, shown)

    return opened


def tap(lua, x, y):
    handler = lua.globals().ZONES[1].handler
    return handler(lua.table_from({"pos": {"x": x, "y": y}}, recursive=True))


def tap_word(lua, number):
    return tap(lua, 105, number * 60 + 10)


def footnotes(lua) -> list:
    return [popup.html for popup in lua.globals().FOOTNOTES.values()]


def events(lua) -> list:
    return [(event.name, event.args[1]) for event in lua.globals().EVENTS.values()]


def test_each_hard_word_of_the_shown_page_gets_a_marker(reader):
    _, paint, _, _ = reader()
    assert paint() == 3, "wandered, weary and cloaked should each get one marker, and nothing else"


def test_a_page_is_read_once_until_it_changes(reader, lua):
    plugin, paint, _, _ = reader()
    paint()
    paint()
    assert lua.globals().WALKS == 1, "repainting the same page should use what was found the first time"
    plugin.onDocumentRerendered(plugin)
    paint()
    assert lua.globals().WALKS == 2, "a re-rendered book should be read again"


@pytest.mark.parametrize("saved", [None, B1, B2])
def test_nothing_below_c1_is_ever_marked(reader, saved):
    plugin, paint, _, _ = reader(words=[*PAGE, "bared"], level=saved)
    assert paint() == 3, "bared is a B2 word and should stay unmarked, whatever an older version saved"
    assert "C1 and harder" in plugin.status(plugin), "the status should name the level in use"


def test_the_menu_offers_c1_and_c2(reader):
    plugin, _, _, _ = reader()
    assert [item.text for item in plugin.levelItems(plugin).values()] == ["C1 and harder", "C2 and harder"], (
        "levels below C1 have no definitions and should not be offered"
    )


def test_a_book_in_another_language_is_left_alone(reader, lua):
    _, paint, _, _ = reader(language="uk")
    assert paint() == 0, "the list is English; other books should get no markers"
    assert tap_word(lua, 4) is False, "and their taps should be left to KOReader"


def test_tapping_a_hard_word_opens_its_footnote(reader, lua):
    reader()
    assert tap_word(lua, 4) is True, "the tap should be taken, so the page does not turn"
    assert footnotes(lua)[0].startswith(HEADWORD + "<b>wander</b></div><div><i>verb</i> move about aimlessly</div>"), (
        "the popup should define the word"
    )


def test_a_footnote_is_set_in_the_books_own_type(reader, lua):
    reader()
    tap_word(lua, 5)
    popup = lua.globals().FOOTNOTES[1]
    assert (popup.doc_font_name, popup.doc_font_size) == ("Book Serif", 22), "the popup should look like the book's own footnotes"


def test_tapping_anywhere_else_is_left_to_koreader(reader, lua):
    reader()
    assert tap_word(lua, 1) is False and tap(lua, 400, 250) is False, "a tap off a hard word should still turn the page"
    assert footnotes(lua) == [], "and open nothing"


def test_a_hard_word_without_a_definition_goes_to_the_dictionary(reader, lua):
    reader(words=[*PAGE, "frabjous"])
    assert tap_word(lua, 11) is True, "the tap should still be taken"
    assert footnotes(lua) == [] and events(lua) == [("LookupWord", "frabjous")], "with nothing to show, the dictionary should be asked"


def test_a_dictionary_lookup_is_asked_for_after_the_tap_and_knows_where_the_word_is(reader, lua):
    reader(words=[*PAGE, "frabjous"])
    lua.execute("LATER = {}; package.loaded['ui/uimanager'].nextTick = function(_, task) table.insert(LATER, task) end")
    tap_word(lua, 11)
    assert events(lua) == [], "the lookup should wait until the tap itself has been dealt with"
    lua.execute("LATER[1]()")
    asked = lua.globals().EVENTS[1]
    assert (asked.name, asked.args[1], asked.args[2]) == ("LookupWord", "frabjous", False), "then the word should be looked up as it stands"
    assert asked.args[3][1].y == 11 * 60, "with its place on the page, so the dictionary window opens beside it"


def test_a_tap_that_fails_says_why_in_the_status(reader, lua):
    plugin, _, _, _ = reader()
    lua.execute("package.loaded['ui/widget/footnotewidget'].new = function() error('no popup today') end")
    assert tap_word(lua, 4) is True, "the tap was on a marked word and should still be taken"
    assert "no popup today" in plugin.status(plugin), "what went wrong should be readable under Status"


def test_without_the_definitions_file_every_tap_goes_to_the_dictionary(reader, lua):
    _, paint, _, _ = reader(glosses=None)
    assert paint() == 3, "hard words should still be marked"
    tap_word(lua, 4)
    assert events(lua) == [("LookupWord", "wandered,")], "and a tap should look the word up"


def test_swiping_a_footnote_away_to_the_left_opens_the_dictionary(reader, lua):
    reader()
    tap_word(lua, 7)
    lua.globals().FOOTNOTES[1].follow_callback()
    assert events(lua) == [("LookupWord", "cloaked.")], "following a footnote should lead to the full dictionary entry"


def test_tapping_another_hard_word_while_a_footnote_is_open_switches_to_it(reader, lua):
    reader()
    tap_word(lua, 4)
    lua.globals().FOOTNOTES[1].on_tap_close_callback(None, lua.table_from({"pos": {"x": 105, "y": 310}}, recursive=True))
    assert len(footnotes(lua)) == 2 and "<b>weary</b>" in footnotes(lua)[1], "one tap should be enough to move to the next word"


@pytest.mark.parametrize("key", ["RPgFwd", "LPgBack"])
def test_a_page_button_closes_the_footnote_and_turns_the_page_in_one_press(reader, lua, key):
    reader()
    tap_word(lua, 4)
    popup = lua.globals().FOOTNOTES[1]
    bound = [list(keys.values()) for sequence in popup.key_events.TurnPage.values() for keys in sequence.values()]
    assert bound == [["RPgFwd", "LPgFwd"], ["RPgBack", "LPgBack"]], "both page-forward and page-back buttons should be bound"
    assert popup.onTurnPage(popup, None, key) is True, "the press should be taken"
    assert lua.globals().CLOSED == 1, "the footnote should close"
    assert events(lua) == [("KeyPress", key)], "and the reader should get the same press, to turn the page its own way"


def test_a_reader_without_buttons_gets_no_key_bindings(reader, lua):
    reader(keys=False)
    tap_word(lua, 4)
    assert lua.globals().FOOTNOTES[1].key_events.TurnPage is None, "there are no buttons to bind"


def test_touching_the_screen_only_closes_a_footnote_or_opens_another(reader, lua):
    reader()
    tap_word(lua, 4)
    lua.globals().FOOTNOTES[1].on_tap_close_callback(None, lua.table_from({"pos": {"x": 500, "y": 700}}, recursive=True))
    assert events(lua) == [] and len(footnotes(lua)) == 1, "a tap off any marked word should do nothing beyond closing the footnote"


def tap_again(lua, number):
    again = lua.table_from({"pos": {"x": 105, "y": number * 60 + 10}}, recursive=True)
    lua.globals().FOOTNOTES[len(lua.globals().FOOTNOTES)].on_tap_close_callback(None, again)


def test_tapping_the_word_again_says_i_know_it(reader, lua):
    _, paint, _, shown = reader()
    tap_word(lua, 4)
    tap_again(lua, 4)
    assert paint() == 2, "wander should lose its marker"
    assert lua.globals().SETTINGS["hardstuff_known"]["wander"], "and be remembered as known for every book"
    assert len(footnotes(lua)) == 1 and "wander" in shown[1], "no second footnote should open, and the reader should be told what happened"


def test_a_known_word_is_not_marked_in_any_form_or_any_book(reader, lua):
    lua.globals().SETTINGS["hardstuff_known"] = lua.table_from({"wander": True})
    _, paint, _, _ = reader(words=["He", "wanders", "and", "wandered,", "weary."])
    assert paint() == 1, "only weary should be marked"
    assert tap_word(lua, 2) is False, "and a tap on a known word should be left to KOReader"


def test_a_known_word_can_be_made_hard_again(reader, lua):
    lua.globals().SETTINGS["hardstuff_known"] = lua.table_from({"wander": True, "cloak": True})
    plugin, paint, _, _ = reader()
    assert [item.text for item in plugin.knownItems(plugin).values()] == ["cloak", "wander"], "the menu should list what is known, in order"
    plugin.forget(plugin, "wander")
    assert paint() == 2, "wander should be marked again"
    assert lua.globals().SETTINGS["hardstuff_known"]["wander"] is None, "and no longer be remembered as known"


def open_menu(lua, plugin):
    menu = lua.eval("""function(items)
        local menu = { item_table = items, updates = 0, went_up = 0 }
        menu.updateItems = function(self) self.updates = self.updates + 1 end
        menu.backToUpperMenu = function(self) self.went_up = self.went_up + 1 end
        return menu
    end""")(plugin.knownItems(plugin))
    return menu


def test_a_word_tapped_in_the_known_list_leaves_it_at_once(reader, lua):
    lua.globals().SETTINGS["hardstuff_known"] = lua.table_from({"wander": True, "cloak": True})
    plugin, _, _, _ = reader()
    menu = open_menu(lua, plugin)
    menu.item_table[2].callback(menu)
    assert [item.text for item in menu.item_table.values()] == ["cloak"], "wander should be gone from the open list"
    assert (menu.updates, menu.went_up) == (1, 0), "and the list should be redrawn where it is"


def test_the_known_list_closes_when_its_last_word_is_tapped(reader, lua):
    lua.globals().SETTINGS["hardstuff_known"] = lua.table_from({"wander": True})
    plugin, _, _, _ = reader()
    menu = open_menu(lua, plugin)
    menu.item_table[1].callback(menu)
    assert (menu.updates, menu.went_up) == (0, 1), "an empty list has nothing to show, so the menu should go back up"


def empty_markers(lua) -> int:
    return len([mark for mark in lua.globals().PAINTED.values() if mark.border])


@pytest.mark.parametrize(("side", "border"), [(4, 1), (10, 2), (2, 1)])
def test_an_empty_marker_has_a_thin_outline(core, side, border):
    assert core.outline(side) == border, "the outline should be a quarter of the marker, and never vanish"


def test_a_hard_word_without_a_footnote_gets_an_empty_marker(reader, lua):
    _, paint, _, _ = reader(words=[*PAGE, "holodisks"])
    assert paint() == 4, "the word no dictionary has should still be marked"
    assert empty_markers(lua) == 1, "but with an empty square, so a tap is known to lead to the dictionaries, not a footnote"


def test_words_without_a_footnote_can_be_left_unmarked(reader, lua):
    plugin, paint, _, _ = reader(words=[*PAGE, "holodisks"])
    plugin.toggleUndefined(plugin)
    assert paint() == 3 and empty_markers(lua) == 0, "only words that open a footnote should be marked"
    assert tap_word(lua, 11) is False, "and a tap on the unmarked word should be left to KOReader"
    assert lua.globals().SETTINGS["hardstuff_undefined"] is False, "the choice should hold for every book"


def test_the_footnote_says_how_to_mark_a_word_as_known(reader, lua):
    reader()
    tap_word(lua, 4)
    assert footnotes(lua)[0].endswith('<div style="font-size:0.6em"><i>Know this word? Tap “wandered” on the page once more.</i></div>'), (
        "the gesture should not have to be guessed"
    )


def test_a_word_with_no_footnote_cannot_be_marked_known_by_accident(reader, lua):
    reader(words=[*PAGE, "frabjous"])
    tap_word(lua, 11)
    tap_word(lua, 11)
    assert lua.globals().SETTINGS["hardstuff_known"] is None, "two taps on an undefined word should be two dictionary lookups"


def test_a_rare_word_opening_a_sentence_is_marked_on_the_page(reader, lua):
    _, paint, _, _ = reader(words=["The", "man", "stopped.", "Guffawing,", "the", "man", "went."])
    assert paint() == 1, "Guffawing should get a marker"
    assert tap_word(lua, 4) is True and "<b>guffaw</b>" in footnotes(lua)[0], "and its footnote"


def test_a_marker_stays_however_the_word_was_looked_up(reader, lua):
    plugin, paint, _, _ = reader(words=[*PAGE, "frabjous"])
    tap_word(lua, 4)
    tap_word(lua, 11)
    lua.globals().FOOTNOTES[1].follow_callback()
    assert paint() == 4, "a footnote, a dictionary lookup from it and a lookup with no footnote should all leave the markers alone"
    assert tap_word(lua, 4) is True and len(footnotes(lua)) == 2, "and the word should open its footnote again"


def test_markers_an_earlier_version_hid_after_a_lookup_come_back(reader):
    _, paint, saved, _ = reader(kept={"looked_up": {"wander": True, "weary": True}})
    assert paint() == 3, "what an earlier version remembered as looked up should be marked again"


def test_the_level_decides_what_is_hard(reader, lua):
    plugin, paint, _, _ = reader(words=[*PAGE, "guffawed"])
    assert paint() == 4, "at C1 an unlisted word should count as hard too"
    plugin.setLevel(plugin, C2)
    assert paint() == 2, "at C2 only cloaked and the unlisted word should be left"
    plugin.toggleUnlisted(plugin)
    assert paint() == 1, "without words outside the list only cloaked should be left"
    assert lua.globals().SETTINGS["hardstuff_level"] == C2, "the level should be kept for every book"


def test_switching_it_off_for_a_book_clears_the_page(reader, lua):
    plugin, paint, saved, _ = reader()
    plugin.toggle(plugin)
    assert paint() == 0 and saved["hardstuff"].disabled, "a book switched off should have no markers, and stay off"
    assert tap_word(lua, 4) is False, "and its taps should be left to KOReader"


def test_a_missing_words_file_is_said_plainly(reader, lua):
    lua.globals().FILES[WORDS_FILE] = None
    plugin, paint, _, _ = reader()
    assert paint() == 0, "without the list nothing should be marked"
    assert "words.tsv" in plugin.status(plugin), "the status should say which file is missing"


def test_the_status_says_what_the_last_page_cost(reader):
    plugin, paint, _, _ = reader(words=[*PAGE, "frabjous"])
    paint()
    status = plugin.status(plugin)
    assert "38 word forms listed, definitions loaded" in status and "C1 and harder" in status, (
        "the status should name the files and the level"
    )
    assert "11 words read, 4 hard, 3 defined" in status, "and what was found on the page just shown"


@pytest.mark.parametrize(
    ("kept", "spacing", "expected"),
    [
        ({"spacing_before": 100, "spacing_made": 150}, 150, 100),
        ({"spacing_before": 100}, 180, 100),
        ({"spacing_before": 100, "spacing_made": 150}, 130, 130),
        ({}, 150, 150),
    ],
)
def test_room_an_earlier_version_made_between_lines_is_given_back(reader, kept, spacing, expected):
    plugin, _, saved, _ = reader(kept=kept, spacing=spacing)
    assert plugin.ui.font.configurable.line_spacing == expected, "only spacing the plugin itself set should be undone"
    assert saved["hardstuff"] is None or saved["hardstuff"].spacing_before is None, "and nothing should be left to restore"
