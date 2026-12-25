# Licences of the data files

`words.tsv` and `glosses.tsv` in this folder are not covered by the AGPL that covers the code. Each is derived from other people's work and carries the terms below. If you pass either file on, pass this file on with it.

## words.tsv

Word forms with a CEFR level from 1 (A1) to 6 (C2), made by `hardwords` from two lists published by [Open Language Profiles](https://github.com/openlanguageprofiles/olp-en-cefrj). The levels are theirs. What was changed: spellings split and lowered, the words of phrases listed singly, graded and irregular forms added with the level of their base, the lowest level kept where a form had several, a few everyday words added at level 1, and the 25,000 most frequent English word forms, with their irregular forms, added at level 4 where neither list has them.

| Levels | Source | Terms |
| --- | --- | --- |
| 1 to 4 (A1 to B2) | The CEFR-J Wordlist Version 1.5. Compiled by Yukio Tono, Tokyo University of Foreign Studies. Retrieved from http://www.cefr-j.org/download.html | Free to use for research and commercial purposes provided the dataset is cited. Copyright Tono Laboratory, Tokyo University of Foreign Studies. Not relicensed here. |
| 5 and 6 (C1 and C2) | Octanove Vocabulary Profile C1/C2, version 1.0, Octanove Labs | [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/) |
| 4, for frequent words in neither list | [wordfreq](https://github.com/rspeer/wordfreq) 3.1 by Robyn Speer (https://doi.org/10.5281/zenodo.7199437), which draws on Google Books Ngrams, OpenSubtitles and the SUBTLEX word lists of Marc Brysbaert and colleagues, all freely available | Creative Commons Attribution-ShareAlike 4.0 International |

`words.tsv` as a whole is offered under Creative Commons Attribution-ShareAlike 4.0 International, to the extent its makers can offer it: the rows taken from the CEFR-J Wordlist stay under the CEFR-J terms above. To share the file or anything made from it, credit all three sources, link the licence, say what you changed, and keep the same licence.

## glosses.tsv

Definitions of English words at CEFR level C1 and above, up to three senses each, a nautical sense where there is one, and pointers from irregular forms to their base, made by `hardwords` from Chambers's Twentieth Century Dictionary, Open English Wordnet 2026 and *The Sailor's Word-Book*. A word Chambers's defines takes its definition from there; the wordnet defines the rest. The definitions are theirs. What was changed: one-word lemmas only, up to three senses chosen and ordered, examples and bracketed asides removed, definitions over 140 characters cut, parts of speech written out, pointers added; of each nautical article only the opening is kept, without its cross-references; of each Chambers's entry the pronunciation, etymology and field labels are dropped, its senses are joined by commas, at most three parts of speech are kept, entries that only refer to their neighbours are left out, and 'Same as' becomes a pointer.

| Part | Source | Terms |
| --- | --- | --- |
| Definitions of the other 37,000 or so | [Open English Wordnet](https://en-word.net/) 2026, the Open English Wordnet team; derived from Princeton WordNet | [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/), and the notice below |
| Order of senses | Sense counts of Princeton WordNet 3.0, Princeton University | WordNet licence, below |
| Definitions of about 45,000 words | *Chambers's Twentieth Century Dictionary of the English Language*, edited by Rev. Thomas Davidson, W. & R. Chambers, 1908; text from Project Gutenberg eBooks #37683, #38538, #38699 and #38700 | Public domain |
| Senses marked `sea:` | *The Sailor's Word-Book: An Alphabetical Digest of Nautical Terms*, Admiral W. H. Smyth, edited by Sir E. Belcher, 1867; text from Project Gutenberg eBook #26000, as the StarDict dictionary in [vlnn/koreader-dicts](https://github.com/vlnn/koreader-dicts) | Public domain |

`glosses.tsv` is offered under Creative Commons Attribution 4.0 International. To share the file or anything made from it, credit Open English Wordnet and Princeton WordNet, link the licence, say what you changed, and keep the two notices below.

The canonical citation for Open English Wordnet: John P. McCrae, Alexandre Rademaker, Francis Bond, Ewa Rudnicka and Christiane Fellbaum (2019), English WordNet 2019: An Open-Source WordNet for English. In Proceedings of the 10th Global WordNet Conference, GWC 2019.

### Open English Wordnet 2026 notice

```
This software and database is being provided to you, the LICENSEE, by
the Open English Wordnet team under the Creative Commons Attribution 4.0
International License (CC-BY 4.0).

Open English Wordnet 2026 Copyright 2026 by the Open English Wordnet team.

Permission to use, copy, modify and distribute this software and
database and its documentation for any purpose and without fee or
royalty is hereby granted, provided that you agree to comply with
the following copyright notice and statements, including the disclaimer,
and that the same appear on ALL copies of the software, database and
documentation, including modifications that you make for internal
use or for distribution.

WordNet 3.1 Copyright 2011 by Princeton University.  All rights reserved.

THIS SOFTWARE AND DATABASE IS PROVIDED "AS IS" AND PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES, EXPRESS OR
IMPLIED.  BY WAY OF EXAMPLE, BUT NOT LIMITATION, PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES OF MERCHANT-
ABILITY OR FITNESS FOR ANY PARTICULAR PURPOSE OR THAT THE USE
OF THE LICENSED SOFTWARE, DATABASE OR DOCUMENTATION WILL NOT
INFRINGE ANY THIRD PARTY PATENTS, COPYRIGHTS, TRADEMARKS OR
OTHER RIGHTS.

The name of Princeton University or Princeton may not be used in
advertising or publicity pertaining to distribution of the software
and/or database.  Title to copyright in this software, database and
any associated documentation shall at all times remain with
Princeton University and LICENSEE agrees to preserve same.
```

### Princeton WordNet 3.0 licence

```
WordNet Release 3.0

This software and database is being provided to you, the LICENSEE, by
Princeton University under the following license.  By obtaining, using
and/or copying this software and database, you agree that you have
read, understood, and will comply with these terms and conditions.:

Permission to use, copy, modify and distribute this software and
database and its documentation for any purpose and without fee or
royalty is hereby granted, provided that you agree to comply with
the following copyright notice and statements, including the disclaimer,
and that the same appear on ALL copies of the software, database and
documentation, including modifications that you make for internal
use or for distribution.

WordNet 3.0 Copyright 2006 by Princeton University.  All rights reserved.

THIS SOFTWARE AND DATABASE IS PROVIDED "AS IS" AND PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES, EXPRESS OR
IMPLIED.  BY WAY OF EXAMPLE, BUT NOT LIMITATION, PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES OF MERCHANT-
ABILITY OR FITNESS FOR ANY PARTICULAR PURPOSE OR THAT THE USE
OF THE LICENSED SOFTWARE, DATABASE OR DOCUMENTATION WILL NOT
INFRINGE ANY THIRD PARTY PATENTS, COPYRIGHTS, TRADEMARKS OR
OTHER RIGHTS.

The name of Princeton University or Princeton may not be used in
advertising or publicity pertaining to distribution of the software
and/or database.  Title to copyright in this software, database and
any associated documentation shall at all times remain with
Princeton University and LICENSEE agrees to preserve same.
```
