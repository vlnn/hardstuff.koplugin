-- SPDX-License-Identifier: AGPL-3.0-only
local core = {}

core.LEVELS = { "A1", "A2", "B1", "B2", "C1", "C2" }
core.UNLISTED = #core.LEVELS + 1
core.SHORTEST_UNLISTED = 3
-- KOReader's own Noto Sans always has a bold face; a book font used for footnotes may not
core.HEADWORD = "<div style=\"font-family:'Noto Sans'; font-weight:bold; font-size:1.15em\">"
-- a line's box starts above its capitals by about a fifth of its height; a hint may sit that far into it
core.TUCKED_IN = 0.15

local APOSTROPHE = "\226\128\153"
local GENERAL_PUNCTUATION = "\226\128[\128-\191]"
local LETTER = "[%a\128-\255]"
local WORD = LETTER .. "[%a\128-\255'%-]*"

function core.lines(text)
    local found = {}
    for line in (text or ""):gmatch("[^\r\n]+") do
        table.insert(found, line)
    end
    return found
end

function core.parse_words(text)
    local levels, count = {}, 0
    for _, line in ipairs(core.lines(text)) do
        local form, level = line:match("^([^\t]+)\t(%d)$")
        if form then
            levels[form] = tonumber(level)
            count = count + 1
        end
    end
    return levels, count
end

function core.is_english(language)
    return language == nil or language == "" or language:lower():sub(1, 2) == "en"
end

function core.plain(text)
    local apostrophes = (text or ""):gsub(APOSTROPHE, "'")
    return (apostrophes:gsub(GENERAL_PUNCTUATION, " "))
end

function core.trimmed(word)
    return (word:gsub("['%-]+$", ""))
end

function core.pieces(chunk)
    local found = {}
    for word in core.plain(chunk):gmatch(WORD) do
        local kept = core.trimmed(word)
        if kept ~= "" then
            table.insert(found, kept)
        end
    end
    return found
end

function core.is_capitalised(word)
    return word:sub(1, 1):match("%u") ~= nil
end

function core.is_negation(word)
    return word:lower():match("n't$") ~= nil
end

function core.before_apostrophe(word)
    return word:match("^[^']+") or word
end

function core.ends(word, suffix)
    return #word > #suffix and word:sub(-#suffix) == suffix
end

function core.cut(word, letters)
    return word:sub(1, #word - letters)
end

function core.undoubled(stem)
    if #stem > 3 and stem:sub(-1) == stem:sub(-2, -2) then
        return stem:sub(1, -2)
    end
end

function core.bases(stem)
    local single = core.undoubled(stem)
    if single then
        return { single, stem .. "e", stem }
    end
    return { stem .. "e", stem }
end

local function add(all, more)
    for _, each in ipairs(more) do
        table.insert(all, each)
    end
end

function core.candidates(word)
    local found = {}
    if core.ends(word, "ying") then
        add(found, { core.cut(word, 4) .. "ie" })
    end
    if core.ends(word, "ies") or core.ends(word, "ied") then
        add(found, { core.cut(word, 3) .. "y" })
    end
    if core.ends(word, "men") then
        add(found, { core.cut(word, 2) .. "an" })
    end
    if core.ends(word, "ves") then
        add(found, { core.cut(word, 3) .. "f", core.cut(word, 3) .. "fe" })
    end
    if core.ends(word, "es") then
        add(found, { core.cut(word, 1), core.cut(word, 2) })
    elseif core.ends(word, "s") and not core.ends(word, "ss") then
        add(found, { core.cut(word, 1) })
    end
    if core.ends(word, "ed") then
        add(found, core.bases(core.cut(word, 2)))
    end
    if core.ends(word, "ing") then
        add(found, core.bases(core.cut(word, 3)))
    end
    if core.ends(word, "iest") then
        add(found, { core.cut(word, 4) .. "y" })
    end
    if core.ends(word, "est") then
        add(found, core.bases(core.cut(word, 3)))
    end
    if core.ends(word, "ily") then
        add(found, { core.cut(word, 3) .. "y" })
    end
    if core.ends(word, "ally") then
        add(found, { core.cut(word, 4) })
    end
    if core.ends(word, "ly") then
        add(found, { core.cut(word, 2), core.cut(word, 1) .. "e" })
    end
    return found
end

function core.comparative_bases(word)
    local found = {}
    if core.ends(word, "ier") then
        add(found, { core.cut(word, 3) .. "y" })
    end
    if core.ends(word, "er") then
        add(found, core.bases(core.cut(word, 2)))
    end
    return found
end

function core.base_of(word, levels)
    for _, base in ipairs(core.candidates(word)) do
        if #base > 1 and levels[base] then
            return base, levels[base]
        end
    end
end

function core.listed(word, levels)
    local base, level = core.base_of(word, levels)
    if levels[word] and not (level and level < levels[word]) then
        return word, levels[word]
    end
    if base then
        return base, level
    end
end

function core.has_vowel(word)
    return word:match("[aeiouy]") ~= nil
end

function core.unlisted(word)
    if #word >= core.SHORTEST_UNLISTED and core.has_vowel(word) then
        return word, core.UNLISTED
    end
end

function core.parts(word)
    local found = {}
    for part in word:gmatch("[^%-]+") do
        table.insert(found, part)
    end
    return found
end

function core.hardest(word, levels, judge)
    local key, level
    for _, part in ipairs(core.parts(word)) do
        local part_key, part_level = judge(part, levels)
        if part_level and (not level or part_level > level) then
            key, level = part_key, part_level
        end
    end
    return key, level
end

function core.first_listed(bases, levels)
    for _, base in ipairs(bases) do
        if #base > 2 and levels[base] then
            return base, levels[base]
        end
    end
end

-- "cower" is a word of its own, "handsomer" is only a form of "handsome": the definitions tell them apart
function core.comparative(word, levels, shelves)
    if shelves and not core.gloss_of(shelves, word) then
        return core.first_listed(core.comparative_bases(word), levels)
    end
end

function core.judged_plain(word, levels, shelves)
    local key, level = core.listed(word, levels)
    if key then
        return key, level
    end
    key, level = core.comparative(word, levels, shelves)
    if key then
        return key, level
    end
    return core.unlisted(word)
end

-- a capital that only opens a sentence may hide a hard word; the dictionary tells it from a name
function core.sentence_opener(word, levels, shelves)
    local key, level = core.hardest(word, levels, function(part) return core.judged_plain(part, levels, shelves) end)
    if level ~= core.UNLISTED then
        return key, level
    end
    local known_as, gloss = core.explained(key, shelves)
    if gloss then
        return known_as, level
    end
end

function core.may_hide_a_word(word, opening)
    return opening ~= nil and opening.starts and not opening.names[word]
end

function core.judged(token, levels, shelves, opening)
    if core.is_negation(token) then
        return nil
    end
    local word = core.before_apostrophe(token):lower()
    if core.is_capitalised(token) then
        local key, level = core.hardest(word, levels, core.listed)
        if key or not core.may_hide_a_word(word, opening) then
            return key, level
        end
        return core.sentence_opener(word, levels, shelves)
    end
    if levels[word] and word:find("-", 1, true) then
        return word, levels[word]
    end
    return core.hardest(word, levels, function(part) return core.judged_plain(part, levels, shelves) end)
end

function core.shelved(text)
    return { text = "\n" .. (text or ""), chunks = {} }
end

function core.cut_shelf(text, letter)
    local from = text:find("\n" .. letter, 1, true)
    if not from then
        return false
    end
    local stop = text:find("\n[^" .. letter .. "]", from) or #text
    return text:sub(from, stop)
end

function core.shelf(shelves, letter)
    if not letter:match("^%l$") then
        return false
    end
    if shelves.chunks[letter] == nil then
        shelves.chunks[letter] = core.cut_shelf(shelves.text, letter)
    end
    return shelves.chunks[letter]
end

function core.entry_of(shelves, word)
    local chunk = shelves and core.shelf(shelves, word:sub(1, 1))
    if not chunk then
        return nil
    end
    local _, tab = chunk:find("\n" .. word .. "\t", 1, true)
    if tab then
        return chunk:sub(tab + 1, (chunk:find("\n", tab + 1, true) or #chunk + 1) - 1)
    end
end

function core.alias_of(entry)
    return entry and entry:match("^=(.+)$")
end

function core.defined(shelves, word)
    local entry = core.entry_of(shelves, word)
    local lemma = core.alias_of(entry)
    if lemma then
        return lemma, core.entry_of(shelves, lemma)
    end
    if entry then
        return word, entry
    end
end

function core.gloss_of(shelves, word)
    local _, gloss = core.defined(shelves, word)
    return gloss
end

function core.glossed_base(word, shelves)
    for _, bases in ipairs({ core.candidates(word), core.comparative_bases(word) }) do
        for _, base in ipairs(bases) do
            local lemma, gloss = core.defined(shelves, base)
            if #base > 1 and gloss then
                return lemma, gloss
            end
        end
    end
end

function core.explained(key, shelves)
    local lemma, gloss = core.defined(shelves, key)
    if gloss then
        return lemma, gloss
    end
    local base, base_gloss = core.glossed_base(key, shelves)
    if base_gloss then
        return base, base_gloss
    end
    return key, nil
end

function core.wanted(level, least, with_unlisted)
    return level ~= nil and level >= least and (with_unlisted or level ~= core.UNLISTED)
end

core.SHORTEST_PART = 3

function core.harder(one_key, one_level, other_key, other_level)
    if other_level > one_level then
        return other_key, other_level
    end
    return one_key, one_level
end

-- a word no dictionary has may be two plain words run together: "wiseheads" is wise and heads
function core.compound(word, levels)
    for at = core.SHORTEST_PART, #word - core.SHORTEST_PART do
        local left, left_level = core.listed(word:sub(1, at), levels)
        local right, right_level = core.listed(word:sub(at + 1), levels)
        if left and right then
            return core.harder(left, left_level, right, right_level)
        end
    end
end

function core.settled(key, level, levels, shelves)
    local known_as, gloss = core.explained(key, shelves)
    if gloss or level ~= core.UNLISTED then
        return known_as, level, gloss
    end
    local part, part_level = core.compound(key, levels)
    if not part then
        return known_as, level, nil
    end
    local part_known_as, part_gloss = core.explained(part, shelves)
    return part_known_as, part_level, part_gloss
end

function core.hard_in(chunk, levels, least, with_unlisted, shelves, opening)
    for at, token in ipairs(core.pieces(chunk)) do
        local judged_key, judged_level = core.judged(token, levels, shelves, at == 1 and opening or nil)
        if core.wanted(judged_level, least, with_unlisted) then
            local key, level, gloss = core.settled(judged_key, judged_level, levels, shelves)
            if core.wanted(level, least, with_unlisted) then
                return key, level, gloss
            end
        end
    end
end

local TITLES = { mr = true, mrs = true, ms = true, dr = true, st = true, prof = true, capt = true, col = true, gen = true, lt = true, rev = true, hon = true, messrs = true, mme = true, mlle = true }
local OPENING_QUOTE = "^\226\128[\152\156]"

function core.is_title(chunk)
    local word = chunk:match("^(%a+)%.$")
    return word ~= nil and (#word == 1 or TITLES[word:lower()] == true)
end

function core.ends_sentence(chunk)
    local bare = core.plain(chunk):gsub("[%s\"'%)%]]+$", "")
    return bare:match("[%.!%?]$") ~= nil and not core.is_title(bare)
end

function core.opens_speech(chunk)
    return chunk:match("^[\"'%(]") ~= nil or chunk:match(OPENING_QUOTE) ~= nil
end

function core.first_name(chunk)
    local token = core.pieces(chunk)[1]
    if token and core.is_capitalised(token) then
        return core.before_apostrophe(token):lower()
    end
end

function core.words_on(page, most)
    local words, at = {}, page.first
    while at and #words < most do
        local ended = page.word_end(at) or page.last
        table.insert(words, { text = page.text(at, ended) or "", pos0 = at, pos1 = ended })
        local following = page.next_start(at)
        at = following and following ~= at and page.follows(following, page.last) and following or nil
    end
    return words
end

function core.with_sentence_starts(words)
    for at, word in ipairs(words) do
        local before = words[at - 1]
        word.placed = before ~= nil
        word.starts = core.opens_speech(word.text) or (before ~= nil and core.ends_sentence(before.text))
    end
    return words
end

function core.learn_names(words, names)
    for _, word in ipairs(words) do
        local name = word.placed and not word.starts and core.first_name(word.text)
        if name then
            names[name] = true
        end
    end
end

function core.walk(page, hard, most, names)
    names = names or {}
    local words = core.with_sentence_starts(core.words_on(page, most))
    core.learn_names(words, names)
    local marks = {}
    for _, word in ipairs(words) do
        local key, level, gloss = hard(word.text, { starts = word.starts, names = names })
        if key then
            table.insert(marks, { key = key, level = level, gloss = gloss, word = word.text, pos0 = word.pos0, pos1 = word.pos1 })
        end
    end
    return marks, #words
end

function core.defined_only(marks)
    local found = {}
    for _, mark in ipairs(marks) do
        if mark.gloss then
            table.insert(found, mark)
        end
    end
    return found
end

function core.outline(side)
    return math.max(1, math.floor(side / 4))
end

function core.unknown(marks, known)
    local found = {}
    for _, mark in ipairs(marks) do
        if not known[mark.key] then
            table.insert(found, mark)
        end
    end
    return found
end

function core.sorted_keys(set)
    local keys = {}
    for key in pairs(set) do
        table.insert(keys, key)
    end
    table.sort(keys)
    return keys
end

function core.line_height(box, spacing)
    return box.h * 100 / math.max(spacing or 100, 100)
end

function core.word_top(box, spacing)
    return box.y + math.floor((box.h - core.line_height(box, spacing)) / 2)
end

function core.tuck(box, spacing)
    return math.floor(core.line_height(box, spacing) * core.TUCKED_IN)
end

function core.marker(box, spacing, side)
    return { x = box.x + box.w, y = core.word_top(box, spacing) + core.tuck(box, spacing), w = side, h = side }
end

function core.last_box(mark)
    local boxes = mark.boxes or {}
    for at = #boxes, 1, -1 do
        if boxes[at].w > 0 and boxes[at].h > 0 then
            return boxes[at]
        end
    end
end

function core.holds(box, x, y, reach)
    return x >= box.x - reach and x <= box.x + box.w + reach and y >= box.y and y <= box.y + box.h
end

function core.hit(marks, x, y, reach)
    for _, mark in ipairs(marks or {}) do
        for _, box in ipairs(mark.boxes or {}) do
            if core.holds(box, x, y, reach) then
                return mark
            end
        end
    end
end

function core.escaped(text)
    return (text:gsub("[&<>]", { ["&"] = "&amp;", ["<"] = "&lt;", [">"] = "&gt;" }))
end

function core.senses(gloss)
    local found = {}
    for sense in (gloss .. "; "):gmatch("(.-); ") do
        local kind, meaning = sense:match("^(%a+): (.+)$")
        table.insert(found, { kind = kind, meaning = meaning or sense })
    end
    return found
end

function core.sense_line(sense)
    local kind = sense.kind and ("<i>" .. sense.kind .. "</i> ") or ""
    return "<div>" .. kind .. core.escaped(sense.meaning) .. "</div>"
end

function core.as_printed(chunk)
    return core.pieces(chunk)[1] or chunk
end

function core.footnote(key, gloss, hint)
    local lines = { core.HEADWORD .. "<b>" .. core.escaped(key) .. "</b></div>" }
    for _, sense in ipairs(core.senses(gloss)) do
        table.insert(lines, core.sense_line(sense))
    end
    if hint then
        table.insert(lines, '<div style="font-size:0.6em"><i>' .. core.escaped(hint) .. "</i></div>")
    end
    return table.concat(lines)
end

function core.level_name(least)
    return core.LEVELS[least] .. " and harder"
end

function core.report(told)
    if told.problem then
        return told.problem
    end
    local lines = {
        told.listed .. " word forms listed, definitions " .. (told.defined and "loaded" or "missing"),
        "marking " .. core.level_name(told.least) .. (told.with_unlisted and ", and words outside the list" or ""),
    }
    if told.words then
        local page = "this page: %d words read, %d hard, %d defined, %d ms"
        table.insert(lines, page:format(told.words, told.marked, told.defined_here, told.took))
    end
    return table.concat(lines, "\n")
end

return core
