# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import io
import re
import zipfile

SENSES = "index.sense"
DATA = {"n": "data.noun", "v": "data.verb", "a": "data.adj", "r": "data.adv"}
KINDS = {"1": "n", "2": "v", "3": "a", "4": "r", "5": "a"}
LABELS = {"n": "noun", "v": "verb", "a": "adj", "r": "adv"}
PREFERRED = "avnr"
PLAIN = re.compile(r"[a-z]+")
ASIDE = re.compile(r"\([^)]*\)")
MARKER = re.compile(r"\([a-z]+\)$")
DANGLING = (
    "a",
    "an",
    "and",
    "as",
    "at",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "which",
    "who",
    "with",
)
CLAUSE = re.compile(r", | or | that | who | which ")
SHORTEST_CLAUSE = 12
LONGEST = 140
MOST_SENSES = 3
CUT = "…"
UNLISTED = 7
EASY = 3


def files_of(archive: bytes) -> dict:
    wanted = {SENSES, *DATA.values()}
    with zipfile.ZipFile(io.BytesIO(archive)) as packed:
        named = {name.rsplit("/", 1)[-1]: name for name in packed.namelist()}
        return {short: packed.read(named[short]).decode("utf-8") for short in wanted if short in named}


def fields_of(line: str):
    key, offset, number, count = line.split()
    return key, offset, int(number), int(count)


def counts_in(index: str) -> dict:
    return {key: count for key, _, _, count in map(fields_of, index.splitlines()) if count}


def sense_of(line: str, counts: dict):
    key, offset, number, count = fields_of(line)
    lemma, rest = key.split("%", 1)
    kind = KINDS[rest[0]]
    return lemma, (-counts.get(key, count), number, PREFERRED.index(kind), kind, offset)


def ranked_senses(index: str, counts: dict | None = None) -> dict:
    ranked: dict = {}
    for line in index.splitlines():
        lemma, sense = sense_of(line, counts or {})
        if PLAIN.fullmatch(lemma):
            ranked.setdefault(lemma, []).append(sense)
    return {lemma: sorted(senses) for lemma, senses in ranked.items()}


def first_of_other_kinds(senses: list, shown: list) -> list:
    kinds = {sense[3] for sense in shown}
    return [sense for sense in senses if sense[1] == 1 and sense[3] not in kinds]


def worth_showing(senses: list, most: int = MOST_SENSES) -> list:
    met = [senses[0], *(sense for sense in senses[1:] if sense[0] < 0)]
    chosen = [*met, *first_of_other_kinds(senses, met)][:most]
    return [(kind, offset) for _, _, _, kind, offset in chosen]


def words_of(fields: list) -> list:
    count = int(fields[3], 16)
    return [MARKER.sub("", word).lower() for word in fields[4 : 4 + 2 * count : 2]]


def synset_of(line: str):
    head, _, gloss = line.partition(" | ")
    fields = head.split()
    return fields[0], (words_of(fields), gloss)


def synsets(data: str) -> dict:
    return dict(synset_of(line) for line in data.splitlines() if line[:1].isdigit())


def definition_of(gloss: str) -> str:
    plain = ASIDE.sub("", gloss.split('; "')[0].split(";")[0])
    return " ".join(plain.replace("`", "'").split())


def without_dangling(words: list) -> list:
    while words and words[-1].strip(",") in DANGLING:
        words = words[:-1]
    return words


def fitting(definition: str, longest: int) -> list:
    kept: list = []
    for word in definition.split():
        if len(" ".join([*kept, word])) > longest:
            break
        kept.append(word)
    return kept


def at_a_clause(cut: str, longest: int):
    ends = [found.start() for found in CLAUSE.finditer(cut) if found.start() >= max(SHORTEST_CLAUSE, longest // 2)]
    return cut[: ends[-1]] if ends else None


def shortened(definition: str, longest: int = LONGEST) -> str:
    if len(definition) <= longest:
        return definition
    cut = " ".join(fitting(definition, longest))
    whole = at_a_clause(cut, longest)
    return whole or f"{' '.join(without_dangling(cut.split())).rstrip(',')}{CUT}"


def meaning(kind: str, synset: tuple) -> str:
    return f"{LABELS[kind]}: {shortened(definition_of(synset[1]))}"


def gloss_for(senses: list, by_kind: dict) -> str:
    meanings = (meaning(kind, by_kind[kind][offset]) for kind, offset in senses if offset in by_kind[kind])
    return "; ".join(dict.fromkeys(meanings))


def glosses(files: dict, levels: dict, counts: dict | None = None, hardest_easy: int = EASY - 1) -> dict:
    by_kind = {kind: synsets(files.get(name, "")) for kind, name in DATA.items()}
    ranked = ranked_senses(files[SENSES], counts)
    wanted = {lemma: worth_showing(senses) for lemma, senses in ranked.items() if levels.get(lemma, UNLISTED) > hardest_easy}
    found = {lemma: gloss_for(senses, by_kind) for lemma, senses in wanted.items()}
    return {lemma: gloss for lemma, gloss in found.items() if gloss}
