# hardstuff

A [KOReader](https://koreader.rocks) plugin that marks the hard English words on the page you are reading. Tap a marked word and its definition opens in KOReader's footnote popup. The book's file is not touched.

![The word "integer" with its marker, and the footnote a tap on it opens](docs/example.png)

*A marked word, and the footnote that a tap on it opens (two strips of one screen).*

Which words count as hard is decided by CEFR level: you choose B1, B2, C1 or C2 "and harder", and words no list has count as hardest.

## Install

Either way, the folder must end up named `hardstuff.koplugin` inside KOReader's `plugins` folder (on a Kobo: `.adds/koreader/plugins/`).

- **From a release:** unpack `hardstuff.koplugin.zip` from the [latest release](https://github.com/vlnn/hardstuff.koplugin/releases/latest) there. Every change to `main` that passes the tests is released.
- **From this repository:** clone it there, or download it as a ZIP and rename the unpacked `hardstuff.koplugin-main` folder.

Restart KOReader and open an English book in a reflowable format: EPUB, FB2 (also zipped), MOBI, DOCX, HTML or plain text. The two data files the plugin reads are in the repository, so nothing needs building. The `hardwords`, `tests` and project files that come along with a clone are not used on the reader.

## Use

- **A marker**, a small square after a word's last letter, shows a hard word.
- **Tap the word** for a footnote: its base form and up to three senses, each with its part of speech, and after them the word's meaning at sea, marked *sea*, where an old sailors' dictionary has one. Tap outside to close it, or tap another marked word to move to that one. Swipe the footnote to the left to open the word in your dictionaries.
- Definitions come from Open English Wordnet; words it lacks, older and rarer ones above all, are defined from Chambers's Twentieth Century Dictionary of 1908.
- A word with no definition opens your dictionaries straight away.
- A tap anywhere else, and a long-press, do what they always did.

**Hard stuff** in the tools menu:

| Entry | Does |
| --- | --- |
| Mark hard words in this book | switches the plugin off or on for the open book |
| Level | B1, B2, C1 or C2 and harder, for every book; C1 to begin with |
| Also words outside the list | whether words no CEFR list has are marked |
| Status | whether the files loaded, and what the last page cost |

## Which words are hard

Each time a page is shown, the plugin reads the words on it, at most 500, and judges each one.

- **A listed word** has the level the list gives it. A word listed more than once (the noun *coach* at A1, the verb at B2) has its easiest level.
- **An inflected word** has the level of its base: *wandered* is *wander*, *stopped* is *stop*, *wives* is *wife*, *wearily* is *weary*, *vilest* is *vile*. Irregular forms (*sought*, *children*, *foresaw*) are in the data.
- **A word the list does not have** counts as harder than C2, when it is written in lower case, has three letters or more and a vowel.
- **A capitalised word** is hard only when the list says so. An unlisted one is taken for a name and left alone, so a rare word that begins a sentence is not marked.
- Words with *n't* are never hard. A hyphenated word is as hard as its hardest part.

## What to expect

Counted over *The Adventures of Sherlock Holmes* and *Pride and Prejudice* at C1: about 10 marked words in every 300, and a definition for about 98 in 100 of them. Nineteenth-century prose is at the heavy end.

## What it does not do

- It does not know which sense is meant. The footnote lists the senses counted as most common, which for a rare word may not include the one in front of you.
- It marks words, not phrases: *give up* is two easy words.
- A sea meaning is shown only for words that are marked anyway: *yard* and *stay* are easy words and stay unmarked, whatever they mean aboard.
- A few words no source defines (*whilst*, *dropt*) are marked but have no definition.
- A tap on a marked word does not turn the page; tap beside it.
- It works in every format KOReader reflows (EPUB, FB2, MOBI and the like) on a touch screen, not in pdf or djvu, and is off for a book whose metadata names another language.

## Building the data

`words.tsv` (word forms and levels) and `glosses.tsv` (definitions) are made by the `hardwords` package in this repository:

```
uv sync
make data
```

That downloads two CEFR vocabulary profiles, Open English Wordnet 2026, Princeton WordNet 3.0 for its sense counts, Chambers's Twentieth Century Dictionary of 1908 as text, and Admiral Smyth's *Sailor's Word-Book* of 1867 as a StarDict dictionary. Any other StarDict dictionary can add a labelled sense the same way: `--more sea=sailors.zip law=legal.zip`. Other sources of the same shape can be passed; see `uv run python -m hardwords --help`. Both files are plain text, one `word<TAB>value` per line, and can be edited by hand: change `god	4` to `god	1` in `words.tsv` and that word is no longer hard.

`make test` runs the tests, which exercise the plugin under LuaJIT with KOReader's modules replaced by stand-ins. `make zip` packs the files the reader needs into `hardstuff.koplugin.zip`.

## Licences

| What | Licence |
| --- | --- |
| The plugin and `hardwords` (all code and this documentation) | [GNU Affero General Public License v3.0](LICENSE), the licence of KOReader itself |
| `words.tsv` | Creative Commons Attribution-ShareAlike 4.0; the CEFR-J rows under the CEFR-J terms |
| `glosses.tsv` | Creative Commons Attribution 4.0, with the Open English Wordnet and Princeton WordNet notices; the *sea* senses and the definitions from Chambers's are public domain |

The data files are separate works that the plugin reads; they are not part of the program and the AGPL does not extend to them. Their sources, the changes made to them and the notices they must carry are in [DATA-LICENSES.md](DATA-LICENSES.md), which is packed with them.

Copyright (C) 2026 Volodymyr Anokhin
