# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import gzip
import html
import io
import re
import struct
import zipfile

from hardwords.wordnet import PLAIN, shortened

HEADWORD = re.compile(r"^<b>.*?</b>\s*")
REFERENCE = re.compile(r"\(?<i>See( also)?</i>[^.)]*[.)]*\)?")
TAG = re.compile(r"<[^>]+>")
NAMES = re.compile(r",\s*(?:OR\s+)?|\s+OR\s+")
LEFTOVER = re.compile(r"^(?:&c\.|[,.\s])+")
SENTENCE_END = re.compile(r"(?<=[a-z)][.!?])\s+(?=[A-Z(])")
SHORTEST_SENTENCE = 25
OFFSET_AND_SIZE = 8
NUMBER = 4


def files_of(archive: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(archive)) as packed:
        return {name.rsplit(".", 1)[-1]: packed.read(name) for name in packed.namelist() if "." in name}


def body_of(files: dict) -> bytes:
    return gzip.decompress(files["dz"]) if "dz" in files else files["dict"]


def records(index: bytes, width: int):
    at = 0
    while at < len(index):
        end = index.index(b"\0", at)
        yield index[at:end].decode("utf-8"), index[end + 1 : end + 1 + width]
        at = end + 1 + width


def articles(archive: bytes) -> list:
    files = files_of(archive)
    body = body_of(files)
    places = ((word, struct.unpack(">II", place)) for word, place in records(files["idx"], OFFSET_AND_SIZE))
    return [(word, body[offset : offset + size].decode("utf-8")) for word, (offset, size) in places]


def synonyms(archive: bytes) -> list:
    return [(word, struct.unpack(">I", number)[0]) for word, number in records(files_of(archive).get("syn", b""), NUMBER)]


def names(headword: str) -> list:
    lowered = (name.strip().lower() for name in NAMES.split(headword))
    return [name for name in lowered if PLAIN.fullmatch(name)]


def meaning(article: str) -> str:
    bare = TAG.sub("", REFERENCE.sub("", HEADWORD.sub("", article)))
    return LEFTOVER.sub("", " ".join(html.unescape(bare).replace(";", ",").split()))


def opening(text: str) -> str:
    kept = ""
    for sentence in SENTENCE_END.split(text):
        kept = f"{kept} {sentence}".strip()
        if len(kept) >= SHORTEST_SENTENCE:
            break
    return kept


def named(archive: bytes) -> list:
    read = articles(archive)
    own = [(name, text) for headword, text in read for name in names(headword)]
    shared = [(name, read[number][1]) for word, number in synonyms(archive) for name in names(word) if number < len(read)]
    return own + shared


def meanings(archive: bytes) -> dict:
    found: dict = {}
    for name, article in named(archive):
        text = shortened(opening(meaning(article)))
        if text and name not in found:
            found[name] = text
    return found
