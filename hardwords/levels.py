# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import argparse
import csv
import io
import re
import urllib.request
from pathlib import Path

from hardwords import chambers, stardict, wordnet

PROFILES = "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/master"
SOURCES = (f"{PROFILES}/cefrj-vocabulary-profile-1.5.csv", f"{PROFILES}/octanove-vocabulary-profile-c1c2-1.0.csv")
WORDNET = "https://github.com/globalwordnet/english-wordnet/releases/download/2026-edition/english-wordnet-2026.zip"
COUNTS = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip"
GUTENBERG = "https://raw.githubusercontent.com/GITenberg/Chambers-s-Twentieth-Century-Dictionary"
CHAMBERS = (
    f"{GUTENBERG}--part-1-of-4--A-D-_37683/master/37683-8.txt",
    f"{GUTENBERG}--part-2-of-4--E-M-_38538/master/38538-8.txt",
    f"{GUTENBERG}--part-3-of-4--N-R-_38699/master/38699-8.txt",
    f"{GUTENBERG}--part-4-of-4--S-Z-and-supplements-_38700/master/38700-8.txt",
)
LATIN = "latin-1"
MARKED_FROM = 5
COMMON = 25_000
KNOWN = 4
SAILORS = "https://raw.githubusercontent.com/vlnn/koreader-dicts/main/sailors-word-book-stardict.zip"
MORE = (f"sea={SAILORS}",)
WORDS = Path(__file__).parent.parent / "words.tsv"
GLOSSES = "glosses.tsv"
AGENT = "hardwords/0.1 (https://github.com/vlnn/hardstuff.koplugin)"
ALIAS = "="
PREFIXES = ("be", "for", "fore", "mis", "out", "over", "re", "un", "under", "up", "with")
LEVELS = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}
ONE_WORD = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*")
SYLLABLE = re.compile(r"[aeiouy]+")
CLOSED = re.compile(r"[^aeiou][aeiou][^aeiouwxy]")
GRADED = ("adjective", "adverb")
EVERYDAY = "cannot etc ought fourth fifth sixth seventh eighth ninth tenth eleventh twelfth twentieth hundredth thousandth"
EASIEST = 1
MOST_SYLLABLES = 2
TIMEOUT = 60

IRREGULAR = """
arise arose arisen
awake awoke awoken
be am is are was were been being
bear bore borne born
beat beaten
become became
begin began begun
bend bent
bid bade bidden
bind bound
bite bit bitten
bleed bled
blow blew blown
break broke broken
breed bred
bring brought
build built
burn burnt
buy bought
catch caught
choose chose chosen
cling clung
come came
creep crept
deal dealt
dig dug
do does did done
draw drew drawn
dream dreamt
drink drank drunk
drive drove driven
dwell dwelt
eat ate eaten
fall fell fallen
feed fed
feel felt
fight fought
find found
flee fled
fling flung
fly flew flown flies
forbid forbade forbidden
forget forgot forgotten
forgive forgave forgiven
forsake forsook forsaken
freeze froze frozen
get got gotten
give gave given
go goes went gone
grind ground
grow grew grown
hang hung
have has had
hear heard
hide hid hidden
hold held
keep kept
kneel knelt
know knew known
lay laid
lead led
lean leant
leap leapt
learn learnt
leave left
lend lent
lie lay lain lying
light lit
lose lost
make made
mean meant
meet met
mistake mistook mistaken
overcome overcame
pay paid
ride rode ridden
ring rang rung
rise rose risen
run ran
say said
see saw seen
seek sought
sell sold
send sent
sew sewn
shake shook shaken
shine shone
shoot shot
show shown
shrink shrank shrunk
sing sang sung
sink sank sunk
sit sat
slay slew slain
sleep slept
slide slid
sling slung
smell smelt
sow sown
speak spoke spoken
spell spelt
spend spent
spill spilt
spin spun
spit spat
spoil spoilt
spring sprang sprung
stand stood
steal stole stolen
stick stuck
sting stung
stink stank stunk
stride strode stridden
strike struck stricken
string strung
strive strove striven
swear swore sworn
sweep swept
swell swollen
swim swam swum
swing swung
take took taken
teach taught
tear tore torn
tell told
think thought
throw threw thrown
tread trod trodden
undergo underwent undergone
understand understood
undertake undertook undertaken
undo undid undone
wake woke woken
waylay waylaid
wear wore worn
weave wove woven
weep wept
win won
wind wound
withdraw withdrew withdrawn
withhold withheld
withstand withstood
wring wrung
write wrote written
child children
foot feet
goose geese
louse lice
man men
mouse mice
ox oxen
person people
tooth teeth
woman women
bad worse worst
old elder eldest
far farther farthest further furthest
good better best
little less least
much more most
well better best
"""


def fetched(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
        return answer.read()


def read_or_fetched(source: str) -> bytes:
    return fetched(source) if source.startswith("http") else Path(source).read_bytes()


def text_of(source: str) -> str:
    return read_or_fetched(source).decode("utf-8-sig")


def spellings(headword: str) -> list:
    lowered = (word for spelling in headword.lower().split("/") for word in spelling.split())
    return list(dict.fromkeys(word for word in lowered if ONE_WORD.fullmatch(word)))


def irregular() -> dict:
    return {lemma: tuple(forms) for lemma, *forms in (line.split() for line in IRREGULAR.split("\n") if line)}


def is_short(adjective: str) -> bool:
    return len(SYLLABLE.findall(adjective)) <= MOST_SYLLABLES and adjective.isalpha()


def graded_stem(adjective: str) -> str:
    if adjective.endswith("y") and adjective[-2:-1] not in "aeiou":
        return f"{adjective[:-1]}i"
    if len(SYLLABLE.findall(adjective)) == 1 and CLOSED.fullmatch(adjective[-3:]):
        return f"{adjective}{adjective[-1]}"
    return adjective.removesuffix("e")


def graded(adjective: str) -> tuple:
    if not is_short(adjective):
        return ()
    stem = graded_stem(adjective)
    return (f"{stem}er", f"{stem}est")


def prefixed(word: str, strong: dict) -> tuple:
    starts = [prefix for prefix in PREFIXES if word.startswith(prefix) and word[len(prefix) :] in strong]
    return tuple(f"{starts[0]}{form}" for form in strong[word[len(starts[0]) :]]) if starts else ()


def strong_forms(word: str, strong: dict) -> tuple:
    return strong.get(word) or prefixed(word, strong)


def forms_of(word: str, pos: str, strong: dict) -> tuple:
    return (word, *(graded(word) if pos in GRADED else ()), *strong_forms(word, strong))


def listed(text: str) -> list:
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    return [(word, row["pos"], LEVELS[row["CEFR"]]) for row in rows if row["CEFR"] in LEVELS for word in spellings(row["headword"])]


def easiest(graded_forms) -> dict:
    levels: dict = {}
    for form, level in graded_forms:
        levels[form] = min(level, levels.get(form, level))
    return levels


def everyday() -> list:
    return [(word, EASIEST) for word in EVERYDAY.split()]


def levels_of(texts) -> dict:
    strong = irregular()
    found = [(form, level) for text in texts for word, pos, level in listed(text) for form in forms_of(word, pos, strong)]
    return easiest(found + everyday())


def table(levels: dict) -> str:
    return "".join(f"{form}\t{level}\n" for form, level in sorted(levels.items()))


def written(target: Path, text: str) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def commonest(count: int) -> list:
    if not count:
        return []
    from wordfreq import top_n_list

    return top_n_list("en", count)


def with_common(levels: dict, common) -> dict:
    strong = irregular()
    known = [form for word in common if ONE_WORD.fullmatch(word) for form in (word, *strong_forms(word, strong))]
    return {**dict.fromkeys(known, KNOWN), **levels}


def made(target: Path, get=text_of, sources=SOURCES, common=()) -> Path:
    return written(target, table(with_common(levels_of(get(source) for source in sources), common)))


def levels_in(words: Path) -> dict:
    return {form: int(level) for form, level in (line.split("\t") for line in words.read_text(encoding="utf-8").splitlines())}


def aliases(glosses: dict) -> dict:
    strong = irregular()
    found = {form: f"{ALIAS}{lemma}" for lemma in glosses for form in strong_forms(lemma, strong)}
    return {form: lemma for form, lemma in found.items() if form not in glosses}


def is_marked(word: str, levels: dict) -> bool:
    return levels.get(word, wordnet.UNLISTED) >= MARKED_FROM


def with_more(glosses: dict, meanings: dict, label: str, levels: dict) -> dict:
    senses = {word: f"{label}: {text}" for word, text in meanings.items() if is_marked(word, levels)}
    return {**glosses, **{word: "; ".join(filter(None, [glosses.get(word), sense])) for word, sense in senses.items()}}


def preferring(meanings: dict, glosses: dict, levels: dict) -> dict:
    return {**glosses, **{word: text for word, text in meanings.items() if is_marked(word, levels)}}


def is_pointer(gloss: str) -> bool:
    return gloss.startswith(ALIAS)


def leads_somewhere(gloss: str, glosses: dict) -> bool:
    return not is_pointer(gloss) or not is_pointer(glosses.get(gloss[len(ALIAS) :], ALIAS))


def explained(words: Path, archive: bytes, counted: bytes | None = None, more=(), preferred=()) -> Path:
    levels = levels_in(words)
    counts = wordnet.counts_in(wordnet.files_of(counted)[wordnet.SENSES]) if counted else {}
    glosses = wordnet.glosses(wordnet.files_of(archive), levels, counts, MARKED_FROM - 1)
    glosses = preferring(chambers.meanings(preferred), glosses, levels)
    for label, dictionary in more:
        glosses = with_more(glosses, stardict.meanings(dictionary), label, levels)
    pointed = {**aliases(glosses), **glosses}
    return written(words.with_name(GLOSSES), table({word: gloss for word, gloss in pointed.items() if leads_somewhere(gloss, pointed)}))


def rows_in(made_file: Path) -> int:
    return len(made_file.read_text(encoding="utf-8").splitlines())


def arguments(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="hardwords", description="Make the word levels and definitions the hardstuff plugin reads.")
    parser.add_argument("--from", dest="sources", nargs="+", default=list(SOURCES), help="CEFR word lists, as paths or addresses")
    parser.add_argument("--wordnet", default=WORDNET, help="a wordnet in Princeton's database format, zipped, as a path or an address")
    parser.add_argument("--counts", default=COUNTS, help="a wordnet whose sense counts rank the senses, or 'none'")
    parser.add_argument(
        "--chambers", nargs="*", default=list(CHAMBERS), help="Chambers's dictionary of 1908 as text; its definitions come first"
    )
    parser.add_argument("--common", type=int, default=COMMON, help="how many of the most frequent English words count as known; 0 for none")
    parser.add_argument("--more", nargs="*", default=list(MORE), help="StarDict dictionaries to add senses from, each as label=zip")
    parser.add_argument("--no-definitions", dest="definitions", action="store_false", help="make the levels only")
    parser.add_argument("--to", dest="target", type=Path, default=WORDS, help="where to write words.tsv; glosses.tsv goes beside it")
    return parser.parse_args(argv)


def counted(source: str) -> bytes | None:
    return None if source == "none" else read_or_fetched(source)


def labelled(more: list) -> list:
    return [(label, read_or_fetched(source)) for label, _, source in (each.partition("=") for each in more)]


def old_texts(sources: list) -> list:
    return [read_or_fetched(source).decode(LATIN) for source in sources]


def main_with(chosen: argparse.Namespace) -> None:
    words = made(chosen.target, text_of, chosen.sources, commonest(chosen.common))
    print(f"{rows_in(words)} forms in {words}")
    if chosen.definitions:
        definitions = explained(
            words, read_or_fetched(chosen.wordnet), counted(chosen.counts), labelled(chosen.more), old_texts(chosen.chambers)
        )
        print(f"{rows_in(definitions)} definitions in {definitions}")


def main(argv=None) -> None:
    main_with(arguments(argv))


if __name__ == "__main__":
    main()
