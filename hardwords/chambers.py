# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import re

from hardwords.wordnet import PLAIN, shortened

CAPITALS = r"[A-ZÀ-Þ][A-ZÀ-Þ'\-\[\]=)(]"
PARAGRAPH = re.compile(r"\n\s*\n")
ENTRY = re.compile(rf"^({CAPITALS}+)\b(.*)$", re.S)
ALSO = re.compile(rf", ({CAPITALS}+),")
MARKED_LETTER = re.compile(r"\[[^\]A-Za-z]*([A-Za-zÀ-ÿ])\]")
SECTION = re.compile(r"[.:,]?--(?=_)")
KIND = re.compile(r"^_([a-z.]+)_(?:,? (?:and|or) _[a-z.]+_)?\s*")
NAMED = re.compile(rf"^((?:{CAPITALS}*(?: \([^)]*\))?, )+)(.*)$", re.S)
NAME_FIRST = re.compile(rf"^{CAPITALS}{{2}}")
BRACKETED = re.compile(r" \([^)]*\)")
ETYMOLOGY = re.compile(r"\s*\[[^\]]*(?:\[[^\]]*\][^\]]*)*\]\.?\s*$")
ASIDE = re.compile(r"\s*\((?:_[^)]*_|with [^)]*)\)")
REFERENCE = re.compile(r"\b[A-ZÀ-Þ]{2,}\b")
LABELS = {
    "n": "noun",
    "ns": "noun",
    "n.pl": "noun",
    "n.sing": "noun",
    "v": "verb",
    "v.t": "verb",
    "v.i": "verb",
    "vs.t": "verb",
    "vs.i": "verb",
    "adj": "adj",
    "adjs": "adj",
    "adv": "adv",
    "advs": "adv",
    "prep": "prep",
    "conj": "conj",
    "interj": "interj",
    "pron": "pron",
}
FIRST_KIND = re.compile("_(?:" + "|".join(sorted(map(re.escape, LABELS), key=len, reverse=True)) + r")\._")
MOST_OWN_SENSES = 2


def unmarked(text: str) -> str:
    return MARKED_LETTER.sub(r"\1", text)


def name_of(written: str) -> str:
    return unmarked(BRACKETED.sub("", written)).replace("'", "").strip(" ,").lower()


def said(text: str) -> str:
    bare = unmarked(ASIDE.sub("", text).replace("_", "")).replace(";", ",").replace(": ", ", ")
    lowered = REFERENCE.sub(lambda word: word.group().lower(), bare)
    return shortened(" ".join(lowered.split()).strip(" .,:"))


def sections(body: str) -> list:
    return [part.strip() for part in SECTION.split(ETYMOLOGY.sub("", body))]


def kind_and_rest(section: str) -> tuple:
    kind = KIND.match(section)
    if not kind:
        return None, ""
    return LABELS.get(kind.group(1).rstrip(".")), section[kind.end() :]


def sense(section: str):
    label, rest = kind_and_rest(section)
    return f"{label}: {said(rest)}" if label and rest and not NAME_FIRST.match(rest) else None


def derived(section: str) -> list:
    label, rest = kind_and_rest(section)
    items = (NAMED.match(item) for item in rest.split("; ")) if label else ()
    explained = [item for item in items if item and item.group(2)[:1].islower()]
    return [(name_of(name), f"{label}: {said(item.group(2))}") for item in explained for name in item.group(1).split(", ") if name.strip()]


def kind_starts(opening: str) -> int:
    found = FIRST_KIND.search(opening)
    return found.start() if found else len(opening)


def own_senses(parts: list) -> list:
    first = parts[0][kind_starts(parts[0]) :]
    return list(filter(None, map(sense, [first, *parts[1:]])))[:MOST_OWN_SENSES]


def headwords(first_word: str, opening: str) -> list:
    before_kind = opening[: kind_starts(opening)]
    return [name_of(first_word), *map(name_of, ALSO.findall(before_kind))]


def entry_of(paragraph: str) -> list:
    flat = " ".join(paragraph.split())
    found = ENTRY.match(flat)
    if not found or "_" not in flat:
        return []
    parts = sections(found.group(2))
    own = "; ".join(own_senses(parts))
    heads = [(name, own) for name in headwords(found.group(1), parts[0])] if own else []
    return heads + [pair for part in parts[1:] for pair in derived(part)]


def entries(text: str) -> list:
    return [pair for paragraph in PARAGRAPH.split(text.replace("\r\n", "\n")) for pair in entry_of(paragraph)]


def meanings(texts) -> dict:
    found: dict = {}
    for name, meaning in (pair for text in texts for pair in entries(text)):
        if PLAIN.fullmatch(name) and name not in found:
            found[name] = meaning
    return found
